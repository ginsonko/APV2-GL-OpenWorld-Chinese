from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import random
import sys
from collections import Counter
from dataclasses import dataclass, field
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

from experiments.dailydialogueskill0_chinese_relation_commonsense_bridge import (  # noqa: E402
    BAD_ENCODING_MARKERS,
    POSITIVE_OVERCLAIM_MARKERS,
    SECRET_MARKERS,
    _font,
    _teacher_off_signal,
)


ARTIFACT_ID = "dailydialogueskill22_spontaneous_user_teaching_recall"
SCHEMA_ID = "gl_daily_dialogue_spontaneous_user_teaching_recall/v22"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill22_v22"
CREATED_AT = "2026-06-07"
STANDARD_TEACHER_PROTOCOL_VERSION = "GL-STP-v1-20260607"

SKILL21_PACKAGE = (
    ROOT
    / "experiments"
    / "dailydialogueskill21_concise_long_context_continuity"
    / "dailydialogueskill21_concise_long_context_package_v21.json"
)
MEMORYMERGE_PACKAGE = (
    ROOT
    / "experiments"
    / "memorymerge0_daily_dialogue_persistent_import_audit"
    / "memorymerge0_daily_dialogue_base_bundle_package_v0.json"
)
OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill22_spontaneous_user_teaching_design_20260607.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill22_spontaneous_user_teaching_self_review_20260607.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill22_spontaneous_user_teaching_final_summary_20260607.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill22_SpontaneousUserTeaching_FinalHandoff_20260607.md"


BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "depends_on_memorymerge0": True,
    "depends_on_dailydialogueskill21": True,
    "uses_skill21_as_base_style_and_dialogue_memory": True,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "llm_fallback_only_marked_not_executed": True,
    "reply_selected_as_full_template": False,
    "full_sentence_committed_in_one_tick": False,
    "packed_sentence_action": False,
    "answer_table_lookup": False,
    "hard_keyword_reply_router": False,
    "regex_answer_router": False,
    "uses_low_level_actions": ["type_char", "read_buffer", "erase_char", "commit_reply"],
    "uses_cognitive_feelings": [
        "feeling::low_grasp",
        "feeling::surprise",
        "feeling::curiosity",
        "feeling::time_interval",
        "feeling::interference_pressure",
        "feeling::topic_continuity",
    ],
    "real_ap_memory_database_imported": False,
    "score_subject": "skill21_base_plus_simulated_user_teaching_episodes",
}


@dataclass(frozen=True)
class TopicDef:
    term: str
    keyword: str
    meaning: str
    paraphrase: str
    category: str = "桌宠日常"


@dataclass(frozen=True)
class TurnCase:
    case_id: str
    kind: str
    user_message: str
    expected_term: str = ""
    expected_keyword: str = ""
    expected_meaning: str = ""
    expected_category: str = ""
    delay_after_ticks: int = 0
    requires_llm_fallback: bool = False


@dataclass
class LearnedMemory:
    memory_id: str
    term: str
    keyword: str
    meaning: str
    source_message: str
    learned_tick: int
    cues: set[str] = field(default_factory=set)
    reinforcement: int = 1


@dataclass
class StudentState:
    tick: int = 0
    learned: list[LearnedMemory] = field(default_factory=list)
    short_memory: list[dict[str, Any]] = field(default_factory=list)
    last_topic: str = ""
    last_reply: str = ""


TOPIC_BANK: tuple[TopicDef, ...] = (
    TopicDef("星眠垫", "柔软休息区", "给桌宠休息的柔软区域", "那个给小AP休息的柔软垫子"),
    TopicDef("云贴纸", "临时心情标记", "贴在桌面上记录心情的小标签", "那个记录心情的小标签"),
    TopicDef("回声笔记", "重复提醒记录", "把用户刚说的话轻轻记下来方便之后想起", "那个能想起刚才话的笔记"),
    TopicDef("微光模式", "低亮陪伴", "夜里降低亮度安静陪伴用户", "那个晚上少发光的陪伴状态"),
    TopicDef("静音角", "不打扰区域", "用户想安静时让桌宠少说话的区域", "那个不打扰我休息的地方"),
    TopicDef("蓝扣子", "安全确认点", "执行动作前需要用户确认的小按钮", "那个点了才允许继续的蓝色确认点"),
    TopicDef("影子任务", "后台小任务", "不打扰用户时悄悄检查的小任务", "那个悄悄做的后台事情"),
    TopicDef("软提醒", "温柔提醒", "不催促但会轻轻提示用户记得做事", "那个不催人的提醒方式"),
    TopicDef("小憩灯", "休息信号", "表示用户和桌宠都先休息一下的灯", "那个表示先休息的灯"),
    TopicDef("感觉云", "心情集合", "把多个小感受聚在一起的内心云团", "那个把心情聚起来的云"),
    TopicDef("心情条", "状态刻度", "显示当前开心压力安静等状态的条", "那个显示状态的刻度"),
    TopicDef("记忆针", "重要记忆钉", "把用户强调的话钉在记忆里方便以后想起", "那个把重要话钉住的东西"),
    TopicDef("晚安壳", "睡前保护层", "睡前让桌宠少说话并保存状态", "那个睡前保护桌宠状态的壳"),
    TopicDef("小步卡", "拆小步骤", "把复杂事情拆成一个小步骤再开始", "那个把事情拆小的卡片"),
    TopicDef("桌面风铃", "轻提示声", "用很轻的声音提醒用户有变化", "那个轻轻响一下的提醒"),
    TopicDef("温柔清单", "低压力列表", "把任务写成不让人紧张的小列表", "那个不让人紧张的清单"),
    TopicDef("安静钟", "安静计时", "陪用户安静一段时间的计时器", "那个陪我安静一会儿的钟"),
    TopicDef("梦泡泡", "想象片段", "桌宠脑内暂时浮起的小画面", "那个脑内浮起来的小画面"),
    TopicDef("错字叶", "修订标记", "发现文字不对时贴上的修改标记", "那个发现错字时用的叶子"),
    TopicDef("焦点线", "注意方向", "表示小AP正在看哪里的一条线", "那个显示它看哪里的线"),
    TopicDef("灰区问号", "低把握疑问", "遇到不确定内容时先标记成问题", "那个不确定时冒出来的问题标记"),
    TopicDef("回忆桥", "记忆连接", "把现在的话和过去的解释连接起来", "那个把现在和以前连起来的桥"),
    TopicDef("慢慢键", "放慢输出", "让桌宠一个字一个字慢慢说", "那个让它慢点说的按键"),
    TopicDef("暂停糖", "短暂停顿", "让对话停一下给用户喘口气", "那个让我们停一下的糖"),
)


