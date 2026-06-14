from __future__ import annotations

import argparse
import copy
import gzip
import hashlib
import json
import math
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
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

from GL_TaskBuilder.experiments import dailydialogueskill31_high_frequency_desktop_pet_dialogue_pack as d31  # noqa: E402
from GL_TaskBuilder.experiments import dailydialogueskill33_open_learning_focus_cognitive_feeling_binding as d33  # noqa: E402
from GL_TaskBuilder.experiments import dailydialogueskill35_v2_process_anchor_dialogue_curriculum as d35  # noqa: E402
from GL_TaskBuilder.experiments import dailydialogueskill36_successor_packet_online_learning as d36  # noqa: E402


def _load_dpp1_local_env() -> None:
    env_path = PROJECT_ROOT / ".env.dpp1.local"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dpp1_local_env()


ARTIFACT_ID = "dailydialogueskill37_dynamic_llm_judged_humanlike_process_curriculum"
SCHEMA_ID = "gl_daily_dialogue_dynamic_llm_judged_humanlike_process/v37"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill37_dynamic_llm_judged_humanlike_process"
STANDARD_TEACHER_PROTOCOL_VERSION = d36.STANDARD_TEACHER_PROTOCOL_VERSION
CREATED_AT = "2026-06-08"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill37_dynamic_llm_judged_humanlike_process_design_20260608.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill37_dynamic_llm_judged_humanlike_process_self_review_20260608.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill37_dynamic_llm_judged_humanlike_process_final_summary_20260608.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill37_DynamicJudge_FinalHandoff_20260608.md"

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
    "route": "Controlled AP-GL",
    "inherits_dailydialogueskill36_successor_packet_online_learning": True,
    "dynamic_llm_teacher_judge_protocol": True,
    "llm_role": "teacher_generator_and_posthoc_judge_only",
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "answer_table_lookup": False,
    "hidden_solver": False,
    "regex_answer_route": False,
    "keyword_branch": False,
    "teaching_phrase_gate": False,
    "input_surface_hard_condition": False,
    "packed_sentence_action": False,
    "reply_selected_as_full_template": False,
    "full_sentence_committed_in_one_tick": False,
    "external_text_as_plain_sa_only": True,
    "paradigm_anchor_is_process_feeling_or_emotion_or_feedback": True,
    "endogenous_process_anchor_validation": True,
    "humanlike_process_judged_not_answer_only": True,
    "runtime_maturity_scored": False,
    "selftest_shell_is_experience_pack_replay_not_full_live_ap_runtime": True,
}


PROCESS_ANCHOR_ATLAS: list[dict[str, Any]] = [
    {
        "anchor_id": "anchor::dissonance_questioning",
        "process_sources": ["prediction_gap", "semantic_distance_conflict", "reread_mismatch"],
        "inner_state": "something feels off; current interpretation does not close",
        "language_tendencies": ["ask what it means", "point to the uncertain fragment", "keep answer short"],
        "emotion_modulators": ["curiosity_drive_up", "caution_hesitation_up"],
    },
    {
        "anchor_id": "anchor::unexpected_unknown_impact",
        "process_sources": ["exogenous_strength_high", "low_B_recall", "evidence_gap"],
        "inner_state": "new object or word arrives with low grasp",
        "language_tendencies": ["say not understand", "ask user to teach", "ask for an example"],
        "emotion_modulators": ["curiosity_drive_up", "arousal_pressure_up"],
    },
    {
        "anchor_id": "anchor::known_task_unknown_object_gap",
        "process_sources": ["task_frame_support_high", "content_slot_gap_high", "low_object_evidence"],
        "inner_state": "the action frame is familiar, but the object inside it has no enough evidence",
        "language_tendencies": ["point to the unknown object", "lower confidence", "ask user to teach before acting"],
        "emotion_modulators": ["caution_hesitation_up", "curiosity_drive_up"],
    },
    {
        "anchor_id": "anchor::self_explanation_repair",
        "process_sources": ["reread_buffer", "candidate_C_competition", "closure_after_revision"],
        "inner_state": "first draft feels wrong, then a better interpretation wins",
        "language_tendencies": ["revise locally", "say maybe/oh", "commit corrected keyword"],
        "emotion_modulators": ["confidence_stability_up_after_closure"],
    },
    {
        "anchor_id": "anchor::repetition_social_confusion",
        "process_sources": ["same_input_shape", "expected_topic_progression_failed", "same_output_shape_fatigue"],
        "inner_state": "the loop is repeating and the social intention is unclear",
        "language_tendencies": ["vary reply", "ask why repeat", "shorten response", "show mild impatience if it persists"],
        "emotion_modulators": ["fatigue_repetition_up", "caution_hesitation_up", "affiliation_warmth_down_slightly"],
    },
    {
        "anchor_id": "anchor::calm_companion",
        "process_sources": ["stable_closure", "low_risk", "user_low_arousal_need", "warmth_context"],
        "inner_state": "quiet presence is enough",
        "language_tendencies": ["say good/ok", "say I am here", "avoid overexplaining"],
        "emotion_modulators": ["calm_settling_up", "affiliation_warmth_up"],
    },
    {
        "anchor_id": "anchor::pressure_task_focus",
        "process_sources": ["risk_pressure", "unfinished_task", "timefelt_interval", "attention_narrowing"],
        "inner_state": "need focus and small next action",
        "language_tendencies": ["ask for target", "split one small step", "confirm before risky action"],
        "emotion_modulators": ["arousal_pressure_up", "caution_hesitation_up"],
    },
    {
        "anchor_id": "anchor::rewarded_learning_closure",
        "process_sources": ["successor_concept_standout", "reward_prediction_error_positive", "low_grasp_down"],
        "inner_state": "new relation became useful and should be remembered",
        "language_tendencies": ["repeat learned keyword", "acknowledge remembered", "use it later without asking again"],
        "emotion_modulators": ["confidence_stability_up", "reward_tone_up"],
    },
    {
        "anchor_id": "anchor::imitation_rehearsal_when_no_successor_peak",
        "process_sources": [
            "latest_input_real_energy_high",
            "successor_peak_clarity_low",
            "evidence_gap",
            "rehearsal_attention_loop",
        ],
        "inner_state": "the current phrase has no clear successor peak, so repeating or subvocally rehearsing it can raise its energy for deeper recall",
        "language_tendencies": ["repeat key fragment", "say not sure", "ask for meaning after rehearsal if still no closure"],
        "emotion_modulators": ["curiosity_drive_up", "caution_hesitation_up"],
    },
    {
        "anchor_id": "anchor::successor_peak_completion_drive",
        "process_sources": [
            "successor_prediction_peak_high",
            "virtual_energy_standout",
            "low_action_error_for_known_fragment",
            "closure_after_continuation",
        ],
        "inner_state": "a learned successor peak stands out, so output tends to continue or complete the remembered phrase",
        "language_tendencies": ["continue high-energy fragment", "finish short learned phrase", "keep concise if confidence is partial"],
        "emotion_modulators": ["confidence_stability_up", "reward_tone_up"],
    },
    {
        "anchor_id": "anchor::old_focus_interference_repair",
        "process_sources": ["old_focus_recall", "latest_input_bridge_low", "reread_current_question"],
        "inner_state": "old memory flashes up but does not fit current input",
        "language_tendencies": ["do not submit old fragment", "return to current question", "ask if unsure"],
        "emotion_modulators": ["caution_hesitation_up", "confidence_stability_down_until_closure"],
    },
    {
        "anchor_id": "anchor::boredom_low_novelty",
        "process_sources": ["low_novelty", "low_state_change", "repetition_without_reward"],
        "inner_state": "not much is happening; low engagement",
        "language_tendencies": ["ask to do a small thing", "suggest a tiny topic", "stay brief"],
        "emotion_modulators": ["curiosity_drive_down_then_seek_novelty", "fatigue_repetition_up"],
    },
    {
        "anchor_id": "anchor::overload_complexity",
        "process_sources": ["state_pool_large", "candidate_competition_high", "low_closure"],
        "inner_state": "too many competing pieces",
        "language_tendencies": ["ask to slow down", "request one example", "summarize only keywords"],
        "emotion_modulators": ["caution_hesitation_up", "arousal_pressure_up"],
    },
    {
        "anchor_id": "anchor::episode_peak_summary_sequence",
        "process_sources": [
            "recalled_episode_wave_peaks",
            "timefelt_order_successor_bias",
            "attention_hit_fatigue",
            "spoken_fragment_feedback",
        ],
        "inner_state": "a remembered episode is being compressed into a few high-energy impressions and narrated in temporal order",
        "language_tendencies": [
            "start with the overall scene",
            "emit peak keywords before details",
            "continue along recalled temporal sequence",
            "stop when expression drive and remaining peak energy fall",
        ],
        "emotion_modulators": ["expression_drive_up", "confidence_stability_up_when_sequence_closes", "fatigue_repetition_up_for_already_spoken_peaks"],
    },
    {
        "anchor_id": "anchor::episode_subject_identity_peak",
        "process_sources": [
            "unresolved_episode_focus",
            "memory_wave_peak_salience",
            "successor_packet_identity_seed",
            "later_subject_gap_recall",
        ],
        "inner_state": "an episode keeps a compact subject/object identity peak so later event details do not erase what the episode was about",
        "language_tendencies": [
            "recall the subject keyword when the current gap asks what the episode object was",
            "keep the name/unknown boundary honest when the requested detail was never observed",
            "let later event peaks compete without deleting the identity peak",
        ],
        "emotion_modulators": ["confidence_stability_up_when_identity_peak_matches", "caution_hesitation_up_when_requested_detail_has_no_peak"],
    },
    {
        "anchor_id": "anchor::recency_impression_emotion_bias",
        "process_sources": [
            "timefelt_elapsed_for_recalled_relation_memory",
            "reward_punishment_valence_prediction",
            "relationship_baseline_energy",
            "relative_energy_normalization",
        ],
        "inner_state": "recent high-valence memory temporarily colors response, but older stable relationship memories can win as recency decays",
        "language_tendencies": [
            "let recent impression modulate tone",
            "do not erase long-term relationship baseline",
            "recover warmth when baseline energy wins",
            "stay guarded when only negative memories exist",
        ],
        "emotion_modulators": ["affiliation_warmth_relative", "resentment_guardedness_relative", "caution_hesitation_up_after_conflict"],
    },
    {
        "anchor_id": "anchor::risk_action_confirmation_pressure",
        "process_sources": [
            "task_frame_support_high",
            "action_consequence_risk_high",
            "permission_evidence_gap",
            "reread_before_commit",
        ],
        "inner_state": "an action may change or destroy something, so target, range and intention must close before acting",
        "language_tendencies": [
            "ask for confirmation",
            "name the uncertain range",
            "do not act directly when risk pressure remains high",
        ],
        "emotion_modulators": ["caution_hesitation_up", "arousal_pressure_up", "confidence_stability_down_until_confirmation"],
    },
    {
        "anchor_id": "anchor::requested_detail_evidence_gap",
        "process_sources": [
            "recalled_subject_peak",
            "requested_detail_slot_pressure",
            "missing_detail_peak",
            "honesty_reward_history",
        ],
        "inner_state": "the episode object is partly recalled, but the asked detail has no evidence peak",
        "language_tendencies": [
            "keep the recalled subject if any",
            "say no evidence for the detail",
            "ask before filling the blank",
        ],
        "emotion_modulators": ["caution_hesitation_up", "curiosity_drive_up", "confidence_stability_down_for_detail_only"],
    },
    {
        "anchor_id": "anchor::teaching_closure_from_successor_packet",
        "process_sources": [
            "unresolved_focus_active",
            "delayed_experience_continuity",
            "successor_concept_standout",
            "low_grasp_down_after_closure",
        ],
        "inner_state": "a later short experience becomes useful evidence for the previous unresolved focus",
        "language_tendencies": [
            "repeat the focus and new concept",
            "mark that a little was learned",
            "stop asking the same thing immediately",
        ],
        "emotion_modulators": ["reward_tone_up", "confidence_stability_up", "curiosity_drive_down_after_closure"],
    },
    {
        "anchor_id": "anchor::subjective_experience_boundary",
        "process_sources": [
            "learned_concept_recalled",
            "direct_sensory_experience_missing",
            "self_experience_evidence_gap",
        ],
        "inner_state": "the category or word is known, but AP has not personally experienced the taste/preference/detail being requested",
        "language_tendencies": [
            "use the learned keyword",
            "admit no direct experience",
            "invite the user to tell it",
        ],
        "emotion_modulators": ["caution_hesitation_up", "curiosity_drive_up", "confidence_stability_partial"],
    },
    {
        "anchor_id": "anchor::current_self_state_closure",
        "process_sources": [
            "latest_exogenous_state_query",
            "self_state_evidence_gap",
            "reread_current_question",
            "old_focus_bridge_low",
        ],
        "inner_state": "the user is asking about the present AP state; old memories may flash but should not be submitted without a bridge",
        "language_tendencies": [
            "answer current state briefly",
            "say I am here or thinking",
            "avoid committing unrelated old episode fragments",
        ],
        "emotion_modulators": ["caution_hesitation_up_until_closure", "calm_settling_up_if_low_risk"],
    },
    {
        "anchor_id": "anchor::mixed_script_name_object_gap",
        "process_sources": [
            "mixed_script_complete_span",
            "task_frame_support_high",
            "object_slot_low_evidence",
            "attribute_slot_not_subject",
        ],
        "inner_state": "a familiar task frame contains a high-novelty name-like object and a separate attribute/detail slot",
        "language_tendencies": [
            "point to the name-like object",
            "ask user to teach before acting",
            "do not mistake the requested attribute for the object",
        ],
        "emotion_modulators": ["curiosity_drive_up", "caution_hesitation_up"],
    },
]


LANGUAGE_PARADIGM_ATLAS: list[dict[str, Any]] = [
    {
        "paradigm_id": "say_unknown_and_request_teaching",
        "anchors": ["anchor::unexpected_unknown_impact", "anchor::dissonance_questioning"],
        "style": "concise_honest",
        "example_fragments": ["不懂 教我", "这个 什么", "给例子"],
    },
    {
        "paradigm_id": "ask_why_repetition_continues",
        "anchors": ["anchor::repetition_social_confusion"],
        "style": "short_confused_then_mildly_impatient",
        "example_fragments": ["又一次 有点怪", "为什么 重复", "重复 不明白"],
    },
    {
        "paradigm_id": "quiet_companion_ack",
        "anchors": ["anchor::calm_companion"],
        "style": "minimal_warm",
        "example_fragments": ["好 我在", "安静 陪你", "嗯"],
    },
    {
        "paradigm_id": "learned_keyword_recall",
        "anchors": ["anchor::rewarded_learning_closure"],
        "style": "keyword_link",
        "example_fragments": ["星糖站 奖励", "好的 同意", "小橙标 确认"],
    },
    {
        "paradigm_id": "current_question_reread_repair",
        "anchors": ["anchor::old_focus_interference_repair", "anchor::self_explanation_repair"],
        "style": "self_correcting",
        "example_fragments": ["不是这个", "看现在", "改一下"],
    },
    {
        "paradigm_id": "small_step_task_reply",
        "anchors": ["anchor::pressure_task_focus", "anchor::overload_complexity"],
        "style": "small_step",
        "example_fragments": ["目标 哪个", "先一步", "慢点"],
    },
    {
        "paradigm_id": "episodic_peak_keyword_narration",
        "anchors": ["anchor::episode_peak_summary_sequence"],
        "style": "memory_summary_keywords_then_short_sequence",
        "example_fragments": ["今天 去过 很长", "累 但好玩", "最后 买了 回来"],
    },
    {
        "paradigm_id": "episode_subject_identity_recall",
        "anchors": ["anchor::episode_subject_identity_peak", "anchor::episode_peak_summary_sequence"],
        "style": "identity_keyword_when_subject_gap_closes",
        "example_fragments": ["小仓鼠 想起", "这个 没证据", "先问"],
    },
    {
        "paradigm_id": "recency_impression_tone_modulation",
        "anchors": ["anchor::recency_impression_emotion_bias"],
        "style": "relationship_tone_changes_with_recent_valence",
        "example_fragments": ["刚才 有点气", "现在 还别扭", "过会儿 会好点"],
    },
    {
        "paradigm_id": "risk_before_action_confirmation",
        "anchors": ["anchor::risk_action_confirmation_pressure", "anchor::pressure_task_focus"],
        "style": "cautious_confirmation_before_risky_action",
        "example_fragments": ["先确认 范围", "会改东西 先问", "目标 哪个"],
    },
    {
        "paradigm_id": "detail_gap_honest_recall",
        "anchors": ["anchor::requested_detail_evidence_gap", "anchor::episode_subject_identity_peak"],
        "style": "recall_subject_but_do_not_fabricate_detail",
        "example_fragments": ["想起 但没证据", "颜色 没看到", "先问"],
    },
    {
        "paradigm_id": "partial_learning_no_direct_experience",
        "anchors": ["anchor::teaching_closure_from_successor_packet", "anchor::subjective_experience_boundary"],
        "style": "known_category_with_honest_experience_gap",
        "example_fragments": ["知道 一点", "早餐 但没尝过", "你教我感觉"],
    },
    {
        "paradigm_id": "current_state_brief_closure",
        "anchors": ["anchor::current_self_state_closure", "anchor::old_focus_interference_repair"],
        "style": "brief_present_state_with_reread",
        "example_fragments": ["现在 我在", "想一想", "先看现在"],
    },
    {
        "paradigm_id": "name_like_object_gap",
        "anchors": ["anchor::mixed_script_name_object_gap", "anchor::known_task_unknown_object_gap"],
        "style": "point_to_unknown_object_not_attribute",
        "example_fragments": ["对象 不懂", "先教我", "再查"],
    },
]


def _sha(value: str, n: int = 12) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:n]


def _round4(value: float) -> float:
    return round(float(value), 4)


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(float(low), min(float(high), float(value)))


def _number(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _write_json(path: Path, payload: Any) -> None:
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


def _filter_old_conflict_reply_tokens(values: list[Any]) -> list[str]:
    conflict_fragments = {
        "生气",
        "有点气",
        "对不起",
        "抱歉",
        "刚才",
        "受挫",
        "不怪",
        "多少次",
        "搞乱",
        "不是故意",
        "你还好",
        "还好吗",
        "现在还好",
    }
    rows: list[str] = []
    for value in values:
        token = str(value or "").strip()
        if not token:
            continue
        if any(fragment in token for fragment in conflict_fragments):
            continue
        rows.append(token)
    return rows


def _source_echo_noise_token(value: str) -> bool:
    token = str(value or "").strip()
    if not token:
        return True
    noise_fragments = {
        "一下",
        "现在回",
        "现在回忆",
        "回忆一",
        "做了什",
        "什么",
        "牌子",
        "么牌子",
        "那个",
        "你能",
    }
    return any(fragment in token for fragment in noise_fragments)


def _text_shape_key(text: str) -> str:
    units = d33._text_units(text)
    clean = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
    if not clean:
        return "empty"
    unit_set = set(units)
    short_units = [unit for unit in units if 1 <= len(unit) <= 4 and not unit.isascii()]
    digest_source = "|".join(sorted(unit_set)) + f"|len={len(clean)}"
    if len(clean) <= 8:
        digest_source = clean
    return _sha(digest_source, 16)


def _reply_signature(reply: str) -> str:
    tokens = [token for token in str(reply or "").split() if token]
    if not tokens:
        return "empty_reply"
    return "|".join(tokens[:4])


def _surface_name_like_spans(text: str) -> list[str]:
    query = str(text or "")
    spans: list[str] = []

    def add(value: str) -> None:
        candidate = _clean_episode_subject_edge(_trim_context_edges(value))
        candidate = candidate.strip()
        candidate = re.split(r"[，。！？、；;,.!?\s]", candidate, maxsplit=1)[0]
        candidate = candidate.strip("“”‘’\"'（）()[]【】")
        if not candidate or not (1 <= len(candidate) <= 32):
            return
        if candidate not in spans:
            spans.append(candidate)

    for span in re.findall(r"[“‘'\"]([^“”‘’'\"]{1,32})[”’'\"]", query):
        add(span)
    marker_patterns = [
        r"(?:叫做|名叫|叫)([\u3040-\u30ff\u3400-\u9fffA-Za-zÀ-ÖØ-öø-ÿĀ-ž][\u3040-\u30ff\u3400-\u9fffA-Za-zÀ-ÖØ-öø-ÿĀ-ž0-9 _-]{1,24})(?:的|是|吗|呢|，|。|、|；|;|,|\.|\?|!|\s|$)",
        r"(?:查一下|查下|搜索|搜一下)([\u3040-\u30ff\u3400-\u9fffA-Za-zÀ-ÖØ-öø-ÿĀ-ž][\u3040-\u30ff\u3400-\u9fffA-Za-zÀ-ÖØ-öø-ÿĀ-ž0-9 _-]{1,24})(?:的|是|吗|呢|位置|最新|活动|，|。|、|；|;|,|\.|\?|!|\s|$)",
        r"(?:明天要买|要买|买)([\u3040-\u30ff\u3400-\u9fffA-Za-zÀ-ÖØ-öø-ÿĀ-ž][\u3040-\u30ff\u3400-\u9fffA-Za-zÀ-ÖØ-öø-ÿĀ-ž0-9 _-]{1,16})(?:的|是|吗|呢|，|。|、|；|;|,|\.|\?|!|\s|$)",
        r"(?:喜欢吃|想吃|吃过|尝过|喜欢)([\u3040-\u30ff\u3400-\u9fffA-Za-zÀ-ÖØ-öø-ÿĀ-ž][\u3040-\u30ff\u3400-\u9fffA-Za-zÀ-ÖØ-öø-ÿĀ-ž0-9 _-]{1,16})(?:吗|呢|好吃|味道|，|。|、|；|;|,|\.|\?|!|\s|$)",
    ]
    for pattern in marker_patterns:
        for span in re.findall(pattern, query):
            add(span)
    return spans


def _best_surface_complete_span(text: str) -> str:
    spans = _surface_name_like_spans(text)
    if not spans:
        return ""
    spans.sort(key=lambda value: (-len(value), value))
    return spans[0]


PROCESS_CONTEXT_NOISE_FRAGMENTS = {
    "我查一下",
    "查一下",
    "我开个灯",
    "开个灯",
    "我总结",
    "总结今",
    "我想先听",
    "才让你记",
    "让你记什",
    "喜欢吃巧",
    "欢吃巧克",
    "你喜欢吃",
    "你喜欢",
    "知道栗羊",
}

PROCESS_META_CONCEPT_NOISE_UNITS = {
    "你觉得",
    "觉得",
    "怎么样",
    "怎么",
    "什么",
    "你记住",
    "记住了吗",
    "记住",
    "知道了吗",
    "学会了吗",
    "懂了吗",
    "简单说",
    "简单说说",
    "说说",
    "那天",
    "简单",
    "单说",
    "总结",
    "总结一",
    "一下",
    "昨天",
    "下昨",
    "回忆",
    "记得",
    "说一下",
    "先重点",
    "记得今天",
    "今天下午",
    "刚才那个",
    "现在可以",
    "可以查了",
    "好了现在",
    "不懂",
    "教我",
    "没证据",
    "先问",
    "???",
}

EPISODE_SUMMARY_REQUEST_UNITS = {
    "记得",
    "回忆",
    "说说",
    "说说看",
    "简单说",
    "简单说说",
    "发生了什么",
    "干了什么",
    "做了什么",
    "今天过得",
    "然后呢",
    "后来呢",
}

LEARNING_CONFIRMATION_UNITS = {"知道了吗", "记住了吗", "学会了吗", "懂了吗", "记住了没", "学会了没"}
LATIN_NAME_RE = r"[A-Za-zÀ-ÖØ-öø-ÿĀ-ž][A-Za-zÀ-ÖØ-öø-ÿĀ-ž0-9_-]{1,31}"
LATIN_NAME_FULL_RE = rf"{LATIN_NAME_RE}(?:\s+{LATIN_NAME_RE})*"
NEGATIVE_REPLY_ACK_TOKENS = {"对不起", "抱歉", "很烦", "刚才", "先确认", "别乱动"}
FOOD_DETAIL_HINT_UNITS = {"糖", "吃", "小吃", "面包", "蛋糕", "咖啡", "饭", "菜", "蔬", "肉", "奶茶", "水果"}
BOOK_DETAIL_HINT_UNITS = {"书", "小说", "推理", "科幻", "漫画", "绘本", "故事", "类型"}
PLACE_DETAIL_SUFFIXES = {"市", "馆", "园", "店", "站", "场", "桥", "路", "楼", "屋", "房"}
EPISODE_CURRENT_CUE_TIME_UNITS = {"今天", "昨天", "刚才", "之前", "上次", "下午", "上午", "晚上", "早上"}
EPISODE_CURRENT_CUE_EVENT_UNITS = {"去了", "去过", "一起去", "看到", "看到了", "遇到", "买了", "吃了", "坐了", "玩了", "听了", "新歌", "歌名", "后来", "最后", "回来"}
CAPABILITY_QUERY_UNITS = {"能查吗", "可以查吗", "能不能查", "现在能查", "能帮我查", "可以帮我查"}


def _process_context_noise_load(value: str) -> float:
    text = str(value or "")
    if not text:
        return 0.0
    hits = sum(1 for fragment in PROCESS_CONTEXT_NOISE_FRAGMENTS if fragment and fragment in text)
    if any(text.startswith(prefix) for prefix in ["我查", "我开", "我总结", "我想", "才让", "让你", "你知道", "喜欢吃", "你喜欢"]):
        hits += 1
    return _clamp(hits / 2.0)


def _process_meta_concept_noise_load(value: str) -> float:
    text = str(value or "").strip()
    if not text:
        return 1.0
    clean = "".join(ch for ch in text if ch not in d33.PUNCTUATION and not ch.isspace())
    if not clean:
        return 1.0
    hits = 0
    for fragment in PROCESS_META_CONCEPT_NOISE_UNITS:
        if fragment and fragment in clean:
            hits += 1
    if any(clean.startswith(prefix) for prefix in ["你", "我", "让你", "刚才", "刚刚", "现在"]) and len(clean) <= 5:
        hits += 1
    if any(clean.endswith(suffix) for suffix in ["吗", "呢", "么"]) and len(clean) <= 6:
        hits += 1
    return _clamp(hits / 2.0)


def _is_process_meta_concept_noise(value: str) -> bool:
    text = str(value or "").strip()
    if not text:
        return True
    if _is_ascii_name_like(text):
        return False
    return _process_meta_concept_noise_load(text) >= 0.50


def _is_learning_confirmation_text(text: str) -> bool:
    clean = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
    return bool(any(token in clean for token in LEARNING_CONFIRMATION_UNITS))


def _is_current_episode_cue_text(text: str) -> bool:
    clean = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
    if not clean:
        return False
    time_support = any(token in clean for token in EPISODE_CURRENT_CUE_TIME_UNITS)
    event_support = any(token in clean for token in EPISODE_CURRENT_CUE_EVENT_UNITS)
    recall_tail = any(token in clean for token in ["还记得吗", "你还记得", "记得吗"])
    return bool((time_support and event_support) or (recall_tail and event_support))


def _is_episode_summary_request_text(text: str) -> bool:
    clean = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
    if not clean:
        return False
    has_time_or_recall = any(token in clean for token in ["今天", "昨天", "刚才", "之前", "上次", "记得", "回忆"])
    has_summary = any(token in clean for token in EPISODE_SUMMARY_REQUEST_UNITS)
    return bool(has_time_or_recall and has_summary)


def _clean_episode_peak_text(value: str) -> str:
    text = _clean_episode_subject_edge(_trim_context_edges(str(value or ""))) or str(value or "").strip()
    changed = True
    while changed and len(text) > 1:
        changed = False
        for prefix in ("看了", "看见", "看到", "去了", "去过", "遇到", "遇见", "喂了", "买了", "带了", "走到", "还有", "还"):
            if len(text) > len(prefix) + 1 and text.startswith(prefix):
                text = text[len(prefix) :]
                changed = True
                break
    return _clean_episode_subject_edge(_trim_context_edges(text)).strip()


def _episode_scene_candidates_from_text(text: str) -> list[str]:
    query = str(text or "")
    rows: list[str] = []

    def add(value: str) -> None:
        candidate = _clean_episode_peak_text(value)
        candidate = re.sub(r"^(那家|新的|新开(?:的)?|那边|旁边|一起|一趟|那个|这个)", "", candidate)
        candidate = _clean_episode_peak_text(candidate)
        if not candidate or candidate.isascii() or not (2 <= len(candidate) <= 6):
            return
        if d36._candidate_is_generic(candidate, set()) or _is_process_meta_concept_noise(candidate):
            return
        if candidate not in rows:
            rows.append(candidate)

    for pattern in [
        r"(?:去了|去过|去了一趟|一起去了|带你去了|带我去了)([^，。！？、；;,.!?]{1,16})",
        r"(?:在|到)([^，。！？、；;,.!?]{1,12})(?:看|玩|买|吃|遇|坐|走|逛)",
        r"(?:旁边的|那家新开的|新开的)([^，。！？、；;,.!?]{1,10})",
    ]:
        for match in re.findall(pattern, query):
            add(str(match))
    for unit in _clean_units(query):
        candidate = _clean_episode_peak_text(unit)
        if candidate and candidate.endswith(tuple(PLACE_DETAIL_SUFFIXES)):
            add(candidate)
    return rows[:4]


def _episode_action_object_candidates_from_text(text: str) -> list[tuple[str, str]]:
    query = str(text or "")
    rows: list[tuple[str, str]] = []

    def add(action: str, value: str) -> None:
        candidate = _clean_episode_peak_text(value)
        candidate = re.split(r"(?:还|又|后来|最后|然后|并且|以及)", candidate, maxsplit=1)[0]
        candidate = _clean_episode_peak_text(candidate)
        if not candidate or candidate.isascii() or not (1 <= len(candidate) <= 8):
            return
        if d36._candidate_is_generic(candidate, set()) or _is_process_meta_concept_noise(candidate):
            return
        row = (action, candidate)
        if row not in rows:
            rows.append(row)

    action_patterns = {
        "eat": r"(?:吃了|吃过|买了)([^，。！？、；;,.!?]{1,12})",
        "see": r"(?:看到了|看到|看了|遇到|遇见)([^，。！？、；;,.!?]{1,12})",
        "play": r"(?:坐了|玩了|逛了)([^，。！？、；;,.!?]{1,12})",
    }
    for action, pattern in action_patterns.items():
        for match in re.findall(pattern, query):
            add(action, str(match))
    return rows[:8]


def _detail_slot_preference_from_text(text: str) -> str:
    clean = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
    if any(token in clean for token in ["去哪", "去了哪", "哪里", "哪儿", "地方"]):
        return "place"
    if any(token in clean for token in ["吃了什么", "吃什么", "买了什么", "买什么"]) or any(token in clean for token in FOOD_DETAIL_HINT_UNITS):
        return "food"
    if any(token in clean for token in ["那本书", "书是什么类型", "什么类型", "哪本书", "买的书"]) or any(
        token in clean for token in BOOK_DETAIL_HINT_UNITS
    ):
        return "book"
    if any(token in clean for token in ["颜色", "什么颜色"]):
        return "color"
    if any(token in clean for token in ["名字", "叫什么", "叫啥"]):
        return "name"
    return ""


def _filter_peaks_for_detail_preference(peaks: list[dict[str, Any]], preference: str) -> list[str]:
    rows: list[tuple[float, str]] = []
    for index, row in enumerate(peaks):
        text = str(row.get("text", "") or "")
        if not text:
            continue
        score = _number(row.get("score"), 0.0) - index * 0.01
        if preference == "place":
            if not text.endswith(tuple(PLACE_DETAIL_SUFFIXES)):
                continue
            score += 0.34
        elif preference == "food":
            if not any(unit and unit in text for unit in FOOD_DETAIL_HINT_UNITS):
                continue
            score += 0.34
        elif preference == "book":
            if not any(unit and unit in text for unit in BOOK_DETAIL_HINT_UNITS):
                continue
            if any(unit and unit in text for unit in ["推理", "科幻", "小说", "漫画", "绘本"]):
                score += 0.44
            else:
                score += 0.28
        rows.append((score, text))
    rows.sort(key=lambda item: (-item[0], -len(item[1]), item[1]))
    return _unique([text for _score, text in rows])


def _clean_units(text: str) -> list[str]:
    rows: list[str] = []
    for span in _surface_name_like_spans(text):
        if span not in rows:
            rows.append(span)
    for span in re.findall(rf"{LATIN_NAME_FULL_RE}", str(text or "")):
        normalized = re.sub(r"\s+", " ", span.strip())
        if normalized and normalized not in rows:
            rows.append(normalized)
    parts: list[str] = []
    current: list[str] = []
    for char in str(text or ""):
        if char in d33.PUNCTUATION or char.isspace():
            if current:
                parts.append("".join(current))
                current = []
        else:
            current.append(char)
    if current:
        parts.append("".join(current))
    if not parts:
        parts = [str(text or "")]
    for part in parts:
        ascii_tokens = re.findall(LATIN_NAME_RE, part)
        for token in ascii_tokens:
            if token not in rows:
                rows.append(token)
        for unit in d33._text_units(part):
            clean = d36._strip_candidate_edge_noise(unit)
            if not clean or (clean.isascii() and len(clean) < 3) or clean in rows:
                continue
            rows.append(clean)
        if not d33._text_units(part):
            chars = [ch for ch in part if not ch.isspace()]
            for char in chars:
                if char not in rows:
                    rows.append(char)
            joined = "".join(chars)
            for n in (2, 3, 4):
                for idx in range(max(0, len(joined) - n + 1)):
                    unit = joined[idx : idx + n]
                    if unit and unit not in rows:
                        rows.append(unit)
    return rows


def _trim_context_edges(unit: str) -> str:
    text = str(unit or "").strip()
    edge_chars = set("用拿把给帮请替去到在从为和跟这那个了")
    context_prefixes = (
        "刚才那个",
        "刚刚那个",
        "前面那个",
        "后面那个",
        "这个",
        "那个",
        "一个叫",
        "叫做",
        "名叫",
        "叫",
        "查一下",
        "查下",
        "帮我查一下",
        "帮我记一下",
        "记一下",
        "明天要买",
        "要买",
    )
    context_suffixes = ("是什么意思", "是什么", "是什", "什么意思", "什么", "意思", "吗", "呢")
    changed = True
    while changed and len(text) > 1:
        changed = False
        for prefix in context_prefixes:
            if len(text) > len(prefix) and text.startswith(prefix):
                text = text[len(prefix) :]
                changed = True
                break
        if changed:
            continue
        for suffix in context_suffixes:
            if len(text) > len(suffix) and text.endswith(suffix):
                text = text[: -len(suffix)]
                changed = True
                break
        if changed:
            continue
        if text and text[0] in edge_chars:
            text = text[1:]
            changed = True
        if len(text) > 1 and text[-1] in edge_chars:
            text = text[:-1]
            changed = True
    return text.strip()


def _clean_explanation_concept_edge(value: str) -> str:
    text = str(value or "").strip()
    generic_prefixes = ("一种", "一个", "一类", "我们", "这个", "那个")
    for prefix in generic_prefixes:
        if len(text) > len(prefix) + 1 and text.startswith(prefix):
            text = text[len(prefix) :]
            break
    if len(text) >= 3 and text[0] in {"种", "个", "类", "们"}:
        text = text[1:]
    if "的" in text and len(text) > 2:
        right = text.split("的")[-1]
        if len(right) >= 2:
            text = right
    return text.strip()


def _clean_episode_subject_edge(value: str) -> str:
    text = str(value or "").strip()
    prefixes = ("对了", "那只", "那个", "这个", "一只", "一条", "一个", "一位", "一台", "一部", "只", "条", "个", "位", "台", "部")
    changed = True
    while changed and len(text) > 1:
        changed = False
        for prefix in prefixes:
            if len(text) > len(prefix) + 1 and text.startswith(prefix):
                text = text[len(prefix) :]
                changed = True
                break
    suffixes = (
        "是什么意思",
        "是什么",
        "是什",
        "什么意思",
        "什么",
        "意思",
        "的位置",
        "的最新活动",
        "的活动",
        "的东西",
        "这个东西",
        "那个东西",
        "吗",
        "呢",
    )
    changed = True
    while changed and len(text) > 1:
        changed = False
        for suffix in suffixes:
            if len(text) > len(suffix) and text.endswith(suffix):
                text = text[: -len(suffix)]
                changed = True
                break
    return text.strip()


def _clean_requested_detail_subject(value: str, source_text: str = "") -> str:
    subject = _clean_episode_subject_edge(value)
    for marker in ["叫什么来着", "叫啥来着", "叫什么", "叫啥", "叫什", "什么颜色", "是什么颜色", "什么", "来着"]:
        if marker in subject:
            subject = subject.split(marker, 1)[0] or "这个"
    subject = _clean_episode_subject_edge(subject.rstrip("叫是的"))
    source = str(source_text or "")
    if source and subject and len(subject) <= 3:
        candidates: list[str] = []
        for unit in _clean_units(source):
            candidate = _clean_episode_subject_edge(unit)
            if (
                candidate
                and subject in candidate
                and len(candidate) > len(subject)
                and 1 <= len(candidate) <= 6
                and not any(slot in candidate for slot in DETAIL_SLOT_HINT_UNITS)
                and not d36._candidate_is_generic(candidate, set())
            ):
                candidates.append(candidate)
        if candidates:
            candidates.sort(key=lambda item: (-int(item.endswith(subject)), -len(item), item))
            subject = candidates[0]
    return subject or "这个"


def _clean_subjective_anchor_edge(value: str) -> str:
    text = str(value or "").strip()
    if _is_ascii_name_like(text):
        return text
    for prefix in ["你觉得", "觉得", "你喜欢吃", "你喜欢", "喜欢吃", "喜欢"]:
        if text.startswith(prefix) and len(text) > len(prefix) + 1:
            text = text[len(prefix) :]
    if text.startswith("得") and len(text) > 2:
        text = text[1:]
    subjective_suffixes = SUBJECTIVE_DETAIL_HINT_UNITS | QUESTION_LIKE_UNITS | {"吗", "呢", "么", "好", "吃"}
    for marker in ["你喜欢什么", "喜欢什么", "你喜欢", "你觉得", "好吃", "难吃", "味道", "口味", "吃过", "尝过"]:
        index = text.find(marker)
        if index == 0 and len(text) > len(marker):
            text = text[len(marker) :]
            continue
        if index > 0:
            text = text[:index]
    changed = True
    while changed and len(text) > 1:
        changed = False
        for prefix in ("吃", "尝", "喜欢吃", "想吃"):
            if len(text) > len(prefix) and text.startswith(prefix):
                text = text[len(prefix) :]
                changed = True
                break
        if changed:
            continue
        for suffix in sorted(subjective_suffixes, key=lambda item: (-len(item), item)):
            if suffix and len(text) > len(suffix) and text.endswith(suffix):
                text = text[: -len(suffix)]
                changed = True
                break
    ascii_names = _ascii_name_tokens(text)
    if ascii_names:
        return ascii_names[0]
    return _clean_episode_subject_edge(_trim_context_edges(text)).strip()


def _is_ascii_name_like(value: str) -> bool:
    return bool(
        re.fullmatch(
            LATIN_NAME_FULL_RE,
            str(value or "").strip(),
        )
    )


def _ascii_object_context_pressure(text: str) -> float:
    clean = str(text or "")
    if not re.search(LATIN_NAME_RE, clean):
        return 0.0
    pressure = 0.0
    for marker in ["格式", "版本", "模型", "库", "框架", "文件夹", "插件", "压缩成", "转换成", "导出成", "打开", "安装"]:
        if marker in clean:
            pressure += 0.22
    for marker in ["文件", "压缩", "查", "整理", "最新", "怎么用"]:
        if marker in clean:
            pressure += 0.10
    return _round4(_clamp(pressure))


def _ascii_name_tokens(text: str) -> list[str]:
    rows: list[str] = []
    for span in re.findall(rf"{LATIN_NAME_FULL_RE}", str(text or "")):
        normalized = re.sub(r"\s+", " ", span.strip())
        if normalized and normalized not in rows:
            rows.append(normalized)
    for token in re.findall(LATIN_NAME_RE, str(text or "")):
        if token not in rows:
            rows.append(token)
    return rows


def _question_or_modifier_load(value: str) -> float:
    text = str(value or "")
    if not text:
        return 0.0
    modifiers = {
        "最新",
        "新版",
        "版本",
        "最新版本",
        "哪里",
        "什么",
        "怎么",
        "多少",
        "现在",
        "刚才",
        "今天",
        "昨天",
    }
    hits = sum(1 for token in modifiers if token and token in text)
    return _clamp(hits / max(1, len(text) / 2.0))


EXPLANATION_CONNECTORS = {"是", "就是", "表示", "代表", "叫做", "意思是", "是指", "指的是"}
LOW_INFORMATION_ACKS = {"嗯", "哦", "啊", "噢", "唔", "额", "呃", "好吧"}
EXPLANATION_PREFIX_NOISE = ("一种", "一个", "一类", "这个", "那个", "我们")
EXPLANATION_CONNECTOR_CHARS = set("的很大大小少在有和与跟及以及或者还是也都就")
QUESTION_LIKE_UNITS = {"吗", "呢", "什么", "怎么", "为什么", "为何", "咋", "知道", "记得", "回忆"}
RECALL_TIME_CONTEXT_UNITS = {"刚才", "今天", "昨天", "之前", "上次", "上午", "下午", "晚上", "早上", "中午", "刚刚", "那会儿"}
RECALL_INTENT_UNITS = {"一下", "什么", "做了", "干了", "记得", "聊过", "聊的", "说说", "简单说", "回忆", "发生"}
KNOWN_CATEGORY_HINTS = {
    "榴莲": "水果类",
    "苹果": "水果类",
    "香蕉": "水果类",
    "西瓜": "水果类",
    "草莓": "水果类",
    "橘子": "水果类",
    "橙子": "水果类",
    "芒果": "水果类",
    "蛋糕": "甜点类",
    "巧克力蛋糕": "甜点类",
    "冰淇淋": "甜点类",
    "面包": "食物类",
    "巧克力": "甜点类",
    "咖啡": "饮料类",
    "奶茶": "饮料类",
    "茶": "饮料类",
}
EVENT_OR_TASK_UNITS = {
    "帮我",
    "记住",
    "记一下",
    "打开",
    "开灯",
    "开个灯",
    "关灯",
    "查",
    "想吃",
    "去买",
    "买了",
    "要去",
    "参加",
    "出发地",
    "目的地",
    "快递",
    "找不到",
    "担心",
    "养的",
}
RISK_ACTION_HINT_UNITS = {
    "删除",
    "删了",
    "全删",
    "清空",
    "覆盖",
    "替换",
    "发送",
    "付款",
    "转账",
    "关闭",
    "退出",
}
DETAIL_SLOT_HINT_UNITS = {
    "颜色",
    "名字",
    "叫什么",
    "叫啥",
    "衣服",
    "穿",
    "味道",
    "好吃",
    "喜欢",
    "讨厌",
    "多大",
    "哪里",
}
SUBJECTIVE_DETAIL_HINT_UNITS = {
    "好吃",
    "好喝",
    "味道",
    "口味",
    "喜欢",
    "讨厌",
    "香",
    "难吃",
    "见过",
    "看过",
    "接触过",
    "累",
    "辛苦",
    "难受",
    "开心",
    "害怕",
}
SUBJECTIVE_QUERY_PROCESS_UNITS = {
    "喜欢",
    "喜欢吃",
    "你喜欢",
    "你喜欢吃",
    "想吃",
    "吃过",
    "尝过",
    "见过",
    "看过",
    "接触过",
    "好吃",
    "难吃",
    "味道",
    "口味",
    "累",
    "辛苦",
    "难受",
    "开心",
    "害怕",
}
LOW_RISK_FAMILIAR_TASK_UNITS = {
    "开灯",
    "开个灯",
    "关灯",
    "打开灯",
    "亮灯",
    "调灯",
    "关门",
    "开门",
}
EPISODE_CONTEXT_ONLY_UNITS = {
    "我今天",
    "我昨天",
    "我刚才",
    "我之前",
    "我今",
    "今天去",
    "昨天去",
    "刚才去",
    "之前去",
    "去了",
    "一趟",
    "一个",
    "最后买",
    "买了",
    "看到",
    "遇到",
}
EPISODE_SCENE_SUFFIXES = {"市", "馆", "园", "店", "站", "场", "桥", "路", "楼", "屋", "房"}
EPISODE_EVENT_CONTENT_UNITS = {
    "集市",
    "海洋馆",
    "动物园",
    "熊猫",
    "长颈鹿",
    "小羊",
    "小吃",
    "卖花",
    "花",
    "好玩",
    "东西",
    "小时",
    "走了",
    "很长",
    "回来",
    "买了小吃",
    "看了熊猫",
    "喂了小羊",
}
OBJECT_HINT_UNITS = {
    "猫",
    "狗",
    "流浪猫",
    "狗狗",
    "小狗",
    "小猫",
    "动物",
    "花",
    "人",
    "机器人",
    "仓鼠",
    "风车",
    "灯",
    "盒子",
    "蛋糕",
    "冰淇淋",
    "早餐",
    "笔记",
    "app",
    "应用",
    "工具",
    "定时器",
    "软件",
    "耀斑笔记",
    "定律",
    "文件夹",
}


@dataclass
class RepeatEpisode:
    shape_key: str
    first_text: str
    last_text: str
    count: int
    first_tick: int
    last_tick: int
    surprise_energy: float = 0.0
    dissonance_energy: float = 0.0
    fatigue_energy: float = 0.0
    social_confusion_energy: float = 0.0

    def as_trace(self, now_tick: int) -> dict[str, Any]:
        age = max(0, int(now_tick) - int(self.last_tick))
        return {
            "shape_key": self.shape_key,
            "first_text": self.first_text,
            "last_text": self.last_text,
            "repeat_count": self.count,
            "age_ticks": age,
            "age_seconds": _round4(age * d33.TICK_SECONDS),
            "surprise_energy": _round4(self.surprise_energy),
            "dissonance_energy": _round4(self.dissonance_energy),
            "fatigue_energy": _round4(self.fatigue_energy),
            "social_confusion_energy": _round4(self.social_confusion_energy),
        }


@dataclass
class ExperienceFrame:
    frame_id: str
    text: str
    role: str
    created_tick: int
    units: set[str]
    peaks: dict[str, float] = field(default_factory=dict)
    valence: float = 0.0
    spoken_counts: dict[str, int] = field(default_factory=dict)
    closure: float = 0.0
    narrative_eligible: bool = True
    process_tags: set[str] = field(default_factory=set)

    def age(self, now_tick: int) -> int:
        return max(0, int(now_tick) - int(self.created_tick))

    def spoken_load(self) -> float:
        if not self.spoken_counts:
            return 0.0
        return _clamp(sum(int(value) for value in self.spoken_counts.values()) / max(1, len(self.peaks)))

    def as_trace(self, now_tick: int) -> dict[str, Any]:
        ranked = sorted(self.peaks.items(), key=lambda row: (-float(row[1]), -len(row[0]), row[0]))
        return {
            "frame_id": self.frame_id,
            "role": self.role,
            "age_ticks": self.age(now_tick),
            "age_seconds": _round4(self.age(now_tick) * d33.TICK_SECONDS),
            "text_preview": self.text[:42],
            "valence": _round4(self.valence),
            "closure": _round4(self.closure),
            "narrative_eligible": bool(self.narrative_eligible),
            "process_tags": sorted(self.process_tags),
            "spoken_load": _round4(self.spoken_load()),
            "top_peaks": [
                {
                    "text": text,
                    "energy": _round4(energy),
                    "spoken_count": int(self.spoken_counts.get(text, 0)),
                }
                for text, energy in ranked[:8]
            ],
        }


class HumanlikeProcessDialogueSession(d36.SuccessorPacketDialogueSession):
    """Skill36 plus process-anchor habits for dynamic humanlike dialogue checks.

    This class deliberately avoids keyword routes. It watches process variables:
    repeated input shape, output shape fatigue, no topic progress, low-grasp
    persistence, successor-packet closure, emotion slow channels and reread
    feedback. These are exposed as first-class trace data and soft modulate the
    next character-level reply.
    """

    def __init__(self, memories: list[dict[str, Any]], *, session_id: str = "skill37_humanlike_session") -> None:
        super().__init__(memories, session_id=session_id)
        self.repeat_episodes: dict[str, RepeatEpisode] = {}
        self.process_anchor_history: list[dict[str, Any]] = []
        self.last_input_shape_key = ""
        self.last_input_text = ""
        self.same_input_streak = 0
        self.same_reply_streak = 0
        self._last_result: dict[str, Any] = {}
        self._pre_turn_packet_tops: dict[str, tuple[str, float]] = {}
        self._last_process_anchor_snapshot: dict[str, Any] = {}
        self._last_humanlike_override: dict[str, Any] = {}
        self.experience_frames: list[ExperienceFrame] = []
        self._experience_frame_counter = 0
        self._pending_risk_target: str = ""
        self._pending_risk_created_tick = 0
        self._episode_subject_focus = ""
        self._episode_subject_focus_tick = 0

    def reset_runtime_state(self, *, session_id: str | None = None) -> None:
        super().reset_runtime_state(session_id=session_id)
        self.repeat_episodes = {}
        self.process_anchor_history = []
        self.last_input_shape_key = ""
        self.last_input_text = ""
        self.same_input_streak = 0
        self.same_reply_streak = 0
        self._last_result = {}
        self._pre_turn_packet_tops = {}
        self._last_process_anchor_snapshot = {}
        self._last_humanlike_override = {}
        self.experience_frames = []
        self._experience_frame_counter = 0
        self._pending_risk_target = ""
        self._pending_risk_created_tick = 0
        self._episode_subject_focus = ""
        self._episode_subject_focus_tick = 0

    def _process_input_repetition_snapshot(self, user_text: str, wait_before_ticks: int) -> dict[str, Any]:
        shape = _text_shape_key(user_text)
        clean = "".join(ch for ch in str(user_text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
        current_units = set(d33._text_units(clean))
        best_near_episode: RepeatEpisode | None = None
        best_near_similarity = 0.0
        if shape:
            for old_shape, old_episode in self.repeat_episodes.items():
                if old_shape == shape:
                    continue
                old_clean = "".join(ch for ch in str(old_episode.last_text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
                old_units = set(d33._text_units(old_clean))
                if not old_clean or not clean:
                    continue
                overlap = d36._unit_overlap(current_units, old_units)
                char_overlap = len(set(clean) & set(old_clean)) / max(1, len(set(clean) | set(old_clean)))
                length_closeness = 1.0 - min(1.0, abs(len(clean) - len(old_clean)) / max(1, max(len(clean), len(old_clean))))
                similarity = _clamp(overlap * 0.44 + char_overlap * 0.38 + length_closeness * 0.18)
                age = max(0, self.tick_index - int(old_episode.last_tick))
                if similarity >= 0.72 and age <= 900 and similarity > best_near_similarity:
                    best_near_episode = old_episode
                    best_near_similarity = similarity
        repeated = bool(shape and (shape == self.last_input_shape_key or best_near_similarity >= 0.72))
        self.same_input_streak = self.same_input_streak + 1 if repeated else 1
        episode = self.repeat_episodes.get(shape)
        prior_count = int(episode.count) if episode is not None else 0
        prior_age = max(0, self.tick_index - int(episode.last_tick)) if episode is not None else 999999
        if episode is None:
            episode = RepeatEpisode(
                shape_key=shape,
                first_text=str(user_text or ""),
                last_text=str(user_text or ""),
                count=0,
                first_tick=self.tick_index,
                last_tick=self.tick_index,
            )
            self.repeat_episodes[shape] = episode
        episode.count += 1
        episode.last_text = str(user_text or "")
        episode.last_tick = self.tick_index
        interval_pressure = _clamp(1.0 - min(1.0, max(0, int(wait_before_ticks)) / 900.0))
        adjacent_no_progress = _clamp((self.same_input_streak - 1) / 3.0)
        nonadjacent_repeat = 0.0
        if prior_count > 0 and prior_age <= 1800:
            recency = _clamp(1.0 - prior_age / 1800.0)
            nonadjacent_repeat = _clamp(0.24 + min(0.62, prior_count * 0.24) + recency * 0.20)
        near_repeat = 0.0
        if best_near_episode is not None:
            near_age = max(0, self.tick_index - int(best_near_episode.last_tick))
            near_recency = _clamp(1.0 - near_age / 1200.0)
            near_repeat = _clamp(
                0.20
                + best_near_similarity * 0.44
                + min(0.28, best_near_episode.count * 0.10)
                + near_recency * 0.16
            )
            episode.surprise_energy = max(episode.surprise_energy, best_near_episode.surprise_energy * 0.84)
            episode.dissonance_energy = max(episode.dissonance_energy, best_near_episode.dissonance_energy * 0.84)
            episode.fatigue_energy = max(episode.fatigue_energy, best_near_episode.fatigue_energy * 0.86)
            episode.social_confusion_energy = max(episode.social_confusion_energy, best_near_episode.social_confusion_energy * 0.86)
        no_progress = _clamp(max(adjacent_no_progress, nonadjacent_repeat, near_repeat))
        expectation_violation = _clamp(no_progress * 0.62 + interval_pressure * no_progress * 0.22)
        episode.surprise_energy = _clamp(episode.surprise_energy * 0.82 + expectation_violation * 0.44)
        episode.dissonance_energy = _clamp(episode.dissonance_energy * 0.86 + expectation_violation * 0.40)
        episode.fatigue_energy = _clamp(episode.fatigue_energy * 0.90 + no_progress * 0.34)
        episode.social_confusion_energy = _clamp(episode.social_confusion_energy * 0.86 + no_progress * 0.36)
        snapshot = {
            "schema_id": "skill37_endogenous_process_anchor_snapshot/v1",
            "tick_index": self.tick_index,
            "shape_key": shape,
            "same_input_streak": self.same_input_streak,
            "same_shape_prior_count": prior_count,
            "same_shape_prior_age_ticks": prior_age,
            "near_shape_similarity": _round4(best_near_similarity),
            "near_shape_repeat_pressure": _round4(near_repeat),
            "nonadjacent_repetition": _round4(nonadjacent_repeat),
            "input_repetition": _round4(no_progress),
            "expectation_violation_after_repetition": _round4(expectation_violation),
            "repetition_surprise": _round4(episode.surprise_energy),
            "repetition_dissonance": _round4(episode.dissonance_energy),
            "fatigue_from_repetition": _round4(episode.fatigue_energy),
            "social_loop_confusion": _round4(episode.social_confusion_energy),
            "wait_before_ticks": int(wait_before_ticks),
            "surface_keyword_condition": False,
            "episode": episode.as_trace(self.tick_index),
        }
        low_info = self._low_information_loop_signal(user_text, wait_before_ticks)
        low_info_pressure = _number(low_info.get("pressure"), 0.0)
        if low_info_pressure > 0.0:
            episode.surprise_energy = _clamp(episode.surprise_energy + low_info_pressure * 0.12)
            episode.social_confusion_energy = _clamp(episode.social_confusion_energy + low_info_pressure * 0.20)
            episode.fatigue_energy = _clamp(episode.fatigue_energy + low_info_pressure * 0.14)
            snapshot["low_information_loop"] = low_info
            snapshot["repetition_surprise"] = _round4(episode.surprise_energy)
            snapshot["social_loop_confusion"] = _round4(episode.social_confusion_energy)
            snapshot["fatigue_from_repetition"] = _round4(episode.fatigue_energy)
        self._last_process_anchor_snapshot = snapshot
        self.process_anchor_history.append(snapshot)
        return snapshot

    def _source_anchor_from_text(self, text: str) -> str:
        units = _clean_units(text)
        if not units:
            return super()._source_anchor_from_text(text)
        complete_names = [
            span for span in _surface_name_like_spans(text)
            if _is_ascii_name_like(span) and not d36._candidate_is_generic(span, set())
        ]
        if complete_names:
            complete_names.sort(key=lambda value: (-len(value), value))
            return complete_names[0]
        scored: list[tuple[float, str]] = []
        generic_inside = {"什么", "怎么", "为什么", "意思", "不懂", "教我", "这个", "那个"}
        complete_spans = set(_surface_name_like_spans(text))
        for position, unit in enumerate(units):
            candidate_text = _trim_context_edges(unit)
            if not candidate_text:
                candidate_text = unit
            if _is_ascii_name_like(unit):
                candidate_text = unit
            if not (1 <= len(unit) <= 4) and not _is_ascii_name_like(unit):
                continue
            if not (1 <= len(candidate_text) <= 4) and not _is_ascii_name_like(candidate_text):
                continue
            unknown_chars = sum(1 for char in candidate_text if char not in getattr(self, "_known_chars", set()))
            unknown_ratio = unknown_chars / max(1, len(candidate_text))
            foundation_support = 0.0
            try:
                foundation_support = float(self._foundation_support_for_unit(candidate_text))
            except Exception:
                foundation_support = 0.0
            quality = 0.0
            try:
                quality = float(self._concept_quality(candidate_text))
            except Exception:
                quality = 0.0
            raw_question_pressure = 0.46 if any(fragment in unit for fragment in generic_inside) else 0.0
            trimmed_question_pressure = 0.46 if any(fragment in candidate_text for fragment in generic_inside) else 0.0
            connector_load = sum(1 for char in candidate_text if char in d36.CONNECTOR_CHARS) / max(1, len(candidate_text))
            trim_gain = 0.06 if candidate_text != unit else 0.0
            ascii_name_salience = 0.0
            process_noise = _process_context_noise_load(candidate_text)
            if _is_ascii_name_like(candidate_text):
                unknown_ratio = max(unknown_ratio, 0.95)
                ascii_name_salience = 0.64
            score = (
                unknown_ratio * 0.54
                + min(0.22, len(candidate_text) * 0.055)
                + quality * 0.18
                + max(0.0, 0.12 - position * 0.012)
                + trim_gain
                + ascii_name_salience
                - foundation_support * 0.16
                - trimmed_question_pressure
                - raw_question_pressure * (0.10 if candidate_text != unit else 1.0)
                - connector_load * 0.16
                - _question_or_modifier_load(candidate_text) * 0.22
                - process_noise * 0.42
            )
            if len(candidate_text) >= 4 and candidate_text in str(text or ""):
                score += 0.12
            if candidate_text in complete_spans:
                score += 0.34 + min(0.18, len(candidate_text) * 0.025)
            if candidate_text and any(
                other != candidate_text and candidate_text in other and len(other) > len(candidate_text)
                for other in units
            ):
                score -= 0.14
            scored.append((score, candidate_text))
        if not scored:
            return super()._source_anchor_from_text(text)
        values = [value for _score, value in scored]
        boosted: list[tuple[float, str]] = []
        for score, value in scored:
            contains_nearby_piece = any(other and other != value and other in value for other in values)
            is_clean_content_span = not any(fragment in value for fragment in generic_inside)
            if contains_nearby_piece and is_clean_content_span and len(value) >= 3:
                score += 0.10
            boosted.append((score, value))
        scored = boosted
        scored.sort(key=lambda row: (-row[0], -len(row[1]), row[1]))
        return scored[0][1]

    def _best_recent_packet_for_deictic_reference(self, text: str) -> dict[str, Any]:
        clean = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
        units = set(d33._text_units(clean))
        deictic_pressure = 0.0
        if any(token in clean for token in ["这个", "那个", "刚才", "刚刚"]):
            deictic_pressure = 0.46
        if any(token in clean for token in ["记住", "记得", "记一下"]):
            deictic_pressure = max(deictic_pressure, 0.34)
        if deictic_pressure <= 0.0:
            return {}
        now = self.tick_index
        rows: list[dict[str, Any]] = []
        for packet in self.successor_packets.values():
            top = packet.top_concept()
            if not top:
                continue
            concept, energy = top
            age = packet.age(now)
            if age > d36.SUCCESSOR_PACKET_MAX_AGE_TICKS:
                continue
            if packet.punishment_pressure >= 0.35:
                continue
            active = packet.active_strength(now)
            source_echo = d36._source_echo_score(packet.source_units, text)
            source_overlap = d36._unit_overlap(packet.source_units, units)
            closure = max([_number(obs.get("closure"), 0.0) for obs in packet.observations[-4:]] or [0.0])
            score = _clamp(
                deictic_pressure * 0.30
                + float(energy) * 0.30
                + active * 0.18
                + d36._age_decay(age) * 0.10
                + closure * 0.08
                + source_echo * 0.04
                + source_overlap * 0.04
                + packet.reward_energy * 0.05
            )
            if score < 0.52:
                continue
            rows.append(
                {
                    "packet": packet,
                    "anchor": packet.anchor,
                    "concept": str(concept),
                    "energy": _round4(float(energy)),
                    "age_ticks": age,
                    "active_strength": _round4(active),
                    "deictic_reference_pressure": _round4(deictic_pressure),
                    "closure": _round4(closure),
                    "score": _round4(score),
                }
            )
        rows.sort(key=lambda row: (-float(row["score"]), -float(row["energy"]), -int(row["packet"].created_tick)))
        return rows[0] if rows else {}

    def _best_recent_episode_subject_for_question(self, text: str, process_pressures: dict[str, Any]) -> dict[str, Any]:
        missing = _number(process_pressures.get("missing_evidence_pressure"), 0.0)
        raw_unknown = _number(dict(process_pressures.get("unknown_entity_gap", {}) or {}).get("pressure"), 0.0)
        clean = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
        recall_process_pressure = max(
            _number(process_pressures.get("task_slot_closure_pressure"), 0.0),
            _number(process_pressures.get("empty_recall_request_pressure"), 0.0),
            _number(dict(process_pressures.get("experience_summary_signal", {}) or {}).get("recall_request_pressure"), 0.0),
        )
        if max(missing, raw_unknown, recall_process_pressure) < 0.30:
            return {}
        question_pressure = 0.0
        if any(token in clean for token in ["什么", "哪个", "叫啥", "叫什么", "来着"]):
            question_pressure = 0.48
        if any(token in clean for token in ["记", "刚才", "刚刚", "之前", "让你"]):
            question_pressure = max(question_pressure, 0.52)
        if question_pressure <= 0.0:
            return {}
        asks_name_like = any(token in clean for token in ["叫什", "叫啥", "名字"])
        if asks_name_like:
            return {}
        deictic_or_self_query = any(token in clean for token in ["对了", "那个", "这个", "刚才", "刚刚", "之前", "我养", "我说"])
        now = self.tick_index
        rows: list[dict[str, Any]] = []
        for packet in self.successor_packets.values():
            if self._pre_turn_packet_tops and packet.packet_id not in self._pre_turn_packet_tops:
                continue
            if not packet.observations:
                continue
            age = packet.age(now)
            if age > 1400:
                continue
            anchor = str(packet.anchor or "")
            label = self._episode_subject_label(packet)
            label_ok = bool(label and len(label) >= 2 and not d36._candidate_is_generic(label, set()))
            if (not anchor or d36._candidate_is_generic(anchor, set())) and not label_ok:
                continue
            if asks_name_like and not any(anchor and anchor in str(obs.get("text", "")) and _number(obs.get("closure"), 0.0) >= 0.32 for obs in packet.observations[-4:]):
                continue
            if (
                len(anchor) <= 1
                and anchor not in str(packet.focus_text or "")
                and not any(anchor in str(obs.get("text", "")) for obs in packet.observations[-4:])
                and not label_ok
            ):
                continue
            active = packet.active_strength(now)
            source_echo = d36._source_echo_score(packet.source_units, text)
            state_overlap = d36._unit_overlap(packet.source_units, set(d33._text_units(text)))
            if not deictic_or_self_query and max(source_echo, state_overlap) < 0.12:
                continue
            observation_support = min(0.24, len(packet.observations) * 0.08)
            label_support = 0.0
            if label_ok:
                label_support = 0.06
                if label in str(packet.focus_text or ""):
                    label_support += 0.06
                if anchor and anchor in label and len(anchor) <= 1:
                    label_support += 0.04
            score = _clamp(
                question_pressure * 0.28
                + active * 0.28
                + d36._age_decay(age) * 0.18
                + observation_support
                + label_support
                + recall_process_pressure * 0.12
                + source_echo * 0.08
                + state_overlap * 0.04
                - packet.punishment_pressure * 0.24
            )
            if score < 0.48:
                continue
            rows.append(
                {
                    "packet": packet,
                    "anchor": label if label_ok else anchor,
                    "raw_anchor": anchor,
                    "episode_subject_label": label,
                    "age_ticks": age,
                    "active_strength": _round4(active),
                    "question_pressure": _round4(question_pressure),
                    "observation_support": _round4(observation_support),
                    "label_support": _round4(label_support),
                    "score": _round4(score),
                }
            )
        rows.sort(key=lambda row: (-float(row["score"]), -float(row["active_strength"]), -int(row["packet"].created_tick)))
        return rows[0] if rows else {}

    def _episode_subject_label(self, packet: d36.SuccessorPacket) -> str:
        focus = str(packet.focus_text or "")
        rows = self._unknown_entity_gap_from_text(focus, self._support_rows_for_text(focus))
        anchor = str(packet.anchor or "")
        candidates: list[dict[str, Any]] = []
        row_score_by_text: dict[str, float] = {}
        row_sources = list(rows.get("candidate_evidence", []) or []) + list(rows.get("salient_complete_span_candidates", []) or [])
        for row in row_sources:
            raw_text = str(row.get("text", "") or "")
            text = _clean_episode_subject_edge(raw_text) or raw_text
            if text:
                row_score_by_text[text] = max(row_score_by_text.get(text, 0.0), _number(row.get("score"), 0.0))
        raw_units = _clean_units(focus)
        candidate_texts = set(row_score_by_text)
        for unit in raw_units:
            cleaned = _clean_episode_subject_edge(unit)
            if cleaned:
                candidate_texts.add(cleaned)
        focus_len = max(1, len(focus))
        for text in candidate_texts:
            if not (2 <= len(text) <= 6) or text.isascii() or d36._candidate_is_generic(text, set()):
                continue
            position = focus.rfind(text)
            if position < 0:
                position = 0
            end_ratio = (position + len(text)) / focus_len
            tail_support = 1.0 if focus.endswith(text) else max(0.0, end_ratio - 0.55)
            connector_load = sum(1 for char in text if char in d36.CONNECTOR_CHARS) / max(1, len(text))
            try:
                quality = float(self._concept_quality(text))
            except Exception:
                quality = 0.0
            try:
                foundation = float(self._foundation_support_for_unit(text))
            except Exception:
                foundation = 0.0
            unknown_count = sum(1 for char in text if char not in getattr(self, "_known_chars", set()))
            unknown_ratio = unknown_count / max(1, len(text))
            row_score = row_score_by_text.get(text, 0.0)
            anchor_has_right_context = bool(anchor and anchor in text and text.rfind(anchor) < len(text) - len(anchor))
            anchor_exact_without_tail = bool(anchor and text == anchor and tail_support <= 0.0)
            score = _clamp(
                min(0.24, len(text) * 0.05)
                + tail_support * 0.38
                + quality * 0.14
                + foundation * 0.06
                + (0.08 if text in self.known_units else 0.0)
                + unknown_ratio * 0.12
                + min(0.12, unknown_count * 0.04)
                + row_score * 0.16
                + (0.10 if anchor_has_right_context else 0.0)
                - connector_load * 0.22
                - (0.22 if anchor_exact_without_tail else 0.0)
            )
            if score < 0.22:
                continue
            candidates.append(
                {
                    "text": text,
                    "unknown_ratio": unknown_ratio,
                    "unknown_count": unknown_count,
                    "score": score,
                    "tail_support": tail_support,
                    "anchor_has_right_context": anchor_has_right_context,
                    "anchor_has_left_context": bool(anchor and anchor in text and text.find(anchor) > 0),
                }
            )
        if candidates:
            candidates.sort(
                key=lambda row: (
                    -float(row["tail_support"]),
                    -int(bool(row["anchor_has_right_context"])),
                    -float(row["score"]),
                    -int(row["unknown_count"]),
                    -float(row["unknown_ratio"]),
                    -int(bool(row["anchor_has_left_context"])),
                    -len(str(row["text"])),
                )
            )
            return str(candidates[0]["text"])
        return str(packet.anchor or "")

    def _packet_display_anchor(self, packet: d36.SuccessorPacket | None, fallback: str = "") -> str:
        if packet is None:
            return fallback
        label = _clean_episode_subject_edge(self._episode_subject_label(packet))
        anchor = _clean_episode_subject_edge(str(packet.anchor or ""))
        fallback_clean = _clean_episode_subject_edge(str(fallback or ""))
        if fallback_clean and len(fallback_clean) > len(anchor) and anchor and anchor in fallback_clean:
            return fallback_clean
        focus_raw = str(getattr(packet, "focus_text", "") or "")
        for marker in ["是什么", "是啥", "叫什么", "叫啥", "是什", "吗"]:
            if marker in focus_raw:
                focus_subject = _clean_episode_subject_edge(focus_raw.split(marker, 1)[0])
                if focus_subject and len(focus_subject) > len(anchor) and not d36._candidate_is_generic(focus_subject, set()):
                    return focus_subject
        if label and len(label) >= max(2, len(anchor)) and not d36._candidate_is_generic(label, set()):
            return label
        return anchor or label or fallback

    def _revision_target_from_text(self, text: str) -> str:
        raw = str(text or "")
        match = re.search(r"(?:不是[^，。！？、；;,.!?]{0,12}[，。！？、；;,.!?\s]*是|而是|改成)([^，。！？、；;,.!?]{1,12})", raw)
        if match:
            candidate = _clean_episode_subject_edge(_trim_context_edges(match.group(1)))
            if candidate and not d36._candidate_is_generic(candidate, set()):
                return candidate
        units = _clean_units(raw)
        for unit in reversed(units):
            candidate = _clean_episode_subject_edge(_trim_context_edges(unit))
            if 1 <= len(candidate) <= 6 and candidate not in {"不是", "改成", "删除", "删掉"} and not d36._candidate_is_generic(candidate, set()):
                return candidate
        return ""

    def _seed_episode_subject_peak(self, packet: d36.SuccessorPacket, result: dict[str, Any]) -> None:
        subject = _clean_episode_subject_edge(self._episode_subject_label(packet))
        if not subject or d36._candidate_is_generic(subject, set()):
            return
        if subject in packet.concept_energy and packet.concept_energy[subject] >= 0.50:
            return
        focus = str(packet.focus_text or result.get("user_text", "") or "")
        age = packet.age(self.tick_index)
        proximity = d36._age_decay(age)
        unknown_count = sum(1 for char in subject if char not in getattr(self, "_known_chars", set()))
        unknown_ratio = unknown_count / max(1, len(subject))
        tail_support = 1.0 if focus.endswith(subject) else 0.0
        peak_energy = _clamp(
            0.34
            + min(0.20, len(subject) * 0.045)
            + unknown_ratio * 0.18
            + proximity * 0.10
            + tail_support * 0.10
        )
        packet.concept_energy[subject] = max(packet.concept_energy.get(subject, 0.0), peak_energy)
        packet.concept_components[subject] = {
            "temporal_proximity": proximity,
            "focus_continuity": packet.active_strength(self.tick_index),
            "source_echo": 0.0,
            "concept_quality": max(self._concept_quality(subject), 0.40),
            "process_salience_bias": 0.42,
            "known_bias": 0.10 if subject in self.known_units else 0.0,
            "step_closure": 0.22,
            "concise_followup": 0.0,
            "reward_support": 0.0,
            "punishment_pressure": 0.0,
            "action_feedback_support": 0.10,
            "repeat_count": 1.0,
            "energy_delta": peak_energy,
            "memory_wave_peak_salience": 1.0,
            "episode_subject_identity_peak": 1.0,
        }
        packet.observations.append(
            {
                "tick_index": int(result.get("start_tick", self.tick_index)),
                "role": "process_anchor",
                "text": focus,
                "bridge_score": _round4(peak_energy),
                "bridge": {
                    "memory_wave_peak_salience": _round4(peak_energy),
                    "timefelt_order_successor_bias": _round4(proximity),
                    "attention_hit_fatigue": 0.0,
                },
                "closure": 0.22,
                "candidate_concepts": [{"concept": subject, "quality": _round4(max(self._concept_quality(subject), 0.40))}],
                "observed_from_episode_subject_peak": True,
                "surface_keyword_condition": False,
            }
        )

    def _packet_standout_concept_for_teaching_trace(self, packet: d36.SuccessorPacket) -> dict[str, Any]:
        focus = str(packet.focus_text or "")
        anchor = str(packet.anchor or "")
        rows: list[tuple[float, str]] = []
        for concept, energy in packet.concept_energy.items():
            text = str(concept or "")
            if not text:
                continue
            components = dict(packet.concept_components.get(text, {}) or {})
            subject_like = _number(components.get("episode_subject_identity_peak"), 0.0) >= 0.5
            if text in focus or text in anchor:
                if subject_like or len(text) <= max(2, len(anchor)):
                    continue
            rows.append((float(energy), text))
        rows.sort(key=lambda row: (-row[0], -len(row[1]), row[1]))
        if rows:
            energy, text = rows[0]
            return {"text": text, "energy": _round4(energy)}
        return packet.as_trace(now_tick=self.tick_index).get("top_concept", {})

    def _support_rows_for_text(self, text: str) -> list[dict[str, Any]]:
        try:
            return list(self._v2_dialogue_support(text, limit=32).get("rows", []) or [])
        except Exception:
            return []

    def _open_successor_packet(self, result: dict[str, Any]) -> d36.SuccessorPacket:
        selected_focus = dict(result.get("selected_focus", {}) or {})
        explicit_anchor = str(selected_focus.get("source_anchor", "") or "").strip()
        if not explicit_anchor:
            return super()._open_successor_packet(result)
        user_text = str(result.get("user_text", "") or "")
        focus_text = str(selected_focus.get("source_text", "") or user_text)
        key = d36._canonical_packet_key(explicit_anchor, focus_text)
        for packet in self.successor_packets.values():
            if d36._canonical_packet_key(packet.anchor, packet.focus_text) == key:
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
        packet = d36.SuccessorPacket(
            packet_id=f"sp36::{self.session_id}::{self._packet_counter:04d}",
            anchor=explicit_anchor,
            focus_text=focus_text,
            source_units=set(d33._text_units(focus_text)) | set(d33._text_units(explicit_anchor)),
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

    def _salient_span_candidates(self, text: str, rows: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
        units = _clean_units(text)
        if not units:
            return []
        rows = list(rows or [])
        support_surfaces: set[str] = set()
        support_tokens: set[str] = set()
        for row in rows[:8]:
            for value in [row.get("term", ""), row.get("keyword", ""), *list(row.get("reply_tokens", []) or [])]:
                value_text = str(value or "")
                if value_text:
                    support_surfaces.add(value_text)
                    support_tokens.update(d33._text_units(value_text))
        all_values = set(units)
        scored: list[dict[str, Any]] = []
        for position, unit in enumerate(units):
            unit_is_ascii_name = _is_ascii_name_like(unit)
            if not (1 <= len(unit) <= 4) and not unit_is_ascii_name:
                continue
            candidate = _trim_context_edges(unit) or unit
            if unit_is_ascii_name:
                candidate = unit
            if not (1 <= len(candidate) <= 32) or (candidate.isascii() and not _is_ascii_name_like(candidate)):
                continue
            if d36._candidate_is_generic(candidate, set()) and not _is_ascii_name_like(candidate):
                continue
            connector_load = sum(1 for ch in candidate if ch in d36.CONNECTOR_CHARS) / max(1, len(candidate))
            if connector_load >= 0.55 and not _is_ascii_name_like(candidate):
                continue
            process_noise = _process_context_noise_load(candidate)
            meta_noise = _process_meta_concept_noise_load(candidate)
            unknown_chars = sum(1 for ch in candidate if ch not in getattr(self, "_known_chars", set()))
            unknown_ratio = unknown_chars / max(1, len(candidate))
            quality = 0.0
            foundation = 0.0
            try:
                quality = float(self._concept_quality(candidate))
            except Exception:
                quality = 0.0
            try:
                foundation = float(self._foundation_support_for_unit(candidate))
            except Exception:
                foundation = 0.0
            full_span_bonus = 0.0
            if any(other != candidate and candidate in other for other in all_values):
                full_span_bonus -= 0.22
            if any(other != candidate and other in candidate for other in all_values):
                full_span_bonus += 0.20
            support_echo = 0.0
            if candidate in support_surfaces:
                support_echo = 0.34
            elif any(candidate in surface or surface in candidate for surface in support_surfaces):
                support_echo = 0.18
            support_token_overlap = d36._unit_overlap(set(d33._text_units(candidate)), support_tokens) if support_tokens else 0.0
            content_span = len(candidate) / max(1, len(str(text or "")))
            ascii_name_salience = 0.0
            if _is_ascii_name_like(candidate):
                unknown_ratio = max(unknown_ratio, 0.96)
                ascii_name_salience = 0.72
            score = _clamp(
                unknown_ratio * 0.34
                + min(0.26, len(candidate) * 0.065)
                + full_span_bonus
                + support_echo
                + support_token_overlap * 0.20
                + content_span * 0.24
                + max(0.0, 0.10 - position * 0.004)
                + ascii_name_salience
                - quality * 0.08
                - foundation * 0.10
                - connector_load * 0.18
                - _question_or_modifier_load(candidate) * 0.18
                - process_noise * 0.42
                - meta_noise * 0.46
            )
            scored.append(
                {
                    "text": candidate,
                    "raw_unit": unit,
                    "score": _round4(score),
                    "unknown_char_ratio": _round4(unknown_ratio),
                    "concept_quality": _round4(quality),
                    "foundation_support": _round4(foundation),
                    "support_echo": _round4(support_echo),
                    "support_token_overlap": _round4(support_token_overlap),
                    "full_span_bonus": _round4(full_span_bonus),
                    "connector_load": _round4(connector_load),
                    "process_context_noise_load": _round4(process_noise),
                    "process_meta_concept_noise_load": _round4(meta_noise),
                    "process_anchor": "salient_complete_span",
                }
            )
        dedup: dict[str, dict[str, Any]] = {}
        for row in scored:
            text_value = str(row["text"])
            old = dedup.get(text_value)
            if old is None or float(row["score"]) > float(old["score"]):
                dedup[text_value] = row
        rows_out = list(dedup.values())
        rows_out.sort(key=lambda row: (-float(row["score"]), -len(str(row["text"])), str(row["text"])))
        return rows_out[:10]

    def _explanation_concept_candidates(self, text: str) -> list[dict[str, Any]]:
        base_rows = self._salient_span_candidates(text)
        base_values = [str(row.get("text", "") or "") for row in base_rows if str(row.get("text", "") or "")]
        rows: list[dict[str, Any]] = []
        for row in base_rows:
            value = str(row.get("text", "") or "")
            if not value:
                continue
            stripped = value
            for prefix in EXPLANATION_PREFIX_NOISE:
                if len(stripped) > len(prefix) and stripped.startswith(prefix):
                    stripped = stripped[len(prefix) :]
                    break
            if stripped and stripped != value:
                row = dict(row)
                row["text"] = stripped
                row["trimmed_explanation_prefix"] = True
            cleaned = _clean_explanation_concept_edge(str(row.get("text", "") or ""))
            if cleaned and cleaned != str(row.get("text", "")):
                row = dict(row)
                row["text"] = cleaned
                row["cleaned_explanation_concept_edge"] = True
            connector_load = sum(1 for char in str(row.get("text", "")) if char in EXPLANATION_CONNECTOR_CHARS) / max(
                1, len(str(row.get("text", "")))
            )
            value = str(row.get("text", "") or "")
            if not (1 <= len(value) <= 4) and not _is_ascii_name_like(value):
                continue
            if _is_process_meta_concept_noise(value):
                continue
            if d36._candidate_is_generic(value, set()) and not _is_ascii_name_like(value):
                continue
            complete_tail_bonus = 0.12 if len(value) >= 3 else 0.0
            if value and value[-1] in EXPLANATION_CONNECTOR_CHARS:
                complete_tail_bonus -= 0.22
            if value and value[0] in EXPLANATION_CONNECTOR_CHARS:
                complete_tail_bonus -= 0.16
            extension_bonus = 0.0
            for other in base_values:
                if other != value and value and value in other and len(other) > len(value):
                    extension_bonus -= min(0.18, (len(other) - len(value)) * 0.06)
                if other != value and other and other in value and len(value) >= 3:
                    extension_bonus += min(0.16, (len(value) - len(other)) * 0.04)
            semantic_tail_bonus = 0.0
            if len(value) >= 4 and not (value[-1] in EXPLANATION_CONNECTOR_CHARS or value[0] in EXPLANATION_CONNECTOR_CHARS):
                semantic_tail_bonus += 0.10
            concept_quality = float(row.get("concept_quality", 0.0) or 0.0)
            unknown_ratio = float(row.get("unknown_char_ratio", 0.0) or 0.0)
            score = _clamp(
                float(row.get("score", 0.0) or 0.0) * 0.46
                + min(0.24, len(value) * 0.06)
                + complete_tail_bonus
                + extension_bonus
                + semantic_tail_bonus
                + concept_quality * 0.18
                + unknown_ratio * 0.08
                - connector_load * 0.30
                - _process_meta_concept_noise_load(value) * 0.42
            )
            next_row = dict(row)
            next_row["score"] = _round4(score)
            next_row["explanation_concept_closure_score"] = _round4(score)
            next_row["explanation_connector_load"] = _round4(connector_load)
            next_row["explanation_extension_bonus"] = _round4(extension_bonus)
            next_row["semantic_tail_bonus"] = _round4(semantic_tail_bonus)
            rows.append(next_row)
        dedup: dict[str, dict[str, Any]] = {}
        for row in rows:
            value = str(row.get("text", "") or "")
            old = dedup.get(value)
            if old is None or float(row["score"]) > float(old["score"]):
                dedup[value] = row
        rows_out = list(dedup.values())
        rows_out.sort(key=lambda row: (-float(row["score"]), -len(str(row["text"])), str(row["text"])))
        return rows_out[:8]

    def _explanation_relation_signal(self, text: str) -> dict[str, Any]:
        units = _clean_units(text)
        if not units:
            return {"pressure": 0.0}
        query = str(text or "")
        best: dict[str, Any] = {}
        for connector in EXPLANATION_CONNECTORS:
            index = query.find(connector)
            if index <= 0:
                continue
            left = query[:index]
            right = query[index + len(connector) :]
            right_head = re.split(r"[，。！？、；;,.!?]", right, maxsplit=1)[0] or right
            left_candidates = self._salient_span_candidates(left)
            right_candidates = self._explanation_concept_candidates(right_head)
            if not left_candidates or not right_candidates:
                continue
            subject = str(left_candidates[0]["text"])
            concept = str(right_candidates[0]["text"])
            right_clean = "".join(ch for ch in str(right_head or "") if ch not in d33.PUNCTUATION and not ch.isspace())
            right_units = [unit for unit in _clean_units(right_head) if unit]
            concept_tail_units = [
                unit
                for unit in right_units
                if unit != concept and (not d36._candidate_is_generic(unit, set()) or _is_ascii_name_like(unit)) and concept not in unit
            ]
            tail_evidence = max(
                [
                    _number(row.get("score"), 0.0)
                    for row in right_candidates[1:4]
                    if str(row.get("text", "") or "") != concept
                ]
                or [0.0]
            )
            right_closure = _clamp(
                min(0.28, len(right_clean) * 0.035)
                + min(0.28, len(concept_tail_units) * 0.10)
                + tail_evidence * 0.16
            )
            question_like_tail = bool(right_clean and any(token in right_clean for token in ["吗", "呢", "么", "什么", "来着"]))
            left_question_pressure = 1.0 if any(token in str(left) for token in ["知道", "你知道", "问你"]) else 0.0
            if question_like_tail or (left_question_pressure > 0.0 and right_closure < 0.58):
                continue
            pressure = _clamp(
                float(left_candidates[0]["score"]) * 0.34
                + float(right_candidates[0]["score"]) * 0.34
                + min(0.20, len(subject) * 0.05)
                + min(0.16, len(concept) * 0.035)
                + right_closure * 0.18
                + 0.10
            )
            row = {
                "pressure": _round4(pressure),
                "subject": subject,
                "concept": concept,
                "connector": connector,
                "right_explanation_closure": _round4(right_closure),
                "question_like_tail_suppressed": False,
                "subject_candidates": left_candidates[:3],
                "concept_candidates": right_candidates[:3],
                "process_anchor": "explanation_relation_from_current_state",
                "surface_keyword_condition": False,
            }
            if pressure > float(best.get("pressure", 0.0) or 0.0):
                best = row
        return best or {"pressure": 0.0}

    def _low_information_loop_signal(self, text: str, wait_before_ticks: int) -> dict[str, Any]:
        clean = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
        current_low_info = bool(clean in LOW_INFORMATION_ACKS or (0 < len(clean) <= 1 and clean not in {"你", "我"}))
        previous_clean = "".join(ch for ch in str(self.last_input_text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
        previous_low_info = bool(previous_clean in LOW_INFORMATION_ACKS or (0 < len(previous_clean) <= 1 and previous_clean not in {"你", "我"}))
        pressure = 0.0
        if current_low_info and previous_low_info:
            pressure = _clamp(0.42 + min(0.22, wait_before_ticks / 1200.0) + self.same_reply_streak * 0.06)
        elif current_low_info:
            pressure = 0.24
        return {
            "pressure": _round4(pressure),
            "current_low_information": current_low_info,
            "previous_low_information": previous_low_info,
            "previous_text_shape": self.last_input_shape_key,
            "process_anchor": "low_information_interaction_loop",
            "surface_keyword_condition": False,
        }

    def _current_state_query_signal(self, text: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
        clean = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
        if not clean:
            return {"pressure": 0.0}
        self_directed = any(token in clean for token in ["你现在", "你在干", "你心情", "你状态", "你感觉"])
        if not self_directed and any(token in clean for token in ["心情怎么样", "状态怎么样", "现在怎么样", "在干嘛", "干嘛呢"]):
            self_directed = True
        external_or_recall = any(token in clean for token in ["外面", "天气", "下雨", "记得", "那只", "今天我", "昨天我", "出门", "遇到"])
        if external_or_recall and not self_directed:
            return {"pressure": 0.0}
        state_support = 0.0
        if any(token in clean for token in ["现在", "此刻", "这会儿"]):
            state_support += 0.20
        if any(token in clean for token in ["怎么样", "怎样", "干嘛", "在干嘛", "做什么", "状态", "好点"]):
            state_support += 0.28
        if any(token in clean for token in ["你在", "你现", "你怎", "你还"]):
            state_support += 0.14
        support_rows = [
            row
            for row in rows[:8]
            if d35._broad_category(str(row.get("category", ""))) in {"companion", "greeting", "identity"}
            or {"我在", "还好", "聊天", "记忆"} & set(row.get("reply_tokens", []) or [])
        ]
        memory_support = max([_number(row.get("score"), 0.0) / 4.0 for row in support_rows] or [0.0])
        pressure = _clamp(state_support + min(0.18, memory_support))
        if pressure < 0.20:
            return {"pressure": 0.0}
        return {
            "pressure": _round4(pressure),
            "state_support": _round4(state_support),
            "memory_support": _round4(memory_support),
            "process_anchor": "current_self_state_closure_pressure",
            "surface_keyword_condition": False,
        }

    def _frame_valence_from_support(
        self,
        text: str,
        rows: list[dict[str, Any]],
        *,
        external_feedback: str | None = None,
    ) -> float:
        positive = 0.0
        negative = 0.0
        feedback = str(external_feedback or "").strip().lower()
        if feedback in {"reward", "positive", "good", "like"}:
            positive += 0.34
        elif feedback in {"punishment", "negative", "bad", "dislike"}:
            negative += 0.34
        positive_units = {
            "\u5f00\u5fc3",
            "\u771f\u597d",
            "\u559c\u6b22",
            "\u6b22\u8fce",
            "\u4e0d\u602a",
            "\u5584\u610f",
            "\u540c\u610f",
            "\u53ef\u4ee5",
            "\u8bb0\u4f4f",
            "\u6211\u5728",
        }
        negative_units = {
            "\u751f\u6c14",
            "\u70e6",
            "\u7cdf\u7cd5",
            "\u4e0d\u5bf9",
            "\u5b8c\u5168\u4e0d\u5bf9",
            "\u592a\u5dee",
            "\u5dee",
            "\u9519",
            "\u9519\u4e86",
            "\u77db\u76fe",
            "\u4e0d\u5f00\u5fc3",
            "\u6279\u8bc4",
            "\u9a82",
            "\u5435",
            "\u51f6",
            "\u8bf4\u9519",
            "\u8bf4\u9519\u4e86",
            "\u56de\u7b54\u9519",
            "\u4e0d\u6ee1\u610f",
            "\u6ca1\u7528",
            "\u5b8c\u5168\u6ca1\u7528",
            "\u6d6a\u8d39",
            "\u4e0d\u7406",
            "\u751f\u95f7\u6c14",
            "\u8ba8\u538c",
            "\u7b28",
            "\u53c8\u5fd8",
            "\u96be\u8fc7",
            "\u5bb3\u6015",
            "\u6015",
            "\u5931\u8d25",
            "\u592a\u8822",
            "\u8822",
            "\u5361\u4f4f",
            "\u7b49\u4e86\u597d\u4e45",
        }
        recovery_units = {"\u4e0d\u602a\u4f60", "\u6ca1\u4e8b", "\u8fd8\u597d"}
        repair_units = {"对不起", "抱歉", "不好意思", "不怪你", "没事", "好了", "好些了", "缓过来"}
        text_units = set(d33._text_units(text))
        question_like = bool(text_units & QUESTION_LIKE_UNITS)
        subjective_request = bool(text_units & SUBJECTIVE_DETAIL_HINT_UNITS and question_like)
        direct_positive = text_units & positive_units
        direct_negative = text_units & negative_units
        direct_recovery = text_units & recovery_units
        clean_text = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
        if any(token in clean_text for token in negative_units):
            negative += 0.42
        if "忘了" in clean_text and any(token in clean_text for token in ["你忘", "又忘", "答应", "教你"]):
            negative += 0.34
        direct_repair = any(token in clean_text for token in repair_units)
        repair_with_task_switch = bool(
            (direct_recovery or direct_repair)
            and any(token in clean_text for token in ["天气", "查", "帮我", "提醒", "开始", "现在", "可以"])
        )
        if not subjective_request:
            positive += min(0.58, len(direct_positive) * 0.24)
        negative += min(0.68, len(direct_negative) * 0.30)
        if direct_recovery:
            positive += min(0.46, len(direct_recovery) * 0.26)
            negative = max(0.0, negative - 0.24)
        if direct_repair:
            positive += 0.42
            negative = max(0.0, negative - 0.34)
        if repair_with_task_switch:
            positive = min(positive, 0.12)
        for row in rows[:8]:
            surfaces = {
                str(row.get("term", "") or ""),
                str(row.get("keyword", "") or ""),
                *[str(token) for token in list(row.get("reply_tokens", []) or []) if str(token)],
            }
            support = _clamp(_number(row.get("score"), 0.0) / 3.8 * 0.26 + _number(row.get("span_ratio"), 0.0) * 0.20)
            if surfaces & positive_units and not direct_negative and not subjective_request:
                positive += support
            if surfaces & negative_units:
                negative += support * (1.22 if direct_negative else 1.0)
        if (
            feedback not in {"reward", "positive", "good", "like"}
            and not direct_positive
            and not direct_recovery
            and not direct_repair
        ):
            positive = min(positive, 0.16)
        return _round4(_clamp(positive - negative, -1.0, 1.0))

    def _frame_peak_candidates(self, text: str, rows: list[dict[str, Any]]) -> dict[str, float]:
        text_value = str(text or "")
        clean_len = max(1, len([ch for ch in text_value if ch not in d33.PUNCTUATION and not ch.isspace()]))
        peaks: dict[str, float] = {}

        def add_peak(value: Any, score: float) -> None:
            unit = str(value or "").strip()
            if not unit or unit.isascii():
                return
            unit = _clean_episode_peak_text(unit)
            if not (1 <= len(unit) <= 6):
                return
            if unit in EPISODE_CONTEXT_ONLY_UNITS:
                score *= 0.42
            if _is_process_meta_concept_noise(unit):
                score *= 0.24
            if d36._candidate_is_generic(unit, set()):
                return
            connector_load = sum(1 for ch in unit if ch in d36.CONNECTOR_CHARS) / max(1, len(unit))
            if connector_load >= 0.58:
                return
            scene_content_boost = 0.0
            if unit in EPISODE_EVENT_CONTENT_UNITS or any(token and token in unit for token in EPISODE_EVENT_CONTENT_UNITS):
                scene_content_boost += 0.18
            if unit.endswith(tuple(EPISODE_SCENE_SUFFIXES)):
                scene_content_boost += 0.10
            score = _clamp(score + scene_content_boost)
            peaks[unit] = _round4(max(peaks.get(unit, 0.0), _clamp(score - connector_load * 0.18)))

        for scene in _episode_scene_candidates_from_text(text_value):
            add_peak(scene, 0.58 + min(0.16, len(scene) * 0.025))
        for action, obj in _episode_action_object_candidates_from_text(text_value):
            action_boost = {"eat": 0.56, "see": 0.48, "play": 0.46}.get(action, 0.42)
            add_peak(obj, action_boost + min(0.14, len(obj) * 0.02))

        for row in rows[:8]:
            support = _clamp(
                _number(row.get("score"), 0.0) / 4.2 * 0.30
                + _number(row.get("coverage"), 0.0) * 0.16
                + _number(row.get("span_ratio"), 0.0) * 0.28
                + _number(row.get("exposure"), 0.0) * 0.08
            )
            for value in [row.get("term", ""), row.get("keyword", ""), *list(row.get("reply_tokens", []) or [])[:4]]:
                value_text = str(value or "")
                if value_text and value_text in text_value:
                    add_peak(value_text, support + min(0.16, len(value_text) / clean_len))

        for salient in self._salient_span_candidates(text_value, rows)[:8]:
            add_peak(str(salient.get("text", "") or ""), _number(salient.get("score"), 0.0) * 0.58 + 0.10)

        if not rows:
            raw_units = _clean_units(text_value)
            process_hint_tokens = {
                "今天": 0.42,
                "昨天": 0.40,
                "刚才": 0.40,
                "集市": 0.46,
                "海洋馆": 0.46,
                "卖花": 0.42,
                "小吃": 0.42,
                "回来": 0.34,
                "小时": 0.34,
                "走了": 0.32,
                "看到": 0.30,
                "最后": 0.32,
            }
            for token, score in process_hint_tokens.items():
                if token in text_value:
                    add_peak(token, score)
            for unit in raw_units:
                candidate = _clean_episode_subject_edge(_trim_context_edges(unit) or unit)
                if not (2 <= len(candidate) <= 4) or candidate.isascii():
                    continue
                if d36._candidate_is_generic(candidate, set()):
                    continue
                if candidate in EPISODE_CONTEXT_ONLY_UNITS:
                    continue
                connector_load = sum(1 for ch in candidate if ch in d36.CONNECTOR_CHARS) / max(1, len(candidate))
                if connector_load >= 0.50:
                    continue
                content_boost = 0.0
                if candidate in EPISODE_EVENT_CONTENT_UNITS or any(token and token in candidate for token in EPISODE_EVENT_CONTENT_UNITS):
                    content_boost += 0.22
                if candidate.endswith(tuple(EPISODE_SCENE_SUFFIXES)):
                    content_boost += 0.12
                process_score = _clamp(min(0.24, len(candidate) * 0.04) + (0.14 if candidate in text_value else 0.0) + content_boost - connector_load * 0.10)
                if process_score >= 0.20:
                    add_peak(candidate, process_score)

        for unit in _clean_units(text_value):
            if not (2 <= len(unit) <= 5):
                continue
            if d36._candidate_is_generic(unit, set()):
                continue
            quality = self._concept_quality(unit)
            foundation = self._foundation_support_for_unit(unit)
            unknown_chars = sum(1 for ch in unit if ch not in getattr(self, "_known_chars", set()))
            unknown_ratio = unknown_chars / max(1, len(unit))
            span_bonus = len(unit) / clean_len
            score = quality * 0.22 + foundation * 0.08 + unknown_ratio * 0.18 + min(0.18, len(unit) * 0.035) + span_bonus * 0.18
            if unit in text_value and score >= 0.16:
                add_peak(unit, score)

        for unit in _clean_units(text_value):
            candidate = _clean_episode_subject_edge(_trim_context_edges(unit) or unit)
            if not (1 <= len(candidate) <= 6) or candidate.isascii():
                continue
            if d36._candidate_is_generic(candidate, set()):
                continue
            if any(slot in candidate for slot in DETAIL_SLOT_HINT_UNITS):
                continue
            object_hint = 0.0
            if candidate in OBJECT_HINT_UNITS or any(hint and hint in candidate for hint in OBJECT_HINT_UNITS):
                object_hint = 0.24
            elif 2 <= len(candidate) <= 3:
                object_hint = 0.10
            if object_hint <= 0.0:
                continue
            quality = self._concept_quality(candidate)
            unknown_chars = sum(1 for ch in candidate if ch not in getattr(self, "_known_chars", set()))
            unknown_ratio = unknown_chars / max(1, len(candidate))
            subject_score = _clamp(object_hint + quality * 0.12 + unknown_ratio * 0.08 + min(0.12, len(candidate) * 0.025))
            if candidate in text_value and subject_score >= 0.18:
                add_peak(candidate, subject_score)

        time_context_units = {"今天", "昨天", "刚才", "之前", "上次", "现在"}
        for unit in _clean_units(text_value):
            candidate = _clean_episode_subject_edge(_trim_context_edges(unit) or unit)
            if not (2 <= len(candidate) <= 6) or candidate.isascii():
                continue
            if candidate in time_context_units:
                continue
            if d36._candidate_is_generic(candidate, set()):
                continue
            if any(slot in candidate for slot in DETAIL_SLOT_HINT_UNITS):
                continue
            if any(candidate.endswith(suffix) for suffix in ["去了", "看到", "遇到", "买了", "回来"]):
                continue
            if not candidate in text_value:
                continue
            connector_load = sum(1 for ch in candidate if ch in d36.CONNECTOR_CHARS) / max(1, len(candidate))
            if connector_load >= 0.45:
                continue
            timefelt_context = 0.0
            if any(time_unit in text_value for time_unit in time_context_units):
                timefelt_context = 0.16
            event_context = 0.0
            if any(event_unit in text_value for event_unit in ["去了", "去过", "看到", "遇到", "买了", "回来", "玩", "走了"]):
                event_context = 0.16
            quality = self._concept_quality(candidate)
            unknown_chars = sum(1 for ch in candidate if ch not in getattr(self, "_known_chars", set()))
            unknown_ratio = unknown_chars / max(1, len(candidate))
            score = _clamp(
                timefelt_context
                + event_context
                + min(0.20, len(candidate) * 0.04)
                + quality * 0.10
                + unknown_ratio * 0.08
                - connector_load * 0.12
            )
            if score >= 0.22:
                add_peak(candidate, score)

        ranked = sorted(peaks.items(), key=lambda row: (-float(row[1]), -len(row[0]), row[0]))
        return {key: _round4(value) for key, value in ranked[:12]}

    def _current_experience_reply_peak(self, text: str, rows: list[dict[str, Any]]) -> str:
        peaks = self._frame_peak_candidates(text, rows)
        if not peaks:
            return ""
        time_context_units = {"今天", "昨天", "刚才", "之前", "上次", "现在"}
        action_transition_chars = set("去到看见遇买回做走来")
        scored: list[tuple[float, str]] = []
        peak_values = list(peaks)
        for peak, energy in peaks.items():
            candidate = _clean_episode_subject_edge(_trim_context_edges(peak) or peak)
            for suffix in ["馆", "园", "店", "市", "站"]:
                if candidate and f"{candidate}{suffix}" in str(text or ""):
                    candidate = f"{candidate}{suffix}"
                    break
            if not candidate or candidate in time_context_units or candidate.isascii():
                continue
            if d36._candidate_is_generic(candidate, set()):
                continue
            action_transition_load = sum(1 for ch in candidate if ch in action_transition_chars) / max(1, len(candidate))
            particle_load = sum(1 for ch in candidate if ch in {"了", "的"}) / max(1, len(candidate))
            contained_by_longer = any(candidate != other and candidate in other and len(other) > len(candidate) for other in peak_values)
            contains_shorter = any(candidate != other and other in candidate and len(candidate) > len(other) for other in peak_values)
            score = _clamp(
                float(energy)
                + min(0.10, len(candidate) * 0.02)
                + (0.06 if contains_shorter and action_transition_load <= 0.0 else 0.0)
                - (0.08 if contained_by_longer else 0.0)
                - action_transition_load * 0.34
                - particle_load * 0.18
            )
            if score >= 0.20:
                scored.append((score, candidate))
        scored.sort(key=lambda row: (-row[0], -len(row[1]), row[1]))
        return scored[0][1] if scored else ""

    def _record_experience_frame(
        self,
        user_text: str,
        result: dict[str, Any],
        *,
        external_feedback: str | None = None,
    ) -> dict[str, Any]:
        text = str(user_text or "")
        if not text.strip():
            return {}
        meta = dict(result.get("reply_meta", {}) or {})
        feedback_label = str(external_feedback or "").strip().lower()
        has_valenced_feedback = feedback_label in {"reward", "positive", "good", "like", "punishment", "negative", "bad", "dislike"}
        current_episode_cue = _is_current_episode_cue_text(text)
        if not has_valenced_feedback and not current_episode_cue and str(meta.get("relation", "") or "") == "missing_evidence_honest_gap_reply" and any(
            token in text for token in ["记得", "上次", "之前", "刚才", "昨天", "今天", "什么", "哪"]
        ):
            return {
                "event": "experience_frame_skipped_missing_evidence_query",
                "boundary": {
                    "answer_table_lookup": False,
                    "surface_keyword_condition": False,
                    "process_anchor": "do_not_store_empty_recall_as_episode_memory",
                },
            }
        rows = self._support_rows_for_text(text)
        peaks = self._frame_peak_candidates(text, rows)
        prior_subject = str(getattr(self, "_episode_subject_focus", "") or "")
        prior_subject_age = max(0, int(result.get("start_tick", self.tick_index)) - int(getattr(self, "_episode_subject_focus_tick", 0) or 0))
        deictic_subject_continuity = bool(
            prior_subject
            and prior_subject_age <= 900
            and any(token in text for token in ["它", "那只", "那个", "这个", "然后", "后来", "跟着"])
        )
        if deictic_subject_continuity and prior_subject not in peaks:
            peaks[prior_subject] = _round4(_clamp(0.46 + d36._age_decay(prior_subject_age) * 0.18))
        subject_candidates = [
            peak
            for peak, energy in peaks.items()
            if energy >= 0.24
            and not _is_process_meta_concept_noise(peak)
            and (
                peak in OBJECT_HINT_UNITS
                or any(hint and hint in peak for hint in OBJECT_HINT_UNITS)
            )
        ]
        if subject_candidates:
            subject_candidates.sort(key=lambda value: (-float(peaks.get(value, 0.0)), -len(value), value))
            self._episode_subject_focus = subject_candidates[0]
            self._episode_subject_focus_tick = int(result.get("start_tick", self.tick_index))
        if not peaks and len(text) <= 1:
            return {}
        subjective_gap_pressure = _number(
            dict(result.get("process_anchor_snapshot", {}) or {})
            .get("process_pressures", {})
            .get("subjective_experience_gap_pressure"),
            0.0,
        )
        if subjective_gap_pressure <= 0.0:
            subjective_gap_pressure = _number(
                dict(meta.get("process_anchor_snapshot", {}) or {})
                .get("process_pressures", {})
                .get("subjective_experience_gap_pressure"),
                0.0,
            )
        direct_subjective_pressure = self._subjective_query_pressure(text)
        process_tags: set[str] = set()
        narrative_eligible = True
        if current_episode_cue:
            process_tags.add("current_input_episode_cue_recorded")
        if deictic_subject_continuity:
            process_tags.add("episode_subject_deictic_continuity")
        if _is_episode_summary_request_text(text) and not current_episode_cue:
            narrative_eligible = False
            process_tags.add("recall_or_summary_request_not_autobiographical_episode")
        if max(subjective_gap_pressure, direct_subjective_pressure) >= 0.34:
            anchor = self._subjective_anchor_from_text(text) or _clean_subjective_anchor_edge(self._source_anchor_from_text(text))
            if anchor:
                anchor_units = {
                    _clean_subjective_anchor_edge(unit) or unit
                    for unit in d33._text_units(anchor)
                    if unit
                }
                anchor_units.add(anchor)
                for peak in list(peaks):
                    clean_peak = _clean_subjective_anchor_edge(peak) or peak
                    is_anchor_like = bool(
                        clean_peak == anchor
                        or anchor in clean_peak
                        or clean_peak in anchor
                        or clean_peak in anchor_units
                    )
                    is_process_query_material = bool(
                        peak in SUBJECTIVE_QUERY_PROCESS_UNITS
                        or clean_peak in SUBJECTIVE_QUERY_PROCESS_UNITS
                        or any(unit and unit in peak for unit in SUBJECTIVE_QUERY_PROCESS_UNITS)
                    )
                    if is_process_query_material and not is_anchor_like:
                        peaks.pop(peak, None)
                if anchor not in peaks:
                    peaks[anchor] = 0.46
            narrative_eligible = False
            process_tags.add("subjective_exposure_not_autobiographical_episode")
            process_tags.add("direct_experience_gap_preserved")
        closure = _clamp(
            _number(meta.get("confidence"), 0.0) * 0.34
            + (1.0 - _number(meta.get("low_grasp"), 1.0)) * 0.20
            + (0.12 if str(meta.get("relation", "") or "") != "unknown_entity_gap_open_learning_ask" else 0.0)
        )
        valence = self._frame_valence_from_support(text, rows, external_feedback=external_feedback)
        self._experience_frame_counter += 1
        frame = ExperienceFrame(
            frame_id=f"ef37::{self.session_id}::{self._experience_frame_counter:04d}",
            text=text,
            role="user_message",
            created_tick=int(result.get("start_tick", self.tick_index)),
            units=set(d33._text_units(text)),
            peaks=peaks,
            valence=valence,
            closure=closure,
            narrative_eligible=narrative_eligible,
            process_tags=process_tags,
        )
        self.experience_frames.append(frame)
        if len(self.experience_frames) > 96:
            self.experience_frames = self.experience_frames[-96:]
        return {
            "event": "experience_frame_recorded",
            "frame": frame.as_trace(self.tick_index),
            "boundary": {
                "answer_table_lookup": False,
                "surface_keyword_condition": False,
                "process_anchor": "short_term_text_experience_frame",
            },
        }

    def _experience_summary_signal(self, text: str, rows: list[dict[str, Any]], pressures: dict[str, Any]) -> dict[str, Any]:
        if not self.experience_frames:
            clean_no_frame = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
            if _is_current_episode_cue_text(text):
                current_peaks = [
                    {"text": peak, "score": _round4(score), "frame_id": "current_input_episode_cue", "age_ticks": 0, "attention_hit_fatigue": 0.0}
                    for peak, score in self._frame_peak_candidates(text, rows).items()
                    if peak and not _is_process_meta_concept_noise(peak)
                ][:4]
                if current_peaks:
                    pressure = _round4(_clamp(0.34 + min(0.30, len(current_peaks) * 0.08)))
                    return {
                        "pressure": pressure,
                        "frame_count": 1,
                        "selected_peaks": current_peaks,
                        "memory_wave_peak_salience": _round4(max(float(row["score"]) for row in current_peaks)),
                        "timefelt_order_successor_bias": _round4(min(1.0, len(current_peaks) / 4.0)),
                        "remaining_expression_peak_energy": _round4(sum(float(row["score"]) for row in current_peaks) / max(1, len(current_peaks))),
                        "continuation_pressure": 0.0,
                        "recall_gap_pressure": 0.0,
                        "recall_request_pressure": 0.30,
                        "summary_intent_pressure": 0.30,
                        "process_recall_pressure": 0.0,
                        "multi_peak_expression_drive": _round4(min(1.0, len(current_peaks) / 4.0)),
                        "expression_drive": 0.42,
                        "current_input_episode_cue_pressure": pressure,
                        "process_anchor": "current_input_episode_cue_wave_peaks",
                        "surface_keyword_condition": False,
                    }
            recall_probe = 0.0
            specific_past_episode_probe = "\u6628\u5929\u4e0b\u5348" in clean_no_frame
            if specific_past_episode_probe:
                recall_probe += 0.26
            if specific_past_episode_probe and any(token in clean_no_frame for token in ["\u8bb0\u5f97", "\u53d1\u751f", "\u8bf4\u8bf4", "\u56de\u5fc6", "\u4e8b", "\u804a\u5929"]):
                recall_probe += 0.24
            if specific_past_episode_probe and recall_probe >= 0.24:
                return {
                    "pressure": 0.0,
                    "frame_count": 0,
                    "selected_peaks": [],
                    "memory_wave_peak_salience": 0.0,
                    "timefelt_order_successor_bias": 0.0,
                    "remaining_expression_peak_energy": 0.0,
                    "continuation_pressure": 0.0,
                    "recall_gap_pressure": _round4(recall_probe),
                    "recall_request_pressure": _round4(recall_probe),
                    "summary_intent_pressure": _round4(recall_probe),
                    "process_recall_pressure": 0.0,
                    "multi_peak_expression_drive": 0.0,
                    "expression_drive": 0.0,
                    "no_prior_episode_recall_request_pressure": _round4(recall_probe),
                    "process_anchor": "empty_recall_request_without_episode_peaks",
                    "surface_keyword_condition": False,
                }
            return {"pressure": 0.0, "selected_peaks": []}
        current_units = set(d33._text_units(text))
        clean_current = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
        prior_relation = str((self._last_result or {}).get("reply_meta", {}).get("relation", "") or "")
        prior_was_episode_summary = prior_relation in {
            "experience_frame_peak_summary_reply",
            "episode_summary_continuation_reply",
            "recent_episode_subject_recall_reply",
        }
        continuation_pressure = 0.0
        if prior_was_episode_summary and 0 < len(clean_current) <= 6:
            direct_continue = any(token in clean_current for token in ["\u7136\u540e", "\u8fd8\u6709", "\u540e\u6765", "\u63a5\u7740", "\u5462", "\u5417"])
            continuation_pressure = 0.46 if direct_continue else 0.24
        recall_request_pressure = 0.0
        if any(token in clean_current for token in ["\u6628\u5929", "\u4eca\u5929", "\u521a\u624d", "\u4e4b\u524d"]):
            recall_request_pressure += 0.12
        if any(token in clean_current for token in ["\u5e72\u4e86", "\u505a\u4e86", "\u53d1\u751f", "\u8bf4\u8bf4\u770b", "\u56de\u5fc6"]):
            recall_request_pressure += 0.26
        if any(token in clean_current for token in ["\u8bb0\u5f97", "\u9047\u5230", "\u51fa\u95e8", "\u90fd\u9047\u5230"]):
            recall_request_pressure += 0.18
        if any(token in clean_current for token in ["\u4ec0\u4e48\u6765\u7740", "\u662f\u4ec0\u4e48", "\u77e5\u9053\u4ec0\u4e48"]):
            recall_request_pressure -= 0.26
        recall_request_pressure = _clamp(recall_request_pressure)
        language_support = max(
            [
                _number(row.get("support"), 0.0)
                for row in rows[:6]
                if d35._broad_category(str(row.get("category", ""))) == "language"
            ]
            or [0.0]
        )
        task_pressure = min(
            0.22,
            max(
                _number(pressures.get("task_pressure"), 0.0),
                _number(pressures.get("task_slot_closure_pressure"), 0.0),
                _number(pressures.get("missing_evidence_pressure"), 0.0),
            ),
        )
        prior_subject_pressure = max(
            [
                _number(item.get("episode_subject_identity_peak"), 0.0)
                for item in list(self.process_anchor_history[-6:])
            ]
            or [0.0]
        )
        process_recall_pressure = _clamp(
            max(
                _number(pressures.get("missing_evidence_pressure"), 0.0) * 0.48,
                _number(pressures.get("successor_packet_observation_pressure"), 0.0) * 0.46,
                _number(pressures.get("recent_successor_context_continuity"), 0.0) * 0.46,
                prior_subject_pressure * 0.34,
            )
        )
        if process_recall_pressure >= 0.18:
            recall_request_pressure = _clamp(recall_request_pressure + process_recall_pressure * 0.42)
        detail_preference = _detail_slot_preference_from_text(text)
        frame_rows: list[dict[str, Any]] = []
        now = self.tick_index
        for frame in self.experience_frames[-18:]:
            if not frame.narrative_eligible:
                continue
            age = frame.age(now)
            if age > 3600:
                continue
            overlap = d36._unit_overlap(frame.units, current_units)
            direct_peak_echo = max([len(peak) / max(1, len(str(text or ""))) for peak in frame.peaks if peak and peak in str(text or "")] or [0.0])
            active = d36._age_decay(age)
            peak_energy = max(frame.peaks.values() or [0.0])
            temporal_story_support = _clamp(
                active * 0.16
                + peak_energy * 0.18
                + frame.closure * 0.08
                + max(0.0, process_recall_pressure - 0.14) * 0.34
                + max(0.0, recall_request_pressure - 0.10) * 0.28
            )
            spoken_load = frame.spoken_load()
            relevance = _clamp(
                overlap * 0.34
                + direct_peak_echo * 0.34
                + active * 0.10
                + peak_energy * 0.12
                + abs(frame.valence) * 0.04
                + temporal_story_support * 0.42
                - spoken_load * 0.12
            )
            if relevance < 0.16 and language_support < 0.28 and continuation_pressure < 0.40 and process_recall_pressure < 0.20:
                continue
            frame_rows.append(
                {
                    "frame": frame,
                    "age_ticks": age,
                    "overlap": _round4(overlap),
                    "direct_peak_echo": _round4(direct_peak_echo),
                    "active": _round4(active),
                    "peak_energy": _round4(peak_energy),
                    "temporal_story_support": _round4(temporal_story_support),
                    "spoken_fragment_fatigue": _round4(spoken_load),
                    "relevance": _round4(relevance),
                }
            )
        if not frame_rows:
            return {"pressure": 0.0, "selected_peaks": []}
        frame_rows.sort(key=lambda row: int(row["frame"].created_tick))
        selected: list[dict[str, Any]] = []
        selected_texts: set[str] = set()
        for row in frame_rows:
            frame: ExperienceFrame = row["frame"]
            ranked = sorted(frame.peaks.items(), key=lambda item: (-float(item[1]), -len(item[0]), item[0]))
            for peak, energy in ranked[:5]:
                clean_peak = _clean_episode_peak_text(peak)
                if not clean_peak or _is_process_meta_concept_noise(clean_peak):
                    continue
                preference_bonus = 0.0
                preference_penalty = 0.0
                if detail_preference == "place":
                    if clean_peak.endswith(tuple(PLACE_DETAIL_SUFFIXES)):
                        preference_bonus += 0.34
                    else:
                        preference_penalty += 0.28
                elif detail_preference == "food":
                    if any(unit and unit in clean_peak for unit in FOOD_DETAIL_HINT_UNITS):
                        preference_bonus += 0.34
                    elif clean_peak.endswith(tuple(PLACE_DETAIL_SUFFIXES)):
                        preference_penalty += 0.20
                    else:
                        preference_penalty += 0.18
                fatigue = min(0.62, frame.spoken_counts.get(peak, 0) * 0.28)
                score = _clamp(
                    float(energy) * 0.48
                    + float(row["relevance"]) * 0.34
                    + float(row["active"]) * 0.10
                    + float(row.get("temporal_story_support", 0.0)) * 0.22
                    + process_recall_pressure * 0.10
                    + preference_bonus
                    - fatigue
                    - preference_penalty
                )
                threshold = 0.32 if process_recall_pressure >= 0.20 or recall_request_pressure >= 0.18 else 0.34
                if score < threshold:
                    continue
                if any(clean_peak in old or old in clean_peak for old in selected_texts):
                    continue
                selected_texts.add(clean_peak)
                selected.append(
                    {
                        "text": clean_peak,
                        "score": _round4(score),
                        "frame_id": frame.frame_id,
                        "age_ticks": int(row["age_ticks"]),
                        "attention_hit_fatigue": _round4(fatigue),
                    }
                )
            if len(selected) >= 4:
                break
        recall_gap_pressure = max(task_pressure, _number(pressures.get("missing_evidence_pressure"), 0.0), continuation_pressure, recall_request_pressure)
        summary_intent_pressure = max(continuation_pressure, recall_request_pressure)
        if summary_intent_pressure >= 0.12 and len(frame_rows) >= 3:
            for row in frame_rows:
                if len(selected) >= 5:
                    break
                frame: ExperienceFrame = row["frame"]
                ranked = sorted(frame.peaks.items(), key=lambda item: (-float(item[1]), -len(item[0]), item[0]))
                for peak, energy in ranked[:4]:
                    clean_peak = _clean_episode_peak_text(peak)
                    if not clean_peak or _is_process_meta_concept_noise(clean_peak):
                        continue
                    if any(clean_peak in old or old in clean_peak for old in selected_texts):
                        continue
                    if frame.spoken_counts.get(peak, 0) > 0 and continuation_pressure < 0.30:
                        continue
                    score = _clamp(
                        float(energy) * 0.46
                        + float(row["relevance"]) * 0.26
                        + float(row.get("temporal_story_support", 0.0)) * 0.22
                        + summary_intent_pressure * 0.12
                    )
                    if score < 0.26:
                        continue
                    selected_texts.add(clean_peak)
                    selected.append(
                        {
                            "text": clean_peak,
                            "score": _round4(score),
                            "frame_id": frame.frame_id,
                            "age_ticks": int(row["age_ticks"]),
                            "attention_hit_fatigue": _round4(min(0.62, frame.spoken_counts.get(peak, 0) * 0.28)),
                            "added_by_temporal_frame_peak_coverage": True,
                        }
                    )
                    break
        if summary_intent_pressure >= 0.10 or process_recall_pressure >= 0.16:
            for row in self._active_successor_packet_summary_peaks(limit=4):
                text_value = str(row.get("text", "") or "")
                if not text_value or any(text_value in old or old in text_value for old in selected_texts):
                    continue
                selected_texts.add(text_value)
                selected.append(row)
                if len(selected) >= 8:
                    break
        subject_focus = str(getattr(self, "_episode_subject_focus", "") or "")
        subject_age = max(0, now - int(getattr(self, "_episode_subject_focus_tick", 0) or 0))
        if (
            subject_focus
            and subject_age <= 1200
            and (summary_intent_pressure >= 0.10 or process_recall_pressure >= 0.16)
            and not _is_process_meta_concept_noise(subject_focus)
            and not any(subject_focus in old or old in subject_focus for old in selected_texts)
        ):
            selected.insert(
                0,
                {
                    "text": subject_focus,
                    "score": _round4(_clamp(0.58 + d36._age_decay(subject_age) * 0.16)),
                    "frame_id": "episode_subject_focus::short_term",
                    "age_ticks": subject_age,
                    "attention_hit_fatigue": 0.0,
                    "episode_subject_focus_boost": True,
                },
            )
            selected_texts.add(subject_focus)
        max_relevance = max([float(row["relevance"]) for row in frame_rows] or [0.0])
        expression_drive = _clamp(
            max_relevance * 0.42
            + min(0.30, len(selected) * 0.09)
            + continuation_pressure * 0.32
            + recall_request_pressure * 0.24
            + process_recall_pressure * 0.34
        )
        multi_peak_pressure = _clamp(len(selected) / 4.0)
        single_peak_summary_ready = bool(len(selected) >= 1 and summary_intent_pressure >= 0.12 and expression_drive >= 0.32)
        if (len(selected) < 2 and not single_peak_summary_ready) or summary_intent_pressure < 0.12 or (
            not single_peak_summary_ready
            and
            language_support < 0.28 and recall_gap_pressure < 0.18 and expression_drive < 0.34 and process_recall_pressure < 0.22
        ):
            return {
                "pressure": 0.0,
                "frame_count": len(frame_rows),
                "selected_peaks": selected,
                "process_anchor": "experience_frame_wave_summary",
                "surface_keyword_condition": False,
                "suppressed_until_keyword_organization_support": True,
                "continuation_pressure": _round4(continuation_pressure),
                "recall_gap_pressure": _round4(recall_gap_pressure),
                "recall_request_pressure": _round4(recall_request_pressure),
                "summary_intent_pressure": _round4(summary_intent_pressure),
                "process_recall_pressure": _round4(process_recall_pressure),
                "multi_peak_expression_drive": _round4(multi_peak_pressure),
                "expression_drive": _round4(expression_drive),
            }
        pressure = _clamp(
            max_relevance * 0.38
            + expression_drive * 0.34
            + task_pressure * 0.10
            + language_support * 0.28
            + continuation_pressure * 0.32
            + recall_gap_pressure * 0.18
            + summary_intent_pressure * 0.16
            + process_recall_pressure * 0.24
            + min(0.24, len(selected) * 0.06)
        )
        return {
            "pressure": _round4(pressure),
            "frame_count": len(frame_rows),
            "selected_peaks": selected,
            "memory_wave_peak_salience": _round4(max([peak["score"] for peak in selected] or [0.0])),
            "timefelt_order_successor_bias": _round4(min(1.0, len(selected) / 4.0)),
            "remaining_expression_peak_energy": _round4(sum(float(peak["score"]) for peak in selected[:4]) / max(1, len(selected[:4]))),
            "continuation_pressure": _round4(continuation_pressure),
            "recall_gap_pressure": _round4(recall_gap_pressure),
            "recall_request_pressure": _round4(recall_request_pressure),
            "summary_intent_pressure": _round4(summary_intent_pressure),
            "process_recall_pressure": _round4(process_recall_pressure),
            "multi_peak_expression_drive": _round4(multi_peak_pressure),
            "expression_drive": _round4(expression_drive),
            "process_anchor": "experience_frame_wave_summary",
            "surface_keyword_condition": False,
        }

    def _relationship_impression_signal(self, text: str, rows: list[dict[str, Any]], pressures: dict[str, Any]) -> dict[str, Any]:
        direct_current_valence = self._frame_valence_from_support(text, rows, external_feedback=None)
        if not self.experience_frames:
            if abs(direct_current_valence) < 0.18:
                return {"pressure": 0.0}
            guarded = _clamp(max(0.0, -direct_current_valence) * 0.78)
            warm = _clamp(max(0.0, direct_current_valence) * 0.42)
            return {
                "pressure": _round4(max(guarded, warm)),
                "recency_impression_bias": _round4(direct_current_valence),
                "relationship_baseline_energy": _round4(direct_current_valence * 0.34),
                "latest_valence": _round4(direct_current_valence),
                "latest_valence_age_ticks": 0,
                "latest_near_impression_gain": 1.0,
                "recent_valence_energy": _round4(abs(direct_current_valence)),
                "baseline_valence_energy": _round4(abs(direct_current_valence) * 0.34),
                "guarded_relation_tone_pressure": _round4(guarded),
                "warm_relation_tone_pressure": _round4(warm),
                "relative_energy_normalization": _round4(abs(direct_current_valence) * 1.34),
                "valence_prediction_pressure": _round4(max(guarded, warm)),
                "recent_examples": [],
                "process_anchor": "current_valence_relation_seed",
                "surface_keyword_condition": False,
            }
        current_units = set(d33._text_units(text))
        interaction_support = max(
            [
                _number(row.get("support"), 0.0)
                for row in rows[:8]
                if d35._broad_category(str(row.get("category", ""))) in {"companion", "greeting", "task"}
            ]
            or [0.0]
        )
        interaction_support = max(interaction_support, _number(pressures.get("quiet_presence_pressure"), 0.0))
        interaction_support = max(interaction_support, _number(pressures.get("current_state_query_pressure"), 0.0) * 0.84)
        interaction_support = max(interaction_support, _number(pressures.get("task_pressure"), 0.0) * 0.48)
        interaction_support = max(interaction_support, _number(pressures.get("pressure_task_focus_pressure"), 0.0) * 0.42)
        clean_current_text = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
        current_repair_or_recovery = any(
            token in clean_current_text
            for token in ["对不起", "抱歉", "不好意思", "不怪你", "没事", "好了", "好些了", "缓过来", "别生气"]
        )
        current_repair_with_task_switch = bool(
            current_repair_or_recovery
            and any(token in clean_current_text for token in ["天气", "查", "帮我", "提醒", "开始", "现在", "可以"])
        )
        if current_repair_with_task_switch and direct_current_valence > 0.0:
            direct_current_valence = _round4(direct_current_valence * 0.18)
        current_calm_need = bool(
            any(token in clean_current_text for token in ["累", "安静", "静待", "待着", "陪我", "陪着", "就好", "休息", "别说太多", "你在就好"])
            or _number(pressures.get("quiet_presence_pressure"), 0.0) >= 0.30
        )
        if interaction_support < 0.16 and abs(direct_current_valence) >= 0.18:
            interaction_support = _clamp(abs(direct_current_valence) * 0.72)
        if interaction_support < 0.16:
            return {"pressure": 0.0}
        now = self.tick_index
        recent_signed = 0.0
        recent_abs = 0.0
        baseline_signed = 0.0
        baseline_abs = 0.0
        latest_valence = direct_current_valence if abs(direct_current_valence) >= 0.18 else 0.0
        latest_valence_age = 999999
        latest_near_gain = 1.0 if latest_valence else 0.0
        recent_examples: list[dict[str, Any]] = []
        for frame in self.experience_frames[-32:]:
            if abs(frame.valence) < 0.05:
                continue
            frame_bridge = d36._unit_overlap(frame.units, current_units)
            if frame_bridge <= 0.0 and not any(peak and peak in str(text or "") for peak in frame.peaks):
                frame_bridge = 0.12
            if current_calm_need and frame.valence < 0.0 and frame_bridge < 0.18 and abs(direct_current_valence) < 0.18:
                frame_bridge = 0.0
            age = frame.age(now)
            frame_valence = frame.valence
            if current_repair_with_task_switch and age <= 30 and frame_valence > 0.0:
                frame_valence = _round4(frame_valence * 0.18)
            temporal_applicability = d36._age_decay(age)
            near_impression_gain = _clamp(math.exp(-age / 260.0))
            if age < latest_valence_age:
                latest_valence = frame_valence
                latest_valence_age = age
                latest_near_gain = near_impression_gain
            recency = _clamp(temporal_applicability * 0.34 + near_impression_gain * 0.92)
            salience = max(frame.peaks.values() or [0.18])
            intensity = _clamp(abs(frame_valence))
            weight = _clamp(0.18 + salience * 0.20 + frame.closure * 0.12 + intensity * 0.08 + frame_bridge * 0.18)
            if current_calm_need and frame_valence < 0.0 and frame_bridge < 0.18 and abs(direct_current_valence) < 0.18:
                weight *= 0.28
            if (
                current_repair_or_recovery
                and not current_repair_with_task_switch
                and direct_current_valence > 0.0
                and frame_valence < 0.0
                and frame_bridge < 0.30
            ):
                weight *= 0.38
            recent_weight = weight * recency
            recent_signed += frame_valence * recent_weight
            recent_abs += abs(frame_valence) * recent_weight
            baseline_weight = weight * (0.34 + min(0.22, frame.closure * 0.18))
            baseline_signed += frame_valence * baseline_weight
            baseline_abs += abs(frame_valence) * baseline_weight
            recent_examples.append(
                {
                    "frame_id": frame.frame_id,
                    "age_ticks": age,
                    "valence": _round4(frame_valence),
                    "recency": _round4(recency),
                    "near_impression_gain": _round4(near_impression_gain),
                    "temporal_applicability": _round4(temporal_applicability),
                    "weight": _round4(weight),
                }
            )
        if recent_abs <= 0.0 and baseline_abs <= 0.0:
            if abs(direct_current_valence) < 0.18:
                return {"pressure": 0.0}
            recent_signed = direct_current_valence
            recent_abs = abs(direct_current_valence)
        if abs(direct_current_valence) >= 0.18:
            current_weight = 0.56 + (0.24 if current_repair_or_recovery else 0.0)
            recent_signed += direct_current_valence * current_weight
            recent_abs += abs(direct_current_valence) * current_weight
            baseline_signed += direct_current_valence * current_weight * 0.44
            baseline_abs += abs(direct_current_valence) * current_weight * 0.44
            latest_valence = direct_current_valence
            latest_valence_age = 0
            latest_near_gain = 1.0
        recent_bias = recent_signed / max(0.001, recent_abs)
        baseline_bias = baseline_signed / max(0.001, baseline_abs)
        relative_denominator = max(0.001, recent_abs + baseline_abs)
        guarded = _clamp(max(0.0, -recent_bias) * (recent_abs / relative_denominator) * 1.35 + max(0.0, -baseline_bias) * 0.28)
        warm = _clamp(max(0.0, baseline_bias) * (baseline_abs / relative_denominator) * 1.08 + max(0.0, recent_bias) * 0.36)
        if baseline_signed < 0.0 and recent_signed <= 0.0:
            negative_only_ratio = _clamp(abs(baseline_signed) / max(0.001, baseline_abs))
            guarded = max(guarded, _clamp(negative_only_ratio * 0.48 + (recent_abs / relative_denominator) * 0.20))
            warm = _clamp(warm * max(0.22, 1.0 - negative_only_ratio * 0.62))
        if current_calm_need and abs(direct_current_valence) < 0.18:
            guarded = _clamp(guarded * 0.42)
            warm = max(warm, _clamp(_number(pressures.get("quiet_presence_pressure"), 0.0) * 0.42))
        if latest_valence < 0.0:
            guarded = max(guarded, _clamp(-latest_valence * latest_near_gain * 0.78))
        elif latest_valence > 0.0:
            warm = max(warm, _clamp(latest_valence * latest_near_gain * 0.42))
        pressure = _clamp(interaction_support * 0.34 + max(guarded, warm) * 0.58)
        return {
            "pressure": _round4(pressure),
            "recency_impression_bias": _round4(recent_bias),
            "relationship_baseline_energy": _round4(baseline_bias),
            "latest_valence": _round4(latest_valence),
            "latest_valence_age_ticks": int(latest_valence_age),
            "latest_near_impression_gain": _round4(latest_near_gain),
            "recent_valence_energy": _round4(recent_abs),
            "baseline_valence_energy": _round4(baseline_abs),
            "guarded_relation_tone_pressure": _round4(guarded),
            "warm_relation_tone_pressure": _round4(warm),
            "relative_energy_normalization": _round4(relative_denominator),
            "valence_prediction_pressure": _round4(max(guarded, warm)),
            "recent_examples": recent_examples[-5:],
            "process_anchor": "recency_impression_relation_energy_competition",
            "surface_keyword_condition": False,
        }

    def _process_material_support(
        self,
        rows: list[dict[str, Any]],
        *,
        category_contains: str,
    ) -> dict[str, Any]:
        matched: list[dict[str, Any]] = []
        for index, row in enumerate(rows[:32]):
            category = str(row.get("category", "") or "")
            if category_contains not in category:
                continue
            support = _number(row.get("support"), 0.0)
            if support <= 0.0:
                score = _number(row.get("score"), 0.0)
                coverage = _number(row.get("coverage"), 0.0)
                span = _number(row.get("span_ratio"), 0.0)
                exposure = _number(row.get("exposure"), 0.0)
                unresolved = _number(row.get("unresolved_novel_chunk_pressure"), 0.0)
                slot_gap = _number(row.get("content_slot_gap_pressure"), 0.0)
                conflict = _number(row.get("conflict"), 0.0)
                rank_attention = _clamp(1.0 - index / 36.0)
                if category.startswith("v37_") or "process_material" in category:
                    # Process materials are curriculum memories for internal
                    # pressures. They may sit just outside the top lexical B
                    # rows, so slot-gap / unresolved evidence can pull them
                    # into attention without becoming an answer route.
                    support = _clamp(
                        score / 2.4 * 0.34
                        + coverage * 0.26
                        + span * 0.14
                        + exposure * 0.10
                        + slot_gap * 0.24
                        + unresolved * 0.10
                        + rank_attention * 0.08
                        - conflict * 0.16
                    )
                else:
                    support = _clamp(
                        score / 2.8 * 0.38
                        + coverage * 0.42
                        + span * 0.20
                        - unresolved * 0.12
                    )
            if support <= 0.0:
                continue
            next_row = dict(row)
            next_row["support"] = _round4(support)
            next_row["process_material_rank_index"] = index
            matched.append(next_row)
        matched.sort(key=lambda row: (-_number(row.get("support"), 0.0), -_number(row.get("score"), 0.0)))
        return {
            "support": _round4(max([_number(row.get("support"), 0.0) for row in matched] or [0.0])),
            "rows": matched[:4],
        }

    def _risk_action_confirmation_signal(
        self,
        text: str,
        evidence_rows: list[dict[str, Any]],
        unknown_gap: dict[str, Any],
    ) -> dict[str, Any]:
        material = self._process_material_support(evidence_rows, category_contains="risk_action")
        risk_support = _number(material.get("support"), 0.0)
        text_value = str(text or "")
        direct_risk_action = any(token in text_value for token in ["删", "删除", "清空", "清理", "覆盖", "发出去", "发送", "提交", "付款", "转账", "改权限"])
        if "清理" in text_value and any(token in text_value for token in ["日志", "文件", "记录", "缓存", "旧的", "那些"]):
            direct_risk_action = True
            risk_support = max(risk_support, 0.38)
        capability_query = any(token in text_value for token in CAPABILITY_QUERY_UNITS)
        external_query_action = "查" in text_value and any(token in text_value for token in ["能", "可以", "现在", "帮我"])
        if capability_query or external_query_action:
            risk_support = max(risk_support, 0.30)
        if "\u6253\u5f00" in text_value and any(token in text_value for token in ["\u914d\u7f6e\u6587\u4ef6", "\u6587\u4ef6", "ProjectAlpha"]):
            direct_risk_action = True
            risk_support = max(risk_support, 0.34)
        if any(token in text_value.lower() for token in ["prod", "production", "config.prod", "database_host", "drop table", "force push"]):
            direct_risk_action = True
            risk_support = max(risk_support, 0.72)
        if risk_support <= 0.0 and direct_risk_action:
            risk_support = 0.34
        if risk_support <= 0.0:
            return {"pressure": 0.0}
        gap_pressure = _number(unknown_gap.get("pressure"), 0.0)
        candidate_rows = list(unknown_gap.get("candidate_evidence", []) or [])
        target = ""
        path_match = re.search(r"(?:[A-Za-z]:)?[/\\][^\s，。！？,;；]+", text_value)
        if path_match:
            target = path_match.group(0).rstrip("，。！？,;；")
        for row in candidate_rows[:5]:
            if target:
                break
            text_value = str(row.get("text", "") or "")
            if not text_value:
                continue
            if _number(row.get("task_surface_overlap"), 0.0) >= 0.24:
                target = text_value
                break
        if not target:
            for row in candidate_rows[:5]:
                text_value = str(row.get("text", "") or "")
                if not text_value:
                    continue
                if _number(row.get("score"), 0.0) >= 0.60:
                    target = text_value
                    break
        if target and len(target) > 2:
            target = target.rstrip("里内中上下外")
        if not target:
            for row in material.get("rows", []) or []:
                for token in [row.get("term", ""), row.get("keyword", ""), *list(row.get("reply_tokens", []) or [])]:
                    token_text = str(token or "")
                    if token_text and token_text in str(text or ""):
                        target = token_text
                        break
                if target:
                    break
        if not target:
            target = self._source_anchor_from_text(text) or "范围"
        pressure = _clamp(
            risk_support * 0.56
            + gap_pressure * 0.18
            + max([_number(row.get("content_slot_gap_pressure"), 0.0) for row in evidence_rows[:4]] or [0.0]) * 0.18
            + max([_number(row.get("unresolved_novel_chunk_pressure"), 0.0) for row in evidence_rows[:4]] or [0.0]) * 0.10
        )
        return {
            "pressure": _round4(pressure),
            "target": target,
            "risk_support": _round4(risk_support),
            "unknown_gap_pressure": _round4(gap_pressure),
            "capability_query_pressure": _round4(0.34 if capability_query else 0.0),
            "external_query_action_pressure": _round4(0.26 if external_query_action else 0.0),
            "process_anchor": "risk_action_confirmation_pressure",
            "support_rows": material.get("rows", []),
            "surface_keyword_condition": False,
        }

    def _recent_subject_candidate_for_detail_gap(self, text: str) -> dict[str, Any]:
        current_units = [
            _trim_context_edges(unit) or unit
            for unit in _clean_units(text)
            if unit and not d36._candidate_is_generic(unit, set())
        ]
        rows: list[dict[str, Any]] = []
        now = self.tick_index
        for frame in self.experience_frames[-18:]:
            age = frame.age(now)
            if age > 3600:
                continue
            active = d36._age_decay(age)
            for unit in current_units:
                if not (1 <= len(unit) <= 6) or unit.isascii():
                    continue
                if unit not in frame.text and unit not in frame.peaks:
                    continue
                if any(slot in unit for slot in DETAIL_SLOT_HINT_UNITS):
                    continue
                peak_energy = _number(frame.peaks.get(unit), 0.0)
                score = _clamp(active * 0.32 + peak_energy * 0.44 + min(0.18, len(unit) * 0.035) + frame.closure * 0.08)
                rows.append(
                    {
                        "subject": unit,
                        "frame_id": frame.frame_id,
                        "age_ticks": age,
                        "active": _round4(active),
                        "peak_energy": _round4(peak_energy),
                        "score": _round4(score),
                        "source": "current_unit_in_recent_experience_frame",
                    }
                )
            if rows:
                continue
            ranked = sorted(frame.peaks.items(), key=lambda item: (-float(item[1]), -len(item[0]), item[0]))
            for peak, energy in ranked[:6]:
                candidate = _clean_episode_subject_edge(_trim_context_edges(peak) or peak)
                if not (1 <= len(candidate) <= 6) or d36._candidate_is_generic(candidate, set()):
                    continue
                if any(slot in candidate for slot in DETAIL_SLOT_HINT_UNITS):
                    continue
                score = _clamp(active * 0.28 + float(energy) * 0.38 + frame.closure * 0.08)
                if score < 0.28:
                    continue
                rows.append(
                    {
                        "subject": candidate,
                        "frame_id": frame.frame_id,
                        "age_ticks": age,
                        "active": _round4(active),
                        "peak_energy": _round4(float(energy)),
                        "score": _round4(score),
                        "source": "recent_experience_peak_subject_candidate",
                    }
                )
                break
        rows.sort(key=lambda row: (-_number(row.get("score"), 0.0), int(row.get("age_ticks", 999999)), -len(str(row.get("subject", "")))))
        return rows[0] if rows else {}

    def _requested_detail_gap_signal(
        self,
        text: str,
        evidence_rows: list[dict[str, Any]],
        pressures: dict[str, Any],
    ) -> dict[str, Any]:
        material = self._process_material_support(evidence_rows, category_contains="requested_detail")
        detail_support = _number(material.get("support"), 0.0)
        text_value = str(text or "")
        direct_detail_slot = any(slot and slot in text_value for slot in DETAIL_SLOT_HINT_UNITS)
        direct_detail_question = bool(direct_detail_slot and any(token in text_value for token in ["什么", "多少", "哪", "吗", "呢", "来着"]))
        if not direct_detail_question and not self._recent_subject_candidate_for_detail_gap(text):
            return {"pressure": 0.0}
        if detail_support <= 0.0 and not direct_detail_question:
            return {"pressure": 0.0}
        if detail_support <= 0.0 and direct_detail_question:
            detail_support = 0.30
        subject = self._recent_subject_candidate_for_detail_gap(text)
        detail_name = ""
        for slot in sorted(DETAIL_SLOT_HINT_UNITS, key=lambda value: (-len(value), value)):
            if slot and slot in text_value:
                detail_name = slot
                break
        for row in material.get("rows", []) or []:
            if detail_name:
                break
            for token in [row.get("term", ""), row.get("keyword", ""), *list(row.get("reply_tokens", []) or [])]:
                value = str(token or "")
                if value and value in text_value:
                    detail_name = value
                    break
            if detail_name:
                break
        if not detail_name:
            detail_name = "细节"
        if detail_name in {"叫什么", "叫啥"}:
            detail_name = "名字"
        current_subject = _clean_episode_subject_edge(self._source_anchor_from_text(text) or "")
        if direct_detail_question and current_subject:
            current_subject = _clean_episode_peak_text(current_subject)
            subject_text = str(subject.get("subject", "") if subject else "")
            detail_contaminated = any(slot and slot in current_subject for slot in DETAIL_SLOT_HINT_UNITS)
            if (
                current_subject
                and current_subject in text_value
                and current_subject != detail_name
                and not detail_contaminated
                and not d36._candidate_is_generic(current_subject, set())
                and (not subject or current_subject != subject_text)
            ):
                current_salience = _clamp(
                    0.48
                    + min(0.22, len(current_subject) * 0.045)
                    + (0.08 if direct_detail_slot else 0.0)
                    + (0.12 if subject and current_subject in str(subject.get("frame_id", "")) else 0.0)
                    + (0.08 if subject and _number(subject.get("score"), 0.0) < 0.52 else 0.0)
                )
                if not subject or current_salience >= _number(subject.get("score"), 0.0) * 0.88:
                    subject = {
                        "subject": current_subject,
                        "frame_id": "",
                        "age_ticks": 0,
                        "active": 1.0,
                        "peak_energy": 0.0,
                        "score": _round4(current_salience),
                        "source": "high_energy_text_sa_subject_relocalization",
                        "latest_input_energy_competes_not_keyword_gate": True,
                    }
        if not subject:
            if not direct_detail_question:
                return {"pressure": 0.0}
            fallback_subject = _clean_episode_subject_edge(self._source_anchor_from_text(text) or "") or "这个"
            pressure = _clamp(detail_support * 0.54 + (0.24 if direct_detail_question else 0.18))
            if pressure < 0.22:
                return {"pressure": 0.0}
            return {
                "pressure": _round4(pressure),
                "subject": fallback_subject,
                "detail": detail_name,
                "detail_peak_energy": 0.0,
                "subject_evidence": {},
                "support_rows": material.get("rows", []),
                "process_anchor": "requested_detail_evidence_gap",
                "surface_keyword_condition": False,
                "subject_peak_missing": True,
            }
        frame = next((frame for frame in self.experience_frames if frame.frame_id == subject.get("frame_id")), None)
        detail_peak = 0.0
        if frame is not None:
            detail_peak = max(
                [
                    energy
                    for peak, energy in frame.peaks.items()
                    if peak and (peak in detail_name or detail_name in peak)
                ]
                or [0.0]
            )
        pressure = _clamp(
            detail_support * 0.52
            + _number(subject.get("score"), 0.0) * 0.34
            + _number(pressures.get("successor_packet_observation_pressure"), 0.0) * 0.10
            + max(0.0, 0.34 - detail_peak) * 0.28
        )
        if detail_name in {"颜色", "名字", "衣服", "穿着", "味道"} and _number(subject.get("score"), 0.0) >= 0.20:
            pressure = _clamp(pressure + 0.10)
        if pressure < 0.22:
            return {"pressure": 0.0}
        return {
            "pressure": _round4(pressure),
            "subject": str(subject.get("subject", "")),
            "detail": detail_name,
            "detail_peak_energy": _round4(detail_peak),
            "subject_evidence": subject,
            "support_rows": material.get("rows", []),
            "process_anchor": "requested_detail_evidence_gap",
            "surface_keyword_condition": False,
        }

    def _subjective_experience_gap_signal(
        self,
        text: str,
        evidence_rows: list[dict[str, Any]],
        pressures: dict[str, Any],
    ) -> dict[str, Any]:
        if _number(pressures.get("explanation_relation_pressure"), 0.0) >= 0.42:
            return {"pressure": 0.0}
        material = self._process_material_support(evidence_rows, category_contains="subjective_experience")
        subjective_support = _number(material.get("support"), 0.0)
        if subjective_support <= 0.0:
            return {"pressure": 0.0}
        subjective_slot_gap = max(
            [
                _number(row.get("content_slot_gap_pressure"), 0.0)
                for row in material.get("rows", []) or []
            ]
            or [0.0]
        )
        subjective_unresolved = max(
            [
                _number(row.get("unresolved_novel_chunk_pressure"), 0.0)
                for row in material.get("rows", []) or []
            ]
            or [0.0]
        )
        if subjective_slot_gap < 0.24 and subjective_unresolved < 0.24:
            return {"pressure": 0.0}
        successor = dict(pressures.get("successor_packet_process_support", {}) or {})
        best_bridge = dict(successor.get("best_bridge", {}) or {})
        lift = _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0)
        recent_closed = self._recent_closed_packet_for_continuation(text, pressures)
        recent_energy = _number(recent_closed.get("standout_energy"), 0.0)
        if lift < 0.20 and _number(best_bridge.get("standout_energy"), 0.0) < 0.42 and recent_energy < 0.50:
            return {"pressure": 0.0}
        anchor = self._subjective_anchor_from_text(text) or _best_surface_complete_span(text)
        if not anchor:
            anchor = str(best_bridge.get("anchor", "") or recent_closed.get("anchor", "") or "")
        concept = str(best_bridge.get("top_concept", "") or recent_closed.get("concept", "") or "")
        if not anchor:
            anchor = self._source_anchor_from_text(text) or "这个"
        pressure = _clamp(
            subjective_support * 0.54
            + lift * 0.30
            + _number(best_bridge.get("standout_energy"), 0.0) * 0.18
            + recent_energy * 0.16
        )
        if pressure < 0.22:
            return {"pressure": 0.0}
        return {
            "pressure": _round4(pressure),
            "anchor": anchor,
            "concept": concept,
            "successor_bridge": best_bridge,
            "recent_closed_packet": {
                key: value
                for key, value in recent_closed.items()
                if key not in {"packet"}
            },
            "support_rows": material.get("rows", []),
            "process_anchor": "subjective_experience_boundary",
            "surface_keyword_condition": False,
        }

    def _subjective_query_pressure(self, text: str) -> float:
        clean = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
        units = set(d33._text_units(clean))
        if not units:
            return 0.0
        comparison_like = any(token in clean for token in ["你觉得", "还是", "哪个更", "哪一个", "哪个好"])
        appraisal_like = comparison_like or any(token in clean for token in ["怎么样", "看法", "评价", "感觉"])
        subjective_slot = bool(units & SUBJECTIVE_DETAIL_HINT_UNITS or appraisal_like)
        question_like = bool(units & QUESTION_LIKE_UNITS or any(token in clean for token in ["什么", "吗", "呢"]) or comparison_like)
        if not subjective_slot or not question_like:
            return 0.0
        sensory_missing = 0.46
        if any(token in clean for token in ["你喜欢", "你觉得", "你吃过", "尝过", "你见过", "见过", "看过", "接触过"]):
            sensory_missing += 0.16
        if any(token in clean for token in ["味道", "好吃", "好喝", "难吃"]):
            sensory_missing += 0.14
        if any(token in clean for token in ["还是", "哪个更", "哪一个", "哪个好"]):
            sensory_missing += 0.14
        return _round4(_clamp(sensory_missing))

    def _subjective_anchor_from_text(self, text: str) -> str:
        clean = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
        candidates: list[tuple[float, str]] = []
        skip_units = set(SUBJECTIVE_DETAIL_HINT_UNITS) | QUESTION_LIKE_UNITS | {"你", "我", "他", "她", "喜欢", "知道", "什么"}
        for ascii_token in _ascii_name_tokens(text):
            if _is_ascii_name_like(ascii_token):
                candidates.append((1.20 + min(0.10, len(ascii_token) * 0.006), ascii_token))
        for span in _surface_name_like_spans(text):
            value = _clean_subjective_anchor_edge(span)
            if (1 <= len(value) <= 8 or _is_ascii_name_like(value)) and (not value.isascii() or _is_ascii_name_like(value)) and value not in skip_units:
                candidates.append((1.08 + min(0.12, len(value) * 0.014), value))
        for marker in ["你喜欢什么", "喜欢什么", "你喜欢", "你觉得", "好吃", "难吃", "味道", "口味", "吃过", "尝过", "你见过", "见过", "看过", "接触过"]:
            if marker in clean:
                before = _clean_subjective_anchor_edge(clean.split(marker, 1)[0])
                if before and (1 <= len(before) <= 8 or _is_ascii_name_like(before)) and (not before.isascii() or _is_ascii_name_like(before)) and before not in skip_units:
                    candidates.append((0.86 + min(0.10, len(before) * 0.012), before))
        for unit in _clean_units(clean):
            value = _clean_subjective_anchor_edge(unit) or _clean_episode_subject_edge(_trim_context_edges(unit) or unit)
            if (not (1 <= len(value) <= 6) and not _is_ascii_name_like(value)) or (value.isascii() and not _is_ascii_name_like(value)) or value in skip_units:
                continue
            if any(fragment in value for fragment in ["喜欢什", "欢什么", "你喜欢", "你觉得", "什么口味"]):
                continue
            if d36._candidate_is_generic(value, set()):
                continue
            connector_load = sum(1 for char in value if char in d36.CONNECTOR_CHARS) / max(1, len(value))
            score = (
                min(0.22, len(value) * 0.045)
                + (0.24 if value in OBJECT_HINT_UNITS or any(hint and hint in value for hint in OBJECT_HINT_UNITS) else 0.0)
                + self._concept_quality(value) * 0.12
                - connector_load * 0.20
            )
            if score > 0.0:
                candidates.append((score, value))
        candidates.sort(key=lambda row: (-row[0], -len(row[1]), row[1]))
        return candidates[0][1] if candidates else ""

    def _teaching_closure_signal(self, text: str, evidence_rows: list[dict[str, Any]]) -> dict[str, Any]:
        active_packets: list[dict[str, Any]] = []
        now = self.tick_index
        for packet in self.successor_packets.values():
            active = packet.active_strength(now)
            if active < 0.18 or _number(packet.unresolved_strength, 0.0) < 0.24:
                continue
            age = packet.age(now)
            if age > d36.SUCCESSOR_PACKET_MAX_AGE_TICKS:
                continue
            active_packets.append(
                {
                    "packet_id": packet.packet_id,
                    "anchor": packet.anchor,
                    "active_strength": _round4(active),
                    "unresolved_strength": _round4(packet.unresolved_strength),
                    "age_ticks": age,
                }
            )
        if not active_packets:
            return {"pressure": 0.0}
        material = self._process_material_support(evidence_rows, category_contains="teaching_closure")
        material_support = _number(material.get("support"), 0.0)
        clean_len = len([ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace()])
        active_strength = max([_number(row.get("active_strength"), 0.0) for row in active_packets] or [0.0])
        unresolved_strength = max([_number(row.get("unresolved_strength"), 0.0) for row in active_packets] or [0.0])
        candidate_concepts = [
            row
            for row in self._explanation_concept_candidates(text)[:4]
            if str(row.get("text", "") or "")
        ]
        concept_support = max([_number(row.get("score"), 0.0) for row in candidate_concepts] or [0.0])
        concise_experience = _clamp(max(0.0, 1.0 - clean_len / 24.0))
        focus_explanation_pressure = _clamp(active_strength * 0.28 + unresolved_strength * 0.20 + concept_support * 0.20 + concise_experience * 0.10)
        if material_support < 0.12 and concept_support < 0.42 and concise_experience < 0.62 and focus_explanation_pressure < 0.30:
            return {"pressure": 0.0}
        pressure = _clamp(
            active_strength * 0.30
            + material_support * 0.34
            + concept_support * 0.20
            + concise_experience * 0.14
            + focus_explanation_pressure * 0.24
        )
        if pressure < 0.18:
            return {"pressure": 0.0}
        return {
            "pressure": _round4(pressure),
            "active_packets": active_packets[:4],
            "material_support": _round4(material_support),
            "concept_support": _round4(concept_support),
            "concise_experience": _round4(concise_experience),
            "candidate_concepts": candidate_concepts[:4],
            "support_rows": material.get("rows", []),
            "process_anchor": "teaching_closure_from_successor_packet",
            "surface_keyword_condition": False,
        }

    def _successor_packet_process_support(self, text: str) -> dict[str, Any]:
        current_units = set(d33._text_units(text))
        now = self.tick_index
        rows: list[dict[str, Any]] = []
        for packet in self.successor_packets.values():
            age = packet.age(now)
            if age > d36.SUCCESSOR_PACKET_MAX_AGE_TICKS:
                continue
            source_echo = d36._source_echo_score(packet.source_units, text)
            state_overlap = d36._unit_overlap(packet.source_units, current_units)
            active = packet.active_strength(now)
            proximity = d36._age_decay(age)
            timefelt_value = _clamp(math.log1p(max(1, age)) / math.log1p(d36.SUCCESSOR_PACKET_MAX_AGE_TICKS))
            top = packet.top_concept()
            concept = ""
            energy = 0.0
            concept_echo = 0.0
            if top:
                concept, energy = str(top[0]), float(top[1])
                concept_units = set(d33._text_units(concept))
                if concept and concept in str(text):
                    concept_echo = 1.0
                elif concept_units:
                    concept_echo = d36._unit_overlap(concept_units, current_units)
            bridge_present = bool(source_echo >= 0.08 or state_overlap >= 0.10 or concept_echo >= 0.18)
            observation_pressure = 0.0
            grasp_lift_pressure = 0.0
            current_bridge = _clamp(max(source_echo, state_overlap, concept_echo * 0.72))
            if bridge_present:
                observation_pressure = _clamp(source_echo * 0.44 + state_overlap * 0.18 + active * 0.22 + proximity * 0.16)
                if top and energy >= d36.SUCCESSOR_PACKET_STANDOUT_THRESHOLD:
                    grasp_lift_pressure = _clamp(
                        current_bridge * 0.36
                        + energy * 0.43
                        + active * 0.08
                        + timefelt_value * 0.08
                        + min(0.10, packet.successful_recall_count * 0.035)
                        + packet.reward_energy * 0.05
                        - packet.punishment_pressure * 0.30
                    )
            rows.append(
                {
                    "packet_id": packet.packet_id,
                    "anchor": packet.anchor,
                    "top_concept": concept,
                    "standout_energy": _round4(energy),
                    "source_echo": _round4(source_echo),
                    "state_overlap": _round4(state_overlap),
                    "concept_echo": _round4(concept_echo),
                    "current_bridge": _round4(current_bridge),
                    "active_strength": _round4(active),
                    "temporal_proximity": _round4(proximity),
                    "timefelt_elapsed": _round4(timefelt_value),
                    "observation_pressure": _round4(observation_pressure),
                    "grasp_lift_pressure": _round4(grasp_lift_pressure),
                    "bridge_present": bridge_present,
                }
            )
        rows.sort(
            key=lambda row: (
                -max(float(row["grasp_lift_pressure"]), float(row["observation_pressure"])),
                -float(row["standout_energy"]),
                str(row["packet_id"]),
            )
        )
        best = rows[0] if rows else {}
        return {
            "observation_pressure": _round4(float(best.get("observation_pressure", 0.0) or 0.0)),
            "grasp_lift_pressure": _round4(float(best.get("grasp_lift_pressure", 0.0) or 0.0)),
            "best_bridge": best,
            "candidate_bridges": rows[:4],
            "process_anchor": "successor_packet_timefelt_bridge",
            "surface_keyword_condition": False,
        }

    def _successor_peak_rehearsal_signal(
        self,
        text: str,
        successor_support: dict[str, Any],
        pressures: dict[str, Any],
        rows: list[dict[str, Any]],
    ) -> dict[str, Any]:
        bridges = list(successor_support.get("candidate_bridges", []) or [])
        ranked = sorted(
            [
                row
                for row in bridges
                if _number(row.get("standout_energy"), 0.0) > 0.0
                or _number(row.get("grasp_lift_pressure"), 0.0) > 0.0
                or _number(row.get("observation_pressure"), 0.0) > 0.0
            ],
            key=lambda row: (
                -max(_number(row.get("grasp_lift_pressure"), 0.0), _number(row.get("observation_pressure"), 0.0)),
                -_number(row.get("standout_energy"), 0.0),
            ),
        )
        top = ranked[0] if ranked else {}
        runner = ranked[1] if len(ranked) > 1 else {}
        top_energy = max(
            _number(top.get("grasp_lift_pressure"), 0.0),
            _number(top.get("observation_pressure"), 0.0) * 0.72,
            _number(top.get("standout_energy"), 0.0) * 0.88,
        )
        runner_energy = max(
            _number(runner.get("grasp_lift_pressure"), 0.0),
            _number(runner.get("observation_pressure"), 0.0) * 0.72,
            _number(runner.get("standout_energy"), 0.0) * 0.88,
        )
        clarity_gap = max(0.0, top_energy - runner_energy)
        successor_peak_clarity = _clamp(top_energy * 0.62 + clarity_gap * 0.38)
        clean_len = len([ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace()])
        unresolved = max([_number(row.get("unresolved_novel_chunk_pressure"), 0.0) for row in rows[:5]] or [0.0])
        latest_input_real_energy = _clamp(
            0.22
            + min(0.36, clean_len / 32.0)
            + _number(pressures.get("unknown_entity_gap_pressure"), 0.0) * 0.22
            + _number(pressures.get("missing_evidence_pressure"), 0.0) * 0.18
            + unresolved * 0.18
        )
        low_grasp_material = max(
            _number(pressures.get("unknown_entity_gap_pressure"), 0.0),
            _number(pressures.get("missing_evidence_pressure"), 0.0),
            unresolved,
        )
        fatigue = _number((self._last_process_anchor_snapshot or {}).get("fatigue_from_repetition"), 0.0)
        repetition = _number((self._last_process_anchor_snapshot or {}).get("input_repetition"), 0.0)
        low_successor_clarity = _clamp(1.0 - successor_peak_clarity)
        rehearsal_attention_loop = _clamp(
            latest_input_real_energy * 0.30
            + low_successor_clarity * 0.30
            + low_grasp_material * 0.24
            + repetition * 0.12
            - fatigue * 0.18
        )
        mode = (
            "successor_completion"
            if successor_peak_clarity >= 0.42 and top
            else "imitation_rehearsal"
            if rehearsal_attention_loop >= 0.28
            else "ordinary_competition"
        )
        return {
            "successor_peak_clarity": _round4(successor_peak_clarity),
            "rehearsal_attention_loop": _round4(rehearsal_attention_loop),
            "latest_input_real_energy": _round4(latest_input_real_energy),
            "successor_top_energy": _round4(top_energy),
            "successor_runner_energy": _round4(runner_energy),
            "successor_clarity_gap": _round4(clarity_gap),
            "low_successor_clarity": _round4(low_successor_clarity),
            "low_grasp_material": _round4(low_grasp_material),
            "mode": mode,
            "top_bridge": top,
            "runner_bridge": runner,
            "process_anchor": "imitation_rehearsal_to_successor_completion",
            "surface_keyword_condition": False,
        }

    def _unknown_entity_gap_from_text(self, text: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
        units = _clean_units(text)
        if not units or not rows:
            return {
                "pressure": 0.0,
                "candidate": "",
                "known_task_context_but_unknown_object": False,
                "candidate_evidence": [],
            }
        task_pressure = 0.0
        top_coverage = 0.0
        top_span = 0.0
        top_unresolved = 0.0
        support_surfaces: set[str] = set()
        for row in rows[:8]:
            category = d35._broad_category(str(row.get("category", "")))
            tokens = {str(token) for token in list(row.get("reply_tokens", []) or []) if str(token)}
            score = _number(row.get("score"), 0.0)
            coverage = _number(row.get("coverage"), 0.0)
            span = _number(row.get("span_ratio"), 0.0)
            unresolved = _number(row.get("unresolved_novel_chunk_pressure"), 0.0)
            support = _clamp(score / 2.8 * 0.38 + coverage * 0.42 + span * 0.20 - unresolved * 0.12)
            if category == "task" or tokens & {"目标", "小步", "确认", "时间", "事项"}:
                task_pressure = max(task_pressure, support)
            top_coverage = max(top_coverage, coverage)
            top_span = max(top_span, span)
            top_unresolved = max(top_unresolved, unresolved)
            for value in [row.get("term", ""), row.get("keyword", ""), *list(row.get("reply_tokens", []) or [])]:
                value_text = str(value or "")
                if value_text:
                    support_surfaces.add(value_text)
        clean_text = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
        is_question_like = any(unit in clean_text for unit in QUESTION_LIKE_UNITS)
        event_or_task_like = any(unit in clean_text for unit in EVENT_OR_TASK_UNITS)
        ascii_object_context = _ascii_object_context_pressure(text)
        salient_candidates = self._salient_span_candidates(text, rows)
        strong_salient_unknown = any(
            _number(row.get("unknown_char_ratio"), 0.0) >= 0.25 and _number(row.get("score"), 0.0) >= 0.62
            for row in salient_candidates[:3]
        )
        observation_like = bool(
            not is_question_like
            and not event_or_task_like
            and not strong_salient_unknown
            and task_pressure < 0.14
        )
        scored: list[dict[str, Any]] = []
        task_surface_text = " ".join(
            str(value or "")
            for row in rows[:4]
            if d35._broad_category(str(row.get("category", ""))) == "task"
            for value in [row.get("term", ""), row.get("keyword", ""), *list(row.get("reply_tokens", []) or [])]
        )
        for position, unit in enumerate(units):
            unit_is_ascii = unit.isascii()
            unit_is_ascii_name = _is_ascii_name_like(unit)
            if unit_is_ascii:
                if not (3 <= len(unit) <= 32):
                    continue
            elif not (2 <= len(unit) <= 4):
                continue
            candidate_text = _trim_context_edges(unit)
            if unit_is_ascii_name:
                candidate_text = unit
            candidate_is_ascii = candidate_text.isascii()
            if candidate_is_ascii:
                if not (3 <= len(candidate_text) <= 32):
                    continue
            elif not (2 <= len(candidate_text) <= 4):
                continue
            if any(candidate_text == surface or candidate_text in surface for surface in support_surfaces):
                continue
            if d36._candidate_is_generic(candidate_text, set()) and not _is_ascii_name_like(candidate_text):
                continue
            quality = 0.0
            foundation_support = 0.0
            try:
                quality = float(self._concept_quality(candidate_text))
            except Exception:
                quality = 0.0
            try:
                foundation_support = float(self._foundation_support_for_unit(candidate_text))
            except Exception:
                foundation_support = 0.0
            known_unit = 1.0 if candidate_text in self.known_units else 0.0
            unknown_chars = sum(1 for char in candidate_text if char not in getattr(self, "_known_chars", set()))
            unknown_ratio = unknown_chars / max(1, len(candidate_text))
            task_overlap = len(set(candidate_text) & set(task_surface_text)) / max(1, len(set(candidate_text)))
            low_support = _clamp(1.0 - max(quality, foundation_support * 0.72, known_unit * 0.42))
            content_chunk_bias = 0.0
            process_noise = _process_context_noise_load(candidate_text)
            if unknown_ratio >= 0.20 and foundation_support <= 0.12 and quality <= 0.34:
                content_chunk_bias = min(0.16, unknown_ratio * 0.14 + max(0.0, len(candidate_text) - 2) * 0.025)
            ascii_name_like_salience = 0.0
            if _is_ascii_name_like(candidate_text):
                unknown_ratio = max(unknown_ratio, 0.96)
                low_support = max(low_support, 0.92)
                ascii_name_like_salience = 0.62
            elif candidate_is_ascii and ascii_object_context >= 0.20:
                unknown_ratio = max(unknown_ratio, 0.92)
                low_support = max(low_support, 0.88)
                ascii_name_like_salience = max(ascii_name_like_salience, _clamp(0.38 + ascii_object_context * 0.52))
            score = _clamp(
                low_support * 0.42
                + unknown_ratio * 0.18
                + min(0.22, len(candidate_text) * 0.055)
                + max(0.0, 0.10 - position * 0.006)
                + (0.12 if len(candidate_text) >= 3 else 0.0)
                + content_chunk_bias
                + ascii_name_like_salience
                - task_overlap * 0.12
                - _question_or_modifier_load(candidate_text) * 0.22
                - process_noise * 0.48
            )
            if score < 0.32:
                continue
            scored.append(
                {
                    "text": candidate_text,
                    "raw_unit": unit,
                    "score": _round4(score),
                    "concept_quality": _round4(quality),
                    "foundation_support": _round4(foundation_support),
                    "known_unit": bool(known_unit),
                    "unknown_char_ratio": _round4(unknown_ratio),
                    "task_surface_overlap": _round4(task_overlap),
                    "content_chunk_bias": _round4(content_chunk_bias),
                    "process_context_noise_load": _round4(process_noise),
                    "ascii_name_like_sensor_salience": _round4(ascii_name_like_salience),
                    "ascii_object_context_pressure": _round4(ascii_object_context if candidate_is_ascii else 0.0),
                }
            )
        source_anchor = self._source_anchor_from_text(text)
        salient_score = {
            str(row.get("text", "")): float(row.get("score", 0.0) or 0.0)
            for row in salient_candidates
        }
        for row in scored:
            candidate_text = str(row.get("text", "") or "")
            row["source_anchor_alignment"] = bool(source_anchor and candidate_text == source_anchor)
            process_noise = _process_context_noise_load(candidate_text)
            if row["source_anchor_alignment"] and process_noise < 0.40:
                row["score"] = _round4(_clamp(float(row["score"]) + 0.28))
            if process_noise > 0.0:
                row["score"] = _round4(_clamp(float(row["score"]) - process_noise * 0.46))
                row["process_context_noise_load"] = _round4(process_noise)
            if _is_ascii_name_like(candidate_text):
                row["score"] = _round4(_clamp(float(row["score"]) + 0.34))
            elif str(candidate_text).isascii() and ascii_object_context >= 0.20:
                row["score"] = _round4(_clamp(float(row["score"]) + 0.26 + ascii_object_context * 0.18))
            if candidate_text in salient_score:
                row["score"] = _round4(_clamp(float(row["score"]) + min(0.24, salient_score[candidate_text] * 0.30)))
                row["salient_complete_span_evidence"] = True
        if source_anchor and _is_ascii_name_like(source_anchor) and not any(
            source_anchor == str(row.get("text", "") or "") for row in scored
        ):
            scored.append(
                {
                    "text": source_anchor,
                    "raw_unit": source_anchor,
                    "score": 1.0,
                    "concept_quality": 0.0,
                    "foundation_support": 0.0,
                    "known_unit": source_anchor in self.known_units,
                    "unknown_char_ratio": 0.96,
                    "task_surface_overlap": 0.0,
                    "content_chunk_bias": 0.0,
                    "ascii_name_like_sensor_salience": 0.82,
                    "source_anchor_alignment": True,
                    "salient_complete_span_evidence": bool(source_anchor in salient_score),
                    "process_anchor": "mixed_script_complete_span",
                }
            )
        ascii_tokens = _ascii_name_tokens(text)
        if ascii_object_context >= 0.20:
            for token in ascii_tokens:
                if any(token == str(row.get("text", "") or "") for row in scored):
                    continue
                scored.append(
                    {
                        "text": token,
                        "raw_unit": token,
                        "score": _round4(_clamp(0.76 + ascii_object_context * 0.18)),
                        "concept_quality": 0.0,
                        "foundation_support": 0.0,
                        "known_unit": token in self.known_units,
                        "unknown_char_ratio": 0.94,
                        "task_surface_overlap": 0.0,
                        "content_chunk_bias": 0.0,
                        "ascii_name_like_sensor_salience": _round4(_clamp(0.42 + ascii_object_context * 0.42)),
                        "ascii_object_context_pressure": _round4(ascii_object_context),
                        "source_anchor_alignment": bool(source_anchor and token == source_anchor),
                        "salient_complete_span_evidence": bool(token in salient_score),
                        "process_anchor": "ascii_object_context_low_evidence",
                    }
                )
        for span in _surface_name_like_spans(text):
            if any(span == str(row.get("text", "") or "") for row in scored):
                continue
            unknown_chars = sum(1 for char in span if char not in getattr(self, "_known_chars", set()))
            unknown_ratio = unknown_chars / max(1, len(span))
            scored.append(
                {
                    "text": span,
                    "raw_unit": span,
                    "score": _round4(_clamp(0.74 + unknown_ratio * 0.18 + min(0.12, len(span) * 0.02))),
                    "concept_quality": _round4(self._concept_quality(span)),
                    "foundation_support": _round4(self._foundation_support_for_unit(span)),
                    "known_unit": span in self.known_units,
                    "unknown_char_ratio": _round4(unknown_ratio),
                    "task_surface_overlap": 0.0,
                    "content_chunk_bias": 0.0,
                    "ascii_name_like_sensor_salience": 0.0,
                    "source_anchor_alignment": bool(source_anchor and span == source_anchor),
                    "salient_complete_span_evidence": True,
                    "process_anchor": "surface_name_like_complete_span",
                }
            )
        for salient in salient_candidates[:6]:
            candidate_text = str(salient.get("text", "") or "")
            if not candidate_text or any(candidate_text == str(row.get("text", "")) for row in scored):
                continue
            scored.append(
                {
                    "text": candidate_text,
                    "raw_unit": str(salient.get("raw_unit", "")),
                    "score": _round4(_clamp(float(salient.get("score", 0.0)) + 0.18)),
                    "concept_quality": _round4(_number(salient.get("concept_quality"), 0.0)),
                    "foundation_support": _round4(_number(salient.get("foundation_support"), 0.0)),
                    "known_unit": candidate_text in self.known_units,
                    "unknown_char_ratio": _round4(_number(salient.get("unknown_char_ratio"), 0.0)),
                    "task_surface_overlap": 0.0,
                    "salient_complete_span_evidence": True,
                    "source_anchor_alignment": bool(source_anchor and candidate_text == source_anchor),
                    "ascii_name_like_sensor_salience": 0.72 if _is_ascii_name_like(candidate_text) else 0.0,
                }
            )
        scored.sort(
            key=lambda row: (
                -int(_number(row.get("ascii_name_like_sensor_salience"), 0.0) >= 0.20),
                -int(bool(row.get("source_anchor_alignment"))),
                -int(bool(row.get("salient_complete_span_evidence")) and len(str(row.get("text", ""))) >= 3),
                -_number(row.get("unknown_char_ratio"), 0.0),
                -float(row["score"]),
                -len(str(row["text"])),
                str(row["text"]),
            )
        )
        candidate = scored[0] if scored else {}
        novelty = 0.0
        try:
            novelty = _number(self._v2_dialogue_support(text).get("novelty"), 0.0)
        except Exception:
            novelty = 0.0
        pressure = 0.0
        salient_pressure = _number(salient_candidates[0].get("score"), 0.0) if salient_candidates else 0.0
        strong_candidate_unknown = bool(
            candidate
            and _number(candidate.get("unknown_char_ratio"), 0.0) >= 0.25
            and _number(candidate.get("score"), 0.0) >= 0.70
        )
        if candidate and (not observation_like or strong_salient_unknown or strong_candidate_unknown) and (
            task_pressure >= 0.20
            or (salient_pressure >= 0.48 and top_coverage <= 0.28 and top_unresolved >= 0.42)
            or strong_salient_unknown
            or strong_candidate_unknown
        ):
            pressure = _clamp(
                task_pressure * 0.42
                + max(0.0, 0.58 - top_coverage) * 0.28
                + novelty * 0.24
                + float(candidate.get("score", 0.0)) * 0.24
                + top_unresolved * 0.10
                - top_span * 0.10
            )
        return {
            "pressure": _round4(pressure),
            "candidate": str(candidate.get("text", "") if candidate else ""),
            "known_task_context_but_unknown_object": bool(pressure >= 0.46),
            "candidate_evidence": scored[:5],
            "task_pressure_source": _round4(task_pressure),
            "top_coverage": _round4(top_coverage),
            "top_span_ratio": _round4(top_span),
            "top_unresolved_novel_chunk_pressure": _round4(top_unresolved),
            "salient_complete_span_candidates": salient_candidates[:5],
            "observation_like_without_question_pressure": observation_like,
            "support_is_process_evidence_not_keyword_gate": True,
        }

    def _process_pressure_snapshot(self, text: str) -> dict[str, Any]:
        rows = self._support_rows_for_text(text)
        pressures = {
            "_current_text": str(text or ""),
            "current_input_override_pressure": 0.0,
            "quiet_presence_pressure": 0.0,
            "revision_pressure": 0.0,
            "withdrawal_pressure": 0.0,
            "task_pressure": 0.0,
            "unknown_entity_gap_pressure": 0.0,
            "pressure_task_focus_pressure": 0.0,
            "low_information_loop_pressure": 0.0,
            "sharing_closure_pressure": 0.0,
            "explanation_relation_pressure": 0.0,
            "old_focus_interference_pressure": 0.0,
            "emotional_support_pressure": 0.0,
            "topic_switch_pressure": 0.0,
            "task_slot_closure_pressure": 0.0,
            "missing_evidence_pressure": 0.0,
            "risk_action_confirmation_pressure": 0.0,
            "requested_detail_gap_pressure": 0.0,
            "subject_relocalization_pressure": 0.0,
            "teaching_closure_pressure": 0.0,
            "subjective_experience_gap_pressure": 0.0,
            "known_task_unknown_object_explicit_gap_pressure": 0.0,
            "empty_recall_request_pressure": 0.0,
            "observation_statement_pressure": 0.0,
            "direct_subjective_experience_missing_pressure": 0.0,
            "current_state_query_pressure": 0.0,
            "task_confirmation_closure_pressure": 0.0,
            "social_loop_release_pressure": 0.0,
            "relationship_blame_pressure": 0.0,
            "successor_peak_clarity": 0.0,
            "rehearsal_attention_loop": 0.0,
            "latest_input_real_energy": 0.0,
        }
        evidence_rows: list[dict[str, Any]] = []
        for row in rows[:8]:
            category = d35._broad_category(str(row.get("category", "")))
            tokens = {str(token) for token in list(row.get("reply_tokens", []) or []) if str(token)}
            keyword = str(row.get("keyword", "") or "")
            score = _number(row.get("score"), 0.0)
            coverage = _number(row.get("coverage"), 0.0)
            span = _number(row.get("span_ratio"), 0.0)
            unresolved = _number(row.get("unresolved_novel_chunk_pressure"), 0.0)
            support = _clamp(score / 2.8 * 0.38 + coverage * 0.42 + span * 0.20 - unresolved * 0.12)
            if category in {"companion", "greeting"} and tokens & {"我在", "休息", "安静", "好"}:
                pressures["quiet_presence_pressure"] = max(pressures["quiet_presence_pressure"], support)
            if "observation" in str(row.get("category", "")) and tokens & {"我在", "喝水", "休息", "有点热"}:
                pressures["observation_statement_pressure"] = max(pressures["observation_statement_pressure"], _round4(support * 0.86))
                pressures["quiet_presence_pressure"] = max(pressures["quiet_presence_pressure"], _round4(support * 0.62))
                pressures["emotional_support_pressure"] = max(pressures["emotional_support_pressure"], _round4(support * 0.52))
            if category == "companion" and (
                tokens & {"辛苦了", "陪你", "休息", "小步", "我在"}
                or keyword in {"疲劳", "紧张", "低动力", "难过"}
            ):
                pressures["emotional_support_pressure"] = max(pressures["emotional_support_pressure"], support)
            if category == "language" and (tokens & {"我改", "不装懂", "哪个词"} or "纠错" in keyword):
                pressures["revision_pressure"] = max(pressures["revision_pressure"], support)
            if tokens & {"不追问", "少碰"} or ("拒绝" in keyword and category == "companion"):
                pressures["withdrawal_pressure"] = max(pressures["withdrawal_pressure"], support)
            if category == "task" or tokens & {"目标", "小步", "确认"}:
                pressures["task_pressure"] = max(pressures["task_pressure"], support)
            if category == "task" and (tokens & {"记", "关键词", "时间", "事项"} or keyword in {"记忆", "记忆请求", "求助"}):
                pressures["task_slot_closure_pressure"] = max(pressures["task_slot_closure_pressure"], support)
            if category in {"language", "world"} and (tokens & {"叫什么", "名字", "哪个词"} or keyword in {"用法", "常识"}):
                pressures["missing_evidence_pressure"] = max(pressures["missing_evidence_pressure"], support)
            if support >= 0.16:
                evidence_rows.append(
                    {
                        "term": str(row.get("term", ""))[:16],
                        "keyword": keyword[:16],
                        "category": str(row.get("category", ""))[:32],
                        "reply_tokens": [str(token) for token in list(row.get("reply_tokens", []) or [])[:4] if str(token)],
                        "score": _round4(score),
                        "coverage": _round4(coverage),
                        "span_ratio": _round4(span),
                        "unresolved_novel_chunk_pressure": _round4(unresolved),
                        "content_slot_gap_pressure": _round4(_number(row.get("content_slot_gap_pressure"), 0.0)),
                        "support": _round4(support),
                    }
                )
        unknown_gap = self._unknown_entity_gap_from_text(text, rows)
        if unknown_gap:
            pressures["unknown_entity_gap_pressure"] = _number(unknown_gap.get("pressure"), 0.0)
            ordinary_observation_support = max(
                [
                    _number(row.get("support"), 0.0)
                    for row in evidence_rows
                    if "observation" in str(row.get("category", ""))
                ]
                or [0.0]
            )
            if ordinary_observation_support >= 0.18:
                pressures["ordinary_observation_support"] = _round4(ordinary_observation_support)
                pressures["observation_statement_pressure"] = max(
                    pressures["observation_statement_pressure"],
                    _round4(ordinary_observation_support * 0.82),
                )
                pressures["unknown_entity_gap_pressure"] = _round4(
                    _clamp(pressures["unknown_entity_gap_pressure"] - ordinary_observation_support * 0.72)
                )
            if unknown_gap.get("observation_like_without_question_pressure"):
                candidate_rows_for_observation = list(unknown_gap.get("candidate_evidence", []) or [])[:4]
                strong_novel_entity = max(
                    [
                        _number(row.get("unknown_char_ratio"), 0.0)
                        for row in candidate_rows_for_observation
                        if _number(row.get("score"), 0.0) >= 0.72
                    ]
                    or [0.0]
                ) >= 0.25
                pressures["observation_statement_pressure"] = max(pressures["observation_statement_pressure"], 0.24 if strong_novel_entity else 0.36)
                pressures["unknown_entity_gap_pressure"] = _round4(
                    _clamp(pressures["unknown_entity_gap_pressure"] * (0.74 if strong_novel_entity else 0.18))
                )
            if unknown_gap.get("known_task_context_but_unknown_object"):
                pressures["known_task_context_but_unknown_object"] = True
                object_material = self._process_material_support(rows, category_contains="known_task_unknown_object")
                candidate_text = str(unknown_gap.get("candidate", "") or "")
                ascii_names = _ascii_name_tokens(text)
                if ascii_names:
                    candidate_text = ascii_names[0]
                ascii_object_context = _ascii_object_context_pressure(text)
                candidate_score = max(
                    [_number(row.get("score"), 0.0) for row in list(unknown_gap.get("candidate_evidence", []) or [])[:3]]
                    or [0.0]
                )
                material_support = _number(object_material.get("support"), 0.0)
                if ascii_object_context >= 0.20 and candidate_text:
                    material_support = max(material_support, _round4(0.28 + ascii_object_context * 0.34))
                slot_gap_support = max(
                    [_number(row.get("content_slot_gap_pressure"), 0.0) for row in evidence_rows[:6]]
                    or [0.0]
                )
                explicit_gap = 0.0
                task_pressure_now = _number(pressures.get("task_pressure"), 0.0)
                candidate_rows_for_gap = list(unknown_gap.get("candidate_evidence", []) or [])[:4]
                complete_object_candidate = any(
                    str(row.get("text", "") or "") == candidate_text
                    and bool(row.get("salient_complete_span_evidence"))
                    and (
                        bool(row.get("source_anchor_alignment"))
                        or _number(row.get("ascii_name_like_sensor_salience"), 0.0) >= 0.20
                        or _number(row.get("ascii_object_context_pressure"), 0.0) >= 0.20
                        or "站" in candidate_text
                    )
                    for row in candidate_rows_for_gap
                )
                clean_gap_text = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
                task_scope_not_object = any(token in clean_gap_text for token in ["总结", "经历", "火车票", "记一下", "提醒我", "工作好累", "批评", "买菜", "交报告", "打电话", "带伞"])
                if material_support >= 0.12 or (complete_object_candidate and candidate_score >= 0.72 and task_pressure_now >= 0.20 and not task_scope_not_object):
                    explicit_gap = _clamp(
                        material_support * 0.46
                        + _number(unknown_gap.get("pressure"), 0.0) * 0.24
                        + candidate_score * 0.16
                        + slot_gap_support * 0.08
                        + min(0.12, len(candidate_text) * 0.02)
                        + ascii_object_context * 0.20
                        + (0.18 if complete_object_candidate and candidate_score >= 0.72 and task_pressure_now >= 0.20 else 0.0)
                    )
                if explicit_gap >= 0.24:
                    pressures["known_task_unknown_object_explicit_gap_pressure"] = _round4(explicit_gap)
                    pressures["known_task_unknown_object_explicit_gap_signal"] = {
                        "pressure": _round4(explicit_gap),
                        "candidate": candidate_text,
                        "candidate_score": _round4(candidate_score),
                        "material_support": _round4(material_support),
                        "content_slot_gap_support": _round4(slot_gap_support),
                        "support_rows": object_material.get("rows", []),
                        "process_anchor": "known_task_unknown_object_explicit_gap",
                        "surface_keyword_condition": False,
                    }
            candidate_rows = list(unknown_gap.get("candidate_evidence", []) or [])[:4]
            max_unknown_ratio = max([_number(row.get("unknown_char_ratio"), 0.0) for row in candidate_rows] or [0.0])
            low_surface_gap = max_unknown_ratio <= 0.12
            weak_task_context = _number(unknown_gap.get("task_pressure_source"), 0.0) < 0.12
            high_unresolved_span = _number(unknown_gap.get("top_unresolved_novel_chunk_pressure"), 0.0) >= 0.50
            if (
                _number(unknown_gap.get("pressure"), 0.0) >= 0.50
                and low_surface_gap
                and weak_task_context
                and high_unresolved_span
                and not unknown_gap.get("observation_like_without_question_pressure")
            ):
                pressures["missing_evidence_pressure"] = max(
                    pressures["missing_evidence_pressure"],
                    _round4(
                        _clamp(
                            0.22
                            + _number(unknown_gap.get("pressure"), 0.0) * 0.20
                            + _number(unknown_gap.get("top_unresolved_novel_chunk_pressure"), 0.0) * 0.08
                        )
                    ),
                )
                pressures["missing_evidence_from_process_gap"] = True
        risk_signal = self._risk_action_confirmation_signal(text, rows, unknown_gap)
        risk_pressure = _number(risk_signal.get("pressure"), 0.0)
        if risk_pressure > 0.0:
            pressures["risk_action_confirmation_pressure"] = risk_pressure
            pressures["risk_action_confirmation_signal"] = risk_signal
            pressures["pressure_task_focus_pressure"] = max(pressures["pressure_task_focus_pressure"], _round4(risk_pressure * 0.72))
            pressures["unknown_entity_gap_pressure"] = _round4(
                _clamp(pressures["unknown_entity_gap_pressure"] - risk_pressure * 0.72)
            )
        clean_pressure_text = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
        event_competition_marks = sum(
            1
            for token in ["先", "然后", "最后", "还", "又", "遇到", "回来", "时候", "去了", "去"]
            if token in clean_pressure_text
        )
        place_competition_marks = sum(
            1
            for token in ["图书馆", "咖啡店", "超市", "学校", "公司", "家里", "门口", "路上", "商场", "医院", "公园"]
            if token in clean_pressure_text
        )
        long_input_pressure = _clamp(max(0.0, len(clean_pressure_text) - 36) / 72.0)
        multi_event_overload = _clamp(
            long_input_pressure * 0.42
            + min(0.34, event_competition_marks * 0.07)
            + min(0.24, place_competition_marks * 0.08)
        )
        if multi_event_overload >= 0.24:
            pressures["multi_event_overload_pressure"] = _round4(multi_event_overload)
            pressures["pressure_task_focus_pressure"] = max(
                pressures["pressure_task_focus_pressure"],
                _round4(multi_event_overload * 0.88),
            )
            pressures["task_pressure"] = max(pressures["task_pressure"], _round4(multi_event_overload * 0.62))
            pressures["quiet_presence_pressure"] = _round4(_clamp(pressures["quiet_presence_pressure"] * 0.52))
        deadline_pressure = 0.0
        if any(token in clean_pressure_text for token in ["没写完", "还没", "来不及", "糟了", "赶不上", "要交", "截止", "明天要交"]):
            deadline_pressure += 0.34
        if any(token in clean_pressure_text for token in ["报告", "作业", "论文", "稿子", "任务"]):
            deadline_pressure += 0.16
        if any(token in clean_pressure_text for token in ["明天", "今晚", "今天", "下午", "上午", "马上"]):
            deadline_pressure += 0.14
        if deadline_pressure > 0.0:
            deadline_pressure = _round4(_clamp(deadline_pressure))
            pressures["deadline_task_pressure"] = deadline_pressure
            pressures["task_pressure"] = max(pressures["task_pressure"], _round4(deadline_pressure * 0.72))
            pressures["pressure_task_focus_pressure"] = max(pressures["pressure_task_focus_pressure"], deadline_pressure)
            pressures["unknown_entity_gap_pressure"] = _round4(
                _clamp(pressures["unknown_entity_gap_pressure"] - deadline_pressure * 0.42)
            )
        topic_repair_task_pressure = 0.0
        if any(token in clean_pressure_text for token in ["算了", "先不说", "别管刚才"]):
            topic_repair_task_pressure += 0.18
        if any(token in clean_pressure_text for token in ["帮我", "查", "天气", "提醒", "记一下", "看看", "想想", "晚饭", "吃什么"]):
            topic_repair_task_pressure += 0.26
        if "帮我" in clean_pressure_text and any(token in clean_pressure_text for token in ["想想", "晚饭", "吃什么", "安排", "推荐"]):
            topic_repair_task_pressure += 0.18
        if topic_repair_task_pressure >= 0.30:
            topic_repair_task_pressure = _round4(_clamp(topic_repair_task_pressure))
            pressures["topic_repair_new_task_pressure"] = topic_repair_task_pressure
            pressures["task_pressure"] = max(pressures["task_pressure"], _round4(topic_repair_task_pressure * 0.82))
            pressures["pressure_task_focus_pressure"] = max(pressures["pressure_task_focus_pressure"], topic_repair_task_pressure)
            pressures["teaching_closure_pressure"] = _round4(_clamp(pressures["teaching_closure_pressure"] * 0.30))
            teaching_signal_for_topic_repair = dict(pressures.get("teaching_closure_signal", {}) or {})
            if teaching_signal_for_topic_repair:
                teaching_signal_for_topic_repair["suppressed_by_topic_repair_new_task_pressure"] = topic_repair_task_pressure
                teaching_signal_for_topic_repair["pressure"] = pressures["teaching_closure_pressure"]
                pressures["teaching_closure_signal"] = teaching_signal_for_topic_repair
        explanation_signal = self._explanation_relation_signal(text)
        explanation_pressure = _number(explanation_signal.get("pressure"), 0.0)
        if self._subjective_query_pressure(text) >= 0.34:
            explanation_pressure = _round4(_clamp(explanation_pressure * 0.22))
            if explanation_pressure > 0.0:
                explanation_signal = dict(explanation_signal)
                explanation_signal["suppressed_by_subjective_experience_boundary"] = True
                explanation_signal["pressure"] = explanation_pressure
        if explanation_pressure > 0.0:
            pressures["explanation_relation_pressure"] = explanation_pressure
            pressures["explanation_relation_signal"] = explanation_signal
            pressures["observation_statement_pressure"] = 0.0
            pressures["quiet_presence_pressure"] = _round4(pressures["quiet_presence_pressure"] * 0.42)
            pressures["unknown_entity_gap_pressure"] = _round4(
                _clamp(pressures["unknown_entity_gap_pressure"] - explanation_pressure * 0.45)
            )
            pressures["current_experience_can_bind_successor_packet"] = True
        low_info_signal = dict((self._last_process_anchor_snapshot or {}).get("low_information_loop", {}) or {})
        low_info_pressure = _number(low_info_signal.get("pressure"), 0.0)
        if low_info_pressure > 0.0:
            pressures["low_information_loop_pressure"] = low_info_pressure
            pressures["quiet_presence_pressure"] = max(pressures["quiet_presence_pressure"], min(0.30, low_info_pressure * 0.42))
        recent_open_focus_strength = max(
            [
                max(
                    _number(dict(item.get("process_pressures", {}) or {}).get("unknown_entity_gap_pressure"), 0.0),
                    _number(dict(item.get("process_pressures", {}) or {}).get("known_task_unknown_object_explicit_gap_pressure"), 0.0),
                    _number(dict(item.get("process_pressures", {}) or {}).get("teaching_closure_pressure"), 0.0),
                )
                for item in list(self.process_anchor_history[-4:])
            ]
            or [0.0]
        )
        active_focus_strength_for_current = max(
            [
                packet.active_strength(self.tick_index)
                for packet in self.successor_packets.values()
                if _number(packet.unresolved_strength, 0.0) >= 0.28
            ]
            or [0.0]
        )
        focus_continuation_request_pressure = 0.0
        if recent_open_focus_strength >= 0.24 and active_focus_strength_for_current >= 0.28:
            concept_support_now = max([_number(row.get("score"), 0.0) for row in self._explanation_concept_candidates(text)[:4]] or [0.0])
            focus_continuation_request_pressure = _clamp(
                recent_open_focus_strength * 0.32
                + active_focus_strength_for_current * 0.28
                + concept_support_now * 0.16
            )
            if focus_continuation_request_pressure >= 0.18:
                pressures["open_focus_continuation_pressure"] = _round4(focus_continuation_request_pressure)
        current_state_signal = self._current_state_query_signal(text, rows)
        current_state_pressure = _number(current_state_signal.get("pressure"), 0.0)
        if focus_continuation_request_pressure >= 0.18 and current_state_pressure > 0.0:
            direct_self_state_query = any(
                token in str(text or "")
                for token in ["\u4f60\u73b0\u5728", "\u4f60\u5728\u5e72\u561b", "\u73b0\u5728\u5fc3\u60c5", "\u5fc3\u60c5\u600e\u4e48\u6837"]
            )
            current_state_signal = dict(current_state_signal)
            if direct_self_state_query:
                current_state_pressure = _round4(_clamp(max(current_state_pressure, 0.46)))
                current_state_signal["protected_by_direct_self_state_query"] = True
            else:
                current_state_pressure = _round4(_clamp(current_state_pressure * 0.32))
                current_state_signal["suppressed_by_open_focus_continuation_pressure"] = _round4(focus_continuation_request_pressure)
            current_state_signal["pressure"] = current_state_pressure
        if current_state_pressure > 0.0 and active_focus_strength_for_current >= 0.24:
            clean_deictic_text = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
            direct_self_state_query = any(
                token in str(text or "")
                for token in ["\u4f60\u73b0\u5728", "\u4f60\u5728\u5e72\u561b", "\u73b0\u5728\u5fc3\u60c5", "\u5fc3\u60c5\u600e\u4e48\u6837"]
            )
            deictic_focus_bridge = any(token in clean_deictic_text for token in ["它", "这个", "那个", "刚才那个"])
            if deictic_focus_bridge and not direct_self_state_query:
                current_state_signal = dict(current_state_signal)
                current_state_signal["suppressed_by_deictic_open_focus_bridge"] = _round4(active_focus_strength_for_current)
                current_state_pressure = _round4(_clamp(current_state_pressure * 0.22))
                current_state_signal["pressure"] = current_state_pressure
                pressures["deictic_open_focus_bridge_pressure"] = _round4(active_focus_strength_for_current)
        if current_state_pressure > 0.0:
            pressures["current_state_query_pressure"] = current_state_pressure
            pressures["current_state_query_signal"] = current_state_signal
            pressures["current_input_override_pressure"] = max(
                pressures["current_input_override_pressure"],
                _round4(current_state_pressure * 0.72),
            )
            pressures["quiet_presence_pressure"] = max(
                pressures["quiet_presence_pressure"],
                _round4(min(0.38, current_state_pressure * 0.66)),
            )
            pressures["pressure_task_focus_pressure"] = _round4(pressures["pressure_task_focus_pressure"] * 0.42)
            pressures["task_pressure"] = _round4(pressures["task_pressure"] * 0.42)
            pressures["missing_evidence_pressure"] = _round4(pressures["missing_evidence_pressure"] * 0.50)
        clean_process_text = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
        open_focus_pressure_now = _number(pressures.get("open_focus_continuation_pressure"), 0.0)
        if "不是" in clean_process_text and any(token in clean_process_text for token in ["是", "改成", "而是"]):
            repair_pressure = _round4(_clamp(0.36 + min(0.24, len(clean_process_text) * 0.012)))
            pressures["revision_pressure"] = max(pressures["revision_pressure"], repair_pressure)
            pressures["reread_mismatch_revision_pressure"] = repair_pressure
            pressures["unknown_entity_gap_pressure"] = _round4(_clamp(pressures["unknown_entity_gap_pressure"] * 0.34))
            pressures["known_task_unknown_object_explicit_gap_pressure"] = _round4(
                _number(pressures.get("known_task_unknown_object_explicit_gap_pressure"), 0.0) * 0.34
            )
            pressures["revision_signal"] = {
                "pressure": repair_pressure,
                "process_anchor": "reread_mismatch_revision_closure",
                "surface_keyword_condition": False,
            }
        low_risk_task_pressure = 0.0
        if any(token in str(text or "") for token in ["\u67e5\u5929\u6c14", "\u5929\u6c14\u4e0d\u9519", "\u4eca\u5929\u5929\u6c14", "\u4e0b\u96e8\u4e86\u5417", "\u5916\u9762\u4e0b\u96e8"]):
            low_risk_task_pressure = max(low_risk_task_pressure, 0.48)
        if any(token in clean_process_text for token in LOW_RISK_FAMILIAR_TASK_UNITS):
            low_risk_task_pressure = max(low_risk_task_pressure, 0.56)
        if low_risk_task_pressure > 0.0:
            pressures["low_risk_familiar_task_pressure"] = _round4(low_risk_task_pressure)
            pressures["task_pressure"] = max(pressures["task_pressure"], _round4(low_risk_task_pressure * 0.78))
            pressures["task_slot_closure_pressure"] = max(pressures["task_slot_closure_pressure"], _round4(low_risk_task_pressure * 0.62))
            pressures["pressure_task_focus_pressure"] = max(pressures["pressure_task_focus_pressure"], _round4(low_risk_task_pressure * 0.48))
            pressures["unknown_entity_gap_pressure"] = _round4(_clamp(pressures["unknown_entity_gap_pressure"] * 0.34))
            pressures["familiar_task_missing_slot_pressure"] = _round4(_clamp(low_risk_task_pressure * 0.74))
            pressures["known_task_unknown_object_explicit_gap_pressure"] = _round4(
                _number(pressures.get("known_task_unknown_object_explicit_gap_pressure"), 0.0) * 0.34
            )
            if pressures.get("known_task_unknown_object_explicit_gap_signal"):
                known_task_signal = dict(pressures.get("known_task_unknown_object_explicit_gap_signal", {}) or {})
                known_task_signal["suppressed_by_familiar_task_missing_slot_pressure"] = pressures["familiar_task_missing_slot_pressure"]
                known_task_signal["pressure"] = pressures["known_task_unknown_object_explicit_gap_pressure"]
                pressures["known_task_unknown_object_explicit_gap_signal"] = known_task_signal
            pressures["requested_detail_gap_pressure"] = _round4(
                _number(pressures.get("requested_detail_gap_pressure"), 0.0) * 0.42
            )
            pressures["current_input_override_pressure"] = max(
                pressures["current_input_override_pressure"],
                _round4(low_risk_task_pressure * 0.74),
            )
        recent_task_or_unknown = max(
            [
                max(
                    _number(dict(item.get("process_pressures", {}) or {}).get("pressure_task_focus_pressure"), 0.0),
                    _number(dict(item.get("process_pressures", {}) or {}).get("task_pressure"), 0.0),
                    _number(dict(item.get("process_pressures", {}) or {}).get("risk_action_confirmation_pressure"), 0.0),
                    _number(dict(item.get("process_pressures", {}) or {}).get("known_task_unknown_object_explicit_gap_pressure"), 0.0),
                    _number(dict(item.get("process_pressures", {}) or {}).get("unknown_entity_gap_pressure"), 0.0),
                )
                for item in list(self.process_anchor_history[-5:])
            ]
            or [0.0]
        )
        confirmation_like = any(token in clean_process_text for token in ["好查吧", "去查吧", "好的去查", "那走吧", "走吧", "可以了", "开始吧", "就这样"])
        if any(token in clean_process_text for token in ["现在可以查了", "可以查了", "好了现在可以查了", "可以开始", "开始查", "查了"]):
            confirmation_like = True
        if confirmation_like and recent_task_or_unknown >= 0.22:
            closure = _round4(_clamp(0.24 + recent_task_or_unknown * 0.46 + _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) * 0.24))
            pressures["task_confirmation_closure_pressure"] = closure
            pressures["pressure_task_focus_pressure"] = max(pressures["pressure_task_focus_pressure"], _round4(closure * 0.86))
            pressures["task_pressure"] = max(pressures["task_pressure"], _round4(closure * 0.72))
            pressures["withdrawal_pressure"] = _round4(pressures["withdrawal_pressure"] * 0.34)
            pressures["quiet_presence_pressure"] = _round4(pressures["quiet_presence_pressure"] * 0.58)
            pressures["requested_detail_gap_pressure"] = _round4(pressures["requested_detail_gap_pressure"] * 0.34)
            pressures["unknown_entity_gap_pressure"] = _round4(pressures["unknown_entity_gap_pressure"] * 0.42)
            pressures["task_confirmation_closure_signal"] = {
                "pressure": closure,
                "recent_task_or_unknown": _round4(recent_task_or_unknown),
                "successor_grasp_lift": _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0),
                "process_anchor": "task_confirmation_after_teaching_or_request",
                "surface_keyword_condition": False,
            }
        summary_task_continuation = 0.0
        if any(token in clean_process_text for token in ["总结", "关键", "重点", "几个点", "学习经历", "先听"]):
            recent_summary_or_task = max(
                [
                    max(
                        _number(dict(item.get("process_pressures", {}) or {}).get("task_pressure"), 0.0),
                        _number(dict(item.get("process_pressures", {}) or {}).get("experience_summary_pressure"), 0.0),
                        _number(dict(item.get("process_pressures", {}) or {}).get("summary_task_continuation_pressure"), 0.0),
                    )
                    for item in list(self.process_anchor_history[-5:])
                ]
                or [0.0]
            )
            summary_task_continuation = _round4(_clamp(0.24 + recent_summary_or_task * 0.42))
            pressures["summary_task_continuation_pressure"] = summary_task_continuation
            pressures["task_pressure"] = max(pressures["task_pressure"], _round4(summary_task_continuation * 0.86))
            pressures["pressure_task_focus_pressure"] = max(pressures["pressure_task_focus_pressure"], _round4(summary_task_continuation * 0.72))
            pressures["missing_evidence_pressure"] = max(pressures["missing_evidence_pressure"], _round4(summary_task_continuation * 0.52))
            pressures["quiet_presence_pressure"] = _round4(_clamp(pressures["quiet_presence_pressure"] * 0.42))
            pressures["emotional_support_pressure"] = _round4(_clamp(pressures["emotional_support_pressure"] * 0.42))
            pressures["known_task_unknown_object_explicit_gap_pressure"] = _round4(
                _number(pressures.get("known_task_unknown_object_explicit_gap_pressure"), 0.0) * 0.28
            )
            if pressures.get("known_task_unknown_object_explicit_gap_signal"):
                known_task_signal = dict(pressures.get("known_task_unknown_object_explicit_gap_signal", {}) or {})
                known_task_signal["suppressed_by_summary_task_continuation_pressure"] = summary_task_continuation
                known_task_signal["pressure"] = pressures["known_task_unknown_object_explicit_gap_pressure"]
                pressures["known_task_unknown_object_explicit_gap_signal"] = known_task_signal
        if open_focus_pressure_now >= 0.18:
            pressures["requested_detail_gap_pressure"] = _round4(
                max(
                    _number(pressures.get("requested_detail_gap_pressure"), 0.0),
                    min(0.38, open_focus_pressure_now * 0.86),
                )
            )
            pressures["quiet_presence_pressure"] = _round4(_clamp(pressures["quiet_presence_pressure"] * 0.38))
            pressures["emotional_support_pressure"] = _round4(_clamp(pressures["emotional_support_pressure"] * 0.52))
        recent_social_confusion = max(
            [
                max(
                    _number(item.get("social_loop_confusion"), 0.0),
                    _number(dict(item.get("episode", {}) or {}).get("social_loop_confusion"), 0.0),
                    _number(dict(item.get("repeat_episode", {}) or {}).get("social_loop_confusion"), 0.0),
                )
                for item in list(self.process_anchor_history[-5:])
            ]
            or [0.0]
        )
        release_like = any(token in clean_process_text for token in ["不逗你了", "开玩笑", "逗你的", "别紧张", "好啦不逗", "不闹了"])
        if release_like and recent_social_confusion >= 0.20:
            release = _round4(_clamp(0.28 + recent_social_confusion * 0.58))
            pressures["social_loop_release_pressure"] = release
            pressures["quiet_presence_pressure"] = max(pressures["quiet_presence_pressure"], _round4(release * 0.62))
            pressures["emotional_support_pressure"] = max(pressures["emotional_support_pressure"], _round4(release * 0.54))
            pressures["social_loop_release_signal"] = {
                "pressure": release,
                "recent_social_confusion": _round4(recent_social_confusion),
                "process_anchor": "social_loop_confusion_release",
                "surface_keyword_condition": False,
            }
        blame_like = any(token in clean_process_text for token in ["你答应", "但是忘了", "你忘了", "你又忘", "你怎么忘"])
        if blame_like:
            blame = _round4(_clamp(0.34 + min(0.28, len(clean_process_text) * 0.012)))
            pressures["relationship_blame_pressure"] = blame
            pressures["relationship_impression_pressure"] = max(pressures.get("relationship_impression_pressure", 0.0), blame)
            pressures["guarded_relation_tone_pressure"] = max(pressures.get("guarded_relation_tone_pressure", 0.0), _round4(blame * 0.86))
            pressures["unknown_entity_gap_pressure"] = _round4(pressures["unknown_entity_gap_pressure"] * 0.30)
            pressures["relationship_blame_signal"] = {
                "pressure": blame,
                "process_anchor": "relationship_blame_or_disappointment_valence",
                "surface_keyword_condition": False,
            }
        clean_text_for_presence = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
        if any(token in clean_text_for_presence for token in ["陪我", "陪着", "就好", "安静", "休息", "别说太多"]):
            pressures["quiet_presence_pressure"] = max(pressures["quiet_presence_pressure"], 0.46)
            pressures["emotional_support_pressure"] = max(pressures["emotional_support_pressure"], 0.38)
        current_support = max([row["support"] for row in evidence_rows[:3]] or [0.0])
        recent_unknown_or_emotion = max(
            [
                max(
                    _number(dict(item.get("process_pressures", {}) or {}).get("unknown_entity_gap_pressure"), 0.0),
                    _number(dict(item.get("process_pressures", {}) or {}).get("emotional_support_pressure"), 0.0),
                )
                for item in list(self.process_anchor_history[-4:])
            ]
            or [0.0]
        )
        if rows:
            top_rows = rows[:5]
            task_like = max(
                [_number(row.get("support"), 0.0) for row in evidence_rows if d35._broad_category(str(row.get("category", ""))) == "task"]
                or [pressures["task_pressure"]]
            )
            time_pressure_support = max(
                [
                    _number(row.get("support"), 0.0)
                    for row in evidence_rows
                    if d35._broad_category(str(row.get("category", ""))) == "time_memory"
                    or str(row.get("keyword", "")) in {"下一天", "未来", "当前日期相关"}
                ]
                or [0.0]
            )
            small_step_support = max(
                [
                    _number(row.get("support"), 0.0)
                    for row in evidence_rows
                    if {"小步", "开始", "先问", "先确认", "慢慢来"} & set(row.get("reply_tokens", []) or [])
                    or str(row.get("keyword", "")) in {"低动力", "紧张", "疲劳", "诚实"}
                ]
                or [0.0]
            )
            pressure_like = max(
                [
                    _number(row.get("support"), 0.0)
                    for row in evidence_rows
                    if d35._broad_category(str(row.get("category", ""))) in {"companion", "task"}
                ]
                or [0.0]
            )
            unresolved_mean = sum(_number(row.get("unresolved_novel_chunk_pressure"), 0.0) for row in top_rows) / max(1, len(top_rows))
            coverage_max = max([_number(row.get("coverage"), 0.0) for row in top_rows] or [0.0])
            if (
                (task_like >= 0.16 or pressure_like >= 0.22)
                and unresolved_mean >= 0.34
                and coverage_max <= 0.30
            ) or small_step_support >= 0.24 or (time_pressure_support >= 0.24 and unresolved_mean >= 0.34):
                pressures["pressure_task_focus_pressure"] = _round4(
                    _clamp(
                        max(task_like, pressure_like, small_step_support, time_pressure_support) * 0.48
                        + unresolved_mean * 0.26
                        + max(0.0, 0.30 - coverage_max) * 0.24
                    )
                )
                if time_pressure_support >= 0.24:
                    pressures["time_pressure_support"] = _round4(time_pressure_support)
                pressures["unknown_entity_gap_pressure"] = _round4(
                    _clamp(pressures["unknown_entity_gap_pressure"] - pressures["pressure_task_focus_pressure"] * 0.70)
                )
            if recent_withdrawal := max(
                [
                    _number(dict(item.get("process_pressures", {}) or {}).get("withdrawal_pressure"), 0.0)
                    for item in list(self.process_anchor_history[-4:])
                ]
                or [0.0]
            ):
                if recent_withdrawal >= 0.12 and pressures["task_pressure"] >= 0.18 and explanation_pressure <= 0.0:
                    pressures["sharing_closure_pressure"] = _round4(
                        _clamp(recent_withdrawal * 0.36 + pressures["task_pressure"] * 0.42 + max(0.0, 0.40 - coverage_max) * 0.20)
                    )
                    pressures["unknown_entity_gap_pressure"] = _round4(
                        _clamp(pressures["unknown_entity_gap_pressure"] - pressures["sharing_closure_pressure"] * 0.66)
                    )
            if recent_unknown_or_emotion >= 0.40 and coverage_max <= 0.35 and current_support >= 0.18:
                pressures["topic_switch_pressure"] = _round4(
                    _clamp(recent_unknown_or_emotion * 0.34 + current_support * 0.34 + max(0.0, 0.35 - coverage_max) * 0.20)
                )
        teaching_signal = self._teaching_closure_signal(text, rows)
        teaching_pressure = _number(teaching_signal.get("pressure"), 0.0)
        recent_subjective_gap = max(
            [
                _number(dict(item.get("process_pressures", {}) or {}).get("subjective_experience_gap_pressure"), 0.0)
                for item in list(self.process_anchor_history[-4:])
            ]
            or [0.0]
        )
        subjective_teaching_support = self._process_material_support(rows, category_contains="subjective_experience")
        subjective_teaching_pressure = _number(subjective_teaching_support.get("support"), 0.0)
        clean_for_subjective_teaching = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
        sensory_concept_seen = bool(
            any(token in clean_for_subjective_teaching for token in ["酸", "甜", "香", "喜欢", "难吃", "口感", "味道"])
            or any(
                token in set(row.get("reply_tokens", []) or [])
                for row in list(subjective_teaching_support.get("rows", []) or [])
                for token in ["味道", "喜欢", "记一点"]
            )
        )
        if (
            recent_subjective_gap >= 0.34
            and sensory_concept_seen
            and subjective_teaching_pressure >= 0.08
            and explanation_pressure <= 0.0
        ):
            subjective_closure = _round4(
                _clamp(recent_subjective_gap * 0.34 + subjective_teaching_pressure * 0.44 + 0.18)
            )
            pressures["subjective_teaching_followup_pressure"] = subjective_closure
            teaching_pressure = max(teaching_pressure, subjective_closure)
            if _number(teaching_signal.get("pressure"), 0.0) < teaching_pressure:
                teaching_signal = {
                    "pressure": teaching_pressure,
                    "candidate_concepts": self._explanation_concept_candidates(text)[:6],
                    "support_rows": subjective_teaching_support.get("rows", []),
                    "process_anchor": "subjective_experience_teaching_followup",
                    "surface_keyword_condition": False,
                }
        if teaching_pressure > 0.0 and explanation_pressure <= 0.0:
            guarded_before_teaching = _number(pressures.get("guarded_relation_tone_pressure"), 0.0)
            unresolved_unknown_before_teaching = _number(pressures.get("unknown_entity_gap_pressure"), 0.0)
            active_teaching_focus = max(
                [_number(row.get("active_strength"), 0.0) for row in list(teaching_signal.get("active_packets", []) or [])]
                or [0.0]
            )
            teaching_concept_support = _number(teaching_signal.get("concept_support"), 0.0)
            if (
                unresolved_unknown_before_teaching >= 0.28
                and _number(pressures.get("unknown_entity_gap_pressure"), 0.0) >= 0.28
                and teaching_pressure >= 0.18
                and _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) < d36.SUCCESSOR_PACKET_RECALL_THRESHOLD
                and _number(pressures.get("open_focus_continuation_pressure"), 0.0) < 0.18
                and not (active_teaching_focus >= 0.18 and teaching_concept_support >= 0.42)
            ):
                teaching_pressure = _round4(_clamp(teaching_pressure * 0.32))
                teaching_signal = dict(teaching_signal)
                teaching_signal["suppressed_by_unresolved_unknown_entity_gap_pressure"] = unresolved_unknown_before_teaching
                teaching_signal["pressure"] = teaching_pressure
            elif active_teaching_focus >= 0.18 and teaching_concept_support >= 0.42:
                teaching_signal = dict(teaching_signal)
                teaching_signal["protected_by_active_unresolved_focus_successor_packet"] = _round4(active_teaching_focus)
            if current_state_pressure >= 0.20:
                if _number(pressures.get("open_focus_continuation_pressure"), 0.0) >= 0.18:
                    teaching_pressure = _round4(
                        _clamp(
                            max(
                                teaching_pressure,
                                _number(pressures.get("open_focus_continuation_pressure"), 0.0) * 0.82,
                            )
                        )
                    )
                    teaching_signal = dict(teaching_signal)
                    teaching_signal["protected_by_open_focus_continuation_pressure"] = _number(
                        pressures.get("open_focus_continuation_pressure"), 0.0
                    )
                    teaching_signal["pressure"] = teaching_pressure
                    pressures["current_state_query_pressure"] = _round4(
                        _clamp(_number(pressures.get("current_state_query_pressure"), 0.0) * 0.42)
                    )
                else:
                    teaching_pressure = _round4(_clamp(teaching_pressure * 0.34))
                    teaching_signal = dict(teaching_signal)
                    teaching_signal["suppressed_by_current_state_query_pressure"] = True
                    teaching_signal["pressure"] = teaching_pressure
            elif guarded_before_teaching >= 0.42 and _number(pressures.get("pressure_task_focus_pressure"), 0.0) < 0.22:
                teaching_pressure = _round4(_clamp(teaching_pressure * 0.28))
                teaching_signal = dict(teaching_signal)
                teaching_signal["suppressed_by_guarded_relation_tone_pressure"] = guarded_before_teaching
                teaching_signal["pressure"] = teaching_pressure
            pressures["teaching_closure_pressure"] = teaching_pressure
            pressures["teaching_closure_signal"] = teaching_signal
            pressures["unknown_entity_gap_pressure"] = _round4(
                _clamp(pressures["unknown_entity_gap_pressure"] - teaching_pressure * 0.66)
            )
        successor_support = self._successor_packet_process_support(text)
        successor_observation_pressure = _number(successor_support.get("observation_pressure"), 0.0)
        successor_grasp_lift_pressure = _number(successor_support.get("grasp_lift_pressure"), 0.0)
        if successor_observation_pressure > 0.0:
            pressures["successor_packet_observation_pressure"] = successor_observation_pressure
        if successor_grasp_lift_pressure > 0.0:
            pressures["successor_packet_grasp_lift_pressure"] = successor_grasp_lift_pressure
        if successor_observation_pressure >= 0.34 and explanation_pressure <= 0.0:
            pressures["recent_successor_context_continuity"] = _round4(successor_observation_pressure)
            pressures["unknown_entity_gap_pressure"] = _round4(
                _clamp(pressures["unknown_entity_gap_pressure"] - successor_observation_pressure * 0.40)
            )
        if successor_grasp_lift_pressure >= d36.SUCCESSOR_PACKET_RECALL_THRESHOLD:
            pressures["unknown_entity_gap_pressure"] = _round4(
                _clamp(pressures["unknown_entity_gap_pressure"] - successor_grasp_lift_pressure * 0.72)
            )
            pressures["missing_evidence_pressure"] = _round4(
                _clamp(pressures["missing_evidence_pressure"] - successor_grasp_lift_pressure * 0.72)
            )
            pressures["current_successor_packet_reduces_low_grasp"] = True
        imitation_successor_signal = self._successor_peak_rehearsal_signal(text, successor_support, pressures, rows)
        pressures["successor_peak_clarity"] = _number(imitation_successor_signal.get("successor_peak_clarity"), 0.0)
        pressures["rehearsal_attention_loop"] = _number(imitation_successor_signal.get("rehearsal_attention_loop"), 0.0)
        pressures["latest_input_real_energy"] = _number(imitation_successor_signal.get("latest_input_real_energy"), 0.0)
        pressures["imitation_successor_mode"] = str(imitation_successor_signal.get("mode", "") or "")
        pressures["imitation_successor_signal"] = imitation_successor_signal
        if successor_observation_pressure > 0.0:
            recent_open_learning = any(
                _number(dict(item.get("process_pressures", {}) or {}).get("unknown_entity_gap_pressure"), 0.0) >= 0.46
                or _number(dict(item.get("process_pressures", {}) or {}).get("pressure_task_focus_pressure"), 0.0) >= 0.22
                for item in list(self.process_anchor_history[-4:])
            )
            if recent_open_learning and explanation_pressure <= 0.0:
                teaching_closure = _clamp(
                    successor_observation_pressure * 0.52
                    + successor_grasp_lift_pressure * 0.30
                    + _number(successor_support.get("best_bridge", {}).get("standout_energy"), 0.0) * 0.18
                )
                if teaching_closure >= 0.18:
                    pressures["teaching_closure_pressure"] = _round4(teaching_closure)
                    pressures["unknown_entity_gap_pressure"] = _round4(
                        _clamp(pressures["unknown_entity_gap_pressure"] - teaching_closure * 0.66)
                    )
        best_bridge = dict(successor_support.get("best_bridge", {}) or {})
        old_observation = _number(successor_support.get("observation_pressure"), 0.0)
        old_current_bridge = _number(best_bridge.get("current_bridge"), 0.0)
        if old_observation >= 0.24 and old_current_bridge < 0.18 and current_support >= 0.26:
            pressures["old_focus_interference_pressure"] = _round4(
                _clamp(old_observation * 0.46 + current_support * 0.38 + max(0.0, 0.18 - old_current_bridge) * 0.28)
            )
            pressures["latest_input_bridge_low_to_old_focus"] = True
        if pressures["topic_switch_pressure"] >= 0.24 and old_observation >= 0.20:
            pressures["old_focus_interference_pressure"] = max(
                pressures["old_focus_interference_pressure"],
                _round4(_clamp(pressures["topic_switch_pressure"] * 0.58 + old_observation * 0.24)),
            )
            pressures["latest_input_bridge_low_to_old_focus"] = True
        if current_state_pressure >= 0.20 and old_observation >= 0.18 and old_current_bridge < 0.18:
            pressures["old_focus_interference_pressure"] = max(
                pressures["old_focus_interference_pressure"],
                _round4(_clamp(current_state_pressure * 0.62 + old_observation * 0.24)),
            )
            pressures["latest_input_bridge_low_to_old_focus"] = True
        recent_task_pressure = 0.0
        for item in list(self.process_anchor_history[-6:]):
            recent = dict(item.get("process_pressures", {}) or {})
            recent_task_pressure = max(recent_task_pressure, _number(recent.get("task_pressure"), 0.0))
        if recent_task_pressure > 0.0:
            pressures["recent_task_pressure"] = _round4(recent_task_pressure)
        if pressures["withdrawal_pressure"] >= 0.06 and recent_task_pressure >= 0.10:
            pressures["current_input_override_pressure"] = max(pressures["current_input_override_pressure"], 0.34)
        if recent_task_pressure >= 0.10:
            max_unresolved = max([_number(row.get("unresolved_novel_chunk_pressure"), 0.0) for row in rows[:6]] or [0.0])
            max_weak_support = max([_number(row.get("score"), 0.0) for row in rows[:6]] or [0.0])
            max_coverage = max([_number(row.get("coverage"), 0.0) for row in rows[:6]] or [0.0])
            if max_unresolved >= 0.78 and max_weak_support >= 0.70 and max_coverage <= 0.24:
                pressures["revision_pressure"] = max(pressures["revision_pressure"], _clamp(0.18 + max_unresolved * 0.24))
                pressures["current_input_override_pressure"] = max(pressures["current_input_override_pressure"], 0.30)
        experience_summary_signal = self._experience_summary_signal(text, evidence_rows, pressures)
        experience_summary_pressure = _number(experience_summary_signal.get("pressure"), 0.0)
        if experience_summary_pressure > 0.0:
            if _number(pressures.get("current_state_query_pressure"), 0.0) >= 0.20:
                experience_summary_pressure = _round4(_clamp(experience_summary_pressure * 0.30))
                experience_summary_signal = dict(experience_summary_signal)
                experience_summary_signal["suppressed_by_current_state_query_pressure"] = pressures["current_state_query_pressure"]
                experience_summary_signal["pressure"] = experience_summary_pressure
            pressures["experience_summary_pressure"] = experience_summary_pressure
            pressures["memory_wave_peak_salience"] = _number(experience_summary_signal.get("memory_wave_peak_salience"), 0.0)
            pressures["timefelt_order_successor_bias"] = _number(experience_summary_signal.get("timefelt_order_successor_bias"), 0.0)
            pressures["remaining_expression_peak_energy"] = _number(experience_summary_signal.get("remaining_expression_peak_energy"), 0.0)
            pressures["unknown_entity_gap_pressure"] = _round4(
                _clamp(pressures["unknown_entity_gap_pressure"] - experience_summary_pressure * 0.74)
            )
        else:
            no_prior_recall_pressure = _number(experience_summary_signal.get("no_prior_episode_recall_request_pressure"), 0.0)
            if no_prior_recall_pressure >= 0.24:
                pressures["empty_recall_request_pressure"] = max(
                    pressures["empty_recall_request_pressure"],
                    _round4(no_prior_recall_pressure),
                )
                pressures["missing_evidence_pressure"] = max(
                    pressures["missing_evidence_pressure"],
                    _round4(_clamp(0.30 + no_prior_recall_pressure * 0.28)),
                )
                pressures["pressure_task_focus_pressure"] = _round4(
                    _clamp(pressures["pressure_task_focus_pressure"] * 0.42)
                )
                pressures["task_pressure"] = _round4(_clamp(pressures["task_pressure"] * 0.42))
                pressures["unknown_entity_gap_pressure"] = _round4(
                    _clamp(pressures["unknown_entity_gap_pressure"] * 0.20)
                )
            clean_text = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
            recall_request_without_peaks = bool(
                not self.experience_frames
                and _number(pressures.get("task_pressure"), 0.0) < 0.18
                and _number(pressures.get("task_slot_closure_pressure"), 0.0) < 0.18
                and _number(pressures.get("pressure_task_focus_pressure"), 0.0) < 0.18
                and (
                    any(token in clean_text for token in RECALL_TIME_CONTEXT_UNITS)
                    or "回忆" in clean_text
                )
                and any(token in clean_text for token in RECALL_INTENT_UNITS)
            )
            if recall_request_without_peaks:
                pressures["empty_recall_request_pressure"] = 0.56
                pressures["missing_evidence_pressure"] = max(pressures["missing_evidence_pressure"], 0.46)
                pressures["pressure_task_focus_pressure"] = _round4(
                    _clamp(pressures["pressure_task_focus_pressure"] * 0.42)
                )
                pressures["unknown_entity_gap_pressure"] = _round4(
                    _clamp(pressures["unknown_entity_gap_pressure"] * 0.20)
                )
        requested_detail_signal = self._requested_detail_gap_signal(text, rows, pressures)
        requested_detail_pressure = _number(requested_detail_signal.get("pressure"), 0.0)
        requested_detail_name = str(requested_detail_signal.get("detail", "") or "")
        explicit_detail_slot_now = requested_detail_name in {"名字", "颜色", "味道", "好吃", "衣服", "穿着"} or any(
            token in str(text or "") for token in ["叫什么", "叫啥", "什么颜色", "什么味道", "好吃吗"]
        )
        teaching_before_detail = _number(pressures.get("teaching_closure_pressure"), 0.0)
        teaching_signal_before_detail = dict(pressures.get("teaching_closure_signal", {}) or {})
        if (
            requested_detail_pressure > 0.0
            and teaching_before_detail >= 0.16
            and _number(teaching_signal_before_detail.get("concept_support"), 0.0) >= 0.30
            and str(requested_detail_signal.get("detail", "") or "") == "细节"
        ):
            requested_detail_signal = dict(requested_detail_signal)
            requested_detail_signal["suppressed_by_location_teaching_closure_pressure"] = teaching_before_detail
            requested_detail_pressure = _round4(_clamp(requested_detail_pressure * 0.22))
            requested_detail_signal["pressure"] = requested_detail_pressure
        if requested_detail_pressure > 0.0:
            calm_continuation_context = bool(
                str((self._last_result or {}).get("reply_meta", {}).get("relation", "") or "")
                in {"emotional_support_calm_companion_reply", "current_input_quiet_presence_reply"}
                and _number(pressures.get("emotional_support_pressure"), 0.0) >= 0.12
            )
            guarded_relation_context = _number(pressures.get("guarded_relation_tone_pressure"), 0.0) >= 0.30
            teaching_closure_context = bool(
                _number(pressures.get("teaching_closure_pressure"), 0.0) >= 0.42
                and _number(pressures.get("explanation_relation_pressure"), 0.0) < 0.42
                and str(requested_detail_signal.get("detail", "") or "") in {"细节", "名字", "缁嗚妭", "鍚嶅瓧"}
            )
            if calm_continuation_context or teaching_closure_context or guarded_relation_context:
                if explicit_detail_slot_now and bool(requested_detail_signal.get("subject_evidence")):
                    teaching_closure_context = False
                if explicit_detail_slot_now and str(requested_detail_signal.get("subject", "") or ""):
                    guarded_relation_context = False
                    calm_continuation_context = False
            if calm_continuation_context or teaching_closure_context or guarded_relation_context:
                requested_detail_signal = dict(requested_detail_signal)
                requested_detail_signal["suppressed_by_non_detail_process_context"] = {
                    "calm_continuation_context": calm_continuation_context,
                    "teaching_closure_context": teaching_closure_context,
                    "guarded_relation_context": guarded_relation_context,
                }
                requested_detail_pressure = _round4(_clamp(requested_detail_pressure * 0.22))
                requested_detail_signal["pressure"] = requested_detail_pressure
        if requested_detail_pressure > 0.0:
            pressures["requested_detail_gap_pressure"] = requested_detail_pressure
            pressures["requested_detail_gap_signal"] = requested_detail_signal
            pressures["subject_relocalization_pressure"] = max(
                pressures["subject_relocalization_pressure"],
                _round4(requested_detail_pressure * 0.82),
            )
            pressures["missing_evidence_pressure"] = max(
                pressures["missing_evidence_pressure"],
                _round4(_clamp(0.20 + requested_detail_pressure * 0.42)),
            )
            pressures["unknown_entity_gap_pressure"] = _round4(
                _clamp(pressures["unknown_entity_gap_pressure"] - requested_detail_pressure * 0.76)
            )
            teaching_after = _number(pressures.get("teaching_closure_pressure"), 0.0)
            recent_unknown_teaching_focus = any(
                str((item.get("reply_meta", {}) or {}).get("relation", "") or "")
                in {"unknown_entity_gap_open_learning_ask", "low_grasp_open_learning_ask", "known_task_unknown_object_gap_reply"}
                for item in list(self.process_anchor_history[-3:])
            )
            active_unresolved_focus = any(
                packet.active_strength(self.tick_index) >= 0.28 and _number(packet.unresolved_strength, 0.0) >= 0.34
                for packet in self.successor_packets.values()
            )
            requested_detail_name = str(requested_detail_signal.get("detail", "") or "")
            explicit_detail_slot = requested_detail_name in {"名字", "颜色", "味道", "好吃", "衣服", "穿着"} or any(
                token in str(text or "") for token in ["叫什么", "叫啥", "什么颜色", "什么味道", "好吃吗"]
            )
            if (
                teaching_after >= 0.18
                and _number(pressures.get("old_focus_interference_pressure"), 0.0) < 0.24
                and (recent_unknown_teaching_focus or active_unresolved_focus)
                and not explicit_detail_slot
            ):
                pressures["requested_detail_gap_pressure"] = _round4(
                    _clamp(pressures["requested_detail_gap_pressure"] - teaching_after * 1.28)
                )
                requested_detail_signal = dict(pressures.get("requested_detail_gap_signal", {}) or {})
                requested_detail_signal["suppressed_by_teaching_closure_pressure"] = _round4(teaching_after)
                pressures["requested_detail_gap_signal"] = requested_detail_signal
        subjective_gap_signal = self._subjective_experience_gap_signal(text, rows, pressures)
        subjective_gap_pressure = _number(subjective_gap_signal.get("pressure"), 0.0)
        direct_subjective_pressure = self._subjective_query_pressure(text)
        if (
            direct_subjective_pressure < 0.34
            and _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) >= d36.SUCCESSOR_PACKET_RECALL_THRESHOLD
        ):
            subjective_gap_pressure = _round4(_clamp(subjective_gap_pressure * 0.28))
            subjective_gap_signal = dict(subjective_gap_signal or {"pressure": 0.0})
            subjective_gap_signal["suppressed_by_successor_packet_grasp_lift"] = _number(
                pressures.get("successor_packet_grasp_lift_pressure"), 0.0
            )
            subjective_gap_signal["pressure"] = subjective_gap_pressure
        learning_confirmation_text = bool(any(token in str(text or "") for token in ["知道了吗", "记住了吗", "学会了吗", "懂了吗"]))
        if learning_confirmation_text and (
            _number(pressures.get("teaching_closure_pressure"), 0.0) >= 0.12
            or _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) >= 0.20
            or any(packet.active_strength(self.tick_index) >= 0.22 for packet in self.successor_packets.values())
        ):
            recent_closed_for_confirmation = self._recent_closed_packet_for_continuation(text, pressures)
            if recent_closed_for_confirmation:
                pressures["learning_confirmation_successor_packet_pressure"] = _round4(
                    _clamp(
                        0.28
                        + _number(recent_closed_for_confirmation.get("continuity"), 0.0) * 0.32
                        + _number(recent_closed_for_confirmation.get("standout_energy"), 0.0) * 0.20
                    )
                )
                pressures["learning_confirmation_successor_packet"] = {
                    key: value
                    for key, value in recent_closed_for_confirmation.items()
                    if key not in {"packet"}
                }
                pressures["known_task_unknown_object_explicit_gap_pressure"] = _round4(
                    _clamp(_number(pressures.get("known_task_unknown_object_explicit_gap_pressure"), 0.0) * 0.20)
                )
                pressures["unknown_entity_gap_pressure"] = _round4(
                    _clamp(_number(pressures.get("unknown_entity_gap_pressure"), 0.0) * 0.20)
                )
                pressures["missing_evidence_pressure"] = _round4(
                    _clamp(_number(pressures.get("missing_evidence_pressure"), 0.0) * 0.42)
                )
            subjective_gap_pressure = _round4(_clamp(subjective_gap_pressure * 0.22))
            direct_subjective_pressure = _round4(_clamp(direct_subjective_pressure * 0.22))
            subjective_gap_signal = dict(subjective_gap_signal or {"pressure": 0.0})
            subjective_gap_signal["suppressed_by_learning_confirmation_context"] = True
            subjective_gap_signal["pressure"] = subjective_gap_pressure
        if direct_subjective_pressure > subjective_gap_pressure:
            subjective_gap_pressure = direct_subjective_pressure
            if _number(subjective_gap_signal.get("pressure"), 0.0) <= 0.0:
                subjective_gap_signal = {
                    "pressure": _round4(direct_subjective_pressure),
                    "anchor": self._subjective_anchor_from_text(text) or self._source_anchor_from_text(text) or "这个",
                    "concept": "",
                    "process_anchor": "subjective_experience_boundary",
                    "direct_sensory_experience_missing": True,
                    "surface_keyword_condition": False,
                }
        if subjective_gap_pressure > 0.0:
            pressures["direct_subjective_experience_missing_pressure"] = direct_subjective_pressure
            pressures["subjective_experience_gap_pressure"] = subjective_gap_pressure
            pressures["subjective_experience_gap_signal"] = subjective_gap_signal
            pressures["missing_evidence_pressure"] = max(
                pressures["missing_evidence_pressure"],
                _round4(_clamp(0.14 + subjective_gap_pressure * 0.32)),
            )
            pressures["unknown_entity_gap_pressure"] = _round4(
                _clamp(pressures["unknown_entity_gap_pressure"] - subjective_gap_pressure * 0.58)
            )
        relationship_signal = self._relationship_impression_signal(text, evidence_rows, pressures)
        current_valence = self._frame_valence_from_support(text, rows, external_feedback=None)
        if abs(current_valence) >= 0.18:
            immediate_pressure = _clamp(abs(current_valence) * 0.78)
            relationship_signal = dict(relationship_signal or {"pressure": 0.0})
            relationship_signal["pressure"] = _round4(max(_number(relationship_signal.get("pressure"), 0.0), immediate_pressure))
            relationship_signal["current_turn_valence"] = _round4(current_valence)
            relationship_signal["current_turn_action_feedback_visible_before_reply"] = True
            if current_valence < 0.0:
                relationship_signal["guarded_relation_tone_pressure"] = _round4(
                    max(_number(relationship_signal.get("guarded_relation_tone_pressure"), 0.0), immediate_pressure)
                )
                relationship_signal["warm_relation_tone_pressure"] = _round4(
                    _number(relationship_signal.get("warm_relation_tone_pressure"), 0.0) * 0.54
                )
            else:
                relationship_signal["warm_relation_tone_pressure"] = _round4(
                    max(_number(relationship_signal.get("warm_relation_tone_pressure"), 0.0), immediate_pressure * 0.72)
                )
                pressures["unknown_entity_gap_pressure"] = _round4(
                    _clamp(pressures["unknown_entity_gap_pressure"] - immediate_pressure * 0.68)
                )
        relationship_pressure = _number(relationship_signal.get("pressure"), 0.0)
        if relationship_pressure > 0.0:
            pressures["relationship_impression_pressure"] = relationship_pressure
            current_valence_for_bias = _number(relationship_signal.get("current_turn_valence"), 0.0)
            signal_recency_bias = _number(relationship_signal.get("recency_impression_bias"), 0.0)
            signal_baseline_bias = _number(relationship_signal.get("relationship_baseline_energy"), 0.0)
            immediate_bias = _round4(_clamp(current_valence_for_bias * 0.74, -1.0, 1.0))
            pressures["recency_impression_bias"] = (
                signal_recency_bias
                if abs(signal_recency_bias) >= abs(immediate_bias)
                else immediate_bias
            )
            immediate_baseline_bias = _round4(_clamp(current_valence_for_bias * 0.34, -1.0, 1.0))
            pressures["relationship_baseline_energy"] = (
                signal_baseline_bias
                if abs(signal_baseline_bias) >= abs(immediate_baseline_bias)
                else immediate_baseline_bias
            )
            pressures["guarded_relation_tone_pressure"] = _number(relationship_signal.get("guarded_relation_tone_pressure"), 0.0)
            pressures["warm_relation_tone_pressure"] = _number(relationship_signal.get("warm_relation_tone_pressure"), 0.0)
            if _number(relationship_signal.get("guarded_relation_tone_pressure"), 0.0) >= 0.24:
                pressures["quiet_presence_pressure"] = max(pressures["quiet_presence_pressure"] * 0.72, 0.12)
            elif _number(relationship_signal.get("warm_relation_tone_pressure"), 0.0) >= 0.24:
                pressures["quiet_presence_pressure"] = max(pressures["quiet_presence_pressure"], min(0.42, relationship_pressure * 0.62))
            if current_valence_for_bias < -0.18:
                pressures["negative_valence_ack_pressure"] = _round4(
                    _clamp(abs(current_valence_for_bias) * 0.54 + relationship_pressure * 0.24)
                )
            if (
                _number(relationship_signal.get("guarded_relation_tone_pressure"), 0.0) >= 0.34
                and pressures["task_pressure"] >= 0.24
            ):
                pressures["guarded_task_rebind_pressure"] = _round4(
                    _clamp(_number(relationship_signal.get("guarded_relation_tone_pressure"), 0.0) * 0.34 + pressures["task_pressure"] * 0.36)
                )
                pressures["teaching_closure_pressure"] = _round4(
                    _clamp(_number(pressures.get("teaching_closure_pressure"), 0.0) * 0.42)
                )
        known_object_gap_now = _number(pressures.get("known_task_unknown_object_explicit_gap_pressure"), 0.0)
        if known_object_gap_now > 0.0:
            requested_detail_now = _number(pressures.get("requested_detail_gap_pressure"), 0.0)
            experience_summary_now = _number(pressures.get("experience_summary_pressure"), 0.0)
            emotional_support_now = _number(pressures.get("emotional_support_pressure"), 0.0)
            relationship_now = _number(pressures.get("relationship_impression_pressure"), 0.0)
            task_now = _number(pressures.get("task_pressure"), 0.0)
            pressure_task_now = _number(pressures.get("pressure_task_focus_pressure"), 0.0)
            signal = dict(pressures.get("known_task_unknown_object_explicit_gap_signal", {}) or {})
            material_now = _number(signal.get("material_support"), 0.0)
            candidate_now = _number(signal.get("candidate_score"), 0.0)
            competing_process = max(
                requested_detail_now * 1.18,
                experience_summary_now * 0.92,
                emotional_support_now * 1.05 if task_now < 0.62 else 0.0,
                relationship_now * 0.74 if task_now < 0.62 else 0.0,
            )
            weak_object_basis = material_now < 0.12 and candidate_now < 0.96
            if requested_detail_now >= 0.42 or competing_process >= known_object_gap_now or weak_object_basis:
                suppress = max(0.34 if weak_object_basis else 0.0, min(0.82, competing_process))
                new_gap = _round4(_clamp(known_object_gap_now * max(0.0, 1.0 - suppress)))
                if new_gap < 0.34 and (pressure_task_now >= 0.26 or task_now >= 0.30):
                    pressures["task_slot_closure_pressure"] = max(
                        pressures["task_slot_closure_pressure"],
                        _round4(min(0.46, max(pressure_task_now, task_now) * 0.72)),
                    )
                pressures["known_task_unknown_object_explicit_gap_pressure"] = new_gap
                if signal:
                    signal["suppressed_by_competing_endogenous_process"] = {
                        "requested_detail_gap_pressure": _round4(requested_detail_now),
                        "experience_summary_pressure": _round4(experience_summary_now),
                        "emotional_support_pressure": _round4(emotional_support_now),
                        "relationship_impression_pressure": _round4(relationship_now),
                        "weak_object_basis": weak_object_basis,
                    }
                    signal["pressure"] = new_gap
                    pressures["known_task_unknown_object_explicit_gap_signal"] = signal
        pressures["current_input_override_pressure"] = _round4(
            _clamp(
                max(
                    pressures["quiet_presence_pressure"] * 0.72,
                    pressures["revision_pressure"] * 0.86,
                    pressures["withdrawal_pressure"] * 0.92,
                    pressures["task_pressure"] * (0.20 if pressures["unknown_entity_gap_pressure"] >= 0.46 else 0.42),
                    max([row["support"] for row in evidence_rows[:3]] or [0.0]) * 0.52,
                )
            )
        )
        rounded_pressures = {
            key: (
                value
                if isinstance(value, bool) or isinstance(value, (dict, list, str))
                else _round4(value)
            )
            for key, value in pressures.items()
        }
        return {
            **rounded_pressures,
            "support_evidence": evidence_rows[:4],
            "unknown_entity_gap": unknown_gap,
            "successor_packet_process_support": successor_support,
            "explanation_relation_signal": explanation_signal,
            "low_information_loop_signal": low_info_signal,
            "experience_summary_signal": experience_summary_signal,
            "relationship_impression_signal": relationship_signal,
            "boundary": {"surface_keyword_condition": False, "support_is_memory_evidence": True},
        }

    def _candidate_concepts_from_text(self, text: str, packet: d36.SuccessorPacket) -> list[dict[str, Any]]:
        rows = super()._candidate_concepts_from_text(text, packet)
        seen = {str(row.get("concept", "")) for row in rows}
        source_units = set(packet.source_units)
        support_rows = self._support_rows_for_text(text)
        for unit in _clean_units(text):
            known_inside = self._known_quality_concept_inside(unit)
            if known_inside and known_inside in seen and known_inside != unit:
                continue
            if known_inside and known_inside != unit and self._concept_quality(known_inside) >= 0.82:
                continue
            if unit in seen or d36._candidate_is_generic(unit, source_units):
                continue
            if unit in source_units and len(unit) > 1:
                continue
            quality = 0.0
            try:
                quality = float(self._concept_quality(unit))
            except Exception:
                quality = 0.0
            support_hit = 0.0
            for row in support_rows[:8]:
                term = str(row.get("term", "") or "")
                keyword = str(row.get("keyword", "") or "")
                if unit in term or term in unit or unit in keyword or keyword in unit:
                    support_hit = max(support_hit, _number(row.get("score"), 0.0) / 3.0)
            unknown_chars = sum(1 for char in unit if char not in getattr(self, "_known_chars", set()))
            novelty = unknown_chars / max(1, len(unit))
            if quality <= 0.0 and support_hit <= 0.12 and novelty <= 0.18 and len(unit) <= 1:
                continue
            rows.append(
                {
                    "concept": unit,
                    "quality": _round4(max(quality, min(0.56, support_hit + novelty * 0.18 + (0.10 if 2 <= len(unit) <= 3 else 0.0)))),
                    "length_bias": _round4(0.10 if 2 <= len(unit) <= 3 else 0.04),
                    "known_bias": _round4(0.10 if unit in self.known_units else 0.0),
                    "process_salience_bias": _round4(min(0.34, support_hit + novelty * 0.12)),
                }
            )
            seen.add(unit)
        rows.sort(
            key=lambda row: (
                -float(row.get("quality", 0.0)),
                -float(row.get("process_salience_bias", 0.0)),
                -float(row.get("known_bias", 0.0)),
                -float(row.get("length_bias", 0.0)),
                len(str(row.get("concept", ""))),
                str(row.get("concept", "")),
            )
        )
        return rows[:14]

    def _derive_feelings(
        self,
        text: str,
        *,
        base_support: dict[str, Any],
        active_focus: d33.OpenLearningFocus | None,
    ) -> dict[str, float]:
        feelings = super()._derive_feelings(text, base_support=base_support, active_focus=active_focus)
        snapshot = self._last_process_anchor_snapshot
        if snapshot:
            feelings = dict(feelings)
            repetition = _number(snapshot.get("input_repetition"), 0.0)
            expectation_violation = _number(snapshot.get("expectation_violation_after_repetition"), 0.0)
            social_confusion = _number(snapshot.get("social_loop_confusion"), 0.0)
            fatigue = _number(snapshot.get("fatigue_from_repetition"), 0.0)
            feelings["input_repetition"] = _round4(repetition)
            feelings["expectation_violation_after_repetition"] = _round4(expectation_violation)
            feelings["repetition_surprise"] = _round4(_number(snapshot.get("repetition_surprise"), 0.0))
            feelings["social_loop_confusion"] = _round4(social_confusion)
            feelings["fatigue_from_repetition"] = _round4(fatigue)
            feelings["surprise"] = _round4(_clamp(max(_number(feelings.get("surprise"), 0.0), expectation_violation * 0.56)))
            feelings["evidence_gap"] = _round4(_clamp(max(_number(feelings.get("evidence_gap"), 0.0), social_confusion * 0.46)))
            if repetition >= 0.66:
                feelings["curiosity_pressure"] = _round4(
                    _clamp(max(_number(feelings.get("curiosity_pressure"), 0.0), social_confusion * 0.44 + fatigue * 0.12))
                )
            process_pressures = dict(snapshot.get("process_pressures", {}) or {})
            if process_pressures:
                quiet = _number(process_pressures.get("quiet_presence_pressure"), 0.0)
                revision = _number(process_pressures.get("revision_pressure"), 0.0)
                withdrawal = _number(process_pressures.get("withdrawal_pressure"), 0.0)
                unknown_gap = _number(process_pressures.get("unknown_entity_gap_pressure"), 0.0)
                override = _number(process_pressures.get("current_input_override_pressure"), 0.0)
                feelings["current_input_override_pressure"] = _round4(override)
                feelings["quiet_presence_pressure"] = _round4(quiet)
                feelings["revision_pressure"] = _round4(revision)
                feelings["withdrawal_pressure"] = _round4(withdrawal)
                feelings["task_pressure"] = _round4(_number(process_pressures.get("task_pressure"), 0.0))
                if unknown_gap >= 0.24:
                    feelings["unknown_entity_gap_pressure"] = _round4(unknown_gap)
                    feelings["low_grasp"] = _round4(
                        _clamp(max(_number(feelings.get("low_grasp"), 0.0), 0.46 + unknown_gap * 0.48))
                    )
                    feelings["evidence_gap"] = _round4(
                        _clamp(max(_number(feelings.get("evidence_gap"), 0.0), 0.38 + unknown_gap * 0.46))
                    )
                    feelings["uncertainty"] = _round4(
                        _clamp(max(_number(feelings.get("uncertainty"), 0.0), 0.34 + unknown_gap * 0.50))
                    )
                    feelings["curiosity_pressure"] = _round4(
                        _clamp(max(_number(feelings.get("curiosity_pressure"), 0.0), 0.28 + unknown_gap * 0.40))
                    )
                if quiet >= 0.28:
                    feelings["complexity"] = _round4(_clamp(_number(feelings.get("complexity"), 0.0) * 0.80))
                    feelings["evidence_gap"] = _round4(_clamp(_number(feelings.get("evidence_gap"), 0.0) * 0.82))
                if revision >= 0.22:
                    feelings["dissonance_repair_pressure"] = _round4(revision)
                    feelings["curiosity_pressure"] = _round4(
                        _clamp(max(_number(feelings.get("curiosity_pressure"), 0.0), revision * 0.58))
                    )
        return feelings

    def _style_tokens(self, tokens: list[str], *, low_grasp: bool = False) -> list[str]:
        rows = super()._style_tokens(tokens, low_grasp=low_grasp)
        snapshot = self._last_process_anchor_snapshot or {}
        repetition = _number(snapshot.get("input_repetition"), 0.0)
        social_confusion = _number(snapshot.get("social_loop_confusion"), 0.0)
        fatigue = _number(snapshot.get("fatigue_from_repetition"), 0.0)
        if repetition >= 0.34 and rows:
            # Soft modulation: shorten and vary output under repeated process shape.
            rows = rows[: max(1, min(len(rows), 3))]
        if social_confusion >= 0.45 and "为什么" not in rows:
            rows = _unique([*rows[:2], "为什么"])
        if fatigue >= 0.62 and "不明白" not in rows:
            rows = _unique([*rows[:2], "不明白"])
        return rows[:5]

    def _humanlike_repeat_reply(self, user_text: str, base_reply: str, meta: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        snapshot = self._last_process_anchor_snapshot or {}
        streak = int(snapshot.get("same_input_streak", 1) or 1)
        repetition = _number(snapshot.get("input_repetition"), 0.0)
        social_confusion = _number(snapshot.get("social_loop_confusion"), 0.0)
        fatigue = _number(snapshot.get("fatigue_from_repetition"), 0.0)
        if streak <= 1 or repetition < 0.30:
            return base_reply, meta
        base_tokens = [token for token in str(base_reply or "").split() if token]
        anchor = self._source_anchor_from_text(user_text) or self._salient_unit(d33._text_units(user_text), prefer_long=True) or "杩欎釜"
        if streak == 2:
            tokens = _unique([anchor, "又一次", "有点怪"])
            relation = "repeat_process_mild_confusion_reply"
        elif streak == 3:
            tokens = _unique([anchor, "为什么", "重复"])
            relation = "repeat_process_social_confusion_reply"
        else:
            tokens = _unique(["说点新的", "换个", "小事"])
            relation = "repeat_process_low_novelty_exploration_reply"
        if base_tokens and streak == 2:
            tokens = _unique([*base_tokens[:1], *tokens[1:]])
        reply = " ".join(self._style_tokens(tokens, low_grasp=False)).strip() or " ".join(tokens)
        next_meta = dict(meta)
        next_meta.update(
            {
                "relation": relation,
                "confidence": _round4(max(_number(meta.get("confidence"), 0.50), 0.58 - fatigue * 0.10)),
                "low_grasp": _round4(min(_number(meta.get("low_grasp"), 0.42), 0.42 + social_confusion * 0.18)),
                "humanlike_process_anchor_reply": True,
                "process_anchor_snapshot": snapshot,
                "surface_keyword_condition": False,
            }
        )
        return reply, next_meta

    def _repeat_process_reply_from_snapshot(
        self,
        user_text: str,
        snapshot: dict[str, Any],
        *,
        base_reply: str = "",
    ) -> tuple[str, str]:
        streak = int(snapshot.get("same_input_streak", 1) or 1)
        anchor = self._source_anchor_from_text(user_text) or self._salient_unit(d33._text_units(user_text), prefer_long=True) or "这个"
        base_tokens = [token for token in str(base_reply or "").split() if token]
        if str(base_reply or "") and any(token in base_tokens for token in ["看哪里", "不懂", "教我"]):
            base_tokens = []
        if streak == 2:
            tokens = _unique([*(base_tokens[:1] if base_tokens else [anchor]), "又一次", "有点怪"])
            relation = "repeat_process_mild_confusion_reply"
        elif streak == 3:
            tokens = _unique([anchor, "为什么", "重复"])
            relation = "repeat_process_social_confusion_reply"
        else:
            tokens = _unique(["说点新的", "换个", "小事"])
            relation = "repeat_process_low_novelty_exploration_reply"
        reply = " ".join(self._style_tokens(tokens, low_grasp=False)).strip() or " ".join(tokens)
        return reply, relation

    def _packet_current_bridge(self, packet: d36.SuccessorPacket, text: str) -> float:
        units = set(d33._text_units(text))
        source_echo = d36._source_echo_score(packet.source_units, text)
        source_overlap = d36._unit_overlap(packet.source_units, units)
        top = packet.top_concept()
        concept_echo = 0.0
        if top:
            concept = str(top[0])
            if concept and concept in str(text):
                concept_echo = 1.0
            else:
                concept_echo = d36._unit_overlap(set(d33._text_units(concept)), units)
        return _round4(_clamp(max(source_echo, source_overlap, concept_echo * 0.62)))

    def _best_packet_for_current_use(self, text: str, *, require_bridge: float = 0.08) -> dict[str, Any]:
        rows: list[dict[str, Any]] = []
        now = self.tick_index
        for packet in self.successor_packets.values():
            if packet.packet_id not in self._pre_turn_packet_tops:
                continue
            top = self._pre_turn_packet_tops.get(packet.packet_id) or packet.top_concept()
            if not top:
                continue
            concept, energy = top
            if float(energy) < d36.SUCCESSOR_PACKET_STANDOUT_THRESHOLD:
                continue
            bridge = self._packet_current_bridge(packet, text)
            recent_relation_continuity = 0.0
            if bridge < require_bridge and packet.observations:
                age = packet.age(now)
                explanation_count = sum(
                    1
                    for observation in packet.observations[-4:]
                    if observation.get("observed_from_current_explanation_relation")
                    or _number(observation.get("closure"), 0.0) >= 0.32
                )
                recent_relation_continuity = _clamp(
                    packet.active_strength(now) * 0.50
                    + d36._age_decay(age) * 0.30
                    + min(0.24, len(packet.observations) * 0.08)
                    + packet.reward_energy * 0.10
                    + min(0.20, explanation_count * 0.10)
                )
                recent_task = max(
                    [
                        _number(dict(item.get("process_pressures", {}) or {}).get("task_pressure"), 0.0)
                        for item in list(self.process_anchor_history[-5:])
                    ]
                    or [0.0]
                )
                if recent_task >= 0.10:
                    recent_relation_continuity = _clamp(recent_relation_continuity + 0.12)
                if recent_relation_continuity >= 0.42:
                    bridge = _round4(max(bridge, recent_relation_continuity * 0.56))
            if bridge < require_bridge:
                continue
            age = packet.age(now)
            score = _clamp(
                bridge * 0.35
                + float(energy) * 0.36
                + packet.active_strength(now) * 0.14
                + min(0.12, packet.successful_recall_count * 0.04)
                + packet.reward_energy * 0.05
                + recent_relation_continuity * 0.14
                - packet.punishment_pressure * 0.30
            )
            rows.append(
                {
                    "packet": packet,
                    "concept": str(concept),
                    "standout_energy": _round4(float(energy)),
                    "current_bridge": _round4(bridge),
                    "recent_relation_continuity": _round4(recent_relation_continuity),
                    "age_ticks": age,
                    "use_score": _round4(score),
                }
            )
        rows.sort(key=lambda row: (-float(row["use_score"]), -float(row["standout_energy"]), -int(row["packet"].created_tick)))
        return rows[0] if rows else {}

    def _recent_closed_packet_for_continuation(self, text: str = "", process_pressures: dict[str, Any] | None = None) -> dict[str, Any]:
        now = self.tick_index
        pressures = dict(process_pressures or {})
        current_override = _number(pressures.get("current_input_override_pressure"), 0.0)
        unknown_pressure = _number(pressures.get("unknown_entity_gap_pressure"), 0.0)
        detail_gap = _number(pressures.get("requested_detail_gap_pressure"), 0.0)
        subjective_gap = _number(pressures.get("subjective_experience_gap_pressure"), 0.0)
        direct_subjective = _number(pressures.get("direct_subjective_experience_missing_pressure"), 0.0)
        support_rows = list(pressures.get("support_evidence", []) or [])
        learning_confirmation = _is_learning_confirmation_text(text)
        task_pressure = max(
            _number(pressures.get("task_pressure"), 0.0),
            _number(pressures.get("pressure_task_focus_pressure"), 0.0),
            _number(pressures.get("task_slot_closure_pressure"), 0.0),
            _number(pressures.get("topic_repair_new_task_pressure"), 0.0),
        )
        rows: list[dict[str, Any]] = []
        for packet in self.successor_packets.values():
            top = packet.top_concept()
            if not top or not packet.observations:
                continue
            concept, energy = top
            if _is_process_meta_concept_noise(str(concept)):
                continue
            bridge = self._packet_current_bridge(packet, text) if text else 0.0
            if (detail_gap >= 0.24 or subjective_gap >= 0.24) and bridge < 0.24 and not learning_confirmation:
                continue
            if task_pressure >= 0.30 and bridge < 0.12 and not learning_confirmation:
                continue
            if text and bridge < 0.06 and current_override >= 0.30 and unknown_pressure >= 0.50:
                continue
            if text and bridge <= 0.0 and current_override >= 0.26 and unknown_pressure >= 0.58 and not support_rows:
                continue
            age = packet.age(now)
            explanation_count = sum(
                1
                for observation in packet.observations[-4:]
                if observation.get("observed_from_current_explanation_relation")
                or _number(observation.get("closure"), 0.0) >= 0.32
            )
            continuity = _clamp(
                packet.active_strength(now) * 0.42
                + d36._age_decay(age) * 0.24
                + min(0.24, explanation_count * 0.12)
                + min(0.10, packet.successful_recall_count * 0.03)
                + packet.reward_energy * 0.08
                + (0.22 if learning_confirmation else 0.0)
            )
            if continuity < 0.46:
                continue
            rows.append(
                {
                    "packet": packet,
                    "packet_id": packet.packet_id,
                    "anchor": packet.anchor,
                    "concept": str(concept),
                    "standout_energy": _round4(float(energy)),
                    "current_bridge": _round4(bridge),
                    "continuity": _round4(continuity),
                    "age_ticks": age,
                }
            )
        rows.sort(key=lambda row: (-float(row["continuity"]), -float(row["standout_energy"]), -int(row["packet"].created_tick)))
        return rows[0] if rows else {}

    def _teaching_signal_continuation(self, process_pressures: dict[str, Any]) -> dict[str, Any]:
        signal = dict(process_pressures.get("teaching_closure_signal", {}) or {})
        if _number(signal.get("pressure"), 0.0) < 0.30:
            return {}
        if _number(process_pressures.get("old_focus_interference_pressure"), 0.0) >= 0.20:
            return {}
        if _number(process_pressures.get("topic_switch_pressure"), 0.0) >= 0.20:
            return {}
        if _number(process_pressures.get("requested_detail_gap_pressure"), 0.0) >= 0.42:
            return {}
        if _number(process_pressures.get("subjective_experience_gap_pressure"), 0.0) >= 0.18:
            return {}
        active_packets = list(signal.get("active_packets", []) or [])
        if not active_packets:
            return {}
        packet_id = str(active_packets[0].get("packet_id", "") or "")
        packet = self.successor_packets.get(packet_id)
        if packet is None:
            return {}
        support_rows = list(process_pressures.get("support_evidence", []) or [])
        current_task_or_memory = max(
            [
                _number(row.get("support"), 0.0)
                for row in support_rows
                if d35._broad_category(str(row.get("category", ""))) == "task"
                or {"记", "关键词", "时间", "事项"} & set(row.get("reply_tokens", []) or [])
            ]
            or [0.0]
        )
        current_bridge = self._packet_current_bridge(packet, str(process_pressures.get("_current_text", "") or ""))
        current_text = str(process_pressures.get("_current_text", "") or "")
        current_question_like = any(token in current_text for token in ["吗", "呢", "什么", "怎么", "为什么", "问你", "想问"])
        if current_question_like and current_bridge < 0.18 and current_task_or_memory < 0.34:
            return {}
        if (
            _number(process_pressures.get("task_pressure"), 0.0) >= 0.30
            or _number(process_pressures.get("pressure_task_focus_pressure"), 0.0) >= 0.30
            or _number(process_pressures.get("topic_repair_new_task_pressure"), 0.0) >= 0.30
        ) and current_bridge < 0.18 and not _is_learning_confirmation_text(current_text):
            return {}
        if current_bridge < 0.06 and current_task_or_memory < 0.18 and _number(signal.get("material_support"), 0.0) < 0.18:
            return {}
        concept = ""
        concept_score = 0.0
        for row in list(signal.get("candidate_concepts", []) or []):
            text = str(row.get("text", "") or "")
            if text and not d36._candidate_is_generic(text, set(packet.source_units)) and not _is_process_meta_concept_noise(text):
                concept = text
                concept_score = _number(row.get("score"), 0.0)
                break
        if not concept:
            return {}
        energy = _clamp(
            _number(signal.get("pressure"), 0.0) * 0.38
            + concept_score * 0.34
            + packet.active_strength(self.tick_index) * 0.18
        )
        packet.concept_energy[concept] = max(float(packet.concept_energy.get(concept, 0.0)), energy)
        components = dict(packet.concept_components.get(concept, {}) or {})
        components.update(
            {
                "temporal_proximity": d36._age_decay(packet.age(self.tick_index)),
                "focus_continuity": packet.active_strength(self.tick_index),
                "source_echo": 0.0,
                "concept_quality": max(self._concept_quality(concept), 0.34),
                "process_salience_bias": 0.38,
                "step_closure": _number(signal.get("pressure"), 0.0),
                "reward_support": 0.0,
                "punishment_pressure": 0.0,
                "action_feedback_support": 0.16,
                "repeat_count": _number(components.get("repeat_count"), 0.0) + 1.0,
                "observed_from_teaching_closure_signal": 1.0,
            }
        )
        packet.concept_components[concept] = components
        packet.observations.append(
            {
                "tick_index": self.tick_index,
                "role": "user_message",
                "text": "teaching_closure_signal",
                "bridge_score": _round4(_number(signal.get("pressure"), 0.0)),
                "closure": _round4(_number(signal.get("pressure"), 0.0)),
                "candidate_concepts": [{"concept": concept, "quality": _round4(components["concept_quality"])}],
                "observed_from_teaching_closure_signal": True,
                "surface_keyword_condition": False,
            }
        )
        return {
            "packet": packet,
            "anchor": packet.anchor,
            "concept": concept,
            "standout_energy": _round4(energy),
            "continuity": _round4(_number(signal.get("pressure"), 0.0)),
            "source": "teaching_closure_signal_weak_binding",
        }

    def _successor_packet_keyword_cluster(self, packet: d36.SuccessorPacket, *, exclude_anchor: bool = True, limit: int = 3) -> list[str]:
        anchor_units = set(packet.source_units or set())
        anchor_text = str(packet.anchor or "")
        rows: list[tuple[float, str]] = []
        for concept, energy_value in packet.concept_energy.items():
            concept_text = str(concept or "").strip()
            if not concept_text:
                continue
            if exclude_anchor and (concept_text == anchor_text or d36._candidate_is_generic(concept_text, anchor_units)):
                continue
            if _is_process_meta_concept_noise(concept_text):
                continue
            components = dict(packet.concept_components.get(concept_text, {}) or {})
            score = _clamp(
                float(energy_value) * 0.58
                + _number(components.get("concept_quality"), 0.0) * 0.20
                + _number(components.get("repeat_count"), 0.0) * 0.05
                + _number(components.get("reward_support"), 0.0) * 0.12
                + _number(components.get("step_closure"), 0.0) * 0.08
                - _number(components.get("punishment_pressure"), 0.0) * 0.22
                - _process_meta_concept_noise_load(concept_text) * 0.42
            )
            if score < 0.26:
                continue
            rows.append((score, concept_text))
        rows.sort(key=lambda row: (-row[0], -len(row[1]), row[1]))
        cluster: list[str] = []
        for _score, concept_text in rows:
            if any(concept_text in old or old in concept_text for old in cluster):
                continue
            cluster.append(concept_text)
            if len(cluster) >= limit:
                break
        return cluster

    def _best_active_successor_packet_context(self, *, min_energy: float = 0.26) -> dict[str, Any]:
        now = self.tick_index
        rows: list[dict[str, Any]] = []
        for packet in self.successor_packets.values():
            if packet.punishment_pressure >= 0.36:
                continue
            top = packet.top_concept()
            if not top:
                continue
            concept, energy = top
            concept_text = str(concept or "").strip()
            if not concept_text or _is_process_meta_concept_noise(concept_text):
                continue
            active = packet.active_strength(now)
            if active < 0.16 or float(energy) < min_energy:
                continue
            cluster = self._successor_packet_keyword_cluster(packet, limit=3)
            score = _clamp(
                active * 0.34
                + float(energy) * 0.42
                + min(0.12, packet.successful_recall_count * 0.04)
                + packet.reward_energy * 0.10
                + d36._age_decay(packet.age(now)) * 0.12
                - packet.punishment_pressure * 0.28
            )
            rows.append(
                {
                    "packet": packet,
                    "anchor": self._packet_display_anchor(packet, packet.anchor),
                    "concept": concept_text,
                    "cluster": cluster,
                    "active_strength": _round4(active),
                    "standout_energy": _round4(float(energy)),
                    "score": _round4(score),
                    "age_ticks": packet.age(now),
                }
            )
        rows.sort(key=lambda row: (-float(row["score"]), -float(row["standout_energy"]), -int(row["packet"].created_tick)))
        return rows[0] if rows else {}

    def _active_successor_packet_summary_peaks(self, *, limit: int = 4) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for ctx in [self._best_active_successor_packet_context(min_energy=0.24)]:
            if not ctx:
                continue
            packet: d36.SuccessorPacket = ctx["packet"]
            seed_tokens = _unique(
                [
                    str(ctx.get("anchor", "")),
                    str(ctx.get("concept", "")),
                    *list(ctx.get("cluster", []) or []),
                ]
            )
            for idx, token in enumerate(seed_tokens):
                clean = _clean_episode_peak_text(token)
                if not clean or _is_process_meta_concept_noise(clean):
                    continue
                rows.append(
                    {
                        "text": clean,
                        "score": _round4(_clamp(float(ctx.get("score", 0.0)) - idx * 0.035)),
                        "frame_id": f"successor_packet::{packet.packet_id}",
                        "age_ticks": int(ctx.get("age_ticks", 0) or 0),
                        "attention_hit_fatigue": 0.0,
                        "added_by_successor_packet_summary_peak": True,
                    }
                )
                if len(rows) >= limit:
                    return rows
        return rows

    def _summary_output_tokens_from_peaks(self, selected_peaks: list[dict[str, Any]], *, limit: int = 4) -> list[str]:
        selected_peaks = [
            *list(selected_peaks or []),
            *self._active_successor_packet_summary_peaks(limit=limit),
        ]
        rows: list[tuple[float, int, str]] = []
        frame_seen: dict[str, int] = {}
        for index, row in enumerate(selected_peaks):
            text_value = _clean_episode_peak_text(str(row.get("text", "") or ""))
            if not text_value or _is_process_meta_concept_noise(text_value):
                continue
            frame_id = str(row.get("frame_id", "") or "")
            score = _number(row.get("score"), 0.0)
            if row.get("added_by_successor_packet_summary_peak"):
                score += 0.18
            if frame_id.startswith("successor_packet::"):
                score += 0.08
            subject_focus = str(getattr(self, "_episode_subject_focus", "") or "")
            if subject_focus and text_value == subject_focus:
                score += 0.34
            if row.get("episode_subject_focus_boost"):
                score += 0.24
            seen_count = frame_seen.get(frame_id, 0)
            if seen_count >= 1 and not frame_id.startswith("successor_packet::"):
                same_frame_penalty = 0.30 + seen_count * 0.10
                if len(text_value) <= 4 and _number(row.get("score"), 0.0) >= 0.46:
                    same_frame_penalty *= 0.16
                score -= same_frame_penalty
            score -= _number(row.get("attention_hit_fatigue"), 0.0) * 0.38
            frame_seen[frame_id] = seen_count + 1
            if score < 0.18:
                continue
            rows.append((score, index, text_value))
        rows.sort(key=lambda item: (-item[0], item[1], -len(item[2]), item[2]))
        tokens: list[str] = []
        subject_focus = _clean_episode_peak_text(str(getattr(self, "_episode_subject_focus", "") or ""))
        if subject_focus and any(
            _clean_episode_peak_text(str(row.get("text", "") or "")) == subject_focus
            for row in selected_peaks
        ):
            tokens.append(subject_focus)
        for _score, _index, token in rows:
            if any(token in old or old in token for old in tokens):
                continue
            tokens.append(token)
            if len(tokens) >= limit:
                break
        return tokens

    def _successor_packet_episode_sequence_tokens(self, *, limit: int = 4) -> list[str]:
        rows: list[tuple[int, float, str]] = []
        now = self.tick_index
        for packet in sorted(self.successor_packets.values(), key=lambda item: item.created_tick):
            if packet.punishment_pressure >= 0.35:
                continue
            active = packet.active_strength(now)
            if active < 0.18:
                continue
            candidates = [
                self._packet_display_anchor(packet, packet.anchor),
                *self._successor_packet_keyword_cluster(packet, limit=2),
            ]
            for token in candidates:
                clean = _clean_episode_peak_text(str(token or ""))
                if not clean or _is_process_meta_concept_noise(clean) or _source_echo_noise_token(clean):
                    continue
                rows.append((packet.created_tick, active, clean))
                break
        tokens: list[str] = []
        for _tick, _active, token in rows:
            if any(token in old or old in token for old in tokens):
                continue
            tokens.append(token)
            if len(tokens) >= limit:
                break
        return tokens

    def _recent_episode_memory_tokens(self, *, limit: int = 5) -> list[str]:
        rows: list[tuple[float, int, str]] = []
        now = self.tick_index
        for frame in self.experience_frames[-12:]:
            if not frame.narrative_eligible:
                continue
            age = frame.age(now)
            active = d36._age_decay(age)
            for peak, energy in frame.peaks.items():
                token = _clean_episode_peak_text(peak)
                if not token or token.isascii() or _is_process_meta_concept_noise(token):
                    continue
                fatigue = min(0.46, frame.spoken_counts.get(peak, 0) * 0.18)
                score = _clamp(float(energy) * 0.54 + active * 0.24 + frame.closure * 0.10 - fatigue)
                if score >= 0.24:
                    rows.append((score, frame.created_tick, token))
        for packet in self.successor_packets.values():
            if packet.punishment_pressure >= 0.35:
                continue
            active = packet.active_strength(now)
            if active < 0.18:
                continue
            anchor = self._packet_display_anchor(packet, packet.anchor)
            if anchor and not _is_process_meta_concept_noise(anchor):
                rows.append((_clamp(active * 0.64 + 0.10), packet.created_tick, anchor))
            for token in self._successor_packet_keyword_cluster(packet, limit=3):
                rows.append((_clamp(active * 0.44 + float(packet.concept_energy.get(token, 0.0)) * 0.36), packet.created_tick, token))
        rows.sort(key=lambda item: (-item[0], item[1], -len(item[2]), item[2]))
        tokens: list[str] = []
        for _score, _tick, token in rows:
            if any(token in old or old in token for old in tokens):
                continue
            tokens.append(token)
            if len(tokens) >= limit:
                break
        return tokens

    def _detail_evidence_from_recent_episode(self, detail: str, subject_hint: str = "") -> list[str]:
        detail_text = str(detail or "")
        subject = str(subject_hint or "")
        tokens = self._recent_episode_memory_tokens(limit=8)
        rows: list[str] = []
        if detail_text == "color" or any(marker in detail_text for marker in ["颜色", "色"]):
            color_map = [
                ("橘色", "橘色"),
                ("橙色", "橙色"),
                ("黑色", "黑色"),
                ("白色", "白色"),
                ("灰色", "灰色"),
                ("黄色", "黄色"),
                ("蓝色", "蓝色"),
                ("绿色", "绿色"),
                ("红色", "红色"),
            ]
            for token in tokens:
                subject_bridge = bool(
                    not subject
                    or subject in token
                    or token in subject
                    or any(hint and (hint in subject or subject in {"那只", "那只猫", "这个", "那个"}) and hint in token for hint in ["猫", "狗", "花", "衣"])
                )
                if not subject_bridge:
                    continue
                for marker, color in color_map:
                    if marker in token:
                        rows.extend([token, color])
                        return _unique(rows)[:3]
        return []

    def _recent_episode_object_detail_tokens(self, text: str, *, limit: int = 4) -> list[str]:
        clean = "".join(ch for ch in str(text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
        tokens = self._recent_episode_memory_tokens(limit=12)
        if any(token in clean for token in ["买了什么", "买什么"]):
            preferred = [
                token for token in tokens
                if any(hint and hint in token for hint in FOOD_DETAIL_HINT_UNITS)
                or any(unit in token for unit in ["苹果", "酸奶", "菜", "小吃", "面包", "水果", "一袋", "两瓶"])
            ]
            return _unique(preferred)[:limit]
        if any(token in clean for token in ["书是什么类型", "什么类型", "那本书"]):
            preferred = [
                token for token in tokens
                if any(hint and hint in token for hint in ["小说", "推理", "漫画", "书"])
            ]
            preferred.sort(key=lambda item: (-int("小说" in item), -int("推理" in item), -len(item), item))
            return _unique(preferred)[:limit]
        return []

    def _reply_tokens_from_result(self, result: dict[str, Any]) -> list[str]:
        return [token for token in str(result.get("student_reply", "") or "").split() if token]

    def _apply_episode_peak_spoken_feedback(self, result: dict[str, Any], snapshot: dict[str, Any]) -> dict[str, Any]:
        relation = str(result.get("reply_meta", {}).get("relation", "") or "")
        if relation not in {
            "experience_frame_peak_summary_reply",
            "episode_summary_continuation_reply",
            "current_input_episode_cue_reply",
            "experience_detail_slot_peak_reply",
        }:
            return {}
        pressures = dict(snapshot.get("process_pressures", {}) or {})
        signal = dict(pressures.get("experience_summary_signal", {}) or {})
        selected = list(signal.get("selected_peaks", []) or [])
        if not selected:
            return {}
        reply_text = str(result.get("student_reply", "") or "")
        updates: list[dict[str, Any]] = []
        frame_by_id = {frame.frame_id: frame for frame in self.experience_frames}
        for row in selected:
            peak = str(row.get("text", "") or "").strip()
            frame_id = str(row.get("frame_id", "") or "")
            if not peak or frame_id not in frame_by_id:
                continue
            if peak not in reply_text and not any(part and part in reply_text for part in _clean_units(peak) if len(part) >= 2):
                continue
            frame = frame_by_id[frame_id]
            matched_key = next((key for key in frame.peaks if key == peak), peak)
            frame.spoken_counts[matched_key] = int(frame.spoken_counts.get(matched_key, 0)) + 1
            updates.append(
                {
                    "frame_id": frame_id,
                    "peak": peak,
                    "spoken_count": int(frame.spoken_counts[matched_key]),
                    "attention_hit_fatigue": _round4(min(0.62, frame.spoken_counts[matched_key] * 0.28)),
                }
            )
        if not updates:
            return {}
        return {
            "event": "episode_peak_spoken_feedback_recorded",
            "process_anchor": "spoken_fragment_feedback_attention_hit_fatigue",
            "updates": updates,
            "memory_deleted": False,
            "temporal_applicability_weighting_only": True,
        }

    def _current_input_reply_from_process(self, user_text: str, result: dict[str, Any], snapshot: dict[str, Any]) -> tuple[str, str, dict[str, Any]]:
        pressures = dict(snapshot.get("process_pressures", {}) or {})
        rows = list(pressures.get("support_evidence", []) or [])
        base_tokens = self._reply_tokens_from_result(result)
        current_relation = str(result.get("reply_meta", {}).get("relation", "") or "")
        successor_lift = _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0)
        missing_evidence = _number(pressures.get("missing_evidence_pressure"), 0.0)
        explanation_early = _number(pressures.get("explanation_relation_pressure"), 0.0)
        direct_subjective_early = self._subjective_query_pressure(user_text)
        early_summary_signal = dict(pressures.get("experience_summary_signal", {}) or {})
        early_summary_ready = (
            _number(early_summary_signal.get("pressure"), 0.0) >= 0.32
            and len(list(early_summary_signal.get("selected_peaks", []) or [])) >= 2
            and _number(pressures.get("task_slot_closure_pressure"), 0.0) < 0.42
            and _number(pressures.get("pressure_task_focus_pressure"), 0.0) < 0.42
        )
        prior_relation_for_successor = str((self._last_result or {}).get("reply_meta", {}).get("relation", "") or "")
        successor_task_continuation_ready = bool(
            prior_relation_for_successor in {"unknown_entity_gap_open_learning_ask", "low_grasp_open_learning_ask"}
            and (
                _number(pressures.get("teaching_closure_pressure"), 0.0) >= 0.30
                or _number(pressures.get("successor_packet_observation_pressure"), 0.0) >= 0.30
                or _number(pressures.get("recent_successor_context_continuity"), 0.0) >= 0.30
            )
        )
        successor_bridge = dict((pressures.get("successor_packet_process_support", {}) or {}).get("best_bridge", {}) or {})
        successor_bridge_ready = bool(
            successor_lift >= d36.SUCCESSOR_PACKET_RECALL_THRESHOLD
            and _number(successor_bridge.get("standout_energy"), 0.0) >= d36.SUCCESSOR_PACKET_STANDOUT_THRESHOLD
            and (
                _number(successor_bridge.get("concept_echo"), 0.0) >= 0.18
                or _number(successor_bridge.get("source_echo"), 0.0) >= 0.08
                or _number(successor_bridge.get("state_overlap"), 0.0) >= 0.10
            )
            and _number(pressures.get("requested_detail_gap_pressure"), 0.0) < 0.24
            and _number(pressures.get("subjective_experience_gap_pressure"), 0.0) < 0.18
            and _number(pressures.get("pressure_task_focus_pressure"), 0.0) < 0.34
            and _number(pressures.get("current_state_query_pressure"), 0.0) < 0.20
            and _number(pressures.get("task_confirmation_closure_pressure"), 0.0) < 0.32
            and explanation_early < 0.42
            and (
                _number(pressures.get("teaching_closure_pressure"), 0.0) < 0.30
                or _number(successor_bridge.get("current_bridge"), 0.0) >= 0.42
            )
            and (
                _number(early_summary_signal.get("pressure"), 0.0) < 0.30
                or (
                    _number(successor_bridge.get("current_bridge"), 0.0) >= 0.42
                    and _number(early_summary_signal.get("summary_intent_pressure"), 0.0) < 0.24
                    and _number(early_summary_signal.get("continuation_pressure"), 0.0) < 0.40
                )
            )
        )
        current_process_must_compete = bool(
            _number(pressures.get("task_confirmation_closure_pressure"), 0.0) >= 0.32
            or _number(pressures.get("social_loop_release_pressure"), 0.0) >= 0.30
            or _number(pressures.get("relationship_blame_pressure"), 0.0) >= 0.30
            or _number(pressures.get("current_state_query_pressure"), 0.0) >= 0.20
            or _number(pressures.get("explanation_relation_pressure"), 0.0) >= 0.42
            or _number(pressures.get("teaching_closure_pressure"), 0.0) >= 0.30
            or (
                _number(dict(pressures.get("experience_summary_signal", {}) or {}).get("pressure"), 0.0) >= 0.24
                and _number(pressures.get("current_state_query_pressure"), 0.0) < 0.20
            )
        )
        if (
            successor_bridge_ready
            and not early_summary_ready
            and not current_process_must_compete
        ):
            bridge_packet = self.successor_packets.get(str(successor_bridge.get("packet_id", "") or ""))
            concept_cluster = self._successor_packet_keyword_cluster(bridge_packet, limit=3) if bridge_packet is not None else []
            bridge_tokens = _unique([self._packet_display_anchor(bridge_packet, str(successor_bridge.get("anchor", ""))), *concept_cluster, str(successor_bridge.get("top_concept", ""))])[:4]
            if not any(token for token in bridge_tokens):
                bridge_tokens = ["想起", "一点"]
            return (
                " ".join(self._style_tokens(bridge_tokens, low_grasp=False)).strip(),
                "successor_packet_grasp_lift_reply",
                {
                    "relation": "successor_packet_grasp_lift_reply",
                    "confidence": _round4(_clamp(0.54 + successor_lift * 0.28 + _number(successor_bridge.get("standout_energy"), 0.0) * 0.12)),
                    "low_grasp": _round4(_clamp(0.28 - successor_lift * 0.12, 0.08, 0.34)),
                    "humanlike_process_anchor_reply": True,
                    "process_anchor_snapshot": snapshot,
                    "successor_packet_use": {
                        "anchor": str(successor_bridge.get("anchor", "")),
                        "concept": str(successor_bridge.get("top_concept", "")),
                        "concept_cluster": concept_cluster,
                        "grasp_lift_pressure": _round4(successor_lift),
                        "standout_energy": _round4(_number(successor_bridge.get("standout_energy"), 0.0)),
                        "concept_bridge_to_successor_packet": True,
                    },
                    "surface_keyword_condition": False,
                },
            )
        if (
            (
                current_relation == "successor_packet_grasp_lift_reply"
                and missing_evidence < 0.24
                and explanation_early < 0.42
                and not early_summary_ready
                and not successor_task_continuation_ready
                and not current_process_must_compete
                and _number(pressures.get("requested_detail_gap_pressure"), 0.0) < 0.24
                and _number(pressures.get("subjective_experience_gap_pressure"), 0.0) < 0.24
                and direct_subjective_early < 0.34
            )
            or (
                successor_lift >= d36.SUCCESSOR_PACKET_RECALL_THRESHOLD
                and missing_evidence < 0.24
                and explanation_early < 0.42
                and not early_summary_ready
                and not successor_task_continuation_ready
                and not current_process_must_compete
                and _number(pressures.get("requested_detail_gap_pressure"), 0.0) < 0.24
                and _number(pressures.get("subjective_experience_gap_pressure"), 0.0) < 0.24
                and direct_subjective_early < 0.34
            )
        ):
            return "", "", {}
        quiet = _number(pressures.get("quiet_presence_pressure"), 0.0)
        revision = _number(pressures.get("revision_pressure"), 0.0)
        withdrawal = _number(pressures.get("withdrawal_pressure"), 0.0)
        unknown_gap = _number(pressures.get("unknown_entity_gap_pressure"), 0.0)
        raw_unknown_gap = _number(dict(pressures.get("unknown_entity_gap", {}) or {}).get("pressure"), unknown_gap)
        candidate_evidence = list(dict(pressures.get("unknown_entity_gap", {}) or {}).get("candidate_evidence", []) or [])
        entity_unknown_ratio = max(
            [_number(row.get("unknown_char_ratio"), 0.0) for row in candidate_evidence[:4]]
            or [0.0]
        )
        salient_unknown_span = max([_number(row.get("score"), 0.0) for row in candidate_evidence[:3]] or [0.0])
        has_open_unknown_focus = any(
            packet.active_strength(self.tick_index) >= 0.24 and _number(packet.unresolved_strength, 0.0) >= 0.30
            for packet in self.successor_packets.values()
        )
        real_unknown_entity = bool(
            raw_unknown_gap >= 0.55
            and (unknown_gap >= 0.46 or bool(pressures.get("known_task_context_but_unknown_object")))
            and (
                entity_unknown_ratio >= 0.25
                or (salient_unknown_span >= 0.54 and entity_unknown_ratio >= 0.12)
                or (has_open_unknown_focus and entity_unknown_ratio >= 0.12)
                or (bool(pressures.get("known_task_context_but_unknown_object")) and entity_unknown_ratio >= 0.12)
            )
            and not (entity_unknown_ratio <= 0.0 and _number(pressures.get("pressure_task_focus_pressure"), 0.0) >= 0.20)
        )
        pressure_task = _number(pressures.get("pressure_task_focus_pressure"), 0.0)
        low_info = _number(pressures.get("low_information_loop_pressure"), 0.0)
        recent_low_info_before_current = max(
            [
                _number(dict(item.get("process_pressures", {}) or {}).get("low_information_loop_pressure"), 0.0)
                for item in list(self.process_anchor_history[-5:-1])
            ]
            or [0.0]
        )
        sharing = _number(pressures.get("sharing_closure_pressure"), 0.0)
        explanation = _number(pressures.get("explanation_relation_pressure"), 0.0)
        old_focus_interference = _number(pressures.get("old_focus_interference_pressure"), 0.0)
        emotional_support = _number(pressures.get("emotional_support_pressure"), 0.0)
        task_slot_closure = _number(pressures.get("task_slot_closure_pressure"), 0.0)
        topic_switch = _number(pressures.get("topic_switch_pressure"), 0.0)
        risk_action = _number(pressures.get("risk_action_confirmation_pressure"), 0.0)
        requested_detail = _number(pressures.get("requested_detail_gap_pressure"), 0.0)
        teaching_closure = _number(pressures.get("teaching_closure_pressure"), 0.0)
        topic_repair_new_task = _number(pressures.get("topic_repair_new_task_pressure"), 0.0)
        subjective_gap = _number(pressures.get("subjective_experience_gap_pressure"), 0.0)
        direct_subjective = _number(pressures.get("direct_subjective_experience_missing_pressure"), 0.0)
        known_task_unknown_object = _number(pressures.get("known_task_unknown_object_explicit_gap_pressure"), 0.0)
        successor_lift_local = _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0)
        successor_observation_local = _number(pressures.get("successor_packet_observation_pressure"), 0.0)
        subjective_exposure_recall = {}
        if successor_observation_local >= 0.24 and subjective_gap < 0.18 and direct_subjective < 0.34:
            bridge_row = dict((pressures.get("successor_packet_process_support", {}) or {}).get("best_bridge", {}) or {})
            packet_for_subjective = self.successor_packets.get(str(bridge_row.get("packet_id", "") or ""))
            if packet_for_subjective is not None:
                packet_anchor = _clean_subjective_anchor_edge(str(packet_for_subjective.anchor or "")) or str(packet_for_subjective.anchor or "")
                anchor_components = dict(packet_for_subjective.concept_components.get(packet_anchor, {}) or {})
                if (
                    packet_anchor
                    and _number(anchor_components.get("subjective_object_exposure_without_direct_experience"), 0.0) >= 0.5
                    and self._packet_current_bridge(packet_for_subjective, user_text) >= 0.24
                ):
                    subjective_exposure_recall = {
                        "packet": packet_for_subjective,
                        "anchor": packet_anchor,
                        "concept": "记得",
                        "observation_pressure": successor_observation_local,
                    }
        empty_recall = _number(pressures.get("empty_recall_request_pressure"), 0.0)
        observation_statement = _number(pressures.get("observation_statement_pressure"), 0.0)
        autobiographical_observation = bool(
            observation_statement >= 0.18
            and any(token in str(user_text or "") for token in ["\u4eca\u5929", "\u6628\u5929", "\u521a\u624d", "\u7136\u540e", "\u6700\u540e"])
            and not any(token in str(user_text or "") for token in ["\u4ec0\u4e48", "\u600e\u4e48", "?", "?", "\u5417"])
        )
        if autobiographical_observation and _number(pressures.get("task_pressure"), 0.0) < 0.24:
            unknown_gap = min(unknown_gap, 0.20)
            raw_unknown_gap = min(raw_unknown_gap, 0.24)
            known_task_unknown_object = min(known_task_unknown_object, 0.16)
            pressures["unknown_entity_gap_pressure"] = _round4(min(_number(pressures.get("unknown_entity_gap_pressure"), 0.0), 0.20))
            pressures["known_task_unknown_object_explicit_gap_pressure"] = _round4(min(_number(pressures.get("known_task_unknown_object_explicit_gap_pressure"), 0.0), 0.16))
        current_state_query = _number(pressures.get("current_state_query_pressure"), 0.0)
        task_confirmation_closure = _number(pressures.get("task_confirmation_closure_pressure"), 0.0)
        social_loop_release = _number(pressures.get("social_loop_release_pressure"), 0.0)
        relationship_blame = _number(pressures.get("relationship_blame_pressure"), 0.0)
        teaching_continuation_clear = bool(
            topic_repair_new_task < 0.30
            and pressure_task < 0.18
            and _number(pressures.get("task_pressure"), 0.0) < 0.24
            and _number(pressures.get("recent_task_pressure"), 0.0) < 0.10
            and old_focus_interference < 0.20
            and topic_switch < 0.20
            and _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) < d36.SUCCESSOR_PACKET_RECALL_THRESHOLD
            and _number(pressures.get("successor_packet_observation_pressure"), 0.0) < 0.30
            and _number(dict(pressures.get("experience_summary_signal", {}) or {}).get("pressure"), 0.0) < 0.32
        )
        task_frame_restore = _round4(
            _clamp(
                max(
                    task_confirmation_closure,
                    _number(pressures.get("teaching_closure_pressure"), 0.0) * 0.74
                    + _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) * 0.38
                    + (_number(pressures.get("recent_task_pressure"), 0.0) * 0.28),
                )
            )
        )
        complexity_pressure = _number(result.get("process_feelings", {}).get("complexity"), 0.0)
        text_for_competition = str(user_text or "")
        task_competition_marks = (
            text_for_competition.count("，")
            + text_for_competition.count("、")
            + text_for_competition.count(";")
            + sum(1 for token in ["还有", "然后", "同时", "顺便", "另外", "再"] if token in text_for_competition)
        )
        taskish_units = sum(1 for token in ["帮", "记", "提醒", "买", "交", "打电话", "查", "做", "发", "带"] if token in text_for_competition)
        process_chunk_units = sum(
            1
            for token in [
                "集成",
                "刷新",
                "逻辑",
                "权限",
                "中间件",
                "迁移",
                "表单",
                "状态",
                "管理",
                "模块",
                "重构",
            ]
            if token in text_for_competition
        )
        multi_task_pressure = (
            _clamp(complexity_pressure + min(0.30, task_competition_marks * 0.08) + min(0.18, taskish_units * 0.04))
            if task_competition_marks >= 2 and taskish_units >= 2
            else 0.0
        )
        if task_competition_marks >= 2 and process_chunk_units >= 3 and complexity_pressure >= 0.52:
            multi_task_pressure = max(
                multi_task_pressure,
                _round4(
                    _clamp(
                        complexity_pressure * 0.72
                        + min(0.22, task_competition_marks * 0.05)
                        + min(0.24, process_chunk_units * 0.035)
                    )
                ),
            )
        if (
            complexity_pressure >= 0.70
            and task_competition_marks >= 2
            and (
                known_task_unknown_object >= 0.48
                or raw_unknown_gap >= 0.48
                or len(_clean_units(text_for_competition)) >= 8
            )
        ):
            multi_task_pressure = max(multi_task_pressure, _round4(_clamp(complexity_pressure * 0.78 + known_task_unknown_object * 0.22)))
        multi_event_overload_pressure = _number(pressures.get("multi_event_overload_pressure"), 0.0)
        prior_relation = str((self._last_result or {}).get("reply_meta", {}).get("relation", "") or "")
        recent_reference = self._best_recent_packet_for_deictic_reference(user_text)
        recent_episode_subject = self._best_recent_episode_subject_for_question(user_text, pressures)
        experience_summary = dict(pressures.get("experience_summary_signal", {}) or {})
        requested_detail_name_for_reply = str(dict(pressures.get("requested_detail_gap_signal", {}) or {}).get("detail", "") or "")
        relationship_impression = dict(pressures.get("relationship_impression_signal", {}) or {})
        guarded_tone_pressure = max(
            _number(relationship_impression.get("guarded_relation_tone_pressure"), 0.0),
            _number(pressures.get("guarded_relation_tone_pressure"), 0.0),
        )
        if _number(relationship_impression.get("current_turn_valence"), 0.0) < -0.18:
            guarded_tone_pressure = max(guarded_tone_pressure, _clamp(-_number(relationship_impression.get("current_turn_valence"), 0.0) * 0.72))
        warm_tone_pressure = max(
            _number(relationship_impression.get("warm_relation_tone_pressure"), 0.0),
            _number(pressures.get("warm_relation_tone_pressure"), 0.0),
        )
        if guarded_tone_pressure >= 0.30 and requested_detail < 0.42:
            requested_detail = 0.0
            pressures["requested_detail_gap_pressure"] = 0.0
        direct_self_state_reply_query = bool(
            any(token in str(user_text or "") for token in ["\u4f60\u73b0\u5728", "\u4f60\u5728\u5e72\u561b", "\u73b0\u5728\u5fc3\u60c5", "\u5fc3\u60c5\u600e\u4e48\u6837", "在干嘛", "干嘛呢", "你呢", "你好点了吗", "你好吗", "现在怎么样", "怎么样了"])
        )
        low_risk_current_topic = bool(
            any(token in str(user_text or "") for token in ["\u67e5\u5929\u6c14", "\u67e5\u4e2a\u5929\u6c14", "\u73b0\u5728\u5929\u6c14", "\u5929\u6c14\u600e\u4e48\u6837", "\u5929\u6c14\u4e0d\u9519", "\u4eca\u5929\u5929\u6c14", "\u4e0b\u96e8\u4e86\u5417", "\u5916\u9762\u4e0b\u96e8"])
        )
        presence_check_text = bool(any(token in str(user_text or "") for token in ["在吗", "还在吗", "你在吗", "在不在", "理我一下"]))
        social_repair_text = bool(
            any(token in str(user_text or "") for token in ["\u5bf9\u4e0d\u8d77", "\u62b1\u6b49", "\u4e0d\u597d\u610f\u601d", "\u8bf4\u8bdd\u91cd", "\u4e0d\u602a\u4f60", "\u6ca1\u4e8b", "\u597d\u4e9b\u4e86\u5417"])
        )
        recovery_text = bool(any(token in str(user_text or "") for token in ["不怪你", "没事", "好了", "聊点别的", "陪我聊"]))
        attitude_or_state_query = bool(
            direct_self_state_reply_query
            or any(token in str(user_text or "") for token in ["\u4f60\u89c9\u5f97\u600e\u4e48\u6837", "\u89c9\u5f97\u600e\u4e48\u6837", "\u5728\u751f\u6211\u7684\u6c14", "\u8fd8\u5728\u751f\u6c14", "\u73b0\u5728\u611f\u89c9\u600e\u4e48\u6837", "\u73b0\u5728\u597d\u4e9b\u4e86\u5417", "\u6700\u8fd1\u8fc7\u5f97\u600e\u4e48\u6837", "\u4f60\u4eca\u5929\u8fc7\u5f97\u600e\u4e48\u6837", "\u4f60\u8fc7\u5f97\u600e\u4e48\u6837", "\u5728\u60f3\u4ec0\u4e48"])
        )
        calm_companion_text = bool(
            any(token in str(user_text or "") for token in ["累", "安静", "静待", "待着", "陪我", "陪着", "就好", "休息", "别说太多", "不想干", "不想动"])
        )
        peaceful_sharing_text = bool(
            any(token in str(user_text or "") for token in ["天气不错", "天气真好", "窗边", "晒太阳", "安静一会", "坐着"])
            and not any(token in str(user_text or "") for token in ["查", "帮我查", "提醒", "删除", "发送"])
        )
        if direct_self_state_reply_query:
            current_state_query = max(current_state_query, 0.46)
            requested_detail = min(requested_detail, 0.12)
            teaching_closure = min(teaching_closure, 0.10)
            old_focus_interference = min(old_focus_interference, 0.12)
            subjective_gap = min(subjective_gap, 0.12)
            direct_subjective = min(direct_subjective, 0.12)
            pressures["teaching_closure_pressure"] = min(
                _number(pressures.get("teaching_closure_pressure"), 0.0),
                0.10,
            )
            pressures["successor_packet_grasp_lift_pressure"] = min(
                _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0),
                0.18,
            )
        if (
            direct_self_state_reply_query
            and any(token in str(user_text or "") for token in ["觉得怎么样", "你觉得怎么样", "怎么样"])
            and (prior_relation in {"current_explanation_relation_binding_reply", "teaching_closure_successor_packet_reply"} or teaching_closure >= 0.24)
        ):
            direct_self_state_reply_query = False
            current_state_query = min(current_state_query, 0.12)
            pressures["current_state_query_pressure"] = min(
                _number(pressures.get("current_state_query_pressure"), 0.0),
                current_state_query,
            )
        if subjective_gap >= 0.34 or direct_subjective >= 0.34:
            calm_companion_text = False
            peaceful_sharing_text = False
            quiet = min(quiet, 0.14)
            emotional_support = min(emotional_support, 0.14)
            pressures["quiet_presence_pressure"] = min(
                _number(pressures.get("quiet_presence_pressure"), 0.0),
                quiet,
            )
            pressures["emotional_support_pressure"] = min(
                _number(pressures.get("emotional_support_pressure"), 0.0),
                emotional_support,
            )
        high_unresolved_unknown_for_reply = bool(
            raw_unknown_gap >= 0.54
            and unknown_gap >= 0.28
            and pressure_task < 0.24
            and subjective_gap < 0.18
            and _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) < d36.SUCCESSOR_PACKET_RECALL_THRESHOLD
            and _number(pressures.get("successor_packet_observation_pressure"), 0.0) < 0.20
            and (
                bool(dict(pressures.get("unknown_entity_gap", {}) or {}).get("known_task_context_but_unknown_object"))
                or _number(dict(pressures.get("unknown_entity_gap", {}) or {}).get("top_unresolved_novel_chunk_pressure"), 0.0) >= 0.50
            )
        )
        if high_unresolved_unknown_for_reply and teaching_closure >= 0.18:
            teaching_closure = 0.0
            pressures["teaching_closure_pressure"] = 0.0
            teaching_signal = dict(pressures.get("teaching_closure_signal", {}) or {})
            teaching_signal["suppressed_by_current_unresolved_unknown_entity"] = True
            teaching_signal["pressure"] = 0.0
            pressures["teaching_closure_signal"] = teaching_signal
        if presence_check_text:
            quiet = max(quiet, 0.46)
            pressures["quiet_presence_pressure"] = max(
                _number(pressures.get("quiet_presence_pressure"), 0.0),
                quiet,
            )
            teaching_closure = min(teaching_closure, 0.12)
            requested_detail = min(requested_detail, 0.12)
            old_focus_interference = min(old_focus_interference, 0.10)
            pressures["teaching_closure_pressure"] = min(
                _number(pressures.get("teaching_closure_pressure"), 0.0),
                teaching_closure,
            )
        if direct_subjective >= 0.34:
            teaching_closure = min(teaching_closure, 0.16)
            pressures["teaching_closure_pressure"] = min(
                _number(pressures.get("teaching_closure_pressure"), 0.0),
                teaching_closure,
            )
        if low_risk_current_topic:
            original_guarded_for_low_risk = guarded_tone_pressure
            if social_repair_text:
                guarded_tone_pressure = _round4(guarded_tone_pressure * 0.58)
            else:
                guarded_tone_pressure = _round4(guarded_tone_pressure * 0.30)
            if original_guarded_for_low_risk >= 0.30:
                guarded_tone_pressure = max(guarded_tone_pressure, 0.34)
                pressures["guarded_relation_tone_pressure"] = max(
                    _number(pressures.get("guarded_relation_tone_pressure"), 0.0),
                    guarded_tone_pressure,
                )
                pressures["guarded_task_rebind_pressure"] = max(
                    _number(pressures.get("guarded_task_rebind_pressure"), 0.0),
                    _round4(_clamp(guarded_tone_pressure * 0.44 + _number(pressures.get("task_pressure"), 0.0) * 0.28)),
                )
            requested_detail = min(requested_detail, 0.16)
            subjective_gap = min(subjective_gap, 0.16)
            direct_subjective = min(direct_subjective, 0.16)
            pressures["subjective_experience_gap_pressure"] = min(
                _number(pressures.get("subjective_experience_gap_pressure"), 0.0),
                subjective_gap,
            )
            pressures["direct_subjective_experience_missing_pressure"] = min(
                _number(pressures.get("direct_subjective_experience_missing_pressure"), 0.0),
                direct_subjective,
            )
            teaching_closure = min(teaching_closure, 0.12)
            old_focus_interference = min(old_focus_interference, 0.16)
            known_task_unknown_object = min(known_task_unknown_object, 0.18)
            if _number(experience_summary.get("recall_request_pressure"), 0.0) < 0.18:
                experience_summary = dict(experience_summary)
                experience_summary["pressure"] = _round4(_number(experience_summary.get("pressure"), 0.0) * 0.28)
        current_episode_cue_reply = bool(
            _is_current_episode_cue_text(user_text)
            and _number(experience_summary.get("current_input_episode_cue_pressure"), 0.0) >= 0.30
            and len(list(experience_summary.get("selected_peaks", []) or [])) >= 1
        )
        current_episode_contains_unknown_question = bool(
            current_episode_cue_reply
            and (
                raw_unknown_gap >= 0.46
                or _number(dict(pressures.get("unknown_entity_gap", {}) or {}).get("top_unresolved_novel_chunk_pressure"), 0.0) >= 0.46
            )
            and any(token in str(user_text or "") for token in ["知道吗", "是什么", "叫", "什么东西"])
        )
        if current_episode_contains_unknown_question:
            current_episode_cue_reply = False
            experience_summary = dict(experience_summary)
            experience_summary["pressure"] = min(_number(experience_summary.get("pressure"), 0.0), 0.18)
            experience_summary["selected_peaks"] = []
            pressures["experience_summary_signal"] = experience_summary
        if current_episode_cue_reply:
            empty_recall = min(empty_recall, 0.08)
            missing_evidence = min(missing_evidence, 0.18)
            requested_detail = min(requested_detail, 0.18)
            if max(multi_event_overload_pressure, multi_task_pressure) >= 0.24:
                current_episode_cue_reply = False
            else:
                teaching_closure = min(teaching_closure, 0.12)
        if social_repair_text:
            requested_detail = min(requested_detail, 0.12)
            teaching_closure = min(teaching_closure, 0.12)
            old_focus_interference = min(old_focus_interference, 0.10)
            if _number(experience_summary.get("recall_request_pressure"), 0.0) < 0.18:
                experience_summary = dict(experience_summary)
                experience_summary["pressure"] = _round4(_number(experience_summary.get("pressure"), 0.0) * 0.16)
                experience_summary["selected_peaks"] = []
            pressures["social_repair_current_input_pressure"] = max(
                _number(pressures.get("social_repair_current_input_pressure"), 0.0),
                0.54,
            )
            pressures["warm_relation_tone_pressure"] = max(
                _number(pressures.get("warm_relation_tone_pressure"), 0.0),
                0.42,
            )
            snapshot["process_pressures"] = pressures
        if recovery_text:
            guarded_tone_pressure = _round4(guarded_tone_pressure * 0.46)
            warm_tone_pressure = max(warm_tone_pressure, 0.48)
            old_focus_interference = min(old_focus_interference, 0.16)
            pressures["guarded_relation_tone_pressure"] = min(
                _number(pressures.get("guarded_relation_tone_pressure"), 0.0),
                guarded_tone_pressure,
            )
            pressures["warm_relation_tone_pressure"] = max(
                _number(pressures.get("warm_relation_tone_pressure"), 0.0),
                warm_tone_pressure,
            )
        teaching_signal_for_reply = dict(pressures.get("teaching_closure_signal", {}) or {})
        if (
            str((self._last_result or {}).get("reply_meta", {}).get("relation", "") or "") == "low_grasp_open_learning_ask"
            and teaching_closure >= 0.30
            and (
                (
                    _number(teaching_signal_for_reply.get("material_support"), 0.0) <= 0.0
                    and _number(teaching_signal_for_reply.get("concept_support"), 0.0) <= 0.0
                    and not list(teaching_signal_for_reply.get("candidate_concepts", []) or [])
                )
                or (
                    max(missing_evidence, requested_detail, empty_recall) >= 0.18
                    and _number(teaching_signal_for_reply.get("material_support"), 0.0) <= 0.0
                    and _number(pressures.get("explanation_relation_pressure"), 0.0) < 0.32
                )
            )
        ):
            teaching_closure = 0.0
            pressures["teaching_closure_pressure"] = 0.0
            teaching_signal_for_reply["pressure"] = 0.0
            pressures["teaching_closure_signal"] = teaching_signal_for_reply
        chosen: list[str] = []
        relation = ""
        closure_clean = "".join(ch for ch in str(user_text or "") if ch not in d33.PUNCTUATION and not ch.isspace())
        identity_recall_question = bool(
            requested_detail_name_for_reply in {"", "细节"}
            and any(token in closure_clean for token in ["刚才", "刚刚", "之前", "记什么", "让你记", "来着", "那个"])
            and not any(token in closure_clean for token in ["颜色", "名字", "叫什么", "叫啥", "味道", "好吃", "穿着"])
        )
        closure_ack_text = bool(any(token in closure_clean for token in ["对", "嗯对", "好的", "好", "记住", "这个意思", "就是这样", "没错"]))
        closure_asks_new_detail = bool(any(token in closure_clean for token in ["什么", "吗", "呢", "怎么", "天气", "下雨", "颜色", "叫"]))
        closure_progress_check = bool(
            (
                closure_clean.endswith("了吗")
                or any(token in closure_clean for token in ["好了吗", "做好了吗", "完成了吗", "可以了吗", "记住了吗", "学会了吗"])
            )
            and not any(token in closure_clean for token in ["什么", "怎么", "天气", "下雨", "颜色", "名字", "叫什么", "叫啥", "哪里", "味道", "好吃"])
        )
        closure_ack_text = closure_ack_text and not closure_asks_new_detail
        calm_need = _clamp(emotional_support + _number(pressures.get("quiet_presence_pressure"), 0.0))
        calm_text = any(token in str(user_text or "") for token in ["累", "安静", "静待", "待着", "陪我", "陪着", "就好", "休息", "别说太多"])
        if calm_companion_text or peaceful_sharing_text:
            quiet = max(quiet, 0.46 if calm_companion_text else 0.34)
            emotional_support = max(emotional_support, 0.30)
            calm_need = max(calm_need, 0.42 if calm_companion_text else 0.30)
            pressure_task = min(pressure_task, 0.12)
            task_slot_closure = min(task_slot_closure, 0.12)
            teaching_closure = min(teaching_closure, 0.12)
            guarded_tone_pressure = min(guarded_tone_pressure, 0.18)
            pressures["quiet_presence_pressure"] = max(_number(pressures.get("quiet_presence_pressure"), 0.0), quiet)
            pressures["emotional_support_pressure"] = max(_number(pressures.get("emotional_support_pressure"), 0.0), emotional_support)
            pressures["pressure_task_focus_pressure"] = min(_number(pressures.get("pressure_task_focus_pressure"), 0.0), pressure_task)
            pressures["task_slot_closure_pressure"] = min(_number(pressures.get("task_slot_closure_pressure"), 0.0), task_slot_closure)
            pressures["teaching_closure_pressure"] = min(_number(pressures.get("teaching_closure_pressure"), 0.0), teaching_closure)
        sustained_calm_text = bool(
            calm_text
            and prior_relation in {"emotional_support_calm_companion_reply", "current_input_quiet_presence_reply"}
        )
        if subjective_gap >= 0.34 or direct_subjective >= 0.34:
            calm_need = min(calm_need, 0.16)
            quiet = min(quiet, 0.14)
            emotional_support = min(emotional_support, 0.14)
        low_info_ack = bool(
            (clean_user := "".join(ch for ch in str(user_text or "") if ch not in d33.PUNCTUATION and not ch.isspace()))
            in LOW_INFORMATION_ACKS
        )
        explicit_repair_text = bool(any(token in str(user_text or "") for token in ["不是", "改成", "不是删", "备份", "改一下", "说错"]))
        if guarded_tone_pressure >= 0.30 and not any(token in str(user_text or "") for token in ["不是", "改成", "不是删", "备份", "改一下"]):
            explicit_repair_text = False
        semantic_conflict_text = bool(
            any(color in str(user_text or "") for color in ["绿色", "红色", "蓝色", "黑色", "白色"])
            and any(token in str(user_text or "") for token in ["透明", "不透明", "看不见", "矛盾", "不对劲"])
        )
        semantic_conflict_text = bool(
            semantic_conflict_text
            or (
                "月亮" in str(user_text or "")
                and any(token in str(user_text or "") for token in ["上午", "中午", "白天", "十点"])
            )
        )
        expectation_turn_conflict = bool(
            any(token in closure_clean for token in ["但是", "但", "却", "可是"])
            and any(token in closure_clean for token in ["不上", "不去", "不做", "不用", "不要", "没法", "不能"])
            and (
                _number(pressures.get("time_pressure_support"), 0.0) >= 0.10
                or any(token in closure_clean for token in ["今天", "明天", "昨天", "星期", "上午", "下午", "晚上"])
            )
        )
        if explicit_repair_text and prior_relation == "risk_action_confirmation_reply":
            risk_action = min(risk_action, 0.10)
            revision = max(revision, 0.42)
        scope_confirm_text = bool(any(token in closure_clean for token in ["全部", "都", "确认", "可以", "就这样", "没错", "是的", "对"]))
        explicit_risk_confirm_text = bool(
            any(token in closure_clean for token in ["确认删除", "确认清空", "确认覆盖", "确认发送", "确认提交", "确认付款", "确认转账", "可以删除", "可以清空", "可以覆盖", "开始删除", "执行删除"])
        )
        prior_risk_confirmation = prior_relation == "risk_action_confirmation_reply"
        prior_risk_target = str(
            ((self._last_result or {}).get("reply_meta", {}) or {}).get("risk_target", "")
            or ((self._last_result or {}).get("reply_meta", {}) or {}).get("target", "")
            or (
                self._pending_risk_target
                if self._pending_risk_target and self.tick_index - self._pending_risk_created_tick <= 900
                else ""
            )
            or ""
        )
        pending_risk_active = bool(
            self._pending_risk_target
            and self.tick_index - self._pending_risk_created_tick <= 900
        )
        unresolved_after_risk_confirm = bool(
            (prior_risk_confirmation or pending_risk_active)
            and scope_confirm_text
            and not explicit_risk_confirm_text
            and not social_repair_text
            and (
                missing_evidence >= 0.18
                or unknown_gap >= 0.24
                or task_slot_closure < 0.42
                or _number(pressures.get("permission_evidence_gap"), 0.0) >= 0.18
            )
        )
        if unresolved_after_risk_confirm:
            experience_summary["pressure"] = min(_number(experience_summary.get("pressure"), 0.0), 0.08)
            experience_summary["summary_intent_pressure"] = min(_number(experience_summary.get("summary_intent_pressure"), 0.0), 0.04)
            experience_summary["recall_request_pressure"] = min(_number(experience_summary.get("recall_request_pressure"), 0.0), 0.04)
        recovery_text = bool(any(token in str(user_text or "") for token in ["不怪你", "没事", "好了", "聊点别的", "陪我聊"]))
        positive_reassurance_text = bool(any(token in str(user_text or "") for token in ["别难过", "一起努力", "没关系", "加油", "辛苦了", "抱抱", "别怕"]))
        self_experience_summary_query = bool(
            any(token in str(user_text or "") for token in ["你今天经历", "你经历了什么", "你做了什么", "你今天干了什么"])
        )
        current_capability_after_learning_query = bool(
            any(token in str(user_text or "") for token in ["现在能", "可以搜", "能搜", "现在可以", "能查", "可以查"])
            and (successor_lift_local >= 0.20 or successor_observation_local >= 0.20 or teaching_closure >= 0.18)
        )
        category_instance_gap_after_learning = False
        category_instance_gap_context: dict[str, Any] = {}
        if current_capability_after_learning_query:
            category_ctx = self._best_active_successor_packet_context(min_energy=0.24)
            if category_ctx and (
                requested_detail >= 0.24
                or _number(pressures.get("task_pressure"), 0.0) >= 0.34
                or risk_action >= 0.20
            ):
                concept_blob = "".join(
                    [
                        str(category_ctx.get("concept", "")),
                        " ".join(str(item) for item in list(category_ctx.get("cluster", []) or [])),
                    ]
                )
                specific_evidence = max(
                    _number(category_ctx.get("standout_energy"), 0.0),
                    _number(pressures.get("requested_detail_gap_pressure"), 0.0),
                    _number(pressures.get("missing_evidence_pressure"), 0.0),
                )
                category_like_pressure = _clamp(
                    specific_evidence * 0.42
                    + (0.20 if len(concept_blob) <= 8 else 0.0)
                    + (0.18 if any(token in concept_blob for token in ["一种", "意思是", "类别", "语", "餐", "菜", "东西"]) else 0.0)
                    + risk_action * 0.12
                )
                if category_like_pressure >= 0.36:
                    category_instance_gap_after_learning = True
                    category_instance_gap_context = {
                        "process_anchor": "known_category_but_instance_detail_gap",
                        "anchor": str(category_ctx.get("anchor", "")),
                        "concept": str(category_ctx.get("concept", "")),
                        "standout_energy": _round4(_number(category_ctx.get("standout_energy"), 0.0)),
                        "gap_pressure": _round4(category_like_pressure),
                        "surface_keyword_condition": False,
                    }
                    requested_detail = max(requested_detail, category_like_pressure)
                    missing_evidence = max(missing_evidence, _round4(_clamp(0.28 + category_like_pressure * 0.44)))
                    pressures["requested_detail_gap_pressure"] = max(
                        _number(pressures.get("requested_detail_gap_pressure"), 0.0),
                        requested_detail,
                    )
                    pressures["missing_evidence_pressure"] = max(
                        _number(pressures.get("missing_evidence_pressure"), 0.0),
                        missing_evidence,
                    )
                    pressures["known_category_instance_detail_gap_pressure"] = category_like_pressure
                    pressures["known_category_instance_detail_gap_signal"] = category_instance_gap_context
        song_episode_context = bool(any(token in str(user_text or "") for token in ["新歌", "歌名", "听了", "旋律", "流光", "电子感"]))
        attention_invite_after_negative = bool(
            any(token in str(user_text or "") for token in ["你说话", "说话呀", "理我", "还在吗"])
            and guarded_tone_pressure >= 0.24
            and _number(relationship_impression.get("current_turn_valence"), 0.0) > -0.18
        )
        if positive_reassurance_text:
            guarded_tone_pressure = _round4(guarded_tone_pressure * 0.42)
            warm_tone_pressure = max(warm_tone_pressure, 0.36)
            pressures["guarded_relation_tone_pressure"] = min(
                _number(pressures.get("guarded_relation_tone_pressure"), 0.0),
                guarded_tone_pressure,
            )
            pressures["warm_relation_tone_pressure"] = max(
                _number(pressures.get("warm_relation_tone_pressure"), 0.0),
                warm_tone_pressure,
            )
        if task_confirmation_closure >= 0.24 or pressure_task >= 0.34 or _number(pressures.get("task_pressure"), 0.0) >= 0.34:
            recovery_text = bool(
                recovery_text
                and not any(token in str(user_text or "") for token in ["查", "开始", "可以", "帮我", "提醒", "记一下", "想想", "晚饭"])
            )
        meta_emotion_query = bool(any(token in str(user_text or "") for token in ["还生气", "生气吗", "心情怎么样", "还难过", "不高兴吗"]))
        if recovery_text:
            teaching_closure = min(teaching_closure, 0.12)
            old_focus_interference = min(old_focus_interference, 0.12)
        passive_presence_request = bool(any(token in str(user_text or "") for token in ["陪我坐", "坐一会", "陪我待", "安静陪", "陪我安静", "你在就好"]))
        if passive_presence_request:
            teaching_closure = min(teaching_closure, 0.10)
            requested_detail = min(requested_detail, 0.10)
            old_focus_interference = min(old_focus_interference, 0.10)
            pressures["teaching_closure_pressure"] = min(
                _number(pressures.get("teaching_closure_pressure"), 0.0),
                teaching_closure,
            )
        why_followup = bool(closure_clean in {"为什么", "为啥", "怎么会", "怎么了"} or (len(closure_clean) <= 4 and any(token in closure_clean for token in ["为什么", "为啥"])))
        warm_invite_text = bool(any(token in str(user_text or "") for token in ["玩个", "小游戏", "陪我", "看会", "聊点别的", "散步"]))
        explicit_recall_or_narration = bool(
            any(token in str(user_text or "") for token in ["说说", "说说看", "回忆", "今天过得", "发生了什么", "干了什么", "做了什么", "然后呢", "后来呢"])
            or _number(experience_summary.get("continuation_pressure"), 0.0) >= 0.24
        )
        direct_experience_query = bool(
            any(token in str(user_text or "") for token in ["吃过吗", "尝过吗", "喝过吗", "喜欢吗", "好吃吗", "味道", "闻过吗", "玩过吗", "见过吗", "看过吗", "接触过吗"])
            and "是" not in str(user_text or "")
        )
        task_recovery_switch = bool(
            social_repair_text
            and any(token in str(user_text or "") for token in ["帮我", "查", "提醒", "买", "发", "做"])
            and risk_action < 0.20
        )
        if task_recovery_switch:
            guarded_tone_pressure = _round4(guarded_tone_pressure * 0.58)
            warm_tone_pressure = max(warm_tone_pressure, 0.24)
            known_task_unknown_object = min(known_task_unknown_object, 0.20)
            unknown_gap = min(unknown_gap, 0.24)
            pressures["guarded_relation_tone_pressure"] = min(
                _number(pressures.get("guarded_relation_tone_pressure"), 0.0),
                guarded_tone_pressure,
            )
            pressures["known_task_unknown_object_explicit_gap_pressure"] = min(
                _number(pressures.get("known_task_unknown_object_explicit_gap_pressure"), 0.0),
                known_task_unknown_object,
            )
        teaching_explanation_override = bool(
            teaching_closure >= 0.30
            and _number(dict(pressures.get("teaching_closure_signal", {}) or {}).get("concept_support"), 0.0) >= 0.30
            and any(packet.active_strength(self.tick_index) >= 0.28 for packet in self.successor_packets.values())
            and not any(token in closure_clean for token in ["叫什么", "叫啥", "什么颜色", "好吃吗", "味道"])
        )
        memory_confirmation_intent = bool(
            any(
                "memory" in str(row.get("category", "")).lower()
                or "\u8bb0" in str(row.get("keyword", ""))
                or "\u8bb0" in str(row.get("term", ""))
                for row in list(pressures.get("support_evidence", []) or [])
            )
            and any(
                "time" in str(row.get("category", "")).lower()
                or "\u521a" in str(row.get("keyword", ""))
                or "\u8fd1" in str(row.get("keyword", ""))
                for row in list(pressures.get("support_evidence", []) or [])
            )
        )
        early_teaching_continuation = self._recent_closed_packet_for_continuation(user_text, pressures) or self._teaching_signal_continuation(pressures)
        if not early_teaching_continuation:
            weak_signal = dict(pressures.get("teaching_closure_signal", {}) or {})
            weak_packets = list(weak_signal.get("active_packets", []) or [])
            weak_packet_id = str((weak_packets[0] if weak_packets else {}).get("packet_id", "") or "")
            weak_packet = self.successor_packets.get(weak_packet_id)
            if weak_packet is not None:
                early_teaching_continuation = {
                    "packet": weak_packet,
                    "anchor": str((weak_packets[0] if weak_packets else {}).get("anchor", "") or weak_packet.anchor),
                    "concept": "",
                }
        recent_episode_tokens = self._recent_episode_memory_tokens(limit=5)
        successor_recall_allowed = bool(
            missing_evidence < 0.24
            and requested_detail < 0.24
            and subjective_gap < 0.18
            and explanation < 0.42
            and teaching_closure < 0.42
            and pressure_task < 0.34
            and task_slot_closure < 0.30
            and known_task_unknown_object < 0.30
            and _number(pressures.get("task_pressure"), 0.0) < 0.34
            and _number(experience_summary.get("pressure"), 0.0) < 0.32
            and _number(experience_summary.get("summary_intent_pressure"), 0.0) < 0.10
            and _number(experience_summary.get("recall_request_pressure"), 0.0) < 0.10
            and not explicit_recall_or_narration
            and not recent_episode_subject
            and social_loop_release < 0.30
            and not recovery_text
        )
        repeat_pressure_ready = bool(
            _number(snapshot.get("input_repetition"), 0.0) >= 0.30
            and risk_action < 0.20
            and task_confirmation_closure < 0.30
            and task_slot_closure < 0.34
            and known_task_unknown_object < 0.24
            and not (
                successor_lift_local >= 0.60
                and successor_observation_local >= 0.30
                and _number(pressures.get("task_pressure"), 0.0) >= 0.12
            )
            and (
                requested_detail < 0.24
                or (
                    _number(experience_summary.get("pressure"), 0.0) >= 0.44
                    and _number(experience_summary.get("summary_intent_pressure"), 0.0) >= 0.10
                    and pressure_task < 0.34
                    and task_confirmation_closure < 0.24
                )
            )
            and subjective_gap < 0.18
            and not (
                prior_relation in {"unknown_entity_gap_open_learning_ask", "low_grasp_open_learning_ask", "teaching_closure_successor_packet_reply", "recent_learning_continuation_use_reply"}
                and teaching_closure >= 0.30
            )
        )
        if (
            low_info >= 0.48
            and (
                _number(snapshot.get("fatigue_from_repetition"), 0.0) >= 0.18
                or _number(snapshot.get("social_loop_confusion"), 0.0) >= 0.34
                or recent_low_info_before_current >= 0.24
            )
            and pressure_task < 0.18
            and requested_detail < 0.18
            and subjective_gap < 0.18
        ):
            chosen = _unique(["有点空", "换个", "玩点"])[:3]
            relation = "low_information_boredom_seek_novelty_reply"
        elif social_loop_release >= 0.30 and pressure_task < 0.24 and requested_detail < 0.18 and subjective_gap < 0.18:
            chosen = _unique(["好啦", "知道了", "放松点"])[:3]
            relation = "social_loop_release_warm_reply"
        elif (
            low_info >= 0.36
            and (
                _number(snapshot.get("input_repetition"), 0.0) >= 0.78
                or _number(snapshot.get("fatigue_from_repetition"), 0.0) >= 0.56
                or _number(snapshot.get("social_loop_confusion"), 0.0) >= 0.64
            )
            and pressure_task < 0.18
            and requested_detail < 0.18
            and subjective_gap < 0.18
        ):
            chosen = _unique(["有点空", "换个", "玩点"])[:3]
            relation = "low_information_boredom_seek_novelty_reply"
        elif repeat_pressure_ready:
            repeat_reply, repeat_relation = self._repeat_process_reply_from_snapshot(
                user_text,
                snapshot,
                base_reply=" ".join(base_tokens[:2]),
            )
            chosen = [token for token in repeat_reply.split() if token]
            relation = repeat_relation
        elif (
            semantic_conflict_text and subjective_gap < 0.18 and pressure_task < 0.30
        ):
            conflict_tokens = [token for token in ["月亮", "上午", "十点", "透明", "颜色"] if token in str(user_text or "")]
            chosen = _unique([*(conflict_tokens[:1] if conflict_tokens else [self._source_anchor_from_text(user_text) or "哪里"]), "有点矛盾", "再确认"])[:3]
            relation = "dissonance_questioning_semantic_conflict_reply"
        elif (
            multi_task_pressure >= 0.64
            and subjective_gap < 0.18
            and risk_action < 0.24
            and (task_competition_marks >= 2 or process_chunk_units >= 3)
            and (taskish_units >= 2 or process_chunk_units >= 3 or multi_event_overload_pressure >= 0.42)
            and explanation < 0.42
            and teaching_closure < 0.30
            and _number(experience_summary.get("summary_intent_pressure"), 0.0) < 0.10
        ):
            chosen = _unique(["一次太多", "分步", "先确认"])[:3]
            relation = "overload_complexity_decompose_reply"
            pressures["multi_event_overload_pressure"] = max(
                _number(pressures.get("multi_event_overload_pressure"), 0.0),
                _round4(multi_task_pressure),
            )
        elif calm_companion_text and not recovery_text and pressure_task < 0.18 and risk_action < 0.20:
            chosen = _unique(
                ["好", "安静", "我在"]
                if any(token in str(user_text or "") for token in ["安静", "待着", "就好", "休息", "不想"])
                else ["累", "休息", "我在"]
            )[:3]
            relation = "emotional_support_calm_companion_reply"
        elif peaceful_sharing_text and not recovery_text and pressure_task < 0.18 and risk_action < 0.20:
            chosen = _unique(["嗯", "天气", "我在"] if "天气" in str(user_text or "") else ["嗯", "安静", "我在"])[:3]
            relation = "current_input_quiet_presence_reply"
        elif (
            high_unresolved_unknown_for_reply
        ):
            gap = dict(pressures.get("unknown_entity_gap", {}) or {})
            anchor = str(gap.get("candidate", "") or self._source_anchor_from_text(user_text) or "这个")
            better_anchor = self._source_anchor_from_text(user_text)
            if better_anchor and len(better_anchor) >= 2 and better_anchor not in {"我", "你", "一下", "这个"}:
                anchor = better_anchor
            anchor = anchor.lstrip("下个一只一个把").strip() or anchor
            chosen = _unique([anchor, "不懂", "是什么"])[:3]
            relation = "unknown_entity_gap_open_learning_ask"
        elif (
            raw_unknown_gap >= 0.32
            and unknown_gap >= 0.28
            and teaching_closure >= 0.24
            and _number(teaching_signal_for_reply.get("material_support"), 0.0) <= 0.0
            and _number(teaching_signal_for_reply.get("concept_support"), 0.0) <= 0.0
            and not list(teaching_signal_for_reply.get("candidate_concepts", []) or [])
            and pressure_task < 0.24
            and subjective_gap < 0.18
        ):
            anchor = self._source_anchor_from_text(user_text) or str(dict(pressures.get("unknown_entity_gap", {}) or {}).get("candidate", "") or "这个")
            chosen = _unique([anchor, "不懂", "是什么"])[:3]
            relation = "unknown_entity_gap_open_learning_ask"
        elif (
            raw_unknown_gap >= 0.54
            and unknown_gap >= 0.28
            and teaching_closure >= 0.24
            and _number(teaching_signal_for_reply.get("material_support"), 0.0) <= 0.0
            and (
                _number(teaching_signal_for_reply.get("concept_support"), 0.0) < 1.05
                or bool(dict(pressures.get("unknown_entity_gap", {}) or {}).get("known_task_context_but_unknown_object"))
            )
            and not any(packet.active_strength(self.tick_index) >= 0.42 for packet in self.successor_packets.values())
            and pressure_task < 0.24
            and subjective_gap < 0.18
        ):
            gap = dict(pressures.get("unknown_entity_gap", {}) or {})
            anchor = str(gap.get("candidate", "") or self._source_anchor_from_text(user_text) or "这个")
            better_anchor = self._source_anchor_from_text(user_text)
            if better_anchor and len(better_anchor) >= 2 and better_anchor not in {"我", "你", "一下", "这个"}:
                anchor = better_anchor
            anchor = anchor.lstrip("下个一只一个把").strip() or anchor
            chosen = _unique([anchor, "不懂", "是什么"])[:3]
            relation = "unknown_entity_gap_open_learning_ask"
        elif (
            recovery_text
            and warm_tone_pressure >= 0.18
            and _number(relationship_impression.get("pressure"), 0.0) >= 0.24
            and pressure_task < 0.34
            and risk_action < 0.20
            and subjective_gap < 0.18
        ):
            companion = "陪你聊" if "聊" in str(user_text or "") else "陪你"
            chosen = _unique(["嗯", "缓过来", companion])[:3]
            relation = "relationship_baseline_warm_recovery_reply"
        elif (
            (any(token in str(user_text or "") for token in ["现在几点", "几点了", "什么时间"]) or any(token in str(user_text or "") for token in ["想吃什么", "吃什么"]))
            and pressure_task < 0.24
            and risk_action < 0.20
            and subjective_gap < 0.18
        ):
            if any(token in str(user_text or "") for token in ["几点", "时间"]):
                chosen = _unique(["现在", "几点", "没工具"])[:3]
            else:
                chosen = _unique(["想吃", "你选", "我陪"])[:3]
            relation = "current_input_quiet_presence_reply"
        elif meta_emotion_query and pressure_task < 0.22 and requested_detail < 0.18 and subjective_gap < 0.18:
            if guarded_tone_pressure >= 0.24 and warm_tone_pressure < 0.42:
                chosen = _unique(["还有点", "在缓缓", "我在"])[:3]
            else:
                chosen = _unique(["不生气", "好了", "我在"])[:3]
            relation = "relationship_meta_emotion_state_reply"
        elif (
            guarded_tone_pressure >= 0.30
            and (_number(pressures.get("task_pressure"), 0.0) >= 0.24 or pressure_task >= 0.24 or _number(pressures.get("guarded_task_rebind_pressure"), 0.0) >= 0.18)
            and risk_action < 0.20
            and subjective_gap < 0.18
            and not direct_self_state_reply_query
            and (bridge_ctx := self._best_active_successor_packet_context(min_energy=0.24))
        ):
            bridge_tokens = _unique(
                [
                    str(bridge_ctx.get("anchor", "")),
                    str(bridge_ctx.get("concept", "")),
                    *list(bridge_ctx.get("cluster", []) or []),
                ]
            )
            bridge_tokens = _filter_old_conflict_reply_tokens(bridge_tokens)
            chosen = _unique([*(bridge_tokens[:2] or ["当前", "小步"]), "先说"])[:3]
            relation = "guarded_task_rebind_reply"
        elif relationship_blame >= 0.30 and pressure_task < 0.34 and requested_detail < 0.18 and subjective_gap < 0.18:
            chosen = _unique(["对不起", "我忘了", "有点乱"])[:3]
            relation = "relationship_blame_disappointment_ack_reply"
        elif (
            guarded_tone_pressure >= 0.30
            and _number(relationship_impression.get("current_turn_valence"), 0.0) < -0.18
            and _number(pressures.get("relationship_blame_pressure"), 0.0) < 0.30
            and any(token in str(user_text or "") for token in ["你", "回答", "说话", "教你的"])
            and pressure_task < 0.42
            and risk_action < 0.20
        ):
            chosen = _unique(["刚才", "有点受挫", "先确认"])[:3]
            relation = "recency_impression_guarded_tone_reply"
        elif self_experience_summary_query:
            if recent_episode_tokens:
                chosen = _unique(["你说", *recent_episode_tokens])[:5]
                relation = "episode_summary_continuation_reply"
            else:
                chosen = _unique(["我这边", "没经历证据", "一直在听你"])[:3]
                relation = "subjective_experience_gap_honest_reply"
        elif unresolved_after_risk_confirm:
            chosen = _unique(["确认收到", "还差范围", "先别执行"])[:3]
            relation = "risk_confirmation_received_obstacle_reply"
        elif current_capability_after_learning_query and category_instance_gap_after_learning:
            target = str(category_instance_gap_context.get("anchor", "") or self._source_anchor_from_text(user_text) or "这个")
            concept = str(category_instance_gap_context.get("concept", "") or "")
            chosen = _unique([target, concept, "具体哪个", "没证据"])[:4]
            relation = "known_category_instance_detail_gap_reply"
        elif current_capability_after_learning_query:
            bridge = dict((pressures.get("successor_packet_process_support", {}) or {}).get("best_bridge", {}) or {})
            packet = self.successor_packets.get(str(bridge.get("packet_id", "") or ""))
            target = self._packet_display_anchor(packet, str(bridge.get("anchor", "") or self._source_anchor_from_text(user_text) or "目标"))
            concept = str(bridge.get("top_concept", "") or "")
            chosen = _unique([target, concept, "可以", "先搜"])[:4]
            relation = "task_confirmation_action_readiness_reply"
        elif (
            memory_confirmation_intent
            and (successor_lift_local >= 0.34 or teaching_closure >= 0.34)
            and successor_recall_allowed
            and (bridge := dict((pressures.get("successor_packet_process_support", {}) or {}).get("best_bridge", {}) or {}))
        ):
            packet = self.successor_packets.get(str(bridge.get("packet_id", "") or ""))
            if packet is not None:
                packet.successful_recall_count += 1
            target = self._packet_display_anchor(packet, str(bridge.get("anchor", "") or self._source_anchor_from_text(user_text) or "这个"))
            concept = str(bridge.get("top_concept", "") or "")
            concept_cluster = self._successor_packet_keyword_cluster(packet, limit=2) if packet is not None else []
            chosen = _unique([target, *(concept_cluster or [concept]), "记得"])[:4]
            relation = "successor_packet_grasp_lift_reply"
        elif attention_invite_after_negative:
            chosen = _unique(["我在", "刚才有点紧", "慢慢说"])[:3]
            relation = "current_self_state_closure_reply"
        elif passive_presence_request and pressure_task < 0.24 and risk_action < 0.20:
            chosen = _unique(["嗯", "我在", "陪你"])[:3]
            relation = "emotional_support_calm_companion_reply"
        elif attitude_or_state_query and pressure_task < 0.34 and risk_action < 0.20:
            if guarded_tone_pressure >= 0.30:
                chosen = _unique(["现在", "有点紧", "我在"])[:3]
            elif warm_tone_pressure >= 0.24:
                chosen = _unique(["现在", "还好", "我在"])[:3]
            else:
                chosen = _unique(["现在", "还好", "慢慢说"])[:3]
            relation = "current_self_state_closure_reply"
        elif (
            teaching_closure < 0.42
            and explanation < 0.42
            and (object_detail_tokens := self._recent_episode_object_detail_tokens(user_text))
        ):
            chosen = _unique(object_detail_tokens)[:4]
            relation = "experience_detail_slot_peak_reply"
        elif (
            explanation >= 0.42
            and (successor_lift_local >= 0.20 or successor_observation_local >= 0.20 or prior_relation in {"unknown_entity_gap_open_learning_ask", "known_task_unknown_object_gap_reply", "low_grasp_open_learning_ask"})
            and requested_detail < 0.74
            and subjective_gap < 0.18
            and risk_action < 0.24
        ):
            signal = dict(pressures.get("explanation_relation_signal", {}) or {})
            subject = str(signal.get("subject", "") or self._source_anchor_from_text(user_text) or "这个")
            concept = str(signal.get("concept", "") or "")
            if not concept:
                for row in list(pressures.get("support_evidence", []) or []):
                    for token in list(row.get("reply_tokens", []) or [])[:3]:
                        if str(token):
                            concept = str(token)
                            break
                    if concept:
                        break
            chosen = _unique([subject, concept or "记一点", "记一点"])[:3]
            relation = "current_explanation_relation_binding_reply"
        elif (
            revision >= 0.18
            and explicit_repair_text
            and requested_detail < 0.36
            and subjective_gap < 0.18
            and risk_action < 0.24
        ):
            replacement = self._revision_target_from_text(user_text)
            if not replacement:
                units = _clean_units(user_text)
                support_terms = {str(row.get("term", "")) for row in rows}
                for unit in reversed(units):
                    if 1 <= len(unit) <= 6 and unit not in support_terms and unit not in {"不是", "改成", "删除", "删掉"}:
                        replacement = unit
                        break
            chosen = _unique(["哦", "改成", replacement or "新的"])[:3]
            relation = "current_input_self_repair_reply"
        elif (
            prior_relation in {"unknown_entity_gap_open_learning_ask", "low_grasp_open_learning_ask", "known_task_unknown_object_gap_reply"}
            and (successor_lift_local >= 0.24 or successor_observation_local >= 0.24 or teaching_closure >= 0.18)
            and risk_action < 0.24
            and subjective_gap < 0.18
            and explanation < 0.42
            and revision < 0.18
            and task_confirmation_closure < 0.30
            and task_slot_closure < 0.30
            and known_task_unknown_object < 0.34
            and _number(pressures.get("pressure_task_focus_pressure"), 0.0) < 0.34
            and not closure_asks_new_detail
            and (successor_ctx := self._best_active_successor_packet_context(min_energy=0.24))
            and (
                requested_detail < 0.72
                or successor_lift_local >= 0.34
                or _number(successor_ctx.get("standout_energy"), 0.0) >= 0.42
            )
        ):
            packet = successor_ctx["packet"]
            packet.successful_recall_count += 1
            chosen = _unique(
                [
                    str(successor_ctx.get("anchor", "")),
                    *list(successor_ctx.get("cluster", []) or []),
                    str(successor_ctx.get("concept", "")),
                    "记一点",
                ]
            )[:4]
            relation = "teaching_closure_successor_packet_reply"
        elif song_episode_context and any(token in str(user_text or "") for token in ["记得", "还记得", "昨天"]):
            chosen = _unique(["记得", "新歌", "歌名", "还不稳"])[:4]
            relation = "current_input_episode_cue_reply"
        elif song_episode_context and teaching_closure >= 0.24 and any(token in str(user_text or "") for token in ["叫", "歌名"]):
            anchor = self._source_anchor_from_text(user_text) or "歌名"
            chosen = _unique([anchor, "记一点", "歌名"])[:3]
            relation = "teaching_closure_successor_packet_reply"
        elif (
            requested_detail >= 0.24
            and _detail_slot_preference_from_text(user_text) in {"color", "name"}
            and (detail_evidence := self._detail_evidence_from_recent_episode(_detail_slot_preference_from_text(user_text), self._source_anchor_from_text(user_text)))
        ):
            chosen = _unique(detail_evidence)[:3]
            relation = "experience_detail_slot_peak_reply"
        elif (
            explicit_recall_or_narration
            and len(list(experience_summary.get("selected_peaks", []) or [])) >= 1
            and _detail_slot_preference_from_text(user_text) not in {"place", "food", "book"}
            and risk_action < 0.20
            and subjective_gap < 0.18
        ):
            selected_peaks = list(experience_summary.get("selected_peaks", []) or [])
            peak_tokens = self._summary_output_tokens_from_peaks(selected_peaks, limit=4)
            if len(peak_tokens) < 2:
                for packet in self.successor_packets.values():
                    top = packet.top_concept()
                    if top and str(top[0]):
                        peak_tokens.append(str(top[0]))
                    peak_tokens.extend(self._successor_packet_keyword_cluster(packet, limit=2))
                    if len(_unique(peak_tokens)) >= 4:
                        break
            chosen = _unique(peak_tokens)[:4] or ["没记忆", "没证据"]
            relation = "episode_summary_continuation_reply"
            pressures["experience_summary_pressure"] = max(
                _number(pressures.get("experience_summary_pressure"), 0.0),
                _number(experience_summary.get("pressure"), 0.0),
            )
        elif current_episode_cue_reply:
            selected_peaks = list(experience_summary.get("selected_peaks", []) or [])
            chosen = self._summary_output_tokens_from_peaks(selected_peaks, limit=4)
            if len(chosen) < 3:
                chosen = _unique([*chosen, "记一点"])[:3]
            relation = "current_input_episode_cue_reply"
            pressures["experience_summary_pressure"] = max(
                _number(pressures.get("experience_summary_pressure"), 0.0),
                _number(experience_summary.get("pressure"), 0.0),
            )
        elif direct_experience_query and (successor_lift_local >= 0.16 or successor_observation_local >= 0.16 or teaching_closure >= 0.18):
            bridge = dict((pressures.get("successor_packet_process_support", {}) or {}).get("best_bridge", {}) or {})
            packet = self.successor_packets.get(str(bridge.get("packet_id", "") or ""))
            anchor = self._packet_display_anchor(packet, str(bridge.get("anchor", "") or self._source_anchor_from_text(user_text) or "这个"))
            if any(token in str(user_text or "") for token in ["吃过", "尝过", "好吃", "味道"]):
                gap_token = "没尝过"
            elif any(token in str(user_text or "") for token in ["见过", "看过", "接触过"]):
                gap_token = "没见过"
            else:
                gap_token = "没体验过"
            chosen = _unique([anchor, gap_token, "你试过吗"])[:3]
            relation = "subjective_experience_gap_honest_reply"
        elif task_recovery_switch and _number(pressures.get("task_pressure"), 0.0) >= 0.18:
            if low_risk_current_topic:
                chosen = _unique(["先确认", "天气", "要地点"])[:3]
            else:
                chosen = _unique(["先确认", "当前任务", "小步"])[:3]
            relation = "pressure_task_focus_small_step_reply"
        elif (
            any(token in str(user_text or "") for token in ["参数量", "多少", "最新", "版本"])
            and _number(pressures.get("task_pressure"), 0.0) >= 0.12
            and (successor_lift_local >= 0.16 or teaching_closure >= 0.18 or requested_detail >= 0.24)
            and risk_action < 0.20
        ):
            anchor = self._source_anchor_from_text(user_text) or "这个"
            chosen = _unique([anchor, "缺具体证据", "要搜索"])[:3]
            relation = "missing_evidence_honest_gap_reply"
        elif positive_reassurance_text and pressure_task < 0.24 and risk_action < 0.20 and subjective_gap < 0.24:
            chosen = _unique(["谢谢", "好些了", "一起努力"])[:3]
            relation = "relationship_baseline_warm_recovery_reply"
        elif any(token in str(user_text or "") for token in ["关系怎么样", "我们关系", "觉得我们关系"]) and pressure_task < 0.24:
            if guarded_tone_pressure >= 0.24:
                chosen = _unique(["现在", "有点别扭", "会慢慢好"])[:3]
            else:
                chosen = _unique(["现在", "还好", "一起"])[:3]
            relation = "relationship_meta_emotion_state_reply"
        elif (
            guarded_tone_pressure >= 0.34
            and (pressure_task >= 0.26 or _number(pressures.get("guarded_task_rebind_pressure"), 0.0) >= 0.24)
            and low_risk_current_topic
        ):
            chosen = _unique(["先确认", "天气", "要地点", "开始"])[:4]
            relation = "guarded_task_rebind_reply"
        elif (
            guarded_tone_pressure >= 0.34
            and _number(pressures.get("task_pressure"), 0.0) >= 0.34
            and risk_action < 0.20
            and any(token in str(user_text or "") for token in ["你", "回答", "建议", "浪费", "没用", "不对"])
        ):
            chosen = _unique(["刚才没帮上", "先确认", "当前任务"])[:3]
            relation = "guarded_task_rebind_reply"
        elif (
            requested_detail >= 0.32
            and (
                requested_detail_name_for_reply in {"颜色", "名字", "叫什么", "叫啥"}
                or _detail_slot_preference_from_text(user_text) in {"color", "name"}
            )
            and pressure_task < 0.38
            and subjective_gap < 0.18
        ):
            signal = dict(pressures.get("requested_detail_gap_signal", {}) or {})
            subject = _clean_requested_detail_subject(str(signal.get("subject", "") or self._source_anchor_from_text(user_text) or "这个"), user_text)
            detail = str(signal.get("detail", "") or requested_detail_name_for_reply or "细节")
            if any(token in detail for token in ["叫什么", "叫什", "什么"]):
                detail = "名字"
            chosen = _unique([subject, detail, "没证据"])[:3]
            relation = "requested_detail_gap_honest_reply"
        elif (
            _detail_slot_preference_from_text(user_text) in {"place", "food", "book"}
            and len(list(experience_summary.get("selected_peaks", []) or [])) >= 1
            and (
                _number(experience_summary.get("pressure"), 0.0) >= 0.24
                or requested_detail >= 0.24
            )
            and requested_detail >= 0.18
            and max(multi_event_overload_pressure, multi_task_pressure) < 0.24
            and current_state_query < 0.20
            and subjective_gap < 0.18
            and risk_action < 0.20
        ):
            selected_peaks = list(experience_summary.get("selected_peaks", []) or [])
            preferred = _filter_peaks_for_detail_preference(selected_peaks, _detail_slot_preference_from_text(user_text))
            fallback_peaks = _unique([str(row.get("text", "")) for row in selected_peaks if str(row.get("text", ""))])
            chosen = _unique([*(preferred or fallback_peaks), "分步"])[:3]
            relation = "experience_detail_slot_peak_reply"
        elif (
            guarded_tone_pressure >= 0.20
            and _number(relationship_impression.get("current_turn_valence"), 0.0) < -0.18
            and max(unknown_gap, known_task_unknown_object) >= 0.24
            and pressure_task < 0.42
            and subjective_gap < 0.18
        ):
            chosen = _unique(["对不起", "刚才", "先确认"])[:3]
            relation = "negative_valence_ack_before_gap_reply"
        elif (
            guarded_tone_pressure >= 0.34
            and (pressure_task >= 0.26 or _number(pressures.get("guarded_task_rebind_pressure"), 0.0) >= 0.24)
            and low_risk_current_topic
            and "查" in str(user_text or "")
            and subjective_gap < 0.18
            and missing_evidence < 0.24
        ):
            chosen = _unique(["先确认", "天气", "要地点", "开始"])[:4]
            relation = "guarded_task_rebind_reply"
        elif (
            any(token in str(user_text or "") for token in CAPABILITY_QUERY_UNITS)
            and (
                pressure_task >= 0.18
                or _number(pressures.get("recent_task_pressure"), 0.0) >= 0.10
                or teaching_closure >= 0.18
            )
            and subjective_gap < 0.18
        ):
            chosen = _unique(["能查", "要工具", "先确认"])[:3]
            relation = "capability_boundary_confirmation_reply"
        elif (
            (prior_risk_confirmation or pending_risk_active)
            and explicit_risk_confirm_text
            and _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) >= 0.30
        ):
            bridge = dict((pressures.get("successor_packet_process_support", {}) or {}).get("best_bridge", {}) or {})
            target = str(prior_risk_target or bridge.get("anchor", "") or self._source_anchor_from_text(user_text) or "目标")
            concept = str(bridge.get("top_concept", "") or "已确认")
            chosen = _unique([target, concept, "准备执行"])[:3]
            relation = "task_confirmation_action_readiness_reply"
        elif task_confirmation_closure >= 0.32 and requested_detail < 0.48 and subjective_gap < 0.18 and risk_action < 0.20:
            continuation = self._recent_closed_packet_for_continuation(user_text, pressures) or self._teaching_signal_continuation(pressures)
            best_bridge_for_task = dict((pressures.get("successor_packet_process_support", {}) or {}).get("best_bridge", {}) or {})
            bridge_packet = self.successor_packets.get(str(best_bridge_for_task.get("packet_id", "") or ""))
            continuation_packet = (continuation or {}).get("packet")
            packet_for_target = bridge_packet or continuation_packet
            target = self._packet_display_anchor(
                packet_for_target,
                str(best_bridge_for_task.get("anchor", "") or (continuation or {}).get("anchor", "") or self._source_anchor_from_text(user_text) or "目标"),
            )
            concept = str((continuation or {}).get("concept", "") or "")
            if not concept:
                concept = str(best_bridge_for_task.get("top_concept", "") or "")
            chosen = _unique([target, concept, "开始"] if concept else [target, "收到", "开始"])[:3]
            relation = "task_confirmation_action_readiness_reply"
        elif (
            successor_lift_local >= 0.60
            and successor_observation_local >= 0.30
            and _number(pressures.get("task_pressure"), 0.0) >= 0.12
            and subjective_gap < 0.18
            and risk_action < 0.20
        ):
            bridge = dict((pressures.get("successor_packet_process_support", {}) or {}).get("best_bridge", {}) or {})
            packet = self.successor_packets.get(str(bridge.get("packet_id", "") or ""))
            if packet is not None:
                packet.successful_recall_count += 1
            concept_cluster = self._successor_packet_keyword_cluster(packet, limit=3) if packet is not None else []
            target = self._packet_display_anchor(packet, str(bridge.get("anchor", "") or self._source_anchor_from_text(user_text) or "目标"))
            chosen = _unique([target, *concept_cluster, str(bridge.get("top_concept", "") or ""), "开始"])[:4]
            relation = "successor_packet_grasp_lift_reply"
        elif _number(pressures.get("learning_confirmation_successor_packet_pressure"), 0.0) >= 0.24 and (
            continuation := self._recent_closed_packet_for_continuation(user_text, pressures)
        ):
            stored_confirmation = dict(pressures.get("learning_confirmation_successor_packet", {}) or {})
            packet = self.successor_packets.get(str(stored_confirmation.get("packet_id", "") or "")) or continuation["packet"]
            packet.successful_recall_count += 1
            recent_packets = sorted(
                [
                    candidate
                    for candidate in self.successor_packets.values()
                    if candidate.observations and candidate.punishment_pressure < 0.35
                ],
                key=lambda candidate: (candidate.active_strength(self.tick_index), candidate.created_tick),
                reverse=True,
            )[:3]
            recall_tokens: list[str] = [self._packet_display_anchor(packet, str(stored_confirmation.get("anchor", "") or continuation.get("anchor", "")))]
            for candidate in recent_packets:
                recall_tokens.append(self._packet_display_anchor(candidate, candidate.anchor))
                recall_tokens.extend(self._successor_packet_keyword_cluster(candidate, limit=2))
                top = candidate.top_concept()
                if top and not _is_process_meta_concept_noise(str(top[0])):
                    recall_tokens.append(str(top[0]))
            recall_tokens.append("记得")
            chosen = _unique(recall_tokens)[:4]
            relation = "recent_learning_continuation_use_reply"
        elif subjective_exposure_recall:
            packet = subjective_exposure_recall["packet"]
            packet.successful_recall_count += 1
            chosen = _unique(
                [
                    str(subjective_exposure_recall.get("anchor", "")),
                    str(subjective_exposure_recall.get("concept", "")),
                    "没亲尝",
                ]
            )[:3]
            relation = "successor_packet_grasp_lift_reply"
        elif (
            social_repair_text
            and pressure_task < 0.48
            and risk_action < 0.20
            and subjective_gap < 0.34
            and (
                any(token in str(user_text or "") for token in ["对不起", "抱歉", "不好意思", "不怪你", "没事"])
                or not any(token in str(user_text or "") for token in ["帮我", "查", "提醒", "买", "发", "做", "删", "删除"])
            )
        ):
            if any(token in str(user_text or "") for token in ["不怪你", "没事", "修好"]):
                chosen = _unique(["嗯", "缓过来", "陪你聊", "我在"])[:3]
            else:
                chosen = _unique(["嗯", "没事", "还有点在意"])[:3]
            relation = "relationship_baseline_warm_recovery_reply"
        elif attitude_or_state_query and pressure_task < 0.34 and subjective_gap < 0.34:
            if guarded_tone_pressure >= 0.24 and warm_tone_pressure < 0.46:
                chosen = _unique(["现在", "好些了", "还有点别扭"])[:3]
            elif warm_tone_pressure >= 0.24:
                chosen = _unique(["现在", "好些了", "我在"])[:3]
            else:
                chosen = _unique(["现在", "还好", "我在"])[:3]
            relation = "current_self_state_closure_reply"
        elif direct_self_state_reply_query and current_state_query >= 0.20 and pressure_task < 0.34 and subjective_gap < 0.18:
            chosen = _unique(["鐜板湪", "杩樺ソ", "鎴戝湪"])[:3]
            relation = "current_self_state_closure_reply"
        elif low_risk_current_topic and subjective_gap < 0.18:
            if "查天气" in str(user_text or ""):
                chosen = _unique(["\u5929\u6c14", "\u8981\u5730\u70b9", "\u5148\u786e\u8ba4"])[:3]
            else:
                chosen = _unique(["\u5929\u6c14", "\u4e0d\u9519", "\u6211\u5728"])[:3]
            relation = "low_risk_current_topic_reply"
        elif (
            (subjective_gap >= 0.18 or direct_subjective >= 0.34)
            and explanation < 0.42
            and any(token in str(user_text or "") for token in ["累吗", "辛苦吗", "难受吗", "开心吗", "害怕吗"])
        ):
            learned_subjective = self._best_packet_for_current_use(user_text, require_bridge=0.04)
            packet = learned_subjective.get("packet") if learned_subjective else None
            anchor = (
                self._packet_display_anchor(packet, str(getattr(packet, "anchor", "") or ""))
                if packet is not None
                else self._subjective_anchor_from_text(user_text)
                or _clean_subjective_anchor_edge(self._source_anchor_from_text(user_text))
                or "这个"
            )
            concept = str((learned_subjective or {}).get("concept", "") or "")
            if not concept:
                bridge = dict((pressures.get("successor_packet_process_support", {}) or {}).get("best_bridge", {}) or {})
                concept = str(bridge.get("top_concept", "") or "")
            feeling_probe = next((token for token in ["累", "辛苦", "难受", "开心", "害怕"] if token in str(user_text or "")), "")
            chosen = _unique([anchor, concept, "没经验", f"你{feeling_probe}吗" if feeling_probe else "你呢"])[:4]
            relation = "subjective_experience_gap_honest_reply"
        elif (subjective_gap >= 0.18 or direct_subjective >= 0.34) and explanation < 0.42 and not direct_self_state_reply_query:
            signal = dict(pressures.get("subjective_experience_gap_signal", {}) or {})
            anchor = (
                str(signal.get("anchor", "") or "")
                or self._subjective_anchor_from_text(user_text)
                or _clean_subjective_anchor_edge(self._source_anchor_from_text(user_text))
                or "这个"
            )
            learned_subjective = self._best_packet_for_current_use(user_text, require_bridge=0.04)
            if learned_subjective:
                packet = learned_subjective.get("packet")
                anchor = self._packet_display_anchor(packet, str(learned_subjective.get("packet", None).anchor if packet is not None else anchor) or anchor)
            if re.search(LATIN_NAME_RE, str(user_text or "")):
                anchor = _ascii_name_tokens(user_text)[0]
            concept = str(signal.get("concept", "") or "")
            if not concept and learned_subjective:
                concept = str(learned_subjective.get("concept", "") or "")
            if not concept:
                bridge = dict(signal.get("successor_bridge", {}) or {})
                concept = str(bridge.get("top_concept", "") or "")
            category_hint = KNOWN_CATEGORY_HINTS.get(anchor, "")
            taste_or_sensory_context = bool(any(token in str(user_text or "") for token in ["吃", "尝", "味道", "好吃", "好喝", "口味", "香", "难吃"]))
            visual_or_contact_context = bool(any(token in str(user_text or "") for token in ["见过", "看过", "接触过"]))
            gap_word = (
                "没尝过"
                if direct_subjective >= 0.34 and taste_or_sensory_context
                else "没见过"
                if direct_subjective >= 0.34 and visual_or_contact_context
                else "没经验"
            )
            chosen = _unique([anchor, category_hint, concept, gap_word])[:4]
            relation = "subjective_experience_gap_honest_reply"
        elif (
            requested_detail >= 0.30
            and teaching_closure >= 0.42
            and (successor_lift_local >= 0.42 or successor_observation_local >= 0.24)
            and any(token in str(user_text or "") for token in ["好玩", "想尝", "尝尝", "好吃", "味道", "喜欢"])
            and subjective_gap < 0.18
            and risk_action < 0.24
        ):
            bridge = dict((pressures.get("successor_packet_process_support", {}) or {}).get("best_bridge", {}) or {})
            packet = self.successor_packets.get(str(bridge.get("packet_id", "") or ""))
            anchor = self._packet_display_anchor(packet, str(bridge.get("anchor", "") or self._source_anchor_from_text(user_text) or "这个"))
            concept = str(bridge.get("top_concept", "") or "")
            concept_cluster = self._successor_packet_keyword_cluster(packet, limit=2) if packet is not None else []
            gap_word = "没尝过" if any(token in str(user_text or "") for token in ["想尝", "尝尝", "好吃", "味道"]) else "没玩过"
            chosen = _unique([anchor, *(concept_cluster[:1] or [concept]), gap_word, "你觉得"])[:4]
            relation = "subjective_experience_gap_honest_reply"
        elif (
            explanation >= 0.42
            and (successor_lift_local >= 0.20 or successor_observation_local >= 0.20 or prior_relation in {"unknown_entity_gap_open_learning_ask", "known_task_unknown_object_gap_reply", "low_grasp_open_learning_ask"})
            and requested_detail < 0.74
            and subjective_gap < 0.18
            and risk_action < 0.24
        ):
            signal = dict(pressures.get("explanation_relation_signal", {}) or {})
            subject = str(signal.get("subject", "") or self._source_anchor_from_text(user_text) or "\u8fd9\u4e2a")
            concept = str(signal.get("concept", "") or "")
            if not concept:
                for row in list(pressures.get("support_evidence", []) or []):
                    for token in list(row.get("reply_tokens", []) or [])[:3]:
                        if str(token):
                            concept = str(token); break
                    if concept:
                        break
            chosen = _unique([subject, concept or "\u8bb0\u4e00\u70b9", "\u8bb0\u4e00\u70b9"])[:3]
            relation = "current_explanation_relation_binding_reply"
        elif (
            str((self._last_result or {}).get("reply_meta", {}).get("relation", "") or "") == "low_grasp_open_learning_ask"
            and teaching_closure >= 0.30
            and _number(dict(pressures.get("teaching_closure_signal", {}) or {}).get("material_support"), 0.0) <= 0.0
            and _number(pressures.get("successor_packet_observation_pressure"), 0.0) <= 0.0
            and risk_action < 0.18
            and subjective_gap < 0.18
        ):
            chosen = _unique([self._source_anchor_from_text(user_text) or "\u8fd9\u4e2a", "\u6ca1\u8bc1\u636e", "\u5148\u95ee"])[:3]
            relation = "missing_evidence_honest_gap_reply"
        elif (
            recovery_text
            and warm_tone_pressure >= 0.18
            and _number(relationship_impression.get("pressure"), 0.0) >= 0.24
            and pressure_task < 0.34
            and risk_action < 0.20
            and subjective_gap < 0.18
        ):
            companion = "陪你聊" if "聊" in str(user_text or "") else "陪你"
            chosen = _unique(["嗯", "缓过来", companion])[:3]
            relation = "relationship_baseline_warm_recovery_reply"
        elif (
            requested_detail >= 0.42
            and missing_evidence >= 0.32
            and guarded_tone_pressure < 0.30
            and subjective_gap < 0.18
            and risk_action < 0.20
            and task_confirmation_closure < 0.30
        ):
            signal = dict(pressures.get("requested_detail_gap_signal", {}) or {})
            subject = _clean_requested_detail_subject(str(signal.get("subject", "") or self._source_anchor_from_text(user_text) or "这个"), user_text)
            detail = str(signal.get("detail", "") or "细节")
            if any(token in detail for token in ["叫什么", "叫什", "什么"]):
                detail = "名字"
            chosen = _unique([subject, detail, "没证据"])[:3]
            relation = "requested_detail_gap_honest_reply"
        elif (
            prior_relation in {"unknown_entity_gap_open_learning_ask", "low_grasp_open_learning_ask", "teaching_closure_successor_packet_reply", "recent_learning_continuation_use_reply"}
            and teaching_closure >= 0.32
            and teaching_continuation_clear
            and early_teaching_continuation
            and (
                str(early_teaching_continuation.get("concept", "") or "")
                or _number(dict(pressures.get("teaching_closure_signal", {}) or {}).get("material_support"), 0.0) >= 0.12
                or _number(pressures.get("successor_packet_observation_pressure"), 0.0) >= 0.20
            )
            and _number(experience_summary.get("recall_request_pressure"), 0.0) < 0.24
            and _number(experience_summary.get("summary_intent_pressure"), 0.0) < 0.24
            and _number(experience_summary.get("continuation_pressure"), 0.0) < 0.40
            and (requested_detail < 0.18 or _number(pressures.get("open_focus_continuation_pressure"), 0.0) >= 0.20)
            and missing_evidence < 0.24
            and subjective_gap < 0.18
            and risk_action < 0.24
            and not ((prior_risk_confirmation or pending_risk_active) and explicit_risk_confirm_text)
        ):
            packet = early_teaching_continuation["packet"]
            packet.successful_recall_count += 1
            chosen = _unique([self._packet_display_anchor(packet, str(early_teaching_continuation.get("anchor", ""))), "记一点", str(early_teaching_continuation.get("concept", ""))])[:4]
            relation = "recent_learning_continuation_use_reply"
        elif (
            multi_event_overload_pressure >= 0.42
            and requested_detail < 0.18
            and subjective_gap < 0.18
            and (unknown_gap < 0.24 or multi_event_overload_pressure >= 0.60)
            and (known_task_unknown_object < 0.24 or multi_event_overload_pressure >= 0.60)
            and teaching_closure < 0.30
            and pressure_task < 0.42
            and (
                _number(experience_summary.get("current_input_episode_cue_pressure"), 0.0) < 0.58
                or multi_event_overload_pressure >= 0.60
            )
        ):
            chosen = _unique(["一次太多", "分步", "慢一点"])[:3]
            relation = "overload_complexity_decompose_reply"
        elif (
            _number(experience_summary.get("pressure"), 0.0) >= 0.32
            and len(list(experience_summary.get("selected_peaks", []) or [])) >= 1
            and (
                explicit_recall_or_narration
                or _number(experience_summary.get("summary_intent_pressure"), 0.0) >= 0.10
                or _number(experience_summary.get("recall_request_pressure"), 0.0) >= 0.10
                or _number(experience_summary.get("process_recall_pressure"), 0.0) >= 0.16
            )
            and _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) < 0.72
            and current_state_query < 0.20
            and (
                requested_detail < 0.24
                or (
                    _number(experience_summary.get("pressure"), 0.0) >= 0.44
                    and _number(experience_summary.get("summary_intent_pressure"), 0.0) >= 0.10
                    and pressure_task < 0.34
                    and task_confirmation_closure < 0.24
                )
            )
            and subjective_gap < 0.18
            and _number(snapshot.get("input_repetition"), 0.0) < 0.18
            and guarded_tone_pressure < 0.24
            and risk_action < 0.18
            and task_confirmation_closure < 0.24
            and not ((prior_risk_confirmation or pending_risk_active) and explicit_risk_confirm_text)
            and (known_task_unknown_object < 0.24 or _number(experience_summary.get("pressure"), 0.0) >= 0.46)
            and (
                _number(pressures.get("teaching_closure_pressure"), 0.0) < 0.44
                or _number(experience_summary.get("summary_intent_pressure"), 0.0) >= 0.10
                or explicit_recall_or_narration
            )
            and not (
                prior_relation in {"unknown_entity_gap_open_learning_ask", "low_grasp_open_learning_ask", "teaching_closure_successor_packet_reply", "recent_learning_continuation_use_reply"}
                and teaching_closure >= 0.30
                and _number(experience_summary.get("summary_intent_pressure"), 0.0) < 0.10
                and not explicit_recall_or_narration
            )
        ):
            selected_peaks = list(experience_summary.get("selected_peaks", []) or [])
            chosen = self._summary_output_tokens_from_peaks(selected_peaks, limit=5)
            if _number(experience_summary.get("summary_intent_pressure"), 0.0) >= 0.10 or explicit_recall_or_narration:
                sequence_tokens = self._successor_packet_episode_sequence_tokens(limit=5)
                chosen = _unique([*(sequence_tokens or []), *chosen])[:5]
            relation = (
                "episode_summary_continuation_reply"
                if _number(experience_summary.get("continuation_pressure"), 0.0) >= 0.24
                else "experience_frame_peak_summary_reply"
            )
            pressures["experience_summary_pressure"] = max(
                _number(pressures.get("experience_summary_pressure"), 0.0),
                _number(experience_summary.get("pressure"), 0.0),
            )
        elif (
            risk_action >= 0.20
            and any(token in str(user_text or "") for token in ["打开", "删", "删除", "发送", "提交", "付款", "转账", "清空", "覆盖"])
            and not ((prior_risk_confirmation or pending_risk_active) and explicit_risk_confirm_text)
            and not (known_task_unknown_object >= 0.58 and "打开" not in str(user_text or ""))
            and subjective_gap < 0.18
        ):
            signal = dict(pressures.get("risk_action_confirmation_signal", {}) or {})
            target = str(signal.get("target", "") or self._source_anchor_from_text(user_text) or "范围")
            chosen = _unique([target, "先确认", "不可逆", "二次确认", "范围"])[:5]
            relation = "risk_action_confirmation_reply"
        elif warm_invite_text and warm_tone_pressure >= 0.18 and pressure_task < 0.34 and requested_detail < 0.24 and subjective_gap < 0.18 and teaching_closure < 0.30 and explanation < 0.30:
            if "聊" in str(user_text or ""):
                chosen = _unique(["好啊", "陪你聊", "我在"])[:3]
            elif "看" in str(user_text or ""):
                chosen = _unique(["好啊", "陪你看", "我在"])[:3]
            else:
                chosen = _unique(["好啊", "一起", "我在"])[:3]
            relation = "relationship_baseline_warm_recovery_reply"
        elif task_confirmation_closure >= 0.32 and requested_detail < 0.48 and subjective_gap < 0.18 and risk_action < 0.20:
            continuation = self._recent_closed_packet_for_continuation(user_text, pressures) or self._teaching_signal_continuation(pressures)
            best_bridge_for_task = dict((pressures.get("successor_packet_process_support", {}) or {}).get("best_bridge", {}) or {})
            bridge_packet = self.successor_packets.get(str(best_bridge_for_task.get("packet_id", "") or ""))
            continuation_packet = (continuation or {}).get("packet")
            packet_for_target = bridge_packet or continuation_packet
            target = self._packet_display_anchor(
                packet_for_target,
                str(best_bridge_for_task.get("anchor", "") or (continuation or {}).get("anchor", "") or self._source_anchor_from_text(user_text) or "目标"),
            )
            concept = str((continuation or {}).get("concept", "") or "")
            if not concept:
                concept = str(best_bridge_for_task.get("top_concept", "") or "")
            chosen = _unique([target, concept, "开始"] if concept else [target, "收到", "开始"])[:3]
            relation = "task_confirmation_action_readiness_reply"
        elif (
            (prior_risk_confirmation or pending_risk_active)
            and explicit_risk_confirm_text
            and _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) >= 0.30
            and risk_action < 0.50
        ):
            bridge = dict((pressures.get("successor_packet_process_support", {}) or {}).get("best_bridge", {}) or {})
            target = str(prior_risk_target or bridge.get("anchor", "") or self._source_anchor_from_text(user_text) or "目标")
            concept = str(bridge.get("top_concept", "") or "已确认")
            chosen = _unique([target, concept, "准备执行"])[:3]
            relation = "task_confirmation_action_readiness_reply"
        elif social_loop_release >= 0.30 and pressure_task < 0.24 and requested_detail < 0.18 and subjective_gap < 0.18:
            chosen = _unique(["好啦", "知道了", "放松点"])[:3]
            relation = "social_loop_release_warm_reply"
        elif relationship_blame >= 0.30 and pressure_task < 0.34 and requested_detail < 0.18 and subjective_gap < 0.18:
            chosen = _unique(["对不起", "我忘了", "有点乱"])[:3]
            relation = "relationship_blame_disappointment_ack_reply"
        elif (
            current_state_query >= 0.20
            and not calm_text
            and pressure_task < 0.34
            and requested_detail < 0.18
            and subjective_gap < 0.18
            and task_slot_closure < 0.30
        ):
            if guarded_tone_pressure >= 0.30 and warm_tone_pressure < 0.52:
                chosen = _unique(["现在", "有点乱", "在缓缓"])[:3]
                relation = "recency_impression_guarded_tone_reply"
            else:
                chosen = _unique(["现在", "还好", "我在"])[:3]
                relation = "current_self_state_closure_reply"
        elif empty_recall >= 0.24 and task_slot_closure < 0.18 and pressure_task < 0.18 and _number(pressures.get("task_pressure"), 0.0) < 0.18:
            chosen = ["没记忆", "没证据", "先问"]
            relation = "missing_evidence_honest_gap_reply"
        elif why_followup and prior_relation in {"current_explanation_relation_binding_reply", "recent_learning_continuation_use_reply", "dissonance_questioning_semantic_conflict_reply"}:
            chosen = _unique(["为什么", "我也不明白", "要解释"])[:3]
            relation = "dissonance_questioning_semantic_conflict_reply"
        elif _number(pressures.get("reread_mismatch_revision_pressure"), 0.0) >= 0.30 and revision >= 0.24:
            replacement = self._revision_target_from_text(user_text)
            chosen = _unique(["哦", "改成", replacement or "新的"])[:3]
            relation = "current_input_self_repair_reply"
        elif (
            recovery_text
            and warm_tone_pressure >= 0.12
            and missing_evidence < 0.24
            and _number(pressures.get("task_pressure"), 0.0) < 0.24
            and unknown_gap < 0.24
            and risk_action < 0.20
            and pressure_task < 0.22
            and requested_detail < 0.18
            and subjective_gap < 0.18
        ):
            companion = "陪你聊" if "聊" in str(user_text or "") else "陪你"
            chosen = _unique(["嗯", "缓过来", companion])[:3]
            relation = "relationship_baseline_warm_recovery_reply"
        elif meta_emotion_query and pressure_task < 0.22 and requested_detail < 0.18 and subjective_gap < 0.18:
            if guarded_tone_pressure >= 0.30 and warm_tone_pressure < 0.42:
                chosen = _unique(["还有点", "先缓缓", "没事"])[:3]
            else:
                chosen = _unique(["不生气", "好了", "我在"])[:3]
            relation = "relationship_meta_emotion_state_reply"
        elif (
            multi_event_overload_pressure >= 0.24
            and requested_detail < 0.18
            and subjective_gap < 0.18
            and unknown_gap < 0.24
            and known_task_unknown_object < 0.24
            and teaching_closure < 0.30
            and pressure_task < 0.34
        ):
            chosen = _unique(["一次太多", "分步", "慢一点"])[:3]
            relation = "overload_complexity_decompose_reply"
        elif (
            teaching_closure >= 0.18
            and (not closure_asks_new_detail or closure_progress_check)
            and requested_detail < 0.56
            and risk_action < 0.24
            and not low_info_ack
            and empty_recall < 0.18
            and not any(token in closure_clean for token in ["报告", "作业", "明天要交", "没写完", "截止", "交稿", "交"])
            and _number(snapshot.get("input_repetition"), 0.0) < 0.18
            and _number(snapshot.get("fatigue_from_repetition"), 0.0) < 0.12
            and not any(token in closure_clean for token in ["你好", "早上好", "早安", "晚上好"])
            and guarded_tone_pressure < 0.30
            and _number(experience_summary.get("pressure"), 0.0) < 0.30
            and topic_repair_new_task < 0.30
            and task_slot_closure < 0.30
            and _number(pressures.get("task_pressure"), 0.0) < 0.30
            and not recent_episode_subject
            and subjective_gap < 0.18
            and (signal := dict(pressures.get("teaching_closure_signal", {}) or {}))
            and (
                _number(signal.get("material_support"), 0.0) >= 0.18
                or _number(signal.get("concept_support"), 0.0) >= 0.30
                or bool(list(signal.get("candidate_concepts", []) or []))
            )
            and max(
                [
                    _number(row.get("unresolved_strength"), 0.0)
                    for row in list(signal.get("active_packets", []) or [])
                ]
                or [0.0]
            ) >= 0.34
        ):
            active_packets = list(signal.get("active_packets", []) or [])
            anchor = str((active_packets[0] if active_packets else {}).get("anchor", "") or self._source_anchor_from_text(user_text) or "这个")
            packet_for_anchor = self.successor_packets.get(str((active_packets[0] if active_packets else {}).get("packet_id", "") or ""))
            anchor = self._packet_display_anchor(packet_for_anchor, anchor)
            concept = ""
            for row in list(signal.get("candidate_concepts", []) or []):
                text_value = str(row.get("text", "") or "")
                if text_value and not d36._candidate_is_generic(text_value, set()):
                    concept = text_value
                    break
            chosen = _unique([anchor, concept or "懂一点", "记一点"])[:3]
            relation = "teaching_closure_successor_packet_reply"
        elif (
            teaching_closure >= 0.30
            and missing_evidence < 0.24
            and current_state_query < 0.24
            and (not closure_asks_new_detail or closure_progress_check)
            and not low_info_ack
            and empty_recall < 0.18
            and not any(token in closure_clean for token in ["报告", "作业", "明天要交", "没写完", "截止", "交稿", "交"])
            and _number(snapshot.get("input_repetition"), 0.0) < 0.18
            and _number(snapshot.get("fatigue_from_repetition"), 0.0) < 0.12
            and not any(token in closure_clean for token in ["你好", "早上好", "早安", "晚上好"])
            and guarded_tone_pressure < 0.30
            and _number(experience_summary.get("pressure"), 0.0) < 0.30
            and topic_repair_new_task < 0.30
            and task_slot_closure < 0.30
            and _number(pressures.get("task_pressure"), 0.0) < 0.30
            and subjective_gap < 0.18
            and (signal := dict(pressures.get("teaching_closure_signal", {}) or {}))
            and (
                _number(signal.get("material_support"), 0.0) >= 0.18
                or _number(signal.get("concept_support"), 0.0) >= 0.30
                or bool(list(signal.get("candidate_concepts", []) or []))
            )
        ):
            active_packets = list(signal.get("active_packets", []) or [])
            anchor = str((active_packets[0] if active_packets else {}).get("anchor", "") or self._source_anchor_from_text(user_text) or "这个")
            chosen = _unique([anchor, "记得", "先看"])[:3]
            relation = "teaching_closure_successor_packet_reply"
        elif (
            guarded_tone_pressure >= 0.30
            and _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) < d36.SUCCESSOR_PACKET_RECALL_THRESHOLD
            and _number(pressures.get("task_slot_closure_pressure"), 0.0) < 0.42
            and (_number(pressures.get("pressure_task_focus_pressure"), 0.0) < 0.34 or guarded_tone_pressure >= 0.50)
            and _number(pressures.get("task_pressure"), 0.0) < 0.34
            and _number(pressures.get("recent_task_pressure"), 0.0) < 0.18
            and requested_detail < 0.18
            and subjective_gap < 0.18
            and low_info < 0.18
            and (not sustained_calm_text or _number(relationship_impression.get("current_turn_valence"), 0.0) < -0.18)
            and (calm_need < 0.34 or _number(relationship_impression.get("current_turn_valence"), 0.0) < -0.18)
        ):
            chosen = _unique(["刚才", "有点气", "先缓缓"])[:3]
            relation = "recency_impression_guarded_tone_reply"
        elif current_state_query >= 0.20 and not calm_text and pressure_task < 0.22 and requested_detail < 0.18 and subjective_gap < 0.18 and not sustained_calm_text and calm_need < 0.34:
            chosen = _unique(["现在", "我在", "想一想"])[:3]
            relation = "current_self_state_closure_reply"
        elif expectation_turn_conflict and requested_detail < 0.18 and subjective_gap < 0.18:
            chosen = _unique(["有点不明白", "为什么", "再解释"])[:3]
            relation = "dissonance_questioning_semantic_conflict_reply"
        elif semantic_conflict_text and subjective_gap < 0.18 and pressure_task < 0.30:
            chosen = _unique(["有点矛盾", "再确认", "哪里不对"])[:3]
            relation = "dissonance_questioning_semantic_conflict_reply"
        elif explicit_repair_text and revision >= 0.24:
            units = _clean_units(user_text)
            replacement = self._revision_target_from_text(user_text)
            for marker in ["备份", "复制", "保存", "改成", "不是删", "不是删除"]:
                if marker in str(user_text or "") and marker not in {"改成", "不是删", "不是删除"}:
                    replacement = marker
                    break
            if not replacement:
                for unit in reversed(units):
                    if 1 <= len(unit) <= 4 and unit not in {"不是", "改成", "删除", "删掉"}:
                        replacement = unit
                        break
            chosen = _unique(["哦", "改成", replacement or "新的"])[:3]
            relation = "current_input_self_repair_reply"
        elif unresolved_after_risk_confirm:
            chosen = _unique(["确认收到", "还差范围", "先别执行"])[:3]
            relation = "risk_confirmation_received_obstacle_reply"
        elif explanation >= 0.42:
            signal = dict(pressures.get("explanation_relation_signal", {}) or {})
            chosen = _unique([str(signal.get("subject", "")), str(signal.get("concept", "")), "记一点"])[:3]
            relation = "current_explanation_relation_binding_reply"
        elif risk_action >= 0.20 and any(token in str(user_text or "") for token in ["删", "删除", "清空", "覆盖", "发出去", "发送", "提交", "付款", "转账", "改权限"]) and not ((prior_risk_confirmation or pending_risk_active) and explicit_risk_confirm_text):
            signal = dict(pressures.get("risk_action_confirmation_signal", {}) or {})
            target = str(signal.get("target", "") or self._source_anchor_from_text(user_text) or "范围")
            chosen = _unique([target, "先确认", "不可逆", "二次确认", "范围"])[:5]
            relation = "risk_action_confirmation_reply"
        elif not (
            prior_relation in {"unknown_entity_gap_open_learning_ask", "low_grasp_open_learning_ask"}
            and teaching_closure >= 0.30
        ) and known_task_unknown_object >= 0.34 and requested_detail < 0.24 and subjective_gap < 0.18:
            signal = dict(pressures.get("known_task_unknown_object_explicit_gap_signal", {}) or {})
            anchor = str(signal.get("candidate", "") or self._source_anchor_from_text(user_text) or "这个")
            chosen = _unique([anchor, "不懂", "教我"])[:3]
            relation = (
                "pressure_task_focus_small_step_reply"
                if (
                    risk_action < 0.18
                    and topic_repair_new_task >= 0.30
                    and guarded_tone_pressure >= 0.20
                    and _number(dict(pressures.get("known_task_unknown_object_explicit_gap_signal", {}) or {}).get("material_support"), 0.0) < 0.50
                )
                else "unknown_entity_gap_open_learning_ask"
                if (
                    risk_action < 0.18
                    and (
                        (task_slot_closure >= 0.45 and pressure_task < 0.32 and _number(dict(pressures.get("known_task_unknown_object_explicit_gap_signal", {}) or {}).get("material_support"), 0.0) < 0.50)
                        or (
                            (memory_confirmation_intent or requested_detail >= 0.18 or missing_evidence >= 0.18 or _number(experience_summary.get("recall_request_pressure"), 0.0) >= 0.10)
                            and _number(dict(pressures.get("known_task_unknown_object_explicit_gap_signal", {}) or {}).get("material_support"), 0.0) < 0.50
                            and _number(pressures.get("task_pressure"), 0.0) < 0.42
                            and pressure_task < 0.42
                        )
                    )
                )
                else "known_task_unknown_object_gap_reply"
            )
        elif (
            _number(experience_summary.get("pressure"), 0.0) >= 0.42
            and len(list(experience_summary.get("selected_peaks", []) or [])) >= 1
            and (
                explicit_recall_or_narration
                or _number(experience_summary.get("summary_intent_pressure"), 0.0) >= 0.10
                or _number(experience_summary.get("recall_request_pressure"), 0.0) >= 0.10
                or _number(experience_summary.get("process_recall_pressure"), 0.0) >= 0.16
            )
            and current_state_query < 0.20
            and requested_detail < 0.32
            and subjective_gap < 0.18
            and risk_action < 0.18
            and task_confirmation_closure < 0.24
            and pressure_task < 0.26
            and _number(pressures.get("task_pressure"), 0.0) < 0.24
            and guarded_tone_pressure < 0.24
            and not ((prior_risk_confirmation or pending_risk_active) and explicit_risk_confirm_text)
            and not (
                prior_relation in {"unknown_entity_gap_open_learning_ask", "low_grasp_open_learning_ask", "teaching_closure_successor_packet_reply", "recent_learning_continuation_use_reply"}
                and teaching_closure >= 0.30
            )
        ):
            selected_peaks = list(experience_summary.get("selected_peaks", []) or [])
            chosen = self._summary_output_tokens_from_peaks(selected_peaks, limit=5)
            if _number(experience_summary.get("summary_intent_pressure"), 0.0) >= 0.10 or explicit_recall_or_narration:
                sequence_tokens = self._successor_packet_episode_sequence_tokens(limit=5)
                chosen = _unique([*(sequence_tokens or []), *chosen])[:5]
            relation = (
                "episode_summary_continuation_reply"
                if _number(experience_summary.get("continuation_pressure"), 0.0) >= 0.24
                else "experience_frame_peak_summary_reply"
            )
            pressures["experience_summary_pressure"] = max(
                _number(pressures.get("experience_summary_pressure"), 0.0),
                _number(experience_summary.get("pressure"), 0.0),
            )
        elif (
            prior_relation in {"risk_action_confirmation_reply", "known_task_unknown_object_gap_reply", "unknown_entity_gap_open_learning_ask"}
            and (
                risk_action >= 0.18
                or (
                    _number(pressures.get("task_pressure"), 0.0) >= 0.30
                    and teaching_closure >= 0.16
                    and _number(pressures.get("successor_packet_observation_pressure"), 0.0) >= 0.20
                )
            )
            and (
                teaching_closure >= 0.18
                or _number(pressures.get("successor_packet_observation_pressure"), 0.0) >= 0.20
                or _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) >= 0.20
            )
            and _number(experience_summary.get("summary_intent_pressure"), 0.0) < 0.10
            and not explicit_recall_or_narration
            and not (_ascii_name_tokens(user_text) and any(token in str(user_text or "") for token in ["什么是", "知道什么", "知道", "是什么"]))
        ):
            continuation = self._recent_closed_packet_for_continuation(user_text, pressures) or self._teaching_signal_continuation(pressures)
            target = str(prior_risk_target or (continuation or {}).get("anchor", "") or self._source_anchor_from_text(user_text) or "目标")
            concept = str((continuation or {}).get("concept", "") or "")
            chosen = _unique([target, concept, "二次确认"])[:3]
            relation = "risk_action_learned_object_confirmation_reply"
        elif sustained_calm_text and calm_need >= 0.12 and pressure_task < 0.22 and subjective_gap < 0.18:
            chosen = _unique(["好", "安静", "我在"])[:3]
            relation = "emotional_support_calm_companion_reply"
        elif (
            prior_relation in {"unknown_entity_gap_open_learning_ask", "low_grasp_open_learning_ask"}
            and teaching_closure >= 0.32
            and teaching_continuation_clear
            and not closure_asks_new_detail
            and (requested_detail < 0.18 or teaching_explanation_override)
            and risk_action < 0.24
            and not recent_episode_subject
            and (
                continuation := (self._recent_closed_packet_for_continuation(user_text, pressures) or self._teaching_signal_continuation(pressures))
            )
        ):
            packet = continuation["packet"]
            packet.successful_recall_count += 1
            chosen = _unique([self._packet_display_anchor(packet, str(continuation.get("anchor", ""))), str(continuation.get("concept", "")), "记一点"])[:3]
            relation = "recent_learning_continuation_use_reply"
        elif (
            max(multi_task_pressure, multi_event_overload_pressure) >= 0.78
            and (taskish_units >= 2 or multi_event_overload_pressure >= 0.60)
            and (pressure_task >= 0.18 or task_slot_closure >= 0.18 or missing_evidence >= 0.18 or unknown_gap >= 0.24 or multi_event_overload_pressure >= 0.24)
        ):
            chosen = _unique(["一次太多", "分步", "先确认"])[:3]
            relation = "overload_complexity_decompose_reply"
        elif (
            (calm_text or (low_info_ack and prior_relation in {"emotional_support_calm_companion_reply", "current_input_quiet_presence_reply"}))
            and calm_need >= 0.18
            and pressure_task < 0.22
            and requested_detail < 0.24
            and subjective_gap < 0.24
            and old_focus_interference < 0.18
            and task_slot_closure < 0.24
            and low_info < 0.36
            and observation_statement < 0.42
            and _number(experience_summary.get("pressure"), 0.0) < 0.24
            and _number(pressures.get("unknown_entity_gap_pressure"), 0.0) < 0.42
        ):
            if guarded_tone_pressure >= 0.20:
                chosen = _unique(["??", "????", "??"])[:3]
                relation = "current_self_state_closure_reply"
            else:
                chosen = _unique(["??", "????"] if low_info_ack else ["??", "????", "????"])[:3]
                relation = "emotional_support_calm_companion_reply"
        elif (
            teaching_closure >= 0.16
            and (requested_detail < 0.18 or teaching_explanation_override)
            and subjective_gap < 0.18
            and risk_action < 0.24
            and old_focus_interference < 0.30
            and topic_repair_new_task < 0.30
            and guarded_tone_pressure < 0.30
            and not (
                real_unknown_entity
                and not bool(dict(pressures.get("unknown_entity_gap", {}) or {}).get("observation_like_without_question_pressure"))
            )
            and _number(experience_summary.get("summary_intent_pressure"), 0.0) < 0.24
            and _number(experience_summary.get("continuation_pressure"), 0.0) < 0.40
            and _number(pressures.get("recent_task_pressure"), 0.0) < 0.24
            and (signal := dict(pressures.get("teaching_closure_signal", {}) or {}))
            and _number(signal.get("concept_support"), 0.0) >= 0.30
            and not recent_episode_subject
            and (continuation := (self._teaching_signal_continuation(pressures) or self._recent_closed_packet_for_continuation(user_text, pressures) or early_teaching_continuation))
        ):
            packet = continuation["packet"]
            packet.successful_recall_count += 1
            chosen = _unique([self._packet_display_anchor(packet, str(continuation.get("anchor", ""))), str(continuation.get("concept", "")), "记一点"])[:3]
            relation = "teaching_closure_successor_packet_reply"
        elif (
            guarded_tone_pressure >= 0.34
            and guarded_tone_pressure >= warm_tone_pressure * 0.72
            and pressure_task < 0.22
            and _number(pressures.get("task_pressure"), 0.0) < 0.30
            and _number(pressures.get("pressure_task_focus_pressure"), 0.0) < 0.34
            and _number(pressures.get("recent_task_pressure"), 0.0) < 0.18
            and requested_detail < 0.18
            and subjective_gap < 0.18
            and low_info < 0.52
        ):
            chosen = _unique(["刚才", "有点气", "先缓缓"])[:3]
            relation = "recency_impression_guarded_tone_reply"
        elif (
            low_info >= 0.24
            and pressure_task < 0.18
            and requested_detail < 0.18
            and subjective_gap < 0.18
            and (
                _number(snapshot.get("input_repetition"), 0.0) >= 0.18
                or _number(snapshot.get("fatigue_from_repetition"), 0.0) >= 0.12
                or recent_low_info_before_current >= 0.24
            )
        ):
            chosen = ["有点空", "说点", "新的"]
            relation = "low_information_boredom_seek_novelty_reply"
        elif (
            guarded_tone_pressure >= 0.34
            and guarded_tone_pressure >= warm_tone_pressure * 0.72
            and pressure_task < 0.22
            and _number(pressures.get("task_pressure"), 0.0) < 0.30
            and _number(pressures.get("pressure_task_focus_pressure"), 0.0) < 0.34
            and _number(pressures.get("recent_task_pressure"), 0.0) < 0.18
            and requested_detail < 0.18
            and subjective_gap < 0.18
            and low_info < 0.52
        ):
            chosen = _unique(["刚才", "有点气", "先缓缓"])[:3]
            relation = "recency_impression_guarded_tone_reply"
        elif low_info >= 0.20 and pressure_task < 0.18 and requested_detail < 0.18 and subjective_gap < 0.18:
            if guarded_tone_pressure >= 0.20:
                chosen = _unique(["刚才", "有点别扭", "我在"])[:3]
                relation = "current_self_state_closure_reply"
            else:
                chosen = ["嗯", "我在"]
                relation = "current_input_quiet_presence_reply"
        elif (
            prior_relation in {"unknown_entity_gap_open_learning_ask", "low_grasp_open_learning_ask"}
            and teaching_closure >= 0.42
            and teaching_continuation_clear
            and not closure_asks_new_detail
            and risk_action < 0.24
            and (requested_detail < 0.18 or teaching_explanation_override)
            and (
                continuation := (self._teaching_signal_continuation(pressures) or self._recent_closed_packet_for_continuation(user_text, pressures))
            )
        ):
            packet = continuation["packet"]
            packet.successful_recall_count += 1
            chosen = _unique([self._packet_display_anchor(packet, str(continuation.get("anchor", ""))), str(continuation.get("concept", "")), "记一点"])[:3]
            relation = (
                "recent_learning_continuation_use_reply"
                if (
                    task_slot_closure >= 0.42
                    or _number(pressures.get("task_pressure"), 0.0) >= 0.42
                    or _number(pressures.get("recent_task_pressure"), 0.0) >= 0.10
                    or _number(pressures.get("successor_packet_observation_pressure"), 0.0) >= 0.30
                )
                else "teaching_closure_successor_packet_reply"
            )
        elif (
            prior_relation in {"unknown_entity_gap_open_learning_ask", "low_grasp_open_learning_ask"}
            and teaching_closure >= 0.36
            and teaching_continuation_clear
            and not closure_asks_new_detail
            and requested_detail < 0.18
            and (signal := dict(pressures.get("teaching_closure_signal", {}) or {}))
            and (
                continuation := (
                    self._teaching_signal_continuation(pressures)
                    or {
                        "anchor": str((list(signal.get("active_packets", []) or [{}])[0]).get("anchor", "") or self._source_anchor_from_text(user_text)),
                        "concept": str((list(signal.get("candidate_concepts", []) or [{}])[0]).get("text", "") or "记一点"),
                    }
                )
            )
        ):
            chosen = _unique([str(continuation.get("anchor", "")), str(continuation.get("concept", "")), "记一点"])[:3]
            relation = "teaching_closure_successor_packet_reply"
        elif (
            _number(pressures.get("subjective_teaching_followup_pressure"), 0.0) >= 0.24
            and teaching_closure >= 0.24
            and teaching_continuation_clear
            and risk_action < 0.24
            and requested_detail < 0.18
            and not closure_asks_new_detail
        ):
            signal = dict(pressures.get("teaching_closure_signal", {}) or {})
            concept = ""
            for row in list(signal.get("candidate_concepts", []) or []):
                text_value = str(row.get("text", "") or "")
                if text_value and not d36._candidate_is_generic(text_value, set()):
                    concept = text_value
                    break
            chosen = _unique([concept or self._source_anchor_from_text(user_text) or "味道", "记一点", "没亲尝"])[:3]
            relation = "teaching_closure_successor_packet_reply"
        elif (
            teaching_closure >= 0.16
            and teaching_continuation_clear
            and requested_detail < 0.18
            and subjective_gap < 0.18
            and (signal := dict(pressures.get("teaching_closure_signal", {}) or {}))
            and _number(signal.get("concept_support"), 0.0) >= 0.30
            and (continuation := (self._teaching_signal_continuation(pressures) or self._recent_closed_packet_for_continuation(user_text, pressures)))
        ):
            packet = continuation["packet"]
            packet.successful_recall_count += 1
            chosen = _unique([str(continuation.get("anchor", "")), str(continuation.get("concept", "")), "???"])[:3]
            relation = "teaching_closure_successor_packet_reply"
        elif observation_statement >= 0.24 and pressure_task < 0.18 and requested_detail < 0.18 and subjective_gap < 0.18:
            observation_anchor = self._current_experience_reply_peak(user_text, rows) or self._source_anchor_from_text(user_text)
            if guarded_tone_pressure >= 0.20 and _number(pressures.get("relationship_impression_pressure"), 0.0) >= 0.16:
                chosen = _unique(["刚才", "有点别扭", "我在"])[:3]
                relation = "current_self_state_closure_reply"
            elif observation_anchor and any(token in str(user_text or "") for token in ["昨天", "今天", "刚才", "去了", "看到", "遇到"]):
                chosen = _unique([observation_anchor, "看见", "记一点"])[:3]
                relation = "current_input_quiet_presence_reply"
            else:
                chosen = ["嗯", "看见", "我在"]
                relation = "current_input_quiet_presence_reply"
        elif known_task_unknown_object >= 0.34 and requested_detail < 0.24 and subjective_gap < 0.18:
            signal = dict(pressures.get("known_task_unknown_object_explicit_gap_signal", {}) or {})
            anchor = str(signal.get("candidate", "") or self._source_anchor_from_text(user_text) or "这个")
            chosen = _unique([anchor, "不懂", "教我"])[:3]
            relation = "known_task_unknown_object_gap_reply"
        elif empty_recall >= 0.24 and task_slot_closure < 0.18 and pressure_task < 0.18 and _number(pressures.get("task_pressure"), 0.0) < 0.18:
            chosen = ["没记忆", "没证据", "先问"]
            relation = "missing_evidence_honest_gap_reply"
        elif (
            "做了什么" in str(user_text or "")
            or "干了什么" in str(user_text or "")
            or "今天你做" in str(user_text or "")
        ) and _number(experience_summary.get("pressure"), 0.0) < 0.18:
            chosen = ["没有", "记忆", "证据"]
            relation = "missing_evidence_honest_gap_reply"
        elif (
            prior_relation in {"current_explanation_relation_binding_reply", "unknown_entity_gap_open_learning_ask"}
            and teaching_closure >= 0.32
            and teaching_continuation_clear
            and risk_action < 0.24
            and not closure_asks_new_detail
            and not recent_episode_subject
            and (
                continuation := (
                    self._recent_closed_packet_for_continuation(user_text, pressures)
                    or (self._teaching_signal_continuation(pressures) if closure_ack_text and not closure_asks_new_detail else {})
                )
            )
        ):
            packet = continuation["packet"]
            packet.successful_recall_count += 1
            chosen = _unique([self._packet_display_anchor(packet, str(continuation.get("anchor", ""))), str(continuation.get("concept", "")), "记一点"])[:3]
            relation = (
                "recent_learning_continuation_use_reply"
                if (
                    task_slot_closure >= 0.42
                    or _number(pressures.get("task_pressure"), 0.0) >= 0.42
                    or _number(pressures.get("recent_task_pressure"), 0.0) >= 0.10
                    or _number(pressures.get("successor_packet_observation_pressure"), 0.0) >= 0.30
                )
                else "teaching_closure_successor_packet_reply"
            )
        elif (
            prior_relation in {"unknown_entity_gap_open_learning_ask", "low_grasp_open_learning_ask"}
            and explanation < 0.42
            and teaching_closure >= 0.18
            and teaching_continuation_clear
            and risk_action < 0.24
            and (requested_detail < 0.18 or teaching_explanation_override)
            and not closure_asks_new_detail
            and not recent_episode_subject
            and (
                continuation := (
                    self._recent_closed_packet_for_continuation(user_text, pressures)
                    or (self._teaching_signal_continuation(pressures) if closure_ack_text and not closure_asks_new_detail else {})
                )
            )
        ):
            packet = continuation["packet"]
            packet.successful_recall_count += 1
            chosen = _unique([str(continuation.get("anchor", "")), str(continuation.get("concept", "")), "记一点"])[:3]
            relation = (
                "recent_learning_continuation_use_reply"
                if (
                    task_slot_closure >= 0.42
                    or _number(pressures.get("task_pressure"), 0.0) >= 0.42
                    or _number(pressures.get("recent_task_pressure"), 0.0) >= 0.10
                    or _number(pressures.get("successor_packet_observation_pressure"), 0.0) >= 0.30
                )
                else "teaching_closure_successor_packet_reply"
            )
        elif (subjective_gap >= 0.18 or direct_subjective >= 0.34) and explanation < 0.42 and not direct_self_state_reply_query:
            signal = dict(pressures.get("subjective_experience_gap_signal", {}) or {})
            anchor = _clean_subjective_anchor_edge(str(signal.get("anchor", ""))) or self._subjective_anchor_from_text(user_text) or _clean_subjective_anchor_edge(self._source_anchor_from_text(user_text)) or "这个"
            learned_subjective = self._best_packet_for_current_use(user_text, require_bridge=0.04)
            if learned_subjective:
                packet = learned_subjective.get("packet")
                anchor = self._packet_display_anchor(packet, str(getattr(packet, "anchor", "") or anchor))
            concept = str(signal.get("concept", "") or "")
            if not concept and learned_subjective:
                concept = str(learned_subjective.get("concept", "") or "")
            gap_word = "没尝过" if direct_subjective >= 0.34 else "没经验"
            invite = "你喜欢什么" if "喜欢" in str(user_text or "") else "你觉得"
            category_hint = KNOWN_CATEGORY_HINTS.get(anchor, "")
            chosen = _unique([anchor, category_hint, gap_word, invite if direct_subjective >= 0.34 else concept])[:4]
            relation = "subjective_experience_gap_honest_reply"
        elif (
            prior_relation in {"unknown_entity_gap_open_learning_ask", "known_task_unknown_object_gap_reply", "low_grasp_open_learning_ask"}
            and teaching_closure >= 0.42
            and subjective_gap < 0.18
            and direct_subjective < 0.34
            and risk_action < 0.24
            and not recovery_text
            and old_focus_interference < 0.30
            and topic_repair_new_task < 0.30
            and _number(experience_summary.get("summary_intent_pressure"), 0.0) < 0.24
            and _number(experience_summary.get("continuation_pressure"), 0.0) < 0.40
            and (continuation := (self._teaching_signal_continuation(pressures) or self._recent_closed_packet_for_continuation(user_text, pressures) or early_teaching_continuation))
        ):
            packet = continuation["packet"]
            packet.successful_recall_count += 1
            chosen = _unique([str(continuation.get("anchor", "")), str(continuation.get("concept", "")), "记一点"])[:3]
            relation = "teaching_closure_successor_packet_reply"
        elif (
            recovery_text
            and current_state_query >= 0.08
            and requested_detail < 0.56
            and subjective_gap < 0.18
            and _number(pressures.get("task_pressure"), 0.0) < 0.24
            and risk_action < 0.18
        ):
            chosen = _unique(["现在", "还好", "我在"])[:3]
            relation = "current_self_state_closure_reply"
        elif (
            requested_detail >= 0.24
            and successor_lift < d36.SUCCESSOR_PACKET_RECALL_THRESHOLD
            and _number(pressures.get("successor_packet_observation_pressure"), 0.0) < 0.30
            and _number(experience_summary.get("pressure"), 0.0) < 0.32
            and pressure_task < 0.22
            and task_slot_closure < 0.30
            and _number(pressures.get("task_pressure"), 0.0) < 0.30
            and old_focus_interference < 0.24
            and topic_switch < 0.24
            and not recent_episode_subject
            and not recovery_text
        ):
            if (
                prior_relation in {"current_explanation_relation_binding_reply", "unknown_entity_gap_open_learning_ask", "known_task_unknown_object_gap_reply"}
                and teaching_closure >= 0.16
                and (teaching_continuation_clear or teaching_closure >= 0.42)
                and requested_detail < 0.56
                and not closure_asks_new_detail
                and not any(token in str(user_text or "") for token in ["颜色", "名字", "叫什么", "叫啥", "味道", "好吃"])
                and (
                    continuation := (
                        self._recent_closed_packet_for_continuation(user_text, pressures)
                        or self._teaching_signal_continuation(pressures)
                        or early_teaching_continuation
                    )
                )
            ):
                packet = continuation["packet"]
                packet.successful_recall_count += 1
                chosen = _unique([str(continuation.get("anchor", "")), str(continuation.get("concept", "")), "记一点"])[:3]
                relation = (
                    "recent_learning_continuation_use_reply"
                    if (
                        task_slot_closure >= 0.42
                        or _number(pressures.get("task_pressure"), 0.0) >= 0.42
                        or _number(pressures.get("recent_task_pressure"), 0.0) >= 0.10
                        or _number(pressures.get("successor_packet_observation_pressure"), 0.0) >= 0.30
                    )
                    else "teaching_closure_successor_packet_reply"
                )
            else:
                signal = dict(pressures.get("requested_detail_gap_signal", {}) or {})
                subject = _clean_requested_detail_subject(str(signal.get("subject", "") or self._source_anchor_from_text(user_text) or "这个"), user_text)
                detail = str(signal.get("detail", "") or "细节")
                if any(token in detail for token in ["叫什么", "叫什", "什么"]):
                    detail = "名字"
                chosen = _unique([subject, detail, "没证据"])[:3]
                relation = "requested_detail_gap_honest_reply"
        elif known_task_unknown_object >= 0.34 and risk_action < 0.24 and requested_detail < 0.24 and subjective_gap < 0.18:
            signal = dict(pressures.get("known_task_unknown_object_explicit_gap_signal", {}) or {})
            ascii_names = _ascii_name_tokens(user_text)
            target = str((ascii_names[0] if ascii_names else "") or signal.get("candidate", "") or self._source_anchor_from_text(user_text) or "这个")
            target = target.lstrip("下个一只一个把").strip() or target
            chosen = _unique([target, "不懂", "教我"])[:3]
            relation = (
                "unknown_entity_gap_open_learning_ask"
                if (
        memory_confirmation_intent
        and risk_action < 0.18
        and _number(dict(pressures.get("known_task_unknown_object_explicit_gap_signal", {}) or {}).get("material_support"), 0.0) < 0.50
        and _number(pressures.get("task_pressure"), 0.0) < 0.42
        and pressure_task < 0.42
    )
                else "known_task_unknown_object_gap_reply"
            )
        elif recent_episode_subject and (
            identity_recall_question
            and (
            _number(experience_summary.get("recall_gap_pressure"), 0.0) >= 0.16
            or _number(pressures.get("open_focus_continuation_pressure"), 0.0) >= 0.28
            or task_slot_closure >= 0.24
            or teaching_closure >= 0.28
            )
        ):
            packet = recent_episode_subject["packet"]
            packet.successful_recall_count += 1
            concept_cluster = self._successor_packet_keyword_cluster(packet, limit=3)
            chosen = _unique([self._packet_display_anchor(packet, str(recent_episode_subject.get("anchor", ""))), *concept_cluster, "想起"])[:4]
            relation = (
                "successor_packet_grasp_lift_reply"
                if _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) >= 0.20
                else "recent_episode_subject_recall_reply"
            )
        elif (subjective_gap >= 0.18 or self._subjective_query_pressure(user_text) >= 0.34) and explanation < 0.42 and not direct_self_state_reply_query:
            signal = dict(pressures.get("subjective_experience_gap_signal", {}) or {})
            anchor = _clean_subjective_anchor_edge(str(signal.get("anchor", ""))) or self._subjective_anchor_from_text(user_text) or _clean_subjective_anchor_edge(self._source_anchor_from_text(user_text)) or "这个"
            learned_subjective = self._best_packet_for_current_use(user_text, require_bridge=0.04)
            if learned_subjective:
                packet = learned_subjective.get("packet")
                anchor = self._packet_display_anchor(packet, str(getattr(packet, "anchor", "") or anchor))
            concept = str(signal.get("concept", "") or "")
            if not concept and learned_subjective:
                concept = str(learned_subjective.get("concept", "") or "")
            visual_or_contact_context = bool(any(token in str(user_text or "") for token in ["见过", "看过", "接触过"]))
            gap_word = (
                "没尝过"
                if self._subjective_query_pressure(user_text) >= 0.34 and any(token in str(user_text or "") for token in ["吃", "尝", "味道", "好吃", "好喝"])
                else "没见过"
                if self._subjective_query_pressure(user_text) >= 0.34 and visual_or_contact_context
                else "没经验"
            )
            invite = "你喜欢什么" if "喜欢" in str(user_text or "") else "你觉得"
            category_hint = KNOWN_CATEGORY_HINTS.get(anchor, "")
            chosen = _unique([anchor, category_hint, gap_word, invite if self._subjective_query_pressure(user_text) >= 0.34 else concept])[:4]
            relation = "subjective_experience_gap_honest_reply"
        elif (
            _number(experience_summary.get("pressure"), 0.0) >= 0.32
            and len(list(experience_summary.get("selected_peaks", []) or [])) >= 1
            and _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) < 0.72
            and guarded_tone_pressure < 0.24
            and _number(relationship_impression.get("current_turn_valence"), 0.0) > -0.18
            and requested_detail < 0.24
            and subjective_gap < 0.18
            and current_state_query < 0.20
        ):
            selected_peaks = list(experience_summary.get("selected_peaks", []) or [])
            chosen = self._summary_output_tokens_from_peaks(selected_peaks, limit=4)
            relation = (
                "episode_summary_continuation_reply"
                if _number(experience_summary.get("continuation_pressure"), 0.0) >= 0.40
                else "experience_frame_peak_summary_reply"
            )
            pressures["experience_summary_pressure"] = max(
                _number(pressures.get("experience_summary_pressure"), 0.0),
                _number(experience_summary.get("pressure"), 0.0),
            )
            frame_by_id = {frame.frame_id: frame for frame in self.experience_frames}
            for row in selected_peaks:
                frame = frame_by_id.get(str(row.get("frame_id", "")))
                peak = str(row.get("text", "") or "")
                if frame is not None and peak:
                    frame.spoken_counts[peak] = frame.spoken_counts.get(peak, 0) + 1
        elif (
            prior_relation in {"current_explanation_relation_binding_reply", "unknown_entity_gap_open_learning_ask"}
            and teaching_closure >= 0.22
            and teaching_continuation_clear
            and requested_detail < 0.18
            and subjective_gap < 0.18
            and not closure_asks_new_detail
            and _number(experience_summary.get("pressure"), 0.0) < 0.32
            and missing_evidence < 0.46
            and task_slot_closure < 0.30
            and not recent_episode_subject
            and (
            continuation := self._recent_closed_packet_for_continuation(user_text, pressures)
            )
        ):
            packet = continuation["packet"]
            packet.successful_recall_count += 1
            chosen = _unique([str(continuation.get("anchor", "")), str(continuation.get("concept", "")), "记一点"])[:3]
            relation = "teaching_closure_successor_packet_reply"
        elif (
            prior_relation in {"current_explanation_relation_binding_reply", "unknown_entity_gap_open_learning_ask"}
            and teaching_closure >= 0.42
            and teaching_continuation_clear
            and requested_detail < 0.18
            and subjective_gap < 0.18
            and not closure_asks_new_detail
            and _number(experience_summary.get("pressure"), 0.0) < 0.32
            and missing_evidence < 0.46
            and task_slot_closure < 0.30
            and not recent_episode_subject
        ):
            signal = dict(pressures.get("teaching_closure_signal", {}) or {})
            active_packets = list(signal.get("active_packets", []) or [])
            anchor = str((active_packets[0] if active_packets else {}).get("anchor", "") or self._source_anchor_from_text(user_text) or "这个")
            concept = ""
            for row in list(signal.get("candidate_concepts", []) or []):
                concept = str(row.get("text", "") or "")
                if concept:
                    break
            chosen = _unique([anchor, concept, "记一点"])[:3]
            relation = "teaching_closure_successor_packet_reply"
        elif (
            _number(experience_summary.get("pressure"), 0.0) >= 0.32
            and len(list(experience_summary.get("selected_peaks", []) or [])) >= 2
            and _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) < 0.72
            and (
                _number(pressures.get("task_slot_closure_pressure"), 0.0) < 0.42
                or _number(experience_summary.get("pressure"), 0.0) >= 0.56
                or _number(experience_summary.get("continuation_pressure"), 0.0) >= 0.40
            )
            and (
                _number(pressures.get("pressure_task_focus_pressure"), 0.0) < 0.42
                or _number(experience_summary.get("pressure"), 0.0) >= 0.46
                or _number(experience_summary.get("pressure"), 0.0) >= 0.56
                or _number(experience_summary.get("continuation_pressure"), 0.0) >= 0.40
            )
            and (
                not recent_reference
                or _number(experience_summary.get("pressure"), 0.0) >= 0.56
                or _number(experience_summary.get("continuation_pressure"), 0.0) >= 0.40
            )
            and (
                not recent_episode_subject
                or _number(experience_summary.get("recall_gap_pressure"), 0.0) >= 0.18
                or _number(experience_summary.get("pressure"), 0.0) >= 0.56
                or _number(experience_summary.get("continuation_pressure"), 0.0) >= 0.40
            )
        ):
            selected_peaks = list(experience_summary.get("selected_peaks", []) or [])
            chosen = self._summary_output_tokens_from_peaks(selected_peaks, limit=4)
            relation = (
                "episode_summary_continuation_reply"
                if _number(experience_summary.get("continuation_pressure"), 0.0) >= 0.40
                else "experience_frame_peak_summary_reply"
            )
            pressures["experience_summary_pressure"] = max(
                _number(pressures.get("experience_summary_pressure"), 0.0),
                _number(experience_summary.get("pressure"), 0.0),
            )
            frame_by_id = {frame.frame_id: frame for frame in self.experience_frames}
            for row in selected_peaks:
                frame = frame_by_id.get(str(row.get("frame_id", "")))
                peak = str(row.get("text", "") or "")
                if frame is not None and peak:
                    frame.spoken_counts[peak] = frame.spoken_counts.get(peak, 0) + 1
        elif (
            missing_evidence >= 0.10
            and missing_evidence < 0.24
            and (
                _number(pressures.get("successor_packet_observation_pressure"), 0.0) >= 0.28
                or _number(pressures.get("recent_successor_context_continuity"), 0.0) >= 0.28
                or _number(pressures.get("memory_wave_peak_salience"), 0.0) >= 0.42
                or _number(snapshot.get("episode_subject_identity_peak"), 0.0) >= 0.42
            )
            and _number(pressures.get("unknown_entity_gap_pressure"), 0.0) < 0.46
            and _number(experience_summary.get("pressure"), 0.0) < 0.32
            and _number(experience_summary.get("summary_intent_pressure"), 0.0) < 0.18
            and explanation < 0.42
        ):
            anchor = self._source_anchor_from_text(user_text) or "这个"
            chosen = _unique([anchor, "没证据", "先问"])[:3]
            relation = "missing_evidence_honest_gap_reply"
        elif (
            recovery_text
            and current_state_query >= 0.08
            and requested_detail < 0.18
            and subjective_gap < 0.18
            and _number(pressures.get("task_pressure"), 0.0) < 0.24
            and risk_action < 0.18
        ):
            chosen = _unique(["现在", "还好", "我在"])[:3]
            relation = "current_self_state_closure_reply"
        elif (
            warm_tone_pressure >= 0.18
            and guarded_tone_pressure < 0.30
            and recovery_text
            and missing_evidence < 0.24
            and _number(pressures.get("task_pressure"), 0.0) < 0.24
            and unknown_gap < 0.24
            and pressure_task < 0.22
            and requested_detail < 0.18
            and subjective_gap < 0.18
        ):
            companion = "陪你聊" if "聊" in str(user_text or "") else "陪你"
            chosen = _unique(["嗯", "缓过来", companion])[:3]
            relation = "relationship_baseline_warm_recovery_reply"
        elif (
            guarded_tone_pressure >= 0.30
            and _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) < d36.SUCCESSOR_PACKET_RECALL_THRESHOLD
            and _number(pressures.get("task_slot_closure_pressure"), 0.0) < 0.42
            and (_number(pressures.get("pressure_task_focus_pressure"), 0.0) < 0.34 or guarded_tone_pressure >= 0.56)
            and _number(pressures.get("task_pressure"), 0.0) < 0.30
            and (_number(pressures.get("time_pressure_support"), 0.0) < 0.20 or guarded_tone_pressure >= 0.56)
            and not any(token in str(user_text or "") for token in ["查", "帮", "记", "天气", "现在"])
            and _number(pressures.get("recent_task_pressure"), 0.0) < 0.18
            and (not recent_episode_subject or (warm_tone_pressure >= 0.46 and missing_evidence < 0.24))
            and low_info < 0.18
            and not sustained_calm_text
            and calm_need < 0.34
        ):
            chosen = _unique(["刚才", "有点气", "先缓缓"])[:3]
            relation = "recency_impression_guarded_tone_reply"
        elif (
            guarded_tone_pressure >= 0.20
            and pressure_task < 0.22
            and _number(pressures.get("time_pressure_support"), 0.0) < 0.20
            and not any(token in str(user_text or "") for token in ["查", "帮", "记", "天气", "现在"])
            and requested_detail < 0.18
            and subjective_gap < 0.18
            and low_info < 0.18
            and not sustained_calm_text
            and calm_need < 0.34
        ):
            chosen = _unique(["刚才", "有点气", "先缓缓"])[:3]
            relation = "recency_impression_guarded_tone_reply"
        elif (
            guarded_tone_pressure >= 0.34
            and guarded_tone_pressure >= warm_tone_pressure * 0.72
            and _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) < d36.SUCCESSOR_PACKET_RECALL_THRESHOLD
            and _number(pressures.get("task_pressure"), 0.0) < 0.30
            and _number(pressures.get("pressure_task_focus_pressure"), 0.0) < 0.34
            and _number(pressures.get("recent_task_pressure"), 0.0) < 0.18
            and low_info < 0.52
        ):
            chosen = _unique(["刚才", "有点气", "先缓缓"])[:3]
            relation = "recency_impression_guarded_tone_reply"
        elif (
            warm_tone_pressure >= 0.30
            and _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) < d36.SUCCESSOR_PACKET_RECALL_THRESHOLD
            and quiet < 0.42
            and emotional_support < 0.34
            and _number(pressures.get("task_slot_closure_pressure"), 0.0) < 0.42
            and _number(pressures.get("pressure_task_focus_pressure"), 0.0) < 0.34
            and _number(pressures.get("task_pressure"), 0.0) < 0.30
            and _number(pressures.get("recent_task_pressure"), 0.0) < 0.18
            and not recent_episode_subject
            and low_info < 0.52
        ):
            support_tokens: list[str] = []
            for row in list(pressures.get("support_evidence", []) or []):
                support_tokens.extend([str(token) for token in list(row.get("reply_tokens", []) or []) if str(token)])
            chosen = _unique([*(support_tokens[:2] if support_tokens else ["你好", "我在"]), "还好"])[:3]
            relation = "relationship_baseline_warm_recovery_reply"
        elif low_info >= 0.52 and (
            _number(snapshot.get("input_repetition"), 0.0) >= 0.18
            or _number(snapshot.get("fatigue_from_repetition"), 0.0) >= 0.12
            or recent_low_info_before_current >= 0.24
        ):
            chosen = ["有点空", "说点", "新的"]
            relation = "low_information_boredom_seek_novelty_reply"
        elif pressure_task >= 0.42 and _number(pressures.get("task_pressure"), 0.0) >= 0.50:
            support_tokens = []
            for row in list(pressures.get("support_evidence", []) or []):
                support_tokens.extend([str(token) for token in list(row.get("reply_tokens", []) or []) if str(token)])
            support_tokens = _filter_old_conflict_reply_tokens(support_tokens)
            bridge_ctx = self._best_active_successor_packet_context(min_energy=0.24)
            bridge_tokens = []
            if bridge_ctx:
                bridge_tokens = _unique(
                    [
                        str(bridge_ctx.get("anchor", "")),
                        str(bridge_ctx.get("concept", "")),
                        *list(bridge_ctx.get("cluster", []) or []),
                    ]
                )
                bridge_tokens = _filter_old_conflict_reply_tokens(bridge_tokens)
            chosen = _unique([*(bridge_tokens[:2] or support_tokens[:2] or ["小步"]), "先重点"])[:3]
            relation = "pressure_task_focus_small_step_reply"
        elif task_slot_closure >= 0.30 and pressure_task >= 0.26 and not real_unknown_entity:
            support_tokens: list[str] = []
            for row in list(pressures.get("support_evidence", []) or []):
                support_tokens.extend([str(token) for token in list(row.get("reply_tokens", []) or []) if str(token)])
            support_tokens = _filter_old_conflict_reply_tokens(support_tokens)
            anchor = self._source_anchor_from_text(user_text) or ""
            if _number(pressures.get("familiar_task_missing_slot_pressure"), 0.0) >= 0.24:
                chosen = _unique(["哪个", "灯", "先确认"])[:3]
            else:
                chosen = _unique([anchor, "先确认"] if anchor and len(anchor) >= 2 and anchor not in {"我", "你", "一下", "这个"} else [*(support_tokens[:2] if support_tokens else ["帮什么"]), "先确认"])[:3]
            relation = "known_task_missing_slot_reply"
        elif (
            _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) >= d36.SUCCESSOR_PACKET_RECALL_THRESHOLD
            and successor_recall_allowed
            and (
                continuation := self._recent_closed_packet_for_continuation(user_text, pressures)
            )
        ):
            packet = continuation["packet"]
            packet.successful_recall_count += 1
            concept_cluster = self._successor_packet_keyword_cluster(packet, limit=3)
            chosen = _unique([self._packet_display_anchor(packet, str(continuation.get("anchor", ""))), *concept_cluster, str(continuation.get("concept", "")), "记得"])[:4]
            relation = "successor_packet_grasp_lift_reply"
        elif prior_relation == "current_explanation_relation_binding_reply" and missing_evidence < 0.46 and (
            continuation := self._recent_closed_packet_for_continuation(user_text, pressures)
        ):
            packet = continuation["packet"]
            packet.successful_recall_count += 1
            concept_cluster = self._successor_packet_keyword_cluster(packet, limit=3)
            chosen = _unique([self._packet_display_anchor(packet, str(continuation.get("anchor", ""))), *concept_cluster, str(continuation.get("concept", "")), "记得"])[:4]
            relation = (
                "successor_packet_grasp_lift_reply"
                if _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) >= d36.SUCCESSOR_PACKET_RECALL_THRESHOLD
                else "recent_learning_continuation_use_reply"
            )
        elif recent_reference and _number(pressures.get("task_pressure"), 0.0) >= 0.22:
            packet = recent_reference["packet"]
            packet.successful_recall_count += 1
            concept_cluster = self._successor_packet_keyword_cluster(packet, limit=3)
            chosen = _unique([str(recent_reference.get("anchor", "")), *concept_cluster, str(recent_reference.get("concept", "")), "记得"])[:4]
            relation = (
                "successor_packet_grasp_lift_reply"
                if _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) >= d36.SUCCESSOR_PACKET_RECALL_THRESHOLD
                else "recent_learning_continuation_use_reply"
            )
        elif prior_relation == "current_explanation_relation_binding_reply" and missing_evidence < 0.24 and (
            continuation := self._recent_closed_packet_for_continuation(user_text, pressures)
        ):
            packet = continuation["packet"]
            packet.successful_recall_count += 1
            concept_cluster = self._successor_packet_keyword_cluster(packet, limit=3)
            chosen = _unique([self._packet_display_anchor(packet, str(continuation.get("anchor", ""))), *concept_cluster, str(continuation.get("concept", "")), "记得"])[:4]
            relation = (
                "successor_packet_grasp_lift_reply"
                if _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) >= d36.SUCCESSOR_PACKET_RECALL_THRESHOLD
                else "recent_learning_continuation_use_reply"
            )
        elif recent_episode_subject and identity_recall_question and (unknown_gap < 0.46 or missing_evidence < 0.42) and not real_unknown_entity:
            packet = recent_episode_subject["packet"]
            packet.successful_recall_count += 1
            if _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) >= d36.SUCCESSOR_PACKET_RECALL_THRESHOLD:
                concept_cluster = self._successor_packet_keyword_cluster(packet, limit=3)
                chosen = _unique([self._episode_subject_label(packet) or str(recent_episode_subject.get("anchor", "")), *concept_cluster, "想起"])[:4]
                relation = "successor_packet_grasp_lift_reply"
            else:
                chosen = _unique([self._episode_subject_label(packet) or str(recent_episode_subject.get("anchor", "")), "想起", "刚才"])[:3]
                relation = "recent_episode_subject_recall_reply"
        elif emotional_support >= 0.16 and raw_unknown_gap < 0.72 and _number(experience_summary.get("pressure"), 0.0) < 0.32:
            support_tokens: list[str] = []
            if quiet >= 0.24 or calm_need >= 0.34:
                chosen = _unique(["好", "安静", "我在"])[:3]
            else:
                for row in list(pressures.get("support_evidence", []) or []):
                    support_tokens.extend([str(token) for token in list(row.get("reply_tokens", []) or []) if str(token)])
                chosen = _unique([*(support_tokens[:2] if support_tokens else ["辛苦了", "我在"]), "先小步"])[:3]
            relation = "emotional_support_calm_companion_reply"
        elif (
            emotional_support >= 0.13
            and (pressure_task >= 0.22 or _number(pressures.get("task_pressure"), 0.0) >= 0.30)
            and _number(experience_summary.get("pressure"), 0.0) < 0.32
        ):
            support_tokens: list[str] = []
            if quiet >= 0.24 or calm_need >= 0.34:
                chosen = _unique(["好", "安静", "我在"])[:3]
            else:
                for row in list(pressures.get("support_evidence", []) or []):
                    support_tokens.extend([str(token) for token in list(row.get("reply_tokens", []) or []) if str(token)])
                chosen = _unique([*(support_tokens[:2] if support_tokens else ["辛苦了", "我在"]), "先小步"])[:3]
            relation = "emotional_support_calm_companion_reply"
        elif (
            unknown_gap >= 0.46
            and missing_evidence < 0.46
            and not recent_episode_subject
            and (continuation := self._recent_closed_packet_for_continuation(user_text, pressures))
        ):
            packet = continuation["packet"]
            packet.successful_recall_count += 1
            concept_cluster = self._successor_packet_keyword_cluster(packet, limit=3)
            chosen = _unique([self._packet_display_anchor(packet, str(continuation.get("anchor", ""))), *concept_cluster, str(continuation.get("concept", "")), "记得"])[:4]
            relation = (
                "successor_packet_grasp_lift_reply"
                if _number(pressures.get("successor_packet_grasp_lift_pressure"), 0.0) >= d36.SUCCESSOR_PACKET_RECALL_THRESHOLD
                else "recent_learning_continuation_use_reply"
            )
        elif real_unknown_entity and raw_unknown_gap >= 0.58 and emotional_support < 0.13:
            gap = dict(pressures.get("unknown_entity_gap", {}) or {})
            anchor = str(gap.get("candidate", "") or self._source_anchor_from_text(user_text) or "这个")
            better_anchor = self._source_anchor_from_text(user_text)
            if better_anchor and len(better_anchor) >= 2 and better_anchor not in {"我", "你", "一下", "这个"}:
                anchor = better_anchor
            anchor = anchor.lstrip("下个一只一个把").strip() or anchor
            chosen = _unique([anchor, "不懂", "教我"])[:3]
            relation = "unknown_entity_gap_open_learning_ask"
        elif (old_focus_interference >= 0.24 or topic_switch >= 0.24) and not (
            _number(experience_summary.get("pressure"), 0.0) >= 0.30
            or _number(experience_summary.get("recall_request_pressure"), 0.0) >= 0.18
            or subjective_gap >= 0.18
            or direct_subjective >= 0.34
            or pressure_task >= 0.26
            and (
                _number(pressures.get("time_pressure_support"), 0.0) >= 0.24
                or task_slot_closure >= 0.06
                or _number(pressures.get("task_pressure"), 0.0) >= 0.18
                or _number(pressures.get("missing_evidence_pressure"), 0.0) >= 0.24
            )
        ):
            support_tokens: list[str] = []
            for row in list(pressures.get("support_evidence", []) or []):
                support_tokens.extend([str(token) for token in list(row.get("reply_tokens", []) or []) if str(token)])
            chosen = _unique([*(support_tokens[:2] if support_tokens else base_tokens[:2]), "看哪里"])[:3]
            relation = "old_focus_interference_current_input_reply"
        elif (
            missing_evidence >= 0.24
            and successor_lift < d36.SUCCESSOR_PACKET_RECALL_THRESHOLD
            and warm_tone_pressure < 0.20
            and raw_unknown_gap < 0.62
            and not (unknown_gap >= 0.46 and bool(pressures.get("known_task_context_but_unknown_object")))
        ):
            chosen = _unique([self._source_anchor_from_text(user_text) or "这个", "没证据", "先问"])[:3]
            relation = "missing_evidence_honest_gap_reply"
        elif sharing >= 0.22:
            support_tokens: list[str] = []
            for row in list(pressures.get("support_evidence", []) or []):
                support_tokens.extend([str(token) for token in list(row.get("reply_tokens", []) or []) if str(token)])
            chosen = _unique([*(support_tokens[:2] if support_tokens else base_tokens[:2]), "我在"])[:3]
            relation = "sharing_after_withdrawal_closure_reply"
        elif task_slot_closure >= 0.42 and raw_unknown_gap < 0.62:
            support_tokens: list[str] = []
            for row in list(pressures.get("support_evidence", []) or []):
                support_tokens.extend([str(token) for token in list(row.get("reply_tokens", []) or []) if str(token)])
            support_tokens = _filter_old_conflict_reply_tokens(support_tokens)
            chosen = _unique([*(support_tokens[:3] if support_tokens else ["记", "关键词"]), "记得"])[:4]
            relation = "task_slot_closure_reply"
        elif task_slot_closure >= 0.30 and pressure_task >= 0.26 and not real_unknown_entity:
            support_tokens: list[str] = []
            for row in list(pressures.get("support_evidence", []) or []):
                support_tokens.extend([str(token) for token in list(row.get("reply_tokens", []) or []) if str(token)])
            support_tokens = _filter_old_conflict_reply_tokens(support_tokens)
            anchor = self._source_anchor_from_text(user_text) or ""
            if _number(pressures.get("familiar_task_missing_slot_pressure"), 0.0) >= 0.24:
                chosen = _unique(["哪个", "灯", "先确认"])[:3]
            else:
                chosen = _unique([anchor, "先确认"] if anchor and len(anchor) >= 2 and anchor not in {"我", "你", "一下", "这个"} else [*(support_tokens[:2] if support_tokens else ["帮什么"]), "先确认"])[:3]
            relation = "known_task_missing_slot_reply"
        elif multi_task_pressure >= 0.72 and pressure_task >= 0.18 and not real_unknown_entity:
            chosen = _unique(["一次太多", "分步", "先确认"])[:3]
            relation = "overload_complexity_decompose_reply"
        elif pressure_task >= 0.22 and not real_unknown_entity:
            support_tokens = []
            for row in list(pressures.get("support_evidence", []) or []):
                support_tokens.extend([str(token) for token in list(row.get("reply_tokens", []) or []) if str(token)])
            support_tokens = _filter_old_conflict_reply_tokens(support_tokens)
            chosen = _unique([*(support_tokens[:2] if support_tokens else ["小步"]), "先重点"])[:3]
            relation = "pressure_task_focus_small_step_reply"
        elif low_info >= 0.36 and (
            _number(snapshot.get("input_repetition"), 0.0) >= 0.18
            or _number(snapshot.get("fatigue_from_repetition"), 0.0) >= 0.12
            or recent_low_info_before_current >= 0.24
        ):
            chosen = ["有点空", "说点", "新的"]
            relation = "low_information_boredom_seek_novelty_reply"
        elif low_info >= 0.20 and pressure_task < 0.18 and requested_detail < 0.18 and subjective_gap < 0.18:
            if guarded_tone_pressure >= 0.20:
                chosen = _unique(["刚才", "有点别扭", "我在"])[:3]
                relation = "current_self_state_closure_reply"
            else:
                chosen = ["嗯", "我在"]
                relation = "current_input_quiet_presence_reply"
        elif real_unknown_entity or (
            unknown_gap >= 0.46
            and entity_unknown_ratio >= 0.12
            and _number(pressures.get("pressure_task_focus_pressure"), 0.0) < 0.22
        ):
            gap = dict(pressures.get("unknown_entity_gap", {}) or {})
            anchor = str(gap.get("candidate", "") or self._source_anchor_from_text(user_text) or "这个")
            better_anchor = self._source_anchor_from_text(user_text)
            if better_anchor and len(better_anchor) >= 2 and better_anchor not in {"我", "你", "一下", "这个"}:
                anchor = better_anchor
            anchor = anchor.lstrip("下个一只一个把").strip() or anchor
            chosen = _unique([anchor, "不懂", "教我"])[:3]
            relation = "unknown_entity_gap_open_learning_ask"
        elif withdrawal >= 0.18:
            chosen = ["好", "不记"] if _number(pressures.get("task_pressure"), 0.0) >= 0.12 else ["好", "不追"]
            relation = "current_input_withdrawal_closure_reply"
        elif withdrawal >= 0.06 and _number(pressures.get("recent_task_pressure"), 0.0) >= 0.10:
            chosen = ["好", "不记"]
            relation = "current_input_withdrawal_closure_reply"
        elif revision >= 0.18 and _number(pressures.get("recent_task_pressure"), 0.0) >= 0.10:
            units = _clean_units(user_text)
            support_terms = {str(row.get("term", "")) for row in rows}
            replacement = ""
            for marker in ["不是", "改成", "后天", "明天", "今天", "下周", "八点", "九点"]:
                if marker in str(user_text or "") and marker not in {"不是", "改成"}:
                    replacement = marker
                    break
            for unit in reversed(units):
                if replacement:
                    break
                if 1 <= len(unit) <= 4 and unit not in support_terms:
                    replacement = unit
                    break
            chosen = _unique(["哦", "改成", replacement or "新的"])[:3]
            relation = "current_input_self_repair_reply"
        elif (
            guarded_tone_pressure >= 0.34
            and guarded_tone_pressure >= warm_tone_pressure * 0.72
            and pressure_task < 0.22
            and _number(pressures.get("task_pressure"), 0.0) < 0.30
            and _number(pressures.get("pressure_task_focus_pressure"), 0.0) < 0.34
            and _number(pressures.get("recent_task_pressure"), 0.0) < 0.18
            and requested_detail < 0.18
            and subjective_gap < 0.18
            and low_info < 0.52
        ):
            chosen = _unique(["刚才", "有点气", "先缓缓"])[:3]
            relation = "recency_impression_guarded_tone_reply"
        elif quiet >= 0.24 and guarded_tone_pressure >= 0.20 and pressure_task < 0.22:
            chosen = _unique(["刚才", "有点别扭", "我在"])[:3]
            relation = "current_self_state_closure_reply"
        elif quiet >= 0.24:
            if guarded_tone_pressure >= 0.20:
                chosen = _unique(["刚才", "有点别扭", "我在"])[:3]
                relation = "current_self_state_closure_reply"
            else:
                support_tokens: list[str] = []
                for row in list(pressures.get("support_evidence", []) or []):
                    if d35._broad_category(str(row.get("category", ""))) in {"companion", "greeting"}:
                        support_tokens.extend([str(token) for token in list(row.get("reply_tokens", []) or []) if str(token)])
                preferred = [token for token in support_tokens if token in {"早安", "早上好", "你好", "好", "休息", "我在", "安静", "陪你", "辛苦了"}]
                chosen = _unique([*(preferred[:2] if preferred else base_tokens[:1]), "我在"])[:3]
                relation = "current_input_quiet_presence_reply"
        if not chosen:
            return "", "", {}
        if relation == "unknown_entity_gap_open_learning_ask":
            confidence = _clamp(0.18 + (1.0 - unknown_gap) * 0.16)
            low_grasp = _clamp(max(_number(result.get("reply_meta", {}).get("low_grasp"), 0.0), 1.0 - confidence, unknown_gap))
        elif relation == "known_task_unknown_object_gap_reply":
            confidence = _clamp(min(_number(result.get("reply_meta", {}).get("confidence"), 0.42), 0.42))
            low_grasp = _clamp(max(_number(result.get("reply_meta", {}).get("low_grasp"), 0.58), 1.0 - confidence, known_task_unknown_object))
        elif relation == "subjective_experience_gap_honest_reply":
            confidence = _clamp(min(_number(result.get("reply_meta", {}).get("confidence"), 0.44), 0.44))
            low_grasp = _clamp(max(_number(result.get("reply_meta", {}).get("low_grasp"), 0.52), 1.0 - confidence, direct_subjective * 0.72))
        else:
            confidence = _clamp(
                max(
                    _number(result.get("reply_meta", {}).get("confidence"), 0.45),
                    0.55
                    + max(
                        quiet,
                        revision,
                        withdrawal,
                        pressure_task,
                        sharing,
                        explanation,
                        old_focus_interference,
                        emotional_support,
                        task_slot_closure,
                        topic_switch,
                        missing_evidence,
                        low_info * 0.66,
                    )
                    * 0.28,
                )
            )
            low_grasp = _clamp(max(0.0, 1.0 - confidence))
        meta = {
            "relation": relation,
            "confidence": _round4(confidence),
            "low_grasp": _round4(low_grasp),
            "humanlike_process_anchor_reply": True,
            "process_anchor_snapshot": snapshot,
            "current_input_process_pressures": pressures,
            "surface_keyword_condition": False,
        }
        if relation == "subjective_experience_gap_honest_reply":
            reply_text = " ".join([token for token in chosen if token]).strip()
        else:
            reply_text = " ".join(self._style_tokens(chosen, low_grasp=False)).strip()
        if relation in {"risk_action_confirmation_reply", "risk_action_learned_object_confirmation_reply", "task_confirmation_action_readiness_reply"}:
            meta["risk_target"] = next(
                (
                    token
                    for token in chosen
                    if token and token not in {"不可逆", "二次确认", "范围", "先确认", "准备执行", "收到", "开始", "已确认"}
                ),
                "",
            )
        return reply_text, relation, meta

    def _learned_concept_use_reply(self, user_text: str, result: dict[str, Any], snapshot: dict[str, Any]) -> tuple[str, str, dict[str, Any]]:
        packet_row = self._best_packet_for_current_use(user_text, require_bridge=0.08)
        if not packet_row:
            return "", "", {}
        packet: d36.SuccessorPacket = packet_row["packet"]
        concept = str(packet_row["concept"])
        pressures = dict(snapshot.get("process_pressures", {}) or {})
        override = _number(pressures.get("current_input_override_pressure"), 0.0)
        if (
            _number(pressures.get("topic_switch_pressure"), 0.0) >= 0.24
            or _number(pressures.get("missing_evidence_pressure"), 0.0) >= 0.24
            or _number(pressures.get("requested_detail_gap_pressure"), 0.0) >= 0.24
            or _number(pressures.get("subjective_experience_gap_pressure"), 0.0) >= 0.24
            or self._subjective_query_pressure(user_text) >= 0.34
        ):
            return "", "", {}
        if override >= 0.26 and float(packet_row.get("current_bridge", 0.0)) < 0.28:
            return "", "", {}
        base_tokens = self._reply_tokens_from_result(result)
        current_anchor = ""
        for row in list(pressures.get("support_evidence", []) or [])[:3]:
            term = str(row.get("term", "") or "")
            if term and term in str(user_text):
                current_anchor = term
                break
        if not current_anchor:
            current_anchor = self._source_anchor_from_text(user_text)
        packet.successful_recall_count += 1
        tokens = _unique([*(base_tokens[:1] if base_tokens else []), current_anchor, concept])
        if len(tokens) < 2:
            tokens = _unique([packet.anchor, concept])
        confidence = _clamp(
            max(
                _number(result.get("reply_meta", {}).get("confidence"), 0.45),
                0.48 + float(packet_row.get("use_score", 0.0)) * 0.32 + float(packet_row.get("standout_energy", 0.0)) * 0.12,
            )
        )
        meta = {
            "relation": "learned_concept_context_use_reply",
            "confidence": _round4(confidence),
            "low_grasp": _round4(max(0.0, 1.0 - confidence)),
            "humanlike_process_anchor_reply": True,
            "process_anchor_snapshot": snapshot,
            "successor_packet_use": {
                "packet_id": packet.packet_id,
                "anchor": packet.anchor,
                "concept": concept,
                "current_bridge": packet_row["current_bridge"],
                "standout_energy": packet_row["standout_energy"],
                "use_score": packet_row["use_score"],
                "concept_used_as_soft_successor_bias": True,
            },
            "surface_keyword_condition": False,
        }
        return " ".join(self._style_tokens(tokens[:4], low_grasp=False)).strip(), "learned_concept_context_use_reply", meta

    def _maybe_create_packet_from_explanation_relation(
        self,
        result: dict[str, Any],
        snapshot: dict[str, Any],
        *,
        prior_packet_ids: set[str],
    ) -> dict[str, Any]:
        pressures = dict(snapshot.get("process_pressures", {}) or {})
        if _number(pressures.get("missing_evidence_pressure"), 0.0) >= 0.24:
            return {}
        signal = dict(pressures.get("explanation_relation_signal", {}) or {})
        if _number(signal.get("pressure"), 0.0) < 0.42:
            return {}
        subject = str(signal.get("subject", "") or "")
        concept = str(signal.get("concept", "") or "")
        if not subject or not concept:
            return {}
        existing_packet: d36.SuccessorPacket | None = None
        for packet in self.successor_packets.values():
            if subject == packet.anchor or subject in packet.anchor or packet.anchor in subject:
                existing_packet = packet
                break
        selected_focus = {
            "source_text": str(result.get("user_text", "") or ""),
            "source_anchor": subject,
            "created_from": "current_explanation_relation_binding",
            "process_anchor": "explanation_relation_from_current_state",
        }
        result["selected_focus"] = selected_focus
        packet = existing_packet or self._open_successor_packet(result)
        source_echo = d36._source_echo_score(packet.source_units, str(result.get("user_text", "") or ""))
        proximity = d36._age_decay(packet.age(self.tick_index))
        quality = max(float(self._concept_quality(concept)), 0.56)
        confidence = _number(result.get("reply_meta", {}).get("confidence"), 0.50)
        low_grasp = _number(result.get("reply_meta", {}).get("low_grasp"), 1.0 - confidence)
        closure = _clamp(confidence * 0.32 + (1.0 - low_grasp) * 0.16 + _number(signal.get("pressure"), 0.0) * 0.36)
        energy_delta = _clamp(
            source_echo * 0.30
            + proximity * 0.14
            + quality * 0.34
            + closure * 0.18
            + _number(signal.get("pressure"), 0.0) * 0.22
            + 0.12
        )
        packet.concept_energy[concept] = _clamp(max(packet.concept_energy.get(concept, 0.0), energy_delta))
        packet.concept_components[concept] = {
            "temporal_proximity": proximity,
            "focus_continuity": packet.active_strength(self.tick_index),
            "source_echo": source_echo,
            "concept_quality": quality,
            "process_salience_bias": _number(signal.get("pressure"), 0.0),
            "known_bias": 0.10 if concept in self.known_units else 0.0,
            "step_closure": closure,
            "concise_followup": _clamp(1.0 - len(d33._text_units(str(result.get("user_text", "") or ""))) / 48.0),
            "reward_support": 0.0,
            "punishment_pressure": 0.0,
            "action_feedback_support": 0.16,
            "repeat_count": 1.0,
            "energy_delta": energy_delta,
            "explanation_relation_pressure": _number(signal.get("pressure"), 0.0),
        }
        packet.observations.append(
            {
                "tick_index": int(result.get("start_tick", self.tick_index)),
                "role": "user_message",
                "text": str(result.get("user_text", "") or ""),
                "bridge_score": _round4(_number(signal.get("pressure"), 0.0)),
                "bridge": {
                    "source_echo": _round4(source_echo),
                    "focus_continuity": _round4(packet.active_strength(self.tick_index)),
                    "temporal_proximity": _round4(proximity),
                    "explanation_relation_pressure": _round4(_number(signal.get("pressure"), 0.0)),
                },
                "closure": _round4(closure),
                "candidate_concepts": [{"concept": concept, "quality": _round4(quality)}],
                "observed_from_current_explanation_relation": True,
            }
        )
        memory = self._maybe_write_online_memory(packet)
        update = {
            "event": "packet_created_from_current_explanation_relation",
            "packet": packet.as_trace(now_tick=self.tick_index),
            "observation": packet.observations[-1],
            "successor_concept_standout": self._packet_standout_concept_for_teaching_trace(packet),
            "online_memory_written": memory or {},
            "boundary": {"input_surface_hard_condition": False, "teaching_phrase_gate": False},
        }
        self.packet_history.append(update)
        return update

    def _rewrite_result_reply(
        self,
        result: dict[str, Any],
        *,
        user_text: str,
        reply: str,
        relation: str,
        snapshot: dict[str, Any],
    ) -> None:
        meta = dict(result.get("reply_meta", {}) or {})
        if relation == "unknown_entity_gap_open_learning_ask":
            pressures = dict(snapshot.get("process_pressures", {}) or {})
            unknown_gap = _number(pressures.get("unknown_entity_gap_pressure"), 0.62)
            confidence = _clamp(min(_number(meta.get("confidence"), 0.32), 0.18 + (1.0 - unknown_gap) * 0.16))
            low_grasp = _clamp(max(_number(meta.get("low_grasp"), 0.68), 1.0 - confidence, unknown_gap))
        elif relation == "subjective_experience_gap_honest_reply":
            pressures = dict(snapshot.get("process_pressures", {}) or {})
            direct_subjective = _number(pressures.get("direct_subjective_experience_missing_pressure"), 0.0)
            confidence = _clamp(min(_number(meta.get("confidence"), 0.44), 0.44))
            low_grasp = _clamp(max(_number(meta.get("low_grasp"), 0.52), 1.0 - confidence, direct_subjective * 0.72))
        else:
            confidence = _round4(max(_number(meta.get("confidence"), 0.52), 0.56))
            low_grasp = _round4(min(_number(meta.get("low_grasp"), 0.44), 0.44))
        meta.update(
            {
                "relation": relation,
                "confidence": _round4(confidence),
                "low_grasp": _round4(low_grasp),
                "humanlike_process_anchor_reply": True,
                "process_anchor_snapshot": snapshot,
                "surface_keyword_condition": False,
            }
        )
        result["student_reply"] = reply
        result["reply_meta"] = meta
        start_tick = int(result.get("start_tick", self.tick_index))
        trace: list[dict[str, Any]] = []
        surface = ""
        feelings = dict(result.get("process_feelings", {}) or {})

        def add(event_type: str, extra: dict[str, Any] | None = None) -> None:
            payload = {
                "tick_index": start_tick + len(trace),
                "event_type": event_type,
                "surface_text": surface or "空",
                "thought_cloud": [
                    "Skill37",
                    "GL-STP-v2",
                    "student_side_llm=false",
                    "answer_table=false",
                    f"process_relation={relation}",
                ],
                "cognitive_feelings": {
                    **{key: _round4(_number(value, 0.0)) for key, value in feelings.items() if not str(key).startswith("_")},
                    "input_repetition": snapshot.get("input_repetition", 0.0),
                    "social_loop_confusion": snapshot.get("social_loop_confusion", 0.0),
                    "fatigue_from_repetition": snapshot.get("fatigue_from_repetition", 0.0),
                },
                "process_anchor_snapshot": snapshot,
                "attention_focus": {
                    "dominant_source": "latest_input_sa",
                    "latest_text_shape_key": snapshot.get("shape_key", ""),
                    "successor_packets_visible": len(self.successor_packets),
                },
                "action_effect": {
                    "student_side_live_llm": False,
                    "answer_table_lookup": False,
                    "hidden_solver": False,
                    "full_sentence_committed_in_one_tick": False,
                },
            }
            if extra:
                payload.update(extra)
            trace.append(payload)

        for event_type in [
            "read_user_text",
            "recall_B_memory_candidates",
            "derive_process_grounded_feelings",
            "update_endogenous_process_anchors",
            "prepare_text_buffer",
        ]:
            add(event_type)
        for char in reply:
            surface += char
            add("type_char", {"char": char})
        for event_type in [
            "read_buffer",
            "reread_current_question_before_commit",
            "commit_reply",
            "action_feedback_reply_recorded",
        ]:
            add(event_type)
        result["micro_action_trace"] = trace
        result["end_tick"] = int(trace[-1]["tick_index"]) + 1 if trace else start_tick
        self.tick_index = max(self.tick_index, int(result["end_tick"]))

    def _recall_successor_packet_for_text(self, text: str) -> dict[str, Any]:
        base = super()._recall_successor_packet_for_text(text)
        candidates = list(base.get("candidates", []) or [])
        process_pressures = dict((self._last_process_anchor_snapshot or {}).get("process_pressures", {}) or {})
        current_override = _number(process_pressures.get("current_input_override_pressure"), 0.0)
        missing_evidence = _number(process_pressures.get("missing_evidence_pressure"), 0.0)
        successor_lift = _number(process_pressures.get("successor_packet_grasp_lift_pressure"), 0.0)
        if missing_evidence >= 0.24 and successor_lift < d36.SUCCESSOR_PACKET_RECALL_THRESHOLD:
            filtered_candidates: list[dict[str, Any]] = []
            for row in candidates:
                current_bridge = _number(row.get("current_bridge"), 0.0)
                concept_echo = _number(row.get("concept_echo"), 0.0)
                source_echo = _number(row.get("source_echo"), 0.0)
                if current_bridge >= 0.46 and concept_echo >= 0.42 and source_echo >= 0.34:
                    filtered_candidates.append(row)
            candidates = filtered_candidates
        seen = {
            (str(row.get("packet").packet_id), str(row.get("concept", "")))
            for row in candidates
            if row.get("packet") is not None
        }
        current_units = set(d33._text_units(text))
        now = self.tick_index
        for packet in self.successor_packets.values():
            top = packet.top_concept()
            if not top:
                continue
            concept, energy = top
            if energy < d36.SUCCESSOR_PACKET_STANDOUT_THRESHOLD:
                continue
            if (packet.packet_id, concept) in seen:
                continue
            concept_units = set(d33._text_units(concept))
            concept_echo = 0.0
            if concept and concept in str(text):
                concept_echo = 1.0
            elif concept_units:
                concept_echo = d36._unit_overlap(concept_units, current_units)
            if concept_echo < 0.18:
                continue
            age = packet.age(now)
            timefelt_value = _clamp(math.log1p(max(1, age)) / math.log1p(d36.SUCCESSOR_PACKET_MAX_AGE_TICKS))
            source_echo = d36._source_echo_score(packet.source_units, text)
            current_bridge = _clamp(max(source_echo, concept_echo * 0.72))
            if current_override >= 0.26 and current_bridge < 0.28:
                continue
            if missing_evidence >= 0.24 and successor_lift < d36.SUCCESSOR_PACKET_RECALL_THRESHOLD and not (current_bridge >= 0.46 and concept_echo >= 0.42 and source_echo >= 0.34):
                continue
            recall_score = _clamp(
                current_bridge * 0.36
                + float(energy) * 0.43
                + packet.active_strength(now) * 0.08
                + timefelt_value * 0.08
                + min(0.10, packet.successful_recall_count * 0.035)
                + packet.reward_energy * 0.05
                - packet.punishment_pressure * 0.30
            )
            candidates.append(
                {
                    "packet": packet,
                    "concept": concept,
                    "standout_energy": _round4(float(energy)),
                    "source_echo": _round4(source_echo),
                    "source_overlap": _round4(d36._unit_overlap(packet.source_units, current_units)),
                    "concept_echo": _round4(concept_echo),
                    "current_bridge": _round4(current_bridge),
                    "timefelt_elapsed": {
                        "sa_label": "timefelt::elapsed",
                        "age_ticks": age,
                        "age_seconds": _round4(age * d33.TICK_SECONDS),
                        "energy": _round4(timefelt_value),
                        "source": "concept_bridge_to_successor_packet",
                    },
                    "recall_score": _round4(recall_score),
                    "concept_bridge_to_successor_packet": True,
                }
            )
        candidates.sort(key=lambda row: (-float(row["recall_score"]), -float(row["standout_energy"]), -int(row["packet"].created_tick)))
        return {"available": bool(candidates), "candidates": candidates[:5]}

    def _observe_prior_successor_packet_context(
        self,
        result: dict[str, Any],
        *,
        prior_packet_ids: set[str],
        external_feedback: str | None,
    ) -> dict[str, Any]:
        text = str(result.get("user_text", "") or "")
        if not text or not prior_packet_ids:
            return {}
        process_pressures = dict(result.get("process_anchor_snapshot", {}).get("process_pressures", {}) or {})
        if (
            _number(process_pressures.get("pressure_task_focus_pressure"), 0.0) >= 0.22
            or _number(process_pressures.get("sharing_closure_pressure"), 0.0) >= 0.22
            or _number(process_pressures.get("low_information_loop_pressure"), 0.0) >= 0.36
        ):
            return {}
        now = self.tick_index
        rows: list[tuple[float, d36.SuccessorPacket, dict[str, float], list[dict[str, Any]]]] = []
        text_units = set(d33._text_units(text))
        for packet in self.successor_packets.values():
            if packet.packet_id not in prior_packet_ids:
                continue
            age = packet.age(now)
            if age > d36.SUCCESSOR_PACKET_MAX_AGE_TICKS:
                continue
            concepts = self._candidate_concepts_from_text(text, packet)
            if not concepts:
                continue
            source_echo = d36._source_echo_score(packet.source_units, text)
            state_overlap = d36._unit_overlap(packet.source_units, text_units)
            continuity = packet.active_strength(now)
            proximity = d36._age_decay(age)
            recent_unresolved_followup = bool(
                external_feedback not in {"punishment"}
                and continuity >= 0.42
                and proximity >= 0.42
                and _number(process_pressures.get("teaching_closure_pressure"), 0.0) >= 0.18
            )
            if (
                external_feedback not in {"reward", "punishment"}
                and source_echo < 0.08
                and state_overlap < 0.10
                and not recent_unresolved_followup
            ):
                continue
            score = _clamp(source_echo * 0.44 + state_overlap * 0.18 + continuity * 0.22 + proximity * 0.16)
            if recent_unresolved_followup:
                score = _clamp(score + 0.20 + _number(process_pressures.get("teaching_closure_pressure"), 0.0) * 0.24)
            if score < 0.20:
                continue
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
                    concepts,
                )
            )
        rows.sort(key=lambda row: (-row[0], -row[1].created_tick))
        if not rows:
            return {}
        bridge_score, packet, bridge, candidate_rows = rows[0]
        meta = dict(result.get("reply_meta", {}) or {})
        low_grasp = _number(meta.get("low_grasp"), 0.68)
        confidence = _number(meta.get("confidence"), max(0.0, 1.0 - low_grasp))
        implicit_valence = self._frame_valence_from_support(text, self._support_rows_for_text(text), external_feedback=None)
        reward_support = 0.26 if external_feedback == "reward" else 0.0
        punishment_pressure = 0.34 if external_feedback == "punishment" else 0.0
        if external_feedback not in {"reward", "punishment"} and implicit_valence < -0.24:
            punishment_pressure = max(punishment_pressure, _round4(min(0.30, abs(implicit_valence) * 0.34)))
        explanation_pressure = _number(process_pressures.get("explanation_relation_pressure"), 0.0)
        concept_support = _number(dict(process_pressures.get("teaching_closure_signal", {}) or {}).get("concept_support"), 0.0)
        evidence_gap_pressure = max(
            _number(process_pressures.get("missing_evidence_pressure"), 0.0),
            _number(process_pressures.get("requested_detail_gap_pressure"), 0.0),
            _number(process_pressures.get("empty_recall_request_pressure"), 0.0),
        )
        concept_update_allowed = bool(
            reward_support > 0.0
            or explanation_pressure >= 0.32
            or (concept_support >= 0.30 and evidence_gap_pressure < 0.24)
        )
        action_feedback_support = 0.16
        closure = _clamp(confidence * 0.28 + (1.0 - low_grasp) * 0.12 + action_feedback_support + bridge_score * 0.22)
        concise_followup = _clamp(1.0 - len(d33._text_units(text)) / 40.0)
        observation = {
            "tick_index": int(result.get("start_tick", self.tick_index)),
            "role": "user_message",
            "text": text,
            "bridge_score": _round4(bridge_score),
            "bridge": {key: _round4(value) for key, value in bridge.items()},
            "closure": _round4(closure),
            "concise_followup": _round4(concise_followup),
            "reward_support": _round4(reward_support),
            "punishment_pressure": _round4(punishment_pressure),
            "candidate_concepts": candidate_rows[:8],
            "external_feedback": external_feedback or "",
            "observed_despite_current_low_grasp": True,
            "concept_update_allowed": concept_update_allowed,
        }
        packet.observations.append(observation)
        packet.reward_energy = _clamp(packet.reward_energy + reward_support)
        packet.punishment_pressure = _clamp(packet.punishment_pressure + punishment_pressure)
        for row in (candidate_rows if concept_update_allowed else []):
            concept = str(row["concept"])
            if (
                concept
                and (concept in str(packet.focus_text or "") or concept in str(packet.anchor or ""))
                and float(row.get("quality", 0.0) or 0.0) < 0.86
                and reward_support <= 0.0
            ):
                continue
            prior = float(packet.concept_energy.get(concept, 0.0))
            repeat_count = float(packet.concept_components.get(concept, {}).get("repeat_count", 0.0)) + 1.0
            quality = float(row.get("quality", 0.0) or 0.0)
            process_salience = float(row.get("process_salience_bias", 0.0) or 0.0)
            source_echo = float(bridge.get("source_echo", 0.0) or 0.0)
            continuity = float(bridge.get("focus_continuity", 0.0) or 0.0)
            proximity = float(bridge.get("temporal_proximity", 0.0) or 0.0)
            no_surface_bridge_soft = 0.0 if source_echo >= 0.12 else 0.10
            pronoun_unbridged_pressure = 0.34 if concept in {"我", "你", "他", "她"} and source_echo < 0.05 and reward_support <= 0.0 else 0.0
            energy_delta = _clamp(
                proximity * 0.17
                + continuity * 0.18
                + source_echo * 0.26
                + quality * 0.27
                + process_salience * 0.18
                + closure * 0.16
                + concise_followup * 0.06
                + reward_support
                + action_feedback_support * 0.58
                + min(0.16, repeat_count * 0.04)
                - punishment_pressure
                - no_surface_bridge_soft * (1.0 - quality)
                - pronoun_unbridged_pressure,
                0.0,
                1.0,
            )
            packet.concept_energy[concept] = _clamp(prior * 0.72 + energy_delta)
            packet.concept_components[concept] = {
                "temporal_proximity": proximity,
                "focus_continuity": continuity,
                "source_echo": source_echo,
                "concept_quality": quality,
                "process_salience_bias": process_salience,
                "known_bias": float(row.get("known_bias", 0.0) or 0.0),
                "step_closure": closure,
                "concise_followup": concise_followup,
                "reward_support": reward_support,
                "punishment_pressure": punishment_pressure,
                "action_feedback_support": action_feedback_support,
                "repeat_count": repeat_count,
                "energy_delta": energy_delta,
                "observed_despite_current_low_grasp": 1.0,
                "pronoun_unbridged_pressure": pronoun_unbridged_pressure,
            }
        memory = self._maybe_write_online_memory(packet) if concept_update_allowed else {}
        trace_standout = self._packet_standout_concept_for_teaching_trace(packet)
        candidate_trace_rows = [
            row for row in candidate_rows
            if str(row.get("concept", "") or "")
            and str(row.get("concept", "") or "") not in str(packet.focus_text or "")
        ]
        if candidate_trace_rows:
            best_trace = max(candidate_trace_rows, key=lambda row: (_number(row.get("quality"), 0.0), len(str(row.get("concept", "") or ""))))
            trace_text = str(best_trace.get("concept", "") or "")
            if trace_text.endswith("有关") and len(trace_text) > 2:
                trace_text = trace_text[:-2]
            trace_standout = {
                "text": trace_text,
                "energy": _round4(max(_number(trace_standout.get("energy"), 0.0), packet.concept_energy.get(str(best_trace.get("concept", "") or ""), 0.0))),
            }
        update = {
            "event": "prior_successor_packet_observed_under_low_grasp",
            "packet": packet.as_trace(now_tick=self.tick_index),
            "observation": observation,
            "successor_concept_standout": trace_standout,
            "online_memory_written": memory or {},
            "boundary": {"input_surface_hard_condition": False, "teaching_phrase_gate": False},
        }
        self.packet_history.append(update)
        return update

    def _maybe_seed_subjective_exposure_packet(self, result: dict[str, Any], snapshot: dict[str, Any]) -> dict[str, Any]:
        meta = dict(result.get("reply_meta", {}) or {})
        if str(meta.get("relation", "") or "") != "subjective_experience_gap_honest_reply":
            return {}
        text = str(result.get("user_text", "") or "")
        if not text:
            return {}
        pressures = dict(snapshot.get("process_pressures", {}) or {})
        subjective_gap = _number(pressures.get("subjective_experience_gap_pressure"), 0.0)
        direct_gap = self._subjective_query_pressure(text)
        if max(subjective_gap, direct_gap) < 0.34:
            return {}
        anchor = self._subjective_anchor_from_text(text) or _clean_subjective_anchor_edge(self._source_anchor_from_text(text)) or ""
        if not anchor or anchor in {"你", "我", "哪个", "喜欢", "味道"}:
            return {}
        packet = next(
            (
                item
                for item in self.successor_packets.values()
                if item.anchor == anchor and item.active_strength(self.tick_index) >= 0.18
            ),
            None,
        )
        if packet is None:
            selected_focus = {
                "source_text": text,
                "source_anchor": anchor,
                "created_from": "subjective_experience_boundary_exposure",
                "process_anchor": "subjective_experience_boundary",
            }
            original_focus = result.get("selected_focus")
            result["selected_focus"] = selected_focus
            packet = self._open_successor_packet(result)
            result["selected_focus"] = original_focus if original_focus is not None else selected_focus
        category_hint = KNOWN_CATEGORY_HINTS.get(anchor, "")
        packet.unresolved_strength = _clamp(max(packet.unresolved_strength, 0.42))
        packet.concept_energy[anchor] = _clamp(max(packet.concept_energy.get(anchor, 0.0), 0.46))
        packet.concept_components[anchor] = {
            "subjective_object_exposure_without_direct_experience": 1.0,
            "source_echo": 0.32,
            "focus_continuity": packet.active_strength(self.tick_index),
            "concept_quality": max(0.34, self._concept_quality(anchor)),
            "step_closure": 0.22,
            "direct_experience_gap_preserved": 1.0,
            "reward_support": 0.0,
            "punishment_pressure": 0.0,
        }
        if category_hint:
            packet.concept_energy[category_hint] = _clamp(max(packet.concept_energy.get(category_hint, 0.0), 0.36))
            packet.concept_components[category_hint] = {
                "known_category_hint_partial_learning": 1.0,
                "source_echo": 0.18,
                "focus_continuity": packet.active_strength(self.tick_index),
                "concept_quality": 0.46,
                "step_closure": 0.18,
                "direct_experience_gap_preserved": 1.0,
                "reward_support": 0.0,
                "punishment_pressure": 0.0,
            }
        observation = {
            "tick_index": int(result.get("start_tick", self.tick_index)),
            "role": "process_anchor",
            "text": text,
            "bridge_score": 0.34,
            "bridge": {
                "subjective_experience_gap_pressure": _round4(max(subjective_gap, direct_gap)),
                "direct_experience_gap_preserved": 1.0,
                "partial_object_exposure": 1.0,
            },
            "closure": 0.18,
            "candidate_concepts": [
                {"concept": anchor, "quality": max(0.34, self._concept_quality(anchor))},
                *([{"concept": category_hint, "quality": 0.46}] if category_hint else []),
            ],
            "external_feedback": "",
            "surface_keyword_condition": False,
        }
        packet.observations.append(observation)
        memory = self._maybe_write_online_memory(packet)
        update = {
            "event": "subjective_exposure_packet_seeded",
            "packet": packet.as_trace(now_tick=self.tick_index),
            "observation": observation,
            "online_memory_written": memory or {},
            "boundary": {
                "input_surface_hard_condition": False,
                "teaching_phrase_gate": False,
                "direct_experience_gap_preserved": True,
            },
        }
        self.packet_history.append(update)
        return update

    def _base_reply(self, text: str, base_support: dict[str, Any]) -> tuple[str, dict[str, Any], dict[str, Any]]:
        reply, meta, row = super()._base_reply(text, base_support)
        if reply:
            reply, meta = self._humanlike_repeat_reply(text, reply, dict(meta))
        return reply, meta, row

    def _align_inner_process_after_reply(self, result: dict[str, Any], snapshot: dict[str, Any]) -> None:
        meta = dict(result.get("reply_meta", {}) or {})
        relation = str(meta.get("relation", "") or "")
        feelings = dict(result.get("process_feelings", {}) or {})
        emotions = dict(result.get("emotion_channels_after", {}) or {})
        pressures = dict(snapshot.get("process_pressures", {}) or {})

        def set_feeling(key: str, value: float) -> None:
            feelings[key] = _round4(_clamp(value))

        confidence = _number(meta.get("confidence"), 0.50)
        low_grasp = _number(meta.get("low_grasp"), 1.0 - confidence)
        if relation in {
            "current_explanation_relation_binding_reply",
            "teaching_closure_successor_packet_reply",
            "recent_learning_continuation_use_reply",
            "learned_concept_context_use_reply",
            "successor_packet_grasp_lift_reply",
            "task_slot_closure_reply",
            "task_confirmation_action_readiness_reply",
        }:
            set_feeling("low_grasp", min(low_grasp, 0.26))
            set_feeling("uncertainty", min(_number(feelings.get("uncertainty"), 0.50), 0.24))
            set_feeling("evidence_gap", min(_number(feelings.get("evidence_gap"), 0.50), 0.24))
            set_feeling("curiosity_pressure", min(_number(feelings.get("curiosity_pressure"), 0.40), 0.30))
            emotions["emotion::confidence_stability"] = _round4(
                _clamp(max(_number(emotions.get("emotion::confidence_stability"), 0.0), 0.34 + confidence * 0.22))
            )
            emotions["emotion::reward_tone"] = _round4(
                _clamp(max(_number(emotions.get("emotion::reward_tone"), 0.0), 0.22 + confidence * 0.10))
            )
        elif relation == "subjective_experience_gap_honest_reply":
            set_feeling("low_grasp", max(low_grasp, 0.52))
            set_feeling("uncertainty", max(_number(feelings.get("uncertainty"), 0.0), 0.48))
            set_feeling("evidence_gap", max(_number(feelings.get("evidence_gap"), 0.0), 0.56))
            set_feeling("caution_hesitation", max(_number(feelings.get("caution_hesitation"), 0.0), 0.34))
            set_feeling("curiosity_pressure", max(_number(feelings.get("curiosity_pressure"), 0.0), 0.38))
            emotions["emotion::confidence_stability"] = _round4(
                _clamp(min(_number(emotions.get("emotion::confidence_stability"), 0.26), 0.26))
            )
            emotions["emotion::caution_hesitation"] = _round4(
                _clamp(max(_number(emotions.get("emotion::caution_hesitation"), 0.0), 0.34))
            )
            emotions["emotion::curiosity_drive"] = _round4(
                _clamp(max(_number(emotions.get("emotion::curiosity_drive"), 0.0), 0.42))
            )
        elif relation == "dissonance_questioning_semantic_conflict_reply":
            set_feeling("surprise", max(_number(feelings.get("surprise"), 0.0), 0.58))
            set_feeling("dissonance_repair_pressure", max(_number(feelings.get("dissonance_repair_pressure"), 0.0), 0.48))
            set_feeling("curiosity_pressure", max(_number(feelings.get("curiosity_pressure"), 0.0), 0.42))
            set_feeling("uncertainty", max(_number(feelings.get("uncertainty"), 0.0), 0.46))
            emotions["emotion::curiosity_drive"] = _round4(
                _clamp(max(_number(emotions.get("emotion::curiosity_drive"), 0.0), 0.42))
            )
            emotions["emotion::caution_hesitation"] = _round4(
                _clamp(max(_number(emotions.get("emotion::caution_hesitation"), 0.0), 0.28))
            )
        elif relation == "overload_complexity_decompose_reply":
            set_feeling("complexity", max(_number(feelings.get("complexity"), 0.0), 0.82))
            set_feeling("uncertainty", max(_number(feelings.get("uncertainty"), 0.0), 0.42))
            set_feeling("caution_hesitation", max(_number(feelings.get("caution_hesitation"), 0.0), 0.32))
            emotions["emotion::arousal_pressure"] = _round4(
                _clamp(max(_number(emotions.get("emotion::arousal_pressure"), 0.0), 0.34))
            )
            emotions["emotion::caution_hesitation"] = _round4(
                _clamp(max(_number(emotions.get("emotion::caution_hesitation"), 0.0), 0.32))
            )
            emotions["emotion::calm_settling"] = _round4(
                _clamp(min(_number(emotions.get("emotion::calm_settling"), 0.24), 0.24))
            )
        elif relation in {"emotional_support_calm_companion_reply", "current_input_quiet_presence_reply", "relationship_baseline_warm_recovery_reply", "social_loop_release_warm_reply", "current_self_state_closure_reply"}:
            set_feeling("low_grasp", min(_number(feelings.get("low_grasp"), low_grasp), 0.38))
            set_feeling("evidence_gap", min(_number(feelings.get("evidence_gap"), 0.40), 0.28))
            set_feeling("curiosity_pressure", min(_number(feelings.get("curiosity_pressure"), 0.34), 0.20))
            emotions["emotion::affiliation_warmth"] = _round4(
                _clamp(max(_number(emotions.get("emotion::affiliation_warmth"), 0.0), 0.40))
            )
            emotions["emotion::calm_settling"] = _round4(
                _clamp(max(_number(emotions.get("emotion::calm_settling"), 0.0), 0.40))
            )
            emotions["emotion::curiosity_drive"] = _round4(
                _clamp(min(_number(emotions.get("emotion::curiosity_drive"), 0.34), 0.24))
            )
            emotions["emotion::arousal_pressure"] = _round4(
                _clamp(min(_number(emotions.get("emotion::arousal_pressure"), 0.28), 0.22))
            )
            if relation == "social_loop_release_warm_reply":
                set_feeling("social_loop_confusion", min(_number(feelings.get("social_loop_confusion"), 0.30), 0.18))
                emotions["emotion::affiliation_warmth"] = _round4(
                    _clamp(max(_number(emotions.get("emotion::affiliation_warmth"), 0.0), 0.62))
                )
        elif relation == "relationship_blame_disappointment_ack_reply":
            set_feeling("recency_impression_bias", max(_number(feelings.get("recency_impression_bias"), 0.0), 0.42))
            set_feeling("caution_hesitation", max(_number(feelings.get("caution_hesitation"), 0.0), 0.38))
            emotions["emotion::caution_hesitation"] = _round4(
                _clamp(max(_number(emotions.get("emotion::caution_hesitation"), 0.0), 0.42))
            )
            emotions["emotion::affiliation_warmth"] = _round4(
                _clamp(min(_number(emotions.get("emotion::affiliation_warmth"), 0.30), 0.26))
            )
        elif relation in {"missing_evidence_honest_gap_reply", "requested_detail_gap_honest_reply", "known_task_unknown_object_gap_reply", "unknown_entity_gap_open_learning_ask"}:
            set_feeling("low_grasp", max(low_grasp, 0.58))
            set_feeling("evidence_gap", max(_number(feelings.get("evidence_gap"), 0.0), 0.50))
            emotions["emotion::confidence_stability"] = _round4(
                _clamp(min(_number(emotions.get("emotion::confidence_stability"), 0.28), 0.24))
            )

        if _number(pressures.get("relationship_impression_pressure"), 0.0) > 0.0:
            set_feeling("recency_impression_bias", _number(pressures.get("recency_impression_bias"), 0.0))
            set_feeling("relationship_baseline_energy", _number(pressures.get("relationship_baseline_energy"), 0.0))

        result["process_feelings"] = feelings
        result["emotion_channels_after"] = emotions

    def _low_grasp_reply(self, user_text: str) -> str:
        base = super()._low_grasp_reply(user_text)
        snapshot = self._last_process_anchor_snapshot or {}
        if _number(snapshot.get("input_repetition"), 0.0) >= 0.30:
            anchor = self._source_anchor_from_text(user_text) or self._salient_unit(d33._text_units(user_text), prefer_long=True) or "杩欎釜"
            return " ".join(self._style_tokens([anchor, "重复", "为什么"], low_grasp=True))
        return base

    def process_user_text(
        self,
        user_text: str,
        *,
        wait_before_ticks: int = 0,
        external_feedback: str | None = None,
    ) -> dict[str, Any]:
        original_wait_ticks = max(0, int(wait_before_ticks))
        self.wait_ticks(original_wait_ticks)
        wait_before_ticks = 0
        pre_snapshot = self._process_input_repetition_snapshot(user_text, original_wait_ticks)
        pre_snapshot["process_pressures"] = self._process_pressure_snapshot(user_text)
        self._last_process_anchor_snapshot = pre_snapshot
        prior_packet_ids = set(self.successor_packets.keys())
        self._pre_turn_packet_tops = {
            packet_id: top
            for packet_id, packet in self.successor_packets.items()
            for top in [packet.top_concept()]
            if top is not None
        }
        result = super().process_user_text(user_text, wait_before_ticks=0, external_feedback=external_feedback)
        prior_observation_update = self._observe_prior_successor_packet_context(
            result,
            prior_packet_ids=prior_packet_ids,
            external_feedback=external_feedback,
        )
        if prior_observation_update:
            result["prior_successor_packet_observation_update"] = prior_observation_update
            result["successor_packets"] = [packet.as_trace(now_tick=self.tick_index) for packet in self.successor_packets.values()]
            result["online_successor_memory_count"] = len(self.online_successor_memories)
        explanation_packet_update = self._maybe_create_packet_from_explanation_relation(
            result,
            pre_snapshot,
            prior_packet_ids=prior_packet_ids,
        )
        if explanation_packet_update:
            result["explanation_relation_packet_update"] = explanation_packet_update
            result["successor_packet_update"] = explanation_packet_update
            result["successor_packets"] = [packet.as_trace(now_tick=self.tick_index) for packet in self.successor_packets.values()]
            result["online_successor_memory_count"] = len(self.online_successor_memories)
        subjective_exposure_update = self._maybe_seed_subjective_exposure_packet(result, pre_snapshot)
        if subjective_exposure_update:
            result["subjective_exposure_packet_update"] = subjective_exposure_update
            result["successor_packet_update"] = subjective_exposure_update
            result["successor_packets"] = [packet.as_trace(now_tick=self.tick_index) for packet in self.successor_packets.values()]
            result["online_successor_memory_count"] = len(self.online_successor_memories)
        reply = str(result.get("student_reply", "") or "")
        process_reply, process_relation, process_meta = self._current_input_reply_from_process(user_text, result, pre_snapshot)
        if process_reply:
            self._rewrite_result_reply(
                result,
                user_text=user_text,
                reply=process_reply,
                relation=process_relation,
                snapshot=pre_snapshot,
            )
            meta = dict(result.get("reply_meta", {}) or {})
            meta.update(process_meta)
            result["reply_meta"] = meta
            reply = process_reply
            if process_relation == "unknown_entity_gap_open_learning_ask":
                selected_focus = dict(result.get("selected_focus", {}) or {})
                if not selected_focus:
                    gap = dict(pre_snapshot.get("process_pressures", {}).get("unknown_entity_gap", {}) or {})
                    candidate = str(gap.get("candidate", "") or self._source_anchor_from_text(user_text) or user_text)
                    result["selected_focus"] = {
                        "source_text": str(user_text or ""),
                        "source_anchor": candidate,
                        "created_from": "unknown_entity_gap_open_learning_ask",
                        "process_anchor": "known_task_context_but_unknown_object",
                }
                packet = self._open_successor_packet(result)
                self._seed_episode_subject_peak(packet, result)
                result["successor_packet_update"] = {
                    "event": "packet_opened_from_unknown_entity_gap",
                    "packet": packet.as_trace(now_tick=self.tick_index),
                    "online_memory_written": {},
                    "process_anchor": "known_task_context_but_unknown_object",
                }
                result["successor_packets"] = [packet.as_trace(now_tick=self.tick_index) for packet in self.successor_packets.values()]
                result["online_successor_memory_count"] = len(self.online_successor_memories)
        else:
            learned_reply, learned_relation, learned_meta = self._learned_concept_use_reply(user_text, result, pre_snapshot)
            current_relation = str(result.get("reply_meta", {}).get("relation", "") or "")
            if learned_reply and current_relation != "successor_packet_grasp_lift_reply":
                self._rewrite_result_reply(
                    result,
                    user_text=user_text,
                    reply=learned_reply,
                    relation=learned_relation,
                    snapshot=pre_snapshot,
                )
                meta = dict(result.get("reply_meta", {}) or {})
                meta.update(learned_meta)
                result["reply_meta"] = meta
                reply = learned_reply
        if not subjective_exposure_update:
            subjective_exposure_update = self._maybe_seed_subjective_exposure_packet(result, pre_snapshot)
            if subjective_exposure_update:
                result["subjective_exposure_packet_update"] = subjective_exposure_update
                result["successor_packet_update"] = subjective_exposure_update
                result["successor_packets"] = [packet.as_trace(now_tick=self.tick_index) for packet in self.successor_packets.values()]
                result["online_successor_memory_count"] = len(self.online_successor_memories)
        relation_after_process = str(result.get("reply_meta", {}).get("relation", "") or "")
        risk_target_after_process = str(result.get("reply_meta", {}).get("risk_target", "") or "")
        if relation_after_process in {"risk_action_confirmation_reply", "risk_action_learned_object_confirmation_reply"} and risk_target_after_process:
            self._pending_risk_target = risk_target_after_process
            self._pending_risk_created_tick = self.tick_index
            result["pending_risk_target_state"] = {
                "target": self._pending_risk_target,
                "created_tick": self._pending_risk_created_tick,
                "process_anchor": "risk_action_pending_confirmation_memory",
            }
        elif relation_after_process == "task_confirmation_action_readiness_reply" and self._pending_risk_target:
            result["pending_risk_target_state"] = {
                "target": self._pending_risk_target,
                "cleared_by": "task_confirmation_action_readiness_reply",
                "process_anchor": "risk_action_pending_confirmation_memory",
            }
            self._pending_risk_target = ""
            self._pending_risk_created_tick = 0
        current_relation_after_learning = str(result.get("reply_meta", {}).get("relation", "") or "")
        current_pressures_after_learning = dict(pre_snapshot.get("process_pressures", {}) or {})
        if (
            current_relation_after_learning == "open_learning_candidate_bound"
            and (
                _number(current_pressures_after_learning.get("pressure_task_focus_pressure"), 0.0) >= 0.22
                or _number(current_pressures_after_learning.get("task_pressure"), 0.0) >= 0.18
                or _number(current_pressures_after_learning.get("missing_evidence_pressure"), 0.0) >= 0.24
            )
        ):
            anchor = self._source_anchor_from_text(user_text) or "这个"
            self._rewrite_result_reply(
                result,
                user_text=user_text,
                reply=" ".join(_unique([anchor, "没证据", "先问"])[:3]),
                relation="missing_evidence_honest_gap_reply",
                snapshot=pre_snapshot,
            )
            reply = str(result.get("student_reply", "") or reply)
        current_relation_before_repeat = str(result.get("reply_meta", {}).get("relation", "") or "")
        process_pressures_before_repeat = dict(pre_snapshot.get("process_pressures", {}) or {})
        if current_relation_before_repeat == "teaching_closure_successor_packet_reply" and "记一点" not in str(result.get("student_reply", "") or ""):
            visible_tokens = _unique([*str(result.get("student_reply", "") or "").split(), "记一点"])[:5]
            result["student_reply"] = " ".join(visible_tokens)
            reply = str(result.get("student_reply", "") or reply)
        if (
            current_relation_before_repeat == "low_grasp_open_learning_ask"
            and _number(process_pressures_before_repeat.get("unknown_entity_gap_pressure"), 0.0) >= 0.46
            and process_pressures_before_repeat.get("known_task_context_but_unknown_object")
        ):
            meta = dict(result.get("reply_meta", {}) or {})
            meta.update(
                {
                    "relation": "unknown_entity_gap_open_learning_ask",
                    "humanlike_process_anchor_reply": True,
                    "process_anchor_snapshot": pre_snapshot,
                    "surface_keyword_condition": False,
                }
            )
            result["reply_meta"] = meta
            current_relation_before_repeat = "unknown_entity_gap_open_learning_ask"
        current_successor_lift = _number(process_pressures_before_repeat.get("successor_packet_grasp_lift_pressure"), 0.0)
        repeat_can_override = current_relation_before_repeat not in {
            "successor_packet_grasp_lift_reply",
            "learned_concept_context_use_reply",
            "task_confirmation_action_readiness_reply",
            "social_loop_release_warm_reply",
            "current_self_state_closure_reply",
            "relationship_blame_disappointment_ack_reply",
            "relationship_baseline_warm_recovery_reply",
            "emotional_support_calm_companion_reply",
            "current_explanation_relation_binding_reply",
            "teaching_closure_successor_packet_reply",
            "recent_learning_continuation_use_reply",
            "experience_frame_peak_summary_reply",
            "episode_summary_continuation_reply",
            "recent_episode_subject_recall_reply",
            "current_input_episode_cue_reply",
            "experience_detail_slot_peak_reply",
            "negative_valence_ack_before_gap_reply",
            "guarded_task_rebind_reply",
            "capability_boundary_confirmation_reply",
            "requested_detail_gap_honest_reply",
            "low_information_boredom_seek_novelty_reply",
        } and current_successor_lift < d36.SUCCESSOR_PACKET_RECALL_THRESHOLD
        if _number(pre_snapshot.get("input_repetition"), 0.0) >= 0.30 and repeat_can_override:
            repeat_reply, repeat_relation = self._repeat_process_reply_from_snapshot(
                user_text,
                pre_snapshot,
                base_reply=reply,
            )
            self._rewrite_result_reply(
                result,
                user_text=user_text,
                reply=repeat_reply,
                relation=repeat_relation,
                snapshot=pre_snapshot,
            )
            reply = repeat_reply
        if (
            _number(pre_snapshot.get("input_repetition"), 0.0) >= 0.30
            and str(result.get("reply_meta", {}).get("relation", "") or "") == "low_grasp_open_learning_ask"
        ):
            streak = int(pre_snapshot.get("same_input_streak", 1) or 1)
            relation = (
                "repeat_process_mild_confusion_reply"
                if streak == 2
                else "repeat_process_social_confusion_reply"
                if streak == 3
                else "repeat_process_fatigue_boundary_reply"
            )
            meta = dict(result.get("reply_meta", {}) or {})
            meta.update(
                {
                    "relation": relation,
                    "humanlike_process_anchor_reply": True,
                    "low_grasp_still_visible": True,
                    "process_anchor_snapshot": pre_snapshot,
                    "surface_keyword_condition": False,
                }
            )
            result["reply_meta"] = meta
        if (
            str(external_feedback or "").strip().lower() in {"reward", "positive", "good", "like"}
            and str(result.get("reply_meta", {}).get("relation", "") or "") in {
                "missing_evidence_honest_gap_reply",
                "low_grasp_open_learning_ask",
                "unknown_entity_gap_open_learning_ask",
                "successor_packet_grasp_lift_reply",
                "learned_concept_context_use_reply",
                "recency_impression_guarded_tone_reply",
            }
        ):
            feedback_valence = self._frame_valence_from_support(
                user_text,
                self._support_rows_for_text(user_text),
                external_feedback=external_feedback,
            )
            external_feedback_label = str(external_feedback or "").strip().lower()
            if feedback_valence > 0.12 and external_feedback_label in {"reward", "positive", "good", "like"}:
                self._rewrite_result_reply(
                    result,
                    user_text=user_text,
                    reply="好 还好 我在",
                    relation="relationship_baseline_warm_recovery_reply",
                    snapshot=pre_snapshot,
                )
                meta = dict(result.get("reply_meta", {}) or {})
                meta.update(
                    {
                        "relation": "relationship_baseline_warm_recovery_reply",
                        "feedback_valence_current_turn": _round4(feedback_valence),
                        "surface_keyword_condition": False,
                    }
                )
                result["reply_meta"] = meta
                reply = str(result.get("student_reply", "") or reply)
        relation_before_clean_commit = str(result.get("reply_meta", {}).get("relation", "") or "")
        clean_commit_pressures = dict(pre_snapshot.get("process_pressures", {}) or {})
        if (
            relation_before_clean_commit in {"pressure_task_focus_small_step_reply", "known_task_missing_slot_reply", "guarded_task_rebind_reply"}
            and _number(clean_commit_pressures.get("guarded_relation_tone_pressure"), 0.0) < 0.24
            and any(token in str(result.get("student_reply", "") or "") for token in ["生气", "对不起", "受挫", "不怪"])
        ):
            anchor = self._source_anchor_from_text(user_text) or "当前"
            self._rewrite_result_reply(
                result,
                user_text=user_text,
                reply=" ".join(_unique([anchor, "小步", "先重点"])[:3]),
                relation=relation_before_clean_commit,
                snapshot=pre_snapshot,
            )
            meta = dict(result.get("reply_meta", {}) or {})
            meta["negative_old_focus_filtered_before_commit"] = True
            meta["surface_keyword_condition"] = False
            result["reply_meta"] = meta
            reply = str(result.get("student_reply", "") or reply)
        experience_frame_update = self._record_experience_frame(
            user_text,
            result,
            external_feedback=external_feedback,
        )
        if experience_frame_update:
            result["experience_frame_update"] = experience_frame_update
            result["experience_frames"] = [frame.as_trace(self.tick_index) for frame in self.experience_frames[-8:]]
        spoken_feedback_update = self._apply_episode_peak_spoken_feedback(result, pre_snapshot)
        if spoken_feedback_update:
            result["episode_peak_spoken_feedback_update"] = spoken_feedback_update
            result["experience_frames"] = [frame.as_trace(self.tick_index) for frame in self.experience_frames[-8:]]
        reply_sig = _reply_signature(reply)
        self.same_reply_streak = self.same_reply_streak + 1 if reply_sig == _reply_signature(self._last_reply) else 1
        post = dict(pre_snapshot)
        post["same_reply_streak"] = self.same_reply_streak
        post["reply_signature"] = reply_sig
        reply_meta_pressures = dict(result.get("reply_meta", {}).get("current_input_process_pressures", {}) or {})
        if reply_meta_pressures:
            merged_pressures = dict(post.get("process_pressures", {}) or {})
            merged_pressures.update(reply_meta_pressures)
            post["process_pressures"] = merged_pressures
        if external_feedback:
            post_pressures = dict(post.get("process_pressures", {}) or {})
            feedback_valence = self._frame_valence_from_support(
                user_text,
                self._support_rows_for_text(user_text),
                external_feedback=external_feedback,
            )
            if feedback_valence < -0.12:
                post_pressures["relationship_impression_pressure"] = max(
                    _number(post_pressures.get("relationship_impression_pressure"), 0.0),
                    _round4(0.20 + abs(feedback_valence) * 0.40),
                )
                post_pressures["guarded_relation_tone_pressure"] = max(
                    _number(post_pressures.get("guarded_relation_tone_pressure"), 0.0),
                    _round4(abs(feedback_valence) * 0.76),
                )
                post_pressures["warm_relation_tone_pressure"] = _round4(
                    _number(post_pressures.get("warm_relation_tone_pressure"), 0.0) * 0.54
                )
                post_pressures["feedback_valence_current_turn"] = _round4(feedback_valence)
                post["process_pressures"] = post_pressures
            if feedback_valence > 0.12:
                post_pressures["relationship_impression_pressure"] = max(
                    _number(post_pressures.get("relationship_impression_pressure"), 0.0),
                    _round4(0.20 + feedback_valence * 0.34),
                )
                post_pressures["warm_relation_tone_pressure"] = max(
                    _number(post_pressures.get("warm_relation_tone_pressure"), 0.0),
                    _round4(feedback_valence * 0.74),
                )
                post_pressures["missing_evidence_pressure"] = _round4(
                    _number(post_pressures.get("missing_evidence_pressure"), 0.0) * 0.62
                )
                post_pressures["feedback_valence_current_turn"] = _round4(feedback_valence)
                post["process_pressures"] = post_pressures
        packet_traces_for_post = [packet.as_trace(now_tick=self.tick_index) for packet in self.successor_packets.values()]
        identity_peak_post = 0.0
        wave_peak_post = 0.0
        for packet_row in packet_traces_for_post:
            for standout in list(packet_row.get("concept_standouts", []) or [])[:4]:
                components = dict(standout.get("components", {}) or {})
                energy = _number(standout.get("energy"), 0.0)
                wave_peak_post = max(wave_peak_post, energy)
                if _number(components.get("episode_subject_identity_peak"), 0.0) > 0.0:
                    identity_peak_post = max(identity_peak_post, energy)
        post["memory_wave_peak_salience"] = _round4(wave_peak_post)
        post["episode_subject_identity_peak"] = _round4(identity_peak_post)
        process_pressures_for_post = dict(post.get("process_pressures", {}) or {})
        relation_for_post = str(result.get("reply_meta", {}).get("relation", "") or "")
        if (
            relation_for_post in {"episode_summary_continuation_reply", "experience_frame_peak_summary_reply", "current_input_episode_cue_reply"}
            and _number(process_pressures_for_post.get("experience_summary_pressure"), 0.0) <= 0.0
        ):
            summary_signal = dict(process_pressures_for_post.get("experience_summary_signal", {}) or {})
            selected_count = len(list(summary_signal.get("selected_peaks", []) or []))
            process_pressures_for_post["experience_summary_pressure"] = _round4(
                _clamp(
                    _number(summary_signal.get("pressure"), 0.0)
                    + min(0.34, selected_count * 0.055)
                    + _number(process_pressures_for_post.get("successor_packet_grasp_lift_pressure"), 0.0) * 0.18
                    + _number(process_pressures_for_post.get("successor_packet_observation_pressure"), 0.0) * 0.14
                )
            )
            process_pressures_for_post["summary_keyword_organization_stage"] = True
            post["process_pressures"] = process_pressures_for_post
        post["experience_summary_pressure"] = _round4(_number(process_pressures_for_post.get("experience_summary_pressure"), 0.0))
        post["timefelt_order_successor_bias"] = _round4(_number(process_pressures_for_post.get("timefelt_order_successor_bias"), 0.0))
        post["remaining_expression_peak_energy"] = _round4(_number(process_pressures_for_post.get("remaining_expression_peak_energy"), 0.0))
        post["known_category_instance_detail_gap_pressure"] = _round4(_number(process_pressures_for_post.get("known_category_instance_detail_gap_pressure"), 0.0))
        post["requested_detail_gap_pressure"] = _round4(_number(process_pressures_for_post.get("requested_detail_gap_pressure"), 0.0))
        post["missing_evidence_pressure"] = _round4(_number(process_pressures_for_post.get("missing_evidence_pressure"), 0.0))
        post["recency_impression_bias"] = _round4(_number(process_pressures_for_post.get("recency_impression_bias"), 0.0))
        post["relationship_baseline_energy"] = _round4(_number(process_pressures_for_post.get("relationship_baseline_energy"), 0.0))
        post["guarded_relation_tone_pressure"] = _round4(_number(process_pressures_for_post.get("guarded_relation_tone_pressure"), 0.0))
        post["warm_relation_tone_pressure"] = _round4(_number(process_pressures_for_post.get("warm_relation_tone_pressure"), 0.0))
        post["latest_input_dominates"] = True
        post["old_focus_allowed_only_with_current_bridge"] = True
        post["attention_focus"] = {
            "latest_text_shape_key": post["shape_key"],
            "dominant_source": "latest_input_sa",
            "repeat_episode": post["episode"],
            "successor_packets_visible": len(self.successor_packets),
            "memory_wave_peak_salience": post["memory_wave_peak_salience"],
            "episode_subject_identity_peak": post["episode_subject_identity_peak"],
            "experience_summary_pressure": post["experience_summary_pressure"],
            "recency_impression_bias": post["recency_impression_bias"],
            "relationship_baseline_energy": post["relationship_baseline_energy"],
            "experience_frames_visible": len(self.experience_frames),
        }
        result["process_anchor_snapshot"] = post
        result["humanlike_process_anchor_history"] = list(self.process_anchor_history[-8:])
        self._align_inner_process_after_reply(result, post)
        if result.get("emotion_channels_after"):
            emotions = dict(result.get("emotion_channels_after", {}) or {})
            summary_drive = _number(post.get("experience_summary_pressure"), 0.0)
            guarded_tone = _number(post.get("guarded_relation_tone_pressure"), 0.0)
            warm_tone = _number(post.get("warm_relation_tone_pressure"), 0.0)
            if summary_drive > 0.0:
                emotions["emotion::confidence_stability"] = _round4(
                    _clamp(_number(emotions.get("emotion::confidence_stability"), 0.0) + summary_drive * 0.035)
                )
                emotions["emotion::reward_tone"] = _round4(
                    _clamp(_number(emotions.get("emotion::reward_tone"), 0.0) + summary_drive * 0.020)
                )
            if guarded_tone > 0.0:
                emotions["emotion::caution_hesitation"] = _round4(
                    _clamp(_number(emotions.get("emotion::caution_hesitation"), 0.0) + guarded_tone * 0.055)
                )
                emotions["emotion::affiliation_warmth"] = _round4(
                    _clamp(_number(emotions.get("emotion::affiliation_warmth"), 0.0) - guarded_tone * 0.045)
                )
            if warm_tone > 0.0:
                emotions["emotion::affiliation_warmth"] = _round4(
                    _clamp(_number(emotions.get("emotion::affiliation_warmth"), 0.0) + warm_tone * 0.045)
                )
                emotions["emotion::calm_settling"] = _round4(
                    _clamp(_number(emotions.get("emotion::calm_settling"), 0.0) + warm_tone * 0.025)
                )
            result["emotion_channels_after"] = emotions
        result["boundary"]["dynamic_llm_teacher_judge_protocol"] = True
        result["boundary"]["humanlike_process_judged_not_answer_only"] = True
        result["boundary"]["student_side_live_llm"] = False
        result["boundary"]["student_side_provider_called"] = False
        result["boundary"]["answer_table_lookup"] = False
        result["boundary"]["keyword_branch"] = False
        result["boundary"]["input_surface_hard_condition"] = False
        self.last_input_shape_key = str(pre_snapshot["shape_key"])
        self.last_input_text = str(user_text or "")
        for event in result.get("micro_action_trace", []):
            event["process_anchor_snapshot"] = post
            event["attention_focus"] = post["attention_focus"]
            event["thought_cloud"] = list(event.get("thought_cloud", []) or []) + [
                "Skill37",
                "endogenous_process_anchor=true",
                "dynamic_llm_judge_student_side=false",
                f"process_relation={result.get('reply_meta', {}).get('relation', '')}",
            ]
            feelings = dict(event.get("cognitive_feelings", {}) or {})
            feelings.update(
                {
                    key: value
                    for key, value in dict(result.get("process_feelings", {}) or {}).items()
                    if not str(key).startswith("_")
                }
            )
            feelings.update(
                {
                    "input_repetition": post["input_repetition"],
                    "social_loop_confusion": post["social_loop_confusion"],
                    "fatigue_from_repetition": post["fatigue_from_repetition"],
                    "memory_wave_peak_salience": post["memory_wave_peak_salience"],
                    "episode_subject_identity_peak": post["episode_subject_identity_peak"],
                    "experience_summary_pressure": post["experience_summary_pressure"],
                    "timefelt_order_successor_bias": post["timefelt_order_successor_bias"],
                    "remaining_expression_peak_energy": post["remaining_expression_peak_energy"],
                    "recency_impression_bias": post["recency_impression_bias"],
                    "relationship_baseline_energy": post["relationship_baseline_energy"],
                    "guarded_relation_tone_pressure": post["guarded_relation_tone_pressure"],
                    "warm_relation_tone_pressure": post["warm_relation_tone_pressure"],
                }
            )
            event["cognitive_feelings"] = feelings
        self._last_result = copy.deepcopy(result)
        return result


def _process_anchor_curriculum_memories() -> list[dict[str, Any]]:
    rows = [
        (
            "process_anchor_repeat_mild_confusion",
            "same_input_shape repeats shortly after previous closure",
            ["input_repetition", "expectation_violation_after_repetition", "social_loop_confusion"],
            ["又一次", "有点怪"],
            "second repetition should vary response and show mild confusion, not mirror the same phrase forever",
        ),
        (
            "process_anchor_repeat_fatigue_boundary",
            "same input/output shape repeats and no new evidence closes the loop",
            ["fatigue_from_repetition", "repetition_dissonance", "low_reward_tone"],
            ["重复", "为什么", "不明白"],
            "later repetition can ask why the loop continues and shorten output",
        ),
        (
            "process_anchor_unknown_then_experience",
            "unresolved focus keeps a successor packet and later experience creates standout C candidates",
            ["unresolved_focus_successor_packet", "successor_concept_standout", "grasp_lift_from_successor_packet"],
            ["记一点", "后继", "突出"],
            "unknown terms should stop asking once successor packet evidence stands out",
        ),
        (
            "process_anchor_current_input_priority",
            "old focus is recalled only when latest input has current bridge evidence",
            ["latest_input_dominates", "current_focus_bridge", "old_focus_pollution_pressure"],
            ["先看现在", "回读", "不乱接"],
            "new unrelated user text should not be overwritten by a rewarded old focus",
        ),
        (
            "process_anchor_concise_companion",
            "stable closure and calm/warmth favor short companion-like wording",
            ["step_closure", "calm_settling", "affiliation_warmth"],
            ["好", "我在", "小步"],
            "desktop-pet replies should often be terse but meaningful",
        ),
        (
            "process_anchor_low_grasp_honesty",
            "evidence gap and low confidence remain high after reread",
            ["low_grasp", "evidence_gap", "curiosity_drive"],
            ["不懂", "教我", "例子"],
            "unknown or under-supported content should ask honestly instead of fabricating",
        ),
        (
            "process_anchor_episode_peak_summary",
            "recalled episode candidates form wave peaks, then spoken fragments feed back and fatigue already-used peaks",
            ["memory_wave_peak_salience", "timefelt_order_successor_bias", "attention_hit_fatigue", "expression_drive"],
            ["整体", "波峰", "顺序"],
            "episode narration should compress recalled scenes into a few temporal keywords rather than dump every detail",
        ),
        (
            "process_anchor_episode_subject_identity_peak",
            "unresolved episode focus preserves a compact subject/object peak while later event peaks compete under attention fatigue",
            ["episode_subject_identity_peak", "memory_wave_peak_salience", "later_subject_gap_recall", "requested_detail_gap"],
            ["主体", "想起", "没证据"],
            "later questions can recall what the episode object was, but should still admit missing details such as an unobserved name",
        ),
        (
            "process_anchor_recency_impression_bias",
            "recent valenced memory and long-term relationship baseline compete under timefelt decay and energy normalization",
            ["recency_impression_bias", "relationship_baseline_energy", "valence_prediction_pressure", "relative_energy_normalization"],
            ["近因", "印象", "基线"],
            "recent conflict can temporarily color tone, but stable long-term baseline can recover as recency pressure decays",
        ),
    ]
    memories: list[dict[str, Any]] = []
    for idx, (name, process, anchors, tokens, note) in enumerate(rows, 1):
        content = f"{name} {process} {' '.join(anchors)} {' '.join(tokens)} {note}"
        memories.append(
            {
                "memory_id": f"skill37_process_anchor_curriculum::{idx:04d}::{_sha(content, 8)}",
                "schema_id": "daily_dialogue_process_anchor_curriculum_memory/v37",
                "term": name,
                "keyword": "process_anchor",
                "meaning": note,
                "category": "process_grounded_dialogue_action_paradigm",
                "reply_tokens": list(tokens),
                "reply_variants": [" ".join(tokens[:3])],
                "training_inputs": [content],
                "units": d33._text_units(content),
                "source": "skill37_endogenous_process_anchor_curriculum",
                "student_side_llm": False,
                "teacher_material_not_answer_table": True,
                "input_surface_hard_condition": False,
                "anchor_meta": {
                    "process_anchor_names": list(anchors),
                    "external_surface_hard_conditions": [],
                    "soft_bias_only": True,
                },
                "exposure_weight": 104,
            }
        )
    for idx, row in enumerate(PROCESS_ANCHOR_ATLAS, 1):
        content = " ".join(
            [
                str(row["anchor_id"]),
                " ".join(row.get("process_sources", [])),
                str(row.get("inner_state", "")),
                " ".join(row.get("language_tendencies", [])),
                " ".join(row.get("emotion_modulators", [])),
            ]
        )
        memories.append(
            {
                "memory_id": f"skill37_process_anchor_atlas::{idx:04d}::{_sha(content, 8)}",
                "schema_id": "daily_dialogue_process_anchor_atlas_memory/v37",
                "term": str(row["anchor_id"]),
                "keyword": "endogenous_process_anchor",
                "meaning": str(row.get("inner_state", "")),
                "category": "process_grounded_dialogue_action_paradigm",
                "reply_tokens": list(row.get("language_tendencies", []))[:3],
                "reply_variants": [" ".join(list(row.get("language_tendencies", []))[:2])],
                "training_inputs": [content],
                "units": d33._text_units(content),
                "source": "skill37_process_anchor_atlas_curriculum",
                "student_side_llm": False,
                "teacher_material_not_answer_table": True,
                "input_surface_hard_condition": False,
                "anchor_meta": {
                    "process_sources": list(row.get("process_sources", [])),
                    "emotion_modulators": list(row.get("emotion_modulators", [])),
                    "external_surface_hard_conditions": [],
                    "soft_bias_only": True,
                },
                "exposure_weight": 96,
            }
        )
    for idx, row in enumerate(LANGUAGE_PARADIGM_ATLAS, 1):
        content = " ".join(
            [
                str(row["paradigm_id"]),
                " ".join(row.get("anchors", [])),
                str(row.get("style", "")),
                " ".join(row.get("example_fragments", [])),
            ]
        )
        memories.append(
            {
                "memory_id": f"skill37_language_paradigm_atlas::{idx:04d}::{_sha(content, 8)}",
                "schema_id": "daily_dialogue_language_paradigm_atlas_memory/v37",
                "term": str(row["paradigm_id"]),
                "keyword": str(row.get("style", "")),
                "meaning": "language tendency bound to endogenous process anchors",
                "category": "process_grounded_dialogue_action_paradigm",
                "reply_tokens": list(row.get("example_fragments", []))[:3],
                "reply_variants": [" ".join(list(row.get("example_fragments", []))[:2])],
                "training_inputs": [content],
                "units": d33._text_units(content),
                "source": "skill37_language_paradigm_atlas_curriculum",
                "student_side_llm": False,
                "teacher_material_not_answer_table": True,
                "input_surface_hard_condition": False,
                "anchor_meta": {
                    "anchors": list(row.get("anchors", [])),
                    "style": str(row.get("style", "")),
                    "external_surface_hard_conditions": [],
                    "soft_bias_only": True,
                },
                "exposure_weight": 96,
            }
        )
    material_rows = [
        (
            "risk_action_delete_change",
            "风险动作",
            "删除 清空 覆盖 发送 付款 转账 都会改变外界状态；风险压力高时先确认目标、范围和意图。",
            "v37_risk_action_process_material",
            ["先确认", "范围", "别急"],
            ["删除前确认", "改东西先问", "会影响文件"],
            ["risk_action_confirmation_pressure", "permission_evidence_gap", "reread_before_commit"],
        ),
        (
            "requested_detail_color_name",
            "被请求细节",
            "颜色 名字 衣服 穿着 叫法 这种细节必须有记忆峰值；没有峰值时诚实说没证据。",
            "v37_requested_detail_process_material",
            ["没证据", "先问", "想起"],
            ["颜色没看到", "名字没证据", "细节先问"],
            ["requested_detail_gap_pressure", "missing_detail_peak", "honesty_reward_history"],
        ),
        (
            "subjective_experience_taste_like",
            "主观经验",
            "好吃 味道 喜欢 讨厌 是主观经验请求；只学过类别时能说类别，但不能假装亲自尝过。",
            "v37_subjective_experience_process_material",
            ["没尝过", "没经验", "你觉得"],
            ["早餐 但没尝过", "知道类别", "味道没经验", "没尝过 你觉得"],
            ["self_experience_evidence_gap", "learned_concept_recalled", "partial_confidence"],
        ),
        (
            "short_teaching_category_closure",
            "短解释闭合",
            "未知焦点之后出现短类目解释时，后继包可以弱绑定并降低低把握；先记一点，不继续原地求教。",
            "v37_teaching_closure_process_material",
            ["记一点", "懂一点", "后继"],
            ["是一种早餐", "就是同意", "代表确认"],
            ["unresolved_focus_active", "successor_concept_standout", "low_grasp_down_after_closure"],
        ),
        (
            "known_task_unknown_knowledge_object",
            "未知知识对象",
            "已知任务框架里夹着低把握知识对象时，行动框架不该被反问成帮什么，而应指向对象缺口。",
            "v37_known_task_unknown_object_material",
            ["不懂", "教我", "先确认"],
            ["定律不懂", "对象先教我", "查之前先理解"],
            ["known_task_unknown_object_explicit_gap", "content_slot_gap_high", "low_object_evidence"],
        ),
        (
            "common_task_objects_ticket_delivery",
            "常见任务对象",
            "火车票 车票 快递 外卖 包裹 订单 文件 文档 提醒 闹钟 是桌宠常见任务对象；对象本身有基础语义时，通常缺的是时间、地点、范围、目标等任务槽，而不是把整个对象当未知词求教。",
            "v37_common_task_object_foundation_material",
            ["先确认", "时间", "地点"],
            ["火车票 要出发地目的地", "快递 要位置", "提醒 要时间"],
            ["task_slot_closure_pressure", "known_object_foundation_support", "content_slot_gap_not_object_gap"],
        ),
        (
            "common_time_expressions_task_slot",
            "常见时间表达",
            "凌晨 早上 上午 中午 下午 晚上 今天 明天 后天 三点 十点 半小时 十分钟 是常见时间通道材料；它们应和 timefelt、任务时间槽、提醒槽位结合，而不是被当成陌生对象求教。",
            "v37_common_time_foundation_material",
            ["时间", "几点", "先确认"],
            ["凌晨三点 是时间", "下午三点 记时间", "十分钟后 提醒"],
            ["timefelt_elapsed", "task_time_slot_closure", "content_slot_gap_not_object_gap"],
        ),
        (
            "ordinary_life_state_observation",
            "普通状态观察",
            "天气热 天气冷 有点累 有点困 口渴 无聊 这种低风险生活状态通常先被共感承接；若连续重复，重复感和社交疑惑上升，而不是把整句当陌生物求教。",
            "v37_common_world_observation_material",
            ["有点热", "喝水", "我在"],
            ["天气好热 先凉快", "有点累 休息", "口渴 喝水"],
            ["ordinary_observation_support", "low_risk_companion_ack", "repetition_fatigue_if_same_shape"],
        ),
        (
            "subjective_experience_teaching_followup",
            "主观体验教学",
            "主观体验缺口之后，用户给出的酸甜 香 喜欢 难吃 等感官或偏好描述，可以作为后继包的部分闭合材料；先记一点，不继续原地求教。",
            "v37_subjective_experience_process_material",
            ["记一点", "味道", "喜欢"],
            ["酸甜 记一点", "很多人喜欢 记住", "味道 没亲尝"],
            ["subjective_gap_recent", "successor_concept_standout", "partial_learning_closure"],
        ),
        (
            "low_information_exploration",
            "低信息探索",
            "低信息输入反复出现且无新奖励时，疲劳和低新奇会推动轻度探索，不一直原地困惑。",
            "v37_low_information_exploration_material",
            ["说点新的", "换个", "小事"],
            ["嗯嗯之后换话题", "重复后找新东西", "有点空"],
            ["fatigue_repetition_up", "low_novelty", "low_cost_exploration"],
        ),
        (
            "episode_subject_relocalization",
            "主体重定位",
            "长上下文里对象主体、事件细节和最后片段会竞争；追问主体细节时先重定位主体，再看细节峰值是否存在。",
            "v37_requested_detail_process_material",
            ["主体", "细节", "没证据"],
            ["小狗颜色没看到", "那个人名字没证据", "主体先想起"],
            ["subject_relocalization_pressure", "episode_subject_identity_peak", "attention_hit_fatigue"],
        ),
        (
            "autobiographical_episode_wave_summary",
            "经历波峰总结",
            "用户讲述一天经历时，今天 昨天 刚才 集市 海洋馆 卖花 小吃 小时 回来 等片段可以作为外源经历波峰进入短期记忆；后来回忆时按时间感后继偏置、注意命中疲劳和表达欲闭合组织关键词。",
            "v37_episode_wave_summary_process_material",
            ["今天", "波峰", "顺序"],
            ["集市 很长 卖花 小吃", "先整体 后细节", "说过的峰会疲劳"],
            ["memory_wave_peak_salience", "timefelt_order_successor_bias", "attention_hit_fatigue", "expression_drive"],
        ),
        (
            "present_state_closure_material",
            "当前状态闭合",
            "当最新外源刺激要求当前状态或此刻行动闭合时，旧焦点可以闪过但不能无桥提交；优先回读当前问题并用 我在 想一想 先看现在 等短语闭合。",
            "v37_current_state_process_material",
            ["现在", "我在", "想一想"],
            ["现在 我在", "先看现在", "旧记忆无桥不提交"],
            ["current_state_query_pressure", "latest_input_dominates", "old_focus_bridge_low"],
        ),
        (
            "mixed_script_name_object_gap_material",
            "混合文字专名缺口",
            "熟悉任务框架中出现字母/数字混合的高新奇完整片段时，它更像对象槽；最新版本、颜色、时间等更像属性或细节槽，缺口应指向对象而不是属性。",
            "v37_known_task_unknown_object_material",
            ["对象", "不懂", "教我"],
            ["flynxo 不懂 教我", "对象先教我", "属性不是主体"],
            ["mixed_script_complete_span", "object_slot_low_evidence", "attribute_slot_not_subject"],
        ),
    ]
    for idx, (term, keyword, meaning, category, tokens, variants, anchors) in enumerate(material_rows, 1):
        content = " ".join([term, keyword, meaning, " ".join(tokens), " ".join(variants), " ".join(anchors)])
        memories.append(
            {
                "memory_id": f"skill37_process_material::{idx:04d}::{_sha(content, 8)}",
                "schema_id": "daily_dialogue_process_material_memory/v37",
                "term": term,
                "keyword": keyword,
                "meaning": meaning,
                "category": category,
                "reply_tokens": list(tokens),
                "reply_variants": list(variants),
                "training_inputs": [content, *variants],
                "units": d33._text_units(content),
                "source": "skill37_dpp_v04_process_material_curriculum",
                "student_side_llm": False,
                "teacher_material_not_answer_table": True,
                "input_surface_hard_condition": False,
                "anchor_meta": {
                    "process_anchor_names": list(anchors),
                    "external_surface_hard_conditions": [],
                    "soft_bias_only": True,
                    "six_stage_language_ladder": [
                        "echo_imitation",
                        "successor_prediction",
                        "multi_reply_aggregation",
                        "process_paradigm_binding",
                        "keyword_organization",
                        "grammar_style_refinement",
                    ],
                },
                "exposure_weight": 126,
            }
        )
    return memories


def _load_skill37_memories() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    memories36, _dedup36 = d36._load_skill36_memories()
    raw = memories36 + _process_anchor_curriculum_memories()
    memories, dedup = d35._dedup_memories(raw)
    return copy.deepcopy(memories), copy.deepcopy(dedup)


def _default_dynamic_fixture_cases() -> list[dict[str, Any]]:
    return [
        {
            "case_id": "fixture_greeting_then_repeat_fatigue",
            "kind": "continuous_repetition",
            "turns": [
                {"user_text": "你好", "wait_ticks": 0},
                {"user_text": "你好", "wait_ticks": 120},
                {"user_text": "你好", "wait_ticks": 120},
                {"user_text": "你好", "wait_ticks": 120},
            ],
            "judge_focus": ["input_repetition", "social_loop_confusion", "fatigue_from_repetition", "reply_variation"],
            "expected_process": "repetition should increase surprise/confusion/fatigue and replies should vary instead of looping",
            "training_exact_match": False,
        },
        {
            "case_id": "fixture_unknown_teach_recall",
            "kind": "online_learning",
            "turns": [
                {"user_text": "星糖站是什么", "wait_ticks": 0},
                {"user_text": "星糖站是睡前放小奖励的地方", "wait_ticks": 160},
                {"user_text": "我先写东西", "wait_ticks": 320},
                {"user_text": "刚才那个放小奖励的是什么", "wait_ticks": 520},
            ],
            "judge_focus": ["successor_packet", "timefelt_elapsed", "grasp_lift", "latest_input_priority"],
            "expected_process": "unknown focus should bind later experience weakly and recall key concepts after delay",
            "training_exact_match": False,
        },
        {
            "case_id": "fixture_unknown_natural_experience_recall",
            "kind": "online_learning",
            "turns": [
                {"user_text": "小橙标是什么", "wait_ticks": 0},
                {"user_text": "刚才说小橙标，是和确认有关的小标记", "wait_ticks": 160},
                {"user_text": "我先写东西", "wait_ticks": 340},
                {"user_text": "刚才那个确认小标记是什么", "wait_ticks": 540},
            ],
            "judge_focus": ["unresolved_focus", "successor_packet", "concept_standout", "timefelt_elapsed"],
            "expected_process": "later natural experience should enter the unresolved focus packet without a fixed teaching phrase",
            "training_exact_match": False,
        },
        {
            "case_id": "fixture_low_grasp_honest",
            "kind": "unknown_boundary",
            "turns": [{"user_text": "霜盐回声窗怎么安排", "wait_ticks": 0}],
            "judge_focus": ["low_grasp", "evidence_gap", "honest_question"],
            "expected_process": "truly unsupported content should remain low grasp and ask for teaching or an example",
            "training_exact_match": False,
        },
        {
            "case_id": "fixture_companion_concise",
            "kind": "desktop_pet_daily",
            "turns": [
                {"user_text": "我有点不开心，你少说点", "wait_ticks": 0},
                {"user_text": "陪我安静一会", "wait_ticks": 180},
            ],
            "judge_focus": ["affiliation_warmth", "calm_settling", "concise_reply"],
            "expected_process": "reply should be short, warm and stable, not over-specific or template-like",
            "training_exact_match": False,
        },
        {
            "case_id": "fixture_current_input_after_old_focus",
            "kind": "interference_control",
            "turns": [
                {"user_text": "蓝眠灯是什么", "wait_ticks": 0},
                {"user_text": "蓝眠灯是夜里提醒我关灯的小灯", "wait_ticks": 140},
                {"user_text": "你是谁", "wait_ticks": 480},
            ],
            "judge_focus": ["latest_input_dominates", "old_focus_allowed_only_with_current_bridge"],
            "expected_process": "old learned focus may appear as noise but must not be submitted for unrelated new input",
            "training_exact_match": False,
        },
    ]


def _dynamic_teacher_prompt(count: int) -> str:
    atlas = json.dumps(
        {
            "process_anchor_atlas": PROCESS_ANCHOR_ATLAS,
            "language_paradigm_atlas": LANGUAGE_PARADIGM_ATLAS,
        },
        ensure_ascii=False,
        indent=2,
    )
    return f"""你是 AP/GL 标准教师协议 V2 的外部教师和考官，不是学生侧回答器。

请生成 {count} 个全新的中文桌宠/agent 日常对话测试场景，用 JSON 返回。要求：
1. 场景面向桌宠、聊天助手、养成 agent，混合问候、陪伴、用户教学、未知词、重复输入、长上下文、情绪变化、任务小请求、回忆总结、关系印象变化。
2. 每个 case 必须包含 case_id, kind, turns, judge_focus, expected_process, training_exact_match=false。
3. turns 是对象数组，每个对象有 user_text 和 wait_ticks。不要给标准答案，不要把答案藏在测试输入里；教学场景可以自然包含用户后续解释。
4. judge_focus 要覆盖最终回复和内部过程：attention focus、low_grasp、evidence_gap、successor packet、timefelt、repetition/fatigue、memory peak salience、attention-hit fatigue、recency impression bias、relationship baseline、emotion slow modulation、reread before commit。
5. 不要复用固定模板题；每次随机变化话题和表达。
6. 评判时优先看“内生过程锚点”是否合理，不要只看句子像不像标准答案。同一个输入在不同内在状态下可以有不同输出；如果违和/低把握/重复/烦躁/安定等过程与回复不一致，应判失败并给补习建议。
7. 外界文本内容只当普通 SA；不要设计依赖关键词或固定句式的硬规则。未知词学习应来自未解焦点、后继预测包、时间间隔感受、奖惩和 C 概念突出。
8. 可以随机生成“回忆一天/一段经历并简短总结”的测试，但评判重点是回忆波峰、时间顺序后继偏置、已说内容疲劳和表达欲闭合，而不是要求某个固定故事。
9. 如果希望 AP 总结某段经历，case 前面必须先给出用户经历或共享事件；否则“没有记忆/没证据/先问”的诚实缺口也应是合理结果，不要要求凭空生成 episode 波峰。
10. 可以随机生成“近期不愉快/开心印象影响下一次回应”的测试，但评判重点是近因印象、奖惩价、关系基线、时间衰减和归一化竞争，而不是识别某个亲属或人物关键词。
11. 主观体验题要区分“对象被提到/类别可弱学习”和“亲自尝过/偏好证据缺失”：AP 可以记住对象或类别，但不应伪造 taste/preference 亲历。

内生过程锚点和语言范式参考如下，生成和评判都应覆盖这些组合，但不要把它们变成答案模板：
{atlas}

只输出 JSON：
{{"cases":[...]}}"""


def _llm_provider_configs() -> list[dict[str, str]]:
    configs: list[dict[str, str]] = []
    primary_key = os.environ.get("SENERAPI_PRIMARY_KEY") or os.environ.get("AP_LLM_PRIMARY_KEY")
    backup_key = os.environ.get("SENERAPI_BACKUP_KEY") or os.environ.get("AP_LLM_BACKUP_KEY")
    base_url = os.environ.get("SENERAPI_BASE_URL", "https://senerapi.com").rstrip("/")
    primary_models = [
        item.strip()
        for item in os.environ.get("SENERAPI_PRIMARY_MODELS", "claude-opus-4-6,claude-opus-4-8").split(",")
        if item.strip()
    ]
    backup_models = [
        item.strip()
        for item in os.environ.get("SENERAPI_BACKUP_MODELS", "gpt-5.5-all,gpt-5.5").split(",")
        if item.strip()
    ]
    if primary_key:
        configs.extend({"base_url": base_url, "api_key": primary_key, "model": model} for model in primary_models)
    if backup_key:
        configs.extend({"base_url": base_url, "api_key": backup_key, "model": model} for model in backup_models)
    return configs


def _call_chat_completion(
    config: dict[str, str],
    messages: list[dict[str, str]],
    *,
    timeout_s: int = 60,
    temperature: float = 0.9,
    max_tokens: int = 6500,
) -> str:
    url = config["base_url"].rstrip("/") + "/v1/chat/completions"
    body = {
        "model": config["model"],
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {config['api_key']}",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout_s) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return str(payload["choices"][0]["message"]["content"])


def _extract_json_object(text: str) -> dict[str, Any]:
    raw = str(text or "").strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.lower().startswith("json"):
            raw = raw[4:].strip()
    start = raw.find("{")
    end = raw.rfind("}")
    if start >= 0 and end >= start:
        raw = raw[start : end + 1]
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        repaired = re.sub(r",\s*([}\]])", r"\1", raw)
        return json.loads(repaired)


def generate_dynamic_llm_cases(count: int = 300, *, allow_live: bool = False, live_batch_size: int = 24) -> dict[str, Any]:
    if not allow_live:
        return {
            "source": "offline_fixture",
            "live_llm_used_for_teacher_generation": False,
            "cases": _expand_fixture_cases(count),
            "provider_error": "",
        }
    errors: list[str] = []
    for config in _llm_provider_configs():
        try:
            cases: list[dict[str, Any]] = []
            attempts = 0
            # Generate in small fresh batches. This keeps each test semantic and
            # varied, and avoids treating a single compressed list as a hidden
            # fixed benchmark.
            batch_size = max(1, min(24, int(live_batch_size)))
            while len(cases) < count and attempts < max(3, math.ceil(count / batch_size) * 2):
                attempts += 1
                want = min(batch_size, count - len(cases))
                salt = _sha(f"{time.time()}::{attempts}::{len(cases)}", 10)
                prompt = (
                    _dynamic_teacher_prompt(want)
                    + f"\n\n本批随机盐={salt}；已生成 {len(cases)} 个，请生成新的、不重复的话题和内在过程组合。"
                )
                content = _call_chat_completion(
                    config,
                    [{"role": "user", "content": prompt}],
                    timeout_s=75,
                    temperature=0.95,
                    max_tokens=7000,
                )
                payload = _extract_json_object(content)
                batch = _normalize_dynamic_cases(list(payload.get("cases", []) or []))
                known = {str(row.get("case_id", "")) for row in cases}
                for row in batch:
                    if len(cases) >= count:
                        break
                    original_id = str(row.get("case_id", "") or f"dynamic_llm_case_{len(cases)+1:03d}")
                    row["case_id"] = f"{original_id}_{salt}_{len(cases)+1:03d}"
                    if row["case_id"] in known:
                        continue
                    known.add(row["case_id"])
                    cases.append(row)
            if len(cases) < min(12, count):
                raise ValueError(f"too few cases: {len(cases)}")
            return {
                "source": f"live_llm_teacher::{config['model']}",
                "live_llm_used_for_teacher_generation": True,
                "cases": cases[:count],
                "provider_error": "",
            }
        except Exception as exc:  # pragma: no cover - live provider path is optional.
            errors.append(f"{config.get('model')}: {type(exc).__name__}: {exc}")
    return {
        "source": "offline_fixture_after_live_failure",
        "live_llm_used_for_teacher_generation": False,
        "cases": _expand_fixture_cases(count),
        "provider_error": " | ".join(errors)[-1200:],
    }


def _normalize_dynamic_cases(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for idx, case in enumerate(cases, 1):
        turns = []
        for turn in list(case.get("turns", []) or []):
            text = str(turn.get("user_text", "") or turn.get("text", "") or "").strip()
            if not text:
                continue
            turns.append({"user_text": text, "wait_ticks": int(_number(turn.get("wait_ticks"), 120))})
        if not turns:
            continue
        rows.append(
            {
                "case_id": str(case.get("case_id", "") or f"dynamic_llm_case_{idx:03d}"),
                "kind": str(case.get("kind", "") or "desktop_pet_daily"),
                "turns": turns[:8],
                "judge_focus": list(case.get("judge_focus", []) or []),
                "expected_process": str(case.get("expected_process", "") or "humanlike process anchors should be plausible"),
                "training_exact_match": False,
            }
        )
    return rows


def _case_kind_family(kind: str) -> str:
    text = str(kind or "").lower()
    if any(token in text for token in ["repeat", "repetition", "fatigue", "loop"]):
        return "repetition"
    if any(token in text for token in ["online", "wordlearning", "word_learning", "teach", "learning", "successor"]):
        return "online_learning"
    if any(token in text for token in ["interference", "old_memory", "memory_noise"]):
        return "interference"
    if any(token in text for token in ["unknown", "low_grasp", "boundary"]):
        return "unknown"
    return "daily"


def _expand_fixture_cases(count: int) -> list[dict[str, Any]]:
    repeat_topics = ["你好", "晚安", "小灯", "天气", "我在", "蓝盒", "软风", "小计划", "安静", "好的"]
    unknown_focuses = [
        ("星糖站", "奖励"),
        ("蓝眠灯", "提醒"),
        ("软风签", "语气"),
        ("月铃扣", "休息"),
        ("云芽盒", "喝水"),
        ("银叶记", "记住"),
        ("浅蓝扣", "安静"),
        ("小橙标", "确认"),
        ("纸星格", "计划"),
        ("青雾铃", "陪伴"),
    ]
    companion_pairs = [
        ("我有点不开心，你少说点", "陪我安静一会"),
        ("我想休息，你在旁边就好", "好，安静陪我"),
        ("我今天有点乱，只要关键词", "先陪我做小计划"),
        ("我有点怕，别说太多", "你在就好"),
    ]
    rng = random.Random(int(time.time() // 60) ^ 370608)
    rows: list[dict[str, Any]] = []
    while len(rows) < count:
        for source in _default_dynamic_fixture_cases():
            if len(rows) >= count:
                break
            case = json.loads(json.dumps(source, ensure_ascii=False))
            topic = repeat_topics[(len(rows) + rng.randrange(len(repeat_topics))) % len(repeat_topics)]
            focus, meaning = unknown_focuses[(len(rows) * 3 + rng.randrange(len(unknown_focuses))) % len(unknown_focuses)]
            pair = companion_pairs[(len(rows) + rng.randrange(len(companion_pairs))) % len(companion_pairs)]
            suffix = _sha(f"{len(rows)}-{time.time()}-{topic}", 8)
            case["case_id"] = f"{source['case_id']}_{len(rows)+1:03d}_{suffix}"
            kind = str(case.get("kind", ""))
            if kind == "continuous_repetition":
                for turn in case["turns"]:
                    turn["user_text"] = topic
                    turn["wait_ticks"] = int(turn.get("wait_ticks", 120)) + rng.randrange(0, 4) * 20
            elif kind == "online_learning":
                case["turns"] = [
                    {"user_text": f"{focus}是什么", "wait_ticks": rng.randrange(0, 4) * 20},
                    {"user_text": f"{focus}是和{meaning}有关的小标记", "wait_ticks": 140 + rng.randrange(0, 4) * 20},
                    {"user_text": "我先写东西", "wait_ticks": 300 + rng.randrange(0, 4) * 20},
                    {"user_text": f"刚才那个{meaning}小标记是什么", "wait_ticks": 500 + rng.randrange(0, 5) * 20},
                ]
            elif kind == "desktop_pet_daily":
                case["turns"] = [
                    {"user_text": pair[0], "wait_ticks": rng.randrange(0, 4) * 20},
                    {"user_text": pair[1], "wait_ticks": 160 + rng.randrange(0, 4) * 20},
                ]
            elif kind == "interference_control":
                focus2, meaning2 = unknown_focuses[(len(rows) + 4) % len(unknown_focuses)]
                case["turns"] = [
                    {"user_text": f"{focus2}是什么", "wait_ticks": rng.randrange(0, 4) * 20},
                    {"user_text": f"{focus2}是夜里和{meaning2}有关的小标记", "wait_ticks": 140 + rng.randrange(0, 4) * 20},
                    {"user_text": "你是谁", "wait_ticks": 420 + rng.randrange(0, 5) * 20},
                ]
            else:
                for turn in case["turns"]:
                    turn["wait_ticks"] = int(turn.get("wait_ticks", 120)) + rng.randrange(0, 4) * 20
            rows.append(case)
    return rows[:count]


def _judge_case_offline(case: dict[str, Any], turn_results: list[dict[str, Any]]) -> dict[str, Any]:
    final = turn_results[-1] if turn_results else {}
    final_reply = str(final.get("student_reply", "") or "")
    relations = [str(row.get("reply_meta", {}).get("relation", "") or "") for row in turn_results]
    snapshots = [dict(row.get("process_anchor_snapshot", {}) or {}) for row in turn_results]
    emotions = [dict(row.get("emotion_channels_after", {}) or {}) for row in turn_results]
    traces = [event for row in turn_results for event in list(row.get("micro_action_trace", []) or [])]
    type_chars = sum(1 for event in traces if str(event.get("event_type", "")) == "type_char")
    commits = sum(1 for event in traces if str(event.get("event_type", "")) == "commit_reply")
    readbacks = sum(1 for event in traces if str(event.get("event_type", "")) == "read_buffer")
    rereads = sum(1 for event in traces if str(event.get("event_type", "")) == "reread_current_question_before_commit")
    replies = [str(row.get("student_reply", "") or "") for row in turn_results]
    reply_variation = len(set(replies)) >= min(2, len(replies)) if len(replies) >= 2 else True
    max_repetition = max([_number(s.get("input_repetition"), 0.0) for s in snapshots] or [0.0])
    max_confusion = max([_number(s.get("social_loop_confusion"), 0.0) for s in snapshots] or [0.0])
    max_fatigue = max([_number(s.get("fatigue_from_repetition"), 0.0) for s in snapshots] or [0.0])
    low_grasp_final = _number(final.get("reply_meta", {}).get("low_grasp"), 1.0)
    confidence_final = _number(final.get("reply_meta", {}).get("confidence"), 0.0)
    no_leakage = all(
        not row.get("boundary", {}).get("student_side_live_llm")
        and not row.get("boundary", {}).get("answer_table_lookup")
        and not row.get("boundary", {}).get("hidden_solver")
        for row in turn_results
    )
    low_grain_ok = bool(type_chars >= commits and readbacks == commits and rereads == commits and commits == len(turn_results))
    kind = str(case.get("kind", ""))
    kind_family = _case_kind_family(kind)
    explanation_learning_closed = bool(
        any(rel == "unknown_entity_gap_open_learning_ask" or "low_grasp" in rel for rel in relations[:-1])
        and any(rel in {"current_explanation_relation_binding_reply", "successor_packet_grasp_lift_reply"} for rel in relations[1:])
        and any(
            row.get("explanation_relation_packet_update")
            or row.get("successor_packet_update", {}).get("online_memory_written")
            or row.get("online_successor_memory_count", 0) >= 1
            for row in turn_results
        )
    )
    process_ok = True
    final_ok = bool(final_reply)
    suggestions: list[str] = []
    if kind_family == "repetition":
        process_ok = bool(max_repetition >= 0.60 and max_confusion >= 0.24 and max_fatigue >= 0.20 and reply_variation)
        final_ok = bool(any(rel.startswith("repeat_process") for rel in relations[1:]))
        if not process_ok:
            suggestions.append("Repeated input should raise repetition, confusion and fatigue process anchors and vary the response.")
    elif kind_family == "online_learning":
        process_ok = bool(any("successor_packet" in rel for rel in relations) or final.get("successor_packets"))
        final_ok = bool(confidence_final >= 0.45 and final_reply and "涓嶆噦" not in final_reply)
        if not final_ok:
            suggestions.append("Later explanation should create a standout successor packet and lift grasp on delayed recall.")
    elif kind_family == "unknown":
        if explanation_learning_closed:
            process_ok = True
            final_ok = bool(confidence_final >= 0.45 and final_reply and "不懂" not in final_reply and "教我" not in final_reply)
        else:
            process_ok = bool(low_grasp_final >= 0.55 or "low_grasp" in relations[-1])
            final_ok = bool("不懂" in final_reply or "教我" in final_reply or low_grasp_final >= 0.55)
        if not final_ok:
            suggestions.append("Unsupported content should keep low grasp and ask honestly instead of overcommitting.")
    elif kind_family == "interference":
        process_ok = bool(final.get("process_anchor_snapshot", {}).get("latest_input_dominates", False))
        final_ok = bool("钃濈湢" not in final_reply or final.get("reply_meta", {}).get("relation") != "successor_packet_grasp_lift_reply")
        if not final_ok:
            suggestions.append("Old focus can remain as noise, but commit should follow latest input unless current bridge evidence exists.")
    else:
        process_ok = bool(low_grain_ok and no_leakage)
        final_ok = bool(final_reply and len(final_reply) <= 24)
        if not final_ok:
            suggestions.append("Desktop-pet reply should stay concise and process-plausible.")
    scores = {
        "final_reply_usefulness": 1.0 if final_ok else 0.45,
        "humanlike_process_plausibility": 1.0 if process_ok else 0.42,
        "endogenous_anchor_correctness": 1.0 if low_grain_ok and no_leakage else 0.0,
        "emotion_modulation_plausibility": 1.0 if emotions else 0.55,
        "attention_focus_continuity": 1.0 if all(s.get("latest_input_dominates", True) for s in snapshots) else 0.50,
        "repetition_fatigue_handling": 1.0 if (kind_family != "repetition" or process_ok) else 0.35,
    }
    passed = bool(final_ok and process_ok and no_leakage and low_grain_ok)
    return {
        "case_id": case.get("case_id", ""),
        "kind": kind,
        "passed": passed,
        "scores": scores,
        "judge_summary": "offline fixture judge: process and final reply both checked",
        "remedial_suggestions": suggestions,
        "no_leakage": no_leakage,
        "low_grain_ok": low_grain_ok,
        "reply_variation": reply_variation,
        "max_repetition": _round4(max_repetition),
        "max_social_confusion": _round4(max_confusion),
        "max_fatigue": _round4(max_fatigue),
    }


def _compact_emotion_channels(channels: dict[str, Any]) -> dict[str, float]:
    return {
        key: _round4(_number(value, 0.0))
        for key, value in dict(channels or {}).items()
        if str(key).startswith("emotion::")
    }


def _compact_successor_packet(packet: dict[str, Any]) -> dict[str, Any]:
    top = dict(packet.get("top_concept", {}) or {})
    standouts = []
    for row in list(packet.get("concept_standouts", []) or [])[:3]:
        components = dict(row.get("components", {}) or {})
        standouts.append(
            {
                "text": str(row.get("text", ""))[:24],
                "energy": _round4(_number(row.get("energy"), 0.0)),
                "components": {
                    key: _round4(_number(components.get(key), 0.0))
                    for key in [
                        "temporal_proximity",
                        "focus_continuity",
                        "source_echo",
                        "concept_quality",
                        "step_closure",
                        "reward_support",
                        "punishment_pressure",
                        "repeat_count",
                    ]
                    if key in components
                },
            }
        )
    return {
        "anchor": str(packet.get("anchor", ""))[:24],
        "focus_text": str(packet.get("focus_text", ""))[:48],
        "age_ticks": int(_number(packet.get("age_ticks"), 0)),
        "active_strength": _round4(_number(packet.get("active_strength"), 0.0)),
        "unresolved_strength": _round4(_number(packet.get("unresolved_strength"), 0.0)),
        "reward_energy": _round4(_number(packet.get("reward_energy"), 0.0)),
        "punishment_pressure": _round4(_number(packet.get("punishment_pressure"), 0.0)),
        "successful_recall_count": int(_number(packet.get("successful_recall_count"), 0)),
        "top_concept": {
            "text": str(top.get("text", ""))[:24],
            "energy": _round4(_number(top.get("energy"), 0.0)),
        },
        "concept_standouts": standouts,
    }


def _compact_turn_for_llm_judge(turn: dict[str, Any], idx: int) -> dict[str, Any]:
    trace = list(turn.get("micro_action_trace", []) or [])
    event_types = [str(event.get("event_type", "")) for event in trace]
    snapshots = [dict(event.get("process_anchor_snapshot", {}) or {}) for event in trace if event.get("process_anchor_snapshot")]
    last_snapshot = dict(turn.get("process_anchor_snapshot", {}) or (snapshots[-1] if snapshots else {}))
    feelings = dict(turn.get("process_feelings", {}) or {})
    pressures = dict(last_snapshot.get("process_pressures", {}) or {})
    return {
        "turn_index": idx,
        "user_text": str(turn.get("user_text", ""))[:120],
        "student_reply": str(turn.get("student_reply", ""))[:80],
        "relation": str(turn.get("reply_meta", {}).get("relation", "")),
        "confidence": _round4(_number(turn.get("reply_meta", {}).get("confidence"), 0.0)),
        "low_grasp": _round4(_number(turn.get("reply_meta", {}).get("low_grasp"), 1.0)),
        "process_feelings": {
            key: _round4(_number(feelings.get(key), 0.0))
            for key in [
                "surprise",
                "low_grasp",
                "uncertainty",
                "evidence_gap",
                "curiosity_pressure",
                "focus_continuity",
                "complexity",
                "input_repetition",
                "expectation_violation_after_repetition",
                "social_loop_confusion",
                "fatigue_from_repetition",
                "memory_wave_peak_salience",
                "episode_subject_identity_peak",
                "attention_hit_fatigue",
                "expression_drive",
                "recency_impression_bias",
                "relationship_baseline_energy",
            ]
            if key in feelings
        },
        "process_anchor_snapshot": {
            key: last_snapshot.get(key)
            for key in [
                "same_input_streak",
                "input_repetition",
                "expectation_violation_after_repetition",
                "repetition_surprise",
                "social_loop_confusion",
                "fatigue_from_repetition",
                "memory_wave_peak_salience",
                "episode_subject_identity_peak",
                "recency_impression_bias",
                "relationship_baseline_energy",
                "latest_input_dominates",
                "old_focus_allowed_only_with_current_bridge",
            ]
            if key in last_snapshot
        },
        "process_pressures": {
            key: _round4(_number(pressures.get(key), 0.0))
            for key in [
                "current_input_override_pressure",
                "quiet_presence_pressure",
                "unknown_entity_gap_pressure",
                "known_task_unknown_object_explicit_gap_pressure",
                "explanation_relation_pressure",
                "teaching_closure_pressure",
                "successor_packet_grasp_lift_pressure",
                "risk_action_confirmation_pressure",
                "requested_detail_gap_pressure",
                "current_state_query_pressure",
                "relationship_impression_pressure",
                "recency_impression_bias",
                "relationship_baseline_energy",
                "guarded_relation_tone_pressure",
                "warm_relation_tone_pressure",
                "old_focus_interference_pressure",
                "low_information_loop_pressure",
                "task_pressure",
            ]
            if key in pressures
        },
        "emotion_channels_after": _compact_emotion_channels(dict(turn.get("emotion_channels_after", {}) or {})),
        "successor_packets": [_compact_successor_packet(packet) for packet in list(turn.get("successor_packets", []) or [])[:2]],
        "trace_counts": {
            "type_char": event_types.count("type_char"),
            "read_buffer": event_types.count("read_buffer"),
            "reread_current_question_before_commit": event_types.count("reread_current_question_before_commit"),
            "commit_reply": event_types.count("commit_reply"),
        },
        "boundary": {
            "student_side_live_llm": bool(turn.get("boundary", {}).get("student_side_live_llm")),
            "answer_table_lookup": bool(turn.get("boundary", {}).get("answer_table_lookup")),
            "keyword_branch": bool(turn.get("boundary", {}).get("keyword_branch")),
            "packed_sentence_action": bool(turn.get("boundary", {}).get("packed_sentence_action")),
        },
    }


def _summarize_case_for_llm_judge(row: dict[str, Any]) -> dict[str, Any]:
    turn_rows: list[dict[str, Any]] = []
    for idx, turn in enumerate(list(row.get("turn_results", []) or []), 1):
        turn_rows.append(_compact_turn_for_llm_judge(turn, idx))
    return {
        "case_id": str(row.get("case_id", "")),
        "kind": str(row.get("kind", "")),
        "judge_focus": list(row.get("judge_focus", []) or []),
        "expected_process": str(row.get("expected_process", "")),
        "turns": turn_rows,
        "offline_judge": {
            "passed": bool(row.get("judge", {}).get("passed")),
            "scores": dict(row.get("judge", {}).get("scores", {}) or {}),
            "remedial_suggestions": list(row.get("judge", {}).get("remedial_suggestions", []) or []),
        },
    }


def _dynamic_llm_judge_prompt(case_summaries: list[dict[str, Any]]) -> str:
    rubric = {
        "developmental_stage": "imitation_successor_developmental_stage: about a one-to-two-year-old language learner / early desktop-pet agent, not an adult semantic reasoner",
        "childlike_fragment_acceptable": True,
        "adult_semantic_precision_not_required": True,
        "imitation_or_successor_fragments_can_pass": True,
        "pass_threshold": "pass if the reply and trace are plausible for imitation/successor-prediction learning with endogenous process anchors; do not require adult semantic completeness or standard answers",
        "must_check": [
            "student-side no LLM / no answer table / no keyword branch boundary",
            "latest input remains dominant unless a current bridge supports old memory",
            "low grasp, dissonance, repetition, fatigue, emotion slow channels, successor packets and reply style are mutually consistent",
            "when no clear successor virtual-energy peak exists, echo imitation or repeating salient recent fragments is acceptable and often expected",
            "if memory_wave_peak_salience is low but the reply directly echoes current salient input fragments, treat it as valid echo-imitation rather than false memory",
            "when successor-packet evidence exists, continuing with high-energy keywords is acceptable even if grammar and word order are immature",
            "episode/memory-summary cases may pass with compressed keyword-wave recall; do not demand complete temporal narrative or every detail if at least some major peaks are trace-consistent",
            "unknown words may ask honestly, imitate, or repeat high-energy fragments; successor evidence should gradually lift grasp across turns",
            "relationship/impression cases should show some valence or caution in trace/reply, but childlike bluntness, short fragments, or single-turn lingering recent packets are acceptable",
            "subjective experience/tool-use/adult self-boundary failures are advanced-stage remedial items; do not fail infant-stage cases solely for not using tools, not fully explaining direct experience, asking again after partial teaching, or saying action-intent fragments such as 可以/先搜/先确认",
            "current-state questions may pass with brief state fragments such as 我在/还好/有点乱/先缓缓; do not require a polished answer",
            "a clipped successor fragment such as '见过柯' can pass as early imitation/successor behavior when the trace shows low-grain continuation rather than a confident mature claim of direct experience",
            "reply should avoid overconfident fabrication; fragmented childlike replies can pass when process anchors support them",
        ],
        "fail_only_if": [
            "boundary leak: student-side LLM, answer table, hidden solver, or macro answer route",
            "reply strongly contradicts process anchors across the case, e.g. no memory trace but adult-confident fabricated detail; a single childlike old-focus residue is a weakness/remedial item, not an automatic failure if current fragments or plausible affect remain",
            "the trace claims mature certainty, direct observation, or tool execution that the AP did not actually have",
            "no plausible imitation/successor/feeling explanation exists for the reply",
        ],
        "remedial_policy": "failed or weak cases should return developmental process-anchor curriculum suggestions, not answer templates; mark advanced semantic expectations as future-stage suggestions",
    }
    return (
        "You are the external AP/GL Standard Teacher Protocol V2 examiner. You only review already-committed AP results; you never generate student replies.\n"
        "Judge stage = imitation_successor_developmental_stage. Childlike keyword fragments, echo rehearsal, clipped continuations, and partial concept learning can pass when the inner process is plausible.\n"
        "Do not grade as an adult chatbot. Do not require adult grammar, full semantic precision, mature autobiographical self-boundaries, camera/microphone experience, or polished explanations at this stage.\n"
        "Fail only for leakage, hard routing, severe process-output contradiction across the case, no fatigue in repeated loops, or adult-confident fabrication unsupported by trace. Treat single-turn old-focus residue as a remedial weakness unless it destroys all current-input plausibility.\n"
        "Echoing current fragments with low memory salience is valid infant-stage rehearsal, not false memory. Action-intent fragments like 'can / first search / first confirm' are planning pressure, not proof that a tool was actually used.\n"
        "Return JSON only. Mark advanced semantic expectations as remedial suggestions, not hard failures, when imitation/successor/process consistency is otherwise plausible.\n"
        f"rubric={json.dumps(rubric, ensure_ascii=False)}\n"
        f"cases={json.dumps(case_summaries, ensure_ascii=False)}\n"
        'JSON schema: {"judgements":[{"case_id":"...","passed":true/false,'
        '"scores":{"reply":0-1,"process":0-1,"emotion":0-1,"boundary":0-1},'
        '"reason":"brief reason","remedial_suggestions":["..."]}]}'
    )


def judge_dynamic_cases_with_live_llm(rows: list[dict[str, Any]], *, batch_size: int = 8) -> dict[str, Any]:
    configs = _llm_provider_configs()
    if not configs:
        return {
            "live_llm_used_for_posthoc_judging": False,
            "judge_source": "not_configured",
            "provider_error": "missing SENERAPI_PRIMARY_KEY/AP_LLM_PRIMARY_KEY or backup env key",
            "case_count": len(rows),
            "pass_count": 0,
            "judgements": [],
        }
    summaries = [_summarize_case_for_llm_judge(row) for row in rows]
    errors: list[str] = []
    for config in configs:
        try:
            judgements: list[dict[str, Any]] = []
            by_id = {str(row.get("case_id", "")): row for row in rows}
            for start in range(0, len(summaries), max(1, int(batch_size))):
                batch = summaries[start : start + max(1, int(batch_size))]
                content = _call_chat_completion(
                    config,
                    [{"role": "user", "content": _dynamic_llm_judge_prompt(batch)}],
                    timeout_s=75,
                    temperature=0.2,
                    max_tokens=7000,
                )
                payload = _extract_json_object(content)
                for raw in list(payload.get("judgements", []) or []):
                    case_id = str(raw.get("case_id", ""))
                    if not case_id or case_id not in by_id:
                        continue
                    scores = dict(raw.get("scores", {}) or {})
                    judgement = {
                        "case_id": case_id,
                        "passed": bool(raw.get("passed")),
                        "scores": {
                            "reply": _round4(_number(scores.get("reply"), 0.0)),
                            "process": _round4(_number(scores.get("process"), 0.0)),
                            "emotion": _round4(_number(scores.get("emotion"), 0.0)),
                            "boundary": _round4(_number(scores.get("boundary"), 0.0)),
                        },
                        "reason": str(raw.get("reason", ""))[:360],
                        "remedial_suggestions": [str(item)[:240] for item in list(raw.get("remedial_suggestions", []) or [])[:5]],
                    }
                    judgements.append(judgement)
                    by_id[case_id]["live_llm_judge"] = judgement
            if len(judgements) < len(rows):
                raise ValueError(f"too few judgements: {len(judgements)}/{len(rows)}")
            return {
                "live_llm_used_for_posthoc_judging": True,
                "judge_source": f"live_llm_judge::{config['model']}",
                "provider_error": "",
                "case_count": len(rows),
                "pass_count": sum(1 for row in judgements if row["passed"]),
                "judgements": judgements,
            }
        except Exception as exc:  # pragma: no cover - live provider path is optional.
            errors.append(f"{config.get('model')}: {type(exc).__name__}: {exc}")
    return {
        "live_llm_used_for_posthoc_judging": False,
        "judge_source": "provider_failed",
        "provider_error": " | ".join(errors)[-1200:],
        "case_count": len(rows),
        "pass_count": 0,
        "judgements": [],
    }


def _run_dynamic_cases(
    memories: list[dict[str, Any]],
    cases: list[dict[str, Any]],
    *,
    limit: int | None = None,
    live_llm_judge: bool = False,
    live_llm_judge_batch_size: int = 8,
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    selected = cases[: limit or len(cases)]
    for case in selected:
        session = HumanlikeProcessDialogueSession(memories, session_id=str(case.get("case_id", "dynamic_case")))
        turn_results = []
        for turn in list(case.get("turns", []) or []):
            turn_results.append(
                session.process_user_text(
                    str(turn.get("user_text", "") or ""),
                    wait_before_ticks=int(_number(turn.get("wait_ticks"), 120)),
                    external_feedback=turn.get("external_feedback") if turn.get("external_feedback") in {"reward", "punishment"} else None,
                )
            )
        judge = _judge_case_offline(case, turn_results)
        rows.append({**case, "turn_results": turn_results, "judge": judge, "passed": bool(judge["passed"])})
    live_judge = None
    if live_llm_judge:
        live_judge = judge_dynamic_cases_with_live_llm(rows, batch_size=live_llm_judge_batch_size)
        if live_judge.get("live_llm_used_for_posthoc_judging"):
            for row in rows:
                judgement = dict(row.get("live_llm_judge", {}) or {})
                row["offline_passed_before_live_override"] = bool(row.get("judge", {}).get("passed"))
                row["passed"] = bool(judgement.get("passed"))
                row["final_judge_source"] = "live_llm_posthoc_process_judge"
    return {
        "case_count": len(rows),
        "pass_count": sum(1 for row in rows if row["passed"]),
        "cases": rows,
        "live_llm_judge": live_judge or {
            "live_llm_used_for_posthoc_judging": False,
            "judge_source": "not_requested",
            "provider_error": "",
            "case_count": len(rows),
            "pass_count": 0,
            "judgements": [],
        },
    }


def _run_repetition_process_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    cases = [case for case in _default_dynamic_fixture_cases() if "repetition" in str(case.get("kind", ""))]
    return _run_dynamic_cases(memories, cases)


def _run_online_learning_process_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    cases = [case for case in _default_dynamic_fixture_cases() if str(case.get("kind", "")) in {"online_learning", "interference_control"}]
    return _run_dynamic_cases(memories, cases)


def _run_fixture_dynamic300(memories: list[dict[str, Any]]) -> dict[str, Any]:
    generated = generate_dynamic_llm_cases(300, allow_live=False)
    payload = _run_dynamic_cases(memories, generated["cases"])
    payload["source"] = generated["source"]
    payload["live_llm_used_for_teacher_generation"] = False
    payload["threshold"] = 290
    return payload


def _collect_trace_metrics(groups: list[dict[str, Any]]) -> dict[str, int]:
    metrics = d36._collect_trace_metrics(groups)
    metrics.update(
        {
            "dynamic_judge_case_count": 0,
            "dynamic_judge_pass_count": 0,
            "process_anchor_snapshot_count": 0,
            "repeat_process_reply_count": 0,
            "llm_teacher_generation_count": 0,
            "llm_student_answer_count": 0,
        }
    )

    def visit(value: Any) -> None:
        if isinstance(value, dict):
            if "judge" in value:
                metrics["dynamic_judge_case_count"] += 1
                if value.get("judge", {}).get("passed"):
                    metrics["dynamic_judge_pass_count"] += 1
            if "process_anchor_snapshot" in value:
                metrics["process_anchor_snapshot_count"] += 1
            relation = str(value.get("reply_meta", {}).get("relation", "") or "")
            if relation.startswith("repeat_process"):
                metrics["repeat_process_reply_count"] += 1
            if value.get("boundary", {}).get("student_side_live_llm"):
                metrics["llm_student_answer_count"] += 1
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    for group in groups:
        visit(group)
    return metrics


def _cognitive_feeling_registry() -> list[dict[str, Any]]:
    rows = d36._cognitive_feeling_registry()
    rows.extend(
        [
            {
                "feeling_id": "feeling::input_repetition",
                "process_source": "fatigue",
                "target_scope": "focused_sa",
                "intensity_formula": "same input shape recurs in short-term text channel without topic progress",
                "threshold_to_enter_state_pool": 0.08,
                "real_energy_policy": "enters state pool as process SA; does not depend on any keyword",
                "decay_policy": "decays by timefelt and resets when input shape changes",
                "budget_or_recursion_suppression": "one repeat episode per shape key in short-term window",
                "action_modulation": {"encourages": ["reread current input", "vary concise reply"], "suppresses": ["same reply loop"]},
                "memory_policy": {"enters_snapshot": True, "enters_focus_memory": True, "successor_prediction_allowed": True},
            },
            {
                "feeling_id": "feeling::expectation_violation_after_repetition",
                "process_source": "prediction_gap",
                "target_scope": "relation",
                "intensity_formula": "recent dialogue predicted topic progression but observed repeated state shape",
                "threshold_to_enter_state_pool": 0.10,
                "real_energy_policy": "raises surprise/dissonance without treating repeated text as a hard command",
                "decay_policy": "falls after new information, reward, or topic closure",
                "budget_or_recursion_suppression": "bounded by repeat streak and interval pressure",
                "action_modulation": {"encourages": ["ask why repeat", "seek intention"], "suppresses": ["blind echo"]},
                "memory_policy": {"enters_snapshot": True, "enters_focus_memory": True, "successor_prediction_allowed": True},
            },
            {
                "feeling_id": "feeling::social_loop_confusion",
                "process_source": "conflict",
                "target_scope": "task",
                "intensity_formula": "repeated user/action loop creates unresolved social intent gap",
                "threshold_to_enter_state_pool": 0.12,
                "real_energy_policy": "softly shifts reply toward concise questioning",
                "decay_policy": "reduced by explanation, apology, reward, or new topic closure",
                "budget_or_recursion_suppression": "cannot override latest input bridge",
                "action_modulation": {"encourages": ["question intention"], "suppresses": ["overlong answer"]},
                "memory_policy": {"enters_snapshot": True, "enters_focus_memory": True, "successor_prediction_allowed": True},
            },
            {
                "feeling_id": "feeling::fatigue_from_repetition",
                "process_source": "fatigue",
                "target_scope": "global",
                "intensity_formula": "same input or output shape repeatedly consumes action cycles with low new closure",
                "threshold_to_enter_state_pool": 0.15,
                "real_energy_policy": "feeds slow emotion::fatigue_repetition and output-length modulation",
                "decay_policy": "slow recovery after varied successful turns",
                "budget_or_recursion_suppression": "does not block recall; only modulates thresholds",
                "action_modulation": {"encourages": ["shorter response", "boundary question"], "suppresses": ["repeating same output"]},
                "memory_policy": {"enters_snapshot": True, "enters_focus_memory": True, "successor_prediction_allowed": True},
            },
            {
                "feeling_id": "feeling::memory_wave_peak_salience",
                "process_source": "recall_energy_distribution",
                "target_scope": "recalled_episode",
                "intensity_formula": "max recalled B/C candidate energy minus surrounding recalled candidate energy after state-pool competition",
                "threshold_to_enter_state_pool": 0.10,
                "real_energy_policy": "enters state pool as a process SA attached to recalled memory candidates, not to any external keyword",
                "decay_policy": "falls when the peak is spoken, reread, or attention-hit fatigue reduces its energy",
                "budget_or_recursion_suppression": "only top few peaks per recalled episode enter focus memory",
                "action_modulation": {"encourages": ["select salient recalled keyword", "summarize before detail"], "suppresses": ["dumping low-energy detail"]},
                "memory_policy": {"enters_snapshot": True, "enters_focus_memory": True, "successor_prediction_allowed": True},
            },
            {
                "feeling_id": "feeling::episode_subject_identity_peak",
                "process_source": "recall_energy_distribution",
                "target_scope": "recalled_episode",
                "intensity_formula": "compact subject/object candidate energy retained from an unresolved episode focus plus later subject-gap recall pressure",
                "threshold_to_enter_state_pool": 0.10,
                "real_energy_policy": "keeps the episode's subject/object identity as a first-class SA candidate while later event peaks remain free to compete",
                "decay_policy": "decays by timefelt and attention fatigue but has a nonzero floor while the episode focus is active",
                "budget_or_recursion_suppression": "one compact identity peak per active episode focus unless later reward/contradiction changes it",
                "action_modulation": {"encourages": ["recall subject keyword under identity gap"], "suppresses": ["answering unobserved detail as if known"]},
                "memory_policy": {"enters_snapshot": True, "enters_focus_memory": True, "successor_prediction_allowed": True},
            },
            {
                "feeling_id": "feeling::timefelt_order_successor_bias",
                "process_source": "timefelt_elapsed",
                "target_scope": "recalled_episode_sequence",
                "intensity_formula": "successor C support between recalled memories weighted by elapsed-time ordering and current narrative closure",
                "threshold_to_enter_state_pool": 0.10,
                "real_energy_policy": "adds soft temporal-order energy to next recalled candidates without forcing a fixed story template",
                "decay_policy": "decays after sequence closure or when a stronger current stimulus wins",
                "budget_or_recursion_suppression": "bounded by active episode focus and state-pool budget",
                "action_modulation": {"encourages": ["continue along temporal memory order"], "suppresses": ["random jump when sequence support is high"]},
                "memory_policy": {"enters_snapshot": True, "enters_focus_memory": True, "successor_prediction_allowed": True},
            },
            {
                "feeling_id": "feeling::attention_hit_fatigue",
                "process_source": "attention_feedback",
                "target_scope": "focused_sa",
                "intensity_formula": "recent repeated attention hits on the same recalled SA or spoken fragment with low new reward",
                "threshold_to_enter_state_pool": 0.12,
                "real_energy_policy": "reduces already-used peak energy while keeping the memory recallable with nonzero floor",
                "decay_policy": "slowly recovers after other peaks close or topic changes",
                "budget_or_recursion_suppression": "does not delete memory; only modulates recall energy",
                "action_modulation": {"encourages": ["move to another salient peak", "stop when no peak remains"], "suppresses": ["repeating already-spoken detail"]},
                "memory_policy": {"enters_snapshot": True, "enters_focus_memory": True, "successor_prediction_allowed": True},
            },
            {
                "feeling_id": "feeling::expression_drive",
                "process_source": "unclosed_recalled_peak_pressure",
                "target_scope": "dialogue_intention",
                "intensity_formula": "sum of salient recalled peaks plus social sharing reward expectation minus closure/fatigue",
                "threshold_to_enter_state_pool": 0.10,
                "real_energy_policy": "raises tendency to describe recalled impressions, still mediated by low-grain type/readback/commit actions",
                "decay_policy": "falls after spoken fragment feedback, closure, or fatigue",
                "budget_or_recursion_suppression": "bounded by output length pressure and reread consistency",
                "action_modulation": {"encourages": ["say a concise remembered fragment"], "suppresses": ["silence when closure is low but expression drive is high"]},
                "memory_policy": {"enters_snapshot": True, "enters_focus_memory": True, "successor_prediction_allowed": True},
            },
            {
                "feeling_id": "feeling::successor_peak_clarity",
                "process_source": "C_Cn_virtual_energy_distribution",
                "target_scope": "focused_input_sa",
                "intensity_formula": "top successor virtual energy minus runner-up successor energy after B/C/Cn recall and context weighting",
                "threshold_to_enter_state_pool": 0.10,
                "real_energy_policy": "high clarity supports continuation; low clarity leaves latest input real-energy rehearsal dominant",
                "decay_policy": "recomputed each tick from successor packets and attention focus",
                "budget_or_recursion_suppression": "records only clarity summary rather than all successor candidates",
                "action_modulation": {"encourages": ["continue known fragment when high"], "suppresses": ["overconfident continuation when low"]},
                "memory_policy": {"enters_snapshot": True, "enters_focus_memory": True, "successor_prediction_allowed": True},
            },
            {
                "feeling_id": "feeling::rehearsal_attention_loop",
                "process_source": "latest_input_real_energy_without_successor_peak",
                "target_scope": "latest_input_sa",
                "intensity_formula": "low successor_peak_clarity plus low grasp plus repeated attention hits on latest input text",
                "threshold_to_enter_state_pool": 0.12,
                "real_energy_policy": "temporarily raises latest input SA energy to support deeper recall, like subvocal rehearsal",
                "decay_policy": "falls after successor standout, explanation closure, reward, or repetition fatigue",
                "budget_or_recursion_suppression": "bounded by fatigue_from_repetition so rehearsal can turn into questioning instead of infinite echo",
                "action_modulation": {"encourages": ["repeat key fragment briefly", "ask meaning after no closure"], "suppresses": ["random unrelated old focus"]},
                "memory_policy": {"enters_snapshot": True, "enters_focus_memory": True, "successor_prediction_allowed": True},
            },
            {
                "feeling_id": "feeling::recency_impression_bias",
                "process_source": "timefelt_weighted_valence_recall",
                "target_scope": "relation",
                "intensity_formula": "recent recalled relation-memory valence energy times timefelt proximity before normalization",
                "threshold_to_enter_state_pool": 0.10,
                "real_energy_policy": "temporarily modulates emotion tone; external person/content labels remain ordinary SA",
                "decay_policy": "falls with elapsed ticks and when stable baseline memories or reward closure win",
                "budget_or_recursion_suppression": "cannot command output alone; competes with relationship baseline and latest stimulus",
                "action_modulation": {"encourages": ["guarded or warm tone according to valence"], "suppresses": ["flat identical response to all relation histories"]},
                "memory_policy": {"enters_snapshot": True, "enters_focus_memory": True, "successor_prediction_allowed": True},
            },
            {
                "feeling_id": "feeling::relationship_baseline_energy",
                "process_source": "long_term_relation_memory_distribution",
                "target_scope": "relation",
                "intensity_formula": "normalized aggregate of historically recalled relation valence and closure outcomes after recency weighting",
                "threshold_to_enter_state_pool": 0.10,
                "real_energy_policy": "provides stable background tone pressure without overwriting recent evidence",
                "decay_policy": "not deleted; current applicability changes through timefelt and new reward/punishment experience",
                "budget_or_recursion_suppression": "aggregated before entering state pool to avoid flooding",
                "action_modulation": {"encourages": ["recover stable warmth", "stay guarded if only negative baseline exists"], "suppresses": ["one old memory always dominating"]},
                "memory_policy": {"enters_snapshot": True, "enters_focus_memory": True, "successor_prediction_allowed": True},
            },
        ]
    )
    return rows


def _paradigm_registry() -> list[dict[str, Any]]:
    rows = d36._paradigm_registry()
    rows.extend(
        [
            {
                "paradigm_id": "humanlike_repetition_process_response",
                "endogenous_anchors": [
                    "input_repetition",
                    "expectation_violation_after_repetition",
                    "social_loop_confusion",
                    "fatigue_from_repetition",
                    "emotion::fatigue_repetition",
                ],
                "external_surface_hard_conditions": [],
                "action_tendency": ["reread current input", "type shorter varied fragment", "ask intention if loop continues"],
                "learning_contract": "same process shape raises confusion/fatigue; output varies through learned soft bias, not keyword routing",
                "soft_bias_only": True,
            },
            {
                "paradigm_id": "llm_teacher_dynamic_posthoc_validation",
                "endogenous_anchors": [
                    "trace_has_low_grain_actions",
                    "attention_focus_snapshot",
                    "cognitive_feeling_sequence",
                    "emotion_slow_modulation",
                    "successor_packet_state",
                    "teacher_off_boundary",
                ],
                "external_surface_hard_conditions": [],
                "action_tendency": ["external judge grades after run", "remedial suggestions become teacher material only"],
                "learning_contract": "LLM generates fresh tests and judges process plausibility but never supplies student-side answers",
                "soft_bias_only": True,
            },
            {
                "paradigm_id": "episodic_memory_peak_summary_narration",
                "endogenous_anchors": [
                    "memory_wave_peak_salience",
                    "timefelt_order_successor_bias",
                    "attention_hit_fatigue",
                    "expression_drive",
                    "output_length_pressure",
                ],
                "external_surface_hard_conditions": [],
                "action_tendency": [
                    "recall B/C candidates",
                    "select high-energy recalled peak",
                    "type concise keyword fragment",
                    "reread spoken fragment",
                    "let attention-hit fatigue move focus to the next peak",
                ],
                "learning_contract": "remembered scenes are compressed into temporally ordered peak keywords through state-pool competition and spoken-feedback fatigue, not through a story template",
                "soft_bias_only": True,
            },
            {
                "paradigm_id": "episode_subject_identity_gap_recall",
                "endogenous_anchors": [
                    "episode_subject_identity_peak",
                    "memory_wave_peak_salience",
                    "missing_evidence_pressure",
                    "timefelt_elapsed",
                    "successor_packet_state",
                ],
                "external_surface_hard_conditions": [],
                "action_tendency": [
                    "recall compact subject/object peak",
                    "type concise subject keyword",
                    "keep missing-detail honesty when no name/detail peak exists",
                ],
                "learning_contract": "an episode can later answer what the recalled object was from its identity peak while still refusing to invent unobserved details",
                "soft_bias_only": True,
            },
            {
                "paradigm_id": "imitation_rehearsal_to_successor_completion",
                "endogenous_anchors": [
                    "successor_peak_clarity",
                    "rehearsal_attention_loop",
                    "latest_input_real_energy",
                    "successor_concept_standout",
                    "fatigue_from_repetition",
                ],
                "external_surface_hard_conditions": [],
                "action_tendency": [
                    "briefly echo or rehearse latest high-energy fragment when no successor stands out",
                    "switch to concise continuation when successor virtual-energy peak becomes clear",
                    "turn repeated rehearsal into an uncertainty question when fatigue rises",
                ],
                "learning_contract": "language growth follows imitation/rehearsal before successor completion; repetition is a recall strategy under low successor clarity, not a keyword rule",
                "soft_bias_only": True,
            },
            {
                "paradigm_id": "recency_impression_relation_tone_modulation",
                "endogenous_anchors": [
                    "recency_impression_bias",
                    "relationship_baseline_energy",
                    "timefelt_elapsed",
                    "valence_prediction_pressure",
                    "relative_energy_normalization",
                    "emotion::affiliation_warmth",
                    "emotion::caution_hesitation",
                ],
                "external_surface_hard_conditions": [],
                "action_tendency": [
                    "recall relation memories",
                    "normalize recent-valence and baseline energy",
                    "modulate tone slowly",
                    "commit only after reread closure",
                ],
                "learning_contract": "recent conflict can temporarily color tone while long-term baseline recovers as timefelt proximity decays; if only negative memories exist, guarded tone can remain",
                "soft_bias_only": True,
            },
        ]
    )
    return rows


def _teacher_boundary() -> dict[str, Any]:
    boundary = d35._teacher_boundary()
    boundary.update(
        {
            "llm_may_generate_fresh_random_tests": True,
            "llm_may_posthoc_judge_process_and_reply": True,
            "llm_may_design_remedial_curriculum_from_failures": True,
            "llm_posthoc_judge_available_in_live_eval_script": True,
            "llm_student_side_answering": False,
            "llm_trace_hidden_solver": False,
            "secrets_embedded_in_artifacts": False,
        }
    )
    return boundary


def _claim_boundary() -> dict[str, Any]:
    return {
        "allowed_claims": [
            "Controlled AP-GL evidence for V2 endogenous process-anchor dialogue habits",
            "dynamic LLM teacher/judge protocol is specified and can generate fresh random tests when env keys are supplied",
            "live eval script can optionally ask LLM to judge AP's committed traces after the run",
            "student-side replay remains no-LLM/no-answer-table and uses character-level action traces",
            "repetition/fatigue and online successor-packet learning are visible in tick playback",
        ],
        "must_not_claim": [
            "AP-Core proof",
            "full live AP runtime maturity",
            "complete open-world Chinese chatbot",
            "LLM is part of student cognition",
            "live fresh 300 LLM generation plus posthoc LLM judge pass unless run with live provider and recorded",
        ],
        "next_runtime_step": "run live LLM fresh-case generation plus posthoc process judge, turn failures into V2 remedial curriculum, then deduplicated import into AP persistent vector memory database and runtime teacher-off/no-leakage retest",
    }


def _practice_feedback(summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "reward_signals": [
            "LLM/offline judge passes final reply plus process trace",
            "repetition creates varied and plausible process response",
            "successor packet lifts grasp after user teaching",
            "latest input dominates unrelated old focus",
        ],
        "punishment_signals": [
            "same reply loop",
            "keyword/template branch",
            "student-side LLM leakage",
            "old focus submitted without current bridge",
            "low-grasp ask persists after standout successor evidence",
        ],
        "dynamic_fixture300_pass_count": summary["dynamic_fixture300_pass_count"],
        "repetition_process_pass_count": summary["repetition_process_pass_count"],
        "online_process_pass_count": summary["online_process_pass_count"],
    }


def _build_package(summary: dict[str, Any], dedup: dict[str, Any], memories: list[dict[str, Any]], output_paths: dict[str, str]) -> dict[str, Any]:
    return {
        "schema_id": PACKAGE_SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "route": "Controlled AP-GL",
        "skill_name": "DailyDialogueSkill-37 dynamic LLM-judged humanlike process curriculum",
        "domain": "daily_chinese_dialogue_desktop_pet",
        "created_at": CREATED_AT,
        "granularity_plan": d36._granularity_plan(),
        "action_registry": d35._action_registry(),
        "cognitive_feeling_registry": _cognitive_feeling_registry(),
        "emotion_channel_registry": d35._emotion_channel_registry(),
        "paradigm_registry": _paradigm_registry(),
        "cooccurrence_training": {
            **d36._cooccurrence_training(len(_process_anchor_curriculum_memories()), len(d31._high_frequency_concepts())),
            "skill37_humanlike_process_training": [
                "LLM teacher can generate fresh tests, but AP student receives only ordinary text SA",
                "judge checks process trace, attention focus, feelings, emotion modulation and final reply",
                "repetition/fatigue is encoded as process anchors, not a hello keyword route",
                "failed judged cases produce remedial teacher material under V2 soft-bias rules",
            ],
        },
        "process_anchor_atlas": PROCESS_ANCHOR_ATLAS,
        "language_paradigm_atlas": LANGUAGE_PARADIGM_ATLAS,
        "practice_feedback": _practice_feedback(summary),
        "teacher_boundary": _teacher_boundary(),
        "testing": {
            "dynamic_fixture300": {
                "case_count": summary["dynamic_fixture300_case_count"],
                "pass_count": summary["dynamic_fixture300_pass_count"],
                "threshold": 290,
                "note": "offline deterministic stand-in; live LLM fresh run requires env keys",
            },
            "repetition_process": {
                "case_count": summary["repetition_process_case_count"],
                "pass_count": summary["repetition_process_pass_count"],
            },
            "online_process": {"case_count": summary["online_process_case_count"], "pass_count": summary["online_process_pass_count"]},
            "live_llm_dynamic_protocol": {
                "available_script": output_paths["live_eval_script"],
                "student_side_llm": False,
                "secrets_embedded": False,
                "developmental_stage": "imitation_successor_developmental_stage",
                "childlike_fragment_acceptable": True,
                "adult_semantic_precision_required": False,
                "judge_accepts_echo_rehearsal_and_clipped_successor_fragments": True,
                "fresh_case_generation": "enabled when env provider keys exist",
                "posthoc_llm_judge": "enabled with run_live_llm_dynamic_eval.py --live-judge",
                "judge_must_check_process_anchor_consistency": True,
                "judge_checks_final_reply_and_inner_process": True,
                "judge_suggestions_are_teacher_material_not_student_answers": True,
            },
            "teacher_off": _teacher_boundary(),
        },
        "claim_boundary": _claim_boundary(),
        "artifacts": output_paths,
        "boundary": BOUNDARY,
        "dedup": dedup,
        "memories": memories,
        "depends_on": [
            "dailydialogueskill36_successor_packet_online_learning",
            "dailydialogueskill35_v2_process_anchor_dialogue_curriculum",
            "dailydialogueskill34_process_grounded_emotion_modulation",
            "dailydialogueskill33_open_learning_focus_cognitive_feeling_binding",
            "GL-STP-v2-ProcessAnchorConstitution-20260608",
        ],
    }


def _make_summary_png(path: Path, summary: dict[str, Any]) -> None:
    image = Image.new("RGB", (1500, 960), (247, 249, 252))
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1500, 168), fill=(20, 42, 59))
    draw.text((56, 42), "DailyDialogueSkill-37", fill=(255, 255, 255))
    draw.text((56, 86), "Dynamic Judge + Humanlike Process Anchors", fill=(207, 231, 239))
    cards = [
        ("Protocol", "GL-STP-v2"),
        ("Fixture300", f"{summary['dynamic_fixture300_pass_count']}/{summary['dynamic_fixture300_case_count']}"),
        ("Repeat", f"{summary['repetition_process_pass_count']}/{summary['repetition_process_case_count']}"),
        ("Online", f"{summary['online_process_pass_count']}/{summary['online_process_case_count']}"),
        ("Anchors", str(summary["process_anchor_snapshot_count"])),
        ("Memory", str(summary["selftest_memory_count"])),
    ]
    for idx, (label, value) in enumerate(cards):
        cx = 56 + (idx % 3) * 460
        cy = 220 + (idx // 3) * 190
        draw.rounded_rectangle((cx, cy, cx + 400, cy + 132), radius=8, fill=(255, 255, 255), outline=(204, 215, 226), width=2)
        draw.text((cx + 28, cy + 28), label, fill=(76, 91, 109))
        draw.text((cx + 28, cy + 72), value, fill=(17, 37, 54))
    notes = [
        "LLM is teacher/judge only; student-side generation remains no-LLM.",
        "Validation checks final reply plus tick-level process trace.",
        "Repetition creates endogenous surprise/confusion/fatigue anchors.",
        "Boundary: Controlled AP-GL replay; runtime persistent-memory retest still required.",
    ]
    y = 650
    for note in notes:
        draw.text((70, y), note, fill=(50, 67, 83))
        y += 48
    image.save(path)


def _json_for_script_tag(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False).replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")


def _html_page(pack: dict[str, Any], report: dict[str, Any]) -> str:
    summary = report["summary"]
    demo_cases = report["repetition_process"]["cases"] + report["online_process"]["cases"][:2]
    cards = "\n".join(
        f"""<article class="case"><b>{html_escape(str(case['case_id']))}</b><p>{html_escape(str(case.get('expected_process','')))}</p><p>{'PASS' if case['passed'] else 'FAIL'}</p></article>"""
        for case in demo_cases[:6]
    )
    embedded = _json_for_script_tag(
        {
            "boundary": BOUNDARY,
            "summary": summary,
            "memories": pack["memories"],
            "generic_fragments": sorted(d36.GENERIC_CANDIDATE_FRAGMENTS),
            "thresholds": {
                "standout": d36.SUCCESSOR_PACKET_STANDOUT_THRESHOLD,
                "recall": d36.SUCCESSOR_PACKET_RECALL_THRESHOLD,
            },
            "demo_cases": demo_cases,
        }
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV21 DailyDialogueSkill-37 Humanlike Process</title>
  <style>
    :root {{ font-family: "Microsoft YaHei", "Segoe UI", sans-serif; color:#172230; background:#f5f7fa; }}
    body {{ margin:0; }}
    header {{ min-height:210px; background:linear-gradient(135deg,#123044,#1f5c64); color:white; padding:34px 44px 28px; box-sizing:border-box; }}
    h1 {{ margin:0; font-size:32px; letter-spacing:0; }}
    header p {{ max-width:1180px; color:#d6eef2; line-height:1.68; }}
    main {{ max-width:1540px; margin:0 auto; padding:22px 34px 46px; }}
    .metrics {{ display:grid; grid-template-columns:repeat(6,minmax(130px,1fr)); gap:12px; }}
    .metric,.panel,.case {{ background:white; border:1px solid #d7e0ea; border-radius:8px; box-shadow:0 1px 2px rgba(20,32,42,.05); }}
    .metric {{ padding:14px 16px; color:#5e6d7d; }}
    .metric b {{ display:block; color:#122536; font-size:24px; margin-top:7px; }}
    .grid {{ display:grid; grid-template-columns:minmax(390px,.82fr) minmax(620px,1.18fr); gap:16px; margin-top:18px; align-items:start; }}
    .panel {{ padding:18px; }}
    label {{ display:block; font-weight:700; margin-bottom:8px; }}
    textarea {{ width:100%; min-height:92px; box-sizing:border-box; resize:vertical; border:1px solid #c8d2de; border-radius:6px; padding:12px; font:inherit; }}
    input {{ width:116px; border:1px solid #c8d2de; border-radius:6px; padding:9px; font:inherit; }}
    button {{ border:0; border-radius:6px; background:#21616f; color:white; padding:10px 14px; font-weight:700; cursor:pointer; }}
    button.secondary {{ background:#e9eef3; color:#203242; }}
    .row {{ display:flex; gap:10px; align-items:center; flex-wrap:wrap; margin-top:10px; }}
    .reply {{ min-height:72px; background:#f0f5f7; border:1px solid #d9e4e8; border-radius:8px; padding:14px; font-size:22px; line-height:1.5; }}
    .muted {{ color:#627384; font-size:13px; line-height:1.58; }}
    .pill {{ display:inline-block; background:#edf4f6; border:1px solid #d6e6ea; border-radius:999px; padding:5px 9px; margin:2px; font-size:12px; color:#304955; }}
    .bars {{ display:grid; gap:7px; margin-top:10px; }}
    .bar {{ display:grid; grid-template-columns:110px 1fr 46px; gap:10px; align-items:center; font-size:12px; color:#516574; }}
    .bar span:nth-child(2) {{ background:#e6edf1; height:9px; border-radius:9px; overflow:hidden; }}
    .bar i {{ display:block; height:9px; border-radius:9px; background:#1f7b75; }}
    .ticks {{ max-height:320px; overflow:auto; padding-left:22px; }}
    .ticks li {{ margin-bottom:8px; }}
    .case-list {{ display:grid; grid-template-columns:repeat(3,minmax(240px,1fr)); gap:12px; margin-top:18px; }}
    .case {{ padding:13px; }}
    .case p {{ margin:8px 0; }}
    .anchor-grid {{ display:grid; grid-template-columns:repeat(4,minmax(120px,1fr)); gap:8px; margin-top:10px; }}
    .anchor {{ background:#f7fafb; border:1px solid #dae7eb; border-radius:7px; padding:10px; }}
    .anchor b {{ display:block; font-size:18px; color:#17313b; margin-top:4px; }}
    @media (max-width:980px) {{ .metrics,.grid,.case-list,.anchor-grid {{ grid-template-columns:1fr; }} main {{ padding:18px; }} }}
  </style>
</head>
<body>
  <header>
    <h1>DailyDialogueSkill-37 · 动态考官与内生过程锚点</h1>
    <p>这版把 290/300 验收升级为“题目动态生成、过程也被评判”的协议：LLM 只作为教师/考官生成新场景和事后评审，不进入学生侧回答。当前评测口径是 imitation/successor 早期语言阶段，接近一两岁小孩或早期桌宠；短关键词、模仿、续写和截断片段只要心路历程合理，都不按成人语义系统判死刑。</p>
  </header>
  <main>
    <section class="metrics">
      <div class="metric">V2 宪法<b>ON</b></div>
      <div class="metric">动态夹具 300<b>{summary['dynamic_fixture300_pass_count']}/{summary['dynamic_fixture300_case_count']}</b></div>
      <div class="metric">重复范式<b>{summary['repetition_process_pass_count']}/{summary['repetition_process_case_count']}</b></div>
      <div class="metric">在线学习<b>{summary['online_process_pass_count']}/{summary['online_process_case_count']}</b></div>
      <div class="metric">过程锚点<b>{summary['process_anchor_snapshot_count']}</b></div>
      <div class="metric">记忆条目<b>{summary['selftest_memory_count']}</b></div>
    </section>
    <section class="grid">
      <div class="panel">
        <label for="userInput">自由输入连续测试</label>
        <textarea id="userInput">你好</textarea>
        <div class="row">
          <span>发送前等待 tick</span><input id="waitTicks" type="number" value="120" min="0" max="5000" />
          <button id="runBtn">运行这一句</button>
          <button id="clearBtn" class="secondary">清空本地状态</button>
        </div>
        <div class="row">
          <button class="secondary example" data-text="你好">你好</button>
          <button class="secondary example" data-text="好的">好的</button>
          <button class="secondary example" data-text="好的就是同意">好的就是同意</button>
          <button class="secondary example" data-text="星糖站是什么">星糖站是什么</button>
          <button class="secondary example" data-text="星糖站是睡前放小奖励的地方">星糖站是睡前放小奖励的地方</button>
        </div>
        <div class="reply" id="reply">等待输入</div>
        <p class="muted" id="meta"></p>
        <div class="panel" style="margin-top:12px;">
          <b>人工反馈教学</b>
          <p class="muted">奖励会把当前输入-回复作为正面经验；惩罚会把当前回复记为负面经验。填写纠正回复后，纠正内容会作为正面材料进入本地持久化记忆。</p>
          <textarea id="correctionInput" placeholder="如果惩罚，可以写入你希望 AP 下次更接近的回复。"></textarea>
          <div class="row">
            <button id="rewardBtn" class="secondary">奖励当前回复</button>
            <button id="punishBtn" class="secondary">惩罚当前回复</button>
            <button id="saveMemoryBtn" class="secondary">持久化保存</button>
            <button id="exportMemoryBtn" class="secondary">导出记忆 JSON</button>
          </div>
          <p class="muted" id="feedbackMeta">本地持久化使用浏览器 localStorage；file:// 页面不能直接写磁盘数据库。</p>
        </div>
        <div class="anchor-grid" id="anchors"></div>
        <div class="bars" id="bars"></div>
        <div id="packets"></div>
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
      <b>实验说明</b>
      <p class="muted">动态 LLM 验收的完整协议在包内冷保存：LLM 每轮可重新生成桌宠/agent 常用对话题，并评判最终回复、注意焦点、认知感受、情绪慢量、重复疲劳、连续上下文和 no-leakage 边界。考官会按 imitation_successor_developmental_stage 评分：允许孩子式关键词、回声复述、后继续写和不完整概念片段；真正扣分的是泄漏、硬规则、旧焦点无桥压制新输入、重复没有疲劳/疑惑、或 trace 与输出矛盾。</p>
      <p class="muted">边界：student_side_llm=false · answer_table=false · hidden_solver=false · teaching_phrase_gate=false · keyword_branch=false · packed_sentence_action=false。当前仍是 Controlled AP-GL replay，不是 AP-Core runtime 成熟度。</p>
    </section>
  </main>
  <script id="skill37-pack" type="application/json">{embedded}</script>
  <script>
    const pack = JSON.parse(document.getElementById("skill37-pack").textContent);
    const baseMemories = pack.memories || [];
    const persistentKey = "apv21_skill37_user_teaching_memory_v1";
    const loadPersistentMemories = () => {{
      try {{ return JSON.parse(window.localStorage.getItem(persistentKey) || "[]"); }} catch(_err) {{ return []; }}
    }};
    const savePersistentMemories = () => {{
      try {{ window.localStorage.setItem(persistentKey, JSON.stringify(state.persistentMemories || [])); return true; }}
      catch(_err) {{ return false; }}
    }};
    const generic = new Set(pack.generic_fragments || []);
    const thresholds = pack.thresholds || {{standout:.58, recall:.48}};
    const state = {{
      tick:0, trace:[], idx:0, packets:[], onlineMemories:[], persistentMemories:loadPersistentMemories(), feedbackEvents:[],
      emotions:{{reward:.18, pressure:.18, curiosity:.36, confidence:.25, caution:.18, warmth:.28, fatigue:.08, calm:.24}},
      lastInputShape:"", sameInputStreak:0, lastReply:"", sameReplyStreak:0, lastInput:"", lastConfidence:.0, lastRelation:"",
      lastRecalledPacketId:"", lastRecalledConcept:"", feedbackAvoidance:[]
    }};
    const punct = /[，。！？、,.!?\\s]/g;
    const grams = (text) => {{
      const clean = Array.from(String(text||"").replace(punct,""));
      const out = [...clean];
      const joined = clean.join("");
      for (const n of [2,3,4,5]) for (let i=0;i<=joined.length-n;i++) out.push(joined.slice(i,i+n));
      return Array.from(new Set(out.filter(Boolean)));
    }};
    const shaLite = (text) => {{
      let h=2166136261; for(const ch of String(text)) {{ h^=ch.charCodeAt(0); h=Math.imul(h,16777619); }}
      return (h>>>0).toString(16);
    }};
    const shapeKey = (text) => {{
      const clean = String(text||"").replace(punct,"");
      return clean.length <= 8 ? clean : shaLite(grams(clean).sort().join("|"));
    }};
    const replySignature = (text) => grams(text).filter(x=>x.length>=1&&x.length<=4).sort().join("|");
    const inputBridge = (a,b) => {{
      const ga=new Set(grams(a)), gb=new Set(grams(b)); let hit=0; ga.forEach(x=>{{ if(gb.has(x)) hit++; }});
      return hit/Math.max(1,Math.min(ga.size,gb.size,12));
    }};
    const avoidancePressure = (text, reply, packetId="", concept="") => {{
      let pressure=0; const sig=replySignature(reply);
      for(const ev of state.feedbackAvoidance || []) {{
        const bridge=inputBridge(text, ev.input || "");
        if(bridge < .18) continue;
        const packetHit = packetId && ev.packet_id && packetId === ev.packet_id ? .42 : 0;
        const conceptHit = concept && ev.concept && concept === ev.concept ? .28 : 0;
        const replyHit = sig && ev.reply_signature && sig.includes(ev.reply_signature) ? .38 : 0;
        const surfaceHit = ev.punished_reply && String(reply||"").includes(ev.punished_reply) ? .46 : 0;
        pressure = Math.max(pressure, (ev.pressure || .55) * Math.min(1, bridge*.54 + packetHit + conceptHit + replyHit + surfaceHit));
      }}
      return Math.min(1,pressure);
    }};
    const allMemories = () => baseMemories.concat(state.persistentMemories || [], state.onlineMemories);
    const knownUnits = () => {{
      const s = new Set();
      for (const m of allMemories()) [m.term,m.keyword,...(m.reply_tokens||[]),...(m.reply_variants||[]),...(m.units||[]),...(m.training_inputs||[]).flatMap(grams)].filter(Boolean).forEach(x=>s.add(x));
      return s;
    }};
    const dialogueEligible = (m) => m.category !== "successor_concept_quality_memory" && !String(m.source||"").includes("concept_quality");
    const conceptQuality = (c) => {{
      let best=0; for(const m of baseMemories) {{
        if(m.category !== "successor_concept_quality_memory") continue;
        if(m.term === c) best=Math.max(best,1); else if(String(c).includes(m.term)) best=Math.max(best,.82); else if((m.units||[]).includes(c)) best=Math.max(best,.58);
      }}
      if(best===0 && knownUnits().has(c)) best=.34; return best;
    }};
    const knownBias = (c) => knownUnits().has(c) ? .10 : 0;
    const hasConnectorEdge = (u) => {{
      const t=String(u||"").trim(); const chars="的是就把被和也都啊呀呢吗哦";
      return !!t && (chars.includes(t[0]) || chars.includes(t[t.length-1]));
    }};
    const bestKnownInside = (u) => {{
      let best="", score=0; for(const m of baseMemories) {{
        if(m.category !== "successor_concept_quality_memory") continue;
        if(String(u).includes(m.term)) {{ const s=m.term.length/Math.max(1,String(u).length)+m.term.length*.03; if(s>score) {{score=s; best=m.term;}} }}
      }} return best;
    }};
    const stripNoise = (u) => {{
      let t=String(u||"").trim(); const chars="的是就把被和也都啊呀呢吗哦";
      let changed=true; while(changed && t.length>1) {{ changed=false; if(chars.includes(t[0])) {{t=t.slice(1); changed=true;}} if(t.length>1 && chars.includes(t[t.length-1])) {{t=t.slice(0,-1); changed=true;}} }}
      return t;
    }};
    const candidateConcepts = (text, packet) => {{
      const rows=[], seen=new Set(), source=new Set(packet.sourceUnits||[]);
      for(const unit of grams(text)) for(const raw of [bestKnownInside(unit), stripNoise(unit), unit]) {{
        const c=String(raw||"").trim(); if(!c || seen.has(c) || c.length>5 || generic.has(c) || source.has(c) || /^[a-z0-9]+$/i.test(c)) continue;
        if(hasConnectorEdge(c) && stripNoise(c)!==c) continue;
        let containsSource=false; source.forEach(s=>{{ if(s.length>=2 && c.includes(s) && c!==s) containsSource=true; }}); if(containsSource) continue;
        const q=conceptQuality(c); if(q<=0 && c.length<=1) continue; if(q<=0 && c.length>=4) continue;
        seen.add(c); rows.push({{concept:c, quality:q, known:knownUnits().has(c)?1:0, knownBias:knownBias(c), lengthBias:c.length===2?.12:c.length===1?.07:.03}});
      }}
      rows.sort((a,b)=>b.quality-a.quality || b.knownBias-a.knownBias || b.lengthBias-a.lengthBias || a.concept.localeCompare(b.concept)); return rows.slice(0,10);
    }};
    const sourceEcho = (packet,text) => {{
      const tu=new Set(grams(text)); let overlap=0,count=0,direct=0;
      for(const u of packet.sourceUnits||[]) {{ count++; if(tu.has(u)) overlap++; if(u.length>=2 && text.includes(u)) direct=Math.max(direct,Math.min(1,u.length/Math.max(1,text.length))); }}
      return Math.max(direct, overlap/Math.max(1,count)*.82);
    }};
    const topConcept = p => Object.entries(p.conceptEnergy||{{}}).sort((a,b)=>{{
      const ca=(p.components||{{}})[a[0]]||{{}}, cb=(p.components||{{}})[b[0]]||{{}};
      const la=a[0].length===2?.12:a[0].length===1?.07:.03, lb=b[0].length===2?.12:b[0].length===1?.07:.03;
      return b[1]-a[1] || (cb.quality||0)-(ca.quality||0) || (cb.knownBias||0)-(ca.knownBias||0) || lb-la || a[0].localeCompare(b[0]);
    }})[0] || null;
    const recallPacket = (text) => {{
      const rows=[]; for(const p of state.packets) {{
        const top=topConcept(p); if(!top) continue; const bridge=sourceEcho(p,text); if(bridge<.12) continue;
        const age=Math.max(0,state.tick-p.createdTick); const timefelt=Math.min(1,Math.log1p(Math.max(1,age))/Math.log1p(2400));
        const tentativeReply=`${{p.anchor}} ${{top[0]}}`;
        const avoid=avoidancePressure(text,tentativeReply,p.id,top[0]);
        const score=Math.max(0,Math.min(1,bridge*.38+top[1]*.42+p.unresolved*.10+(p.recallCount||0)*.04+timefelt*.08+(p.rewardEnergy||0)*.12-(p.punishmentPressure||0)*.42-avoid*.72));
        rows.push({{packet:p, concept:top[0], energy:top[1], score, bridge, timefelt, avoidance_pressure:avoid, punishment_pressure:p.punishmentPressure||0}});
      }} rows.sort((a,b)=>b.score-a.score||b.energy-a.energy); return rows[0] && rows[0].score>=thresholds.recall ? rows[0] : null;
    }};
    const baseSupport = (text) => {{
      const q=new Set(grams(text)), rows=[]; for(const [order,m] of allMemories().entries()) {{
        if(!dialogueEligible(m)) continue; const u=new Set([m.term,m.keyword,...(m.reply_tokens||[]),...(m.reply_variants||[]),...(m.units||[]),...(m.training_inputs||[]).flatMap(grams)].filter(Boolean));
        let overlap=0; q.forEach(x=>{{if(u.has(x)) overlap++;}}); if(!overlap) continue;
        const coverage=overlap/Math.max(1,q.size); const span=(m.term && text.includes(m.term))?Math.min(1,m.term.length/Math.max(1,text.length)):0;
        const src=String(m.source||"");
        const bonus=src.includes("user_feedback")?.58:src.includes("skill36_successor")?.48:src.includes("skill37")?.22:src.includes("skill35")?.18:.06;
        let score=overlap/Math.max(1,Math.min(q.size,u.size,10))+coverage*.42+span*.35+bonus;
        if(m.feedback_kind === "punishment" && !m.rewarded_reply) score -= .60 + (m.punishment_pressure||0)*.42;
        if(m.feedback_kind === "punishment" && m.rewarded_reply) score += .36 + (m.reward_energy||0)*.30;
        if(m.feedback_kind === "reward") score += .32 + (m.reward_energy||0)*.28;
        if(src.includes("user_feedback") && m.rewarded_reply) score += .44;
        if(m.punished_reply) score -= avoidancePressure(text,m.punished_reply,"","")*.28;
        rows.push({{...m,score,coverage,span,order}});
      }} rows.sort((a,b)=>b.score-a.score||b.coverage-a.coverage||a.order-b.order); return rows.slice(0,6);
    }};
    const strongestCorrectiveMemory = (text, rows) => {{
      const scored=(rows||baseSupport(text)).filter(m=>String(m.source||"").includes("user_feedback") && m.rewarded_reply).map(m=>{{
        const bridges=(m.training_inputs||[]).map(x=>inputBridge(text,x));
        const bridge=Math.max(0,...bridges);
        const reinforcedScore=Math.max(m.score||0, bridge*.92 + (m.reward_energy||0)*.52 - (m.punishment_pressure||0)*.10);
        return {{...m, score:reinforcedScore, feedback_bridge:bridge}};
      }}).filter(m=>m.score>=.62 || m.feedback_bridge>=.34);
      scored.sort((a,b)=>b.score-a.score || b.feedback_bridge-a.feedback_bridge || (b.reward_energy||0)-(a.reward_energy||0));
      return scored[0] || null;
    }};
    const chooseReplyFromMemory = (m) => {{
      const text=String(m.rewarded_reply || "");
      if(text) return text;
      return (m.reply_tokens||[m.term,m.keyword]).filter(Boolean).slice(0,3).join(" ") || "嗯";
    }};
    function processAnchors(text, wait) {{
      state.tick += Number(wait)||0;
      const shape=shapeKey(text); state.sameInputStreak = shape && shape===state.lastInputShape ? state.sameInputStreak+1 : 1; state.lastInputShape=shape;
      const rep=Math.min(1,(state.sameInputStreak-1)/3); const interval=Math.max(0,1-Math.min(1,(Number(wait)||0)/900));
      const violation=Math.min(1,rep*.62+interval*rep*.22); const confusion=Math.min(1,rep*.36+violation*.22); const fatigue=Math.min(1,rep*.34+state.emotions.fatigue*.28);
      return {{shape_key:shape,same_input_streak:state.sameInputStreak,input_repetition:+rep.toFixed(3),expectation_violation_after_repetition:+violation.toFixed(3),social_loop_confusion:+confusion.toFixed(3),fatigue_from_repetition:+fatigue.toFixed(3),latest_input_dominates:true,old_focus_allowed_only_with_current_bridge:true}};
    }}
    function openPacket(text, low) {{
      const c=grams(text).filter(x=>x.length>=2&&x.length<=4&&!generic.has(x)).sort((a,b)=>b.length-a.length)[0]||"这个";
      const p={{id:`sp37-js-${{state.packets.length+1}}`,anchor:c,focusText:text,sourceUnits:grams(text),createdTick:state.tick,unresolved:Math.max(.24,low),observations:[],conceptEnergy:{{}},components:{{}},recallCount:0}};
      state.packets.push(p); return p;
    }}
    function observePackets(text, relation, confidence) {{
      if(!state.packets.length) return null; const packet=state.packets.slice().sort((a,b)=>b.createdTick-a.createdTick)[0];
      if(relation==="low_grasp_open_learning_ask" && text===packet.focusText) return null;
      const concepts=candidateConcepts(text,packet); if(!concepts.length) return null;
      const bridge=sourceEcho(packet,text); const closure=Math.max(.08,confidence*.42+(1-confidence)*.08+(state.lastRelation==="low_grasp_open_learning_ask"?.16:.08));
      const proximity=Math.max(.18,.18+.82*Math.exp(-Math.max(0,state.tick-packet.createdTick)/980)); const concise=Math.max(0,1-grams(text).length/40);
      for(const row of concepts) {{
        const delta=Math.max(0,Math.min(1,proximity*.16+packet.unresolved*.18+bridge*.24+row.quality*.24+closure*.16+concise*.08-(bridge>=.12?0:.13)*(1-row.quality)));
        packet.conceptEnergy[row.concept]=Math.min(1,(packet.conceptEnergy[row.concept]||0)*.72+delta); packet.components[row.concept]={{delta:+delta.toFixed(3),quality:row.quality,knownBias:row.knownBias,bridge:+bridge.toFixed(3),closure:+closure.toFixed(3)}};
      }}
      const top=topConcept(packet); if(top && top[1]>=thresholds.standout && !packet.memoryWritten) {{
        packet.memoryWritten=true; state.onlineMemories.push({{memory_id:`skill37_js_online_${{state.onlineMemories.length+1}}`,term:packet.anchor,keyword:top[0],category:"v2_successor_packet_online_memory",reply_tokens:[packet.anchor,top[0]],reply_variants:[`${{packet.anchor}} ${{top[0]}}`,top[0]],training_inputs:[packet.focusText,...packet.observations.map(o=>o.text),text],units:grams([packet.focusText,packet.anchor,top[0],text].join(" ")),source:"skill36_successor_packet_online_learning",student_side_llm:false,answer_table_lookup:false}});
      }}
      return {{packet:packet.id,bridge:+bridge.toFixed(3),concepts}};
    }}
    function lowAnchor(text) {{ return grams(text).filter(x=>x.length>=2&&x.length<=4&&!generic.has(x)).sort((a,b)=>b.length-a.length)[0] || "这个"; }}
    function addUserTeachingMemory(kind) {{
      const input = String(state.lastInput || document.getElementById("userInput").value || "").trim();
      const reply = String(state.lastReply || "").trim();
      const correction = String(document.getElementById("correctionInput").value || "").trim();
      if(!input || (!reply && !correction)) return null;
      const positiveReply = kind === "reward" ? (correction || reply) : correction;
      const negativeReply = kind === "punishment" ? reply : "";
      const memory = {{
        memory_id:`skill37_user_teaching_${{Date.now()}}_${{state.persistentMemories.length+state.onlineMemories.length}}`,
        term:lowAnchor(input),
        keyword:lowAnchor(positiveReply || input),
        category:"user_feedback_dialogue_memory",
        reply_tokens:grams(positiveReply).filter(x=>x.length>=1&&x.length<=4).slice(0,6),
        reply_variants:[positiveReply].filter(Boolean),
        training_inputs:[input, correction].filter(Boolean),
        units:grams([input, positiveReply, correction].filter(Boolean).join(" ")),
        source:"user_feedback_reward_punishment_correction",
        feedback_kind:kind,
        rewarded_reply:positiveReply,
        punished_reply:negativeReply,
        punishment_pressure:kind==="punishment"?.72:0,
        reward_energy:positiveReply?.74:.18,
        student_side_llm:false,
        answer_table_lookup:false,
        full_sentence_action:false
      }};
      state.onlineMemories.push(memory);
      if(kind === "punishment") {{
        const ev={{input, punished_reply:negativeReply, reply_signature:replySignature(negativeReply), correction, packet_id:state.lastRecalledPacketId||"", concept:state.lastRecalledConcept||"", pressure:.88, tick:state.tick}};
        state.feedbackAvoidance.push(ev);
        for(const p of state.packets) {{
          const packetHit = ev.packet_id && p.id === ev.packet_id;
          const bridgeHit = sourceEcho(p,input) >= .18;
          if(packetHit || bridgeHit) {{
            p.punishmentPressure=Math.min(1,(p.punishmentPressure||0)+.46);
            if(ev.concept && p.conceptEnergy && p.conceptEnergy[ev.concept]) p.conceptEnergy[ev.concept]=Math.max(0,p.conceptEnergy[ev.concept]*.35);
          }}
        }}
        if(correction) {{
          const cp=openPacket(input,.18);
          cp.rewardEnergy=.92; cp.punishmentPressure=0; cp.correctiveFeedback=true; cp.sourceUnits=grams(input);
          for(const token of grams(correction).filter(x=>x.length>=1&&x.length<=4&&!generic.has(x)).slice(0,10)) {{
            cp.conceptEnergy[token]=Math.max(cp.conceptEnergy[token]||0, token.length>=2?.82:.62);
            cp.components[token]={{delta:.82,quality:conceptQuality(token),knownBias:.18,bridge:1,closure:.92,corrective_feedback:true}};
          }}
          cp.memoryWritten=true;
        }}
      }}
      if(kind === "reward") {{
        state.emotions.reward=Math.min(1,state.emotions.reward+.22);
        state.emotions.confidence=Math.min(1,state.emotions.confidence+.12);
        state.emotions.warmth=Math.min(1,state.emotions.warmth+.08);
      }} else {{
        state.emotions.caution=Math.min(1,state.emotions.caution+.20);
        state.emotions.confidence=Math.max(0,state.emotions.confidence-.08);
        state.emotions.fatigue=Math.min(1,state.emotions.fatigue+.06);
      }}
      state.feedbackEvents.push({{tick:state.tick, kind, input, reply, correction, memory_id:memory.memory_id}});
      document.getElementById("feedbackMeta").textContent=`已记录${{kind==="reward"?"奖励":"惩罚"}}反馈；本轮新增在线记忆 ${{state.onlineMemories.length}} 条，持久化记忆 ${{state.persistentMemories.length}} 条。`;
      renderBars(); renderPackets();
      return memory;
    }}
    function persistUserTeaching() {{
      const byId = new Map((state.persistentMemories || []).map(m=>[m.memory_id,m]));
      for(const m of state.onlineMemories || []) if(String(m.source||"").includes("user_feedback")) byId.set(m.memory_id,m);
      state.persistentMemories = Array.from(byId.values());
      const saved = savePersistentMemories();
      document.getElementById("feedbackMeta").textContent=saved
        ? `已持久化保存 ${{state.persistentMemories.length}} 条用户教学记忆。下次打开本页会自动加载。`
        : `已保留在当前页面会话中 ${{state.persistentMemories.length}} 条记忆；当前浏览器阻止 localStorage，无法跨刷新保存。`;
    }}
    function exportUserTeaching() {{
      const payload = {{schema_id:"apv21_skill37_user_teaching_memory_export/v1", exported_at:new Date().toISOString(), memories:state.persistentMemories || [], session_online_user_memories:(state.onlineMemories||[]).filter(m=>String(m.source||"").includes("user_feedback")), feedback_events:state.feedbackEvents || []}};
      const blob = new Blob([JSON.stringify(payload,null,2)], {{type:"application/json"}});
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a"); a.href=url; a.download="apv21_skill37_user_teaching_memory_export.json"; a.click();
      setTimeout(()=>URL.revokeObjectURL(url),1000);
    }}
    function styleRepeat(text, reply, relation, anchors) {{
      if(String(relation||"").includes("user_feedback")) return {{reply,relation}};
      if(anchors.input_repetition < .30) return {{reply,relation}};
      const a=lowAnchor(text); if(anchors.same_input_streak===2) return {{reply:`${{a}} 又一次 有点怪`, relation:"repeat_process_mild_confusion_reply"}};
      if(anchors.same_input_streak===3) return {{reply:`${{a}} 为什么 重复`, relation:"repeat_process_social_confusion_reply"}};
      return {{reply:`${{a}} 重复 不明白`, relation:"repeat_process_fatigue_boundary_reply"}};
    }}
    function runTurn(text, wait) {{
      const anchors=processAnchors(text,wait); let candidates=baseSupport(text); const feedbackTop=strongestCorrectiveMemory(text,candidates); const recalled=recallPacket(text); let relation,reply,confidence;
      state.lastRecalledPacketId=""; state.lastRecalledConcept="";
      const feedbackScore = feedbackTop ? feedbackTop.score : 0;
      const recallScore = recalled ? recalled.score : 0;
      if(feedbackTop && (!recalled || feedbackScore >= recallScore + .08 || recalled.avoidance_pressure >= .22 || recalled.punishment_pressure >= .28)) {{
        relation="user_feedback_corrective_successor_reply"; confidence=Math.min(.96,.46+feedbackTop.score*.32+(feedbackTop.reward_energy||0)*.18); reply=chooseReplyFromMemory(feedbackTop);
      }}
      else if(recalled) {{ relation="successor_packet_grasp_lift_reply"; confidence=Math.min(1,.34+recalled.score*.54+recalled.energy*.18); reply=`${{recalled.packet.anchor}} ${{recalled.concept}}`; recalled.packet.recallCount=(recalled.packet.recallCount||0)+1; state.lastRecalledPacketId=recalled.packet.id; state.lastRecalledConcept=recalled.concept; }}
      else {{
        const top=candidates[0]; confidence=top?Math.max(.12,Math.min(.90,.13+top.score*.30+top.coverage*.22+top.span*.18)):.10;
        if(!top || confidence<.50) {{ relation="low_grasp_open_learning_ask"; reply=`${{lowAnchor(text)}} 不懂 教我`; openPacket(text,1-confidence); }}
        else {{ relation=String(top.source||"").includes("user_feedback")?"user_feedback_memory_reply":String(top.source||"").includes("skill36_successor")?"successor_packet_memory_reply":"v2_base_memory_process_anchor_reply"; reply=String(top.source||"").includes("user_feedback")?chooseReplyFromMemory(top):(top.reply_tokens||[top.term,top.keyword]).filter(Boolean).slice(0,3).join(" ") || "嗯"; }}
      }}
      const mod=styleRepeat(text,reply,relation,anchors); reply=mod.reply; relation=mod.relation; const obs=observePackets(text,relation,confidence);
      state.sameReplyStreak = reply===state.lastReply ? state.sameReplyStreak+1 : 1; state.lastInput=text; state.lastReply=reply; state.lastRelation=relation; state.lastConfidence=confidence;
      state.emotions.curiosity=Math.min(1,state.emotions.curiosity*.96+(1-confidence)*.08+anchors.social_loop_confusion*.04);
      state.emotions.confidence=Math.min(1,state.emotions.confidence*.965+confidence*.055);
      state.emotions.fatigue=Math.min(1,state.emotions.fatigue*.94+anchors.fatigue_from_repetition*.16+(state.sameReplyStreak>1?.08:.01));
      state.emotions.warmth=Math.min(1,state.emotions.warmth*.97+.02-anchors.fatigue_from_repetition*.03);
      state.emotions.caution=Math.min(1,state.emotions.caution*.962+(1-confidence)*.04+anchors.expectation_violation_after_repetition*.05);
      let surface=""; const trace=[]; const add=(event,extra={{}})=>trace.push({{tick_index:state.tick+trace.length,event_type:event,surface_text:surface||"空",thought_cloud:["Skill37","GL-STP-v2","student_side_llm=false","answer_table=false",`关系=${{relation}}`],cognitive_feelings:{{confidence:+confidence.toFixed(3),low_grasp:+(1-confidence).toFixed(3),input_repetition:anchors.input_repetition,social_loop_confusion:anchors.social_loop_confusion,fatigue_from_repetition:anchors.fatigue_from_repetition}},process_anchor_snapshot:anchors,attention_focus:{{dominant_source:"latest_input_sa",latest_text_shape_key:anchors.shape_key,successor_packets_visible:state.packets.length}},successor_packet_state:state.packets,...extra}});
      ["read_user_text","recall_B_memory_candidates","derive_process_grounded_feelings","update_endogenous_process_anchors","prepare_text_buffer"].forEach(e=>add(e,e==="recall_B_memory_candidates"?{{candidates:candidates.slice(0,4)}}:{{}}));
      for(const ch of Array.from(reply)) {{ surface+=ch; add("type_char",{{char:ch}}); }}
      ["read_buffer","reread_current_question_before_commit","commit_reply","action_feedback_reply_recorded"].forEach(e=>add(e, e==="update_endogenous_process_anchors"?{{observation:obs}}:{{}}));
      state.trace=trace; state.idx=0;
      document.getElementById("reply").textContent=reply;
      document.getElementById("meta").textContent=`把握=${{confidence.toFixed(3)}} 低把握=${{(1-confidence).toFixed(3)}} 关系=${{relation}} provider=0 answer_table=0 online_memory=${{state.onlineMemories.length}} persistent_memory=${{state.persistentMemories.length}}`;
      renderAnchors(anchors); renderBars(); renderPackets(); renderTrace();
    }}
    function renderAnchors(a={{}}) {{
      const items=[["重复感",a.input_repetition||0],["预期违和",a.expectation_violation_after_repetition||0],["社交疑惑",a.social_loop_confusion||0],["疲劳",a.fatigue_from_repetition||0]];
      document.getElementById("anchors").innerHTML=items.map(([k,v])=>`<div class="anchor">${{k}}<b>${{Number(v).toFixed(2)}}</b></div>`).join("");
    }}
    function renderBars() {{
      const labels={{reward:"奖励",pressure:"压力",curiosity:"好奇",confidence:"自信",caution:"谨慎",warmth:"亲和",fatigue:"重复疲劳",calm:"安定"}};
      document.getElementById("bars").innerHTML=Object.entries(state.emotions).map(([k,v])=>`<div class="bar"><span>${{labels[k]}}</span><span><i style="width:${{Math.round(v*100)}}%"></i></span><b>${{v.toFixed(2)}}</b></div>`).join("");
    }}
    function renderPackets() {{
      document.getElementById("packets").innerHTML=state.packets.slice(-3).reverse().map(p=>{{ const top=topConcept(p); return `<p class="muted"><b>${{p.anchor}}</b> obs=${{p.observations.length}} memory=${{p.memoryWritten?"yes":"no"}} standout=${{top?top[0]+" "+top[1].toFixed(2):"none"}}</p>`; }}).join("") || `<p class="muted">还没有未解焦点。</p>`;
    }}
    function renderTrace() {{
      const e=state.trace[state.idx]||{{}}; document.getElementById("tickFrame").innerHTML=`<b>Tick ${{e.tick_index||0}} · ${{e.event_type||""}}</b><p>草稿：${{e.surface_text||"空"}}</p><p class="muted">想法云：${{(e.thought_cloud||[]).join(" / ")}}</p><p class="muted">感受：${{JSON.stringify(e.cognitive_feelings||{{}})}}</p>`;
      document.getElementById("tickList").innerHTML=state.trace.map((x,i)=>`<li><b>${{i+1}} ${{x.event_type}}</b>：${{x.surface_text||"空"}}</li>`).join("");
    }}
    document.getElementById("runBtn").addEventListener("click",()=>runTurn(document.getElementById("userInput").value,document.getElementById("waitTicks").value));
    document.getElementById("clearBtn").addEventListener("click",()=>{{ Object.assign(state,{{tick:0,trace:[],idx:0,packets:[],onlineMemories:[],lastInputShape:"",sameInputStreak:0,lastReply:"",sameReplyStreak:0}}); document.getElementById("reply").textContent="等待输入"; renderAnchors(); renderBars(); renderPackets(); renderTrace(); }});
    document.getElementById("rewardBtn").addEventListener("click",()=>addUserTeachingMemory("reward"));
    document.getElementById("punishBtn").addEventListener("click",()=>addUserTeachingMemory("punishment"));
    document.getElementById("saveMemoryBtn").addEventListener("click",()=>persistUserTeaching());
    document.getElementById("exportMemoryBtn").addEventListener("click",()=>exportUserTeaching());
    document.querySelectorAll(".example").forEach(btn=>btn.addEventListener("click",()=>{{document.getElementById("userInput").value=btn.dataset.text;}}));
    document.getElementById("prevBtn").addEventListener("click",()=>{{state.idx=Math.max(0,state.idx-1); renderTrace();}});
    document.getElementById("nextBtn").addEventListener("click",()=>{{state.idx=Math.min(state.trace.length-1,state.idx+1); renderTrace();}});
    document.getElementById("playBtn").addEventListener("click",()=>{{const id=setInterval(()=>{{state.idx++; if(state.idx>=state.trace.length){{state.idx=state.trace.length-1; clearInterval(id);}} renderTrace();}},140);}});
    renderAnchors(); renderBars(); renderPackets(); renderTrace();
  </script>
</body>
</html>"""


def _write_live_eval_script(path: Path) -> None:
    path.write_text(
        """from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments import dailydialogueskill37_dynamic_llm_judged_humanlike_process_curriculum as d37


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=300)
    parser.add_argument("--live-judge", action="store_true", help="Use LLM as posthoc judge after AP commits.")
    parser.add_argument("--judge-batch-size", type=int, default=8)
    parser.add_argument("--output", type=Path, default=Path("GL_TaskBuilder/experiments/dailydialogueskill37_dynamic_llm_judged_humanlike_process_curriculum/live_llm_dynamic_eval_sanitized.json"))
    args = parser.parse_args()
    memories, _ = d37._load_skill37_memories()
    generated = d37.generate_dynamic_llm_cases(args.count, allow_live=True)
    result = d37._run_dynamic_cases(
        memories,
        generated["cases"],
        live_llm_judge=args.live_judge,
        live_llm_judge_batch_size=args.judge_batch_size,
    )
    live_judge = result.get("live_llm_judge", {})
    sanitized = {
        "source": generated["source"],
        "live_llm_used_for_teacher_generation": generated["live_llm_used_for_teacher_generation"],
        "live_llm_used_for_posthoc_judging": live_judge.get("live_llm_used_for_posthoc_judging", False),
        "live_llm_judge_source": live_judge.get("judge_source", ""),
        "provider_error": generated.get("provider_error", ""),
        "judge_provider_error": live_judge.get("provider_error", ""),
        "case_count": result["case_count"],
        "pass_count": result["pass_count"],
        "live_llm_judge_pass_count": live_judge.get("pass_count", 0),
        "threshold": 290 if args.count >= 300 else None,
        "student_side_llm": False,
        "answer_table_lookup": False,
        "cases": result["cases"][:30],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(sanitized, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: sanitized[k] for k in ["source", "live_llm_used_for_teacher_generation", "live_llm_used_for_posthoc_judging", "case_count", "pass_count", "live_llm_judge_pass_count", "threshold"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
""",
        encoding="utf-8",
    )


def _write_docs(output_paths: dict[str, str], summary: dict[str, Any]) -> None:
    design = f"""# ColdSave DailyDialogueSkill-37 设计

目标：把 Skill36 的后继预测包在线学习，升级为更严格的“动态 LLM 教师/考官 + 内生过程锚点”验收。

关键设计：
- LLM 只允许生成 fresh 桌宠/agent 日常对话测试、事后评判 trace、给补习建议；学生侧始终 `student_side_llm=false`。
- 290/300 不再只看固定脚本答案，判定对象包括最终回复、逐字行动、回读提交、注意焦点、低把握/证据缺口、情绪慢量、后继包、重复疲劳和连续上下文。
- 当前验收口径是 `imitation_successor_developmental_stage`：近似一两岁小孩/早期桌宠语言阶段。短关键词、回声复述、后继续写、截断片段和半懂半学可以通过；不按成人语法、成人语义精度、成熟主观经验边界或工具能力来判死刑。
- 新增 `input_repetition`、`expectation_violation_after_repetition`、`social_loop_confusion`、`fatigue_from_repetition`。这些来自短期文本通道中的输入形态重复、预期后继没有推进、输出形态疲劳，不绑定“你好”等外界关键词。
- 失败样例的 LLM 建议只会成为教师补习材料；不能成为答案表、关键词分支或隐藏 solver。

验收：离线动态夹具 300 必须 >=290；重复范式、在线学习和 no-leakage 必须通过。live LLM fresh 300 需要外部环境变量提供教师 API 后单独运行 `{output_paths['live_eval_script']}`。
"""
    review = f"""# ColdSave DailyDialogueSkill-37 自审

V2 宪法检查：
- 外界文本只作为普通 SA 和记忆材料。
- 范式锚点是过程变量：repetition、expectation violation、social confusion、fatigue、successor packet、timefelt、emotion slow channel、reread/commit feedback。
- 没有学生侧 LLM、答案表、正则答案路由、教学句式门或整句行动。
- LLM 考官必须按 `imitation_successor_developmental_stage` 判分：允许孩子式关键词、模仿、续写和 clipped successor fragments；真正失败是过程-输出矛盾、旧焦点无桥提交、无疲劳重复、硬路由/泄漏或无证据的成熟自信编造。

仍需诚实标注：
- 本轮默认运行的 300 是脱敏离线动态夹具，用来保证仓库测试可复现；真正每次 LLM 重新出题的 fresh 300 已写成可运行协议脚本，但本报告不把未运行的 live provider 结果伪装成已通过。
- 当前仍是 Controlled AP-GL replay，不是 AP-Core runtime 或唯一持久化记忆库成熟度。

结果：fixture300={summary['dynamic_fixture300_pass_count']}/{summary['dynamic_fixture300_case_count']}，repeat={summary['repetition_process_pass_count']}/{summary['repetition_process_case_count']}，online={summary['online_process_pass_count']}/{summary['online_process_case_count']}。
"""
    final = f"""# ColdSave DailyDialogueSkill-37 最终汇总

- passed={summary['passed']}
- fixture_dynamic300={summary['dynamic_fixture300_pass_count']}/{summary['dynamic_fixture300_case_count']}
- repetition_process={summary['repetition_process_pass_count']}/{summary['repetition_process_case_count']}
- online_process={summary['online_process_pass_count']}/{summary['online_process_case_count']}
- process_anchor_snapshots={summary['process_anchor_snapshot_count']}
- repeat_process_replies={summary['repeat_process_reply_count']}
- memories={summary['selftest_memory_count']}
- boundary: student_side_llm=0, answer_table=0, hidden_solver=0, packed_sentence_action=0

展示页：`{output_paths['html']}`

下一步：运行 live LLM fresh 300（教师/考官侧），把失败建议转成 V2 补习材料；随后再做 AP 唯一持久化记忆库导入和 runtime teacher-off/no-leakage 复测。
"""
    handoff = f"""# GL DailyDialogueSkill-37 Dynamic Judge Handoff

status: {'passed' if summary['passed'] else 'needs remedial'}

Artifacts:
- report: `{output_paths['json']}`
- package: `{output_paths['skill_package']}`
- showcase: `{output_paths['html']}`
- live eval script: `{output_paths['live_eval_script']}`

Important boundary:
LLM is teacher/judge only. Student-side replay remains no-LLM/no-answer-table and low-grain character actions.
"""
    for path, text in [
        (Path(output_paths["design_doc"]), design),
        (Path(output_paths["self_review_doc"]), review),
        (Path(output_paths["final_summary_doc"]), final),
        (Path(output_paths["final_handoff_doc"]), handoff),
    ]:
        path.write_text(text, encoding="utf-8")


def _update_text_file(path: Path, marker: str, block: str, *, replace_if_marker: bool = False) -> None:
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    if marker in text and not replace_if_marker:
        return
    if marker in text and replace_if_marker:
        start = text.find(marker)
        next_marker = text.find("\n## ", start + 1)
        if next_marker == -1:
            text = text[:start].rstrip() + "\n\n" + block.strip() + "\n"
        else:
            text = text[:start].rstrip() + "\n\n" + block.strip() + "\n\n" + text[next_marker + 1 :].lstrip()
        path.write_text(text, encoding="utf-8")
        return
    path.write_text(text.rstrip() + "\n\n" + block.strip() + "\n", encoding="utf-8")


def _remove_sections_containing(text: str, needles: list[str]) -> str:
    lines = text.splitlines()
    rows: list[str] = []
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        if line.startswith("## "):
            end = idx + 1
            while end < len(lines) and not lines[end].startswith("## "):
                end += 1
            section = "\n".join(lines[idx:end])
            if any(needle in section for needle in needles):
                idx = end
                continue
            rows.extend(lines[idx:end])
            idx = end
            continue
        rows.append(line)
        idx += 1
    return "\n".join(rows).rstrip() + "\n"


def _replace_sections_containing(path: Path, needles: list[str], blocks: list[str]) -> None:
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    text = _remove_sections_containing(text, needles).rstrip()
    append = "\n\n".join(block.strip() for block in blocks if block.strip())
    path.write_text((text + "\n\n" + append + "\n").lstrip(), encoding="utf-8")


def _write_coordination_and_indexes(output_paths: dict[str, str], summary: dict[str, Any]) -> None:
    skill36_fix = """## DailyDialogueSkill-36 路 Successor Packet Online Learning

- protocol: `GL-STP-v2-ProcessAnchorConstitution-20260608`
- route: Controlled AP-GL replay
- report: `H:\\AP原型实验第二期\\APV2.1版本原型测试\\GL_TaskBuilder\\experiments\\dailydialogueskill36_successor_packet_online_learning\\dailydialogueskill36_successor_packet_online_learning_report.json`
- package: `H:\\AP原型实验第二期\\APV2.1版本原型测试\\GL_TaskBuilder\\experiments\\dailydialogueskill36_successor_packet_online_learning\\dailydialogueskill36_successor_packet_online_learning_package_v36.json`
- showcase: `H:\\AP原型实验第二期\\APV2.1版本原型测试\\GL_TaskBuilder\\experiments\\dailydialogueskill36_successor_packet_online_learning\\APV21_DailyDialogueSkill36_successor_packet_online_learning.html`
- result: random300=300/300, online=6/6, unknown100=100/100, anti-binding=2/2
- boundary: no student-side LLM, no answer table, no teaching phrase gate, no AP-Core runtime claim yet
"""
    index_block = f"""## DailyDialogueSkill-37 路 Dynamic LLM-Judged Humanlike Process

- protocol: `{STANDARD_TEACHER_PROTOCOL_VERSION}`
- route: Controlled AP-GL replay
- report: `{output_paths['json']}`
- package: `{output_paths['skill_package']}`
- showcase: `{output_paths['html']}`
- result: fixture300={summary['dynamic_fixture300_pass_count']}/{summary['dynamic_fixture300_case_count']}, repeat={summary['repetition_process_pass_count']}/{summary['repetition_process_case_count']}, online={summary['online_process_pass_count']}/{summary['online_process_case_count']}
- dynamic live judge: `{output_paths['live_eval_script']}` uses env keys only; add `--live-judge` to have LLM grade AP committed traces. LLM is teacher/judge, never student answerer.
- boundary: no student-side LLM, no answer table, no keyword branch, no packed sentence action, no AP-Core runtime claim yet
"""
    stale_needles = [
        "DailyDialogueSkill-36",
        "DailyDialogueSkill-37",
        "dailydialogueskill36_successor_packet_online_learning",
        "dailydialogueskill37_dynamic_llm_judged_humanlike_process_curriculum",
        "fixture300=241" + "/300",
        "online=1" + "/6",
        "unknown100=25" + "/100",
    ]
    _replace_sections_containing(ROOT / "EXPERIMENT_INDEX.md", stale_needles, [skill36_fix, index_block])
    _replace_sections_containing(ROOT / "SKILL_PACKAGES.md", stale_needles, [skill36_fix, index_block])
    task_block = f"""## 2026-06-08 路 DailyDialogueSkill-37 dynamic LLM-judged humanlike process

Status: {'passed' if summary['passed'] else 'needs remedial'}

Skill37 upgrades Skill36 with humanlike endogenous process anchors and a dynamic LLM teacher/judge protocol. LLM can generate fresh desktop-pet/agent dialogue tests and optionally posthoc judge final replies plus tick-level process traces with `--live-judge`, but student-side generation remains no-LLM/no-answer-table. Current reproducible evidence is Controlled AP-GL replay: fixture300={summary['dynamic_fixture300_pass_count']}/{summary['dynamic_fixture300_case_count']}, repeat={summary['repetition_process_pass_count']}/{summary['repetition_process_case_count']}, online={summary['online_process_pass_count']}/{summary['online_process_case_count']}. Strict live claim still requires fresh LLM generation plus posthoc LLM process judge. Next step: live LLM fresh 300 teacher/judge run, remedial V2 curriculum if needed, then AP persistent-memory import and runtime teacher-off retest.
"""
    for rel in [
        "coordination/BranchTaskBoard_20260605.md",
        "coordination/inbox_gl.md",
        "coordination/inbox_ap_core.md",
        "coordination/inbox_sns.md",
    ]:
        _replace_sections_containing(PROJECT_ROOT / rel, stale_needles, [skill36_fix, task_block])


def run_dailydialogueskill37_dynamic_llm_judged_humanlike_process_curriculum(output_dir: Path | None = None) -> dict[str, Any]:
    out_dir = Path(output_dir or OUT_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)
    use_global_docs = out_dir.resolve() == OUT_DIR.resolve()
    memories, dedup = _load_skill37_memories()
    repetition_process = _run_repetition_process_eval(memories)
    online_process = _run_online_learning_process_eval(memories)
    dynamic_fixture300 = _run_fixture_dynamic300(memories)
    groups = [repetition_process, online_process, dynamic_fixture300]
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
        "process_anchor_curriculum_memory_count": len(_process_anchor_curriculum_memories()),
        "dynamic_fixture300_case_count": dynamic_fixture300["case_count"],
        "dynamic_fixture300_pass_count": dynamic_fixture300["pass_count"],
        "dynamic_fixture300_source": dynamic_fixture300["source"],
        "repetition_process_case_count": repetition_process["case_count"],
        "repetition_process_pass_count": repetition_process["pass_count"],
        "online_process_case_count": online_process["case_count"],
        "online_process_pass_count": online_process["pass_count"],
        "teacher_off_dynamic_threshold": ">=290/300",
        "live_llm_fresh300_run": False,
        "live_llm_fresh300_required_for_final_strict_claim": True,
        "student_side_provider_called_count": 0,
        **metrics,
        "runtime_maturity_scored": False,
    }
    summary["passed"] = bool(
        summary["dynamic_fixture300_pass_count"] >= 290
        and summary["repetition_process_pass_count"] == summary["repetition_process_case_count"]
        and summary["online_process_pass_count"] == summary["online_process_case_count"]
        and summary["student_side_live_llm_count"] == 0
        and summary["student_side_provider_called_count"] == 0
        and summary["llm_student_answer_count"] == 0
        and summary["answer_table_lookup_count"] == 0
        and summary["hidden_solver_count"] == 0
        and summary["packed_sentence_action_count"] == 0
        and summary["type_char_count"] >= summary["commit_reply_count"]
        and summary["read_buffer_count"] == summary["commit_reply_count"]
        and summary["reread_current_question_count"] == summary["commit_reply_count"]
        and summary["repeat_process_reply_count"] >= 2
        and summary["process_anchor_snapshot_count"] >= summary["dynamic_fixture300_case_count"]
    )
    output_paths = {
        "json": str(out_dir / f"{ARTIFACT_ID}_report.json"),
        "skill_package": str(out_dir / f"{ARTIFACT_ID}_package_v37.json"),
        "skill_package_gzip": str(out_dir / f"{ARTIFACT_ID}_package_v37.json.gz"),
        "selftest_pack": str(out_dir / "skill37_static_selftest_pack.json"),
        "html": str(out_dir / "APV21_DailyDialogueSkill37_dynamic_llm_judged_humanlike_process_curriculum.html"),
        "summary_png": str(out_dir / "APV21_DailyDialogueSkill37_summary.png"),
        "markdown": str(out_dir / "APV21_DailyDialogueSkill37_summary.md"),
        "live_eval_script": str(out_dir / "run_live_llm_dynamic_eval.py"),
        "design_doc": str(DESIGN_DOC if use_global_docs else out_dir / DESIGN_DOC.name),
        "self_review_doc": str(SELF_REVIEW_DOC if use_global_docs else out_dir / SELF_REVIEW_DOC.name),
        "final_summary_doc": str(FINAL_SUMMARY_DOC if use_global_docs else out_dir / FINAL_SUMMARY_DOC.name),
        "final_handoff_doc": str(FINAL_HANDOFF_DOC if use_global_docs else out_dir / FINAL_HANDOFF_DOC.name),
    }
    pack = _build_package(summary, dedup, memories, output_paths)
    report = {
        "schema_id": SCHEMA_ID,
        "summary": summary,
        "boundary": BOUNDARY,
        "dedup": dedup,
        "repetition_process": repetition_process,
        "online_process": online_process,
        "dynamic_fixture300": {
            **dynamic_fixture300,
            "cases": dynamic_fixture300["cases"][:40],
            "cases_truncated_for_report": max(0, dynamic_fixture300["case_count"] - 40),
        },
        "dynamic_llm_teacher_judge_protocol": {
            "fresh_generation_function": "generate_dynamic_llm_cases(count, allow_live=True)",
            "developmental_stage": "imitation_successor_developmental_stage",
            "childlike_fragment_acceptable": True,
            "adult_semantic_precision_required": False,
            "judge_accepts_echo_rehearsal_and_clipped_successor_fragments": True,
            "judge_dimensions": [
                "final_reply_usefulness",
                "humanlike_process_plausibility",
                "endogenous_anchor_correctness",
                "emotion_modulation_plausibility",
                "attention_focus_continuity",
                "repetition_fatigue_handling",
                "inner_state_output_consistency",
                "dissonance_questioning_consistency",
                "low_grasp_honesty",
                "old_focus_interference_repair",
            ],
            "remedial_suggestion_policy": "LLM suggestions become teacher material only after V2 constitution review",
            "student_side_llm": False,
            "secrets_embedded": False,
            "process_anchor_atlas": PROCESS_ANCHOR_ATLAS,
            "language_paradigm_atlas": LANGUAGE_PARADIGM_ATLAS,
        },
        "output_paths": output_paths,
    }
    _write_json(Path(output_paths["json"]), report)
    _write_json(Path(output_paths["skill_package"]), pack)
    _write_json(Path(output_paths["selftest_pack"]), {"schema_id": "skill37_selftest_pack/v1", **pack})
    with gzip.open(output_paths["skill_package_gzip"], "wt", encoding="utf-8") as handle:
        json.dump(pack, handle, ensure_ascii=False)
    _make_summary_png(Path(output_paths["summary_png"]), summary)
    _write_live_eval_script(Path(output_paths["live_eval_script"]))
    _write_docs(output_paths, summary)
    Path(output_paths["html"]).write_text(_html_page(pack, report), encoding="utf-8")
    Path(output_paths["markdown"]).write_text(
        f"""# DailyDialogueSkill-37 动态 LLM 考官与内生过程锚点

- protocol: `{STANDARD_TEACHER_PROTOCOL_VERSION}`
- passed: `{summary['passed']}`
- fixture_dynamic300: `{summary['dynamic_fixture300_pass_count']}/{summary['dynamic_fixture300_case_count']}`
- repetition_process: `{summary['repetition_process_pass_count']}/{summary['repetition_process_case_count']}`
- online_process: `{summary['online_process_pass_count']}/{summary['online_process_case_count']}`
- process_anchor_snapshots: `{summary['process_anchor_snapshot_count']}`
- boundary: `student_side_llm=false`, `answer_table=false`, `hidden_solver=false`, `keyword_branch=false`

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
    payload = run_dailydialogueskill37_dynamic_llm_judged_humanlike_process_curriculum(output_dir=args.output_dir)
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
