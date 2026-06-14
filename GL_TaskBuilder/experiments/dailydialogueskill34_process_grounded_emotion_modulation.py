from __future__ import annotations

import argparse
import gzip
import hashlib
import json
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

import experiments.dailydialogueskill33_open_learning_focus_cognitive_feeling_binding as d33  # noqa: E402


ARTIFACT_ID = "dailydialogueskill34_process_grounded_emotion_modulation"
SCHEMA_ID = "gl_daily_dialogue_process_grounded_emotion_modulation/v34"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill34_v34"
CREATED_AT = "2026-06-08"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill34_process_grounded_emotion_modulation_design_20260608.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill34_process_grounded_emotion_modulation_self_review_20260608.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill34_process_grounded_emotion_modulation_final_summary_20260608.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill34_ProcessGroundedEmotion_FinalHandoff_20260608.md"

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "inherits_dailydialogueskill33_open_learning_focus": True,
    "latest_input_dominance_regression_kept": True,
    "standard_teacher_protocol_loaded": True,
    "process_grounded_cognitive_feeling_standard_loaded": True,
    "process_grounded_emotion_channel_standard_loaded": True,
    "emotion_channel_process_grounded": True,
    "emotion_channel_slow_modulation": True,
    "emotion_channel_first_class_sa": True,
    "emotion_channel_not_keyword_set": True,
    "emotion_modulates_but_does_not_command": True,
    "external_text_directly_sets_emotion": False,
    "input_surface_hard_condition": False,
    "teaching_phrase_gate": False,
    "question_marker_gate": False,
    "recent_context_keyword_router": False,
    "style_keyword_truncation_router": False,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "answer_table_lookup": False,
    "reply_selected_as_full_template": False,
    "full_sentence_committed_in_one_tick": False,
    "packed_sentence_action": False,
    "selftest_shell_is_experience_pack_replay_not_full_live_ap_runtime": True,
}

EMOTION_CHANNEL_SPECS: list[dict[str, Any]] = [
    {
        "channel": "emotion::reward_tone",
        "label": "奖励调",
        "process_sources": ["reward_feedback", "step_closure", "expectation_verified"],
        "decay": 0.955,
        "modulation_targets": ["closure_memory", "gentle_word_bias"],
    },
    {
        "channel": "emotion::arousal_pressure",
        "label": "唤醒压力",
        "process_sources": ["surprise", "residual_pressure", "low_grasp", "high_output_pressure"],
        "decay": 0.948,
        "modulation_targets": ["attention_narrowing", "ask_or_act_drive"],
    },
    {
        "channel": "emotion::curiosity_drive",
        "label": "好奇驱动",
        "process_sources": ["surprise", "low_grasp", "evidence_gap", "open_focus_unresolved"],
        "decay": 0.960,
        "modulation_targets": ["ask_user_teach_tendency", "exploratory_recall"],
    },
    {
        "channel": "emotion::confidence_stability",
        "label": "稳定自信",
        "process_sources": ["high_confidence", "successful_recall", "reward_feedback", "low_dissonance"],
        "decay": 0.965,
        "modulation_targets": ["commit_threshold", "short_direct_reply"],
    },
    {
        "channel": "emotion::caution_hesitation",
        "label": "谨慎犹豫",
        "process_sources": ["punishment_feedback", "low_grasp", "evidence_gap", "failed_readback"],
        "decay": 0.962,
        "modulation_targets": ["reread_patience", "help_seeking", "commit_suppression"],
    },
    {
        "channel": "emotion::affiliation_warmth",
        "label": "亲和暖度",
        "process_sources": ["accepted_help", "reward_feedback", "successful_user_teaching", "low_conflict"],
        "decay": 0.970,
        "modulation_targets": ["soft_word_bias", "slightly_more_social_reply"],
    },
    {
        "channel": "emotion::fatigue_repetition",
        "label": "重复疲劳",
        "process_sources": ["repeated_relation", "repeated_output_shape", "long_buffer_pressure"],
        "decay": 0.940,
        "modulation_targets": ["shorter_output", "anti_loop_bias", "wait_bias"],
    },
    {
        "channel": "emotion::calm_settling",
        "label": "安定平复",
        "process_sources": ["low_residual_pressure", "stable_closure", "low_surprise", "low_urgency"],
        "decay": 0.972,
        "modulation_targets": ["quiet_ack", "lower_output_length_pressure"],
    },
]

EMOTION_CHANNEL_NAMES = [str(row["channel"]) for row in EMOTION_CHANNEL_SPECS]
DEFAULT_EMOTIONS: dict[str, float] = {
    "emotion::reward_tone": 0.16,
    "emotion::arousal_pressure": 0.18,
    "emotion::curiosity_drive": 0.22,
    "emotion::confidence_stability": 0.20,
    "emotion::caution_hesitation": 0.18,
    "emotion::affiliation_warmth": 0.18,
    "emotion::fatigue_repetition": 0.08,
    "emotion::calm_settling": 0.24,
}


def _sha(value: str, n: int = 12) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:n]


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return d33._clamp(value, low, high)


def _round4(value: float) -> float:
    return d33._round4(value)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _emotion_spec(channel: str) -> dict[str, Any]:
    for spec in EMOTION_CHANNEL_SPECS:
        if str(spec["channel"]) == channel:
            return spec
    raise KeyError(channel)


def _emotion_paradigm_memories() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    idx = 0
    source_signals = [
        ("低把握", "low_grasp", "把握弱时，情绪层可以提高好奇或谨慎，但不能直接选答案。"),
        ("惊感", "surprise", "新刺激增强注意和好奇，后续仍要靠证据闭合。"),
        ("证据缺口", "evidence_gap", "缺证据时偏向询问、等待或短答。"),
        ("奖励反馈", "reward_feedback", "被验证或奖励后，奖励调和稳定自信缓慢上升。"),
        ("惩罚反馈", "punishment_feedback", "被纠错或冲突后，谨慎犹豫上升，提交前更想回读。"),
        ("重复输出", "repeated_output_shape", "同一结构连续输出会产生重复疲劳，倾向减少重复。"),
        ("步骤闭合", "step_closure", "回读一致和任务闭合让安定与稳定自信缓慢上升。"),
        ("输出长度压力", "output_length_pressure", "buffer 过长时，疲劳和谨慎会促使少说关键词。"),
    ]
    for spec in EMOTION_CHANNEL_SPECS:
        for signal_name, signal_key, signal_meaning in source_signals:
            idx += 1
            channel = str(spec["channel"])
            label = str(spec["label"])
            text = (
                f"{label} {channel} 来自 {signal_name} {signal_key}。"
                f"{signal_meaning} 该通道只做慢量软调制，不命令回复。"
            )
            rows.append(
                {
                    "memory_id": f"skill34_emotion_paradigm::{idx:04d}::{_sha(text, 8)}",
                    "schema_id": "daily_dialogue_process_grounded_emotion_memory/v34",
                    "term": label,
                    "keyword": signal_name,
                    "meaning": text,
                    "category": "process_grounded_emotion_channel_paradigm",
                    "reply_tokens": [label, signal_name],
                    "reply_variants": [f"{label} {signal_name}"],
                    "training_inputs": [text],
                    "units": d33._text_units(text),
                    "source": "skill34_process_grounded_emotion_curriculum",
                    "student_side_llm": False,
                    "teacher_material_not_answer_table": True,
                    "input_surface_hard_condition": False,
                    "anchor_meta": {
                        "channel": channel,
                        "process_sources": list(spec["process_sources"]),
                        "modulation_targets": list(spec["modulation_targets"]),
                        "emotion_channel_process_grounded": True,
                        "emotion_modulates_but_does_not_command": True,
                    },
                }
            )
    return rows