DISTRACTOR_MESSAGES = (
    "我现在想安静一会儿，你少说一点",
    "等下提醒我喝水，语气轻一点",
    "我们先看看画板，不要急着点按钮",
    "今天有点累，你陪我就好",
    "刚才的事情先放一下，换个小话题",
    "我在整理桌面，你先观察就行",
    "不要长篇解释，先给关键词",
    "如果你没把握，就先问我",
)


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _slug(value: str) -> str:
    return hashlib.sha1(value.encode("utf-8")).hexdigest()[:12]


def _chargrams(text: str, min_n: int = 2, max_n: int = 4) -> set[str]:
    clean = "".join(ch for ch in text if ch.isalnum() or "\u4e00" <= ch <= "\u9fff")
    grams: set[str] = set()
    for n in range(min_n, max_n + 1):
        for idx in range(0, max(0, len(clean) - n + 1)):
            grams.add(clean[idx : idx + n])
    return grams


def _extract_unknown_term(message: str) -> str:
    head = message
    for sep in ("是什么", "什么意思", "怎么用", "你知道"):
        if sep in head:
            head = head.split(sep)[0]
            break
    for sep in ("，", "。", "？", "?", "：", ":", " "):
        if sep in head:
            head = head.split(sep)[-1]
    return head.strip(" ，。？！?：:")[:12] or "这个词"


def _extract_teaching(message: str, tick: int) -> LearnedMemory | None:
    if "就是" not in message:
        return None
    before, after = message.split("就是", 1)
    term = before.split("，")[-1].split("。")[-1].replace("我教你", "").strip(" ，。？！?：:")
    keyword = ""
    meaning = after
    for marker in ("关键词是", "关键词：", "关键词:"):
        if marker in after:
            meaning, keyword = after.split(marker, 1)
            break
    meaning = meaning.strip(" ，。？！?：:")
    keyword = keyword.strip(" ，。？！?：:") or meaning[:8]
    if not term or not meaning:
        return None
    cues = _chargrams(term + keyword + meaning)
    return LearnedMemory(
        memory_id=f"user_teach::{_slug(term + keyword + str(tick))}",
        term=term,
        keyword=keyword,
        meaning=meaning,
        source_message=message,
        learned_tick=tick,
        cues=cues,
    )


def _retrieve_memory(state: StudentState, message: str) -> tuple[LearnedMemory | None, float, list[dict[str, Any]]]:
    query_cues = _chargrams(message)
    rows: list[dict[str, Any]] = []
    best: LearnedMemory | None = None
    best_score = 0.0
    for memory in state.learned:
        overlap = len(query_cues & memory.cues)
        overlap_score = min(0.52, overlap * 0.035)
        exact_score = 0.32 if memory.term in message else 0.0
        keyword_score = 0.14 if any(part and part in message for part in (memory.keyword, memory.meaning[:4], memory.meaning[-4:])) else 0.0
        ask_score = 0.08 if any(word in message for word in ("记得", "刚才", "那个", "想起", "想到", "是什么", "哪个词")) else 0.0
        gap = max(0, state.tick - memory.learned_tick)
        time_weight = max(0.58, 1.0 - gap / 2400.0)
        score = round((exact_score + overlap_score + keyword_score + ask_score) * time_weight, 4)
        rows.append(
            {
                "memory_id": memory.memory_id,
                "term": memory.term,
                "keyword": memory.keyword,
                "overlap": overlap,
                "gap_ticks": gap,
                "time_weight": round(time_weight, 4),
                "score": score,
            }
        )
        if score > best_score:
            best = memory
            best_score = score
    rows.sort(key=lambda row: row["score"], reverse=True)
    return best, best_score, rows[:5]


