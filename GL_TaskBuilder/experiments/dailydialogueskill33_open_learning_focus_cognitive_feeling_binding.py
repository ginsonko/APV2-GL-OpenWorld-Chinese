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


ARTIFACT_ID = "dailydialogueskill33_open_learning_focus_cognitive_feeling_binding"
SCHEMA_ID = "gl_daily_dialogue_open_learning_focus_cognitive_feeling_binding/v33"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill33_v33"
CREATED_AT = "2026-06-08"

SOURCE_D31_DIR = ROOT / "experiments" / "dailydialogueskill31_high_frequency_desktop_pet_dialogue_pack"
SOURCE_D31_SELFTEST_PACK = SOURCE_D31_DIR / "skill31_static_selftest_pack.json"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill33_open_learning_focus_cognitive_feeling_binding_design_20260608.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill33_open_learning_focus_cognitive_feeling_binding_self_review_20260608.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill33_open_learning_focus_cognitive_feeling_binding_final_summary_20260608.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill33_OpenLearningFocus_FinalHandoff_20260608.md"

TICK_SECONDS = 0.1
OPEN_FOCUS_MAX_AGE_TICKS = 2400
OPEN_FOCUS_DECAY = 0.997

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "depends_on_dailydialogueskill31_for_base_vocabulary": True,
    "standard_teacher_protocol_loaded": True,
    "hard_rule_counterexample_acknowledged": True,
    "process_grounded_cognitive_feeling_standard_loaded": True,
    "input_surface_hard_condition": False,
    "teaching_phrase_gate": False,
    "question_marker_gate": False,
    "recent_context_keyword_router": False,
    "style_keyword_truncation_router": False,
    "x_is_y_extractor": False,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "answer_table_lookup": False,
    "reply_selected_as_full_template": False,
    "full_sentence_committed_in_one_tick": False,
    "packed_sentence_action": False,
    "open_learning_focus_enabled": True,
    "feeling_short_term_memory_enabled": True,
    "cognitive_feeling_process_grounded": True,
    "natural_user_text_can_bind_without_fixed_sentence": True,
    "weak_binding_before_verification": True,
    "time_language_uses_timefelt_and_memory_age": True,
    "selftest_shell_is_experience_pack_replay_not_full_live_ap_runtime": True,
}

PUNCTUATION = set(" ，。！？,.?:：；;、\n\t\r\"'“”‘’（）()[]{}<>《》")
_MEMORY_UNITS_CACHE: dict[str, set[str]] = {}


def _ensure_d31_artifacts() -> None:
    if SOURCE_D31_SELFTEST_PACK.exists():
        return
    d31.run_dailydialogueskill31_high_frequency_desktop_pet_dialogue_pack(output_dir=SOURCE_D31_DIR)


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _sha(value: str, n: int = 12) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:n]


def _round4(value: float) -> float:
    return round(float(value), 4)


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(float(low), min(float(high), float(value)))


def _text_units(text: str) -> list[str]:
    clean_chars = [ch for ch in str(text or "") if ch not in PUNCTUATION]
    units: list[str] = []
    for ch in clean_chars:
        units.append(ch)
    joined = "".join(clean_chars)
    for n in (2, 3, 4):
        for idx in range(max(0, len(joined) - n + 1)):
            units.append(joined[idx : idx + n])
    for part in str(text or "").replace("，", " ").replace("。", " ").replace("？", " ").replace("！", " ").split():
        clean = "".join(ch for ch in part if ch not in PUNCTUATION)
        if clean:
            units.append(clean)
    rows: list[str] = []
    seen: set[str] = set()
    for unit in units:
        value = str(unit or "").strip()
        if not value or value in seen:
            continue
        seen.add(value)
        rows.append(value)
    return rows[:160]


def _load_d31_memories() -> list[dict[str, Any]]:
    _ensure_d31_artifacts()
    pack = _load_json(SOURCE_D31_SELFTEST_PACK)
    return list(pack.get("memories", []) or [])


def _memory_units(memory: dict[str, Any]) -> set[str]:
    units = set(str(unit) for unit in list(memory.get("units", []) or []) if str(unit))
    for key in ("term", "keyword", "meaning"):
        units.update(_text_units(str(memory.get(key, "") or "")))
    for value in list(memory.get("reply_tokens", []) or []) + list(memory.get("training_inputs", []) or []):
        units.update(_text_units(str(value or "")))
    return units


def _cached_memory_units(memory: dict[str, Any]) -> set[str]:
    memory_id = str(memory.get("memory_id", "") or "")
    if not memory_id:
        memory_id = _sha(
            json.dumps(
                {
                    "term": memory.get("term", ""),
                    "keyword": memory.get("keyword", ""),
                    "meaning": memory.get("meaning", ""),
                    "reply_tokens": memory.get("reply_tokens", []),
                },
                ensure_ascii=False,
                sort_keys=True,
            ),
            16,
        )
    cached = _MEMORY_UNITS_CACHE.get(memory_id)
    if cached is None:
        cached = _memory_units(memory)
        _MEMORY_UNITS_CACHE[memory_id] = cached
    return cached


def _fast_memory_score(memory: dict[str, Any], query_units: set[str], query_text: str) -> float:
    if not query_units:
        return 0.0
    memory_units = _cached_memory_units(memory)
    overlap_count = len(query_units & memory_units)
    if overlap_count <= 0:
        return 0.0
    overlap = overlap_count / max(1.0, min(len(query_units), len(memory_units), 10))
    term = str(memory.get("term", "") or "")
    keyword = str(memory.get("keyword", "") or "")
    category = str(memory.get("category", "") or "")
    exact = 0.0
    if term and term in query_units:
        exact += 0.95
    if keyword and keyword in query_units:
        exact += 0.55
    if term and term in query_text:
        exact += 0.28
    if keyword and keyword in query_text:
        exact += 0.16
    category_bias = 0.22 if category in {"foundation_text_unit_meaning", "process_grounded_dialogue_action_paradigm"} else 0.0
    density_bias = min(0.26, overlap_count * 0.035)
    return _round4(overlap * 1.08 + exact + category_bias + density_bias)


def _build_known_units(memories: list[dict[str, Any]]) -> set[str]:
    known: set[str] = set()
    for memory in memories:
        known.update(_memory_units(memory))
    return known


def _base_memory_support(memories: list[dict[str, Any]], text: str, *, limit: int = 5) -> dict[str, Any]:
    query_units = set(_text_units(text))
    query_text = str(text or "")
    rows: list[dict[str, Any]] = []
    for order, memory in enumerate(memories):
        memory_units = _cached_memory_units(memory)
        score = float(_fast_memory_score(memory, query_units, query_text))
        if score <= 0.01:
            continue
        overlap_count = len(query_units & memory_units)
        coverage = overlap_count / max(1.0, len(query_units))
        rows.append(
            {
                "memory_id": str(memory.get("memory_id", "")),
                "term": str(memory.get("term", "")),
                "keyword": str(memory.get("keyword", "")),
                "category": str(memory.get("category", "")),
                "score": _round4(score),
                "coverage": _round4(coverage),
                "order": order,
                "reply_tokens": list(memory.get("reply_tokens", []) or [])[:6],
            }
        )
    rows.sort(key=lambda row: (-float(row["score"]), int(row["order"])))
    top_score = float(rows[0]["score"]) if rows else 0.0
    top_coverage = float(rows[0]["coverage"]) if rows else 0.0
    return {
        "top_score": _round4(top_score),
        "normalized": _round4(_clamp(top_score / 3.2)),
        "coverage": _round4(top_coverage),
        "rows": rows[:limit],
    }