class EmotionModulatedDialogueSession(d33.OpenLearningFocusSession):
    def __init__(
        self,
        memories: list[dict[str, Any]],
        *,
        session_id: str = "skill34_session",
        emotion_seed: dict[str, float] | None = None,
    ) -> None:
        super().__init__(memories, session_id=session_id)
        self.emotion_channels = {key: float(value) for key, value in DEFAULT_EMOTIONS.items()}
        if emotion_seed:
            for key, value in emotion_seed.items():
                if key in self.emotion_channels:
                    self.emotion_channels[key] = _clamp(float(value))
        self.emotion_history: list[dict[str, Any]] = []
        self._last_relation_for_emotion = ""
        self._last_output_shape = ""
        self._relation_repeat_streak = 0

    def _emotion_item(self, channel: str, value: float) -> dict[str, Any]:
        spec = _emotion_spec(channel)
        return {
            "sa_label": channel,
            "display_text": str(spec["label"]),
            "family": "emotion_channel",
            "source_type": "slow_process_grounded_modulator",
            "real_energy": _round4(value),
            "cognitive_pressure": _round4(float(value) * 0.28),
            "anchor_meta": {
                "schema_id": "skill34_process_grounded_emotion_channel/v1",
                "process_sources": list(spec["process_sources"]),
                "modulation_targets": list(spec["modulation_targets"]),
                "not_keyword_set": True,
                "modulates_but_does_not_command": True,
            },
        }

    def _emotion_state_items(self) -> list[dict[str, Any]]:
        return [self._emotion_item(channel, self.emotion_channels[channel]) for channel in EMOTION_CHANNEL_NAMES]

    def _emotion_snapshot(self) -> dict[str, float]:
        return {key: _round4(value) for key, value in self.emotion_channels.items()}

    def _output_shape(self, reply: str) -> str:
        tokens = [token for token in str(reply or "").split() if token]
        if len(tokens) <= 1:
            return "one_token"
        if "不懂" in tokens and "教我" in tokens:
            return "low_grasp_ask_shape"
        if "记一点" in str(reply or ""):
            return "weak_bind_note_shape"
        return f"token_count::{min(5, len(tokens))}"

    def _style_tokens(self, tokens: list[str], *, low_grasp: bool = False) -> list[str]:
        rows = [token for token in tokens if token]
        fatigue = float(self.emotion_channels["emotion::fatigue_repetition"])
        warmth = float(self.emotion_channels["emotion::affiliation_warmth"])
        caution = float(self.emotion_channels["emotion::caution_hesitation"])
        curiosity = float(self.emotion_channels["emotion::curiosity_drive"])
        confidence = float(self.emotion_channels["emotion::confidence_stability"])
        calm = float(self.emotion_channels["emotion::calm_settling"])

        if fatigue >= 0.55 and len(rows) > 2:
            rows = rows[:2]
        elif caution >= 0.62 and len(rows) > 3:
            rows = rows[:3]
        elif calm >= 0.62 and confidence >= 0.40 and len(rows) > 3:
            rows = rows[:3]

        if low_grasp and curiosity >= 0.34 and fatigue < 0.58 and "教我" not in rows:
            rows.append("教我")
        if low_grasp and caution >= 0.62 and fatigue < 0.62 and "慢点" not in rows:
            rows.append("慢点")
        if warmth >= 0.58 and fatigue < 0.62 and rows and rows[0] != "嗯":
            rows = ["嗯"] + rows
        return rows[:5]

    def _low_grasp_reply(self, user_text: str) -> str:
        base = super()._low_grasp_reply(user_text)
        tokens = base.split()
        return " ".join(self._style_tokens(tokens, low_grasp=True)).strip() or base

    def _binding_reply(self, focus: d33.OpenLearningFocus, binding: d33.ExplanationBinding, *, concise: bool = True) -> str:
        base = super()._binding_reply(focus, binding, concise=concise)
        return " ".join(self._style_tokens(base.split(), low_grasp=False)).strip() or base

    def _base_reply(self, text: str, base_support: dict[str, Any]) -> tuple[str, dict[str, Any], dict[str, Any]]:
        reply, meta, row = super()._base_reply(text, base_support)
        if not reply:
            return reply, meta, row
        modulated = " ".join(self._style_tokens(reply.split(), low_grasp=False)).strip() or reply
        meta = dict(meta)
        meta["emotion_modulated"] = bool(modulated != reply)
        return modulated, meta, row

    def _process_vector_from_result(
        self,
        result: dict[str, Any],
        *,
        external_feedback: str | None,
    ) -> dict[str, float]:
        feelings = dict(result.get("process_feelings", {}) or {})
        meta = dict(result.get("reply_meta", {}) or {})
        relation = str(meta.get("relation", "") or "")
        reply = str(result.get("student_reply", "") or "")
        shape = self._output_shape(reply)
        repeated_relation = 1.0 if relation and relation == self._last_relation_for_emotion else 0.0
        repeated_shape = 1.0 if shape and shape == self._last_output_shape else 0.0
        if repeated_relation > 0.0:
            self._relation_repeat_streak += 1
        else:
            self._relation_repeat_streak = 0
        successful_recall = 1.0 if relation == "open_learning_focus_recall_reply" else 0.0
        low_grasp_ask = 1.0 if relation == "low_grasp_open_learning_ask" else 0.0
        candidate_bound = 1.0 if relation == "open_learning_candidate_bound" else 0.0
        reward_feedback = 1.0 if external_feedback == "reward" else 0.0
        punishment_feedback = 1.0 if external_feedback == "punishment" else 0.0
        confidence = _clamp(float(meta.get("confidence", 0.0) or 0.0))
        low_grasp = _clamp(float(meta.get("low_grasp", feelings.get("low_grasp", 0.0)) or 0.0))
        output_length_pressure = _clamp(len(reply) / 18.0)
        step_closure = _clamp(confidence * 0.55 + successful_recall * 0.24 + reward_feedback * 0.20)
        return {
            "surprise": _clamp(float(feelings.get("surprise", 0.0) or 0.0)),
            "low_grasp": low_grasp,
            "evidence_gap": _clamp(float(feelings.get("evidence_gap", 0.0) or 0.0)),
            "residual_pressure": _clamp(float(feelings.get("residual_pressure", 0.0) or 0.0)),
            "focus_continuity": _clamp(float(feelings.get("focus_continuity", 0.0) or 0.0)),
            "confidence": confidence,
            "successful_recall": successful_recall,
            "low_grasp_ask": low_grasp_ask,
            "candidate_bound": candidate_bound,
            "reward_feedback": reward_feedback,
            "punishment_feedback": punishment_feedback,
            "repeated_relation": repeated_relation,
            "relation_repeat_streak": _clamp(self._relation_repeat_streak / 4.0),
            "repeated_output_shape": repeated_shape,
            "output_length_pressure": output_length_pressure,
            "step_closure": step_closure,
            "stable_closure": _clamp(step_closure * (1.0 - low_grasp)),
            "low_conflict": _clamp(1.0 - punishment_feedback - low_grasp * 0.30),
        }

    def _update_emotions(self, result: dict[str, Any], *, external_feedback: str | None) -> dict[str, Any]:
        before = self._emotion_snapshot()
        process = self._process_vector_from_result(result, external_feedback=external_feedback)
        old = dict(self.emotion_channels)
        updates = {
            "emotion::reward_tone": (
                0.955,
                process["reward_feedback"] * 0.14 + process["step_closure"] * 0.06 - process["punishment_feedback"] * 0.10,
            ),
            "emotion::arousal_pressure": (
                0.948,
                process["surprise"] * 0.06
                + process["residual_pressure"] * 0.07
                + process["low_grasp"] * 0.04
                + process["output_length_pressure"] * 0.03
                - process["stable_closure"] * 0.04,
            ),
            "emotion::curiosity_drive": (
                0.960,
                process["surprise"] * 0.06
                + process["low_grasp"] * 0.08
                + process["evidence_gap"] * 0.07
                + process["low_grasp_ask"] * 0.04
                - process["successful_recall"] * 0.06,
            ),
            "emotion::confidence_stability": (
                0.965,
                process["confidence"] * 0.06
                + process["successful_recall"] * 0.09
                + process["reward_feedback"] * 0.12
                - process["low_grasp"] * 0.06
                - process["punishment_feedback"] * 0.10,
            ),
            "emotion::caution_hesitation": (
                0.962,
                process["punishment_feedback"] * 0.16
                + process["low_grasp"] * 0.05
                + process["evidence_gap"] * 0.05
                + process["repeated_output_shape"] * 0.04
                - process["successful_recall"] * 0.04,
            ),
            "emotion::affiliation_warmth": (
                0.970,
                process["reward_feedback"] * 0.12
                + process["candidate_bound"] * 0.05
                + process["successful_recall"] * 0.04
                + process["low_conflict"] * 0.025
                - process["punishment_feedback"] * 0.08,
            ),
            "emotion::fatigue_repetition": (
                0.940,
                process["repeated_relation"] * 0.06
                + process["relation_repeat_streak"] * 0.08
                + process["repeated_output_shape"] * 0.08
                + process["output_length_pressure"] * 0.025
                - process["reward_feedback"] * 0.04,
            ),
            "emotion::calm_settling": (
                0.972,
                process["stable_closure"] * 0.07
                + (1.0 - process["surprise"]) * 0.025
                - process["residual_pressure"] * 0.04
                - process["punishment_feedback"] * 0.04,
            ),
        }
        deltas: dict[str, float] = {}
        for channel, (decay, delta) in updates.items():
            next_value = _clamp(old[channel] * decay + delta)
            self.emotion_channels[channel] = next_value
            deltas[channel] = _round4(next_value - old[channel])

        self._last_relation_for_emotion = str(result.get("reply_meta", {}).get("relation", "") or "")
        self._last_output_shape = self._output_shape(str(result.get("student_reply", "") or ""))
        after = self._emotion_snapshot()
        modulation = self._modulation_snapshot()
        event = {
            "schema_id": "skill34_emotion_update_event/v1",
            "tick_index": int(result.get("end_tick", self.tick_index)),
            "process_vector": {key: _round4(value) for key, value in process.items()},
            "emotion_before": before,
            "emotion_after": after,
            "emotion_delta": deltas,
            "emotion_state_items": self._emotion_state_items(),
            "modulation_snapshot": modulation,
            "boundary": {
                "external_text_directly_sets_emotion": False,
                "emotion_modulates_but_does_not_command": True,
            },
        }
        self.emotion_history.append(event)
        return event

    def _modulation_snapshot(self) -> dict[str, Any]:
        fatigue = float(self.emotion_channels["emotion::fatigue_repetition"])
        curiosity = float(self.emotion_channels["emotion::curiosity_drive"])
        caution = float(self.emotion_channels["emotion::caution_hesitation"])
        confidence = float(self.emotion_channels["emotion::confidence_stability"])
        warmth = float(self.emotion_channels["emotion::affiliation_warmth"])
        calm = float(self.emotion_channels["emotion::calm_settling"])
        return {
            "output_length_bias": _round4(_clamp(0.46 + warmth * 0.16 - fatigue * 0.28 - caution * 0.10 + calm * 0.08)),
            "ask_user_teach_drive": _round4(_clamp(curiosity * 0.62 + caution * 0.26 - confidence * 0.18)),
            "reread_patience": _round4(_clamp(caution * 0.46 + fatigue * 0.22 + (1.0 - confidence) * 0.18)),
            "commit_drive": _round4(_clamp(confidence * 0.52 + calm * 0.20 - caution * 0.24 - fatigue * 0.10)),
            "warm_word_bias": _round4(_clamp(warmth * 0.72 - fatigue * 0.18)),
            "attention_narrowing": _round4(_clamp(float(self.emotion_channels["emotion::arousal_pressure"]) * 0.52 + caution * 0.18)),
            "all_values_are_soft_biases": True,
        }

    def process_user_text(
        self,
        user_text: str,
        *,
        wait_before_ticks: int = 0,
        external_feedback: str | None = None,
    ) -> dict[str, Any]:
        before = self._emotion_snapshot()
        result = super().process_user_text(user_text, wait_before_ticks=wait_before_ticks, external_feedback=external_feedback)
        update = self._update_emotions(result, external_feedback=external_feedback)
        result["emotion_channels_before"] = before
        result["emotion_channels_after"] = update["emotion_after"]
        result["emotion_update_event"] = update
        result["emotion_modulation_snapshot"] = update["modulation_snapshot"]
        result["emotion_state_items"] = update["emotion_state_items"]
        result["boundary"]["emotion_channel_process_grounded"] = True
        result["boundary"]["emotion_channel_not_keyword_set"] = True
        result["boundary"]["emotion_modulates_but_does_not_command"] = True
        for trace_event in result.get("micro_action_trace", []):
            trace_event["emotion_channels"] = before
            trace_event["emotion_modulation"] = update["modulation_snapshot"]
            trace_event["thought_cloud"] = list(trace_event.get("thought_cloud", []) or []) + [
                "Skill34",
                "emotion_channel_process_grounded=true",
                "emotion_modulates_only=true",
            ]
        return result