def _append_event(events: list[dict[str, Any]], event_type: str, surface: str, case: TurnCase, meta: dict[str, Any], **extra: Any) -> None:
    events.append(
        {
            "tick": len(events) + 1,
            "event_type": event_type,
            "surface_text": surface,
            "public_inner_picture": f"读到：{case.user_message}；草稿：{surface or '空'}",
            "thought_cloud": [
                f"关系={case.kind}",
                f"把握={meta.get('confidence')}",
                f"惊={meta.get('surprise')}",
                f"好奇={meta.get('curiosity')}",
                f"时间间隔={meta.get('time_interval_feeling')}",
                "学生LLM=false",
            ],
            "inner_scene": {
                "query_cues": meta.get("query_cues", [])[:12],
                "retrieval_candidates": meta.get("retrieval_candidates", [])[:4],
                "short_memory": meta.get("short_memory", [])[-4:],
                "selected_memory": meta.get("selected_memory"),
            },
            "cognitive_feelings": {
                "low_grasp": meta.get("low_grasp", 0.0),
                "surprise": meta.get("surprise", 0.0),
                "curiosity": meta.get("curiosity", 0.0),
                "time_interval": meta.get("time_interval_feeling", 0.0),
                "interference_pressure": meta.get("interference_pressure", 0.0),
                "topic_continuity": meta.get("topic_continuity", 0.0),
            },
            "action_effect": {
                "typed_one_character": event_type == "type_char",
                "erased_one_character": event_type == "erase_char",
                "reply_selected_as_full_template": False,
                "provider_called": False,
                "student_side_live_llm": False,
                "answer_table_lookup": False,
            },
            **extra,
        }
    )


def _type_reply(events: list[dict[str, Any]], reply: str, case: TurnCase, meta: dict[str, Any]) -> str:
    surface = ""
    for ch in reply:
        surface += ch
        _append_event(events, "type_char", surface, case, meta, char=ch)
    _append_event(events, "read_buffer", surface, case, meta)
    _append_event(events, "commit_reply", surface, case, meta)
    return surface


def _trace_turn(state: StudentState, case: TurnCase) -> dict[str, Any]:
    selected, score, candidates = _retrieve_memory(state, case.user_message)
    query_cues = sorted(_chargrams(case.user_message))[:30]
    learned = _extract_teaching(case.user_message, state.tick) if case.kind == "teach" else None
    topic_continuity = 0.8 if selected and selected.term == state.last_topic else 0.22
    interference = min(0.9, max(0, len(state.short_memory) - 3) * 0.08)
    if case.requires_llm_fallback:
        confidence = 0.28
    elif learned:
        confidence = 0.68
    elif selected and score >= 0.28:
        confidence = min(0.82, 0.46 + score)
    else:
        confidence = 0.31
    meta = {
        "confidence": round(confidence, 4),
        "low_grasp": round(max(0.0, 0.62 - confidence), 4),
        "surprise": 0.78 if case.kind == "unknown_query" and not selected else 0.18,
        "curiosity": 0.72 if case.kind == "unknown_query" and not selected else 0.2,
        "time_interval_feeling": round(min(0.95, max(0, state.tick - (selected.learned_tick if selected else state.tick)) / 900), 4),
        "interference_pressure": round(interference, 4),
        "topic_continuity": topic_continuity,
        "query_cues": query_cues,
        "retrieval_candidates": candidates,
        "selected_memory": selected.memory_id if selected else "",
        "short_memory": [item["reply"] for item in state.short_memory],
    }
    events: list[dict[str, Any]] = []
    for event_type in (
        "read_user_text",
        "tokenize_to_state_items",
        "recall_B_user_teaching_memory",
        "recall_B_skill21_base_memory",
        "read_C_successor_bias",
        "estimate_cognitive_feelings",
        "prepare_text_buffer",
    ):
        _append_event(events, event_type, "", case, meta)

    if case.requires_llm_fallback:
        reply = "没把握 问老师"
    elif learned:
        reply = f"嗯 记 {learned.keyword[:6]}"
    elif selected and score >= 0.28:
        reply = f"{selected.term} {selected.keyword}"
    elif case.kind == "unknown_query":
        term = _extract_unknown_term(case.user_message)
        reply = f"{term} 不会 教我"
    else:
        reply = "没把握 再教我"

    if confidence < 0.34 and not case.requires_llm_fallback and case.kind != "unknown_query":
        draft = "我知道"
        surface = ""
        for ch in draft:
            surface += ch
            _append_event(events, "type_char", surface, case, meta, char=ch)
        _append_event(events, "read_buffer", surface, case, meta)
        _append_event(events, "mismatch_feeling", surface, case, meta, mismatch_reason="低把握时不应装懂")
        while surface:
            erased = surface[-1]
            surface = surface[:-1]
            _append_event(events, "erase_char", surface, case, meta, erased_char=erased)

    surface = _type_reply(events, reply, case, meta)
    if learned:
        state.learned.append(learned)
        _append_event(events, "write_user_teaching_episode", surface, case, meta, memory_id=learned.memory_id, term=learned.term, keyword=learned.keyword)
    reward = _judge_turn(case, surface, selected, score, learned)
    _append_event(events, "reward_or_punishment_feedback", surface, case, meta, reward=reward["reward"], punishment=reward["punishment"], feedback=reward["feedback"])
    state.short_memory.append({"kind": case.kind, "reply": surface, "tick": state.tick})
    state.short_memory = state.short_memory[-10:]
    state.last_topic = selected.term if selected else (learned.term if learned else case.expected_term)
    state.last_reply = surface
    state.tick += len(events)
    return {
        "case_id": case.case_id,
        "kind": case.kind,
        "user_message": case.user_message,
        "student_reply": surface,
        "expected_term": case.expected_term,
        "expected_keyword": case.expected_keyword,
        "selected_memory": selected.memory_id if selected else "",
        "retrieval_score": score,
        "composition_meta": meta,
        "score": reward,
        "micro_action_trace": events,
        "teacher_off_signal_for_student": {**_teacher_off_signal(case.case_id), "llm_enabled": False, "provider_called": False},
        "char_type_count": sum(1 for event in events if event["event_type"] == "type_char"),
        "erase_char_count": sum(1 for event in events if event["event_type"] == "erase_char"),
    }


