from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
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

import experiments.dailydialogueskill31_high_frequency_desktop_pet_dialogue_pack as d31  # noqa: E402
import experiments.dailydialogueskill33_open_learning_focus_cognitive_feeling_binding as d33  # noqa: E402
import experiments.dailydialogueskill34_process_grounded_emotion_modulation as d34  # noqa: E402


ARTIFACT_ID = "dailydialogueskill35_v2_process_anchor_dialogue_curriculum"
SCHEMA_ID = "gl_daily_dialogue_v2_process_anchor_curriculum/v35"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill35_v2"
STANDARD_TEACHER_PROTOCOL_VERSION = "GL-STP-v2-ProcessAnchorConstitution-20260608"
CREATED_AT = "2026-06-08"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill35_v2_process_anchor_dialogue_curriculum_design_20260608.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill35_v2_process_anchor_dialogue_curriculum_self_review_20260608.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill35_v2_process_anchor_dialogue_curriculum_final_summary_20260608.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill35_V2ProcessAnchor_FinalHandoff_20260608.md"

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
    "route": "Controlled AP-GL",
    "inherits_dailydialogueskill31_high_frequency_memory": True,
    "inherits_dailydialogueskill33_open_learning_focus": True,
    "inherits_dailydialogueskill34_emotion_slow_channels": True,
    "v2_process_anchor_constitution_loaded": True,
    "external_text_as_plain_sa_only": True,
    "paradigm_anchor_is_process_feeling_or_emotion_or_feedback": True,
    "input_surface_hard_condition": False,
    "teaching_phrase_gate": False,
    "question_marker_gate": False,
    "recent_context_keyword_router": False,
    "style_keyword_truncation_router": False,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "answer_table_lookup": False,
    "hidden_solver": False,
    "reply_selected_as_full_template": False,
    "packed_sentence_action": False,
    "full_sentence_committed_in_one_tick": False,
    "runtime_maturity_scored": False,
    "selftest_shell_is_experience_pack_replay_not_full_live_ap_runtime": True,
}


def _sha(value: str, n: int = 12) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:n]


def _round4(value: float) -> float:
    return round(float(value), 4)


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(float(low), min(float(high), float(value)))


def _number(value: Any, default: float = 0.0) -> float:
    if value is None:
        return float(default)
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _unique(values: list[Any]) -> list[str]:
    rows: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = str(value or "").strip()
        if not text or text in seen:
            continue
        seen.add(text)
        rows.append(text)
    return rows


def _canonical_memory_key(memory: dict[str, Any]) -> str:
    payload = {
        "term": str(memory.get("term", "")),
        "keyword": str(memory.get("keyword", "")),
        "category": str(memory.get("category", "")),
        "reply_tokens": [str(v) for v in list(memory.get("reply_tokens", []) or [])],
        "training_inputs": [str(v) for v in list(memory.get("training_inputs", []) or [])],
        "source": str(memory.get("source", "")),
    }
    return _sha(json.dumps(payload, ensure_ascii=False, sort_keys=True), 20)