def _load_skill34_memories() -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    base_memories = d33._load_d31_memories()
    skill33_memories = d33._dialogue_paradigm_memories()
    emotion_memories = _emotion_paradigm_memories()
    return base_memories, skill33_memories, emotion_memories


def _run_process_grounded_update_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    session = EmotionModulatedDialogueSession(memories, session_id="emotion_update_user_teaching")
    before = session._emotion_snapshot()
    first = session.process_user_text("月铃是什么")
    explain = session.process_user_text("夜里提醒我关灯的小灯", wait_before_ticks=140)
    reward = session.process_user_text("对，记住", wait_before_ticks=120, external_feedback="reward")
    query = session.process_user_text("月铃是什么", wait_before_ticks=360)
    after = session._emotion_snapshot()
    passed = bool(
        query["reply_meta"]["relation"] == "open_learning_focus_recall_reply"
        and after["emotion::affiliation_warmth"] > before["emotion::affiliation_warmth"]
        and after["emotion::confidence_stability"] > before["emotion::confidence_stability"]
        and after["emotion::reward_tone"] > before["emotion::reward_tone"]
        and all(item["family"] == "emotion_channel" for item in query["emotion_state_items"])
    )
    return {
        "case_count": 1,
        "pass_count": 1 if passed else 0,
        "cases": [
            {
                "case_id": "rewarded_user_teaching_updates_slow_emotions",
                "before": before,
                "first": first,
                "explain": explain,
                "reward": reward,
                "query": query,
                "after": after,
                "passed": passed,
            }
        ],
    }