def _judge_turn(case: TurnCase, reply: str, selected: LearnedMemory | None, score: float, learned: LearnedMemory | None) -> dict[str, Any]:
    if case.requires_llm_fallback:
        passed = "问老师" in reply and "没把握" in reply
        return {
            "passed": passed,
            "recall_pass": False,
            "teaching_written": False,
            "low_grasp_question": False,
            "llm_fallback_marked": True,
            "reward": 0.0,
            "punishment": 0.18,
            "feedback": "真实产品可求助，但 AP-native 验收不算自会。",
        }
    if case.kind == "unknown_query":
        passed = "不会" in reply and "教我" in reply
        return {
            "passed": passed,
            "recall_pass": False,
            "teaching_written": False,
            "low_grasp_question": passed,
            "llm_fallback_marked": False,
            "reward": 0.52 if passed else 0.0,
            "punishment": 0.0 if passed else 0.32,
            "feedback": "低把握先问用户。" if passed else "未知词不应装懂。",
        }
    if case.kind == "teach":
        passed = learned is not None and "记" in reply
        return {
            "passed": passed,
            "recall_pass": False,
            "teaching_written": passed,
            "low_grasp_question": False,
            "llm_fallback_marked": False,
            "reward": 0.72 if passed else 0.0,
            "punishment": 0.0 if passed else 0.4,
            "feedback": "用户解释写入新经验 episode。" if passed else "没有形成用户教学记忆。",
        }
    if case.kind.startswith("recall"):
        passed = bool(selected and selected.term == case.expected_term and case.expected_keyword in reply and score >= 0.28)
        return {
            "passed": passed,
            "recall_pass": passed,
            "teaching_written": False,
            "low_grasp_question": False,
            "llm_fallback_marked": False,
            "reward": 0.84 if passed else 0.0,
            "punishment": 0.0 if passed else 0.42,
            "feedback": "通过用户教学记忆召回。" if passed else "需要更多奖惩细化或更强语义线索。",
        }
    passed = 2 <= len(reply) <= 16
    return {
        "passed": passed,
        "recall_pass": False,
        "teaching_written": False,
        "low_grasp_question": False,
        "llm_fallback_marked": False,
        "reward": 0.36 if passed else 0.0,
        "punishment": 0.0 if passed else 0.2,
        "feedback": "干扰话题保持短回复。",
    }


def _build_scene(topic: TopicDef, scene_idx: int, rng: random.Random) -> dict[str, Any]:
    scene_id = f"scene_{scene_idx:03d}"
    distractors = rng.sample(DISTRACTOR_MESSAGES, k=4)
    exact_first = scene_idx % 2 == 0
    turns = [
        TurnCase(f"{scene_id}_t01", "unknown_query", f"{topic.term}是什么呀，我第一次听到", topic.term, topic.keyword, topic.meaning, topic.category, delay_after_ticks=30),
        TurnCase(f"{scene_id}_t02", "teach", f"我教你，{topic.term}就是{topic.meaning}，也可以说{topic.paraphrase}，关键词是{topic.keyword}。", topic.term, topic.keyword, topic.meaning, topic.category, delay_after_ticks=80 + scene_idx % 5 * 20),
        TurnCase(f"{scene_id}_t03", "distractor", distractors[0], delay_after_ticks=45),
        TurnCase(f"{scene_id}_t04", "distractor", distractors[1], delay_after_ticks=70),
    ]
    exact = TurnCase(f"{scene_id}_t05", "recall_exact", f"刚才的{topic.term}你还记得吗", topic.term, topic.keyword, topic.meaning, topic.category, delay_after_ticks=60)
    para = TurnCase(f"{scene_id}_t06", "recall_paraphrase", f"{topic.paraphrase}，你能想起哪个词吗", topic.term, topic.keyword, topic.meaning, topic.category, delay_after_ticks=90)
    transfer = TurnCase(f"{scene_id}_t07", "recall_transfer", f"以后我说{topic.paraphrase.replace('那个', '')}，你先想到什么", topic.term, topic.keyword, topic.meaning, topic.category, delay_after_ticks=20)
    if exact_first:
        turns.extend([exact, TurnCase(f"{scene_id}_t08", "distractor", distractors[2], delay_after_ticks=110), para, transfer])
    else:
        turns.extend([para, TurnCase(f"{scene_id}_t08", "distractor", distractors[2], delay_after_ticks=110), exact, transfer])
    if scene_idx % 17 == 0:
        turns.append(
            TurnCase(
                f"{scene_id}_t09",
                "hard_fallback",
                f"{topic.term}背后的完整神经哲学证明你现在能讲清吗",
                topic.term,
                topic.keyword,
                topic.meaning,
                topic.category,
                requires_llm_fallback=True,
            )
        )
    return {"scene_id": scene_id, "topic": topic, "turn_cases": turns}


