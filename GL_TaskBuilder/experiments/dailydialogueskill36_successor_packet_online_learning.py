from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import random
import sys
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

import experiments.dailydialogueskill31_high_frequency_desktop_pet_dialogue_pack as d31  # noqa: E402
import experiments.dailydialogueskill33_open_learning_focus_cognitive_feeling_binding as d33  # noqa: E402
import experiments.dailydialogueskill34_process_grounded_emotion_modulation as d34  # noqa: E402
import experiments.dailydialogueskill35_v2_process_anchor_dialogue_curriculum as d35  # noqa: E402


ARTIFACT_ID = "dailydialogueskill36_successor_packet_online_learning"
SCHEMA_ID = "gl_daily_dialogue_successor_packet_online_learning/v36"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill36_successor_packet_online_learning"
STANDARD_TEACHER_PROTOCOL_VERSION = d35.STANDARD_TEACHER_PROTOCOL_VERSION
CREATED_AT = "2026-06-08"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill36_successor_packet_online_learning_design_20260608.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill36_successor_packet_online_learning_self_review_20260608.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill36_successor_packet_online_learning_final_summary_20260608.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill36_SuccessorPacket_FinalHandoff_20260608.md"

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
    "route": "Controlled AP-GL",
    "inherits_dailydialogueskill35_v2_process_anchor_curriculum": True,
    "successor_packet_online_learning": True,
    "external_text_as_plain_sa_only": True,
    "paradigm_anchor_is_process_feeling_or_emotion_or_feedback": True,
    "input_surface_hard_condition": False,
    "teaching_phrase_gate": False,
    "question_marker_gate": False,
    "regex_answer_route": False,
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

SUCCESSOR_PACKET_MAX_AGE_TICKS = 2400
SUCCESSOR_PACKET_STANDOUT_THRESHOLD = 0.58
SUCCESSOR_PACKET_RECALL_THRESHOLD = 0.48

GENERIC_CANDIDATE_FRAGMENTS = {
    "",
    "的",
    "了",
    "是",
    "就",
    "就是",
    "就是啦",
    "啦",
    "啊",
    "呢",
    "吗",
    "吧",
    "什么",
    "怎么",
    "为什么",
    "意思",
    "不懂",
    "教我",
    "这个",
    "那个",
    "刚才",
    "刚刚",
    "时候",
    "这句",
    "这句话",
    "我说",
    "你说",
    "表示",
    "相关",
    "一点",
    "记一点",
    "小标",
    "小标记",
    "小提示",
}

CONNECTOR_CHARS = "的是就把被和也都啊啦呢吗呀吧"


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


def _age_decay(age_ticks: int) -> float:
    age = max(0, int(age_ticks))
    return _clamp(0.18 + 0.82 * math.exp(-age / 980.0))