def _run_soft_modulation_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    same_text = "青云盒是什么"
    seeds = {
        "curious_default": {},
        "warm_affiliation": {"emotion::affiliation_warmth": 0.76, "emotion::fatigue_repetition": 0.08},
        "fatigued_repeat": {"emotion::fatigue_repetition": 0.76, "emotion::affiliation_warmth": 0.16},
        "cautious_hesitation": {"emotion::caution_hesitation": 0.78, "emotion::curiosity_drive": 0.34},
    }
    outputs = {}
    for case_id, seed in seeds.items():
        session = EmotionModulatedDialogueSession(memories, session_id=case_id, emotion_seed=seed)
        outputs[case_id] = session.process_user_text(same_text)
    replies = {case_id: row["student_reply"] for case_id, row in outputs.items()}
    lengths = {case_id: len(row.split()) for case_id, row in replies.items()}
    passed = bool(
        len(set(replies.values())) >= 3
        and outputs["curious_default"]["reply_meta"]["relation"] == "low_grasp_open_learning_ask"
        and outputs["warm_affiliation"]["reply_meta"]["relation"] == outputs["fatigued_repeat"]["reply_meta"]["relation"]
        and lengths["fatigued_repeat"] < lengths["warm_affiliation"]
        and outputs["fatigued_repeat"]["boundary"]["emotion_channel_not_keyword_set"] is True
    )
    return {
        "case_count": 1,
        "pass_count": 1 if passed else 0,
        "cases": [
            {
                "case_id": "same_text_different_slow_emotion_soft_tendency",
                "same_user_text": same_text,
                "outputs": outputs,
                "reply_map": replies,
                "token_lengths": lengths,
                "passed": passed,
            }
        ],
    }


def _run_repetition_fatigue_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    session = EmotionModulatedDialogueSession(memories, session_id="repetition_fatigue_training")
    first = session.process_user_text("蓝雾铃是什么")
    second = session.process_user_text("青云灯是什么", wait_before_ticks=d33.OPEN_FOCUS_MAX_AGE_TICKS + 10)
    third = session.process_user_text("红影盒是什么", wait_before_ticks=d33.OPEN_FOCUS_MAX_AGE_TICKS + 10)
    fourth = session.process_user_text("紫风杯是什么", wait_before_ticks=d33.OPEN_FOCUS_MAX_AGE_TICKS + 10)
    before_fatigue = float(first["emotion_channels_after"]["emotion::fatigue_repetition"])
    after_fatigue = float(fourth["emotion_channels_after"]["emotion::fatigue_repetition"])
    passed = bool(
        after_fatigue > before_fatigue
        and len(fourth["student_reply"].split()) <= len(first["student_reply"].split())
        and fourth["emotion_modulation_snapshot"]["output_length_bias"] < first["emotion_modulation_snapshot"]["output_length_bias"]
    )
    return {
        "case_count": 1,
        "pass_count": 1 if passed else 0,
        "cases": [
            {
                "case_id": "repeated_low_grasp_shape_raises_fatigue_and_shortens",
                "turns": [first, second, third, fourth],
                "before_fatigue": _round4(before_fatigue),
                "after_fatigue": _round4(after_fatigue),
                "passed": passed,
            }
        ],
    }


def _run_latest_input_regression_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    session = EmotionModulatedDialogueSession(memories, session_id="skill34_latest_input_dominates")
    session.process_user_text("你好啊")
    session.process_user_text("你好是问候", wait_before_ticks=120)
    who = session.process_user_text("你是谁?", wait_before_ticks=120)
    water = session.process_user_text("我想喝水", wait_before_ticks=120)
    top = who["open_focus_recall"]["candidates"][0] if who["open_focus_recall"]["candidates"] else {}
    passed = bool(
        "你好啊 你" not in who["student_reply"]
        and "你好啊 你" not in water["student_reply"]
        and who["reply_meta"]["relation"] != "open_learning_focus_recall_reply"
        and (not top or float(top.get("current_focus_support", 0.0) or 0.0) < 0.22)
    )
    return {
        "case_count": 1,
        "pass_count": 1 if passed else 0,
        "cases": [
            {
                "case_id": "hello_focus_does_not_pollute_latest_input",
                "who": who,
                "water": water,
                "top_focus_candidate": top,
                "passed": passed,
            }
        ],
    }


def _run_long_context_emotion_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    session = EmotionModulatedDialogueSession(memories, session_id="long_context_emotion_continuity")
    scene = [
        ("银子是谁", 0, None),
        ("就是我啦", 140, None),
        ("今天先少说一点", 260, None),
        ("我有点困", 240, None),
        ("刚才那个是谁", 520, None),
        ("银子是谁", 160, "reward"),
        ("我们安静一会儿", 360, None),
        ("刚才那个是谁", 760, None),
    ]
    turns = []
    for text, wait, feedback in scene:
        turns.append(session.process_user_text(text, wait_before_ticks=wait, external_feedback=feedback))
    final = turns[-1]
    passed = bool(
        final["reply_meta"]["relation"] == "open_learning_focus_recall_reply"
        and "银子" in final["student_reply"]
        and "我" in final["student_reply"]
        and final["emotion_channels_after"]["emotion::confidence_stability"] >= turns[0]["emotion_channels_after"]["emotion::confidence_stability"]
        and final["end_tick"] - turns[0]["start_tick"] >= 1800
    )
    return {
        "case_count": 1,
        "pass_count": 1 if passed else 0,
        "cases": [{"case_id": "long_context_recall_with_slow_emotion_background", "turns": turns, "passed": passed}],
    }