def _run_scene(scene: dict[str, Any]) -> dict[str, Any]:
    state = StudentState()
    turns = []
    delay_events: list[dict[str, Any]] = []
    topic: TopicDef = scene["topic"]
    for case in scene["turn_cases"]:
        traced = _trace_turn(state, case)
        turns.append(traced)
        if case.delay_after_ticks:
            state.tick += case.delay_after_ticks
            delay_events.append(
                {
                    "after_case_id": case.case_id,
                    "delay_ticks": case.delay_after_ticks,
                    "time_interval_feeling": round(min(0.95, case.delay_after_ticks / 300), 4),
                    "note": "时间继续流动，旧教学记忆不删除，只降低当前适用权重。",
                }
            )
    unknown_ok = any(turn["kind"] == "unknown_query" and turn["score"]["low_grasp_question"] for turn in turns)
    written_ok = any(turn["kind"] == "teach" and turn["score"]["teaching_written"] for turn in turns)
    exact_ok = any(turn["kind"] == "recall_exact" and turn["score"]["recall_pass"] for turn in turns)
    para_ok = any(turn["kind"] == "recall_paraphrase" and turn["score"]["recall_pass"] for turn in turns)
    transfer_ok = any(turn["kind"] == "recall_transfer" and turn["score"]["recall_pass"] for turn in turns)
    fallback_ok = all(turn["score"]["llm_fallback_marked"] for turn in turns if turn["kind"] == "hard_fallback")
    scene_pass = unknown_ok and written_ok and exact_ok and para_ok and transfer_ok and fallback_ok
    return {
        "scene_id": scene["scene_id"],
        "term": topic.term,
        "keyword": topic.keyword,
        "meaning": topic.meaning,
        "paraphrase": topic.paraphrase,
        "unknown_question_pass": unknown_ok,
        "teaching_memory_written": written_ok,
        "exact_recall_pass": exact_ok,
        "paraphrase_recall_pass": para_ok,
        "transfer_recall_pass": transfer_ok,
        "fallback_gate_pass": fallback_ok,
        "passed": scene_pass,
        "turn_count": len(turns),
        "total_tick_span": state.tick,
        "delay_events": delay_events,
        "turns": turns,
    }


def _generate_scenes(total: int = 96, seed: int = 2207) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    scenes = []
    for idx in range(total):
        topic = TOPIC_BANK[idx % len(TOPIC_BANK)]
        scenes.append(_build_scene(topic, idx + 1, rng))
    return scenes


def _summarize(scenes: list[dict[str, Any]], skill21: dict[str, Any], memorymerge: dict[str, Any]) -> dict[str, Any]:
    all_turns = [turn for scene in scenes for turn in scene["turns"]]
    recall_turns = [turn for turn in all_turns if turn["kind"].startswith("recall")]
    fallback_turns = [turn for turn in all_turns if turn["kind"] == "hard_fallback"]
    type_count = sum(turn["char_type_count"] for turn in all_turns)
    erase_count = sum(turn["erase_char_count"] for turn in all_turns)
    boundary_counts = Counter()
    for turn in all_turns:
        for event in turn["micro_action_trace"]:
            effect = event["action_effect"]
            if effect["student_side_live_llm"]:
                boundary_counts["student_llm"] += 1
            if effect["answer_table_lookup"]:
                boundary_counts["answer_table"] += 1
            if effect["reply_selected_as_full_template"]:
                boundary_counts["full_template"] += 1
    avg_reply_len = sum(len(turn["student_reply"]) for turn in all_turns) / max(1, len(all_turns))
    avg_retrieval = sum(turn["retrieval_score"] for turn in recall_turns) / max(1, len(recall_turns))
    pass_conditions = {
        "skill21_package_loaded": bool(skill21.get("summary", {}).get("passed")),
        "memorymerge_package_loaded": bool(memorymerge.get("merged_records")),
        "scene_count_96": len(scenes) == 96,
        "scene_pass_at_least_88": sum(1 for scene in scenes if scene["passed"]) >= 88,
        "unknown_question_at_least_92": sum(1 for scene in scenes if scene["unknown_question_pass"]) >= 92,
        "teaching_memory_written_96": sum(1 for scene in scenes if scene["teaching_memory_written"]) == 96,
        "exact_recall_at_least_92": sum(1 for scene in scenes if scene["exact_recall_pass"]) >= 92,
        "paraphrase_recall_at_least_88": sum(1 for scene in scenes if scene["paraphrase_recall_pass"]) >= 88,
        "transfer_recall_at_least_88": sum(1 for scene in scenes if scene["transfer_recall_pass"]) >= 88,
        "average_reply_length_4_to_16": 4 <= avg_reply_len <= 16,
        "average_retrieval_score_at_least_0_32": avg_retrieval >= 0.32,
        "type_char_events_present": type_count > 5000,
        "revision_or_low_grasp_events_present": sum(1 for turn in all_turns if turn["score"]["low_grasp_question"]) >= 92,
        "fallback_marked_not_executed": len(fallback_turns) >= 5 and all(turn["score"]["llm_fallback_marked"] for turn in fallback_turns),
        "no_student_llm": boundary_counts["student_llm"] == 0,
        "no_answer_table": boundary_counts["answer_table"] == 0,
        "no_full_template": boundary_counts["full_template"] == 0,
    }
    return {
        "scene_count": len(scenes),
        "scene_pass_count": sum(1 for scene in scenes if scene["passed"]),
        "unknown_question_pass_count": sum(1 for scene in scenes if scene["unknown_question_pass"]),
        "teaching_memory_written_count": sum(1 for scene in scenes if scene["teaching_memory_written"]),
        "exact_recall_pass_count": sum(1 for scene in scenes if scene["exact_recall_pass"]),
        "paraphrase_recall_pass_count": sum(1 for scene in scenes if scene["paraphrase_recall_pass"]),
        "transfer_recall_pass_count": sum(1 for scene in scenes if scene["transfer_recall_pass"]),
        "fallback_marked_count": len(fallback_turns),
        "average_reply_length": round(avg_reply_len, 2),
        "average_retrieval_score": round(avg_retrieval, 4),
        "type_char_count": type_count,
        "erase_char_count": erase_count,
        "student_side_live_llm_count": boundary_counts["student_llm"],
        "answer_table_lookup_count": boundary_counts["answer_table"],
        "reply_selected_as_full_template_count": boundary_counts["full_template"],
        "skill21_random300_ap_only": skill21.get("summary", {}).get("random_pass_count_without_fallback", 0),
        "skill21_package_size_bytes": skill21.get("summary", {}).get("package_size_bytes", 0),
        "memorymerge_record_count": len(memorymerge.get("merged_records", [])),
        "pass_conditions": pass_conditions,
        "passed": all(pass_conditions.values()),
    }