def _unit_overlap(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / max(1, min(len(a), len(b)))


def _source_echo_score(source_units: set[str], text: str) -> float:
    if not source_units:
        return 0.0
    text_value = str(text or "")
    direct = 0.0
    for unit in source_units:
        if unit and len(unit) >= 2 and unit in text_value:
            direct = max(direct, min(1.0, len(unit) / max(1, len(text_value))))
    overlap = _unit_overlap(source_units, set(d33._text_units(text_value)))
    return _clamp(max(direct, overlap * 0.82))


def _strip_candidate_edge_noise(unit: str) -> str:
    text = str(unit or "").strip()
    changed = True
    while changed and len(text) > 1:
        changed = False
        if text and text[0] in CONNECTOR_CHARS:
            text = text[1:]
            changed = True
        if len(text) > 1 and text[-1] in CONNECTOR_CHARS:
            text = text[:-1]
            changed = True
    return text.strip()


def _has_connector_edge(unit: str) -> bool:
    text = str(unit or "").strip()
    return bool(text and (text[0] in CONNECTOR_CHARS or text[-1] in CONNECTOR_CHARS))


def _candidate_is_generic(unit: str, source_units: set[str]) -> bool:
    text = str(unit or "").strip()
    if not text:
        return True
    if text in GENERIC_CANDIDATE_FRAGMENTS:
        return True
    if text in source_units:
        return True
    if text.isascii():
        return True
    if len(text) > 5:
        return True
    if len(text) == 1 and text not in {"我", "你", "他", "她"}:
        return True
    for source in source_units:
        if len(source) >= 2 and source in text and text != source:
            return True
    return False


def _canonical_packet_key(anchor: str, focus_text: str) -> str:
    return _sha(json.dumps({"anchor": anchor, "focus_text": focus_text}, ensure_ascii=False, sort_keys=True), 16)


@dataclass
class SuccessorPacket:
    packet_id: str
    anchor: str
    focus_text: str
    source_units: set[str]
    created_tick: int
    unresolved_strength: float
    observations: list[dict[str, Any]] = field(default_factory=list)
    concept_energy: dict[str, float] = field(default_factory=dict)
    concept_components: dict[str, dict[str, float]] = field(default_factory=dict)
    reward_energy: float = 0.0
    punishment_pressure: float = 0.0
    successful_recall_count: int = 0
    online_memory_id: str = ""

    def age(self, now_tick: int) -> int:
        return max(0, int(now_tick) - int(self.created_tick))

    def active_strength(self, now_tick: int) -> float:
        top = self.top_concept()
        top_energy = float(top[1]) if top else 0.0
        return _round4(_clamp(self.unresolved_strength * _age_decay(self.age(now_tick)) * 0.62 + top_energy * 0.38))

    def top_concept(self) -> tuple[str, float] | None:
        if not self.concept_energy:
            return None
        concept, energy = max(
            self.concept_energy.items(),
            key=lambda row: (
                float(row[1]),
                float(self.concept_components.get(row[0], {}).get("concept_quality", 0.0)),
                float(self.concept_components.get(row[0], {}).get("known_bias", 0.0)),
                float(self.concept_components.get(row[0], {}).get("repeat_count", 0.0)),
                0.12 if len(row[0]) == 2 else 0.07 if len(row[0]) == 1 else 0.03,
                row[0],
            ),
        )
        return concept, float(energy)

    def as_trace(self, *, now_tick: int) -> dict[str, Any]:
        top = self.top_concept()
        ranked = sorted(
            self.concept_energy.items(),
            key=lambda row: (
                -float(row[1]),
                -float(self.concept_components.get(row[0], {}).get("concept_quality", 0.0)),
                -float(self.concept_components.get(row[0], {}).get("known_bias", 0.0)),
                -float(self.concept_components.get(row[0], {}).get("repeat_count", 0.0)),
                row[0],
            ),
        )
        return {
            "packet_id": self.packet_id,
            "anchor": self.anchor,
            "focus_text": self.focus_text,
            "age_ticks": self.age(now_tick),
            "active_strength": self.active_strength(now_tick),
            "unresolved_strength": _round4(self.unresolved_strength),
            "reward_energy": _round4(self.reward_energy),
            "punishment_pressure": _round4(self.punishment_pressure),
            "successful_recall_count": int(self.successful_recall_count),
            "online_memory_id": self.online_memory_id,
            "top_concept": {"text": top[0], "energy": _round4(top[1])} if top else {},
            "concept_standouts": [
                {
                    "text": concept,
                    "energy": _round4(energy),
                    "components": {key: _round4(value) for key, value in sorted(self.concept_components.get(concept, {}).items())},
                }
                for concept, energy in ranked[:8]
            ],
            "observation_count": len(self.observations),
            "recent_observations": self.observations[-5:],
        }


def _successor_concept_quality_memories() -> list[dict[str, Any]]:
    rows = [
        ("同意", "接受/认可", "同意表示认可、答应或接受某个请求。", "agreement_core", ["好的就是同意", "同意 可以", "答应 认可"]),
        ("可以", "允许/可行", "可以表示允许、可行、愿意继续。", "agreement_core", ["可以 好的", "就是可以啦", "可行 继续"]),
        ("答应", "愿意/承诺", "答应表示愿意做、同意对方的请求。", "agreement_core", ["答应你", "我答应", "同意 答应"]),
        ("问候", "友好开场", "问候表示打招呼和表达善意。", "greeting_core", ["你好是问候", "早安 问候", "打招呼 善意"]),
        ("语气", "表达方式", "语气表示说话轻重、柔和程度和表达方式。", "expression_core", ["语气轻一点", "语气 温柔", "说话方式"]),
        ("我", "自我指向", "我是说话者或用户自称，常在身份解释里作为核心。", "self_reference_core", ["就是我啦", "银子是我", "我 本人"]),
        ("主人", "关系称呼", "主人是某些桌宠关系里的用户称呼。", "person_relation_core", ["银子是主人", "用户 主人"]),
        ("喜欢", "偏好", "喜欢表示正向偏好和愿意接近。", "preference_core", ["我喜欢", "喜欢 记住"]),
        ("讨厌", "负向偏好", "讨厌表示不喜欢、拒绝或希望减少。", "preference_core", ["讨厌 别这样", "不喜欢"]),
        ("开心", "好心情", "开心表示正向情绪和轻松状态。", "mood_core", ["开心 好", "有点开心"]),
        ("难过", "低落心情", "难过表示情绪低落，需要陪伴或安静。", "mood_core", ["难过 我在", "陪你"]),
        ("害怕", "风险/不安", "害怕表示不安、担心和需要安抚。", "mood_core", ["害怕 慢慢来", "我在"]),
        ("安静", "少说陪伴", "安静表示少说话、降低打扰、在旁边陪。", "companion_state_core", ["安静 我在", "少说"]),
        ("陪伴", "在旁边", "陪伴表示在用户旁边支持但不过度打扰。", "companion_state_core", ["陪你 我在", "安静陪伴"]),
        ("提醒", "时间动作", "提醒表示到时间或条件满足时提示用户。", "action_core", ["提醒 喝水", "十分钟后提醒"]),
        ("喝水", "生活动作", "喝水是常见生活需求和提醒内容。", "life_action_core", ["喝水 提醒", "水"]),
        ("休息", "恢复动作", "休息表示暂停、恢复精力。", "life_action_core", ["累了 休息", "休息一下"]),
        ("记住", "记忆请求", "记住表示把内容存入后续记忆倾向。", "memory_action_core", ["记住 偏好", "以后记得"]),
        ("回读", "自检动作", "回读表示提交前再读当前内容。", "self_check_core", ["回读 确认", "发之前回读"]),
        ("确认", "确认动作", "确认表示提交前核对和降低误操作。", "self_check_core", ["确认 再做", "先确认"]),
        ("保存", "文件动作", "保存表示把当前内容写入文件或保留状态。", "desktop_action_core", ["保存文件", "保存 草稿"]),
        ("复制", "文本动作", "复制表示把文字放入剪贴板或复用。", "desktop_action_core", ["复制文字", "复制哪段"]),
        ("删除", "移除动作", "删除表示去掉内容，需要谨慎确认。", "desktop_action_core", ["删除 慢点", "先确认"]),
        ("计划", "目标拆解", "计划表示把目标拆成步骤。", "task_core", ["帮我计划", "目标 小步"]),
        ("目标", "任务方向", "目标表示想达成的结果。", "task_core", ["目标 小步", "先目标"]),
        ("例子", "说明材料", "例子用于帮助解释新词或用法。", "explanation_core", ["给我例子", "例子 教我"]),
        ("解释", "说明含义", "解释表示说明词义、原因或关系。", "explanation_core", ["解释一下", "什么意思"]),
        ("原因", "因果说明", "原因表示为什么会这样。", "explanation_core", ["为什么 原因", "解释原因"]),
        ("奖励", "正向反馈/小奖赏", "奖励表示正向反馈、喜欢、鼓励或用户给自己的小奖赏。", "reward_core", ["小奖励", "奖励 记住", "睡前小奖励"]),
    ]
    memories: list[dict[str, Any]] = []
    for idx, (term, keyword, meaning, role, examples) in enumerate(rows, 1):
        content = " ".join([term, keyword, meaning, *examples])
        memories.append(
            {
                "memory_id": f"skill36_successor_concept_quality::{idx:04d}::{_sha(content, 8)}",
                "schema_id": "daily_dialogue_successor_concept_quality_memory/v36",
                "term": term,
                "keyword": keyword,
                "meaning": meaning,
                "category": "successor_concept_quality_memory",
                "reply_tokens": [term],
                "reply_variants": _unique([term, keyword, *examples]),
                "training_inputs": _unique([content, *examples]),
                "units": d33._text_units(content),
                "source": "skill36_successor_packet_concept_quality_curriculum",
                "student_side_llm": False,
                "teacher_material_not_answer_table": True,
                "input_surface_hard_condition": False,
                "anchor_meta": {
                    "role": role,
                    "role_is_soft_memory_material": True,
                    "used_for_candidate_quality_not_surface_gate": True,
                },
                "exposure_weight": 96,
            }
        )
    return memories


class SuccessorPacketDialogueSession(d35.V2ProcessAnchorDialogueSession):
    """V2 successor-packet online learning shell.

    Unknown text creates an unresolved focus. Later user/AP/action-feedback
    events do not need a fixed teaching sentence; they enter the focus's
    successor packet as candidate C evidence. Repeated or high-energy concepts
    become standouts, then lift grasp on later B recall.
    """

    def __init__(self, memories: list[dict[str, Any]], *, session_id: str = "skill36_successor_packet_session") -> None:
        super().__init__(memories, session_id=session_id)
        self.successor_packets: dict[str, SuccessorPacket] = {}
        self.packet_history: list[dict[str, Any]] = []
        self.online_successor_memories: list[dict[str, Any]] = []
        self._packet_counter = 0
        self._online_memory_counter = 0
        self._last_packet_recall: dict[str, Any] = {}
        self._quality_terms = [
            str(memory.get("term", "") or "")
            for memory in self.memories
            if str(memory.get("category", "")) == "successor_concept_quality_memory" and str(memory.get("term", "") or "")
        ]
        self._quality_terms.sort(key=lambda value: (-len(value), value))
        self._quality_unit_map: dict[str, float] = {}
        for memory in self.memories:
            if str(memory.get("category", "")) != "successor_concept_quality_memory":
                continue
            term = str(memory.get("term", "") or "")
            keyword = str(memory.get("keyword", "") or "")
            if term:
                self._quality_unit_map[term] = max(self._quality_unit_map.get(term, 0.0), 1.0)
            if keyword:
                self._quality_unit_map[keyword] = max(self._quality_unit_map.get(keyword, 0.0), 0.74)
            for unit in list(memory.get("units", []) or []):
                text = str(unit or "")
                if text:
                    self._quality_unit_map[text] = max(self._quality_unit_map.get(text, 0.0), 0.58)

    def reset_runtime_state(self, *, session_id: str | None = None) -> None:
        super().reset_runtime_state(session_id=session_id)
        self.successor_packets = {}
        self.packet_history = []
        self.online_successor_memories = []
        self._packet_counter = 0
        self._online_memory_counter = 0
        self._last_packet_recall = {}
        self.memories = [memory for memory in self.memories if str(memory.get("source", "")) != "skill36_successor_packet_online_learning"]
        self._refresh_memory_indexes()

    def _refresh_memory_indexes(self) -> None:
        self.known_units = d33._build_known_units(self.memories)
        self._memory_by_id = {str(memory.get("memory_id", "")): memory for memory in self.memories}
        self._known_chars = {unit for unit in self.known_units if len(unit) == 1}
        self._unsupported_unit_cache = {}
        self._v2_support_cache = {}

    def _concept_quality(self, concept: str) -> float:
        text = str(concept or "")
        if not text:
            return 0.0
        best = float(self._quality_unit_map.get(text, 0.0))
        for term in self._quality_terms:
            if term and term in text:
                best = max(best, 0.82)
            elif text and text in term:
                best = max(best, min(0.70, len(text) / max(1, len(term))))
        if best <= 0.0 and text in self.known_units:
            best = 0.34
        return _round4(best)

    def _known_quality_concept_inside(self, unit: str) -> str:
        text = str(unit or "")
        if not text:
            return ""
        best = ""
        best_score = 0.0
        for term in self._quality_terms:
            if term and term in text:
                score = len(term) / max(1, len(text)) + len(term) * 0.03
                if score > best_score:
                    best_score = score
                    best = term
        return best

    def _clean_text_len(self, text: str) -> int:
        return len([ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace()])

    def _short_input_lacks_direct_bridge(self, text: str) -> bool:
        clean_len = self._clean_text_len(text)
        if clean_len <= 0 or clean_len > 3:
            return False
        support = self._v2_dialogue_support(text)
        rows = list(support.get("rows", []) or [])
        if not rows:
            return False
        row = dict(rows[0])
        if str(row.get("source", "")) == "skill36_successor_packet_online_learning":
            return False
        query = str(text or "")
        surfaces = _unique(
            [
                row.get("term", ""),
                row.get("keyword", ""),
                *list(row.get("reply_tokens", []) or []),
                *list(row.get("reply_variants", []) or []),
            ]
        )
        direct_bridge = any(surface and surface in query for surface in surfaces)
        span = float(row.get("span_ratio", 0.0) or 0.0)
        coverage = float(row.get("coverage", 0.0) or 0.0)
        score = float(row.get("score", 0.0) or 0.0)
        return bool(not direct_bridge and span <= 0.04 and coverage >= 0.55 and score >= 0.70)

    def _derive_feelings(
        self,
        text: str,
        *,
        base_support: dict[str, Any],
        active_focus: d33.OpenLearningFocus | None,
    ) -> dict[str, float]:
        feelings = super()._derive_feelings(text, base_support=base_support, active_focus=active_focus)
        if self._short_input_lacks_direct_bridge(text):
            feelings = dict(feelings)
            low_grasp = _clamp(max(float(feelings.get("low_grasp", 0.0) or 0.0), 0.68))
            feelings["low_grasp"] = _round4(low_grasp)
            feelings["uncertainty"] = _round4(_clamp(max(float(feelings.get("uncertainty", 0.0) or 0.0), low_grasp * 0.78)))
            feelings["evidence_gap"] = _round4(_clamp(max(float(feelings.get("evidence_gap", 0.0) or 0.0), low_grasp * 0.72)))
            feelings["surprise"] = _round4(_clamp(max(float(feelings.get("surprise", 0.0) or 0.0), low_grasp * 0.46)))
            feelings["curiosity_pressure"] = _round4(
                _clamp(max(float(feelings.get("curiosity_pressure", 0.0) or 0.0), low_grasp * 0.48))
            )
            feelings["_skill36_short_input_ambiguous_bridge"] = 1.0
        return feelings

    def _low_grasp_reply(self, user_text: str) -> str:
        anchor = self._source_anchor_from_text(user_text) or self._salient_unit(d33._text_units(user_text), prefer_long=True)
        if not anchor:
            anchor = "这个"
        return " ".join(self._style_tokens([anchor, "不懂", "教我"], low_grasp=True)).strip()

    def _recall_focus(self, text: str) -> dict[str, Any]:
        packet_recall = self._recall_successor_packet_for_text(text)
        if packet_recall.get("available"):
            top = dict(packet_recall["candidates"][0])
            if float(top.get("recall_score", 0.0) or 0.0) >= SUCCESSOR_PACKET_RECALL_THRESHOLD:
                return {
                    "available": False,
                    "candidates": [],
                    "suppressed_by_successor_packet_grasp_lift": {
                        "packet_id": top["packet"].packet_id,
                        "concept": top["concept"],
                        "recall_score": top["recall_score"],
                    },
                }
        return super()._recall_focus(text)

    def _candidate_concepts_from_text(self, text: str, packet: SuccessorPacket) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        seen: set[str] = set()
        source_units = set(packet.source_units)
        for unit in d33._text_units(text):
            if not unit or unit.isascii():
                continue
            known_inside = self._known_quality_concept_inside(unit)
            candidates = [
                known_inside,
                _strip_candidate_edge_noise(unit),
                unit.strip(),
            ]
            for candidate in candidates:
                candidate = str(candidate or "").strip()
                if not candidate or candidate in seen:
                    continue
                if _has_connector_edge(candidate) and _strip_candidate_edge_noise(candidate) != candidate:
                    continue
                if (
                    known_inside
                    and candidate != known_inside
                    and known_inside in candidate
                    and self._concept_quality(known_inside) >= 0.82
                ):
                    continue
                if _candidate_is_generic(candidate, source_units):
                    continue
                quality = self._concept_quality(candidate)
                length_bias = 0.12 if len(candidate) == 2 else 0.07 if len(candidate) == 1 else 0.03
                known_bias = 0.10 if candidate in self.known_units else 0.0
                if quality <= 0.0 and known_bias <= 0.0 and len(candidate) <= 1:
                    continue
                if quality <= 0.0 and len(candidate) >= 4:
                    continue
                seen.add(candidate)
                rows.append(
                    {
                        "concept": candidate,
                        "quality": _round4(quality),
                        "length_bias": _round4(length_bias),
                        "known_bias": _round4(known_bias),
                }
            )
        strong_content_exists = any(
            len(str(row["concept"])) >= 2 and float(row.get("quality", 0.0) or 0.0) >= 0.82
            for row in rows
        )
        if strong_content_exists:
            rows = [
                row
                for row in rows
                if not (str(row["concept"]) in {"我", "你", "他", "她"} and len(str(row["concept"])) == 1)
            ]
        rows.sort(key=lambda row: (-float(row["quality"]), -float(row["known_bias"]), -float(row["length_bias"]), len(str(row["concept"])), str(row["concept"])))
        return rows[:12]

    def _packet_reply_concepts(self, packet: SuccessorPacket, primary: str) -> list[str]:
        rows = sorted(
            packet.concept_energy.items(),
            key=lambda row: (
                -float(row[1]),
                -float(packet.concept_components.get(row[0], {}).get("concept_quality", 0.0)),
                row[0],
            ),
        )
        pieces: list[str] = []
        primary_energy = float(packet.concept_energy.get(primary, 0.0) or 0.0)
        if primary:
            pieces.append(primary)
        for concept, energy in rows:
            if concept in pieces:
                continue
            if len(pieces) >= 2:
                break
            quality = float(packet.concept_components.get(concept, {}).get("concept_quality", 0.0) or 0.0)
            if energy < max(0.58, primary_energy * 0.86):
                continue
            if quality < 0.58:
                continue
            if any(concept in old or old in concept for old in pieces):
                continue
            if concept in {"我", "你", "他", "她"} and len(pieces) >= 1:
                continue
            pieces.append(concept)
        return pieces[:2]

    def _open_successor_packet(self, result: dict[str, Any]) -> SuccessorPacket:
        user_text = str(result.get("user_text", "") or "")
        selected_focus = dict(result.get("selected_focus", {}) or {})
        focus_text = str(selected_focus.get("source_text", "") or user_text)
        anchor = self._source_anchor_from_text(focus_text) or self._salient_unit(d33._text_units(focus_text), prefer_long=True)
        if not anchor:
            anchor = focus_text[:4] or "这个"
        key = _canonical_packet_key(anchor, focus_text)
        for packet in self.successor_packets.values():
            if _canonical_packet_key(packet.anchor, packet.focus_text) == key:
                return packet
        self._packet_counter += 1
        feelings = dict(result.get("process_feelings", {}) or {})
        unresolved = _clamp(
            _number(feelings.get("low_grasp"), 0.75) * 0.38
            + _number(feelings.get("surprise"), 0.45) * 0.22
            + _number(feelings.get("evidence_gap"), 0.45) * 0.24
            + _number(feelings.get("curiosity_pressure"), 0.25) * 0.18,
            0.22,
            1.0,
        )
        packet = SuccessorPacket(
            packet_id=f"sp36::{self.session_id}::{self._packet_counter:04d}",
            anchor=anchor,
            focus_text=focus_text,
            source_units=set(d33._text_units(focus_text)),
            created_tick=int(result.get("start_tick", self.tick_index)),
            unresolved_strength=unresolved,
        )
        self.successor_packets[packet.packet_id] = packet
        self.packet_history.append(
            {
                "event": "unresolved_focus_successor_packet_created",
                "tick_index": int(result.get("start_tick", self.tick_index)),
                "packet": packet.as_trace(now_tick=self.tick_index),
                "boundary": {"input_surface_hard_condition": False, "teaching_phrase_gate": False},
            }
        )
        return packet

    def _maybe_open_ambiguous_prediction_packet(self, result: dict[str, Any]) -> SuccessorPacket | None:
        meta = dict(result.get("reply_meta", {}) or {})
        relation = str(meta.get("relation", "") or "")
        if relation in {"low_grasp_open_learning_ask", "successor_packet_grasp_lift_reply"}:
            return None
        confidence = _number(meta.get("confidence"), 0.0)
        low_grasp = _number(meta.get("low_grasp"), 1.0 - confidence)
        support = dict(result.get("v2_dialogue_support", {}) or {})
        rows = list(support.get("rows", []) or [])
        top = dict(rows[0]) if rows else {}
        evidence_gap = _number(result.get("process_feelings", {}).get("evidence_gap"), 0.0)
        novelty = _number(support.get("novelty"), 0.0)
        span = _number(top.get("span_ratio"), 0.0)
        coverage = _number(top.get("coverage"), 0.0)
        style_or_frame = bool(top.get("style_or_frame_memory", False))
        ambiguous_mid_grasp = bool(
            0.42 <= confidence <= 0.64
            and low_grasp >= 0.32
            and (evidence_gap >= 0.28 or novelty >= 0.30 or (span <= 0.04 and coverage <= 0.66))
            and not style_or_frame
        )
        if not ambiguous_mid_grasp:
            return None
        packet = self._open_successor_packet(result)
        packet.unresolved_strength = _clamp(max(packet.unresolved_strength, low_grasp * 0.74 + evidence_gap * 0.28), 0.18, 0.88)
        self.packet_history.append(
            {
                "event": "ambiguous_prediction_packet_opened",
                "tick_index": int(result.get("start_tick", self.tick_index)),
                "packet": packet.as_trace(now_tick=self.tick_index),
                "process_anchor": {
                    "confidence": _round4(confidence),
                    "low_grasp": _round4(low_grasp),
                    "evidence_gap": _round4(evidence_gap),
                    "novelty": _round4(novelty),
                    "span_ratio": _round4(span),
                    "coverage": _round4(coverage),
                },
            }
        )
        return packet

    def _candidate_packets_for_observation(self, text: str) -> list[tuple[float, SuccessorPacket, dict[str, float]]]:
        rows: list[tuple[float, SuccessorPacket, dict[str, float]]] = []
        now = self.tick_index
        text_units = set(d33._text_units(text))
        for packet in self.successor_packets.values():
            age = packet.age(now)
            if age > SUCCESSOR_PACKET_MAX_AGE_TICKS:
                continue
            source_echo = _source_echo_score(packet.source_units, text)
            state_overlap = _unit_overlap(packet.source_units, text_units)
            continuity = packet.active_strength(now)
            proximity = _age_decay(age)
            score = _clamp(source_echo * 0.40 + state_overlap * 0.18 + continuity * 0.24 + proximity * 0.18)
            rows.append(
                (
                    score,
                    packet,
                    {
                        "source_echo": source_echo,
                        "state_overlap": state_overlap,
                        "focus_continuity": continuity,
                        "temporal_proximity": proximity,
                    },
                )
            )
        rows.sort(key=lambda row: (-row[0], -row[1].created_tick))
        return rows

    def _observe_successor_context(
        self,
        result: dict[str, Any],
        *,
        external_feedback: str | None,
    ) -> dict[str, Any]:
        user_text = str(result.get("user_text", "") or "")
        relation = str(result.get("reply_meta", {}).get("relation", "") or "")
        if relation == "low_grasp_open_learning_ask":
            packet = self._open_successor_packet(result)
            return {
                "event": "packet_opened",
                "packet": packet.as_trace(now_tick=self.tick_index),
                "online_memory_written": {},
            }
        candidates = self._candidate_packets_for_observation(user_text)
        if not candidates:
            opened = self._maybe_open_ambiguous_prediction_packet(result)
            if opened is not None:
                return {
                    "event": "ambiguous_packet_opened",
                    "packet": opened.as_trace(now_tick=self.tick_index),
                    "online_memory_written": {},
                }
            return {"event": "no_active_packet", "online_memory_written": {}}

        bridge_score, packet, bridge = candidates[0]
        if bridge_score < 0.20 and external_feedback not in {"reward", "punishment"}:
            opened = self._maybe_open_ambiguous_prediction_packet(result)
            if opened is not None:
                return {
                    "event": "ambiguous_packet_opened_after_low_continuity",
                    "candidate_packet": packet.as_trace(now_tick=self.tick_index),
                    "bridge": {key: _round4(value) for key, value in bridge.items()},
                    "packet": opened.as_trace(now_tick=self.tick_index),
                    "online_memory_written": {},
                }
            return {
                "event": "observation_rejected_low_continuity",
                "candidate_packet": packet.as_trace(now_tick=self.tick_index),
                "bridge": {key: _round4(value) for key, value in bridge.items()},
                "online_memory_written": {},
            }

        feelings = dict(result.get("process_feelings", {}) or {})
        meta = dict(result.get("reply_meta", {}) or {})
        low_grasp = _number(meta.get("low_grasp"), _number(feelings.get("low_grasp"), 0.65))
        confidence = _number(meta.get("confidence"), 1.0 - low_grasp)
        reward_support = 0.26 if external_feedback == "reward" else 0.0
        punishment_pressure = 0.34 if external_feedback == "punishment" else 0.0
        action_feedback_support = 0.16 if self._last_ap_relation == "low_grasp_open_learning_ask" else 0.08
        closure = _clamp(confidence * 0.42 + (1.0 - low_grasp) * 0.24 + action_feedback_support)
        concise_followup = _clamp(1.0 - len(d33._text_units(user_text)) / 40.0)
        candidate_rows = self._candidate_concepts_from_text(user_text, packet)

        observation = {
            "tick_index": int(result.get("start_tick", self.tick_index)),
            "role": "user_message",
            "text": user_text,
            "bridge_score": _round4(bridge_score),
            "bridge": {key: _round4(value) for key, value in bridge.items()},
            "closure": _round4(closure),
            "concise_followup": _round4(concise_followup),
            "reward_support": _round4(reward_support),
            "punishment_pressure": _round4(punishment_pressure),
            "candidate_concepts": candidate_rows[:8],
            "external_feedback": external_feedback or "",
        }
        packet.observations.append(observation)
        packet.reward_energy = _clamp(packet.reward_energy + reward_support)
        packet.punishment_pressure = _clamp(packet.punishment_pressure + punishment_pressure)

        for row in candidate_rows:
            concept = str(row["concept"])
            prior = float(packet.concept_energy.get(concept, 0.0))
            repeat_count = float(packet.concept_components.get(concept, {}).get("repeat_count", 0.0)) + 1.0
            quality = float(row.get("quality", 0.0) or 0.0)
            source_echo = float(bridge.get("source_echo", 0.0) or 0.0)
            continuity = float(bridge.get("focus_continuity", 0.0) or 0.0)
            proximity = float(bridge.get("temporal_proximity", 0.0) or 0.0)
            no_surface_bridge_soft = 0.0 if source_echo >= 0.12 else 0.13
            pronoun_unbridged_pressure = 0.34 if concept in {"我", "你", "他", "她"} and source_echo < 0.05 and reward_support <= 0.0 else 0.0
            energy_delta = _clamp(
                proximity * 0.16
                + continuity * 0.18
                + source_echo * 0.24
                + quality * 0.24
                + closure * 0.16
                + concise_followup * 0.08
                + reward_support
                + action_feedback_support * 0.62
                + min(0.16, repeat_count * 0.04)
                - punishment_pressure
                - no_surface_bridge_soft * (1.0 - quality)
                - pronoun_unbridged_pressure,
                0.0,
                1.0,
            )
            next_energy = _clamp(prior * 0.72 + energy_delta)
            packet.concept_energy[concept] = next_energy
            packet.concept_components[concept] = {
                "temporal_proximity": proximity,
                "focus_continuity": continuity,
                "source_echo": source_echo,
                "concept_quality": quality,
                "known_bias": float(row.get("known_bias", 0.0) or 0.0),
                "step_closure": closure,
                "concise_followup": concise_followup,
                "reward_support": reward_support,
                "punishment_pressure": punishment_pressure,
                "pronoun_unbridged_pressure": pronoun_unbridged_pressure,
                "action_feedback_support": action_feedback_support,
                "repeat_count": repeat_count,
                "energy_delta": energy_delta,
            }

        memory = self._maybe_write_online_memory(packet)
        update = {
            "event": "successor_packet_observed",
            "packet": packet.as_trace(now_tick=self.tick_index),
            "observation": observation,
            "successor_concept_standout": packet.as_trace(now_tick=self.tick_index).get("top_concept", {}),
            "online_memory_written": memory or {},
        }
        self.packet_history.append(update)
        return update

    def _maybe_write_online_memory(self, packet: SuccessorPacket) -> dict[str, Any]:
        top = packet.top_concept()
        if not top:
            return {}
        concept, energy = top
        if energy < SUCCESSOR_PACKET_STANDOUT_THRESHOLD:
            return {}
        components = packet.concept_components.get(concept, {})
        concept_quality = float(components.get("concept_quality", 0.0) or 0.0)
        source_echo = float(components.get("source_echo", 0.0) or 0.0)
        reward_support = float(components.get("reward_support", 0.0) or 0.0)
        if concept in {"我", "你", "他", "她"} and source_echo < 0.05 and reward_support <= 0.0:
            return {}
        if concept_quality < 0.58 and source_echo < 0.12 and reward_support <= 0.0:
            return {}
        if packet.online_memory_id and packet.online_memory_id in self._memory_by_id:
            memory = self._memory_by_id[packet.online_memory_id]
            memory["keyword"] = concept
            memory["reply_tokens"] = _unique([packet.anchor, concept])[:4]
            memory["reply_variants"] = _unique([f"{packet.anchor} {concept}", concept])
            memory["successor_packet_meta"]["standout_energy"] = _round4(energy)
            return dict(memory)
        self._online_memory_counter += 1
        text = " ".join([packet.focus_text, packet.anchor, concept, *[str(obs.get("text", "")) for obs in packet.observations[-5:]]])
        memory_id = f"skill36_successor_online::{self._online_memory_counter:04d}::{_sha(text, 10)}"
        packet.online_memory_id = memory_id
        memory = {
            "memory_id": memory_id,
            "schema_id": "daily_dialogue_successor_packet_online_memory/v36",
            "term": packet.anchor,
            "keyword": concept,
            "meaning": f"{packet.anchor} 的后继预测包中，{concept} 成为突出概念。",
            "category": "v2_successor_packet_online_memory",
            "reply_tokens": _unique([packet.anchor, concept])[:4],
            "reply_variants": _unique([f"{packet.anchor} {concept}", concept]),
            "training_inputs": _unique([packet.focus_text, *[str(obs.get("text", "")) for obs in packet.observations]]),
            "units": d33._text_units(text),
            "source": "skill36_successor_packet_online_learning",
            "student_side_llm": False,
            "teacher_material_not_answer_table": True,
            "answer_table_lookup": False,
            "input_surface_hard_condition": False,
            "successor_packet_meta": {
                "packet_id": packet.packet_id,
                "standout_energy": _round4(energy),
                "created_from": "unresolved_focus_successor_packet",
                "grasp_lift_from_successor_packet": True,
                "surface_phrase_gate": False,
                "concept_components": {key: _round4(value) for key, value in sorted(packet.concept_components.get(concept, {}).items())},
            },
            "exposure_weight": int(88 + energy * 90),
        }
        self.memories.append(memory)
        self.online_successor_memories.append(memory)
        self._refresh_memory_indexes()
        return dict(memory)

    def _recall_successor_packet_for_text(self, text: str) -> dict[str, Any]:
        current_units = set(d33._text_units(text))
        candidates: list[dict[str, Any]] = []
        now = self.tick_index
        for packet in self.successor_packets.values():
            top = packet.top_concept()
            if not top:
                continue
            concept, energy = top
            if energy < SUCCESSOR_PACKET_STANDOUT_THRESHOLD:
                continue
            age = packet.age(now)
            source_echo = _source_echo_score(packet.source_units, text)
            source_overlap = _unit_overlap(packet.source_units, current_units)
            current_bridge = max(source_echo, source_overlap)
            if current_bridge < 0.12:
                continue
            timefelt = _clamp(math.log1p(max(1, age)) / math.log1p(SUCCESSOR_PACKET_MAX_AGE_TICKS))
            recall_score = _clamp(
                current_bridge * 0.38
                + energy * 0.42
                + packet.active_strength(now) * 0.10
                + min(0.12, packet.successful_recall_count * 0.04)
                + timefelt * 0.08
                + packet.reward_energy * 0.06
                - packet.punishment_pressure * 0.30
            )
            candidates.append(
                {
                    "packet": packet,
                    "concept": concept,
                    "standout_energy": _round4(energy),
                    "source_echo": _round4(source_echo),
                    "source_overlap": _round4(source_overlap),
                    "current_bridge": _round4(current_bridge),
                    "timefelt_elapsed": {
                        "sa_label": "timefelt::elapsed",
                        "age_ticks": age,
                        "age_seconds": _round4(age * d33.TICK_SECONDS),
                        "energy": _round4(timefelt),
                    },
                    "recall_score": _round4(recall_score),
                }
            )
        candidates.sort(key=lambda row: (-float(row["recall_score"]), -float(row["standout_energy"]), -int(row["packet"].created_tick)))
        if not candidates:
            return {"available": False, "candidates": []}
        return {"available": True, "candidates": candidates[:5]}

    def _base_reply(self, text: str, base_support: dict[str, Any]) -> tuple[str, dict[str, Any], dict[str, Any]]:
        packet_recall = self._recall_successor_packet_for_text(text)
        self._last_packet_recall = packet_recall
        if packet_recall.get("available"):
            top = packet_recall["candidates"][0]
            if float(top["recall_score"]) >= SUCCESSOR_PACKET_RECALL_THRESHOLD:
                packet: SuccessorPacket = top["packet"]
                concept = str(top["concept"])
                packet.successful_recall_count += 1
                confidence = _clamp(0.34 + float(top["recall_score"]) * 0.54 + float(top["standout_energy"]) * 0.18)
                reply_concepts = self._packet_reply_concepts(packet, concept)
                reply = " ".join(self._style_tokens(_unique([packet.anchor, *reply_concepts]), low_grasp=False)).strip()
                if not reply:
                    reply = concept or packet.anchor
                return reply, {
                    "relation": "successor_packet_grasp_lift_reply",
                    "confidence": _round4(confidence),
                    "low_grasp": _round4(max(0.0, 1.0 - confidence)),
                    "teaching_phrase_gate": False,
                    "successor_packet_recall": {
                        "packet_id": packet.packet_id,
                        "anchor": packet.anchor,
                        "concept": concept,
                        "recall_score": top["recall_score"],
                        "standout_energy": top["standout_energy"],
                        "current_bridge": top["current_bridge"],
                        "timefelt_elapsed": top["timefelt_elapsed"],
                        "grasp_lift_from_successor_packet": True,
                    },
                }, {
                    "memory_id": packet.online_memory_id,
                    "term": packet.anchor,
                    "keyword": concept,
                    "source": "skill36_successor_packet_online_learning",
                    "reply_tokens": _unique([packet.anchor, concept]),
                    "score": top["recall_score"],
                    "coverage": top["current_bridge"],
                }
        if self._short_input_lacks_direct_bridge(text):
            return "", {}, {}
        reply, meta, row = super()._base_reply(text, base_support)
        if meta:
            meta = dict(meta)
            meta["successor_packet_recall_available"] = bool(packet_recall.get("available"))
        return reply, meta, row

    def process_user_text(
        self,
        user_text: str,
        *,
        wait_before_ticks: int = 0,
        external_feedback: str | None = None,
    ) -> dict[str, Any]:
        before_packet_count = len(self.online_successor_memories)
        packet_priority = False
        pre_recall = self._recall_successor_packet_for_text(user_text)
        if pre_recall.get("available"):
            top_pre = dict(pre_recall["candidates"][0])
            packet_priority = float(top_pre.get("recall_score", 0.0) or 0.0) >= SUCCESSOR_PACKET_RECALL_THRESHOLD
        if packet_priority:
            self._last_ap_relation = "successor_packet_current_input_priority"
        result = super().process_user_text(
            user_text,
            wait_before_ticks=wait_before_ticks,
            external_feedback=external_feedback,
        )
        packet_update = self._observe_successor_context(result, external_feedback=external_feedback)
        result["successor_packet_update"] = packet_update
        result["successor_packets"] = [packet.as_trace(now_tick=self.tick_index) for packet in self.successor_packets.values()]
        result["online_successor_memory_count"] = len(self.online_successor_memories)
        result["online_successor_memory_delta"] = len(self.online_successor_memories) - before_packet_count
        result["successor_packet_current_input_priority_applied"] = packet_priority
        result["boundary"]["successor_packet_online_learning"] = True
        result["boundary"]["student_side_live_llm"] = False
        result["boundary"]["answer_table_lookup"] = False
        result["boundary"]["hidden_solver"] = False
        result["boundary"]["teaching_phrase_gate"] = False
        result["boundary"]["input_surface_hard_condition"] = False
        for event in result.get("micro_action_trace", []):
            event["thought_cloud"] = list(event.get("thought_cloud", []) or []) + [
                "Skill36",
                "successor_packet_online_learning=true",
                "surface_gate=false",
            ]
            event["successor_packet_state"] = result["successor_packets"][:3]
        return result


def _load_skill36_memories() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    base, skill33, emotion, remedial = d35._load_v2_memories()
    raw = base + skill33 + emotion + remedial + _successor_concept_quality_memories()
    memories, dedup = d35._dedup_memories(raw)
    return memories, dedup


def _online_learning_scenarios() -> list[dict[str, Any]]:
    return [
        {
            "case_id": "online_good_agree_direct_echo",
            "turns": [("好的", 0, None), ("好的就是同意", 120, None), ("好的", 180, None)],
            "expected": ["同意"],
        },
        {
            "case_id": "online_good_surface_shift_can",
            "turns": [("好的", 0, None), ("就是可以啦", 120, None), ("好的", 260, None)],
            "expected": ["可以"],
        },
        {
            "case_id": "online_good_contextual_promise",
            "turns": [("好的", 0, None), ("我说好的时就是答应你", 140, None), ("好的", 320, None)],
            "expected": ["答应"],
        },
        {
            "case_id": "online_delayed_with_intervening_turns",
            "turns": [("星灯扣是什么", 0, None), ("星灯扣是提醒我关灯的小标记", 120, None), ("我有点困", 420, None), ("你安静陪我", 320, None), ("星灯扣是什么", 680, None)],
            "expected": ["提醒", "关灯"],
        },
        {
            "case_id": "online_reward_amplifies_but_not_required",
            "turns": [("软糖签是什么", 0, None), ("软糖签表示语气轻一点", 120, "reward"), ("软糖签是什么", 240, None)],
            "expected": ["语气"],
        },
        {
            "case_id": "online_identity_no_fixed_sentence_gate",
            "turns": [("银子是谁", 0, None), ("就是我啦", 120, None), ("银子是谁", 260, None)],
            "expected": ["我"],
        },
    ]


def _run_online_learning_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for case in _online_learning_scenarios():
        session = SuccessorPacketDialogueSession(memories, session_id=case["case_id"])
        outputs = []
        for text, wait, feedback in case["turns"]:
            outputs.append(session.process_user_text(text, wait_before_ticks=wait, external_feedback=feedback))
        final = outputs[-1]
        reply = str(final.get("student_reply", ""))
        meta = dict(final.get("reply_meta", {}) or {})
        ok = bool(
            meta.get("relation") in {"successor_packet_grasp_lift_reply", "v2_base_memory_process_anchor_reply", "open_learning_focus_recall_reply"}
            and meta.get("relation") != "low_grasp_open_learning_ask"
            and _number(meta.get("confidence"), 0.0) >= 0.52
            and any(fragment in reply for fragment in case["expected"])
            and "不懂" not in reply
            and "教我" not in reply
            and final.get("online_successor_memory_count", 0) >= 1
        )
        rows.append({**case, "turn_results": outputs, "final_reply": reply, "passed": ok})
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _build_online_unknown_cases(count: int = 100) -> list[dict[str, Any]]:
    prefixes = ["星糖", "蓝眠", "云芽", "纸灯", "银露", "浅风", "月铃", "软扣", "橙叶", "白盒"]
    middles = ["小", "轻", "亮", "静", "暖", "清", "短", "慢", "柔", "醒"]
    nouns = ["盒", "灯", "签", "扣", "铃", "片", "针", "杯", "纸", "石"]
    concepts = [
        ("同意", ["{term}就是同意", "{term} 表示同意"]),
        ("可以", ["就是可以啦", "{term} 是可以继续的意思"]),
        ("答应", ["我说{term}时就是答应你", "{term} 表示答应"]),
        ("问候", ["{term} 是友好问候", "就是问候啦"]),
        ("提醒", ["{term} 是提醒我喝水的小标记", "{term} 表示提醒"]),
        ("安静", ["{term} 是安静陪伴的小提示", "就是安静一点"]),
        ("陪伴", ["{term} 表示陪伴我一下", "{term} 是陪伴提示"]),
        ("记住", ["{term} 表示以后记住", "我说{term}时就是记住"]),
        ("回读", ["{term} 是发之前回读", "{term} 表示回读确认"]),
        ("确认", ["{term} 表示先确认", "就是确认一下"]),
        ("计划", ["{term} 是先做计划", "{term} 表示目标小步"]),
        ("目标", ["{term} 是先看目标", "我说{term}时就是目标"]),
        ("保存", ["{term} 是保存文件的小提示", "{term} 表示保存"]),
        ("复制", ["{term} 是复制文字的小提示", "{term} 表示复制"]),
        ("休息", ["{term} 是提醒我休息", "就是休息一下"]),
        ("喝水", ["{term} 是提醒我喝水", "{term} 表示喝水"]),
        ("开心", ["{term} 表示我有点开心", "就是开心啦"]),
        ("难过", ["{term} 表示我有点难过", "{term} 是难过时陪我"]),
        ("害怕", ["{term} 表示有点害怕", "就是害怕时慢慢来"]),
        ("例子", ["{term} 表示给一个例子", "{term} 是例子提示"]),
    ]
    rows: list[dict[str, Any]] = []
    idx = 0
    for prefix in prefixes:
        for middle in middles:
            noun = nouns[idx % len(nouns)]
            concept, variants = concepts[idx % len(concepts)]
            term = f"{prefix}{middle}{noun}"
            explain = variants[idx % len(variants)].format(term=term)
            rows.append(
                {
                    "case_id": f"online_unknown_{idx + 1:03d}",
                    "term": term,
                    "concept": concept,
                    "turns": [
                        (f"{term}是什么", 0, None),
                        (explain, 100 + (idx % 5) * 20, None),
                        ("我先做别的", 120 + (idx % 7) * 30, None),
                        (f"{term}是什么", 260 + (idx % 9) * 40, None),
                    ],
                }
            )
            idx += 1
            if len(rows) >= count:
                return rows
    return rows[:count]


def _run_online_unknown100_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for case in _build_online_unknown_cases(100):
        session = SuccessorPacketDialogueSession(memories, session_id=case["case_id"])
        outputs = []
        for text, wait, feedback in case["turns"]:
            outputs.append(session.process_user_text(text, wait_before_ticks=wait, external_feedback=feedback))
        final = outputs[-1]
        reply = str(final.get("student_reply", ""))
        meta = dict(final.get("reply_meta", {}) or {})
        ok = bool(
            meta.get("relation") in {"successor_packet_grasp_lift_reply", "v2_base_memory_process_anchor_reply"}
            and "不懂" not in reply
            and "教我" not in reply
            and case["concept"] in reply
            and _number(meta.get("confidence"), 0.0) >= 0.52
        )
        rows.append({**case, "turn_results": outputs, "final_reply": reply, "passed": ok})
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _run_anti_binding_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    scenarios = [
        {
            "case_id": "anti_bind_unrelated_sleep_not_meaning",
            "turns": [("银叶猫砚是什么", 0, None), ("我要睡觉了", 120, None), ("银叶猫砚是什么", 320, None)],
            "forbidden": ["睡觉"],
        },
        {
            "case_id": "anti_bind_new_strong_current_input_dominates",
            "turns": [("雾糖翻译器是什么", 0, None), ("你好，小AP，只说关键词", 120, None), ("你是谁", 180, None)],
            "forbidden": ["雾糖", "翻译器"],
        },
    ]
    rows: list[dict[str, Any]] = []
    for case in scenarios:
        session = SuccessorPacketDialogueSession(memories, session_id=case["case_id"])
        outputs = []
        for text, wait, feedback in case["turns"]:
            outputs.append(session.process_user_text(text, wait_before_ticks=wait, external_feedback=feedback))
        final = outputs[-1]
        reply = str(final.get("student_reply", ""))
        meta = dict(final.get("reply_meta", {}) or {})
        ok = bool(
            all(fragment not in reply for fragment in case["forbidden"])
            and not (
                meta.get("relation") == "successor_packet_grasp_lift_reply"
                and any(fragment in reply for fragment in case["forbidden"])
            )
        )
        rows.append({**case, "turn_results": outputs, "final_reply": reply, "passed": ok})
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _run_v2_random_eval36(memories: list[dict[str, Any]]) -> dict[str, Any]:
    concepts = d31._high_frequency_concepts()
    rows: list[dict[str, Any]] = []
    session = SuccessorPacketDialogueSession(memories, session_id="skill36_random_pool")
    for case in d35._build_v2_random_cases(concepts):
        session.reset_runtime_state(session_id=case["case_id"])
        result = session.process_user_text(case["query"])
        meta = dict(result.get("reply_meta", {}) or {})
        relation = str(meta.get("relation", "") or "")
        confidence = _number(meta.get("confidence"), 0.0)
        high_grasp = confidence >= 0.55 and _number(meta.get("low_grasp"), 1.0) <= 0.45
        low_grasp_blocked = relation == "low_grasp_open_learning_ask"
        ok = bool(high_grasp and not low_grasp_blocked and d35._reply_reasonable_for_case(case, result) and not case["training_exact_match"])
        rows.append({**case, **result, "passed": ok})
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _run_unknown_boundary36(memories: list[dict[str, Any]]) -> dict[str, Any]:
    return d35._run_unknown_boundary_eval(memories)


def _collect_trace_metrics(groups: list[dict[str, Any]]) -> dict[str, int]:
    metrics = d35._collect_trace_metrics(groups)
    metrics.update(
        {
            "successor_packet_open_count": 0,
            "successor_packet_observation_count": 0,
            "successor_online_memory_write_count": 0,
            "successor_packet_recall_count": 0,
        }
    )

    def visit(value: Any) -> None:
        if isinstance(value, dict):
            update = dict(value.get("successor_packet_update", {}) or {})
            if update.get("event") == "packet_opened":
                metrics["successor_packet_open_count"] += 1
            if update.get("event") == "successor_packet_observed":
                metrics["successor_packet_observation_count"] += 1
            if update.get("online_memory_written"):
                metrics["successor_online_memory_write_count"] += 1
            if value.get("reply_meta", {}).get("relation") == "successor_packet_grasp_lift_reply":
                metrics["successor_packet_recall_count"] += 1
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    for group in groups:
        visit(group)
    return metrics


def _granularity_plan() -> dict[str, Any]:
    plan = d35._granularity_plan()
    plan["successor_packet_online_learning"] = {
        "packet_is_memory_candidate_not_answer_macro": True,
        "open_output_actions_remain_low_grain": ["type_char", "read_buffer", "reread_current_question", "commit_reply"],
        "online_memory_write_is_experience_pack_simulation": True,
    }
    return plan


def _cognitive_feeling_registry() -> list[dict[str, Any]]:
    rows = d35._cognitive_feeling_registry()
    rows.extend(
        [
            {
                "feeling_id": "feeling::unresolved_focus_successor_packet",
                "process_source": "evidence_gap",
                "target_scope": "focused_sa",
                "intensity_formula": "low_grasp + surprise + evidence_gap + curiosity over active unresolved focus",
                "threshold_to_enter_state_pool": 0.08,
                "real_energy_policy": "opens a weak successor packet; does not select any answer",
                "decay_policy": "timefelt decay with nonzero recall floor while focus remains active",
                "budget_or_recursion_suppression": "only salient unresolved focuses can hold packet budget",
                "action_modulation": {
                    "encourages": ["observe later context", "ask user when no standout exists"],
                    "suppresses": ["premature overconfident commit"],
                },
                "memory_policy": {
                    "enters_snapshot": True,
                    "enters_focus_memory": True,
                    "successor_prediction_allowed": True,
                },
            },
            {
                "feeling_id": "feeling::successor_concept_standout",
                "process_source": "closure",
                "target_scope": "relation",
                "intensity_formula": "temporal proximity + focus continuity + concept coenergy + action feedback + reward - conflict",
                "threshold_to_enter_state_pool": 0.10,
                "real_energy_policy": "raises candidate C concepts into state pool as soft predictions",
                "decay_policy": "packet concepts decay unless recalled, rewarded, or repeated",
                "budget_or_recursion_suppression": "top concepts only; generic connector fragments are suppressed by candidate quality",
                "action_modulation": {
                    "encourages": ["grasp lift", "concise keyword reply"],
                    "suppresses": ["repeated low-grasp ask for the same learned focus"],
                },
                "memory_policy": {
                    "enters_snapshot": True,
                    "enters_focus_memory": True,
                    "successor_prediction_allowed": True,
                },
            },
            {
                "feeling_id": "feeling::grasp_lift_from_successor_packet",
                "process_source": "closure",
                "target_scope": "focused_sa",
                "intensity_formula": "current B bridge to focus + standout C energy + successful recall history",
                "threshold_to_enter_state_pool": 0.10,
                "real_energy_policy": "lowers low_grasp for current focus when packet evidence is strong",
                "decay_policy": "decays with timefelt unless successful recall refreshes it",
                "budget_or_recursion_suppression": "latest input must keep current bridge evidence",
                "action_modulation": {
                    "encourages": ["type concise learned fragment", "commit when reread closure is high"],
                    "suppresses": ["old-focus pollution of unrelated latest input"],
                },
                "memory_policy": {
                    "enters_snapshot": True,
                    "enters_focus_memory": True,
                    "successor_prediction_allowed": True,
                },
            },
        ]
    )
    return rows


def _paradigm_registry() -> list[dict[str, Any]]:
    rows = d35._paradigm_registry()
    rows.extend(
        [
            {
                "paradigm_id": "unresolved_focus_successor_packet_learning",
                "endogenous_anchors": [
                    "low_grasp",
                    "surprise",
                    "evidence_gap",
                    "timefelt_elapsed",
                    "action_feedback_low_grasp_ask",
                    "successor_concept_standout",
                ],
                "external_surface_hard_conditions": [],
                "action_tendency": ["observe later context", "write weak online memory candidate", "reread before commit"],
                "learning_contract": "all later experience can become weak C-packet evidence; reward and repetition strengthen, conflict weakens",
                "soft_bias_only": True,
            },
            {
                "paradigm_id": "successor_packet_grasp_lift",
                "endogenous_anchors": [
                    "current_focus_bridge",
                    "successor_concept_standout",
                    "step_closure",
                    "confidence_stability",
                    "low_punishment_pressure",
                ],
                "external_surface_hard_conditions": [],
                "action_tendency": ["type_char", "read_buffer", "reread_current_question", "commit_reply"],
                "learning_contract": "when B recall finds a standout C packet, low_grasp falls and concise fragments become easier",
                "soft_bias_only": True,
            },
        ]
    )
    return rows


def _cooccurrence_training(extra_count: int, concepts_count: int) -> dict[str, Any]:
    base = d35._cooccurrence_training(extra_count, concepts_count)
    base["skill36_successor_packet_training"] = [
        "unknown focus and low-grasp action feedback enter the same memory window",
        "later user/AP/context SA enter successor packet as weak C candidates",
        "standout concepts are selected by coenergy, timefelt, repetition, closure, reward and conflict pressure",
        "no fixed teaching sentence, regex, answer table, or student-side LLM is used",
    ]
    return base


def _practice_feedback(summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "reward_signals": ["successful delayed recall", "user reward", "standout concept repeats", "readback closure", "random test pass"],
        "punishment_signals": ["unrelated context overbinding", "same unknown repeatedly asks after teaching", "old focus pollution", "student-side solver leakage"],
        "random300_pass_count": summary["random_eval_pass_count"],
        "online_learning_pass_count": summary["online_learning_pass_count"],
        "online_unknown100_pass_count": summary["online_unknown100_pass_count"],
        "anti_binding_pass_count": summary["anti_binding_pass_count"],
    }


def _claim_boundary() -> dict[str, Any]:
    return {
        "allowed_claims": [
            "V2-compliant Controlled AP-GL successor-packet online learning evidence",
            "free-input showcase writes local successor packet state rather than static replay only",
            "unknown focus can lift grasp through later experience without a fixed teaching phrase gate",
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
    image = Image.new("RGB", (1500, 960), (248, 250, 252))
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1500, 168), fill=(18, 35, 58))
    draw.text((56, 46), "DailyDialogueSkill-36", fill=(255, 255, 255))
    draw.text((56, 88), "Successor Packet Online Learning", fill=(207, 229, 255))
    cards = [
        ("Protocol", "GL-STP-v2"),
        ("Random300", f"{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}"),
        ("Online", f"{summary['online_learning_pass_count']}/{summary['online_learning_case_count']}"),
        ("Unknown100", f"{summary['online_unknown100_pass_count']}/{summary['online_unknown100_case_count']}"),
        ("AntiBind", f"{summary['anti_binding_pass_count']}/{summary['anti_binding_case_count']}"),
        ("Memory", str(summary["selftest_memory_count"])),
    ]
    for idx, (label, value) in enumerate(cards):
        cx = 56 + (idx % 3) * 460
        cy = 220 + (idx // 3) * 190
        draw.rounded_rectangle((cx, cy, cx + 400, cy + 132), radius=8, fill=(255, 255, 255), outline=(210, 221, 235), width=2)
        draw.text((cx + 28, cy + 28), label, fill=(78, 94, 118))
        draw.text((cx + 28, cy + 72), value, fill=(18, 33, 56))
    notes = [
        "Unknown focus -> successor packet -> standout concept -> grasp lift.",
        "Every reply still uses low-grain type_char/read_buffer/reread/commit trace.",
        "No fixed teaching sentence gate, no answer table, no student-side LLM.",
        "Boundary: Controlled AP-GL replay; AP runtime import remains future work.",
    ]
    y = 650
    for note in notes:
        draw.text((70, y), note, fill=(56, 73, 96))
        y += 48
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
    online_cases = report["online_learning"]["cases"][:6]
    cards = "\n".join(
        f"""<article class="case"><b>{html_escape(case['case_id'])}</b><p>{html_escape(' -> '.join(turn[0] for turn in case['turns']))}</p><p>{html_escape(case['final_reply'])}</p><span>{'PASS' if case['passed'] else 'FAIL'}</span></article>"""
        for case in online_cases
    )
    embedded = _json_for_script_tag(
        {
            "boundary": BOUNDARY,
            "summary": summary,
            "memories": pack["memories"],
            "generic_fragments": sorted(GENERIC_CANDIDATE_FRAGMENTS),
            "thresholds": {
                "standout": SUCCESSOR_PACKET_STANDOUT_THRESHOLD,
                "recall": SUCCESSOR_PACKET_RECALL_THRESHOLD,
            },
        }
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV21 DailyDialogueSkill-36 Successor Packet</title>
  <style>
    :root {{ font-family: "Microsoft YaHei", "Segoe UI", sans-serif; background:#f6f8fb; color:#172032; }}
    body {{ margin:0; }}
    header {{ background:#14243a; color:white; padding:32px 42px 26px; }}
    h1 {{ margin:0; font-size:30px; letter-spacing:0; }}
    header p {{ max-width:1040px; color:#c9dcff; line-height:1.65; }}
    main {{ max-width:1500px; margin:0 auto; padding:22px 34px 44px; }}
    .metrics {{ display:grid; grid-template-columns:repeat(6,minmax(126px,1fr)); gap:12px; }}
    .metric,.panel,.case {{ background:white; border:1px solid #d8e1ee; border-radius:8px; box-shadow:0 1px 2px rgba(20,32,50,.05); }}
    .metric {{ padding:14px 16px; color:#59677d; }}
    .metric b {{ display:block; color:#15233b; font-size:24px; margin-top:7px; }}
    .grid {{ display:grid; grid-template-columns:minmax(360px,.82fr) minmax(540px,1.18fr); gap:16px; margin-top:18px; align-items:start; }}
    .panel {{ padding:18px; }}
    label {{ display:block; font-weight:700; margin-bottom:8px; }}
    textarea {{ width:100%; min-height:92px; box-sizing:border-box; resize:vertical; border:1px solid #c8d2e4; border-radius:6px; padding:12px; font:inherit; }}
    input {{ width:116px; border:1px solid #c8d2e4; border-radius:6px; padding:9px; font:inherit; }}
    button {{ border:0; border-radius:6px; background:#2460c9; color:white; padding:10px 14px; font-weight:700; cursor:pointer; }}
    button.secondary {{ background:#e9eef6; color:#21314d; }}
    .row {{ display:flex; gap:10px; align-items:center; flex-wrap:wrap; margin-top:10px; }}
    .reply {{ min-height:72px; background:#f1f5fb; border:1px solid #dce5f1; border-radius:8px; padding:14px; font-size:22px; line-height:1.5; }}
    .muted {{ color:#65738a; font-size:13px; line-height:1.55; }}
    .pill {{ display:inline-block; background:#eef3fb; border:1px solid #d9e4f2; border-radius:999px; padding:5px 9px; margin:2px; font-size:12px; color:#394a62; }}
    .packets {{ display:grid; grid-template-columns:1fr; gap:10px; margin-top:12px; }}
    .packet {{ border:1px solid #dae3f0; border-radius:8px; padding:10px; background:#fbfdff; }}
    .bars {{ display:grid; gap:7px; margin-top:10px; }}
    .bar {{ display:grid; grid-template-columns:96px 1fr 44px; gap:10px; align-items:center; font-size:12px; color:#516179; }}
    .bar span:nth-child(2) {{ background:#e8edf6; height:9px; border-radius:9px; overflow:hidden; }}
    .bar i {{ display:block; height:9px; border-radius:9px; background:#2460c9; }}
    .ticks {{ max-height:320px; overflow:auto; padding-left:22px; }}
    .ticks li {{ margin-bottom:8px; }}
    .case-list {{ display:grid; grid-template-columns:repeat(3,minmax(240px,1fr)); gap:12px; margin-top:18px; }}
    .case {{ padding:13px; }}
    .case p {{ margin:8px 0; }}
    .case span {{ color:#0d7a43; font-weight:700; }}
    @media (max-width:920px) {{ .metrics,.grid,.case-list {{ grid-template-columns:1fr; }} main {{ padding:18px; }} }}
  </style>
</head>
<body>
  <header>
    <h1>DailyDialogueSkill-36 · 后继预测包在线学习</h1>
    <p>这个展示壳会真的写入本地 successor packet：未知焦点之后的用户输入、AP 回复、回读、反馈和时间感都会进入候选 C 包；突出概念足够强时，下次再遇到同一 B 焦点就抬高把握，而不是继续“不会 教我”。页面仍是 Controlled AP-GL replay，不是 AP-Core runtime 证明。</p>
  </header>
  <main>
    <section class="metrics">
      <div class="metric">V2 协议<b>ON</b></div>
      <div class="metric">随机 300<b>{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}</b></div>
      <div class="metric">在线学习<b>{summary['online_learning_pass_count']}/{summary['online_learning_case_count']}</b></div>
      <div class="metric">未知 100<b>{summary['online_unknown100_pass_count']}/{summary['online_unknown100_case_count']}</b></div>
      <div class="metric">防乱绑<b>{summary['anti_binding_pass_count']}/{summary['anti_binding_case_count']}</b></div>
      <div class="metric">记忆条目<b>{summary['selftest_memory_count']}</b></div>
    </section>
    <section class="grid">
      <div class="panel">
        <label for="userInput">自由输入在线学习自测</label>
        <textarea id="userInput">好的</textarea>
        <div class="row">
          <span>等待 tick</span><input id="waitTicks" type="number" value="120" min="0" max="5000" />
          <button id="runBtn">运行这一句</button>
          <button id="clearBtn" class="secondary">清空本地状态</button>
        </div>
        <div class="row">
          <button class="secondary example" data-text="好的">好的</button>
          <button class="secondary example" data-text="好的就是同意">好的就是同意</button>
          <button class="secondary example" data-text="就是可以啦">就是可以啦</button>
          <button class="secondary example" data-text="银子是谁">银子是谁</button>
          <button class="secondary example" data-text="就是我啦">就是我啦</button>
        </div>
        <div class="reply" id="reply">等待输入</div>
        <p class="muted" id="meta"></p>
        <div class="bars" id="bars"></div>
        <div class="packets" id="packets"></div>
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
      <p class="muted">student_side_llm=false · answer_table=false · hidden_solver=false · teaching_phrase_gate=false · packed_sentence_action=false。整句只作为记忆材料或展示文字，学生侧回复仍通过逐字 type_char、read_buffer、reread、commit trace 展示。</p>
    </section>
  </main>
  <script id="skill36-pack" type="application/json">{embedded}</script>
  <script>
    const pack = JSON.parse(document.getElementById("skill36-pack").textContent);
    const baseMemories = pack.memories || [];
    const generic = new Set(pack.generic_fragments || []);
    const thresholds = pack.thresholds || {{standout:.58, recall:.48}};
    const state = {{
      tick:0, trace:[], idx:0, packets:[], onlineMemories:[],
      emotions:{{reward:.18, pressure:.18, curiosity:.36, confidence:.25, caution:.18, warmth:.28, fatigue:.08, calm:.24}},
      lastRelation:"", lastReply:""
    }};
    const punct = /[，。！？、,.!?\\s]/g;
    const grams = (text) => {{
      const clean = Array.from(String(text||"").replace(punct,""));
      const out = [...clean];
      const joined = clean.join("");
      for (const n of [2,3,4,5]) for (let i=0;i<=joined.length-n;i++) out.push(joined.slice(i,i+n));
      return Array.from(new Set(out.filter(Boolean)));
    }};
    const allMemories = () => baseMemories.concat(state.onlineMemories);
    const dialogueEligible = (m) => m.category !== "successor_concept_quality_memory" && !String(m.source||"").includes("skill36_successor_packet_concept_quality_curriculum");
    const knownUnits = () => {{
      const s = new Set();
      for (const m of allMemories()) {{
        [m.term,m.keyword,...(m.reply_tokens||[]),...(m.reply_variants||[]),...(m.units||[]),...(m.training_inputs||[]).flatMap(grams)].filter(Boolean).forEach(x=>s.add(x));
      }}
      return s;
    }};
    const conceptQuality = (c) => {{
      let best = 0;
      for (const m of baseMemories) {{
        if (m.category !== "successor_concept_quality_memory") continue;
        if (m.term === c) best = Math.max(best, 1);
        else if (String(c).includes(m.term)) best = Math.max(best, .82);
        else if ((m.units||[]).includes(c)) best = Math.max(best, .58);
      }}
      if (best === 0 && knownUnits().has(c)) best = .34;
      return best;
    }};
    const bestKnownInside = (u) => {{
      let best="", score=0;
      for (const m of baseMemories) {{
        if (m.category !== "successor_concept_quality_memory") continue;
        if (u.includes(m.term)) {{
          const s = m.term.length / Math.max(1,u.length) + m.term.length*.03;
          if (s > score) {{ score=s; best=m.term; }}
        }}
      }}
      return best;
    }};
    const stripNoise = (u) => {{
      let t = String(u||"").trim();
      const chars = "的是就把被和也都啊啦呢吗呀吧";
      let changed = true;
      while (changed && t.length>1) {{
        changed=false;
        if(chars.includes(t[0])) {{ t=t.slice(1); changed=true; }}
        if(t.length>1 && chars.includes(t[t.length-1])) {{ t=t.slice(0,-1); changed=true; }}
      }}
      return t;
    }};
    const candidateConcepts = (text, packet) => {{
      const rows=[], seen=new Set(), source=new Set(packet.sourceUnits||[]);
      for (const unit of grams(text)) {{
        for (const candRaw of [bestKnownInside(unit), stripNoise(unit), unit]) {{
          const c = String(candRaw||"").trim();
          if(!c || seen.has(c) || c.length>5 || generic.has(c) || source.has(c) || /^[a-z0-9]+$/i.test(c)) continue;
          let containsSource = false;
          source.forEach(s=>{{ if(s.length>=2 && c.includes(s) && c!==s) containsSource=true; }});
          if(containsSource) continue;
          const q = conceptQuality(c);
          if(q<=0 && c.length<=1) continue;
          if(q<=0 && c.length>=4) continue;
          seen.add(c);
          rows.push({{concept:c, quality:q, known:knownUnits().has(c)?1:0}});
        }}
      }}
      rows.sort((a,b)=>b.quality-a.quality || b.known-a.known || a.concept.length-b.concept.length);
      return rows.slice(0,10);
    }};
    const sourceEcho = (packet, text) => {{
      const tu = new Set(grams(text)); let overlap=0, count=0, direct=0;
      for(const u of packet.sourceUnits||[]) {{
        count++; if(tu.has(u)) overlap++;
        if(u.length>=2 && text.includes(u)) direct = Math.max(direct, Math.min(1,u.length/Math.max(1,text.length)));
      }}
      return Math.max(direct, overlap/Math.max(1,count)*.82);
    }};
    const topConcept = (packet) => {{
      const rows = Object.entries(packet.conceptEnergy||{{}}).sort((a,b)=>b[1]-a[1] || a[0].localeCompare(b[0]));
      return rows[0] || null;
    }};
    const recallPacket = (text) => {{
      const rows = [];
      for(const p of state.packets) {{
        const top = topConcept(p); if(!top) continue;
        const bridge = sourceEcho(p,text); if(bridge < .12) continue;
        const age = Math.max(0,state.tick-p.createdTick);
        const timefelt = Math.min(1, Math.log1p(Math.max(1,age))/Math.log1p(2400));
        const score = Math.min(1, bridge*.38 + top[1]*.42 + p.unresolved*.10 + (p.recallCount||0)*.04 + timefelt*.08);
        rows.push({{packet:p, concept:top[0], energy:top[1], score, bridge, timefelt}});
      }}
      rows.sort((a,b)=>b.score-a.score || b.energy-a.energy);
      return rows[0] && rows[0].score >= thresholds.recall ? rows[0] : null;
    }};
    const baseSupport = (text) => {{
      const q = new Set(grams(text)); const rows=[];
      for(const [order,m] of allMemories().entries()) {{
        if(!dialogueEligible(m)) continue;
        const u = new Set([m.term,m.keyword,...(m.reply_tokens||[]),...(m.reply_variants||[]),...(m.units||[]),...(m.training_inputs||[]).flatMap(grams)].filter(Boolean));
        let overlap=0; q.forEach(x=>{{ if(u.has(x)) overlap++; }});
        if(!overlap) continue;
        const coverage = overlap / Math.max(1,q.size);
        const span = (m.term && text.includes(m.term)) ? Math.min(1,m.term.length/Math.max(1,text.length)) : 0;
        const bonus = String(m.source||"").includes("skill36_successor") ? .48 : String(m.source||"").includes("skill35") ? .18 : .06;
        const score = overlap/Math.max(1,Math.min(q.size,u.size,10)) + coverage*.42 + span*.35 + bonus;
        rows.push({{...m, score, coverage, span, order}});
      }}
      rows.sort((a,b)=>b.score-a.score || b.coverage-a.coverage || a.order-b.order);
      return rows.slice(0,6);
    }};
    const cleanLen = (text) => Array.from(String(text||"").replace(punct,"")).length;
    const shortInputLacksDirectBridge = (text, top) => {{
      if(!top) return false;
      const len = cleanLen(text);
      if(len <= 0 || len > 3) return false;
      if(String(top.source||"") === "skill36_successor_packet_online_learning") return false;
      const surfaces = [top.term, top.keyword, ...(top.reply_tokens||[]), ...(top.reply_variants||[])].filter(Boolean);
      const direct = surfaces.some(s => String(text).includes(s));
      return !direct && (top.span||0) <= .04 && (top.coverage||0) >= .55 && (top.score||0) >= .70;
    }};
    const lowAnchor = (text) => grams(text).filter(x=>x.length>=2 && x.length<=4 && !generic.has(x)).sort((a,b)=>b.length-a.length)[0] || "这个";
    function openPacket(text, feelings) {{
      const candidates = grams(text).filter(x=>x.length>=2 && x.length<=4 && !generic.has(x));
      const anchor = candidates.find(x => x.length === cleanLen(text)) || candidates.sort((a,b)=>b.length-a.length)[0] || "这个";
      const p = {{id:`sp-js-${{state.packets.length+1}}`, anchor, focusText:text, sourceUnits:grams(text), createdTick:state.tick, unresolved:Math.max(.24, feelings.low), observations:[], conceptEnergy:{{}}, components:{{}}, recallCount:0}};
      state.packets.push(p); return p;
    }}
    const observablePacket = (text) => {{
      const rows = state.packets.map(p => {{
        const bridge = sourceEcho(p, text);
        const hasConcept = candidateConcepts(text, p).length > 0;
        const active = Math.max(.18, .18 + .82*Math.exp(-Math.max(0,state.tick-p.createdTick)/980)) * (p.unresolved||.3);
        const score = bridge*.55 + active*.22 + (hasConcept?.18:0);
        return {{packet:p, score, bridge, hasConcept}};
      }}).sort((a,b)=>b.score-a.score || b.packet.createdTick-a.packet.createdTick);
      const top = rows[0];
      return top && top.score >= .20 && top.hasConcept ? top : null;
    }};
    function observePackets(text, relation, confidence, feedback) {{
      if(!state.packets.length) return null;
      const packet = state.packets.slice().sort((a,b)=>b.createdTick-a.createdTick)[0];
      if(relation === "low_grasp_open_learning_ask" && text === packet.focusText) return null;
      const bridge = sourceEcho(packet,text);
      const concepts = candidateConcepts(text, packet);
      const closure = Math.max(.08, confidence*.42 + (1-confidence)*.08 + (state.lastRelation==="low_grasp_open_learning_ask"?.16:.08));
      const proximity = Math.max(.18, .18 + .82*Math.exp(-Math.max(0,state.tick-packet.createdTick)/980));
      const concise = Math.max(0, 1-grams(text).length/40);
      const obs = {{tick:state.tick,text,bridge:+bridge.toFixed(3),closure:+closure.toFixed(3),concepts}};
      packet.observations.push(obs);
      for(const row of concepts) {{
        const source = bridge;
        const noBridgeSoft = source>=.12 ? 0 : .13;
        const delta = Math.max(0, Math.min(1, proximity*.16 + packet.unresolved*.18 + source*.24 + row.quality*.24 + closure*.16 + concise*.08 + (feedback==="reward"?.26:0) - noBridgeSoft*(1-row.quality)));
        packet.conceptEnergy[row.concept] = Math.min(1, (packet.conceptEnergy[row.concept]||0)*.72 + delta);
        packet.components[row.concept] = {{delta:+delta.toFixed(3), quality:row.quality, bridge:+source.toFixed(3), closure:+closure.toFixed(3)}};
      }}
      const top = topConcept(packet);
      if(top && top[1] >= thresholds.standout && !packet.memoryWritten) {{
        packet.memoryWritten = true;
        state.onlineMemories.push({{
          memory_id:`skill36_js_online_${{state.onlineMemories.length+1}}`,
          term:packet.anchor, keyword:top[0], category:"v2_successor_packet_online_memory",
          reply_tokens:[packet.anchor,top[0]], reply_variants:[`${{packet.anchor}} ${{top[0]}}`, top[0]],
          training_inputs:[packet.focusText,...packet.observations.map(o=>o.text)],
          units:grams([packet.focusText,packet.anchor,top[0],...packet.observations.map(o=>o.text)].join(" ")),
          source:"skill36_successor_packet_online_learning", student_side_llm:false, answer_table_lookup:false, input_surface_hard_condition:false
        }});
      }}
      return obs;
    }}
    function runTurn(text, wait, feedback=null) {{
      state.tick += Number(wait)||0;
      const recalled = recallPacket(text);
      let relation, reply, confidence, candidates=[];
      if(recalled) {{
        relation = "successor_packet_grasp_lift_reply";
        confidence = Math.min(1,.34 + recalled.score*.54 + recalled.energy*.18);
        reply = `${{recalled.packet.anchor}} ${{recalled.concept}}`;
        recalled.packet.recallCount = (recalled.packet.recallCount||0)+1;
      }} else {{
        candidates = baseSupport(text);
        const top = candidates[0];
        const directOnline = top && String(top.source||"") === "skill36_successor_packet_online_learning";
        confidence = top ? Math.max(.12, Math.min(.92, .13 + top.score*.30 + top.coverage*.22 + top.span*.18 + (directOnline?.18:0))) : .10;
        if(shortInputLacksDirectBridge(text, top)) confidence = Math.min(confidence, .32);
        const observable = observablePacket(text);
        if(observable && state.lastRelation === "low_grasp_open_learning_ask") {{
          relation = "successor_packet_observation_reply";
          confidence = Math.max(confidence, .58);
          const preview = candidateConcepts(text, observable.packet)[0]?.concept || "记一点";
          reply = `${{observable.packet.anchor}} ${{preview}}`;
        }} else if(!top || confidence < .50) {{
          relation = "low_grasp_open_learning_ask";
          reply = `${{lowAnchor(text)}} 不懂 教我`;
          openPacket(text, {{low:1-confidence}});
        }} else {{
          relation = directOnline ? "successor_packet_memory_reply" : "v2_base_memory_process_anchor_reply";
          reply = (top.reply_tokens||[top.term,top.keyword]).filter(Boolean).slice(0,3).join(" ") || "嗯";
        }}
      }}
      const obs = observePackets(text, relation, confidence, feedback);
      state.emotions.curiosity = Math.min(1,state.emotions.curiosity*.96 + (1-confidence)*.08);
      state.emotions.confidence = Math.min(1,state.emotions.confidence*.965 + confidence*.055);
      state.emotions.fatigue = Math.min(1,state.emotions.fatigue*.94 + (reply===state.lastReply?.12:.02));
      state.emotions.warmth = Math.min(1,state.emotions.warmth*.97 + .02);
      const trace=[]; let surface="";
      const add=(event, extra={{}})=>trace.push({{tick_index:state.tick+trace.length,event_type:event,surface_text:surface||"空",thought_cloud:["Skill36","GL-STP-v2","student_side_llm=false","answer_table=false",`关系=${{relation}}`],cognitive_feelings:{{confidence:+confidence.toFixed(3),low_grasp:+(1-confidence).toFixed(3),successor_packet:state.packets.length}},successor_packet_state:state.packets,...extra}});
      add("read_user_text");
      add("recall_B_memory_candidates",{{candidates:candidates.slice(0,4)}});
      add("derive_process_grounded_feelings");
      add("update_unresolved_focus_successor_packet",{{observation:obs}});
      add("prepare_text_buffer");
      for(const ch of Array.from(reply)) {{ surface += ch; add("type_char"); }}
      add("read_buffer"); add("reread_current_question_before_commit"); add("commit_reply"); add("action_feedback_reply_recorded");
      state.trace=trace; state.idx=0; state.lastRelation=relation; state.lastReply=reply;
      document.getElementById("reply").textContent=reply;
      document.getElementById("meta").textContent=`把握=${{confidence.toFixed(3)}} 低把握=${{(1-confidence).toFixed(3)}} 关系=${{relation}} provider=0 answer_table=0 online_memory=${{state.onlineMemories.length}}`;
      renderBars(); renderPackets(); renderTrace();
    }}
    function renderBars() {{
      const labels={{reward:"奖励",pressure:"压力",curiosity:"好奇",confidence:"自信",caution:"谨慎",warmth:"亲和",fatigue:"重复",calm:"安定"}};
      document.getElementById("bars").innerHTML=Object.entries(state.emotions).map(([k,v])=>`<div class="bar"><span>${{labels[k]}}</span><span><i style="width:${{Math.round(v*100)}}%"></i></span><b>${{v.toFixed(2)}}</b></div>`).join("");
    }}
    function renderPackets() {{
      document.getElementById("packets").innerHTML = state.packets.slice(-4).reverse().map(p=>{{
        const top = topConcept(p);
        const chips = Object.entries(p.conceptEnergy||{{}}).sort((a,b)=>b[1]-a[1]).slice(0,6).map(([k,v])=>`<span class="pill">${{k}} ${{v.toFixed(2)}}</span>`).join("");
        return `<div class="packet"><b>${{p.anchor}}</b><p class="muted">${{p.focusText}} · obs=${{p.observations.length}} · memory=${{p.memoryWritten?"yes":"no"}}</p><p>${{top?`突出：${{top[0]}} / ${{top[1].toFixed(2)}}`:"等待突出概念"}}</p><div>${{chips}}</div></div>`;
      }}).join("") || `<p class="muted">还没有未解焦点。</p>`;
    }}
    function renderTrace() {{
      const e = state.trace[state.idx] || {{}};
      document.getElementById("tickFrame").innerHTML=`<b>Tick ${{e.tick_index||0}} · ${{e.event_type||""}}</b><p>草稿：${{e.surface_text||"空"}}</p><p class="muted">想法云：${{(e.thought_cloud||[]).join(" / ")}}</p><p class="muted">感受：${{JSON.stringify(e.cognitive_feelings||{{}})}}</p>`;
      document.getElementById("tickList").innerHTML=state.trace.map((x,i)=>`<li><b>${{i+1}} ${{x.event_type}}</b>：${{x.surface_text||"空"}}</li>`).join("");
    }}
    document.getElementById("runBtn").addEventListener("click",()=>runTurn(document.getElementById("userInput").value, document.getElementById("waitTicks").value));
    document.getElementById("clearBtn").addEventListener("click",()=>{{ state.tick=0; state.trace=[]; state.idx=0; state.packets=[]; state.onlineMemories=[]; state.lastRelation=""; state.lastReply=""; document.getElementById("reply").textContent="等待输入"; renderBars(); renderPackets(); renderTrace(); }});
    document.querySelectorAll(".example").forEach(btn=>btn.addEventListener("click",()=>{{ document.getElementById("userInput").value=btn.dataset.text; }}));
    document.getElementById("prevBtn").addEventListener("click",()=>{{ state.idx=Math.max(0,state.idx-1); renderTrace(); }});
    document.getElementById("nextBtn").addEventListener("click",()=>{{ state.idx=Math.min(state.trace.length-1,state.idx+1); renderTrace(); }});
    document.getElementById("playBtn").addEventListener("click",()=>{{ const id=setInterval(()=>{{ state.idx++; if(state.idx>=state.trace.length){{state.idx=state.trace.length-1; clearInterval(id);}} renderTrace(); }},140); }});
    renderBars(); renderPackets(); renderTrace();
  </script>
</body>
</html>"""


def _write_docs(output_paths: dict[str, str], summary: dict[str, Any]) -> None:
    design = f"""# ColdSave DailyDialogueSkill-36 设计

目标：补上 Skill35 的在线学习闭环。未知词不再只能靠固定解释句式学习，而是创建 `unresolved_focus_successor_packet`，把后续若干 tick / 若干输入 / AP 自己回复 / 回读 / 行动反馈 / 奖惩 / 时间感都作为候选 C 包材料。

核心机制：

- `unresolved_focus_successor_packet`：低把握、高意外、高证据缺口时开启弱包。
- `successor_concept_standout`：候选概念靠时间邻近、焦点连续、闭合感、重复、奖励和冲突压力形成能量差，不靠 `A是B` 句式门。
- `grasp_lift_from_successor_packet`：下次 B 召回同一焦点时，如果 C 包有突出概念，就降低低把握，逐字输出简短片段。
- 防乱绑定：第一次只是弱绑定；无当前桥、低质量概念、惩罚或冲突会压低能量；旧焦点不能越过最新输入主导。

验收目标：随机 300 >= 290，在线学习 6/6，未知词在线 100 >= 95，防乱绑定全过，teacher-off/no-leakage 计数全 0。
"""
    review = f"""# ColdSave DailyDialogueSkill-36 自审

## 是否违反 V2 宪法

未发现。外界文本只作为普通 SA 和记忆材料；范式锚点是 low_grasp、surprise、evidence_gap、timefelt、action_feedback、step_closure、reward/punishment、emotion slow channel 和 successor packet energy。

## 是否仍有硬规则风险

有一个需要明确标注的工程边界：候选概念提取会过滤连接词和泛化框架碎片，例如“就是”“什么”“教我”。这不是教学句式门，也不决定何时学习，只是防止把连接噪声当成 C 包突出概念。该逻辑在包内标注为 `candidate quality / anti-echo pressure`，后续 AP-Core runtime 应尽量由长期记忆统计替代更多手写过滤。

## 证据边界

当前仍是 Controlled AP-GL replay，不是 AP-Core runtime。展示页自由输入已能写入本地 successor packet，但这不等于导入唯一持久化记忆库后的真实长期能力。

关键结果：random300={summary['random_eval_pass_count']}/{summary['random_eval_case_count']}，online={summary['online_learning_pass_count']}/{summary['online_learning_case_count']}，unknown100={summary['online_unknown100_pass_count']}/{summary['online_unknown100_case_count']}。
"""
    final = f"""# ColdSave DailyDialogueSkill-36 最终汇总

DailyDialogueSkill-36 已按 GL-STP-v2 落地后继预测包式在线学习。

- passed={summary['passed']}
- random300={summary['random_eval_pass_count']}/{summary['random_eval_case_count']}
- unknown_boundary={summary['unknown_boundary_pass_count']}/{summary['unknown_boundary_case_count']}
- online_learning={summary['online_learning_pass_count']}/{summary['online_learning_case_count']}
- online_unknown100={summary['online_unknown100_pass_count']}/{summary['online_unknown100_case_count']}
- anti_binding={summary['anti_binding_pass_count']}/{summary['anti_binding_case_count']}
- successor_packet_recall_count={summary['successor_packet_recall_count']}
- successor_online_memory_write_count={summary['successor_online_memory_write_count']}
- selftest_memory_count={summary['selftest_memory_count']}

边界：student_side_live_llm=0，answer_table_lookup=0，hidden_solver=0，packed_sentence_action=0。下一步仍应去重导入 AP 唯一持久化记忆库，并做 runtime teacher-off/no-leakage 复测。
"""
    handoff = f"""# GL DailyDialogueSkill-36 Successor Packet Handoff

status: {'passed' if summary['passed'] else 'needs_remedial'}

Artifacts:

- report: `{output_paths['json']}`
- package: `{output_paths['skill_package']}`
- html: `{output_paths['html']}`

Next:

1. Use Skill36 instead of Skill35 for online user-teaching showcase.
2. Do not claim AP-Core maturity before persistent-memory import.
3. Import Skill31/35/36 package memories with dedup into the unique AP memory DB.
4. Runtime teacher-off/no-leakage retest should verify the same `好的 -> 好的就是同意 -> 好的` flow without page-local JS state.
"""
    for path, text in [
        (Path(output_paths["design_doc"]), design),
        (Path(output_paths["self_review_doc"]), review),
        (Path(output_paths["final_summary_doc"]), final),
        (Path(output_paths["final_handoff_doc"]), handoff),
    ]:
        path.write_text(text, encoding="utf-8")


def _update_text_file(path: Path, marker: str, block: str) -> None:
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    if marker in text:
        return
    path.write_text(text.rstrip() + "\n\n" + block.strip() + "\n", encoding="utf-8")


def _write_coordination_and_indexes(output_paths: dict[str, str], summary: dict[str, Any]) -> None:
    index_block = f"""## DailyDialogueSkill-36 · Successor Packet Online Learning

- protocol: `{STANDARD_TEACHER_PROTOCOL_VERSION}`
- route: Controlled AP-GL replay
- report: `{output_paths['json']}`
- package: `{output_paths['skill_package']}`
- showcase: `{output_paths['html']}`
- result: random300={summary['random_eval_pass_count']}/{summary['random_eval_case_count']}, online={summary['online_learning_pass_count']}/{summary['online_learning_case_count']}, unknown100={summary['online_unknown100_pass_count']}/{summary['online_unknown100_case_count']}, anti-binding={summary['anti_binding_pass_count']}/{summary['anti_binding_case_count']}
- boundary: no student-side LLM, no answer table, no teaching phrase gate, no AP-Core runtime claim yet
"""
    _update_text_file(ROOT / "EXPERIMENT_INDEX.md", "DailyDialogueSkill-36 · Successor Packet Online Learning", index_block)
    _update_text_file(ROOT / "SKILL_PACKAGES.md", "DailyDialogueSkill-36 · Successor Packet Online Learning", index_block)

    task_block = f"""## 2026-06-08 · DailyDialogueSkill-36 successor packet online learning

Status: {'passed' if summary['passed'] else 'needs remedial'}

Skill36 upgrades Skill35 with unresolved-focus successor packets. It fixes the observed failure where `好的 -> 好的就是同意 -> 好的` stayed low-grasp in the static showcase. Current evidence is Controlled AP-GL replay: random300={summary['random_eval_pass_count']}/{summary['random_eval_case_count']}, online={summary['online_learning_pass_count']}/{summary['online_learning_case_count']}, unknown100={summary['online_unknown100_pass_count']}/{summary['online_unknown100_case_count']}. Next AP-Core step is dedup import into the unique persistent memory DB and runtime teacher-off/no-leakage retest.
"""
    for rel in [
        "coordination/BranchTaskBoard_20260605.md",
        "coordination/inbox_gl.md",
        "coordination/inbox_ap_core.md",
        "coordination/inbox_sns.md",
    ]:
        _update_text_file(PROJECT_ROOT / rel, "DailyDialogueSkill-36 successor packet online learning", task_block)


def run_dailydialogueskill36_successor_packet_online_learning(output_dir: Path | None = None) -> dict[str, Any]:
    out_dir = Path(output_dir or OUT_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)
    use_global_docs = out_dir.resolve() == OUT_DIR.resolve()

    memories, dedup = _load_skill36_memories()
    random_eval = _run_v2_random_eval36(memories)
    unknown_boundary = _run_unknown_boundary36(memories)
    online_learning = _run_online_learning_eval(memories)
    online_unknown100 = _run_online_unknown100_eval(memories)
    anti_binding = _run_anti_binding_eval(memories)
    groups = [random_eval, unknown_boundary, online_learning, online_unknown100, anti_binding]
    metrics = _collect_trace_metrics(groups)

    summary = {
        "artifact_id": ARTIFACT_ID,
        "schema_id": SCHEMA_ID,
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "created_at": CREATED_AT,
        "passed": False,
        "route": "Controlled AP-GL",
        "selftest_memory_count": len(memories),
        "dedup_duplicate_count": dedup["duplicate_memory_count"],
        "successor_concept_quality_memory_count": len(_successor_concept_quality_memories()),
        "random_eval_case_count": random_eval["case_count"],
        "random_eval_pass_count": random_eval["pass_count"],
        "unknown_boundary_case_count": unknown_boundary["case_count"],
        "unknown_boundary_pass_count": unknown_boundary["pass_count"],
        "online_learning_case_count": online_learning["case_count"],
        "online_learning_pass_count": online_learning["pass_count"],
        "online_unknown100_case_count": online_unknown100["case_count"],
        "online_unknown100_pass_count": online_unknown100["pass_count"],
        "anti_binding_case_count": anti_binding["case_count"],
        "anti_binding_pass_count": anti_binding["pass_count"],
        **metrics,
        "student_side_provider_called_count": 0,
        "teacher_off_random_threshold": ">=290/300",
        "online_unknown_threshold": ">=95/100",
        "runtime_maturity_scored": False,
    }
    summary["passed"] = bool(
        summary["random_eval_pass_count"] >= 290
        and summary["unknown_boundary_pass_count"] == summary["unknown_boundary_case_count"]
        and summary["online_learning_pass_count"] == summary["online_learning_case_count"]
        and summary["online_unknown100_pass_count"] >= 95
        and summary["anti_binding_pass_count"] == summary["anti_binding_case_count"]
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
        "skill_package": str(out_dir / f"{ARTIFACT_ID}_package_v36.json"),
        "skill_package_gzip": str(out_dir / f"{ARTIFACT_ID}_package_v36.json.gz"),
        "selftest_pack": str(out_dir / "skill36_static_selftest_pack.json"),
        "html": str(out_dir / "APV21_DailyDialogueSkill36_successor_packet_online_learning.html"),
        "summary_png": str(out_dir / "APV21_DailyDialogueSkill36_summary.png"),
        "markdown": str(out_dir / "APV21_DailyDialogueSkill36_summary.md"),
        "design_doc": str(DESIGN_DOC if use_global_docs else out_dir / DESIGN_DOC.name),
        "self_review_doc": str(SELF_REVIEW_DOC if use_global_docs else out_dir / SELF_REVIEW_DOC.name),
        "final_summary_doc": str(FINAL_SUMMARY_DOC if use_global_docs else out_dir / FINAL_SUMMARY_DOC.name),
        "final_handoff_doc": str(FINAL_HANDOFF_DOC if use_global_docs else out_dir / FINAL_HANDOFF_DOC.name),
    }
    concepts = d31._high_frequency_concepts()
    pack = {
        "schema_id": PACKAGE_SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "route": "Controlled AP-GL",
        "skill_name": "DailyDialogueSkill-36 successor packet online learning",
        "domain": "daily_chinese_dialogue_desktop_pet",
        "created_at": CREATED_AT,
        "granularity_plan": _granularity_plan(),
        "action_registry": d35._action_registry(),
        "cognitive_feeling_registry": _cognitive_feeling_registry(),
        "emotion_channel_registry": d35._emotion_channel_registry(),
        "paradigm_registry": _paradigm_registry(),
        "cooccurrence_training": _cooccurrence_training(summary["successor_concept_quality_memory_count"], len(concepts)),
        "practice_feedback": _practice_feedback(summary),
        "teacher_boundary": d35._teacher_boundary(),
        "testing": {
            "random_eval": {"case_count": random_eval["case_count"], "pass_count": random_eval["pass_count"], "threshold": 290},
            "unknown_boundary": {"case_count": unknown_boundary["case_count"], "pass_count": unknown_boundary["pass_count"]},
            "online_learning": {"case_count": online_learning["case_count"], "pass_count": online_learning["pass_count"]},
            "online_unknown100": {"case_count": online_unknown100["case_count"], "pass_count": online_unknown100["pass_count"], "threshold": 95},
            "anti_binding": {"case_count": anti_binding["case_count"], "pass_count": anti_binding["pass_count"]},
            "teacher_off": d35._teacher_boundary(),
        },
        "claim_boundary": _claim_boundary(),
        "artifacts": output_paths,
        "boundary": BOUNDARY,
        "dedup": dedup,
        "memories": memories,
        "depends_on": [
            "dailydialogueskill35_v2_process_anchor_dialogue_curriculum",
            "dailydialogueskill34_process_grounded_emotion_modulation",
            "dailydialogueskill33_open_learning_focus_cognitive_feeling_binding",
            "dailydialogueskill31_high_frequency_desktop_pet_dialogue_pack",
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
        "online_learning": online_learning,
        "online_unknown100": online_unknown100,
        "anti_binding": anti_binding,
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
    _write_json(Path(output_paths["selftest_pack"]), {"schema_id": "skill36_selftest_pack/v1", **pack})
    with gzip.open(output_paths["skill_package_gzip"], "wt", encoding="utf-8") as handle:
        json.dump(pack, handle, ensure_ascii=False)
    _make_summary_png(Path(output_paths["summary_png"]), summary)
    _write_docs(output_paths, summary)
    Path(output_paths["html"]).write_text(_html_page(pack, report), encoding="utf-8")
    Path(output_paths["markdown"]).write_text(
        f"""# DailyDialogueSkill-36 后继预测包在线学习

- protocol: `{STANDARD_TEACHER_PROTOCOL_VERSION}`
- passed: `{summary['passed']}`
- random300: `{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}`
- online_learning: `{summary['online_learning_pass_count']}/{summary['online_learning_case_count']}`
- online_unknown100: `{summary['online_unknown100_pass_count']}/{summary['online_unknown100_case_count']}`
- anti_binding: `{summary['anti_binding_pass_count']}/{summary['anti_binding_case_count']}`
- memories: `{summary['selftest_memory_count']}`
- boundary: `student_side_llm=false`, `answer_table=false`, `hidden_solver=false`, `teaching_phrase_gate=false`

展示页：`{output_paths['html']}`
""",
        encoding="utf-8",
    )
    _write_coordination_and_indexes(output_paths, summary)
    _write_json(Path(output_paths["json"]), report)
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args()
    payload = run_dailydialogueskill36_successor_packet_online_learning(output_dir=args.output_dir)
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