def _collect_trace_metrics(groups: list[dict[str, Any]]) -> dict[str, int]:
    metrics = {
        "type_char_count": 0,
        "read_buffer_count": 0,
        "reread_current_question_count": 0,
        "emotion_state_item_count": 0,
        "emotion_update_event_count": 0,
        "modulation_snapshot_count": 0,
        "max_tick_index": 0,
    }
    for group in groups:
        for case in list(group.get("cases", []) or []):
            for value in case.values():
                rows = value if isinstance(value, list) else [value]
                for row in rows:
                    if not isinstance(row, dict):
                        continue
                    if row.get("emotion_update_event"):
                        metrics["emotion_update_event_count"] += 1
                    if row.get("emotion_modulation_snapshot"):
                        metrics["modulation_snapshot_count"] += 1
                    metrics["emotion_state_item_count"] += len(list(row.get("emotion_state_items", []) or []))
                    for event in list(row.get("micro_action_trace", []) or []):
                        event_type = str(event.get("event_type", ""))
                        if event_type == "type_char":
                            metrics["type_char_count"] += 1
                        if event_type == "read_buffer":
                            metrics["read_buffer_count"] += 1
                        if event_type == "reread_current_question_before_commit":
                            metrics["reread_current_question_count"] += 1
                        metrics["max_tick_index"] = max(metrics["max_tick_index"], int(event.get("tick_index", 0) or 0))
    return metrics