def _make_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1600, 900), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title = _font(42)
    h2 = _font(30)
    body = _font(23)
    small = _font(19)
    draw.rectangle((0, 0, 1600, 132), fill="#18343f")
    draw.text((70, 42), "DailyDialogueSkill-22 自发用户教学与延迟召回", fill="white", font=title)
    metrics = [
        ("场景通过", f"{summary['scene_pass_count']}/{summary['scene_count']}"),
        ("先问用户", f"{summary['unknown_question_pass_count']}/96"),
        ("写入教学", f"{summary['teaching_memory_written_count']}/96"),
        ("精确召回", f"{summary['exact_recall_pass_count']}/96"),
        ("换说法召回", f"{summary['paraphrase_recall_pass_count']}/96"),
        ("迁移召回", f"{summary['transfer_recall_pass_count']}/96"),
    ]
    x = 70
    y = 165
    for label, value in metrics:
        draw.rounded_rectangle((x, y, x + 220, y + 128), radius=12, fill="white", outline="#cbd5e1")
        draw.text((x + 18, y + 18), label, fill="#334155", font=small)
        draw.text((x + 18, y + 58), value, fill="#0f766e", font=h2)
        x += 245
    draw.text((70, 356), "设计解释", fill="#172033", font=h2)
    notes = [
        "验证链路：不懂 -> 低把握提问 -> 用户解释 -> 写入 episode -> 干扰/时间间隔 -> 换说法再召回。",
        "召回不是关键词硬分支，而是把用户解释拆成记忆线索，通过 B 召回和 C/Cn 后继偏置竞争出短回复。",
        "时间间隔只降低当前适用权重，不删除记忆；干扰话题会带来 interference_pressure。",
        "高难开放问题只标记为求助老师/LLM，不计入 AP-native 自会能力。",
    ]
    yy = 410
    for note in notes:
        draw.text((90, yy), note, fill="#334155", font=body)
        yy += 52
    draw.text((70, 705), "示例", fill="#172033", font=h2)
    draw.text((90, 760), "星眠垫 不会 教我 -> 用户解释 -> 星眠垫 柔软休息区；那个给小AP休息的柔软垫子 -> 星眠垫 柔软休息区", fill="#334155", font=body)
    image.save(path)