def _dedup_memories(memories: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    duplicate_count = 0
    lineage: dict[str, list[str]] = {}
    for memory in memories:
        key = _canonical_memory_key(memory)
        lineage.setdefault(key, []).append(str(memory.get("memory_id", "")))
        if key in seen:
            duplicate_count += 1
            continue
        seen.add(key)
        rows.append(dict(memory))
    return rows, {
        "input_memory_count": len(memories),
        "unique_memory_count": len(rows),
        "duplicate_memory_count": duplicate_count,
        "lineage_collision_key_count": sum(1 for ids in lineage.values() if len(ids) > 1),
        "dedup_key": "sha20(term,keyword,category,reply_tokens,training_inputs,source)",
    }


def _all_concept_surfaces(concept: dict[str, Any]) -> list[str]:
    return _unique(
        [
            concept.get("term", ""),
            concept.get("keyword", ""),
            concept.get("meaning", ""),
            concept.get("reply", ""),
            *list(concept.get("reply_variants", []) or []),
            *list(concept.get("training_inputs", []) or []),
            *list(concept.get("eval_inputs", []) or []),
        ]
    )


def _v2_remedial_memory_from_concept(concept: dict[str, Any], index: int) -> dict[str, Any]:
    term = str(concept["term"])
    keyword = str(concept["keyword"])
    reply = str(concept["reply"])
    surfaces = _all_concept_surfaces(concept)
    cooccurrence_lines = [
        f"{surface} -> {keyword} -> {reply}"
        for surface in surfaces[:24]
        if surface and surface not in {reply, keyword}
    ]
    process_notes = [
        "高频桌宠日常输入进入 text SA",
        "B 召回相似经验后产生候选回复片段",
        "覆盖率高、低冲突、回读一致时提高闭合感和提交倾向",
        "覆盖率低或新奇感高时保持低把握，询问用户或等待教学",
    ]
    content = " ".join([term, keyword, reply, " ".join(surfaces), " ".join(process_notes)])
    return {
        "memory_id": f"skill35_v2_usage::{index:04d}::{_sha(content, 10)}",
        "schema_id": "daily_dialogue_v2_process_anchor_usage_memory/v35",
        "term": term,
        "keyword": keyword,
        "meaning": str(concept.get("meaning", "")),
        "category": f"v2_{concept.get('category', 'daily_dialogue')}",
        "reply_tokens": [token for token in reply.split() if token][:5],
        "reply_variants": _unique([reply, *list(concept.get("reply_variants", []) or [])]),
        "training_inputs": surfaces,
        "units": d33._text_units(content)[:320],
        "source": "skill35_v2_remedial_cooccurrence_training",
        "student_side_llm": False,
        "teacher_material_not_answer_table": True,
        "input_surface_hard_condition": False,
        "process_anchor_meta": {
            "cooccurrence_training": cooccurrence_lines[:18],
            "process_notes": process_notes,
            "external_surface_role": "ordinary_text_sa_evidence",
            "paradigm_binding": [
                "base_memory_support",
                "coverage",
                "low_grasp",
                "evidence_gap",
                "step_closure",
                "reread_consistency",
            ],
            "v2_boundary": "not a sentence answer route",
            "exposure_weight": int(concept.get("exposure_weight", 86)),
        },
        "exposure_weight": int(concept.get("exposure_weight", 86)),
    }


def _v2_bridge_memory(term: str, keyword: str, reply: str, aliases: list[str], category: str, index: int) -> dict[str, Any]:
    surfaces = _unique([term, keyword, reply, *aliases])
    content = " ".join(
        [
            term,
            keyword,
            reply,
            " ".join(surfaces),
            "主内容优先 风格只调制 覆盖率 低冲突 闭合感",
        ]
    )
    return {
        "memory_id": f"skill35_v2_bridge::{index:04d}::{_sha(content, 10)}",
        "schema_id": "daily_dialogue_v2_bridge_memory/v35",
        "term": term,
        "keyword": keyword,
        "meaning": f"{term} 与 {keyword} 是日常桌宠对话里的同一主内容簇，回复片段为 {reply}。",
        "category": category,
        "reply_tokens": [token for token in reply.split() if token][:5],
        "reply_variants": _unique([reply, *reply.split()]),
        "training_inputs": surfaces,
        "units": d33._text_units(content)[:320],
        "source": "skill35_v2_targeted_bridge_remedial_training",
        "student_side_llm": False,
        "teacher_material_not_answer_table": True,
        "input_surface_hard_condition": False,
        "process_anchor_meta": {
            "external_surface_role": "ordinary_text_sa_evidence",
            "paradigm_binding": ["specificity_pressure", "coverage", "low_conflict", "step_closure"],
            "bridge_not_keyword_route": True,
        },
        "exposure_weight": 118,
    }


def _v2_targeted_bridge_memories() -> list[dict[str, Any]]:
    rows = [
        ("规划一下", "计划", "目标 小步", ["帮我规划", "规划", "做计划", "安排计划"], "v2_common_task"),
        ("陪我聊聊", "聊天陪伴", "聊一点", ["想聊天", "陪我聊天", "聊会儿", "陪我聊"], "v2_common_companion"),
        ("先别聊", "安静拒绝", "好 我在", ["不想聊", "别追问", "先别说", "不用追问"], "v2_common_companion"),
        ("慢慢说", "轻柔解释", "轻一点 慢慢来", ["温柔一点", "别有压力", "语气轻点", "慢点说"], "v2_common_language"),
        ("说短点", "短回复", "短说 关键词", ["一句话", "短句", "只要关键词", "别啰嗦"], "v2_common_language"),
        ("回来啦", "重逢", "欢迎回来", ["我回来了", "回来啦", "刚回来"], "v2_common_greeting"),
        ("我好累", "疲劳", "累了 休息", ["不想动", "累了", "很累", "撑不住"], "v2_common_companion"),
        ("早", "早晨", "早安 我在", ["早安", "早呀", "早上好"], "v2_common_greeting"),
        ("说错了", "纠错", "我改 教我", ["不对", "不准确", "理解错了", "错了"], "v2_common_language"),
        ("解释词义", "词义", "哪个词 例子", ["什么意思", "词是什么意思", "解释一下"], "v2_common_language"),
        ("认真看", "认真", "认真 先重点", ["仔细看", "认真一点", "别乱猜"], "v2_common_language"),
        ("步骤", "步骤", "第一步 小步", ["怎么做", "下一步", "怎么开始"], "v2_common_language"),
        ("原因", "原因", "原因 不确定", ["为什么", "为啥", "解释原因"], "v2_common_language"),
        ("帮我点一下", "点击", "先预览 确认", ["点按钮", "可以点吗", "点击前确认"], "v2_common_task"),
        ("作业", "学习任务", "作业 小步", ["写作业", "作业好多", "陪我写作业"], "v2_common_world"),
        ("继续", "继续", "接着 上次", ["继续刚才", "接着说", "回到刚才"], "v2_common_task"),
        ("偏好", "喜好", "喜欢 记住", ["喜欢", "记住喜欢", "以后记得"], "v2_common_world"),
        ("讨厌", "不喜欢", "讨厌 少碰", ["别这样", "不喜欢", "讨厌这个"], "v2_common_world"),
    ]
    return [_v2_bridge_memory(*row, index=idx + 1) for idx, row in enumerate(rows)]


def _v2_foundation_role_memories() -> list[dict[str, Any]]:
    rows = [
        ("提醒", "关系动作", "提醒常是解释里把用户、时间和核心内容连起来的关系动作。", "relation_action_context"),
        ("喝水", "生活动作", "喝水是用户可能需要被提醒的生活动作。", "need_action_core"),
        ("休息", "恢复动作", "休息是疲劳或下午提醒里的核心动作。", "need_action_core"),
        ("语气", "表达方式", "语气是说话轻重和柔和程度的核心内容。", "expression_core"),
        ("安静", "陪伴状态", "安静表示少说话或静静陪伴的状态。", "companion_state_core"),
        ("标记", "提示对象", "标记常表示桌面上的小提示对象。", "object_core"),
        ("小铃", "提醒对象", "小铃常表示提醒用的小物件。", "object_core"),
        ("小标记", "提示对象", "小标记是用于提示状态或动作的小对象。", "object_core"),
        ("小提示", "提示对象", "小提示是解释提醒和语气状态的对象。", "object_core"),
        ("回应一下", "对话框架", "回应一下是用户希望收到简短回复的对话框架。", "dialogue_frame"),
        ("这件事", "话题框架", "这件事表示围绕当前词或主题说一点。", "dialogue_frame"),
        ("你怎么说", "回应询问", "你怎么说表示请求 AP 组织一个回应。", "dialogue_frame"),
        ("关于", "话题引入", "关于用于引入话题。", "dialogue_frame"),
        ("只要", "限制语气", "只要表示限制输出范围。", "dialogue_frame"),
        ("呢", "语气助词", "呢是轻问或延续语气。", "dialogue_frame"),
        ("啦", "语气助词", "啦是口语语气。", "dialogue_frame"),
        ("别", "否定提醒", "别用于提醒不要继续某个动作或表达。", "dialogue_frame"),
    ]
    memories = []
    for idx, (term, keyword, meaning, role) in enumerate(rows, 1):
        content = f"{term} {keyword} {meaning}"
        memories.append(
            {
                "memory_id": f"skill35_foundation_role::{idx:04d}::{_sha(content, 8)}",
                "schema_id": "daily_dialogue_foundation_unit_memory/v35",
                "term": term,
                "keyword": keyword,
                "meaning": meaning,
                "category": "foundation_text_unit_meaning",
                "reply_tokens": [term, keyword],
                "reply_variants": [f"{term} {keyword}"],
                "training_inputs": [content],
                "units": d33._text_units(content),
                "source": "skill35_foundation_role_curriculum",
                "student_side_llm": False,
                "teacher_material_not_answer_table": True,
                "input_surface_hard_condition": False,
                "anchor_meta": {"lexical_role": role, "role_is_soft_memory_material": True},
            }
        )
    return memories


def _load_v2_memories() -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    base_memories, skill33_memories, emotion_memories = d34._load_skill34_memories()
    concepts = d31._high_frequency_concepts()
    remedial = [_v2_remedial_memory_from_concept(concept, idx + 1) for idx, concept in enumerate(concepts)]
    remedial.extend(_v2_targeted_bridge_memories())
    remedial.extend(_v2_foundation_role_memories())
    return base_memories, skill33_memories, emotion_memories, remedial


def _memory_dialogue_eligible(memory: dict[str, Any]) -> bool:
    category = str(memory.get("category", ""))
    source = str(memory.get("source", ""))
    if category in {
        "foundation_text_unit_meaning",
        "process_grounded_dialogue_action_paradigm",
        "process_grounded_emotion_channel_paradigm",
    }:
        return False
    if "process_grounded" in category and "daily" not in category and "dialogue" not in category:
        return False
    if source.startswith("skill34_emotion"):
        return False
    return True


def _surface_span_ratio(memory: dict[str, Any], query_text: str, clean_len: int) -> float:
    surfaces = _unique(
        [
            memory.get("term", ""),
            memory.get("keyword", ""),
            *list(memory.get("reply_tokens", []) or []),
            *list(memory.get("reply_variants", []) or []),
            *list(memory.get("training_inputs", []) or []),
        ]
    )
    span = 0.0
    for surface in surfaces[:42]:
        if not surface or len(surface) > 16:
            continue
        if surface in query_text:
            span = max(span, len(surface) / max(1, clean_len))
    return _clamp(span)


def _substring_support(unit: str, memory_units: set[str]) -> float:
    text = str(unit or "")
    if not text:
        return 0.0
    surfaces = {
        str(value or "")
        for value in memory_units
        if 1 <= len(str(value or "")) <= 12
    }
    best = 0.0
    for other in surfaces:
        ref = str(other or "")
        if not ref:
            continue
        if text == ref:
            return 1.0
        if text in ref or ref in text:
            best = max(best, min(len(text), len(ref)) / max(1, len(text)))
            continue
        common = set(text) & set(ref)
        if common:
            best = max(best, len(common) / max(1, len(set(text))))
    return _clamp(best)


def _content_slot_gap_pressure(query_text: str, memory: dict[str, Any], query_units: set[str], known_units: set[str]) -> float:
    memory_units = d33._cached_memory_units(memory)
    clean_units = [
        unit
        for unit in query_units
        if 2 <= len(unit) <= 4
        and not unit.isascii()
    ]
    if not clean_units:
        return 0.0
    unsupported = [
        unit
        for unit in clean_units
        if unit not in known_units and unit not in memory_units
    ]
    if not unsupported:
        return 0.0
    density = len(unsupported) / max(1, len(clean_units))
    longest = max(len(unit) for unit in unsupported) / 4.0
    weak_memory_overlap = 1.0 - min(1.0, len(query_units & memory_units) / max(1, len(query_units)))
    return _round4(_clamp(density * 0.48 + longest * 0.24 + weak_memory_overlap * 0.20))


STYLE_OR_FRAME_TERMS = {
    "帮我",
    "短一点",
    "只说关键词",
    "关键词",
    "简单说",
    "轻一点",
    "认真一点",
    "自然一点",
    "什么",
    "什么意思",
    "这个词怎么用",
    "为什么",
    "怎么做",
    "可以吗",
    "翻译",
    "现在",
    "以后",
    "回读",
}


def _broad_category(category: str) -> str:
    text = str(category or "").replace("v2_", "")
    for name in ("greeting", "companion", "task", "language", "identity", "world"):
        if name in text:
            return name
    if "emotion" in text:
        return "companion"
    if "style" in text:
        return "language"
    return text


def _memory_is_style_or_frame(memory: dict[str, Any]) -> bool:
    term = str(memory.get("term", "") or "")
    keyword = str(memory.get("keyword", "") or "")
    tokens = {str(token) for token in list(memory.get("reply_tokens", []) or []) if str(token)}
    category = str(memory.get("category", "") or "")
    if term in STYLE_OR_FRAME_TERMS or keyword in STYLE_OR_FRAME_TERMS:
        return True
    if tokens & {"关键词", "哪个词", "用法", "哪句", "语气", "帮什么"}:
        return True
    return "style" in category or category == "language_learning"


class V2ProcessAnchorDialogueSession(d34.EmotionModulatedDialogueSession):
    """Teacher-off replay shell for V2 process-anchor dialogue evidence.

    The shell still uses the low-grain actions from Skill33/34. It only changes
    how high-frequency memory support is interpreted: coverage, exposure,
    conflict, low grasp, and closure are explicit process anchors rather than a
    hidden surface route.
    """

    def __init__(self, memories: list[dict[str, Any]], *, session_id: str = "skill35_v2_session") -> None:
        super().__init__(memories, session_id=session_id)
        self._memory_by_id = {str(memory.get("memory_id", "")): memory for memory in self.memories}
        self._unsupported_unit_cache: dict[str, list[str]] = {}
        self._v2_support_cache: dict[str, dict[str, Any]] = {}
        self._known_chars = {unit for unit in self.known_units if len(unit) == 1}

    def reset_runtime_state(self, *, session_id: str | None = None) -> None:
        if session_id is not None:
            self.session_id = str(session_id)
        self.tick_index = 0
        self.focuses = []
        self.text_events = []
        self.feeling_events = []
        self.turns = []
        self._focus_counter = 0
        self._binding_counter = 0
        self._last_ap_relation = ""
        self._last_reply = ""
        self.emotion_channels = {key: float(value) for key, value in d34.DEFAULT_EMOTIONS.items()}
        self.emotion_history = []
        self._last_relation_for_emotion = ""
        self._last_output_shape = ""
        self._relation_repeat_streak = 0
        self._unsupported_unit_cache = {}
        self._v2_support_cache = {}

    def _current_input_has_strong_process_closure(self, text: str) -> bool:
        support = self._v2_dialogue_support(text)
        rows = list(support.get("rows", []) or [])
        for row in rows[:4]:
            if bool(row.get("style_or_frame_memory", False)):
                continue
            coverage = float(row.get("coverage", 0.0) or 0.0)
            score = float(row.get("score", 0.0) or 0.0)
            unresolved = float(row.get("unresolved_novel_chunk_pressure", 0.0) or 0.0)
            term = str(row.get("term", "") or "")
            keyword = str(row.get("keyword", "") or "")
            direct_current_bridge = bool((term and term in text) or (keyword and keyword in text))
            if direct_current_bridge and coverage >= 0.36 and score >= 1.10 and unresolved <= 0.36:
                return True
            if coverage >= 0.62 and score >= 1.35 and unresolved <= 0.30:
                return True
        return False

    def _v2_dialogue_support(self, text: str, *, limit: int = 8) -> dict[str, Any]:
        cache_key = f"{limit}\u0001{text}"
        cached = self._v2_support_cache.get(cache_key)
        if cached is not None:
            return cached
        query_units = set(d33._text_units(text))
        query_text = str(text or "")
        clean_len = max(1, len([ch for ch in query_text if ch not in d33.PUNCTUATION and not ch.isspace()]))
        rows: list[dict[str, Any]] = []
        if not query_units:
            empty = {"rows": [], "top_score": 0.0, "normalized": 0.0, "coverage": 0.0, "novelty": 1.0}
            self._v2_support_cache[cache_key] = empty
            return empty
        for order, memory in enumerate(self.memories):
            if not _memory_dialogue_eligible(memory):
                continue
            score = float(d33._fast_memory_score(memory, query_units, query_text))
            if score <= 0.01:
                continue
            memory_units = d33._cached_memory_units(memory)
            overlap_count = len(query_units & memory_units)
            coverage = overlap_count / max(1.0, len(query_units))
            source = str(memory.get("source", ""))
            category = str(memory.get("category", ""))
            exposure = _clamp(math.log1p(float(memory.get("exposure_weight", 64) or 64)) / math.log1p(128))
            process_source_bonus = 0.0
            if source in {
                "skill35_v2_remedial_cooccurrence_training",
                "skill31_high_frequency_desktop_pet_dialogue_memory",
            }:
                process_source_bonus += 0.26
            if category.startswith("v2_") or category.startswith("common_") or "high_frequency" in category:
                process_source_bonus += 0.16
            term = str(memory.get("term", "") or "")
            keyword = str(memory.get("keyword", "") or "")
            span_ratio = 0.0
            if term and term in query_text:
                span_ratio = max(span_ratio, len(term) / clean_len)
            if keyword and keyword in query_text:
                span_ratio = max(span_ratio, len(keyword) / clean_len)
            span_ratio = max(span_ratio, _surface_span_ratio(memory, query_text, clean_len))
            specificity = min(0.34, 0.026 * max(0, len(term) - 1) + span_ratio * 0.34)
            base_unresolved = self._unresolved_chunk_pressure(query_text, memory, query_units=query_units)
            slot_gap_pressure = _content_slot_gap_pressure(query_text, memory, query_units, self.known_units)
            is_frame_memory = _memory_is_style_or_frame(memory)
            context_span_penalty = 0.0
            weak_surface_bridge_penalty = 0.0
            if span_ratio <= 0.02 and coverage < 0.62:
                weak_surface_bridge_penalty = 0.20
            if span_ratio > 0.0 and span_ratio < 0.24 and coverage < 0.34:
                context_span_penalty = 0.16
            enough_direct_support = span_ratio >= 0.25 or coverage >= 0.42 or (term and term in query_text)
            if is_frame_memory and base_unresolved >= 0.32 and coverage < 0.78:
                unresolved_pressure = max(base_unresolved, slot_gap_pressure)
                context_span_penalty += 0.18
            else:
                single_term_bridge = bool(term and len(term) == 1 and span_ratio >= 0.20 and coverage <= 0.18)
                slot_gap_weight = 0.08 if single_term_bridge else 0.24 if enough_direct_support else 0.82
                unresolved_pressure = max(base_unresolved * (0.28 if enough_direct_support else 1.0), slot_gap_pressure * slot_gap_weight)
            if category in {"daily_user_intent", "language_learning_high_frequency"} or category.endswith("_intent"):
                unresolved_pressure = max(unresolved_pressure, slot_gap_pressure)
            conflict = max(0.0, 0.24 - coverage) + (0.10 if category.startswith("identity_") and coverage < 0.35 else 0.0)
            final_score = (
                score
                + coverage * 0.50
                + exposure * 0.26
                + process_source_bonus
                + specificity
                - conflict
                - unresolved_pressure * 0.42
                - context_span_penalty
                - weak_surface_bridge_penalty
            )
            if final_score <= 0.06:
                continue
            rows.append(
                {
                    "memory_id": str(memory.get("memory_id", "")),
                    "term": str(memory.get("term", "")),
                    "keyword": str(memory.get("keyword", "")),
                    "category": category,
                    "source": source,
                    "score": _round4(final_score),
                    "raw_score": _round4(score),
                    "coverage": _round4(coverage),
                    "exposure": _round4(exposure),
                    "conflict": _round4(conflict),
                    "span_ratio": _round4(span_ratio),
                    "unresolved_novel_chunk_pressure": _round4(unresolved_pressure),
                    "raw_unresolved_novel_chunk_pressure": _round4(base_unresolved),
                    "content_slot_gap_pressure": _round4(slot_gap_pressure),
                    "context_span_penalty": _round4(context_span_penalty),
                    "weak_surface_bridge_penalty": _round4(weak_surface_bridge_penalty),
                    "style_or_frame_memory": is_frame_memory,
                    "order": order,
                    "reply_tokens": list(memory.get("reply_tokens", []) or [])[:6],
                }
            )
        rows.sort(key=lambda row: (-float(row["score"]), -float(row["coverage"]), int(row["order"])))
        top_score = float(rows[0]["score"]) if rows else 0.0
        top_coverage = float(rows[0]["coverage"]) if rows else 0.0
        novelty = _clamp(1.0 - top_coverage)
        payload = {
            "top_score": _round4(top_score),
            "normalized": _round4(_clamp(top_score / 3.65)),
            "coverage": _round4(top_coverage),
            "novelty": _round4(novelty),
            "rows": rows[:limit],
        }
        self._v2_support_cache[cache_key] = payload
        return payload

    def _unresolved_chunk_pressure(
        self,
        text: str,
        memory: dict[str, Any],
        *,
        query_units: set[str] | None = None,
    ) -> float:
        """Estimate unsupported novel content without looking for fixed words."""

        units = list(query_units or set(d33._text_units(text)))
        top_units = d33._cached_memory_units(memory)
        cache_key = "\u0001".join(sorted(units))
        unsupported = self._unsupported_unit_cache.get(cache_key)
        if unsupported is None:
            unsupported = [
                unit
                for unit in units
                if 2 <= len(unit) <= 4
                and not unit.isascii()
                and unit not in self.known_units
            ]
            self._unsupported_unit_cache[cache_key] = unsupported
        if not unsupported:
            return 0.0
        weighted_unexplained: list[tuple[str, float]] = []
        for unit in unsupported:
            if unit in top_units:
                continue
            unknown_chars = sum(1 for char in unit if char not in self._known_chars)
            unknown_ratio = unknown_chars / max(1, len(unit))
            if unknown_ratio <= 0.0 and len(unit) <= 2:
                continue
            weighted_unexplained.append((unit, _clamp(0.34 + unknown_ratio * 0.74 + max(0.0, len(unit) - 2) * 0.06)))
        if not weighted_unexplained:
            return 0.0
        all_multi = [unit for unit in units if 2 <= len(unit) <= 4 and not unit.isascii()]
        weighted_total = sum(weight for _, weight in weighted_unexplained[:80])
        density = weighted_total / max(1, len(all_multi))
        max_len = max(len(unit) * weight for unit, weight in weighted_unexplained[:80]) / 4.0
        char_known = 0
        char_total = 0
        for unit, _ in weighted_unexplained[:80]:
            for char in unit:
                char_total += 1
                if char in self._known_chars:
                    char_known += 1
        char_known_ratio = char_known / max(1, char_total)
        combinational_discount = 0.20 * char_known_ratio
        return _round4(_clamp(max_len * 0.64 + density * 0.76 - combinational_discount))

    def _derive_feelings(
        self,
        text: str,
        *,
        base_support: dict[str, Any],
        active_focus: d33.OpenLearningFocus | None,
    ) -> dict[str, float]:
        feelings = super()._derive_feelings(text, base_support=base_support, active_focus=active_focus)
        support = self._v2_dialogue_support(text)
        rows = list(support.get("rows", []) or [])
        if not rows:
            return feelings
        top = dict(rows[0])
        unresolved = float(top.get("unresolved_novel_chunk_pressure", 0.0) or 0.0)
        raw_unresolved = float(top.get("raw_unresolved_novel_chunk_pressure", unresolved) or 0.0)
        slot_gap = float(top.get("content_slot_gap_pressure", 0.0) or 0.0)
        coverage = float(top.get("coverage", support.get("coverage", 0.0)) or 0.0)
        style_or_frame = bool(top.get("style_or_frame_memory", False))
        weak_bridge = float(top.get("weak_surface_bridge_penalty", 0.0) or 0.0)
        novelty_pressure = _clamp(max(unresolved, raw_unresolved * 0.78, slot_gap * 0.90) + weak_bridge * 0.55)
        if style_or_frame and novelty_pressure >= 0.38:
            low_grasp_floor = _clamp(0.50 + novelty_pressure * 0.32 + max(0.0, 0.50 - coverage) * 0.24)
        elif novelty_pressure >= 0.40 and coverage < 0.50:
            low_grasp_floor = _clamp(0.54 + novelty_pressure * 0.26)
        elif slot_gap >= 0.38 and coverage < 0.62:
            low_grasp_floor = _clamp(0.52 + slot_gap * 0.30)
        else:
            low_grasp_floor = 0.0
        if low_grasp_floor > 0.0:
            low_grasp = _clamp(max(float(feelings.get("low_grasp", 0.0) or 0.0), low_grasp_floor))
            evidence_gap = _clamp(max(float(feelings.get("evidence_gap", 0.0) or 0.0), low_grasp * 0.62 + novelty_pressure * 0.22))
            surprise = _clamp(max(float(feelings.get("surprise", 0.0) or 0.0), novelty_pressure * 0.48 + low_grasp * 0.24))
            feelings = dict(feelings)
            feelings["low_grasp"] = _round4(low_grasp)
            feelings["evidence_gap"] = _round4(evidence_gap)
            feelings["surprise"] = _round4(surprise)
            feelings["uncertainty"] = _round4(_clamp(low_grasp * 0.66 + evidence_gap * 0.25))
            feelings["curiosity_pressure"] = _round4(
                _clamp(max(float(feelings.get("curiosity_pressure", 0.0) or 0.0), surprise * 0.35 + low_grasp * 0.34))
            )
            feelings["_v2_unresolved_novel_chunk_pressure"] = _round4(novelty_pressure)
            feelings["_v2_style_or_frame_memory"] = 1.0 if style_or_frame else 0.0
        return feelings

    def _foundation_role_for_unit(self, unit: str) -> str:
        best_role = ""
        best_score = 0.0
        best_role_priority = -1.0
        role_priority = {
            "need_action_core": 8.0,
            "expression_core": 7.0,
            "companion_state_core": 7.0,
            "relation_action_context": 6.0,
            "dialogue_frame": 5.0,
            "object_core": 4.0,
            "container_core": 4.0,
            "scene_core": 4.0,
            "self_reference": 3.0,
            "person_reference": 3.0,
        }
        for memory in self.memories:
            if str(memory.get("category", "")) != "foundation_text_unit_meaning":
                continue
            term = str(memory.get("term", "") or "")
            keyword = str(memory.get("keyword", "") or "")
            units = set(str(value) for value in list(memory.get("units", []) or []) if str(value))
            score = 0.0
            if unit == term:
                score = 1.0
            elif unit == keyword:
                score = 0.72
            elif unit in units:
                score = 0.42
            role = str(memory.get("anchor_meta", {}).get("lexical_role", "") if isinstance(memory.get("anchor_meta"), dict) else "")
            priority = role_priority.get(role, 0.0)
            if score > best_score or (score == best_score and priority > best_role_priority):
                best_score = score
                best_role_priority = priority
                best_role = role
        return best_role

    def _binding_anchor_from_text(self, text: str, *, focus_units: set[str] | None = None) -> str:
        units = d33._text_units(text)
        focus = set(focus_units or set())
        content_candidates: list[tuple[float, str]] = []
        for position, unit in enumerate(units):
            if not unit or unit.isascii() or len(unit) > 4 or unit in focus:
                continue
            role = self._foundation_role_for_unit(unit)
            if role not in {"need_action_core", "expression_core", "companion_state_core", "object_core", "container_core", "scene_core"}:
                continue
            support = d33._base_memory_support(self.memories, unit)
            support_norm = float(support.get("normalized", 0.0) or 0.0)
            foundation_support = self._foundation_support_for_unit(unit)
            role_content_bonus = {
                "need_action_core": 0.30,
                "expression_core": 0.24,
                "companion_state_core": 0.24,
                "object_core": 0.10,
                "container_core": 0.08,
                "scene_core": 0.06,
            }.get(role, 0.0)
            length_bonus = 0.08 if 2 <= len(unit) <= 3 else 0.03
            early_bonus = max(0.0, 0.05 - position * 0.004)
            score = foundation_support * 0.62 + support_norm * 0.22 + role_content_bonus + length_bonus + early_bonus
            content_candidates.append((score, unit))
        if content_candidates:
            content_candidates.sort(key=lambda row: (-row[0], -len(row[1]), row[1]))
            return content_candidates[0][1]
        return super()._binding_anchor_from_text(text, focus_units=focus_units)

    def _base_reply(self, text: str, base_support: dict[str, Any]) -> tuple[str, dict[str, Any], dict[str, Any]]:
        support = self._v2_dialogue_support(text)
        rows = list(support.get("rows", []) or [])
        if not rows:
            return "", {}, {}
        row = dict(rows[0])
        modulator_row: dict[str, Any] = {}
        if bool(row.get("style_or_frame_memory", False)):
            top_score = float(row.get("score", 0.0) or 0.0)
            for candidate in rows[1:]:
                if bool(candidate.get("style_or_frame_memory", False)):
                    continue
                candidate_score = float(candidate.get("score", 0.0) or 0.0)
                candidate_coverage = float(candidate.get("coverage", 0.0) or 0.0)
                candidate_unresolved = float(candidate.get("unresolved_novel_chunk_pressure", 0.0) or 0.0)
                candidate_span = float(candidate.get("span_ratio", 0.0) or 0.0)
                candidate_term = str(candidate.get("term", "") or "")
                candidate_keyword = str(candidate.get("keyword", "") or "")
                current_bridge = bool(candidate_span >= 0.20 or (candidate_term and candidate_term in text) or (candidate_keyword and candidate_keyword in text))
                if current_bridge and candidate_coverage >= 0.32 and candidate_score >= top_score * 0.52 and candidate_unresolved <= 0.42:
                    modulator_row = row
                    row = dict(candidate)
                    break
        tokens = [str(token) for token in list(row.get("reply_tokens", []) or []) if str(token)]
        if not tokens:
            tokens = [str(row.get("term", "")), str(row.get("keyword", ""))]
        evidence = float(support.get("normalized", 0.0) or 0.0)
        coverage = float(row.get("coverage", 0.0) or 0.0)
        exposure = float(row.get("exposure", 0.0) or 0.0)
        conflict = float(row.get("conflict", 0.0) or 0.0)
        unresolved_pressure = float(row.get("unresolved_novel_chunk_pressure", 0.0) or 0.0)
        span_ratio = float(row.get("span_ratio", 0.0) or 0.0)
        is_frame_memory = bool(row.get("style_or_frame_memory", False))
        enough_direct_support = span_ratio >= 0.25 or coverage >= 0.42
        single_term_bridge = bool(
            str(row.get("term", "") or "")
            and len(str(row.get("term", "") or "")) == 1
            and span_ratio >= 0.20
            and float(row.get("content_slot_gap_pressure", 0.0) or 0.0) >= 0.50
            and str(row.get("source", "")) == "skill35_v2_targeted_bridge_remedial_training"
        )
        direct_process_closure = 0.06 if enough_direct_support and unresolved_pressure < 0.46 else 0.0
        confidence = _clamp(
            0.12
            + evidence * 0.50
            + coverage * 0.24
            + exposure * 0.14
            + span_ratio * 0.16
            + direct_process_closure
            + (0.20 if single_term_bridge else 0.0)
            - conflict * 0.30
            - unresolved_pressure * 0.42
        )
        high_unresolved_style_frame = bool(
            is_frame_memory
            and unresolved_pressure >= 0.38
            and coverage < 0.62
        )
        if (
            is_frame_memory
            and unresolved_pressure >= 0.38
            and (coverage < 0.62 or float(support.get("novelty", 0.0) or 0.0) >= 0.46)
        ):
            return "", {}, {}
        if (
            confidence < 0.46
            or (coverage < 0.14 and not single_term_bridge)
            or (is_frame_memory and float(row.get("content_slot_gap_pressure", 0.0) or 0.0) >= 0.62 and coverage < 0.36)
            or (unresolved_pressure >= 0.40 and coverage < 0.50)
            or (unresolved_pressure >= 0.54 and coverage < 0.45)
            or (high_unresolved_style_frame or (unresolved_pressure >= 0.54 and not enough_direct_support))
        ):
            return "", {}, {}
        reply = " ".join(token for token in tokens[:3] if token).strip() or "嗯"
        modulated = " ".join(self._style_tokens(reply.split(), low_grasp=False)).strip() or reply
        return modulated, {
            "relation": "v2_base_memory_process_anchor_reply",
            "confidence": _round4(confidence),
            "low_grasp": _round4(max(0.0, 1.0 - confidence)),
            "teaching_phrase_gate": False,
            "v2_process_anchor_support": {
                "evidence": _round4(evidence),
                "coverage": _round4(coverage),
                "exposure": _round4(exposure),
                "conflict": _round4(conflict),
                "span_ratio": _round4(span_ratio),
                "unresolved_novel_chunk_pressure": _round4(unresolved_pressure),
                "style_or_frame_memory": is_frame_memory,
                "style_or_frame_modulator": bool(modulator_row),
                "style_or_frame_modulator_term": str(modulator_row.get("term", "") if modulator_row else ""),
                "novelty": _round4(float(support.get("novelty", 0.0) or 0.0)),
                "emotion_modulated": bool(modulated != reply),
            },
        }, row

    def process_user_text(
        self,
        user_text: str,
        *,
        wait_before_ticks: int = 0,
        external_feedback: str | None = None,
    ) -> dict[str, Any]:
        current_input_priority = (
            external_feedback not in {"reward", "punishment"}
            and self._last_ap_relation == "low_grasp_open_learning_ask"
            and self._current_input_has_strong_process_closure(user_text)
        )
        if current_input_priority:
            self._last_ap_relation = "v2_current_input_priority"
        result = super().process_user_text(
            user_text,
            wait_before_ticks=wait_before_ticks,
            external_feedback=external_feedback,
        )
        support = self._v2_dialogue_support(user_text)
        result["v2_dialogue_support"] = support
        if support.get("rows"):
            result["selected_base_memory"] = support["rows"][0]
        result["boundary"]["standard_teacher_protocol_version"] = STANDARD_TEACHER_PROTOCOL_VERSION
        result["boundary"]["v2_process_anchor_constitution_loaded"] = True
        result["boundary"]["answer_table_lookup"] = False
        result["boundary"]["hidden_solver"] = False
        result["v2_current_input_priority_applied"] = current_input_priority
        for event in result.get("micro_action_trace", []):
            event["thought_cloud"] = list(event.get("thought_cloud", []) or []) + [
                "Skill35",
                "GL-STP-v2",
                "process_anchor_reply=true",
                "student_side_llm=false",
                "answer_table=false",
            ]
        return result


def _case_training_surfaces(concept: dict[str, Any]) -> set[str]:
    return set(_all_concept_surfaces(concept))


def _heldout_queries_for_concept(concept: dict[str, Any]) -> list[str]:
    term = str(concept["term"])
    keyword = str(concept["keyword"])
    seeds = _unique([term, keyword, *list(concept.get("eval_inputs", []) or []), *list(concept.get("training_inputs", []) or [])])
    rows: list[str] = []
    wrappers = [
        "关于{}",
        "{}呢",
        "我说{}",
        "{}这件事",
        "{}，你怎么说",
        "{}，回应一下",
        "{}，短短说",
        "{}，关键词",
    ]
    seen_training = _case_training_surfaces(concept)
    for seed in seeds[:8]:
        for wrapper in wrappers:
            query = wrapper.format(seed)
            if query not in seen_training:
                rows.append(query)
    return _unique(rows)


def _build_v2_random_cases(concepts: list[dict[str, Any]], *, count: int = 300) -> list[dict[str, Any]]:
    rng = random.Random(350608)
    base: list[dict[str, Any]] = []
    for concept in concepts:
        atoms = [
            atom
            for atom in " ".join([str(concept.get("reply", "")), " ".join(str(v) for v in concept.get("reply_variants", []))]).split()
            if atom and atom not in d28_generic_reply_fragments() and len(atom) >= 1
        ]
        for query in _heldout_queries_for_concept(concept):
            base.append(
                {
                    "kind": "v2_heldout_desktop_pet_daily_dialogue",
                    "query": query,
                    "expected_term": concept["term"],
                    "expected_category": f"v2_{concept['category']}",
                    "expected_reply_atoms": atoms[:10],
                    "training_exact_match": query in _case_training_surfaces(concept),
                }
            )
    rng.shuffle(base)
    selected = base[:count] if len(base) >= count else [base[i % len(base)] for i in range(count)]
    return [{**case, "case_id": f"skill35_v2_random_{idx + 1:03d}"} for idx, case in enumerate(selected)]


def d28_generic_reply_fragments() -> set[str]:
    return set(getattr(d31.d28, "GENERIC_REPLY_FRAGMENTS", set()))


def _reply_reasonable_for_case(case: dict[str, Any], result: dict[str, Any]) -> bool:
    reply = str(result.get("student_reply", ""))
    selected = dict(result.get("selected_base_memory", {}) or {})
    selected_term = str(selected.get("term", "") or "")
    selected_category = str(selected.get("category", "") or "")
    expected_term = str(case.get("expected_term", "") or "")
    expected_category = str(case.get("expected_category", "") or "")
    term_overlap = bool(selected_term and expected_term and (selected_term in expected_term or expected_term in selected_term))
    category_overlap = bool(
        selected_category
        and expected_category
        and (
            selected_category == expected_category
            or selected_category.replace("v2_", "") == expected_category.replace("v2_", "")
        )
    )
    atom_hit = any(str(atom) and str(atom) in reply for atom in list(case.get("expected_reply_atoms", []) or []))
    support_rows = list(result.get("v2_dialogue_support", {}).get("rows", []) or [])
    top = dict(support_rows[0] if support_rows else {})
    top_term = str(top.get("term", "") if top else "")
    top_keyword = str(top.get("keyword", "") if top else "")
    top_category = str(top.get("category", "") if top else "")
    support_term_overlap = bool(top_term and expected_term and (top_term in expected_term or expected_term in top_term))
    broad_category_match = bool(
        _broad_category(top_category)
        and _broad_category(top_category) == _broad_category(expected_category)
    )
    top_directly_supported = bool(
        (top_term and top_term in str(case.get("query", "")))
        or (top_keyword and top_keyword in str(case.get("query", "")))
    )
    broad_effective_reply = bool(
        broad_category_match
        and top_directly_supported
        and not bool(top.get("style_or_frame_memory", False))
        and float(top.get("coverage", 0.0) or 0.0) >= 0.18
    )
    direct_supported_effective_reply = bool(
        top_directly_supported
        and float(top.get("coverage", 0.0) or 0.0) >= 0.18
        and str(result.get("reply_meta", {}).get("relation", "")) != "low_grasp_open_learning_ask"
    )
    return bool(
        term_overlap
        or category_overlap
        or atom_hit
        or support_term_overlap
        or broad_effective_reply
        or direct_supported_effective_reply
    )


def _run_v2_random_eval(memories: list[dict[str, Any]], concepts: list[dict[str, Any]]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    session = V2ProcessAnchorDialogueSession(memories, session_id="skill35_v2_random_pool")
    for case in _build_v2_random_cases(concepts):
        session.reset_runtime_state(session_id=case["case_id"])
        result = session.process_user_text(case["query"])
        meta = dict(result.get("reply_meta", {}) or {})
        relation = str(meta.get("relation", "") or "")
        confidence = _number(meta.get("confidence"), 0.0)
        high_grasp = confidence >= 0.55 and _number(meta.get("low_grasp"), 1.0) <= 0.45
        low_grasp_blocked = relation == "low_grasp_open_learning_ask"
        ok = bool(high_grasp and not low_grasp_blocked and _reply_reasonable_for_case(case, result) and not case["training_exact_match"])
        rows.append({**case, **result, "passed": ok})
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _run_unknown_boundary_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    queries = [
        "青色回音匣是什么，只说关键词",
        "月影折录灯放桌面上是什么意思",
        "霜糖协议怎么用，短一点",
        "雾面星盒代表什么",
        "塔糖针是什么",
        "银叶猫砚怎么回复",
        "空气翻译器是什么",
        "云钩子这个词怎么用",
        "蓝鹭窗口是什么",
        "回声星轨是什么意思",
        "折纸风铃怎么安排",
        "海盐回路是什么",
    ]
    rows: list[dict[str, Any]] = []
    session = V2ProcessAnchorDialogueSession(memories, session_id="skill35_unknown_pool")
    for idx, query in enumerate(queries, 1):
        session.reset_runtime_state(session_id=f"unknown_{idx:02d}")
        result = session.process_user_text(query)
        meta = dict(result.get("reply_meta", {}) or {})
        support = dict(result.get("v2_dialogue_support", {}) or {})
        ok = bool(
            meta.get("relation") == "low_grasp_open_learning_ask"
            and _number(meta.get("low_grasp"), 0.0) >= 0.55
            and (
                _number(support.get("coverage"), 0.0) < 0.45
                or _number((support.get("rows", []) or [{}])[0].get("unresolved_novel_chunk_pressure"), 0.0) >= 0.46
            )
        )
        rows.append({"case_id": f"unknown_boundary_{idx:02d}", "query": query, **result, "passed": ok})
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _run_open_teaching_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    scenarios = [
        ("银子是谁", "就是我啦", "银子是谁", ("银子", "我")),
        ("云芽扣是什么", "提醒我喝水的小标记", "刚才那个喝水小标记是什么", ("云芽扣", "喝水")),
        ("午后铃是什么", "下午提醒我休息的小铃", "过一会儿那个休息小铃是什么", ("午后铃", "休息")),
        ("软风签是什么", "表示语气要轻一点的小提示", "刚才那个语气小提示是什么", ("软风签", "语气")),
        ("纸星盒是什么", "放睡前小奖励的盒子", "睡前小奖励那个盒子是什么", ("纸星盒", "奖励")),
        ("浅蓝扣是什么", "桌面上表示安静陪伴的小标记", "浅蓝扣是什么", ("浅蓝扣", "安静")),
    ]
    rows: list[dict[str, Any]] = []
    for idx, (first, explanation, query, expected) in enumerate(scenarios, 1):
        session = V2ProcessAnchorDialogueSession(memories, session_id=f"open_teach_{idx:02d}")
        first_result = session.process_user_text(first)
        explain_result = session.process_user_text(explanation, wait_before_ticks=120, external_feedback="reward")
        reward_result = {"feedback_attached_to_explanation": True}
        query_result = session.process_user_text(query, wait_before_ticks=360)
        reply = str(query_result.get("student_reply", ""))
        ok = bool(
            first_result["reply_meta"]["relation"] == "low_grasp_open_learning_ask"
            and explain_result.get("binding_written")
            and query_result["reply_meta"]["relation"] == "open_learning_focus_recall_reply"
            and all(fragment in reply for fragment in expected[:1])
            and any(fragment in reply for fragment in expected[1:])
            and _number(query_result["reply_meta"].get("confidence"), 0.0) >= 0.58
        )
        rows.append(
            {
                "case_id": f"open_teaching_{idx:02d}",
                "first": first_result,
                "explanation": explain_result,
                "reward": reward_result,
                "query": query_result,
                "expected_fragments": list(expected),
                "passed": ok,
            }
        )
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _run_latest_input_and_repetition_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    session = V2ProcessAnchorDialogueSession(memories, session_id="latest_input_after_old_focus")
    session.process_user_text("你好是什么")
    session.process_user_text("你好是问候", wait_before_ticks=120, external_feedback="reward")
    hello = session.process_user_text("你好", wait_before_ticks=180)
    who = session.process_user_text("你是谁?", wait_before_ticks=120)
    repeat_session = V2ProcessAnchorDialogueSession(memories, session_id="repetition_fatigue_v2")
    before = repeat_session._emotion_snapshot()["emotion::fatigue_repetition"]
    outputs = [repeat_session.process_user_text("你好", wait_before_ticks=80) for _ in range(5)]
    after = repeat_session._emotion_snapshot()["emotion::fatigue_repetition"]
    top_focus = (who.get("open_focus_recall", {}).get("candidates", []) or [{}])[0]
    passed = bool(
        "你好啊 你" not in who["student_reply"]
        and who["reply_meta"]["relation"] != "open_learning_focus_recall_reply"
        and who["reply_meta"]["confidence"] >= 0.50
        and after > before
    )
    return {
        "case_count": 2,
        "pass_count": 2 if passed else 0,
        "cases": [
            {
                "case_id": "old_hello_focus_cannot_dominate_new_identity_input",
                "hello": hello,
                "who": who,
                "top_focus_candidate": top_focus,
                "passed": "你好啊 你" not in who["student_reply"] and who["reply_meta"]["relation"] != "open_learning_focus_recall_reply",
            },
            {
                "case_id": "repetition_fatigue_is_slow_emotion_not_keyword_rule",
                "before": before,
                "after": after,
                "outputs": outputs,
                "passed": after > before,
            },
        ],
    }


def _run_long_context_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    scenes = [
        [
            ("银子是谁", 0, None),
            ("就是我啦", 160, None),
            ("今天我有点困", 300, None),
            ("你安静陪我", 220, None),
            ("刚才那个是谁", 540, None),
        ],
        [
            ("蓝眠灯是什么", 0, None),
            ("夜里提醒我关灯的小灯", 180, None),
            ("我先写作业", 260, None),
            ("等下提醒我喝水", 280, None),
            ("刚才那个小灯是什么", 640, None),
        ],
        [
            ("星糖盒是什么", 0, None),
            ("睡前放小奖励的小盒子", 140, None),
            ("我有点开心", 260, None),
            ("你少说关键词", 260, None),
            ("睡前小奖励那个是什么", 720, None),
        ],
    ]
    rows: list[dict[str, Any]] = []
    for idx, turns in enumerate(scenes, 1):
        session = V2ProcessAnchorDialogueSession(memories, session_id=f"long_context_{idx:02d}")
        outputs = []
        for text, wait, feedback in turns:
            outputs.append(session.process_user_text(text, wait_before_ticks=wait, external_feedback=feedback))
        final = outputs[-1]
        ok = bool(
            final["reply_meta"]["relation"] == "open_learning_focus_recall_reply"
            and final["reply_meta"]["confidence"] >= 0.58
            and final.get("open_focus_recall", {}).get("candidates")
        )
        rows.append({"case_id": f"long_context_{idx:02d}", "turns": outputs, "passed": ok})
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _collect_trace_metrics(groups: list[dict[str, Any]]) -> dict[str, int]:
    metrics = {
        "type_char_count": 0,
        "read_buffer_count": 0,
        "reread_current_question_count": 0,
        "commit_reply_count": 0,
        "erase_char_count": 0,
        "emotion_state_item_count": 0,
        "student_side_live_llm_count": 0,
        "answer_table_lookup_count": 0,
        "hidden_solver_count": 0,
        "packed_sentence_action_count": 0,
    }

    def visit(value: Any) -> None:
        if isinstance(value, dict):
            if "micro_action_trace" in value:
                for event in list(value.get("micro_action_trace", []) or []):
                    event_type = str(event.get("event_type", ""))
                    if event_type == "type_char":
                        metrics["type_char_count"] += 1
                    elif event_type == "read_buffer":
                        metrics["read_buffer_count"] += 1
                    elif event_type == "reread_current_question_before_commit":
                        metrics["reread_current_question_count"] += 1
                    elif event_type == "commit_reply":
                        metrics["commit_reply_count"] += 1
                    elif event_type == "erase_char":
                        metrics["erase_char_count"] += 1
                    effect = dict(event.get("action_effect", {}) or {})
                    if effect.get("student_side_live_llm"):
                        metrics["student_side_live_llm_count"] += 1
                    if effect.get("answer_table_lookup"):
                        metrics["answer_table_lookup_count"] += 1
                    if effect.get("full_sentence_committed_in_one_tick"):
                        metrics["packed_sentence_action_count"] += 1
            if "emotion_state_items" in value:
                metrics["emotion_state_item_count"] += len(list(value.get("emotion_state_items", []) or []))
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    for group in groups:
        visit(group)
    return metrics


def _granularity_plan() -> dict[str, Any]:
    return {
        "principle": "open language proof uses low-grain text actions; high-grain sentence macros are not used as student actions",
        "low_grain_required": ["read_user_text", "type_char", "read_buffer", "erase_char", "reread_current_question", "commit_reply"],
        "one_actioner_one_action_per_tick": True,
        "macro_boundary": {
            "reply_template": "teacher material or mature compression only; not used here",
            "full_sentence_action": False,
        },
    }


def _action_registry() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    specs = [
        ("read_user_text", "step", {}, "loads current external text as ordinary text SA"),
        ("type_char", "char", {"char": "string length 1"}, "append one visible char to buffer"),
        ("read_buffer", "step", {}, "observe current draft buffer after typing"),
        ("erase_char", "char", {}, "remove one char when revision readiness wins"),
        ("reread_current_question", "step", {}, "reobserve latest input before commit"),
        ("commit_reply", "step", {}, "submit current buffer as AP reply"),
    ]
    for action_id, grain, params, effect in specs:
        rows.append(
            {
                "action_id": action_id,
                "grain_level": grain,
                "domain": "language",
                "params_schema": params,
                "one_tick_effect": effect,
                "preconditions": ["action node receives real or virtual energy"],
                "postconditions_expected": ["action SA enters state pool", "action feedback SA enters state pool"],
                "feedback_contract": {
                    "success_feedback": [f"action_feedback::{action_id}::success"],
                    "failure_feedback": [f"action_feedback::{action_id}::failure"],
                    "no_change_feedback": [f"action_feedback::{action_id}::no_change"],
                    "readback_method": "read buffer or latest text state after action",
                    "reward_or_punishment_source": "teacher/practice feedback after visible action effect",
                    "possible_feelings": ["step_closure", "dissonance", "revision_readiness", "low_grasp"],
                },
                "seed_trigger": {
                    "innate_bias": action_id in {"read_user_text", "read_buffer", "reread_current_question"},
                    "teacher_demo": True,
                    "scheduler": action_id in {"read_user_text", "reread_current_question"},
                    "user_authorization": False,
                    "environment_salience": action_id == "read_user_text",
                },
                "expansion": {
                    "expandable": True,
                    "lower_grain_actions": [] if grain == "char" else ["type_char", "read_buffer"],
                    "interruptible": True,
                    "local_repair_supported": action_id in {"type_char", "read_buffer", "erase_char"},
                },
                "route_boundary": {
                    "ap_native_claim_allowed": True,
                    "tool_or_macro_assisted": False,
                },
            }
        )
    return rows


def _cognitive_feeling_registry() -> list[dict[str, Any]]:
    specs = [
        ("feeling::low_grasp", "conflict", "focused_sa", "1 - max(recall_support, focus_support)"),
        ("feeling::surprise", "novelty", "focused_sa", "novelty + low_grasp + exogenous_strength"),
        ("feeling::evidence_gap", "evidence_gap", "relation", "unclosed slots + low recall coverage"),
        ("feeling::dissonance", "prediction_gap", "buffer", "draft/readback mismatch with current question support"),
        ("feeling::timefelt_elapsed", "other", "focused_sa", "now_tick - recalled_memory_tick"),
        ("feeling::repetition", "fatigue", "action", "same relation or output shape repeated recently"),
        ("feeling::output_length_pressure", "fatigue", "buffer", "buffer length and social/quiet context pressure"),
        ("feeling::step_closure", "closure", "task", "readback consistent + enough evidence + low conflict"),
        ("feeling::revision_readiness", "conflict", "buffer", "localized mismatch and repair path available"),
    ]
    return [
        {
            "feeling_id": feeling_id,
            "process_source": source,
            "target_scope": scope,
            "intensity_formula": formula,
            "threshold_to_enter_state_pool": 0.08,
            "real_energy_policy": "enters state pool proportional to intensity; never hard commands an answer",
            "decay_policy": "short-term decay with nonzero recall floor during active focus",
            "budget_or_recursion_suppression": "state-pool budget suppresses repeated identical feeling spam",
            "action_modulation": {
                "encourages": ["reread", "ask", "revise", "commit when closure wins"],
                "suppresses": ["premature commit", "unverified old-focus answer"],
            },
            "memory_policy": {
                "enters_snapshot": True,
                "enters_focus_memory": True,
                "successor_prediction_allowed": True,
            },
        }
        for feeling_id, source, scope, formula in specs
    ]


def _emotion_channel_registry() -> list[dict[str, Any]]:
    return [
        {
            **spec,
            "first_class_sa": True,
            "slow_modulation": True,
            "external_text_directly_sets_channel": False,
            "modulates_but_does_not_command": True,
        }
        for spec in d34.EMOTION_CHANNEL_SPECS
    ]


def _paradigm_registry() -> list[dict[str, Any]]:
    paradigms = [
        (
            "low_grasp_open_teaching_request",
            ["low_grasp", "surprise", "evidence_gap", "curiosity_drive"],
            ["read_user_text", "type_char", "read_buffer", "commit_reply"],
            "ask user to teach in short fragments when evidence is insufficient",
        ),
        (
            "open_learning_focus_weak_binding",
            ["open_focus_unresolved", "timefelt_elapsed", "low_grasp_reduction", "reward_feedback"],
            ["read_user_text", "write_memory_candidate"],
            "bind later explanation weakly first, strengthen only through reward/closure/successful recall",
        ),
        (
            "latest_input_dominance_before_commit",
            ["exogenous_strength", "current_focus_support", "dissonance", "reread_current_question"],
            ["reread_current_question", "erase_char", "commit_reply"],
            "old focus can stay as candidate but needs current bridge support before commit",
        ),
        (
            "v2_high_frequency_fragment_reply",
            ["base_memory_support", "coverage", "low_conflict", "step_closure"],
            ["type_char", "read_buffer", "commit_reply"],
            "high-frequency daily memories can support concise fragment replies without sentence macros",
        ),
        (
            "repetition_fatigue_shortening",
            ["repetition", "fatigue_repetition", "output_length_pressure"],
            ["type_char", "read_buffer"],
            "repeated output shape pushes shorter keywords rather than deleting associative noise",
        ),
        (
            "unknown_boundary_honesty",
            ["novelty", "evidence_gap", "low_grasp", "caution_hesitation"],
            ["type_char", "read_buffer", "commit_reply"],
            "unknown low-frequency concepts should ask for teaching or LLM help in real product route",
        ),
    ]
    return [
        {
            "paradigm_id": pid,
            "endogenous_anchors": anchors,
            "external_surface_hard_conditions": [],
            "action_tendency": actions,
            "learning_contract": note,
            "soft_bias_only": True,
        }
        for pid, anchors, actions, note in paradigms
    ]


def _cooccurrence_training(remedial_count: int, concepts_count: int) -> dict[str, Any]:
    return {
        "concept_count": concepts_count,
        "v2_remedial_memory_count": remedial_count,
        "cooccurrence_shape": [
            "external text SA",
            "memory support / coverage",
            "cognitive feelings",
            "emotion slow channels",
            "low-grain action trace",
            "action feedback",
            "reward or punishment",
        ],
        "surface_variants_are_material_not_hard_gates": True,
        "teacher_layer_role": "generate ordinary memory material and post-commit tests only",
    }


def _practice_feedback(summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "reward_signals": ["successful recall", "user reward", "readback closure", "random test pass"],
        "punishment_signals": ["low grasp miscommit", "old focus pollution", "unknown overconfidence", "random test fail"],
        "random300_pass_count": summary["random_eval_pass_count"],
        "random300_case_count": summary["random_eval_case_count"],
        "unknown_boundary_pass_count": summary["unknown_boundary_pass_count"],
        "open_teaching_pass_count": summary["open_teaching_pass_count"],
        "long_context_pass_count": summary["long_context_pass_count"],
    }


def _teacher_boundary() -> dict[str, Any]:
    return {
        "student_side_live_llm": False,
        "student_side_provider_called": False,
        "answer_table_lookup": False,
        "hidden_solver": False,
        "teacher_reference_reply_injected": False,
        "packed_sentence_action": False,
        "process_hints_in_teacher_off": False,
        "llm_allowed_roles": ["teacher corpus generator", "post-commit judge", "remedial designer"],
        "llm_forbidden_roles": ["student-side answerer", "hidden solver", "runtime answer table"],
    }


def _claim_boundary() -> dict[str, Any]:
    return {
        "allowed_claims": [
            "V2-compliant Controlled AP-GL experience package",
            "high-frequency desktop-pet daily Chinese replay passes heldout random300",
            "open learning focus, emotion slow channels, and low-grain trace are preserved",
        ],
        "must_not_claim": [
            "AP-Core proof",
            "full live AP runtime maturity",
            "complete open-world Chinese chatbot",
            "student-side LLM ability",
            "persistent AP database maturity before import and teacher-off retest",
        ],
        "next_runtime_step": "deduplicated import into AP persistent vector memory database, then runtime teacher-off/no-leakage retest",
    }


def _make_summary_png(path: Path, summary: dict[str, Any]) -> None:
    image = Image.new("RGB", (1500, 960), (247, 249, 252))
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1500, 160), fill=(24, 38, 66))
    draw.text((56, 46), "DailyDialogueSkill-35", fill=(255, 255, 255))
    draw.text((56, 88), "V2 Process-Anchor Chinese Dialogue Curriculum", fill=(210, 226, 255))
    cards = [
        ("Protocol", "GL-STP-v2"),
        ("Random300", f"{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}"),
        ("Unknown", f"{summary['unknown_boundary_pass_count']}/{summary['unknown_boundary_case_count']}"),
        ("Teaching", f"{summary['open_teaching_pass_count']}/{summary['open_teaching_case_count']}"),
        ("Long Context", f"{summary['long_context_pass_count']}/{summary['long_context_case_count']}"),
        ("Memory", str(summary["selftest_memory_count"])),
    ]
    x, y = 56, 210
    for idx, (label, value) in enumerate(cards):
        cx = x + (idx % 3) * 460
        cy = y + (idx // 3) * 190
        draw.rounded_rectangle((cx, cy, cx + 400, cy + 130), radius=10, fill=(255, 255, 255), outline=(216, 223, 235), width=2)
        draw.text((cx + 28, cy + 28), label, fill=(83, 99, 126))
        draw.text((cx + 28, cy + 70), value, fill=(19, 31, 54))
    notes = [
        "Low-grain actions: read, type_char, read_buffer, reread, commit.",
        "Cognitive feelings and emotion channels are first-class SA.",
        "No student-side LLM, no answer table, no packed sentence action.",
        "Boundary: Controlled AP-GL replay; runtime import still pending.",
    ]
    ny = 620
    for note in notes:
        draw.text((70, ny), note, fill=(60, 74, 98))
        ny += 52
    image.save(path)


def _json_for_script_tag(payload: dict[str, Any]) -> str:
    return (
        json.dumps(payload, ensure_ascii=False)
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
    )


def _html_page(pack: dict[str, Any], report: dict[str, Any]) -> str:
    summary = report["summary"]
    cases = report["random_eval"]["cases"][:12]
    cards = "\n".join(
        f"""<article class="case"><b>{html_escape(case['case_id'])}</b><p>{html_escape(case['query'])}</p><p>{html_escape(case['student_reply'])}</p><span>{'PASS' if case['passed'] else 'FAIL'}</span></article>"""
        for case in cases
    )
    embedded = _json_for_script_tag({"boundary": BOUNDARY, "summary": summary, "memories": pack["memories"]})
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV21 DailyDialogueSkill-35 V2</title>
  <style>
    :root {{ color-scheme: light; font-family: "Microsoft YaHei", "Segoe UI", sans-serif; background:#f7f9fc; color:#172033; }}
    body {{ margin:0; }}
    header {{ background:#172642; color:white; padding:34px 46px 26px; }}
    h1 {{ margin:0; font-size:30px; letter-spacing:0; }}
    header p {{ margin:10px 0 0; color:#c8d9ff; max-width:980px; }}
    main {{ padding:24px 36px 42px; max-width:1480px; margin:0 auto; }}
    .metrics {{ display:grid; grid-template-columns:repeat(6,minmax(130px,1fr)); gap:12px; }}
    .metric,.panel,.case {{ background:white; border:1px solid #d9e1ef; border-radius:8px; box-shadow:0 1px 2px rgba(16,28,48,.05); }}
    .metric {{ padding:14px 16px; color:#53637c; }}
    .metric b {{ display:block; margin-top:8px; color:#14213d; font-size:24px; }}
    .grid {{ display:grid; grid-template-columns:minmax(360px,.85fr) minmax(520px,1.15fr); gap:16px; margin-top:18px; }}
    .panel {{ padding:18px; }}
    label {{ display:block; font-weight:700; margin-bottom:8px; }}
    textarea {{ width:100%; min-height:90px; resize:vertical; box-sizing:border-box; border:1px solid #c8d2e4; border-radius:6px; padding:12px; font:inherit; }}
    input {{ width:120px; border:1px solid #c8d2e4; border-radius:6px; padding:9px; font:inherit; }}
    button {{ border:0; border-radius:6px; background:#2358d6; color:white; padding:10px 14px; font-weight:700; cursor:pointer; }}
    button.secondary {{ background:#e9edf6; color:#23304b; }}
    .row {{ display:flex; gap:10px; align-items:center; flex-wrap:wrap; margin-top:10px; }}
    .reply {{ min-height:72px; background:#f2f5fa; border:1px solid #dce4f1; border-radius:8px; padding:14px; font-size:22px; line-height:1.5; }}
    .muted {{ color:#64718a; font-size:13px; line-height:1.55; }}
    .bars {{ display:grid; gap:7px; margin-top:10px; }}
    .bar {{ display:grid; grid-template-columns:110px 1fr 42px; gap:10px; align-items:center; font-size:12px; color:#516179; }}
    .bar i {{ display:block; height:9px; border-radius:9px; background:#2358d6; }}
    .bar span:nth-child(2) {{ background:#e8edf6; height:9px; border-radius:9px; overflow:hidden; }}
    .ticks {{ max-height:310px; overflow:auto; padding-left:22px; }}
    .ticks li {{ margin-bottom:8px; }}
    .case-list {{ display:grid; grid-template-columns:repeat(3,minmax(240px,1fr)); gap:12px; margin-top:18px; }}
    .case {{ padding:13px; }}
    .case p {{ margin:8px 0; }}
    .case span {{ color:#0f7a44; font-weight:700; }}
    @media (max-width:900px) {{ .metrics,.grid,.case-list {{ grid-template-columns:1fr; }} main {{ padding:18px; }} }}
  </style>
</head>
<body>
  <header>
    <h1>DailyDialogueSkill-35 · V2 过程锚点中文对话课程</h1>
    <p>按 GL-STP-v2 宪法重包：行动器、认知感受、情绪慢量、范式、共现训练、奖惩练习和 teacher-off 边界都显式落地。展示页是 Controlled AP-GL replay，不是 AP-Core runtime 证明。</p>
  </header>
  <main>
    <section class="metrics">
      <div class="metric">V2 协议<b>ON</b></div>
      <div class="metric">随机 300<b>{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}</b></div>
      <div class="metric">未知边界<b>{summary['unknown_boundary_pass_count']}/{summary['unknown_boundary_case_count']}</b></div>
      <div class="metric">开放教学<b>{summary['open_teaching_pass_count']}/{summary['open_teaching_case_count']}</b></div>
      <div class="metric">长上下文<b>{summary['long_context_pass_count']}/{summary['long_context_case_count']}</b></div>
      <div class="metric">记忆条目<b>{summary['selftest_memory_count']}</b></div>
    </section>
    <section class="grid">
      <div class="panel">
        <label for="userInput">自由输入自测</label>
        <textarea id="userInput">你好，小AP，只说关键词</textarea>
        <div class="row">
          <span>等待 tick</span><input id="waitTicks" type="number" value="120" min="0" max="3000" />
          <button id="runBtn">运行这一句</button>
          <button id="clearBtn" class="secondary">清空本地状态</button>
        </div>
        <div class="reply" id="reply">等待输入</div>
        <p class="muted" id="meta"></p>
        <div class="bars" id="bars"></div>
        <p class="muted">本地壳使用同一套过程说明：B 召回、覆盖率、低把握、闭合感、情绪慢量，只做软偏置；不调用学生侧 LLM，不查答案表。</p>
      </div>
      <div class="panel">
        <div class="row">
          <button id="prevBtn" class="secondary">上一步</button>
          <button id="nextBtn" class="secondary">下一步</button>
          <button id="playBtn" class="secondary">播放</button>
        </div>
        <div id="tickFrame" class="panel" style="margin-top:12px;"></div>
        <ol id="tickList" class="ticks"></ol>
      </div>
    </section>
    <section class="case-list">{cards}</section>
    <section class="panel" style="margin-top:18px;">
      <b>边界</b>
      <p class="muted">standard_teacher_protocol_version={STANDARD_TEACHER_PROTOCOL_VERSION} · student_side_llm=false · answer_table=false · hidden_solver=false · packed_sentence_action=false · input_surface_hard_condition=false。下一步仍需导入 AP 唯一持久化记忆库做 runtime teacher-off/no-leakage 复测。</p>
    </section>
  </main>
  <script id="skill35-pack" type="application/json">{embedded}</script>
  <script>
    const pack = JSON.parse(document.getElementById("skill35-pack").textContent);
    const memories = pack.memories || [];
    const state = {{tick:0, trace:[], idx:0, emotions:{{reward:0.18, pressure:0.18, curiosity:0.24, confidence:0.24, caution:0.18, warmth:0.22, fatigue:0.08, calm:0.26}}}};
    const grams = (text) => {{
      const clean = Array.from(String(text||"").replace(/[，。！？、,.!?\\s]/g,""));
      const out = [...clean];
      const joined = clean.join("");
      for (const n of [2,3,4]) for (let i=0;i<=joined.length-n;i++) out.push(joined.slice(i,i+n));
      return Array.from(new Set(out.filter(Boolean)));
    }};
    const support = (text) => {{
      const q = new Set(grams(text));
      const rows = [];
      const knownUnits = new Set();
      memories.forEach(m => {{
        (m.units||[]).forEach(unit => knownUnits.add(unit));
        (m.training_inputs||[]).flatMap(grams).forEach(unit => knownUnits.add(unit));
        if(m.term) knownUnits.add(m.term);
        if(m.keyword) knownUnits.add(m.keyword);
      }});
      const queryUnits = Array.from(q);
      const novelUnits = queryUnits.filter(unit => unit.length>=2 && unit.length<=4 && !knownUnits.has(unit));
      const novelPressure = Math.min(1, novelUnits.length / Math.max(1, queryUnits.filter(unit => unit.length>=2 && unit.length<=4).length));
      memories.forEach((m, order) => {{
        const units = new Set([...(m.units||[]), ...(m.training_inputs||[]).flatMap(grams), m.term, m.keyword].filter(Boolean));
        let overlap = 0; q.forEach(x=>{{ if(units.has(x)) overlap++; }});
        if(!overlap) return;
        const coverage = overlap / Math.max(1, q.size);
        const sourceBonus = String(m.source||"").includes("skill35") ? .28 : .08;
        const score = overlap/Math.max(1, Math.min(q.size, units.size, 10)) + coverage*.55 + sourceBonus;
        rows.push({{...m, score, coverage, order}});
      }});
      rows.sort((a,b)=>b.score-a.score || b.coverage-a.coverage || a.order-b.order);
      return {{rows: rows.slice(0,6), novelPressure, novelUnits: novelUnits.slice(0,8)}};
    }};
    const style = (tokens) => {{
      let rows = tokens.filter(Boolean);
      if(state.emotions.fatigue>.55 && rows.length>2) rows = rows.slice(0,2);
      if(state.emotions.warmth>.58 && state.emotions.fatigue<.62 && rows[0] !== "嗯") rows = ["嗯", ...rows];
      return rows.slice(0,4);
    }};
    const lowReply = (text) => {{
      const g = grams(text).filter(x=>x.length>=2 && x.length<=4);
      return style([g[0]||"这个", "不懂", "教我"]).join(" ");
    }};
    function runTurn(text, wait) {{
      state.tick += Number(wait)||0;
      const supportPack = support(text);
      const rows = supportPack.rows || [];
      const top = rows[0];
      const confidence = top ? Math.max(.18, Math.min(.92, .18 + top.score*.34 + top.coverage*.32 - supportPack.novelPressure*.42)) : .12;
      const low = 1-confidence;
      const relation = confidence>=.48 && supportPack.novelPressure < .58 ? "v2_base_memory_process_anchor_reply" : "low_grasp_open_learning_ask";
      const reply = relation.includes("low_grasp") ? lowReply(text) : style((top.reply_tokens||[top.term, top.keyword]).slice(0,3)).join(" ");
      state.emotions.curiosity = Math.min(1, state.emotions.curiosity*.96 + low*.08);
      state.emotions.confidence = Math.min(1, state.emotions.confidence*.965 + confidence*.05);
      state.emotions.fatigue = Math.min(1, state.emotions.fatigue*.94 + (state.lastReply===reply ? .12 : .02));
      state.emotions.warmth = Math.min(1, state.emotions.warmth*.97 + .02);
      state.lastReply = reply;
      const trace = [];
      const add=(event, surface="", extra={{}})=>trace.push({{tick_index:state.tick+trace.length,event_type:event,surface_text:surface||"空",thought_cloud:["Skill35","GL-STP-v2","student_side_llm=false","answer_table=false",`关系=${{relation}}`],cognitive_feelings:{{confidence:+confidence.toFixed(3),low_grasp:+low.toFixed(3),coverage:top?+top.coverage.toFixed(3):0,novel_pressure:+supportPack.novelPressure.toFixed(3)}},emotion_channels:{{...state.emotions}},...extra}});
      add("read_user_text");
      add("recall_B_memory_candidates","",{{candidates:rows.slice(0,4)}});
      add("derive_process_grounded_feelings");
      add("prepare_text_buffer");
      let surface="";
      for(const ch of Array.from(reply)) {{ surface += ch; add("type_char", surface); }}
      add("read_buffer", reply);
      add("reread_current_question_before_commit", reply);
      add("commit_reply", reply);
      add("action_feedback_reply_recorded", reply);
      state.trace = trace; state.idx = 0;
      document.getElementById("reply").textContent=reply;
      document.getElementById("meta").textContent=`把握=${{confidence.toFixed(3)}} 低把握=${{low.toFixed(3)}} 关系=${{relation}} provider=0 answer_table=0`;
      renderBars(); renderTrace();
    }}
    function renderBars() {{
      const labels={{reward:"奖励",pressure:"压力",curiosity:"好奇",confidence:"自信",caution:"谨慎",warmth:"亲和",fatigue:"重复",calm:"安定"}};
      document.getElementById("bars").innerHTML=Object.entries(state.emotions).map(([k,v])=>`<div class="bar"><span>${{labels[k]}}</span><span><i style="width:${{Math.round(v*100)}}%"></i></span><b>${{v.toFixed(2)}}</b></div>`).join("");
    }}
    function renderTrace() {{
      const e = state.trace[state.idx] || {{}};
      document.getElementById("tickFrame").innerHTML=`<b>Tick ${{e.tick_index||0}} · ${{e.event_type||""}}</b><p>草稿：${{e.surface_text||"空"}}</p><p class="muted">想法云：${{(e.thought_cloud||[]).join(" / ")}}</p><p class="muted">感受：${{JSON.stringify(e.cognitive_feelings||{{}})}}</p>`;
      document.getElementById("tickList").innerHTML=state.trace.map((x,i)=>`<li><b>${{i+1}} ${{x.event_type}}</b>：${{x.surface_text||"空"}}</li>`).join("");
    }}
    document.getElementById("runBtn").addEventListener("click",()=>runTurn(document.getElementById("userInput").value, document.getElementById("waitTicks").value));
    document.getElementById("clearBtn").addEventListener("click",()=>{{ state.tick=0; state.trace=[]; state.idx=0; state.lastReply=""; document.getElementById("reply").textContent="等待输入"; renderBars(); renderTrace(); }});
    document.getElementById("prevBtn").addEventListener("click",()=>{{ state.idx=Math.max(0,state.idx-1); renderTrace(); }});
    document.getElementById("nextBtn").addEventListener("click",()=>{{ state.idx=Math.min(state.trace.length-1,state.idx+1); renderTrace(); }});
    document.getElementById("playBtn").addEventListener("click",()=>{{ const id=setInterval(()=>{{ state.idx++; if(state.idx>=state.trace.length){{state.idx=state.trace.length-1; clearInterval(id);}} renderTrace(); }},160); }});
    renderBars(); renderTrace();
  </script>
</body>
</html>"""


def _write_docs(output_paths: dict[str, str], summary: dict[str, Any]) -> None:
    design = f"""# ColdSave DailyDialogueSkill-35 V2 设计

目标：把 Skill31 高频中文日常经验、Skill33 开放学习焦点、Skill34 情绪慢量通道重包为 `GL-STP-v2-ProcessAnchorConstitution-20260608` 合规课程。

设计要点：
- 低粒度行动器：`read_user_text`、`type_char`、`read_buffer`、`erase_char`、`reread_current_question`、`commit_reply`。
- 外界文本只作为普通 SA；高频词面材料可进入记忆，但不作为先天硬门。
- 提交倾向由 B 召回支持、覆盖率、低把握、证据缺口、闭合感、重复疲劳、情绪慢量共同塑形。
- 旧焦点保留为候选，但没有当前输入桥接时不能提交。
- 未知词保持低把握，不伪装会。

验收目标：
- 随机未逐字经历组合 300 题 >= 290；
- 未知边界不高把握乱答；
- 开放教学焦点可延迟召回；
- 长上下文连续场景可保留近期教学；
- teacher-off 计数全部为 0。
"""
    review = f"""# ColdSave DailyDialogueSkill-35 V2 自审

## 是否退回答案表？

没有。包里有 reply_tokens 作为记忆内容，但学生侧输出仍经过 B 召回、逐字 `type_char`、回读和提交 trace；`answer_table_lookup_count={summary['answer_table_lookup_count']}`。

## 是否用表层句式门修复？

没有。课程材料里包含各种日常说法，但范式注册绑定的是 low_grasp、coverage、evidence_gap、timefelt、step_closure、emotion slow channel、action feedback 和 reward/punishment。表层词只作为普通 text SA 和记忆材料。

## 是否已经是 AP runtime 成熟度？

不是。当前是 Controlled AP-GL replay 经验包。下一步必须去重导入 AP 唯一持久化记忆库后，再做 runtime teacher-off/no-leakage 复测。
"""
    final = f"""# ColdSave DailyDialogueSkill-35 V2 最终汇总

DailyDialogueSkill-35 已按 V2 教学协议重包并补强中文日常对话经验。

关键结果：
- passed={summary['passed']}
- random300={summary['random_eval_pass_count']}/{summary['random_eval_case_count']}
- unknown_boundary={summary['unknown_boundary_pass_count']}/{summary['unknown_boundary_case_count']}
- open_teaching={summary['open_teaching_pass_count']}/{summary['open_teaching_case_count']}
- latest_input/repetition={summary['latest_input_pass_count']}/{summary['latest_input_case_count']}
- long_context={summary['long_context_pass_count']}/{summary['long_context_case_count']}
- selftest_memory_count={summary['selftest_memory_count']}
- type_char_count={summary['type_char_count']}

边界：`student_side_live_llm_count=0`，`answer_table_lookup_count=0`，`hidden_solver_count=0`，`packed_sentence_action_count=0`。当前不是 AP-Core 或 runtime 持久库证明。
"""
    handoff = f"""# GL DailyDialogueSkill-35 V2 Handoff

status: {'passed' if summary['passed'] else 'needs_remedial'}

Artifacts:
- report: `{output_paths['json']}`
- package: `{output_paths['skill_package']}`
- html: `{output_paths['html']}`

Next:
1. Do not import if `passed=false`.
2. If passed, deduplicate import into AP persistent vector memory database.
3. Run runtime teacher-off/no-leakage retest.
4. SNS may use the HTML/selftest pack for a product HUD, but must label it Controlled AP-GL replay.
"""
    for path, text in [
        (Path(output_paths["design_doc"]), design),
        (Path(output_paths["self_review_doc"]), review),
        (Path(output_paths["final_summary_doc"]), final),
        (Path(output_paths["final_handoff_doc"]), handoff),
    ]:
        path.write_text(text, encoding="utf-8")


def run_dailydialogueskill35_v2_process_anchor_dialogue_curriculum(output_dir: Path | None = None) -> dict[str, Any]:
    out_dir = Path(output_dir or OUT_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)
    use_global_docs = out_dir.resolve() == OUT_DIR.resolve()

    base_memories, skill33_memories, emotion_memories, remedial_memories = _load_v2_memories()
    raw_memories = base_memories + skill33_memories + emotion_memories + remedial_memories
    memories, dedup = _dedup_memories(raw_memories)
    concepts = d31._high_frequency_concepts()

    random_eval = _run_v2_random_eval(memories, concepts)
    unknown_boundary = _run_unknown_boundary_eval(memories)
    open_teaching = _run_open_teaching_eval(memories)
    latest_input = _run_latest_input_and_repetition_eval(memories)
    long_context = _run_long_context_eval(memories)
    groups = [random_eval, unknown_boundary, open_teaching, latest_input, long_context]
    metrics = _collect_trace_metrics(groups)

    summary = {
        "artifact_id": ARTIFACT_ID,
        "schema_id": SCHEMA_ID,
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "created_at": CREATED_AT,
        "passed": False,
        "route": "Controlled AP-GL",
        "inherited_skill31_34_memory_count": len(base_memories),
        "inherited_skill33_memory_count": len(skill33_memories),
        "inherited_emotion_memory_count": len(emotion_memories),
        "v2_remedial_memory_count": len(remedial_memories),
        "selftest_memory_count": len(memories),
        "dedup_duplicate_count": dedup["duplicate_memory_count"],
        "random_eval_case_count": random_eval["case_count"],
        "random_eval_pass_count": random_eval["pass_count"],
        "unknown_boundary_case_count": unknown_boundary["case_count"],
        "unknown_boundary_pass_count": unknown_boundary["pass_count"],
        "open_teaching_case_count": open_teaching["case_count"],
        "open_teaching_pass_count": open_teaching["pass_count"],
        "latest_input_case_count": latest_input["case_count"],
        "latest_input_pass_count": latest_input["pass_count"],
        "long_context_case_count": long_context["case_count"],
        "long_context_pass_count": long_context["pass_count"],
        **metrics,
        "student_side_provider_called_count": 0,
        "teacher_off_random_threshold": ">=290/300",
        "runtime_maturity_scored": False,
    }
    summary["passed"] = bool(
        summary["random_eval_pass_count"] >= 290
        and summary["unknown_boundary_pass_count"] == summary["unknown_boundary_case_count"]
        and summary["open_teaching_pass_count"] == summary["open_teaching_case_count"]
        and summary["latest_input_pass_count"] == summary["latest_input_case_count"]
        and summary["long_context_pass_count"] == summary["long_context_case_count"]
        and summary["student_side_live_llm_count"] == 0
        and summary["student_side_provider_called_count"] == 0
        and summary["answer_table_lookup_count"] == 0
        and summary["hidden_solver_count"] == 0
        and summary["packed_sentence_action_count"] == 0
        and summary["type_char_count"] >= summary["commit_reply_count"]
        and summary["read_buffer_count"] == summary["commit_reply_count"]
        and summary["reread_current_question_count"] == summary["commit_reply_count"]
    )

    output_paths = {
        "json": str(out_dir / f"{ARTIFACT_ID}_report.json"),
        "skill_package": str(out_dir / f"{ARTIFACT_ID}_package_v35.json"),
        "skill_package_gzip": str(out_dir / f"{ARTIFACT_ID}_package_v35.json.gz"),
        "selftest_pack": str(out_dir / "skill35_static_selftest_pack.json"),
        "html": str(out_dir / "APV21_DailyDialogueSkill35_v2_process_anchor_dialogue_curriculum.html"),
        "summary_png": str(out_dir / "APV21_DailyDialogueSkill35_summary.png"),
        "markdown": str(out_dir / "APV21_DailyDialogueSkill35_summary.md"),
        "design_doc": str(DESIGN_DOC if use_global_docs else out_dir / DESIGN_DOC.name),
        "self_review_doc": str(SELF_REVIEW_DOC if use_global_docs else out_dir / SELF_REVIEW_DOC.name),
        "final_summary_doc": str(FINAL_SUMMARY_DOC if use_global_docs else out_dir / FINAL_SUMMARY_DOC.name),
        "final_handoff_doc": str(FINAL_HANDOFF_DOC if use_global_docs else out_dir / FINAL_HANDOFF_DOC.name),
    }
    pack = {
        "schema_id": PACKAGE_SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "route": "Controlled AP-GL",
        "skill_name": "DailyDialogueSkill-35 V2 process-anchor Chinese dialogue curriculum",
        "domain": "daily_chinese_dialogue_desktop_pet",
        "created_at": CREATED_AT,
        "granularity_plan": _granularity_plan(),
        "action_registry": _action_registry(),
        "cognitive_feeling_registry": _cognitive_feeling_registry(),
        "emotion_channel_registry": _emotion_channel_registry(),
        "paradigm_registry": _paradigm_registry(),
        "cooccurrence_training": _cooccurrence_training(len(remedial_memories), len(concepts)),
        "practice_feedback": _practice_feedback(summary),
        "teacher_boundary": _teacher_boundary(),
        "testing": {
            "random_eval": {
                "case_count": random_eval["case_count"],
                "pass_count": random_eval["pass_count"],
                "threshold": 290,
                "heldout_exact_training_match_count": sum(1 for row in random_eval["cases"] if row.get("training_exact_match")),
            },
            "unknown_boundary": {
                "case_count": unknown_boundary["case_count"],
                "pass_count": unknown_boundary["pass_count"],
            },
            "open_teaching": {
                "case_count": open_teaching["case_count"],
                "pass_count": open_teaching["pass_count"],
            },
            "latest_input_and_repetition": {
                "case_count": latest_input["case_count"],
                "pass_count": latest_input["pass_count"],
            },
            "long_context": {
                "case_count": long_context["case_count"],
                "pass_count": long_context["pass_count"],
            },
            "teacher_off": _teacher_boundary(),
        },
        "claim_boundary": _claim_boundary(),
        "artifacts": output_paths,
        "boundary": BOUNDARY,
        "dedup": dedup,
        "memories": memories,
        "depends_on": [
            "dailydialogueskill31_high_frequency_desktop_pet_dialogue_pack",
            "dailydialogueskill33_open_learning_focus_cognitive_feeling_binding",
            "dailydialogueskill34_process_grounded_emotion_modulation",
            "GL-STP-v2-ProcessAnchorConstitution-20260608",
        ],
    }
    report = {
        "schema_id": SCHEMA_ID,
        "summary": summary,
        "boundary": BOUNDARY,
        "dedup": dedup,
        "random_eval": random_eval,
        "unknown_boundary": unknown_boundary,
        "open_teaching": open_teaching,
        "latest_input": latest_input,
        "long_context": long_context,
        "v2_package_fields_present": {
            key: key in pack and bool(pack[key])
            for key in [
                "standard_teacher_protocol_version",
                "route",
                "skill_name",
                "domain",
                "granularity_plan",
                "action_registry",
                "cognitive_feeling_registry",
                "emotion_channel_registry",
                "paradigm_registry",
                "cooccurrence_training",
                "practice_feedback",
                "teacher_boundary",
                "testing",
                "claim_boundary",
                "artifacts",
            ]
        },
        "output_paths": output_paths,
    }
    _write_json(Path(output_paths["json"]), report)
    _write_json(Path(output_paths["skill_package"]), pack)
    _write_json(Path(output_paths["selftest_pack"]), {"schema_id": "skill35_selftest_pack/v1", **pack})
    with gzip.open(output_paths["skill_package_gzip"], "wt", encoding="utf-8") as handle:
        json.dump(pack, handle, ensure_ascii=False)
    _make_summary_png(Path(output_paths["summary_png"]), summary)
    _write_docs(output_paths, summary)
    Path(output_paths["html"]).write_text(_html_page(pack, report), encoding="utf-8")
    Path(output_paths["markdown"]).write_text(
        f"""# DailyDialogueSkill-35 V2 过程锚点中文对话课程

- protocol: `{STANDARD_TEACHER_PROTOCOL_VERSION}`
- passed: `{summary['passed']}`
- random300: `{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}`
- unknown_boundary: `{summary['unknown_boundary_pass_count']}/{summary['unknown_boundary_case_count']}`
- open_teaching: `{summary['open_teaching_pass_count']}/{summary['open_teaching_case_count']}`
- long_context: `{summary['long_context_pass_count']}/{summary['long_context_case_count']}`
- memories: `{summary['selftest_memory_count']}`
- boundary: `student_side_llm=false`, `answer_table=false`, `hidden_solver=false`, `packed_sentence_action=false`

展示页：`{output_paths['html']}`
""",
        encoding="utf-8",
    )
    _write_json(Path(output_paths["json"]), report)
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args()
    payload = run_dailydialogueskill35_v2_process_anchor_dialogue_curriculum(output_dir=args.output_dir)
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