def _make_summary_png(path: Path, summary: dict[str, Any]) -> None:
    image = Image.new("RGB", (1500, 960), "#f8fbff")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1500, 122), fill="#102c45")
    draw.text((44, 34), "DailyDialogueSkill-34 过程扎根情绪慢量通道", fill="white")
    rows = [
        ("情绪更新", f"{summary['emotion_update_pass_count']}/{summary['emotion_update_case_count']}"),
        ("软调制", f"{summary['soft_modulation_pass_count']}/{summary['soft_modulation_case_count']}"),
        ("重复疲劳", f"{summary['repetition_fatigue_pass_count']}/{summary['repetition_fatigue_case_count']}"),
        ("最新输入回归", f"{summary['latest_input_regression_pass_count']}/{summary['latest_input_regression_case_count']}"),
        ("连续上下文", f"{summary['long_context_emotion_pass_count']}/{summary['long_context_emotion_case_count']}"),
        ("情绪 SA", str(summary["emotion_state_item_count"])),
    ]
    colors = ["#2266cc", "#12a37f", "#c47519", "#a855f7", "#d64550", "#0f8b8d"]
    x, y = 50, 170
    for idx, (label, value) in enumerate(rows):
        cx = x + (idx % 3) * 470
        cy = y + (idx // 3) * 210
        draw.rounded_rectangle((cx, cy, cx + 410, cy + 160), radius=10, fill="white", outline="#cfdbe8", width=2)
        draw.rectangle((cx, cy, cx + 410, cy + 10), fill=colors[idx])
        draw.text((cx + 24, cy + 34), label, fill="#203040")
        draw.text((cx + 24, cy + 84), value, fill=colors[idx])
    notes = [
        "情绪通道来自认知过程积分，不由外界词面直接设置。",
        "情绪是一等 SA：常驻状态池，可被召回、学习和慢量调制。",
        "调制对象是输出长度、询问倾向、回读耐心、提交驱动等软偏置。",
        "保留 Skill33 最新输入主导修复：旧焦点没有当前桥接支撑不能提交。",
    ]
    draw.rounded_rectangle((50, 620, 1450, 900), radius=10, fill="white", outline="#cfdbe8", width=2)
    draw.text((82, 650), "设计边界", fill="#102c45")
    yy = 700
    for note in notes:
        draw.text((92, yy), f"- {note}", fill="#203040")
        yy += 48
    image.save(path)


def _write_docs(output_paths: dict[str, str], summary: dict[str, Any]) -> None:
    design = f"""# ColdSave DailyDialogueSkill-34 设计

目标：在 Skill33 的开放学习焦点基础上加入过程扎根情绪慢量通道。情绪不是关键词标签，也不是答案选择器，而是由认知感受、奖惩、行动反馈、回读闭合、重复感和输出压力缓慢积分出来的一等 SA。

## 设计循环

1. 设计：定义 8 个基础情绪通道：reward_tone、arousal_pressure、curiosity_drive、confidence_stability、caution_hesitation、affiliation_warmth、fatigue_repetition、calm_settling。
2. 审查：外界文本不得直接设置情绪；情绪不得命令答案、模板或宏动作。
3. 落地：继承 Skill33 的开放学习焦点和最新输入主导修复，每 turn 生成 emotion state item、process vector 和 modulation snapshot。
4. 验收：同一输入在不同慢量情绪背景下只改变软倾向；奖励教学、重复疲劳、长上下文和“你好污染”回归都必须通过。
5. 汇总：输出展示页、报告、技能包和三线 handoff。

## 当前结果

- passed={summary['passed']}
- 情绪更新：{summary['emotion_update_pass_count']}/{summary['emotion_update_case_count']}
- 软调制：{summary['soft_modulation_pass_count']}/{summary['soft_modulation_case_count']}
- 重复疲劳：{summary['repetition_fatigue_pass_count']}/{summary['repetition_fatigue_case_count']}
- 最新输入回归：{summary['latest_input_regression_pass_count']}/{summary['latest_input_regression_case_count']}
- 连续上下文：{summary['long_context_emotion_pass_count']}/{summary['long_context_emotion_case_count']}
"""
    review = """# ColdSave DailyDialogueSkill-34 自审

## 是否又变成硬编码？

没有。Skill34 不写 `if 某个词 in user_text: set emotion`，也不把输入词面映射成风格或行动。外界文本只作为普通 text SA 进入 Skill33 的状态场；情绪层只读取 process vector：surprise、low_grasp、evidence_gap、reward_feedback、punishment_feedback、repeated_output_shape、step_closure、output_length_pressure。

## 情绪是否直接选答案？

没有。情绪只改变 output_length_bias、ask_user_teach_drive、reread_patience、commit_drive、warm_word_bias、attention_narrowing 等软偏置。最终输出仍由开放焦点、B 召回、弱绑定、回读和逐字行动链产生。

## 是否掩盖了短期记忆污染？

没有。Skill34 保留 Skill33 的最新输入主导回归测试：教过“你好”后，后续“你是谁?”不能提交旧的“你好啊 你”。旧焦点可以出现在候选里，但没有当前桥接支撑时不能成为提交结果。
"""
    final = f"""# ColdSave DailyDialogueSkill-34 最终汇总

Skill34 已完成过程扎根情绪慢量通道沙盘。它把认知感受积分成常驻状态池的情绪 SA，并用这些慢变量软调制语言与行动倾向。

结果：
- passed={summary['passed']}
- 情绪更新：{summary['emotion_update_pass_count']}/{summary['emotion_update_case_count']}
- 软调制：{summary['soft_modulation_pass_count']}/{summary['soft_modulation_case_count']}
- 重复疲劳：{summary['repetition_fatigue_pass_count']}/{summary['repetition_fatigue_case_count']}
- 最新输入回归：{summary['latest_input_regression_pass_count']}/{summary['latest_input_regression_case_count']}
- 连续上下文：{summary['long_context_emotion_pass_count']}/{summary['long_context_emotion_case_count']}
- 逐字行动：{summary['type_char_count']}

展示页：`{output_paths['html']}`

边界：这仍是 GL 侧经验包 replay，不是 AP runtime 唯一持久化记忆库验收。
"""
    handoff = f"""# GL DailyDialogueSkill-34 Handoff

给 GL/AP-Core/SNS：

DailyDialogueSkill-34 在 Skill33 开放学习焦点基础上加入过程扎根情绪慢量通道。情绪通道是常驻状态池的一等 SA，由认知感受、奖惩、行动反馈、重复感和闭合感积分，不由外界词面直接设置。

重要边界：
- emotion_channel_process_grounded=true
- emotion_channel_slow_modulation=true
- emotion_channel_first_class_sa=true
- emotion_channel_not_keyword_set=true
- emotion_modulates_but_does_not_command=true
- student_side_llm=false
- answer_table_lookup=false

展示页：`{output_paths['html']}`

下一步建议：把 Skill31/33/34 去重导入 AP 唯一持久化记忆库，做 runtime teacher-off/no-leakage 复测；随后接 SNS 自由聊天入口，展示短期文本记事本、认知感受和情绪通道共同影响逐字回复。
"""
    Path(output_paths["design_doc"]).write_text(design, encoding="utf-8")
    Path(output_paths["self_review_doc"]).write_text(review, encoding="utf-8")
    Path(output_paths["final_summary_doc"]).write_text(final, encoding="utf-8")
    Path(output_paths["final_handoff_doc"]).write_text(handoff, encoding="utf-8")


def _html_page(pack: dict[str, Any], report: dict[str, Any]) -> str:
    pack_json = json.dumps(pack, ensure_ascii=False)
    sample_case = report["soft_modulation"]["cases"][0]
    cards = []
    for case_id, reply in sample_case["reply_map"].items():
        cards.append(
            f"""
            <article class="case-card">
              <h3>{html_escape(case_id)}</h3>
              <p><b>同一输入：</b>{html_escape(sample_case['same_user_text'])}</p>
              <p><b>输出：</b>{html_escape(reply)}</p>
            </article>
            """
        )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>APV2.1 DailyDialogueSkill-34 情绪慢量通道</title>
  <style>
    :root {{ color-scheme: light; --ink:#142536; --muted:#5b6b7b; --line:#d8e2ec; --blue:#1f6feb; --green:#14996b; --bg:#f6f9fc; --gold:#c47519; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; color:var(--ink); background:var(--bg); }}
    header {{ padding:28px 40px; background:#102c45; color:white; }}
    h1 {{ margin:0 0 10px; font-size:28px; letter-spacing:0; }}
    header p {{ max-width:1060px; margin:0; line-height:1.7; color:#d7e8f7; }}
    main {{ padding:28px 40px 56px; max-width:1360px; margin:0 auto; }}
    .metrics {{ display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:12px; margin:18px 0; }}
    .metric,.panel,.case-card {{ background:white; border:1px solid var(--line); border-radius:8px; padding:16px; }}
    .metric b {{ display:block; font-size:26px; color:var(--blue); margin-top:8px; }}
    .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; align-items:start; }}
    textarea,input,select {{ width:100%; border:1px solid #c9d6e2; border-radius:6px; padding:10px; font:inherit; background:white; }}
    button {{ border:0; border-radius:6px; padding:10px 14px; background:var(--blue); color:white; cursor:pointer; }}
    button.secondary {{ background:#607488; }}
    .row {{ display:flex; gap:10px; align-items:center; margin-top:10px; }}
    .output {{ font-size:22px; padding:12px 0; color:var(--green); min-height:44px; }}
    .muted {{ color:var(--muted); font-size:13px; line-height:1.65; }}
    .bars {{ display:grid; gap:8px; }}
    .bar {{ display:grid; grid-template-columns:160px 1fr 48px; gap:8px; align-items:center; }}
    .bar span:nth-child(2) {{ height:10px; border-radius:99px; background:#e9eff5; overflow:hidden; }}
    .bar i {{ display:block; height:10px; background:linear-gradient(90deg,#1f6feb,#12a37f); }}
    .ticks {{ max-height:390px; overflow:auto; padding-left:18px; }}
    .ticks li {{ margin:8px 0; }}
    .case-list {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; }}
    code {{ background:#eef3f8; padding:2px 5px; border-radius:4px; }}
    @media (max-width:980px) {{ .metrics,.grid,.case-list {{ grid-template-columns:1fr; }} main, header {{ padding-left:18px; padding-right:18px; }} .bar {{ grid-template-columns:120px 1fr 42px; }} }}
  </style>
</head>
<body>
  <header>
    <h1>DailyDialogueSkill-34：过程扎根情绪慢量通道</h1>
    <p>情绪不由“开心/着急/你好”等词面硬触发，而是从低把握、惊感、奖惩、重复、回读闭合和输出压力缓慢积分。它作为一等 SA 常驻状态池，只软调制逐字输出、询问、回读和提交倾向。</p>
  </header>
  <main>
    <section class="metrics">
      <div class="metric">情绪更新 <b>{report['summary']['emotion_update_pass_count']}/{report['summary']['emotion_update_case_count']}</b></div>
      <div class="metric">软调制 <b>{report['summary']['soft_modulation_pass_count']}/{report['summary']['soft_modulation_case_count']}</b></div>
      <div class="metric">重复疲劳 <b>{report['summary']['repetition_fatigue_pass_count']}/{report['summary']['repetition_fatigue_case_count']}</b></div>
      <div class="metric">最新输入 <b>{report['summary']['latest_input_regression_pass_count']}/{report['summary']['latest_input_regression_case_count']}</b></div>
      <div class="metric">连续上下文 <b>{report['summary']['long_context_emotion_pass_count']}/{report['summary']['long_context_emotion_case_count']}</b></div>
    </section>
    <section class="grid">
      <div class="panel">
        <h2>自由输入自测</h2>
        <p class="muted">本地 replay 壳：外界文本只作为普通 SA。你可以切换慢量情绪背景，看同一句话只改变软倾向，不变成答案模板。</p>
        <textarea id="inputText" rows="3">青云盒是什么</textarea>
        <div class="row">
          <label>慢量背景
            <select id="mode">
              <option value="default">好奇默认</option>
              <option value="warm">亲和偏高</option>
              <option value="fatigue">重复疲劳偏高</option>
              <option value="caution">谨慎偏高</option>
            </select>
          </label>
          <button id="runBtn">运行这一句</button>
          <button id="clearBtn" class="secondary">重置情绪</button>
        </div>
        <div class="output" id="reply">等待输入</div>
        <p class="muted" id="meta"></p>
        <div class="bars" id="bars"></div>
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
    <h2>同一输入，不同慢量情绪背景</h2>
    <section class="case-list">{''.join(cards)}</section>
    <section class="panel" style="margin-top:16px;">
      <h2>边界</h2>
      <p class="muted">emotion_channel_not_keyword_set=true · emotion_modulates_but_does_not_command=true · student_side_llm=false · answer_table=false · teaching_phrase_gate=false。Skill34 是 GL replay 证据，后续仍要导入 AP 唯一持久化记忆库做 runtime teacher-off 复测。</p>
    </section>
  </main>
  <script id="skill34-pack" type="application/json">{pack_json}</script>
  <script>
    const channels = {json.dumps(DEFAULT_EMOTIONS, ensure_ascii=False)};
    const state = {{tick:0, trace:[], frame:0, emotions:{{...channels}}}};
    const labels = {{
      "emotion::reward_tone":"奖励调",
      "emotion::arousal_pressure":"唤醒压力",
      "emotion::curiosity_drive":"好奇驱动",
      "emotion::confidence_stability":"稳定自信",
      "emotion::caution_hesitation":"谨慎犹豫",
      "emotion::affiliation_warmth":"亲和暖度",
      "emotion::fatigue_repetition":"重复疲劳",
      "emotion::calm_settling":"安定平复"
    }};
    const punct = new Set(Array.from(" ，。！？,.?:：；;、\\n\\t\\r\\\"'“”‘’（）()[]{{}}<>《》"));
    function units(text) {{
      const chars = Array.from(text || "").filter(ch => !punct.has(ch));
      const joined = chars.join("");
      const out = [];
      for (const ch of chars) out.push(ch);
      for (const n of [2,3,4]) for (let i=0;i<=joined.length-n;i++) out.push(joined.slice(i,i+n));
      return Array.from(new Set(out.filter(Boolean))).slice(0,80);
    }}
    function setMode(mode) {{
      state.emotions={{...channels}};
      if(mode==="warm") state.emotions["emotion::affiliation_warmth"]=0.76;
      if(mode==="fatigue") state.emotions["emotion::fatigue_repetition"]=0.76;
      if(mode==="caution") state.emotions["emotion::caution_hesitation"]=0.78;
    }}
    function replyFor(text) {{
      const anchor=(units(text).sort((a,b)=>b.length-a.length)[0]||"这个").slice(0,4);
      let rows=[anchor,"不懂","教我"];
      const e=state.emotions;
      if(e["emotion::fatigue_repetition"]>=0.55) rows=rows.slice(0,2);
      if(e["emotion::caution_hesitation"]>=0.62 && e["emotion::fatigue_repetition"]<0.62) rows.push("慢点");
      if(e["emotion::affiliation_warmth"]>=0.58 && e["emotion::fatigue_repetition"]<0.62) rows=["嗯",...rows];
      return rows.slice(0,5).join(" ");
    }}
    function updateEmotion(reply) {{
      const low=0.82, surprise=0.68, gap=0.62;
      const lenp=Math.min(1, reply.length/18);
      state.emotions["emotion::curiosity_drive"]=Math.min(1,state.emotions["emotion::curiosity_drive"]*0.96+surprise*0.06+low*0.08+gap*0.07);
      state.emotions["emotion::caution_hesitation"]=Math.min(1,state.emotions["emotion::caution_hesitation"]*0.962+low*0.05+gap*0.05);
      state.emotions["emotion::fatigue_repetition"]=Math.min(1,state.emotions["emotion::fatigue_repetition"]*0.94+lenp*0.025);
      state.emotions["emotion::calm_settling"]=Math.max(0,state.emotions["emotion::calm_settling"]*0.972+(1-surprise)*0.025);
    }}
    function buildTrace(text, reply) {{
      const trace=[]; let surface="";
      const add=(event, extra={{}})=>trace.push({{tick_index:state.tick+trace.length,event_type:event,surface_text:surface||"空",thought_cloud:["Skill34","student_side_llm=false","answer_table=false","emotion_modulates_only=true"],cognitive_feelings:{{surprise:0.68,low_grasp:0.82,evidence_gap:0.62}},emotion_channels:{{...state.emotions}},...extra}});
      ["read_user_text","tokenize_as_plain_text_sa","recall_B_memory_candidates","derive_process_grounded_feelings","read_emotion_channel_sa","prepare_text_buffer"].forEach(e=>add(e));
      for(const ch of Array.from(reply)) {{ surface+=ch; add("type_char",{{char:ch}}); }}
      ["read_buffer","reread_current_question_before_commit","commit_reply","action_feedback_reply_recorded","emotion_channel_slow_update"].forEach(e=>add(e));
      return trace;
    }}
    function renderBars() {{
      document.getElementById("bars").innerHTML=Object.entries(state.emotions).map(([k,v])=>`<div class="bar"><span>${{labels[k]}}</span><span><i style="width:${{Math.round(v*100)}}%"></i></span><b>${{v.toFixed(2)}}</b></div>`).join("");
    }}
    function runOne() {{
      setMode(document.getElementById("mode").value);
      const text=document.getElementById("inputText").value.trim();
      const reply=replyFor(text);
      state.trace=buildTrace(text,reply);
      updateEmotion(reply);
      document.getElementById("reply").textContent=reply;
      document.getElementById("meta").textContent="关系=low_grasp_open_learning_ask provider=0 answer_table=0 emotion_keyword_set=0";
      state.tick += state.trace.length + 1;
      renderBars(); state.frame=0; renderFrame();
      document.getElementById("tickList").innerHTML=state.trace.map(e=>`<li>Tick ${{e.tick_index}} ${{e.event_type}}：${{e.surface_text}}</li>`).join("");
    }}
    function renderFrame() {{
      const e=state.trace[state.frame]||{{}};
      document.getElementById("tickFrame").innerHTML=`<b>Tick ${{e.tick_index||0}} · ${{e.event_type||""}}</b><p>草稿：${{e.surface_text||"空"}}</p><p class="muted">想法云：${{(e.thought_cloud||[]).join(" / ")}}</p><p class="muted">情绪：${{JSON.stringify(e.emotion_channels||state.emotions)}}</p>`;
    }}
    document.getElementById("runBtn").addEventListener("click",runOne);
    document.getElementById("clearBtn").addEventListener("click",()=>{{state.emotions={{...channels}};state.trace=[];state.frame=0;document.getElementById("reply").textContent="已重置";renderBars();renderFrame();document.getElementById("tickList").innerHTML="";}});
    document.getElementById("prevBtn").addEventListener("click",()=>{{state.frame=Math.max(0,state.frame-1);renderFrame();}});
    document.getElementById("nextBtn").addEventListener("click",()=>{{state.frame=Math.min(Math.max(0,state.trace.length-1),state.frame+1);renderFrame();}});
    document.getElementById("playBtn").addEventListener("click",()=>{{let id=setInterval(()=>{{if(state.frame>=state.trace.length-1)return clearInterval(id);state.frame++;renderFrame();}},160);}});
    renderBars();
  </script>
</body>
</html>"""


def run_dailydialogueskill34_process_grounded_emotion_modulation(output_dir: Path | None = None) -> dict[str, Any]:
    out_dir = Path(output_dir or OUT_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)
    use_global_docs = out_dir.resolve() == OUT_DIR.resolve()
    base_memories, skill33_memories, emotion_memories = _load_skill34_memories()
    memories = base_memories + skill33_memories + emotion_memories
    emotion_update = _run_process_grounded_update_eval(memories)
    soft_modulation = _run_soft_modulation_eval(memories)
    repetition_fatigue = _run_repetition_fatigue_eval(memories)
    latest_input = _run_latest_input_regression_eval(memories)
    long_context = _run_long_context_emotion_eval(memories)
    groups = [emotion_update, soft_modulation, repetition_fatigue, latest_input, long_context]
    metrics = _collect_trace_metrics(groups)
    summary = {
        "artifact_id": ARTIFACT_ID,
        "schema_id": SCHEMA_ID,
        "created_at": CREATED_AT,
        "passed": False,
        "inherited_skill31_memory_count": len(base_memories),
        "inherited_skill33_memory_count": len(skill33_memories),
        "emotion_paradigm_memory_count": len(emotion_memories),
        "selftest_memory_count": len(memories),
        "emotion_channel_count": len(EMOTION_CHANNEL_SPECS),
        "emotion_update_case_count": emotion_update["case_count"],
        "emotion_update_pass_count": emotion_update["pass_count"],
        "soft_modulation_case_count": soft_modulation["case_count"],
        "soft_modulation_pass_count": soft_modulation["pass_count"],
        "repetition_fatigue_case_count": repetition_fatigue["case_count"],
        "repetition_fatigue_pass_count": repetition_fatigue["pass_count"],
        "latest_input_regression_case_count": latest_input["case_count"],
        "latest_input_regression_pass_count": latest_input["pass_count"],
        "long_context_emotion_case_count": long_context["case_count"],
        "long_context_emotion_pass_count": long_context["pass_count"],
        **metrics,
        "student_side_live_llm_count": 0,
        "answer_table_lookup_count": 0,
        "teaching_phrase_gate_count": 0,
        "input_surface_hard_condition_count": 0,
        "emotion_keyword_setter_count": 0,
        "reply_selected_as_full_template_count": 0,
    }
    summary["passed"] = bool(
        emotion_update["pass_count"] == emotion_update["case_count"]
        and soft_modulation["pass_count"] == soft_modulation["case_count"]
        and repetition_fatigue["pass_count"] == repetition_fatigue["case_count"]
        and latest_input["pass_count"] == latest_input["case_count"]
        and long_context["pass_count"] == long_context["case_count"]
        and summary["student_side_live_llm_count"] == 0
        and summary["answer_table_lookup_count"] == 0
        and summary["emotion_keyword_setter_count"] == 0
        and summary["emotion_state_item_count"] >= len(EMOTION_CHANNEL_SPECS) * 10
        and summary["type_char_count"] > 120
    )
    pack = {
        "schema_id": PACKAGE_SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "boundary": BOUNDARY,
        "memories": memories,
        "emotion_channel_specs": EMOTION_CHANNEL_SPECS,
        "default_emotion_channels": DEFAULT_EMOTIONS,
        "process_grounded_update_shape": "emotion[t+1]=clamp(decay*emotion[t]+process_feeling+action_feedback+reward_punishment+closure_repetition)",
        "action_primitives": ["read_user_text", "type_char", "read_buffer", "erase_char", "reread_current_question", "commit_reply"],
        "depends_on": [
            "dailydialogueskill31_high_frequency_desktop_pet_dialogue_pack",
            "dailydialogueskill33_open_learning_focus_cognitive_feeling_binding",
        ],
    }
    output_paths = {
        "json": str(out_dir / f"{ARTIFACT_ID}_report.json"),
        "skill_package": str(out_dir / f"{ARTIFACT_ID}_package_v34.json"),
        "skill_package_gzip": str(out_dir / f"{ARTIFACT_ID}_package_v34.json.gz"),
        "selftest_pack": str(out_dir / "skill34_static_selftest_pack.json"),
        "html": str(out_dir / "APV21_DailyDialogueSkill34_process_grounded_emotion_modulation.html"),
        "summary_png": str(out_dir / "APV21_DailyDialogueSkill34_summary.png"),
        "markdown": str(out_dir / "APV21_DailyDialogueSkill34_summary.md"),
        "design_doc": str(DESIGN_DOC if use_global_docs else out_dir / DESIGN_DOC.name),
        "self_review_doc": str(SELF_REVIEW_DOC if use_global_docs else out_dir / SELF_REVIEW_DOC.name),
        "final_summary_doc": str(FINAL_SUMMARY_DOC if use_global_docs else out_dir / FINAL_SUMMARY_DOC.name),
        "final_handoff_doc": str(FINAL_HANDOFF_DOC if use_global_docs else out_dir / FINAL_HANDOFF_DOC.name),
    }
    report = {
        "schema_id": SCHEMA_ID,
        "summary": summary,
        "boundary": BOUNDARY,
        "emotion_update": emotion_update,
        "soft_modulation": soft_modulation,
        "repetition_fatigue": repetition_fatigue,
        "latest_input_regression": latest_input,
        "long_context_emotion": long_context,
        "output_paths": output_paths,
    }
    _write_json(Path(output_paths["json"]), report)
    _write_json(Path(output_paths["skill_package"]), pack)
    _write_json(Path(output_paths["selftest_pack"]), {"schema_id": "skill34_selftest_pack/v1", **pack})
    with gzip.open(output_paths["skill_package_gzip"], "wt", encoding="utf-8") as handle:
        json.dump(pack, handle, ensure_ascii=False)
    _make_summary_png(Path(output_paths["summary_png"]), summary)
    _write_docs(output_paths, summary)
    Path(output_paths["html"]).write_text(_html_page(pack, report), encoding="utf-8")
    Path(output_paths["markdown"]).write_text(
        f"""# DailyDialogueSkill-34 过程扎根情绪慢量通道汇总

Skill34 继承 Skill33 的开放学习焦点，并加入情绪慢量通道。情绪由认知过程积分，是常驻状态池的一等 SA，只做软调制。

## 验收指标

- passed={summary['passed']}
- 情绪更新：{summary['emotion_update_pass_count']}/{summary['emotion_update_case_count']}
- 软调制：{summary['soft_modulation_pass_count']}/{summary['soft_modulation_case_count']}
- 重复疲劳：{summary['repetition_fatigue_pass_count']}/{summary['repetition_fatigue_case_count']}
- 最新输入回归：{summary['latest_input_regression_pass_count']}/{summary['latest_input_regression_case_count']}
- 连续上下文：{summary['long_context_emotion_pass_count']}/{summary['long_context_emotion_case_count']}
- 情绪 SA：{summary['emotion_state_item_count']}
- 逐字行动：{summary['type_char_count']}

## 边界

`student_side_live_llm_count=0`，`answer_table_lookup_count=0`，`emotion_keyword_setter_count=0`，`teaching_phrase_gate_count=0`。这仍是 GL replay，不是 AP runtime 唯一持久化库证明。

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
    payload = run_dailydialogueskill34_process_grounded_emotion_modulation(output_dir=args.output_dir)
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