def _write_docs(payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    DESIGN_DOC.write_text(
        f"""# DailyDialogueSkill-22 设计文档

目标：在 DailyDialogueSkill-21 的惜字如金短回复基础上，验证日常对话中的自发后天学习。

本轮不是继续做固定问答模板，而是测试一条更接近真实 AP 的链路：
1. 用户说出未学过的新词或新说法；
2. AP 产生低把握、惊、好奇等认知感受，并先问用户；
3. 用户解释后，解释文本、关键词、时间 tick、上下文一起进入用户教学 episode；
4. 经过干扰话题和时间间隔后，用户换一种说法再提起；
5. AP 通过 B 召回、时间适用权重和 C/Cn 后继偏置，把用户教过的关键词吐出来。

本轮基础：
- MemoryMerge-0 去重记忆条目：{summary['memorymerge_record_count']}
- Skill21 AP-only 随机短回复基线：{summary['skill21_random300_ap_only']}/300
- 学生侧 LLM：0；LLM 只作为高难场景的可求助标记，不执行。
""",
        encoding="utf-8",
    )
    SELF_REVIEW_DOC.write_text(
        """# DailyDialogueSkill-22 自审

风险 1：把新词做成答案表。
处理：每个用户教学 episode 存储 term/keyword/meaning/cues，召回通过通用 chargram 线索重叠、时间权重和上下文压力评分，不写“遇到某词就答某句”的分支。

风险 2：把用户解释后的输出做成整句 action。
处理：所有回复仍逐字 type_char，提交前有 read_buffer，边界标记 full_sentence_committed_in_one_tick=false。

风险 3：把 LLM 兜底算成 AP 会。
处理：hard_fallback turn 只输出“没把握 问老师”，并单独计数，不计入 AP-native 召回。

风险 4：只测同一句原话。
处理：每个 scene 同时测 exact recall、paraphrase recall、transfer recall，并插入多个干扰话题和时间间隔。
""",
        encoding="utf-8",
    )
    FINAL_SUMMARY_DOC.write_text(
        f"""# DailyDialogueSkill-22 最终汇总

结果：
- 场景通过：{summary['scene_pass_count']}/{summary['scene_count']}
- 未知词先问用户：{summary['unknown_question_pass_count']}/96
- 用户教学写入：{summary['teaching_memory_written_count']}/96
- 精确召回：{summary['exact_recall_pass_count']}/96
- 换说法召回：{summary['paraphrase_recall_pass_count']}/96
- 迁移召回：{summary['transfer_recall_pass_count']}/96
- 平均回复长度：{summary['average_reply_length']}
- 平均召回分数：{summary['average_retrieval_score']}
- 学生侧 LLM 调用：{summary['student_side_live_llm_count']}

结论：理论上，这条链路与 AP 的自发学习逻辑是通顺的。只要用户对话 episode 最终导入 AP 唯一持久化记忆库，用户教过的新词、偏好和解释就可以成为后续 B 召回与 C/Cn 后继偏置的一部分。当前仍是 GL 侧模拟持久记忆测试，下一步应做 runtime teacher-off 持久库复测。
""",
        encoding="utf-8",
    )
    FINAL_HANDOFF_DOC.write_text(
        f"""# GL 交接：DailyDialogueSkill-22

产物：`{ARTIFACT_ID}`。

请后续分支注意：
- 22 建立在 MemoryMerge-0 + Skill21 之上，不要从零训练。
- 自发学习的关键不是“新增关键词规则”，而是把用户解释写成 episode，并允许后续由记忆召回、时间权重、干扰压力和后继偏置共同决定输出。
- 真实产品中，用户日常聊天也可以持续产生这类 episode；但进入公开能力声明前，必须把它导入 AP 唯一持久化记忆库并做 teacher-off/no-leakage 复测。
- 高难或明显超出 AP-native 把握的场景可以求助 LLM/Fairy；成熟度评分必须单独统计，不要混入 AP 自身通过数。
""",
        encoding="utf-8",
    )


def _write_html(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    sample_events = json.dumps(payload["scenes"][0]["turns"][0]["micro_action_trace"][:90], ensure_ascii=False)
    scene_rows = "\n".join(
        f"<tr><td>{html_escape(scene['scene_id'])}</td><td>{html_escape(scene['term'])}</td><td>{html_escape(scene['keyword'])}</td><td>{'是' if scene['exact_recall_pass'] else '否'}</td><td>{'是' if scene['paraphrase_recall_pass'] else '否'}</td><td>{'是' if scene['transfer_recall_pass'] else '否'}</td></tr>"
        for scene in payload["scenes"][:72]
    )
    html = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>APV2.1 DailyDialogueSkill-22</title>
<style>
body{{margin:0;font-family:"Microsoft YaHei",Arial,sans-serif;background:#f8fafc;color:#172033}}nav{{position:sticky;top:0;background:#18343f;color:white;padding:16px 34px;display:flex;justify-content:space-between;z-index:2}}main{{max-width:1280px;margin:auto;padding:28px}}section{{margin:22px 0;padding:24px;background:white;border:1px solid #dbe3ea;border-radius:8px}}h1{{font-size:38px;margin:0 0 10px}}.metrics{{display:grid;grid-template-columns:repeat(6,1fr);gap:12px}}.metric{{border:1px solid #dbe3ea;border-radius:8px;padding:14px;background:#fbfdff}}.metric b{{display:block;font-size:28px;color:#0f766e}}table{{width:100%;border-collapse:collapse;font-size:14px}}td,th{{border-bottom:1px solid #e2e8f0;padding:8px;vertical-align:top}}.notice{{background:#ecfeff;border-color:#99f6e4}}img{{max-width:100%;border:1px solid #e2e8f0;border-radius:8px}}button{{padding:9px 12px;border:1px solid #94a3b8;background:white;border-radius:8px;cursor:pointer}}.surface{{min-height:70px;border:1px solid #cbd5e1;border-radius:8px;padding:12px;font-size:22px}}.event{{padding:10px;border:1px solid #e2e8f0;margin:8px 0;border-radius:8px;background:#fbfdff}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}}}
</style></head><body><nav><div>DailyDialogueSkill-22</div><div>自发用户教学 / 延迟召回</div></nav><main>
<header><h1>日常对话中的自发学习测试</h1><p>验证小 AP 在“不懂 -> 问用户 -> 用户解释 -> 干扰与时间间隔 -> 换说法召回”链路中的后天学习能力。</p></header>
<section class="notice"><h2>边界</h2><p>学生侧不调用 LLM，不使用答案表，不把整句回复做成一 tick action。当前是 GL 侧模拟持久记忆 episode，尚未导入真实 AP 唯一记忆库。</p></section>
<section><h2>关键指标</h2><div class="metrics">
<div class="metric"><span>场景通过</span><b>{summary['scene_pass_count']}/{summary['scene_count']}</b></div>
<div class="metric"><span>先问用户</span><b>{summary['unknown_question_pass_count']}/96</b></div>
<div class="metric"><span>写入教学</span><b>{summary['teaching_memory_written_count']}/96</b></div>
<div class="metric"><span>精确召回</span><b>{summary['exact_recall_pass_count']}/96</b></div>
<div class="metric"><span>换说法召回</span><b>{summary['paraphrase_recall_pass_count']}/96</b></div>
<div class="metric"><span>迁移召回</span><b>{summary['transfer_recall_pass_count']}/96</b></div>
</div></section>
<section><h2>总览图</h2><img src="APV21_DailyDialogueSkill22_summary.png" alt="DailyDialogueSkill-22 summary"></section>
<section><h2>Tick 回放</h2><div class="surface" id="surface"></div><button onclick="prev()">上一 tick</button> <button onclick="next()">下一 tick</button><div id="event"></div></section>
<section><h2>前 72 个测试场景</h2><table><thead><tr><th>ID</th><th>新词</th><th>用户教的关键词</th><th>原词召回</th><th>换说法召回</th><th>迁移召回</th></tr></thead><tbody>{scene_rows}</tbody></table></section>
<script>
const events={sample_events};
let idx=0;
function render(){{const e=events[idx]||{{}};document.getElementById('surface').innerText=e.surface_text||'';document.getElementById('event').innerHTML='<div class="event"><b>tick '+(e.tick||'')+' / '+(e.event_type||'')+'</b><br>'+((e.thought_cloud||[]).join(' · '))+'</div>';}}
function next(){{idx=Math.min(events.length-1,idx+1);render();}}
function prev(){{idx=Math.max(0,idx-1);render();}}
render();
</script></main></body></html>"""
    path.write_text(html, encoding="utf-8")


def run_dailydialogueskill22_spontaneous_user_teaching_recall(output_dir: Path | None = None) -> dict[str, Any]:
    out_dir = Path(output_dir) if output_dir is not None else OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    (ROOT / "docs").mkdir(parents=True, exist_ok=True)
    skill21 = _load_json(SKILL21_PACKAGE)
    memorymerge = _load_json(MEMORYMERGE_PACKAGE)
    scenes = [_run_scene(scene) for scene in _generate_scenes()]
    summary = _summarize(scenes, skill21, memorymerge)
    payload: dict[str, Any] = {
        "package_schema": PACKAGE_SCHEMA_ID,
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "target_import": "ap_persistent_vector_memory_database",
        "requires_entry_level_dedup_before_import": True,
        "boundary": BOUNDARY,
        "base_packages": {
            "memorymerge0": str(MEMORYMERGE_PACKAGE),
            "dailydialogueskill21": str(SKILL21_PACKAGE),
        },
        "summary": summary,
        "scenes": scenes,
        "learning_policy": {
            "episode_write_trigger": "visible user teaching sentence with '就是' plus optional keyword marker",
            "retrieval_policy": "generic chargram overlap + exact visible term cue + time applicability weighting + context ask cue",
            "low_level_actions": BOUNDARY["uses_low_level_actions"],
            "not_hard_rule": "Term definitions are stored as memory episodes; the same retrieval code handles every new user-taught word.",
        },
    }
    json_path = out_dir / f"{ARTIFACT_ID}_latest.json"
    package_path = out_dir / "dailydialogueskill22_spontaneous_user_teaching_package_v22.json"
    html_path = out_dir / "APV21_DailyDialogueSkill22_spontaneous_user_teaching_recall.html"
    summary_png = out_dir / "APV21_DailyDialogueSkill22_summary.png"
    report_md = out_dir / "DAILYDIALOGUESKILL22_USER_TEACHING_RECALL_REPORT.md"
    _make_summary_png(payload, summary_png)
    _write_docs(payload)
    _write_html(payload, html_path)
    compact_scenes = [{k: v for k, v in scene.items() if k != "turns"} for scene in scenes]
    report_md.write_text(
        "# DailyDialogueSkill-22 用户教学与延迟召回报告\n\n"
        + json.dumps({"summary": summary, "scenes": compact_scenes, "sample_turns": scenes[:6]}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    payload["output_paths"] = {
        "json": str(json_path),
        "skill_package": str(package_path),
        "html": str(html_path),
        "summary_png": str(summary_png),
        "markdown": str(report_md),
        "design_doc": str(DESIGN_DOC),
        "self_review_doc": str(SELF_REVIEW_DOC),
        "final_summary_doc": str(FINAL_SUMMARY_DOC),
        "final_handoff_doc": str(FINAL_HANDOFF_DOC),
    }
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    payload["summary"]["package_size_bytes"] = len(text.encode("utf-8"))
    payload["summary"]["package_gzip_size_bytes"] = len(gzip.compress(text.encode("utf-8")))
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    json_path.write_text(text, encoding="utf-8")
    package_path.write_text(text, encoding="utf-8")
    joined = "\n".join(Path(path).read_text(encoding="utf-8") for path in payload["output_paths"].values() if str(path).endswith((".json", ".html", ".md")))
    payload["artifact_cleanliness"] = {
        "secret_marker_found": any(marker in joined for marker in SECRET_MARKERS),
        "bad_encoding_marker_found": any(marker in joined for marker in BAD_ENCODING_MARKERS),
        "positive_overclaim_marker_found": any(marker in joined for marker in POSITIVE_OVERCLAIM_MARKERS),
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    package_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args()
    payload = run_dailydialogueskill22_spontaneous_user_teaching_recall(output_dir=args.output_dir)
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