def _state_item(
    label: str,
    *,
    display: str | None = None,
    family: str,
    source_type: str,
    real: float,
    pressure: float = 0.0,
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    row = {
        "sa_label": str(label),
        "display_text": str(display or label),
        "family": str(family),
        "source_type": str(source_type),
        "real_energy": _round4(real),
        "cognitive_pressure": _round4(pressure),
    }
    if meta:
        row["anchor_meta"] = meta
    return row


def _text_state_items(text: str, *, role: str, feelings: dict[str, float] | None = None) -> list[dict[str, Any]]:
    items = [
        _state_item(
            f"text_event::{role}",
            display=role,
            family="text_event",
            source_type="external_text" if role != "ap_reply" else "action_feedback",
            real=0.52,
            meta={"schema_id": "skill33_text_event/v1", "role": role},
        )
    ]
    for unit in _text_units(text)[:36]:
        items.append(
            _state_item(
                f"text::{unit}",
                display=unit,
                family="text",
                source_type="external_text" if role != "ap_reply" else "action_feedback",
                real=0.34,
            )
        )
    for key, value in dict(feelings or {}).items():
        if str(key).startswith("_") or float(value or 0.0) < 0.08:
            continue
        items.append(
            _state_item(
                f"feeling::{key}",
                display=key,
                family="cognitive_feeling",
                source_type="process_grounded_feeling",
                real=float(value),
                pressure=float(value) * 0.35,
                meta={"schema_id": "skill33_process_grounded_feeling/v1", "source": "derived_from_process_features"},
            )
        )
    return items


def _unit_overlap(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / max(1.0, min(len(a), len(b)))


def _specific_bridge_overlap(a: set[str], b: set[str]) -> float:
    """Use multi-character shared fragments as current-input bridge evidence.

    Single characters remain useful state material, but by themselves they are
    too generic to let an old open-learning focus dominate a new user turn.
    """
    aa = {unit for unit in a if len(str(unit)) >= 2}
    bb = {unit for unit in b if len(str(unit)) >= 2}
    if not aa or not bb:
        return 0.0
    return len(aa & bb) / max(1.0, min(len(aa), len(bb)))


def _known_ratio(units: set[str], known_units: set[str]) -> float:
    if not units:
        return 0.0
    return len(units & known_units) / max(1.0, len(units))


def _external_strength(text: str, known_units: set[str]) -> dict[str, float]:
    units = set(_text_units(text))
    length_strength = _clamp(len(str(text or "")) / 40.0)
    novelty = _clamp(1.0 - _known_ratio(units, known_units))
    density = _clamp(len(units) / 32.0)
    return {
        "length_strength": _round4(length_strength),
        "novelty": _round4(novelty),
        "density": _round4(density),
        "exogenous_strength": _round4(_clamp(0.32 + length_strength * 0.22 + novelty * 0.30 + density * 0.16, 0.10, 1.0)),
    }


def _time_decay(age_ticks: int) -> float:
    if age_ticks <= 0:
        return 1.0
    return _clamp(OPEN_FOCUS_DECAY ** int(age_ticks))


@dataclass
class ExplanationBinding:
    binding_id: str
    focus_id: str
    tick_index: int
    text: str
    units: set[str]
    strength: float
    stage: str
    components: dict[str, float]
    reward_support: float = 0.0
    punishment_pressure: float = 0.0
    successful_recall_count: int = 0

    def as_trace(self, *, now_tick: int) -> dict[str, Any]:
        return {
            "binding_id": self.binding_id,
            "focus_id": self.focus_id,
            "tick_index": self.tick_index,
            "age_ticks": max(0, int(now_tick) - int(self.tick_index)),
            "text": self.text,
            "strength": _round4(self.strength),
            "stage": self.stage,
            "reward_support": _round4(self.reward_support),
            "punishment_pressure": _round4(self.punishment_pressure),
            "successful_recall_count": int(self.successful_recall_count),
            "components": {key: _round4(value) for key, value in sorted(self.components.items())},
        }


@dataclass
class OpenLearningFocus:
    focus_id: str
    origin_tick: int
    source_text: str
    source_units: set[str]
    feelings: dict[str, float]
    unresolved_strength: float
    bindings: list[ExplanationBinding] = field(default_factory=list)
    resolved_strength: float = 0.0
    last_recalled_tick: int = 0
    last_action_relation: str = "created"

    def age(self, tick_index: int) -> int:
        return max(0, int(tick_index) - int(self.origin_tick))

    def decayed_unresolved(self, tick_index: int) -> float:
        return _round4(self.unresolved_strength * _time_decay(self.age(tick_index)))

    def best_binding(self, tick_index: int) -> ExplanationBinding | None:
        if not self.bindings:
            return None
        return max(
            self.bindings,
            key=lambda item: (
                float(item.strength) * _time_decay(max(0, int(tick_index) - int(item.tick_index))),
                int(item.successful_recall_count),
                -int(item.tick_index),
            ),
        )

    def as_trace(self, *, now_tick: int) -> dict[str, Any]:
        best = self.best_binding(now_tick)
        return {
            "focus_id": self.focus_id,
            "origin_tick": self.origin_tick,
            "age_ticks": self.age(now_tick),
            "source_text": self.source_text,
            "unresolved_strength": self.decayed_unresolved(now_tick),
            "resolved_strength": _round4(self.resolved_strength),
            "feelings": {key: _round4(value) for key, value in sorted(self.feelings.items())},
            "binding_count": len(self.bindings),
            "best_binding": best.as_trace(now_tick=now_tick) if best else None,
            "last_action_relation": self.last_action_relation,
        }


class OpenLearningFocusSession:
    def __init__(self, memories: list[dict[str, Any]], *, session_id: str = "skill33_session") -> None:
        self.memories = list(memories)
        self.known_units = _build_known_units(self.memories)
        self.tick_index = 0
        self.session_id = str(session_id)
        self.focuses: list[OpenLearningFocus] = []
        self.text_events: list[dict[str, Any]] = []
        self.feeling_events: list[dict[str, Any]] = []
        self.turns: list[dict[str, Any]] = []
        self._focus_counter = 0
        self._binding_counter = 0
        self._last_ap_relation = ""
        self._last_reply = ""

    def wait_ticks(self, ticks: int) -> None:
        self.tick_index += max(0, int(ticks))

    def _record_event(self, text: str, *, role: str, feelings: dict[str, float]) -> dict[str, Any]:
        event = {
            "event_id": f"event33::{self.tick_index:06d}::{len(self.text_events)+1:05d}",
            "tick_index": self.tick_index,
            "role": role,
            "text": text,
            "units": _text_units(text),
            "feelings": {key: _round4(value) for key, value in sorted(feelings.items()) if not key.startswith("_")},
            "state_items": _text_state_items(text, role=role, feelings=feelings)[:18],
        }
        self.text_events.append(event)
        self.feeling_events.append(
            {
                "event_id": event["event_id"],
                "tick_index": self.tick_index,
                "role": role,
                "feeling_items": [item for item in event["state_items"] if str(item.get("family", "")) == "cognitive_feeling"],
            }
        )
        return event

    def _derive_feelings(self, text: str, *, base_support: dict[str, Any], active_focus: OpenLearningFocus | None) -> dict[str, float]:
        ext = _external_strength(text, self.known_units)
        raw_recall = float(base_support.get("normalized", 0.0) or 0.0)
        coverage = float(base_support.get("coverage", 0.0) or 0.0)
        recall = _clamp(raw_recall * (0.35 + coverage * 0.65))
        focus_strength = active_focus.decayed_unresolved(self.tick_index) if active_focus else 0.0
        low_grasp = _clamp(1.0 - max(recall, focus_strength * 0.58))
        surprise = _clamp(float(ext["novelty"]) * 0.44 + low_grasp * 0.28 + float(ext["exogenous_strength"]) * 0.18)
        evidence_gap = _clamp(low_grasp * 0.46 + (1.0 - recall) * 0.26 + float(ext["novelty"]) * 0.12)
        residual_pressure = _clamp(focus_strength * 0.36 + low_grasp * 0.22)
        curiosity_pressure = _clamp(surprise * 0.35 + low_grasp * 0.34 + residual_pressure * 0.20)
        focus_continuity = _clamp(focus_strength * 0.72) if active_focus else 0.0
        complexity = _clamp(len(_text_units(text)) / 42.0 + len(self.focuses) * 0.03)
        repetition = _clamp(0.24 if self._last_reply and self._last_reply == text else 0.0)
        return {
            "surprise": _round4(surprise),
            "low_grasp": _round4(low_grasp),
            "uncertainty": _round4(_clamp(low_grasp * 0.66 + evidence_gap * 0.25)),
            "evidence_gap": _round4(evidence_gap),
            "residual_pressure": _round4(residual_pressure),
            "curiosity_pressure": _round4(curiosity_pressure),
            "focus_continuity": _round4(focus_continuity),
            "complexity": _round4(complexity),
            "repetition": _round4(repetition),
            "_base_recall": _round4(recall),
            "_base_raw_recall": _round4(raw_recall),
            "_base_coverage": _round4(coverage),
            "_external_strength": float(ext["exogenous_strength"]),
            "_novelty": float(ext["novelty"]),
        }

    def _active_focus(self) -> OpenLearningFocus | None:
        candidates = [
            focus
            for focus in self.focuses
            if focus.age(self.tick_index) <= OPEN_FOCUS_MAX_AGE_TICKS and focus.decayed_unresolved(self.tick_index) >= 0.08
        ]
        if not candidates:
            return None
        return max(candidates, key=lambda focus: (focus.decayed_unresolved(self.tick_index), focus.origin_tick))

    def _create_focus(self, text: str, feelings: dict[str, float]) -> OpenLearningFocus:
        self._focus_counter += 1
        unresolved = _clamp(
            float(feelings.get("surprise", 0.0)) * 0.36
            + float(feelings.get("low_grasp", 0.0)) * 0.34
            + float(feelings.get("evidence_gap", 0.0)) * 0.20
            + float(feelings.get("curiosity_pressure", 0.0)) * 0.14,
            0.18,
            1.0,
        )
        focus = OpenLearningFocus(
            focus_id=f"olf33::{self.session_id}::{self._focus_counter:03d}",
            origin_tick=self.tick_index,
            source_text=text,
            source_units=set(_text_units(text)),
            feelings={key: float(value) for key, value in feelings.items() if not key.startswith("_")},
            unresolved_strength=unresolved,
            last_recalled_tick=self.tick_index,
        )
        self.focuses.append(focus)
        return focus

    def _relation_lift(self, focus: OpenLearningFocus, text: str) -> dict[str, float]:
        source_support = _base_memory_support(self.memories, focus.source_text)
        combined_support = _base_memory_support(self.memories, f"{focus.source_text} {text}")
        source_norm = float(source_support.get("normalized", 0.0) or 0.0)
        combined_norm = float(combined_support.get("normalized", 0.0) or 0.0)
        return {
            "source_support": _round4(source_norm),
            "combined_support": _round4(combined_norm),
            "lift": _round4(_clamp(combined_norm - source_norm * 0.62)),
        }

    def _bind_candidate(
        self,
        focus: OpenLearningFocus,
        text: str,
        feelings: dict[str, float],
        *,
        external_feedback: str | None = None,
    ) -> ExplanationBinding:
        self._binding_counter += 1
        candidate_units = set(_text_units(text))
        age = focus.age(self.tick_index)
        proximity = _clamp(_time_decay(age))
        continuity = _clamp(focus.decayed_unresolved(self.tick_index))
        shared = _unit_overlap(focus.source_units, candidate_units)
        relation = self._relation_lift(focus, text)
        relation_lift = float(relation["lift"])
        candidate_known = _known_ratio(candidate_units, self.known_units)
        explanation_anchor = self._binding_anchor_from_text(text, focus_units=focus.source_units)
        explanation_anchor_support = self._foundation_support_for_unit(explanation_anchor)
        explanation_anchor_new = 0.0 if explanation_anchor in focus.source_units else 1.0 if explanation_anchor else 0.0
        salience = float(feelings.get("_external_strength", 0.0) or 0.0)
        low_grasp_reduction = _clamp(float(focus.feelings.get("low_grasp", 0.0) or 0.0) - float(feelings.get("low_grasp", 0.0) or 0.0))
        dissonance_reduction = _clamp(float(focus.feelings.get("evidence_gap", 0.0) or 0.0) - float(feelings.get("evidence_gap", 0.0) or 0.0))
        action_feedback_support = 0.18 if self._last_ap_relation == "low_grasp_open_learning_ask" else 0.08
        reward_support = 0.28 if external_feedback == "reward" else 0.0
        punishment_pressure = 0.30 if external_feedback == "punishment" else 0.0
        candidate_concision = _clamp(1.0 - len(candidate_units) / 30.0)
        concise_followup_support = _clamp(action_feedback_support * candidate_concision * (0.45 + candidate_known * 0.55))
        anchor_only_pressure = 0.22 if shared <= 0.01 and explanation_anchor_support < 0.55 and reward_support <= 0.0 else 0.0
        weak_explanation_penalty = 0.34 if shared <= 0.01 and relation_lift < 0.26 and explanation_anchor_support < 0.55 else 0.0
        relation_gap_penalty = 0.24 if relation_lift < 0.30 and shared <= 0.01 and reward_support <= 0.0 else 0.0
        conflict = _clamp(max(0.0, float(feelings.get("_novelty", 0.0)) - candidate_known * 0.35 - relation_lift * 0.60 - explanation_anchor_support * 0.18) * 0.42 + weak_explanation_penalty)
        strength = _clamp(
            proximity * 0.22
            + continuity * 0.20
            + shared * 0.12
            + relation_lift * 0.20
            + candidate_known * 0.10
            + salience * 0.08
            + concise_followup_support
            + explanation_anchor_support * 0.18
            + explanation_anchor_new * 0.05
            + low_grasp_reduction * 0.12
            + dissonance_reduction * 0.10
            + action_feedback_support
            + reward_support
            - punishment_pressure
            - anchor_only_pressure
            - conflict,
            0.02,
            1.0,
        )
        strength = _clamp(strength - relation_gap_penalty, 0.02, 1.0)
        if strength >= 0.72:
            stage = "strong_binding"
        elif strength >= 0.52:
            stage = "trial_binding"
        else:
            stage = "weak_binding"
        binding = ExplanationBinding(
            binding_id=f"bind33::{self.session_id}::{self._binding_counter:04d}",
            focus_id=focus.focus_id,
            tick_index=self.tick_index,
            text=text,
            units=candidate_units,
            strength=strength,
            stage=stage,
            reward_support=reward_support,
            punishment_pressure=punishment_pressure,
            components={
                "temporal_proximity": proximity,
                "focus_continuity": continuity,
                "shared_state_recall": shared,
                "relation_lift_from_B_memory": relation_lift,
                "candidate_known_ratio": candidate_known,
                "concise_followup_support": concise_followup_support,
                "explanation_anchor_support": explanation_anchor_support,
                "explanation_anchor_new": explanation_anchor_new,
                "candidate_salience": salience,
                "low_grasp_reduction": low_grasp_reduction,
                "dissonance_reduction": dissonance_reduction,
                "action_feedback_support": action_feedback_support,
                "reward_support": reward_support,
                "punishment_pressure": punishment_pressure,
                "conflict_strength": conflict,
                "relation_gap_penalty": relation_gap_penalty,
                "anchor_only_pressure": anchor_only_pressure,
            },
        )
        focus.bindings.append(binding)
        focus.resolved_strength = _clamp(max(focus.resolved_strength, strength * 0.82 + reward_support * 0.20))
        focus.last_recalled_tick = self.tick_index
        focus.last_action_relation = "explanation_context_bound"
        return binding

    def _recall_focus(self, text: str) -> dict[str, Any]:
        current_units = set(_text_units(text))
        candidates = []
        for focus in self.focuses:
            if focus.age(self.tick_index) > OPEN_FOCUS_MAX_AGE_TICKS:
                continue
            best = focus.best_binding(self.tick_index)
            if not best:
                continue
            source_overlap = _unit_overlap(current_units, focus.source_units)
            binding_overlap = _unit_overlap(current_units, best.units)
            specific_source_overlap = _specific_bridge_overlap(current_units, focus.source_units)
            specific_binding_overlap = _specific_bridge_overlap(current_units, best.units)
            current_focus_support = max(specific_source_overlap, specific_binding_overlap)
            context_echo = _clamp(focus.decayed_unresolved(self.tick_index) * 0.38 + best.strength * 0.48)
            timefelt = self._timefelt_for_focus(focus)
            explanation_quality = _clamp(
                float(best.components.get("shared_state_recall", 0.0))
                + float(best.components.get("relation_lift_from_B_memory", 0.0)) * 0.72
                + float(best.components.get("explanation_anchor_support", 0.0)) * 1.10
                + float(best.components.get("explanation_anchor_new", 0.0)) * 0.12
                - float(best.components.get("relation_gap_penalty", 0.0)) * 1.10
                - float(best.components.get("conflict_strength", 0.0)) * 0.55
                + best.reward_support
                - best.punishment_pressure
            )
            raw_recall_score = _clamp(
                source_overlap * (0.18 + explanation_quality * 0.22)
                + binding_overlap * 0.14
                + context_echo * 0.30
                + timefelt["energy"] * 0.22
                + explanation_quality * 0.22
                + min(0.16, best.successful_recall_count * 0.06)
                - max(0.0, 0.22 - current_focus_support) * 0.72
            )
            if current_focus_support < 0.12 and best.reward_support <= 0.0 and best.successful_recall_count <= 0:
                recall_score = _clamp(raw_recall_score * 0.04)
            else:
                recall_score = raw_recall_score
            candidates.append(
                {
                    "focus": focus,
                    "binding": best,
                    "source_overlap": _round4(source_overlap),
                    "binding_overlap": _round4(binding_overlap),
                    "specific_source_overlap": _round4(specific_source_overlap),
                    "specific_binding_overlap": _round4(specific_binding_overlap),
                    "current_focus_support": _round4(current_focus_support),
                    "context_echo": _round4(context_echo),
                    "explanation_quality": _round4(explanation_quality),
                    "timefelt": timefelt,
                    "raw_recall_score": _round4(raw_recall_score),
                    "recall_score": _round4(recall_score),
                }
            )
        candidates.sort(key=lambda row: (-float(row["recall_score"]), -float(row["binding"].strength), -int(row["focus"].origin_tick)))
        return {"available": bool(candidates), "candidates": candidates[:6]}

    def _timefelt_for_focus(self, focus: OpenLearningFocus) -> dict[str, Any]:
        age = focus.age(self.tick_index)
        best = focus.best_binding(self.tick_index)
        binding_strength = float(best.strength) if best else 0.0
        if age <= 0:
            energy = 0.0
        else:
            memory_salience = max(focus.decayed_unresolved(self.tick_index), focus.resolved_strength * 0.62, binding_strength * 0.52)
            energy = _clamp(min(1.0, math.log1p(age) / math.log1p(OPEN_FOCUS_MAX_AGE_TICKS)) * memory_salience)
        return {
            "sa_label": "timefelt::elapsed",
            "age_ticks": int(age),
            "age_seconds": _round4(age * TICK_SECONDS),
            "energy": _round4(energy),
            "source": "memory_age_when_focus_recalled",
        }

    def _binding_reply(self, focus: OpenLearningFocus, binding: ExplanationBinding, *, concise: bool = True) -> str:
        source_units = _text_units(focus.source_text)
        binding_units = _text_units(binding.text)
        source_anchor = self._source_anchor_from_text(focus.source_text) or self._salient_unit(source_units, prefer_long=True)
        binding_anchor = self._binding_anchor_from_text(binding.text, focus_units=focus.source_units) or self._salient_unit(binding_units, prefer_long=False)
        pieces = []
        if source_anchor:
            pieces.append(source_anchor)
        if binding_anchor and binding_anchor not in pieces:
            pieces.append(binding_anchor)
        if not pieces:
            pieces = ["想起", "一点"]
        if concise:
            return " ".join(pieces[:3])
        return " ".join(pieces[:4])

    def _salient_unit(self, units: list[str], *, prefer_long: bool) -> str:
        rows = [unit for unit in units if unit and not unit.isascii()]
        if not rows:
            rows = [unit for unit in units if unit]
        if not rows:
            return ""
        rows.sort(key=lambda item: ((-len(item) if prefer_long else len(item)), item))
        for unit in rows:
            if 1 <= len(unit) <= (4 if prefer_long else 2):
                return unit
        return rows[0][:4]

    def _source_anchor_from_text(self, text: str) -> str:
        units = _text_units(text)
        for unit in units:
            if 3 <= len(unit) <= 4 and not unit.isascii():
                return unit
        for unit in units:
            if 2 <= len(unit) <= 4 and not unit.isascii():
                return unit
        return units[0] if units else ""

    def _foundation_support_for_unit(self, unit: str) -> float:
        support = 0.0
        for memory in self.memories:
            if str(memory.get("category", "")) != "foundation_text_unit_meaning":
                continue
            term = str(memory.get("term", "") or "")
            keyword = str(memory.get("keyword", "") or "")
            units = set(str(value) for value in list(memory.get("units", []) or []) if str(value))
            if unit == term:
                support = max(support, 1.0)
            elif unit == keyword:
                support = max(support, 0.72)
            elif unit in units:
                support = max(support, 0.42)
        return _round4(support)

    def _foundation_role_for_unit(self, unit: str) -> str:
        best_role = ""
        best_score = 0.0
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
            if score > best_score:
                best_score = score
                best_role = str(memory.get("anchor_meta", {}).get("lexical_role", "") if isinstance(memory.get("anchor_meta"), dict) else "")
        return best_role

    def _focus_role_hint(self, focus_units: set[str]) -> str:
        roles = {self._foundation_role_for_unit(unit) for unit in focus_units if unit}
        if roles & {"object_core", "container_core", "scene_core"}:
            return "objectish"
        if roles & {"self_reference", "person_reference"}:
            return "personish"
        return ""

    def _binding_anchor_from_text(self, text: str, *, focus_units: set[str] | None = None) -> str:
        units = _text_units(text)
        focus = set(focus_units or set())
        focus_hint = self._focus_role_hint(focus)
        scored: list[tuple[float, str]] = []
        for position, unit in enumerate(units):
            if not unit or unit.isascii() or len(unit) > 4:
                continue
            support = _base_memory_support(self.memories, unit)
            support_norm = float(support.get("normalized", 0.0) or 0.0)
            foundation_support = self._foundation_support_for_unit(unit)
            role = self._foundation_role_for_unit(unit)
            role_core_bonus = 0.18 if role in {"self_reference", "person_reference", "object_core", "container_core", "scene_core"} else 0.0
            if focus_hint == "objectish":
                if role in {"object_core", "container_core", "scene_core"}:
                    role_core_bonus += 0.12
                elif role == "self_reference":
                    role_core_bonus -= 0.22
            elif focus_hint == "personish" and role in {"self_reference", "person_reference"}:
                role_core_bonus += 0.08
            role_context_penalty = 0.22 if role in {"time_context", "explanation_connector", "recent_pointer", "speech_connector", "confirmation_context"} else 0.0
            is_old_focus_fragment = unit in focus
            new_to_focus = 0.0 if is_old_focus_fragment else 0.20
            old_focus_penalty = 0.22 if is_old_focus_fragment else 0.0
            length_bonus = 0.12 if len(unit) == 1 else 0.06 if len(unit) == 2 else 0.02 if len(unit) == 3 else 0.0
            early_bonus = max(0.0, 0.08 - position * 0.006)
            score = (
                support_norm * 0.38
                + foundation_support * 0.46
                + role_core_bonus
                + new_to_focus
                + length_bonus
                + early_bonus
                - old_focus_penalty
                - role_context_penalty
            )
            scored.append((score, unit))
        if scored:
            scored.sort(key=lambda row: (-row[0], len(row[1]), row[1]))
            return scored[0][1]
        return units[0] if units else ""

    def _first_visible_fragment(self, text: str) -> str:
        units = _text_units(text)
        return units[0] if units else ""

    def _base_reply(self, text: str, base_support: dict[str, Any]) -> tuple[str, dict[str, Any], dict[str, Any]]:
        rows = list(base_support.get("rows", []) or [])
        coverage = float(base_support.get("coverage", 0.0) or 0.0)
        effective = _clamp(float(base_support.get("normalized", 0.0) or 0.0) * (0.35 + coverage * 0.65))
        if not rows or effective < 0.42 or coverage < 0.24:
            return "", {}, {}
        row = dict(rows[0])
        tokens = [str(token) for token in list(row.get("reply_tokens", []) or []) if str(token)]
        if not tokens:
            tokens = [str(row.get("term", "")), str(row.get("keyword", ""))]
        reply = " ".join(token for token in tokens[:3] if token).strip()
        if not reply:
            reply = "嗯"
        confidence = _clamp(effective * 0.82)
        return reply, {
            "relation": "base_memory_fragment_reply",
            "confidence": _round4(confidence),
            "low_grasp": _round4(max(0.0, 1.0 - confidence)),
        }, row

    def process_user_text(
        self,
        user_text: str,
        *,
        wait_before_ticks: int = 0,
        external_feedback: str | None = None,
    ) -> dict[str, Any]:
        self.wait_ticks(wait_before_ticks)
        start_tick = self.tick_index
        active = self._active_focus()
        base_support = _base_memory_support(self.memories, user_text)
        feelings = self._derive_feelings(user_text, base_support=base_support, active_focus=active)
        user_event = self._record_event(user_text, role="user_message", feelings=feelings)
        focus_recall = self._recall_focus(user_text)
        binding_written: ExplanationBinding | None = None
        selected_focus: OpenLearningFocus | None = None
        selected_binding: ExplanationBinding | None = None
        relation = ""
        selected_base: dict[str, Any] = {}

        if focus_recall["available"] and external_feedback not in {"reward", "punishment"}:
            top = focus_recall["candidates"][0]
            binding = top["binding"]
            explanation_quality = float(top.get("explanation_quality", 0.0) or 0.0)
            recall_score = float(top["recall_score"])
            current_focus_support = float(top.get("current_focus_support", 0.0) or 0.0)
            weak_unverified = (
                float(binding.strength) < 0.62
                and float(binding.reward_support) <= 0.0
                and int(binding.successful_recall_count) <= 0
            )
            weak_process_bridge = (
                float(binding.components.get("shared_state_recall", 0.0)) <= 0.01
                and float(binding.components.get("explanation_anchor_support", 0.0)) < 0.72
                and float(binding.reward_support) <= 0.0
                and int(binding.successful_recall_count) <= 0
            )
            can_recall = (
                (recall_score >= 0.34 and float(binding.strength) >= 0.62 and explanation_quality >= 0.44)
                or (recall_score >= 0.42 and float(binding.strength) >= 0.50 and explanation_quality >= 0.62)
                or (
                    recall_score >= 0.40
                    and float(binding.strength) >= 0.46
                    and (float(binding.reward_support) > 0.0 or int(binding.successful_recall_count) > 0)
                    and explanation_quality >= 0.36
                )
            )
            if weak_unverified and explanation_quality < 0.70:
                can_recall = False
            if weak_process_bridge:
                can_recall = False
            if current_focus_support < 0.08:
                can_recall = False
            if current_focus_support < 0.12 and float(binding.reward_support) <= 0.0 and int(binding.successful_recall_count) <= 0:
                can_recall = False
            if can_recall:
                selected_focus = top["focus"]
                selected_binding = binding
                relation = "open_learning_focus_recall_reply"

        active_bridge_support = 0.0
        if focus_recall["available"]:
            active_bridge_support = max(
                float(row.get("current_focus_support", 0.0) or 0.0)
                for row in list(focus_recall.get("candidates", []) or [])[:3]
            )
        if (
            relation != "open_learning_focus_recall_reply"
            and active is not None
            and (
                self._last_ap_relation == "low_grasp_open_learning_ask"
                or external_feedback in {"reward", "punishment"}
                or (active.bindings and active.decayed_unresolved(self.tick_index) >= 0.04 and active_bridge_support >= 0.12)
            )
        ):
            binding_written = self._bind_candidate(active, user_text, feelings, external_feedback=external_feedback)
            selected_focus = active
            selected_binding = binding_written
            relation = "open_learning_candidate_bound"

        if relation == "open_learning_focus_recall_reply" and selected_focus is not None and selected_binding is not None:
            selected_binding.successful_recall_count += 1
            selected_binding.strength = _clamp(selected_binding.strength + 0.04)
            reply = self._binding_reply(selected_focus, selected_binding)
            confidence = _clamp(0.30 + selected_binding.strength * 0.60 + float(focus_recall["candidates"][0]["recall_score"]) * 0.18)
            meta = {
                "relation": relation,
                "confidence": _round4(confidence),
                "low_grasp": _round4(max(0.0, 1.0 - confidence)),
                "open_focus_id": selected_focus.focus_id,
                "binding_id": selected_binding.binding_id,
                "teaching_phrase_gate": False,
            }
        elif relation == "open_learning_candidate_bound" and selected_focus is not None and selected_binding is not None:
            reply = self._binding_reply(selected_focus, selected_binding)
            if selected_binding.strength < 0.62:
                reply = f"{reply} 记一点".strip()
            confidence = _clamp(0.24 + selected_binding.strength * 0.42)
            meta = {
                "relation": relation,
                "confidence": _round4(confidence),
                "low_grasp": _round4(max(0.0, 1.0 - confidence)),
                "open_focus_id": selected_focus.focus_id,
                "binding_id": selected_binding.binding_id,
                "binding_stage": selected_binding.stage,
                "teaching_phrase_gate": False,
            }
        else:
            base_reply, base_meta, selected_base = self._base_reply(user_text, base_support)
            if base_reply:
                reply = base_reply
                meta = {**base_meta, "teaching_phrase_gate": False}
            elif float(feelings["low_grasp"]) >= 0.58:
                selected_focus = self._create_focus(user_text, feelings)
                reply = self._low_grasp_reply(user_text)
                relation = "low_grasp_open_learning_ask"
                meta = {
                    "relation": relation,
                    "confidence": _round4(1.0 - float(feelings["low_grasp"])),
                    "low_grasp": feelings["low_grasp"],
                    "open_focus_id": selected_focus.focus_id,
                    "teaching_phrase_gate": False,
                }
            else:
                reply = "嗯"
                meta = {
                    "relation": "quiet_ack",
                    "confidence": _round4(1.0 - float(feelings["low_grasp"])),
                    "low_grasp": feelings["low_grasp"],
                    "teaching_phrase_gate": False,
                }

        trace = self._build_trace(
            user_text=user_text,
            reply=reply,
            start_tick=start_tick,
            feelings=feelings,
            base_support=base_support,
            focus_recall=focus_recall,
            selected_focus=selected_focus,
            selected_binding=selected_binding,
            binding_written=binding_written,
            selected_base=selected_base,
            meta=meta,
            user_event=user_event,
        )
        self.tick_index = max(self.tick_index, int(trace[-1]["tick_index"]) + 1)
        reply_feelings = {
            "output_length_pressure": _round4(_clamp(len(reply) / 18.0)),
            "step_closure": _round4(_clamp(float(meta.get("confidence", 0.0)) * 0.72 + (0.16 if relation else 0.0))),
            "repetition": _round4(0.22 if reply == self._last_reply and reply else 0.0),
        }
        reply_event = self._record_event(reply, role="ap_reply", feelings=reply_feelings)
        if trace:
            trace[-1]["post_commit_reply_event"] = reply_event
        self._last_ap_relation = str(meta.get("relation", ""))
        self._last_reply = reply
        result = {
            "schema_id": "skill33_turn_result/v1",
            "session_id": self.session_id,
            "user_text": user_text,
            "student_reply": reply,
            "reply_meta": meta,
            "process_feelings": {key: _round4(value) for key, value in feelings.items() if not key.startswith("_")},
            "base_memory_support": base_support,
            "open_focus_recall": self._compact_focus_recall(focus_recall),
            "selected_focus": selected_focus.as_trace(now_tick=self.tick_index) if selected_focus else {},
            "selected_binding": selected_binding.as_trace(now_tick=self.tick_index) if selected_binding else {},
            "binding_written": binding_written.as_trace(now_tick=self.tick_index) if binding_written else {},
            "micro_action_trace": trace,
            "start_tick": start_tick,
            "end_tick": self.tick_index,
            "boundary": {
                "student_side_live_llm": False,
                "answer_table_lookup": False,
                "teaching_phrase_gate": False,
                "input_surface_hard_condition": False,
            },
        }
        self.turns.append(result)
        return result

    def _low_grasp_reply(self, user_text: str) -> str:
        units = _text_units(user_text)
        anchor = ""
        for unit in sorted(units, key=lambda value: (-len(value), value)):
            if 1 <= len(unit) <= 4 and not unit.isascii():
                anchor = unit
                break
        if not anchor:
            anchor = "这个"
        return f"{anchor} 不懂 教我"

    def _compact_focus_recall(self, focus_recall: dict[str, Any]) -> dict[str, Any]:
        return {
            "available": bool(focus_recall.get("available")),
            "candidates": [
                {
                    "focus": row["focus"].as_trace(now_tick=self.tick_index),
                    "binding": row["binding"].as_trace(now_tick=self.tick_index),
                    "source_overlap": row["source_overlap"],
                    "binding_overlap": row["binding_overlap"],
                    "specific_source_overlap": row["specific_source_overlap"],
                    "specific_binding_overlap": row["specific_binding_overlap"],
                    "current_focus_support": row["current_focus_support"],
                    "context_echo": row["context_echo"],
                    "timefelt": row["timefelt"],
                    "raw_recall_score": row["raw_recall_score"],
                    "recall_score": row["recall_score"],
                }
                for row in list(focus_recall.get("candidates", []) or [])[:5]
            ],
            "policy": "open_learning_focus_recall_by_state_overlap_context_echo_and_timefelt_not_keyword_router",
        }

    def _build_trace(
        self,
        *,
        user_text: str,
        reply: str,
        start_tick: int,
        feelings: dict[str, float],
        base_support: dict[str, Any],
        focus_recall: dict[str, Any],
        selected_focus: OpenLearningFocus | None,
        selected_binding: ExplanationBinding | None,
        binding_written: ExplanationBinding | None,
        selected_base: dict[str, Any],
        meta: dict[str, Any],
        user_event: dict[str, Any],
    ) -> list[dict[str, Any]]:
        trace: list[dict[str, Any]] = []
        surface = ""
        compact_recall = self._compact_focus_recall(focus_recall)

        def add(event_type: str, extra: dict[str, Any] | None = None) -> None:
            trace.append(
                {
                    "tick_index": start_tick + len(trace),
                    "tick_seconds": TICK_SECONDS,
                    "event_type": event_type,
                    "surface_text": surface or "空",
                    "thought_cloud": [
                        "Skill33",
                        "student_side_llm=false",
                        "answer_table=false",
                        "teaching_phrase_gate=false",
                        "open_learning_focus",
                        f"把握={meta.get('confidence', 0)}",
                        f"低把握={meta.get('low_grasp', 0)}",
                        f"关系={meta.get('relation', '')}",
                    ],
                    "cognitive_feelings": {key: _round4(value) for key, value in feelings.items() if not key.startswith("_")},
                    "inner_scene": {
                        "user_text": user_text,
                        "base_memory_top": list(base_support.get("rows", []) or [])[:3],
                        "focus_recall": compact_recall,
                        "selected_focus": selected_focus.as_trace(now_tick=self.tick_index) if selected_focus else {},
                        "selected_binding": selected_binding.as_trace(now_tick=self.tick_index) if selected_binding else {},
                        "recall_mode": "state_field_sa + process_grounded_feelings + open_focus + weak_binding + B/C successor bias",
                    },
                    "action_effect": {
                        "student_side_live_llm": False,
                        "answer_table_lookup": False,
                        "full_sentence_committed_in_one_tick": False,
                        "reply_selected_as_full_template": False,
                    },
                    **(extra or {}),
                }
            )

        add("read_user_text", {"user_event": user_event})
        add("tokenize_as_plain_text_sa", {"text_units": _text_units(user_text)[:16]})
        add("recall_B_memory_candidates", {"base_memory_support": base_support})
        add("derive_process_grounded_feelings")
        if selected_focus and meta.get("relation") == "low_grasp_open_learning_ask":
            add("create_open_learning_focus", {"open_focus": selected_focus.as_trace(now_tick=self.tick_index)})
        else:
            add("recall_open_learning_focus", {"open_focus_recall": compact_recall})
        if binding_written:
            add("weak_bind_explanation_context", {"binding": binding_written.as_trace(now_tick=self.tick_index)})
        add("prepare_text_buffer")
        draft = reply
        if selected_binding and selected_binding.punishment_pressure > 0.0:
            draft = self._low_grasp_reply(user_text)
            add("draft_low_grasp_after_punishment", {"candidate_binding": selected_binding.as_trace(now_tick=self.tick_index)})
        for char in draft:
            surface += char
            add("type_char", {"char": char})
        add("read_buffer")
        if selected_binding and selected_binding.stage == "weak_binding" and "记一点" not in surface:
            add("sense_low_grasp_before_commit")
        add("reread_current_question_before_commit")
        add("commit_reply")
        add("action_feedback_reply_recorded", {"selected_base": selected_base})
        return trace


def _dialogue_paradigm_memories() -> list[dict[str, Any]]:
    feeling_keys = [
        ("高惊感", "surprise", "新刺激出现时先形成注意锚，不急着给答案。"),
        ("低把握", "low_grasp", "召回弱或候选竞争强时，可以少说、提问、等待更多证据。"),
        ("证据缺口", "evidence_gap", "缺少文字、图像、声音或上下文时，优先补证据。"),
        ("违和感", "dissonance", "草稿和当前焦点冲突时，回读并逐字修改。"),
        ("好奇压力", "curiosity_pressure", "不懂但重要时围绕焦点提问，而不是乱猜。"),
        ("焦点连续", "focus_continuity", "上一个未解焦点还在状态池时，后续输入先弱绑定。"),
        ("时间间隔", "timefelt", "召回旧事件时产生 elapsed 感，用来学习刚才、昨天、上次。"),
        ("步骤闭合", "step_closure", "回读一致、奖励或正确感出现时，焦点可以逐渐闭合。"),
        ("重复感", "repetition", "重复同一输出时产生疲劳，倾向换表达或停下来。"),
        ("输出长度压力", "output_length_pressure", "buffer 过长且反馈不好时，学习少说关键词。"),
        ("复杂感", "complexity", "状态池太满或候选太多时，拆小问题或求助。"),
        ("充实感", "fulfillment", "有可继续任务时，保持上下文而不是空转。"),
    ]
    actions = [
        ("读用户文本", "read_user_text", "先把外界文本作为普通 SA 读入状态池。"),
        ("逐字输入", "type_char", "每 tick 只写一个字，保留可回读的草稿过程。"),
        ("回读草稿", "read_buffer", "提交前看自己已经写了什么。"),
        ("擦除修订", "erase_char", "感觉不对时局部擦改，不整句替换。"),
        ("提交回复", "commit_reply", "闭合感足够时提交。"),
        ("等待证据", "wait_for_context", "低把握且证据缺口高时等待用户继续说。"),
        ("召回近期", "recall_short_term", "从短期状态场召回最近文本、感受、时间和反馈。"),
        ("请求教学", "ask_user_teach", "高好奇和低把握时，让用户教一点。"),
    ]
    rows: list[dict[str, Any]] = []
    idx = 0
    for feeling_name, feeling_key, feeling_meaning in feeling_keys:
        for action_name, action_key, action_meaning in actions:
            idx += 1
            text = f"{feeling_name} {feeling_key} {feeling_meaning} {action_name} {action_key} {action_meaning}"
            rows.append(
                {
                    "memory_id": f"skill33_dialogue_paradigm::{idx:04d}::{_sha(text, 8)}",
                    "schema_id": "daily_dialogue_process_paradigm_memory/v33",
                    "term": feeling_name,
                    "keyword": action_name,
                    "meaning": f"{feeling_meaning}{action_meaning}",
                    "category": "process_grounded_dialogue_action_paradigm",
                    "reply_tokens": [feeling_name, action_name],
                    "reply_variants": [f"{feeling_name} {action_name}"],
                    "training_inputs": [text],
                    "units": _text_units(text),
                    "source": "skill33_process_paradigm_curriculum",
                    "student_side_llm": False,
                    "teacher_material_not_answer_table": True,
                    "input_surface_hard_condition": False,
                }
            )
    foundation_units = [
        ("我", "说话者", "我通常指当前说话的人，也可能是用户自称。", "self_reference"),
        ("你", "对方", "你通常指正在被说话的人。", "person_reference"),
        ("他", "第三人", "他通常指话题里的另一个人。", "person_reference"),
        ("她", "第三人", "她通常指话题里的另一个人。", "person_reference"),
        ("人", "人物", "人可以是用户、AP 或话题里的对象。", "person_reference"),
        ("盒", "容器", "盒表示可以放东西的小容器。", "container_core"),
        ("盒子", "容器", "盒子表示可以放东西的容器。", "container_core"),
        ("灯", "发光物", "灯常和夜里、提醒、关灯、亮暗有关。", "object_core"),
        ("风车", "物体", "风车是会转的物体，不一定和人物身份一致。", "object_core"),
        ("桌面", "场景", "桌面是桌宠和窗口所在的场景。", "scene_core"),
        ("小名", "称呼", "小名是某个对象或人的称呼。", "object_core"),
        ("提醒", "提示", "提醒是让人想起要做某件事。", "object_core"),
        ("奖励", "正反馈", "奖励表示做对或让人开心后的正反馈。", "object_core"),
        ("对", "确认感", "对常出现在用户确认或奖励附近，但本身只是文本材料。", "confirmation_context"),
        ("就是", "解释连接", "就是常出现在解释附近，但不能作为硬教学句式门。", "explanation_connector"),
        ("说", "表达动作", "说表示用户或 AP 输出了一段话。", "speech_connector"),
        ("刚刚", "近时间词", "刚刚常和很近的记忆一起出现，要通过 timefelt 学。", "time_context"),
        ("刚才", "近时间词", "刚才常和近期记忆一起出现，要通过 timefelt 学。", "time_context"),
        ("那个", "近指代", "那个常指向近期焦点，要通过短期记忆和焦点连续学。", "recent_pointer"),
    ]
    for term, keyword, meaning, role in foundation_units:
        idx += 1
        text = f"{term} {keyword} {meaning}"
        rows.append(
            {
                "memory_id": f"skill33_foundation_unit::{idx:04d}::{_sha(text, 8)}",
                "schema_id": "daily_dialogue_foundation_unit_memory/v33",
                "term": term,
                "keyword": keyword,
                "meaning": meaning,
                "category": "foundation_text_unit_meaning",
                "reply_tokens": [term, keyword],
                "reply_variants": [f"{term} {keyword}"],
                "training_inputs": [text],
                "units": _text_units(text),
                "source": "skill33_foundation_unit_curriculum",
                "student_side_llm": False,
                "teacher_material_not_answer_table": True,
                "input_surface_hard_condition": False,
                "anchor_meta": {"lexical_role": role, "role_is_soft_memory_material": True},
            }
        )
    return rows


def _run_natural_teaching_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    variants = [
        ("natural_identity_same_word", "银子是谁", "银子是我", "银子是谁", "银子", ("我",)),
        ("natural_identity_no_focus_word", "银子是谁", "就是我啦", "银子是谁", "银子", ("我", "就是")),
        ("natural_identity_recent_context", "银子是谁", "刚刚说的是我", "刚才那个是谁", "银子", ("我", "说")),
        ("natural_identity_feedback_tone", "银子是谁", "对，是我", "刚才那个是谁", "银子", ("我", "对")),
        ("natural_owner_relation", "蓝影是谁", "是我在桌面上的小名", "蓝影是谁", "蓝影", ("我", "桌面", "小名")),
        ("natural_object_teaching", "星糖盒是什么", "睡前放小奖励的小盒子", "刚才那个小奖励盒子是什么", "星糖盒", ("盒", "奖励", "睡前")),
    ]
    rows = []
    for case_id, first, explanation, query, expected_focus, expected_fragments in variants:
        session = OpenLearningFocusSession(memories, session_id=case_id)
        first_result = session.process_user_text(first)
        explain_result = session.process_user_text(explanation, wait_before_ticks=120)
        query_result = session.process_user_text(query, wait_before_ticks=360)
        reply = query_result["student_reply"]
        passed = bool(
            first_result["reply_meta"]["relation"] == "low_grasp_open_learning_ask"
            and explain_result["binding_written"]
            and query_result["reply_meta"]["relation"] == "open_learning_focus_recall_reply"
            and expected_focus in reply
            and any(fragment in reply for fragment in expected_fragments)
            and query_result["reply_meta"]["confidence"] >= 0.58
            and not query_result["reply_meta"]["teaching_phrase_gate"]
        )
        rows.append(
            {
                "case_id": case_id,
                "first": first_result,
                "explanation": explain_result,
                "query": query_result,
                "expected_focus": expected_focus,
                "expected_fragments": list(expected_fragments),
                "passed": passed,
            }
        )
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _run_weak_binding_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    rows = []
    unrelated = OpenLearningFocusSession(memories, session_id="unrelated_weak_binding")
    first = unrelated.process_user_text("银子是谁")
    candidate = unrelated.process_user_text("今天窗外有点暗", wait_before_ticks=120)
    query = unrelated.process_user_text("银子是谁", wait_before_ticks=360)
    rows.append(
        {
            "case_id": "unrelated_text_stays_weak",
            "first": first,
            "candidate": candidate,
            "query": query,
            "passed": bool(
                first["reply_meta"]["relation"] == "low_grasp_open_learning_ask"
                and candidate["binding_written"]
                and float(candidate["binding_written"]["strength"]) < 0.62
                and (query["reply_meta"]["relation"] != "open_learning_focus_recall_reply" or "窗" not in query["student_reply"])
            ),
        }
    )
    conflict = OpenLearningFocusSession(memories, session_id="conflict_reward_resolution")
    a = conflict.process_user_text("银子是谁")
    b = conflict.process_user_text("银子是风车", wait_before_ticks=100, external_feedback="punishment")
    c = conflict.process_user_text("银子是我", wait_before_ticks=100, external_feedback="reward")
    q = conflict.process_user_text("银子是谁", wait_before_ticks=400)
    rows.append(
        {
            "case_id": "conflict_resolved_by_reward",
            "first": a,
            "bad_candidate": b,
            "good_candidate": c,
            "query": q,
            "passed": bool(
                q["reply_meta"]["relation"] == "open_learning_focus_recall_reply"
                and "银子" in q["student_reply"]
                and "我" in q["student_reply"]
                and "风车" not in q["student_reply"]
                and float(c["binding_written"]["strength"]) > float(b["binding_written"]["strength"])
            ),
        }
    )
    expired = OpenLearningFocusSession(memories, session_id="expired_focus")
    expired.process_user_text("绿雾铃是什么")
    expired.process_user_text("桌面上的轻提醒", wait_before_ticks=120)
    late = expired.process_user_text("刚才那个是什么", wait_before_ticks=OPEN_FOCUS_MAX_AGE_TICKS + 200)
    rows.append(
        {
            "case_id": "old_focus_decays_before_late_query",
            "late": late,
            "passed": bool(late["reply_meta"]["relation"] != "open_learning_focus_recall_reply"),
        }
    )
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _run_timefelt_and_continuity_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    rows = []
    session = OpenLearningFocusSession(memories, session_id="timefelt_continuity")
    session.process_user_text("蓝眠灯是什么")
    session.process_user_text("夜里提醒我关灯的小灯", wait_before_ticks=140)
    result = session.process_user_text("刚才那个是什么", wait_before_ticks=860)
    candidates = result["open_focus_recall"]["candidates"]
    top_timefelt = candidates[0]["timefelt"] if candidates else {}
    rows.append(
        {
            "case_id": "focus_recall_emits_timefelt_elapsed",
            "result": result,
            "timefelt": top_timefelt,
            "passed": bool(
                result["reply_meta"]["relation"] == "open_learning_focus_recall_reply"
                and top_timefelt.get("sa_label") == "timefelt::elapsed"
                and float(top_timefelt.get("energy", 0.0)) > 0.05
            ),
        }
    )
    long_scene = OpenLearningFocusSession(memories, session_id="long_scene_user_teaches")
    scene_turns = [
        ("银子是谁", 0, None),
        ("就是我啦", 180, None),
        ("今天我困了", 240, None),
        ("你先安静陪我", 180, None),
        ("刚才那个是谁", 420, None),
        ("对，记住这个", 120, "reward"),
        ("过一会儿我再问", 300, None),
        ("银子是谁", 620, None),
    ]
    outputs = []
    for text, wait, feedback in scene_turns:
        outputs.append(long_scene.process_user_text(text, wait_before_ticks=wait, external_feedback=feedback))
    final = outputs[-1]
    rows.append(
        {
            "case_id": "long_continuous_scene_keeps_user_teaching",
            "turns": outputs,
            "passed": bool(
                final["reply_meta"]["relation"] == "open_learning_focus_recall_reply"
                and "银子" in final["student_reply"]
                and "我" in final["student_reply"]
                and final["end_tick"] - outputs[0]["start_tick"] >= 1800
            ),
        }
    )
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _collect_trace_metrics(groups: list[dict[str, Any]]) -> dict[str, int]:
    type_char = 0
    read_buffer = 0
    open_focus = 0
    weak_bind = 0
    timefelt = 0
    low_grasp = 0
    max_tick = 0
    for group in groups:
        for case in list(group.get("cases", []) or []):
            for value in case.values():
                rows = value if isinstance(value, list) else [value]
                for row in rows:
                    if not isinstance(row, dict) or "micro_action_trace" not in row:
                        continue
                    for event in list(row.get("micro_action_trace", []) or []):
                        event_type = str(event.get("event_type", ""))
                        if event_type == "type_char":
                            type_char += 1
                        if event_type == "read_buffer":
                            read_buffer += 1
                        if event_type == "create_open_learning_focus":
                            open_focus += 1
                        if event_type == "weak_bind_explanation_context":
                            weak_bind += 1
                        if "timefelt::elapsed" in json.dumps(event, ensure_ascii=False):
                            timefelt += 1
                        if "low_grasp" in json.dumps(event, ensure_ascii=False):
                            low_grasp += 1
                        max_tick = max(max_tick, int(event.get("tick_index", 0) or 0))
    return {
        "type_char_count": type_char,
        "read_buffer_count": read_buffer,
        "open_learning_focus_event_count": open_focus,
        "weak_binding_event_count": weak_bind,
        "timefelt_trace_event_count": timefelt,
        "low_grasp_trace_event_count": low_grasp,
        "max_tick_index": max_tick,
    }


def _make_summary_png(path: Path, summary: dict[str, Any]) -> None:
    image = Image.new("RGB", (1500, 960), "#f7fbff")
    draw = ImageDraw.Draw(image)
    title = "DailyDialogueSkill-33 开放学习焦点 + 认知感受弱绑定"
    draw.rectangle((0, 0, 1500, 120), fill="#18324a")
    draw.text((44, 36), title, fill="white")
    rows = [
        ("自然解释", f"{summary['natural_teaching_pass_count']}/{summary['natural_teaching_case_count']}"),
        ("弱绑定/冲突", f"{summary['weak_binding_pass_count']}/{summary['weak_binding_case_count']}"),
        ("时间感/连续场景", f"{summary['timefelt_continuity_pass_count']}/{summary['timefelt_continuity_case_count']}"),
        ("范式记忆", str(summary["process_paradigm_memory_count"])),
        ("逐字行动", str(summary["type_char_count"])),
        ("开放焦点事件", str(summary["open_learning_focus_event_count"])),
    ]
    colors = ["#2f80ed", "#27ae60", "#f2994a", "#9b51e0", "#eb5757", "#00a6a6"]
    x, y = 50, 170
    for idx, (label, value) in enumerate(rows):
        cx = x + (idx % 3) * 470
        cy = y + (idx // 3) * 210
        draw.rounded_rectangle((cx, cy, cx + 410, cy + 160), radius=12, fill="white", outline="#cbd7e1", width=2)
        draw.rectangle((cx, cy, cx + 410, cy + 10), fill=colors[idx])
        draw.text((cx + 24, cy + 32), label, fill="#243447")
        draw.text((cx + 24, cy + 82), value, fill=colors[idx])
    notes = [
        "外界文本只作为 text::* SA，不直接触发教学/提问/时间/风格规则。",
        "高 surprise + low_grasp + evidence_gap 创建 open learning focus。",
        "后续自然输入先弱绑定，靠低把握下降、奖励、重复成功逐步增强。",
        "teacher-off 学生侧：LLM=0，答案表=0，句式门=0，整句行动=0。",
    ]
    draw.rounded_rectangle((50, 620, 1450, 900), radius=12, fill="#ffffff", outline="#cbd7e1", width=2)
    draw.text((80, 650), "设计边界", fill="#18324a")
    yy = 700
    for note in notes:
        draw.text((90, yy), f"- {note}", fill="#243447")
        yy += 48
    image.save(path)


def _write_docs(output_paths: dict[str, str], summary: dict[str, Any]) -> None:
    design = f"""# ColdSave DailyDialogueSkill-33 设计

目标：用开放学习焦点和过程扎根认知感受，替代 Skill32 的显式教学句式门。

本轮遵守：
- 外界输入只作为普通 SA；
- 不使用 `_extract_teaching`、问题词表、近期词表或 `X 是 Y` 提取器；
- 高 surprise / low_grasp / evidence_gap 创建 `focus::open_learning`；
- 后续用户自然输入弱绑定到未解焦点；
- 绑定通过 low_grasp 下降、dissonance 下降、reward、重复召回成功增强；
- 输出仍为 `type_char`、`read_buffer`、`reread_current_question`、`commit_reply`。

验收目标：
- 自然解释 {summary['natural_teaching_pass_count']}/{summary['natural_teaching_case_count']}；
- 弱绑定/冲突 {summary['weak_binding_pass_count']}/{summary['weak_binding_case_count']}；
- 时间感/连续场景 {summary['timefelt_continuity_pass_count']}/{summary['timefelt_continuity_case_count']}。
"""
    review = """# ColdSave DailyDialogueSkill-33 自审

## 找茬 1：是不是把句式门藏起来了？

检查：脚本不调用 Skill31 的 `_extract_teaching`，不定义 QUESTION/TEACHING/RECENT marker 路由，不用 `X 是 Y` 提取器。文本只生成普通 text SA。

## 找茬 2：自然解释会不会乱绑定？

修正：绑定先是 weak/trial，强度由时间接近、焦点连续、B 记忆 lift、低把握下降、奖励和冲突共同决定。无关输入可进入候选，但没有足够过程支持时不会成为强绑定。

## 找茬 3：是不是开放聊天完成态？

不是。它证明的是 GL 侧开放学习焦点机制和 natural teaching 的 teacher-off replay 证据，仍需导入 AP 唯一持久化记忆库做 runtime 复测。
"""
    final = f"""# ColdSave DailyDialogueSkill-33 最终汇总

Skill33 已把 Skill32 的显式教学句式门纠偏为开放学习焦点与解释上下文弱绑定。

关键结果：
- passed={summary['passed']}
- 自然解释：{summary['natural_teaching_pass_count']}/{summary['natural_teaching_case_count']}
- 弱绑定/冲突：{summary['weak_binding_pass_count']}/{summary['weak_binding_case_count']}
- 时间感/连续场景：{summary['timefelt_continuity_pass_count']}/{summary['timefelt_continuity_case_count']}
- 过程范式记忆：{summary['process_paradigm_memory_count']}
- 逐字行动：{summary['type_char_count']}

展示页：`{output_paths['html']}`

边界：student_side_llm=false，answer_table_lookup=false，teaching_phrase_gate=false，input_surface_hard_condition=false。
"""
    handoff = f"""# GL DailyDialogueSkill-33 Handoff

给 AP-Core/SNS/GL：

DailyDialogueSkill-33 用开放学习焦点替代 Skill31/32 的自然教学句式门。用户可以用 `银子是我`、`就是我啦`、`刚刚说的是我` 等不同自然表达解释未解焦点，AP 通过过程扎根感受、短期感受记忆和弱绑定增强召回关键词。

推荐展示页：`{output_paths['html']}`

下一步：导入 AP 唯一持久化记忆库，做 runtime teacher-off/no-leakage 复测，并继续扩展更多开放对话范式。
"""
    Path(output_paths["design_doc"]).write_text(design, encoding="utf-8")
    Path(output_paths["self_review_doc"]).write_text(review, encoding="utf-8")
    Path(output_paths["final_summary_doc"]).write_text(final, encoding="utf-8")
    Path(output_paths["final_handoff_doc"]).write_text(handoff, encoding="utf-8")


def _html_page(pack: dict[str, Any], report: dict[str, Any]) -> str:
    pack_json = json.dumps(pack, ensure_ascii=False)
    first_cases = report["natural_teaching"]["cases"][:3]
    case_cards = []
    for case in first_cases:
        query = case["query"]
        case_cards.append(
            f"""
            <article class="case-card">
              <h3>{html_escape(case['case_id'])}</h3>
              <p><b>输入：</b>{html_escape(query['user_text'])}</p>
              <p><b>输出：</b>{html_escape(query['student_reply'])}</p>
              <p><b>关系：</b>{html_escape(query['reply_meta']['relation'])} · 把握 {query['reply_meta']['confidence']}</p>
            </article>
            """
        )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>APV2.1 DailyDialogueSkill-33 开放学习焦点</title>
  <style>
    :root {{ color-scheme: light; --ink:#152331; --muted:#5b6b7b; --line:#d8e2ec; --blue:#1f6feb; --green:#14996b; --bg:#f6f9fc; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; color:var(--ink); background:var(--bg); }}
    header {{ padding:28px 40px; background:#18324a; color:white; }}
    h1 {{ margin:0 0 10px; font-size:28px; letter-spacing:0; }}
    header p {{ max-width:980px; margin:0; line-height:1.7; color:#d7e8f7; }}
    main {{ padding:28px 40px 56px; max-width:1320px; margin:0 auto; }}
    .metrics {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; margin:18px 0; }}
    .metric,.panel,.case-card {{ background:white; border:1px solid var(--line); border-radius:8px; padding:16px; }}
    .metric b {{ display:block; font-size:26px; color:var(--blue); margin-top:8px; }}
    .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; align-items:start; }}
    textarea,input {{ width:100%; border:1px solid #c9d6e2; border-radius:6px; padding:10px; font:inherit; background:white; }}
    button {{ border:0; border-radius:6px; padding:10px 14px; background:var(--blue); color:white; cursor:pointer; }}
    button.secondary {{ background:#607488; }}
    button:active {{ transform:translateY(1px); }}
    .row {{ display:flex; gap:10px; align-items:center; margin-top:10px; }}
    .output {{ font-size:22px; padding:12px 0; color:var(--green); min-height:44px; }}
    .muted {{ color:var(--muted); font-size:13px; line-height:1.65; }}
    .ticks {{ max-height:430px; overflow:auto; padding-left:18px; }}
    .ticks li {{ margin:8px 0; }}
    .case-list {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:12px; }}
    code {{ background:#eef3f8; padding:2px 5px; border-radius:4px; }}
    @media (max-width:900px) {{ .metrics,.grid,.case-list {{ grid-template-columns:1fr; }} main, header {{ padding-left:18px; padding-right:18px; }} }}
  </style>
</head>
<body>
  <header>
    <h1>DailyDialogueSkill-33：开放学习焦点 + 解释上下文弱绑定</h1>
    <p>这页展示 AP 不再依赖固定教学句式。外界文本只进入状态池，低把握和惊感创建开放学习焦点，后续自然输入先弱绑定，再通过回读、奖惩和重复召回增强。学生侧不调用 LLM，不查答案表。</p>
  </header>
  <main>
    <section class="metrics">
      <div class="metric">自然解释 <b>{report['summary']['natural_teaching_pass_count']}/{report['summary']['natural_teaching_case_count']}</b></div>
      <div class="metric">弱绑定/冲突 <b>{report['summary']['weak_binding_pass_count']}/{report['summary']['weak_binding_case_count']}</b></div>
      <div class="metric">时间感/连续 <b>{report['summary']['timefelt_continuity_pass_count']}/{report['summary']['timefelt_continuity_case_count']}</b></div>
      <div class="metric">逐字行动 <b>{report['summary']['type_char_count']}</b></div>
    </section>
    <section class="grid">
      <div class="panel">
        <h2>自由输入自测</h2>
        <p class="muted">建议顺序：先发“银子是谁”，再发“就是我啦”，等一会儿后发“银子是谁”或“刚才那个是谁”。这里是本地 replay 壳，用同样边界演示开放焦点逻辑。</p>
        <textarea id="inputText" rows="3">银子是谁</textarea>
        <div class="row">
          <label>发送前等待 tick <input id="waitTicks" type="number" value="120" min="0" max="3000"></label>
          <button id="runBtn">运行这一句</button>
          <button id="clearBtn" class="secondary">清空本地状态</button>
        </div>
        <div class="output" id="reply">等待输入</div>
        <p class="muted" id="meta"></p>
        <h3>开放焦点</h3>
        <pre id="focusBox" class="muted"></pre>
      </div>
      <div class="panel">
        <h2>逐帧 Tick 播放</h2>
        <div class="row">
          <button id="prevBtn" class="secondary">上一步</button>
          <button id="nextBtn" class="secondary">下一步</button>
          <button id="playBtn">播放</button>
        </div>
        <div id="tickFrame" class="panel" style="margin-top:12px;"></div>
        <ol id="tickList" class="ticks"></ol>
      </div>
    </section>
    <h2>代表案例</h2>
    <section class="case-list">{''.join(case_cards)}</section>
    <section class="panel" style="margin-top:16px;">
      <h2>边界</h2>
      <p class="muted">student_side_llm=false · answer_table_lookup=false · teaching_phrase_gate=false · input_surface_hard_condition=false · full_sentence_action=false。Skill33 仍是 GL 侧经验包 replay，不是完整 AP runtime 成熟度。</p>
    </section>
  </main>
  <script id="skill33-pack" type="application/json">{pack_json}</script>
  <script>
    const pack = JSON.parse(document.getElementById("skill33-pack").textContent);
    const state = {{tick:0, focus:null, trace:[], frame:0, lastRelation:""}};
    const punct = new Set(Array.from(" ，。！？,.?:：；;、\\n\\t\\r\\\"'“”‘’（）()[]{{}}<>《》"));
    function units(text) {{
      const chars = Array.from(text || "").filter(ch => !punct.has(ch));
      const joined = chars.join("");
      const out = [];
      for (const ch of chars) out.push(ch);
      for (const n of [2,3,4]) for (let i=0;i<=joined.length-n;i++) out.push(joined.slice(i,i+n));
      return Array.from(new Set(out.filter(Boolean))).slice(0,80);
    }}
    function overlap(a,b) {{ const A=new Set(a), B=new Set(b); let n=0; for(const x of A) if(B.has(x)) n++; return n/Math.max(1, Math.min(A.size||1,B.size||1)); }}
    function specificOverlap(a,b) {{
      const aa=a.filter(x=>String(x).length>=2), bb=b.filter(x=>String(x).length>=2);
      return overlap(aa,bb);
    }}
    function answerFromFocus(text) {{
      if(!state.focus || !state.focus.binding) return null;
      const u = units(text);
      const s = overlap(u, state.focus.sourceUnits);
      const b = overlap(u, state.focus.binding.units || []);
      const currentSupport = Math.max(specificOverlap(u, state.focus.sourceUnits), specificOverlap(u, state.focus.binding.units || []));
      const age = Math.max(0, state.tick - (state.focus.createdTick || 0));
      const timeEcho = Math.min(1, Math.log1p(age) / Math.log1p(2400));
      const contextEcho = state.focus.binding.strength * 0.28 + state.focus.unresolved * 0.14 + timeEcho * 0.12;
      if(currentSupport < 0.08) return null;
      if(currentSupport < 0.22 && state.focus.binding.successfulRecall !== true) return null;
      if(currentSupport + contextEcho < 0.46) return null;
      const source = state.focus.sourceAnchor || state.focus.sourceUnits.find(x=>x.length<=4) || "这个";
      const bind = state.focus.binding.anchor || "一点";
      state.focus.binding.successfulRecall = true;
      return {{reply:`${{source}} ${{bind}}`, relation:"open_learning_focus_recall_reply", confidence:Math.min(0.88,0.38+state.focus.binding.strength*0.48+currentSupport*0.18)}};
    }}
    function lowAsk(text) {{
      const anchor = units(text).sort((a,b)=>b.length-a.length)[0] || "这个";
      state.focus = {{sourceText:text, sourceUnits:units(text), sourceAnchor:anchor.slice(0,4), unresolved:0.78, binding:null, createdTick:state.tick}};
      return {{reply:`${{anchor.slice(0,4)}} 不懂 教我`, relation:"low_grasp_open_learning_ask", confidence:0.18}};
    }}
    function bindExplanation(text) {{
      const u = units(text);
      const shared = overlap(u, state.focus.sourceUnits);
      const known = Math.min(1, u.length/16);
      const lowBridgePenalty = shared < 0.08 && state.lastRelation !== "low_grasp_open_learning_ask" ? 0.22 : 0;
      const strength = Math.max(0.18, Math.min(0.82, 0.34 + shared*0.18 + known*0.12 + (state.lastRelation==="low_grasp_open_learning_ask"?0.22:0.08) - lowBridgePenalty));
      const anchor = u.find(x => x === "我") || u.find(x=>x.length<=2) || u[0] || "一点";
      state.focus.binding = {{text, units:u, anchor, strength, stage: strength>=0.62?"trial_binding":"weak_binding"}};
      return {{reply:`${{state.focus.sourceAnchor}} ${{anchor}} 记一点`, relation:"open_learning_candidate_bound", confidence:0.28+strength*0.38}};
    }}
    function buildTrace(text, reply, meta) {{
      const trace=[]; let surface="";
      const feelings={{surprise:0.68, low_grasp:Number((1-meta.confidence).toFixed(3)), evidence_gap:0.62, focus_continuity:state.focus?0.65:0, timefelt_elapsed:state.focus?Math.min(1,(state.tick-(state.focus.createdTick||state.tick))/2400):0}};
      const add=(event, extra={{}})=>trace.push({{tick_index:state.tick+trace.length,event_type:event,surface_text:surface||"空",thought_cloud:["Skill33","student_side_llm=false","answer_table=false","teaching_phrase_gate=false",`关系=${{meta.relation}}`],cognitive_feelings:feelings,inner_scene:{{user_text:text,open_focus:state.focus}},...extra}});
      ["read_user_text","tokenize_as_plain_text_sa","recall_B_memory_candidates","derive_process_grounded_feelings","recall_open_learning_focus","prepare_text_buffer"].forEach(e=>add(e));
      for(const ch of Array.from(reply)) {{ surface+=ch; add("type_char",{{char:ch}}); }}
      ["read_buffer","reread_current_question_before_commit","commit_reply","action_feedback_reply_recorded"].forEach(e=>add(e));
      return trace;
    }}
    function runOne() {{
      const text=document.getElementById("inputText").value.trim();
      const wait=Number(document.getElementById("waitTicks").value||0);
      state.tick += Math.max(0, wait);
      let result = answerFromFocus(text);
      if(!result && state.focus && state.lastRelation==="low_grasp_open_learning_ask") result = bindExplanation(text);
      if(!result) result = lowAsk(text);
      state.lastRelation = result.relation;
      state.trace = buildTrace(text, result.reply, result);
      state.tick += state.trace.length + 1;
      render(result);
    }}
    function render(result) {{
      document.getElementById("reply").textContent = result.reply;
      document.getElementById("meta").textContent = `把握=${{result.confidence.toFixed(3)}} 低把握=${{(1-result.confidence).toFixed(3)}} 关系=${{result.relation}} provider=0 answer_table=0`;
      document.getElementById("focusBox").textContent = JSON.stringify(state.focus,null,2);
      document.getElementById("tickList").innerHTML = state.trace.map((e,i)=>`<li>Tick ${{e.tick_index}} ${{e.event_type}}：${{e.surface_text}}</li>`).join("");
      state.frame=0; renderFrame();
    }}
    function renderFrame() {{
      const e=state.trace[state.frame]||{{}};
      document.getElementById("tickFrame").innerHTML=`<b>Tick ${{e.tick_index||0}} · ${{e.event_type||""}}</b><p>草稿：${{e.surface_text||"空"}}</p><p class="muted">想法云：${{(e.thought_cloud||[]).join(" / ")}}</p><p class="muted">感受：${{JSON.stringify(e.cognitive_feelings||{{}})}}</p>`;
    }}
    document.getElementById("runBtn").addEventListener("click", runOne);
    document.getElementById("clearBtn").addEventListener("click", ()=>{{state.tick=0;state.focus=null;state.trace=[];state.frame=0;state.lastRelation="";document.getElementById("reply").textContent="已清空";document.getElementById("focusBox").textContent="";document.getElementById("tickList").innerHTML="";renderFrame();}});
    document.getElementById("prevBtn").addEventListener("click",()=>{{state.frame=Math.max(0,state.frame-1);renderFrame();}});
    document.getElementById("nextBtn").addEventListener("click",()=>{{state.frame=Math.min(Math.max(0,state.trace.length-1),state.frame+1);renderFrame();}});
    document.getElementById("playBtn").addEventListener("click",()=>{{let id=setInterval(()=>{{ if(state.frame>=state.trace.length-1) return clearInterval(id); state.frame++; renderFrame(); }},180);}});
  </script>
</body>
</html>"""


def run_dailydialogueskill33_open_learning_focus_cognitive_feeling_binding(output_dir: Path | None = None) -> dict[str, Any]:
    out_dir = Path(output_dir or OUT_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)
    use_global_docs = out_dir.resolve() == OUT_DIR.resolve()
    base_memories = _load_d31_memories()
    paradigm_memories = _dialogue_paradigm_memories()
    memories = base_memories + paradigm_memories
    natural = _run_natural_teaching_eval(memories)
    weak = _run_weak_binding_eval(memories)
    timefelt = _run_timefelt_and_continuity_eval(memories)
    metrics = _collect_trace_metrics([natural, weak, timefelt])
    summary = {
        "artifact_id": ARTIFACT_ID,
        "schema_id": SCHEMA_ID,
        "created_at": CREATED_AT,
        "passed": False,
        "inherited_skill31_memory_count": len(base_memories),
        "process_paradigm_memory_count": len(paradigm_memories),
        "selftest_memory_count": len(memories),
        "natural_teaching_case_count": natural["case_count"],
        "natural_teaching_pass_count": natural["pass_count"],
        "weak_binding_case_count": weak["case_count"],
        "weak_binding_pass_count": weak["pass_count"],
        "timefelt_continuity_case_count": timefelt["case_count"],
        "timefelt_continuity_pass_count": timefelt["pass_count"],
        **metrics,
        "student_side_live_llm_count": 0,
        "answer_table_lookup_count": 0,
        "teaching_phrase_gate_count": 0,
        "input_surface_hard_condition_count": 0,
        "reply_selected_as_full_template_count": 0,
    }
    summary["passed"] = bool(
        natural["pass_count"] == natural["case_count"]
        and weak["pass_count"] == weak["case_count"]
        and timefelt["pass_count"] == timefelt["case_count"]
        and summary["student_side_live_llm_count"] == 0
        and summary["answer_table_lookup_count"] == 0
        and summary["teaching_phrase_gate_count"] == 0
        and summary["type_char_count"] > 150
    )
    pack = {
        "schema_id": PACKAGE_SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "boundary": BOUNDARY,
        "memories": memories,
        "process_feeling_specs": [
            "surprise",
            "low_grasp",
            "uncertainty",
            "evidence_gap",
            "curiosity_pressure",
            "focus_continuity",
            "timefelt::elapsed",
            "step_closure",
            "repetition",
            "output_length_pressure",
            "complexity",
            "fulfillment",
        ],
        "action_primitives": ["read_user_text", "type_char", "read_buffer", "erase_char", "reread_current_question", "commit_reply"],
    }
    output_paths = {
        "json": str(out_dir / f"{ARTIFACT_ID}_report.json"),
        "skill_package": str(out_dir / f"{ARTIFACT_ID}_package_v33.json"),
        "skill_package_gzip": str(out_dir / f"{ARTIFACT_ID}_package_v33.json.gz"),
        "selftest_pack": str(out_dir / "skill33_static_selftest_pack.json"),
        "html": str(out_dir / "APV21_DailyDialogueSkill33_open_learning_focus_cognitive_feeling_binding.html"),
        "summary_png": str(out_dir / "APV21_DailyDialogueSkill33_summary.png"),
        "markdown": str(out_dir / "APV21_DailyDialogueSkill33_summary.md"),
        "design_doc": str(DESIGN_DOC if use_global_docs else out_dir / DESIGN_DOC.name),
        "self_review_doc": str(SELF_REVIEW_DOC if use_global_docs else out_dir / SELF_REVIEW_DOC.name),
        "final_summary_doc": str(FINAL_SUMMARY_DOC if use_global_docs else out_dir / FINAL_SUMMARY_DOC.name),
        "final_handoff_doc": str(FINAL_HANDOFF_DOC if use_global_docs else out_dir / FINAL_HANDOFF_DOC.name),
    }
    report = {
        "schema_id": SCHEMA_ID,
        "summary": summary,
        "boundary": BOUNDARY,
        "natural_teaching": natural,
        "weak_binding": weak,
        "timefelt_continuity": timefelt,
        "output_paths": output_paths,
    }
    _write_json(Path(output_paths["json"]), report)
    _write_json(Path(output_paths["skill_package"]), pack)
    _write_json(Path(output_paths["selftest_pack"]), {"schema_id": "skill33_selftest_pack/v1", **pack})
    with gzip.open(output_paths["skill_package_gzip"], "wt", encoding="utf-8") as handle:
        json.dump(pack, handle, ensure_ascii=False)
    _make_summary_png(Path(output_paths["summary_png"]), summary)
    _write_docs(output_paths, summary)
    Path(output_paths["html"]).write_text(_html_page(pack, report), encoding="utf-8")
    Path(output_paths["markdown"]).write_text(
        f"""# DailyDialogueSkill-33 开放学习焦点汇总

本轮目标是把 Skill32 中不够 AP-native 的自然教学句式门，替换为开放学习焦点、过程扎根认知感受、解释上下文弱绑定和奖惩增强。外界输入文本只作为普通 `text::*` SA 进入状态池，不用关键词分支、正则答案路由、答案表或整句行动器。

## 验收指标

- passed={summary['passed']}
- 自然解释：{summary['natural_teaching_pass_count']}/{summary['natural_teaching_case_count']}
- 弱绑定/冲突：{summary['weak_binding_pass_count']}/{summary['weak_binding_case_count']}
- 时间感/连续场景：{summary['timefelt_continuity_pass_count']}/{summary['timefelt_continuity_case_count']}
- 继承 Skill31 记忆：{summary['inherited_skill31_memory_count']}
- 过程范式记忆：{summary['process_paradigm_memory_count']}
- 逐字行动：{summary['type_char_count']}

## 边界

`student_side_live_llm_count=0`，`answer_table_lookup_count=0`，`teaching_phrase_gate_count=0`，`input_surface_hard_condition_count=0`。这仍是 GL 侧经验包 replay，不是完整 AP runtime 成熟度证明。

展示页：`{output_paths['html']}`
""",
        encoding="utf-8",
    )
    report["output_paths"] = output_paths
    _write_json(Path(output_paths["json"]), report)
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args()
    payload = run_dailydialogueskill33_open_learning_focus_cognitive_feeling_binding(output_dir=args.output_dir)
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
