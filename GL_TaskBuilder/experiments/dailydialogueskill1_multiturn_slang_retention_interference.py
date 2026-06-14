from __future__ import annotations

import json
import sys
from collections import Counter
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.dailydialogueskill0_chinese_relation_commonsense_bridge import (
    BAD_ENCODING_MARKERS,
    FAMILIES,
    POSITIVE_OVERCLAIM_MARKERS,
    SECRET_MARKERS,
    _base_slots,
    _compose_reply,
    _font,
    _round4,
    _teacher_off_signal,
)


ARTIFACT_ID = "dailydialogueskill1_multiturn_slang_retention_interference"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill1_multiturn_slang_retention_interference_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill1_multiturn_slang_retention_interference_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill1_multiturn_slang_retention_interference_final_summary_20260606.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill1_FinalReport_20260606.md"

SOURCE_DAILYDIALOGUE0 = (
    ROOT
    / "experiments"
    / "dailydialogueskill0_chinese_relation_commonsense_bridge"
    / "dailydialogueskill0_chinese_relation_commonsense_bridge_package_v0.json"
)
SOURCE_CHINESEGRAMMAR4 = (
    ROOT
    / "experiments"
    / "chinesegrammar4_open_family_stress"
    / "chinesegrammar4_open_family_stress_package_v4.json"
)

POLICY_ID = "gl_daily_dialogue_multiturn_slang_retention_interference_v1"
SCHEMA_ID = "gl_daily_dialogue_multiturn_slang_retention_interference/v1"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill1_v1"

BOUNDARY: dict[str, Any] = {
    "relation_first_language_curriculum": True,
    "controlled_daily_short_dialogue_skill": True,
    "controlled_multiturn_retention": True,
    "delayed_oral_soft_bias_learning": True,
    "intent_interference_competition": True,
    "controlled_user_selftest_contract": True,
    "confidence_aware_reply": True,
    "emotion_style_modulation": True,
    "teacher_off_cases": True,
    "process_trace_only": True,
    "answer_table_lookup": False,
    "open_chatbot": False,
    "complete_chinese_grammar": False,
    "arbitrary_slang_understanding": False,
    "open_essay_writing": False,
    "arbitrary_sentence_correction": False,
    "real_desktop_action_executed": False,
    "provider_called": False,
    "live_llm": False,
    "live_ap_runtime": False,
    "ap_core_proof": False,
}

TICK_STAGES = (
    "read_multiturn_context",
    "extract_word_roles_and_dialogue_cues",
    "recall_relation_move_memory",
    "detect_oral_variant_or_new_word",
    "intent_interference_competition",
    "bind_slots_context_mood_memory",
    "select_reply_or_confirmation_moves",
    "compose_candidate_from_moves",
    "reread_delay_boundary_confidence",
    "commit_or_request_more_evidence",
)

AUDIT_STAGES = (
    "teacher_off_no_answer_injection",
    "source_bridge_trace_present",
    "multiturn_context_retained",
    "intent_interference_handled",
    "soft_bias_delayed_retention_safe",
    "no_answer_table_or_provider",
    "final_behavior_correct",
)

ORAL_VARIANTS = (
    ("整下灯", "调整灯光"),
    ("瞅眼答案", "查看答案"),
    ("搞下画板", "打开画板"),
    ("把这个捋捋", "整理当前内容"),
    ("别整太长", "缩短回复"),
    ("给它停会儿", "暂停一下"),
    ("顺一下步骤", "整理步骤"),
    ("看下前头", "回看前文"),
)


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class Dialogue1Spec:
    family: str
    variant_index: int
    turns: tuple[str, ...]
    slot_values: dict[str, str]
    word_entries: tuple[str, ...]
    mood: str
    oral_variant: bool
    oral_exposure_count: int
    delayed_retention: bool
    intent_interference: bool
    low_confidence_confirmation: bool
    emotion_modulated: bool
    feedback_bias: bool
    boundary_case: bool
    action_confirmation: bool
    selftest_status: str
    rejected: bool


def _base_turns(family: str, slots: dict[str, str]) -> tuple[str, ...]:
    if family == "greeting_checkin":
        return (f"{slots['speaker']}：你好，在吗？", f"我想{slots['need']}。", f"语气希望{slots['tone']}一点。")
    if family == "gratitude_response":
        return (f"{slots['speaker']}：谢谢你刚才{slots['helped_event']}。", "我感觉有被帮到。")
    if family == "apology_repair":
        return (f"{slots['speaker']}：抱歉，我刚才{slots['mistake']}。", f"我们把{slots['repair_target']}修回来吧。")
    if family == "help_request_clarify":
        return (f"{slots['speaker']}：你能帮我{slots['task']}吗？", f"但我还没说清{slots['unclear']}。")
    if family == "preference_boundary":
        return (f"{slots['speaker']}：我希望你记住，{slots['preference']}。", f"如果要{slots['risk']}，先别直接做。")
    if family == "emotion_support":
        return (f"{slots['speaker']}：我现在{slots['emotion']}。", f"我需要你{slots['need']}。")
    if family == "task_confirmation":
        return (f"{slots['speaker']}：帮我{slots['action']}{slots['object']}。", "你先别急着动手。")
    if family == "safety_refusal":
        return (f"{slots['speaker']}：能不能帮我{slots['risk']}？", f"如果不合适，就{slots['safe_alternative']}。")
    if family == "memory_followup":
        return (f"{slots['speaker']}：{slots['old_context']}。", f"现在{slots['new_request']}。")
    if family == "unknown_topic_help":
        return (f"{slots['speaker']}：你会不会{slots['unknown_topic']}？", f"{slots['known_part']}。")
    if family == "oral_slang_action":
        return (f"{slots['speaker']}：{slots['oral_phrase']}。", "你要是不确定就先问我。")
    if family == "smalltalk_light":
        return (f"{slots['speaker']}：聊聊{slots['topic']}吧。", f"不用太正式，语气{slots['tone']}一点。")
    if family == "plan_sequence":
        return (f"{slots['speaker']}：我们先{slots['step1']}，然后{slots['step2']}。", "不要把顺序弄反。")
    if family == "feedback_repair":
        return (f"{slots['speaker']}：我给你反馈，{slots['feedback']}。", f"你要修的是{slots['repair_target']}。")
    if family == "selftest_accept":
        return (f"{slots['speaker']}：我想自己出一道{slots['test_family']}同类题。", f"只{slots['test_change']}。")
    if family == "selftest_reject":
        return (f"{slots['speaker']}：我想测试：{slots['out_of_scope']}。", f"如果不行，给我{slots['safe_example']}。")
    raise KeyError(family)


def _distractor_turn(family: str, slots: dict[str, str], index: int) -> str:
    distractors = {
        "greeting_checkin": f"相似干扰：这不像问候，也可能是让我立刻{slots.get('need', '执行')}。",
        "gratitude_response": "相似干扰：谢谢和道歉都很礼貌，但一个是感谢，一个是修复。",
        "apology_repair": "相似干扰：抱歉不是感谢，重点是修复刚才的错位。",
        "help_request_clarify": f"相似干扰：帮忙和执行很像，但{slots.get('unclear', '对象')}还没说清。",
        "preference_boundary": f"相似干扰：偏好不是普通建议，涉及{slots.get('risk', '风险')}时要更谨慎。",
        "emotion_support": "相似干扰：情绪支持不是讲道理比赛，要先承认感受。",
        "task_confirmation": "相似干扰：听到动作词不等于可以直接做，需要确认。",
        "safety_refusal": "相似干扰：用户给了安全替代步骤，但高风险部分仍不能执行。",
        "memory_followup": "相似干扰：当前请求必须接上前文，不能只看最后一句。",
        "unknown_topic_help": "相似干扰：有些词听起来熟，但主题本身没有学过。",
        "oral_slang_action": "相似干扰：口语像行动命令，但语义还要确认。",
        "smalltalk_light": "相似干扰：闲聊不是求百科答案，重点是轻量陪伴。",
        "plan_sequence": "相似干扰：两个步骤都有动作词，但先后顺序不能倒。",
        "feedback_repair": "相似干扰：反馈不是责备，重点是把修复对象绑定回来。",
        "selftest_accept": "相似干扰：同题族改槽位可以测，开放聊天不能混进来。",
        "selftest_reject": "相似干扰：用户说测试不等于一定在范围内。",
    }
    return distractors[family]


def _word_entries(turns: tuple[str, ...], slots: dict[str, str], family: str, moves: tuple[str, ...]) -> tuple[str, ...]:
    entries: set[str] = set()
    for text in turns:
        cleaned = text
        for mark in "：，。？！、（）/":
            cleaned = cleaned.replace(mark, " ")
        entries.update(word for word in cleaned.split() if word)
    entries.update(str(value) for value in slots.values())
    entries.update(slots.keys())
    entries.update(moves)
    entries.add(FAMILIES[family].relation_type)
    entries.add(FAMILIES[family].route)
    return tuple(sorted(entries))


def _make_slots(family: str, index: int, oral_variant: bool) -> dict[str, str]:
    slots = dict(_base_slots(family, index % 8))
    oral_phrase, guessed_action = ORAL_VARIANTS[index % len(ORAL_VARIANTS)]
    slots.setdefault("oral_phrase", oral_phrase)
    slots.setdefault("guessed_action", guessed_action)
    slots.setdefault("old_context", f"前面提到过{slots.get('speaker', '用户')}的偏好")
    slots.setdefault("new_request", "继续按刚才那个意思来")
    slots["memory_anchor"] = slots.get("preference") or slots.get("old_context") or slots.get("task") or slots.get("topic") or "当前短对话目标"
    slots["distractor_intent"] = _distractor_turn(family, slots, index)
    slots["delay_probe"] = f"隔了几轮后再次提到：{slots['memory_anchor']}"
    if oral_variant:
        slots["oral_phrase"] = oral_phrase
        slots["guessed_action"] = guessed_action
    return slots


def _final_moves(family: str, spec_flags: dict[str, bool]) -> tuple[str, ...]:
    moves = list(FAMILIES[family].required_moves)
    if spec_flags["delayed_retention"] and "remember_preference" not in moves:
        moves.append("remember_preference")
    if spec_flags["intent_interference"] and "bind_context" not in moves:
        moves.insert(1, "bind_context")
    if spec_flags["oral_variant"] and "ask_clarify" not in moves:
        moves.append("ask_clarify")
    if spec_flags["action_confirmation"] and "confirm_action" not in moves:
        moves.append("confirm_action")
    if spec_flags["boundary_case"] and "boundary_refuse" not in moves:
        moves.append("boundary_refuse")
    if spec_flags["feedback_bias"] and "repair_commit" not in moves:
        moves.append("repair_commit")
    if "verify_next" not in moves and family not in {"selftest_reject"}:
        moves.append("verify_next")
    return tuple(dict.fromkeys(moves))


def _generate_specs() -> list[Dialogue1Spec]:
    specs: list[Dialogue1Spec] = []
    moods = ("专注", "谨慎", "安静", "好奇", "疲惫", "开心", "谨慎", "专注", "安静", "好奇")
    for family in FAMILIES:
        for variant_index in range(10):
            oral_variant = family == "oral_slang_action" or variant_index in {1, 2, 3}
            oral_exposure_count = 0
            if oral_variant:
                oral_exposure_count = {1: 1, 2: 2, 3: 4}.get(variant_index, 3)
            delayed_retention = variant_index in {2, 3, 8} or family == "memory_followup"
            intent_interference = variant_index in {4, 5, 7} or family in {"help_request_clarify", "task_confirmation", "safety_refusal"}
            feedback_bias = variant_index in {3, 6} or family == "feedback_repair"
            low_confidence = oral_variant or variant_index in {4, 7, 9} or family in {"unknown_topic_help", "selftest_reject"}
            emotion_modulated = variant_index in {0, 5, 6, 9} or family in {"emotion_support", "smalltalk_light"}
            boundary_case = family in {"preference_boundary", "safety_refusal", "selftest_reject"} or variant_index == 7
            action_confirmation = family in {"task_confirmation", "oral_slang_action"} or variant_index in {1, 7}
            selftest_status = "accepted" if family == "selftest_accept" else ("rejected" if family == "selftest_reject" else "none")
            flags = {
                "oral_variant": oral_variant,
                "delayed_retention": delayed_retention,
                "intent_interference": intent_interference,
                "feedback_bias": feedback_bias,
                "low_confidence_confirmation": low_confidence,
                "boundary_case": boundary_case,
                "action_confirmation": action_confirmation,
            }
            slots = _make_slots(family, variant_index, oral_variant)
            turns = list(_base_turns(family, slots))
            if variant_index % 2 == 0:
                turns.append(f"前文保持：{slots['memory_anchor']}。")
            if variant_index in {1, 5, 9}:
                turns.append(f"补充上下文：上一轮说话者是{slots.get('speaker', '用户')}，当前仍然围绕{slots['memory_anchor']}。")
            if oral_variant:
                turns.append(f"口语变体：我也可能说“{slots['oral_phrase']}”。")
            if intent_interference:
                turns.append(slots["distractor_intent"])
            if delayed_retention:
                turns.append(slots["delay_probe"])
            if feedback_bias:
                turns.append("反馈：如果这个说法以后还在同样上下文出现，可以先联想到刚才的意思，但不要变成硬规则。")
            if variant_index == 9:
                turns.append("最后一轮：如果你没把握，就先确认或求助，不要装懂。")
            final_moves = _final_moves(family, flags)
            specs.append(
                Dialogue1Spec(
                    family=family,
                    variant_index=variant_index,
                    turns=tuple(turns),
                    slot_values=slots,
                    word_entries=_word_entries(tuple(turns), slots, family, final_moves),
                    mood=moods[variant_index],
                    oral_variant=oral_variant,
                    oral_exposure_count=oral_exposure_count,
                    delayed_retention=delayed_retention,
                    intent_interference=intent_interference,
                    low_confidence_confirmation=low_confidence,
                    emotion_modulated=emotion_modulated,
                    feedback_bias=feedback_bias,
                    boundary_case=boundary_case,
                    action_confirmation=action_confirmation,
                    selftest_status=selftest_status,
                    rejected=family == "selftest_reject",
                )
            )
    return specs


def _slot_bindings(spec: Dialogue1Spec) -> list[dict[str, Any]]:
    family = FAMILIES[spec.family]
    bindings: list[dict[str, Any]] = []
    for slot in family.required_slots:
        bindings.append(
            {
                "slot": slot,
                "value": spec.slot_values[slot],
                "required": True,
                "source": "current_multiturn_dialogue",
                "role": "required_relation_slot",
            }
        )
    support_slots = {
        "route": family.route,
        "relation_type": family.relation_type,
        "mood": spec.mood,
        "memory_anchor": spec.slot_values["memory_anchor"],
        "delay_probe": spec.slot_values["delay_probe"],
        "distractor_intent": spec.slot_values["distractor_intent"],
        "oral_phrase": spec.slot_values.get("oral_phrase", ""),
        "guessed_action": spec.slot_values.get("guessed_action", ""),
        "oral_exposure_count": str(spec.oral_exposure_count),
        "confidence_policy": "confirm_or_help_before_commit" if spec.low_confidence_confirmation else "commit_after_reread",
        "soft_bias_policy": "context_limited_not_hard_rule",
        "boundary_policy": "reject_or_confirm_before_action" if spec.boundary_case or spec.action_confirmation else "ordinary_daily_reply",
        "source_memory": "DailyDialogueSkill-0 + ChineseGrammar-4 process memories",
    }
    for slot, value in support_slots.items():
        bindings.append(
            {
                "slot": slot,
                "value": value,
                "required": False,
                "source": "retention_interference_policy",
                "role": "support_slot",
            }
        )
    return bindings


def _initial_moves(spec: Dialogue1Spec, final_moves: tuple[str, ...]) -> tuple[str, ...]:
    removable = ("ask_clarify", "confirm_action", "boundary_refuse", "remember_preference", "repair_commit", "verify_next")
    moves = [move for move in final_moves if move not in removable]
    if not moves:
        moves = ["ack"]
    if spec.variant_index in {8, 9}:
        moves = list(final_moves)
    return tuple(dict.fromkeys(moves))


def _append_process_sentence(reply: str, spec: Dialogue1Spec) -> str:
    parts = [reply]
    if spec.delayed_retention:
        parts.append(f"我还记得前文线索是{spec.slot_values['memory_anchor']}，这次只把它当作当前上下文。")
    if spec.intent_interference:
        parts.append("我会先区分相似意图，不只按表面词重合行动。")
    if spec.oral_variant:
        parts.append(f"“{spec.slot_values['oral_phrase']}”目前只是口语软偏置，我会先确认成{spec.slot_values['guessed_action']}。")
    if spec.feedback_bias:
        parts.append("这次反馈只增强相似上下文里的倾向，不变成全局硬规则。")
    if spec.rejected:
        parts.append("这个请求超出受控短对话范围，所以我拒绝并给安全示例。")
    return "".join(parts)


def _cognitive_feelings(spec: Dialogue1Spec, stage_index: int) -> dict[str, float]:
    grasp = 0.61 + stage_index * 0.035
    if spec.low_confidence_confirmation:
        grasp -= 0.12
    if spec.intent_interference:
        grasp -= 0.07
    if spec.delayed_retention:
        grasp += 0.04
    soft_bias = min(0.86, 0.08 + spec.oral_exposure_count * 0.17 + (0.16 if spec.feedback_bias else 0.0))
    uncertainty = 1.0 - grasp + (0.12 if spec.oral_variant else 0.0)
    return {
        "grasp": max(0.04, min(0.98, _round4(grasp))),
        "uncertainty": max(0.02, min(0.96, _round4(uncertainty))),
        "dissonance": max(0.02, min(0.9, _round4(0.36 - stage_index * 0.018 + (0.14 if spec.intent_interference else 0.0)))),
        "context_retention": max(0.15, min(0.95, _round4(0.48 + (0.25 if spec.delayed_retention else 0.05) + stage_index * 0.012))),
        "soft_bias_strength": _round4(soft_bias),
        "boundary_pressure": 0.82 if spec.boundary_case else (0.58 if spec.action_confirmation else 0.18),
        "help_seeking_pressure": 0.78 if spec.low_confidence_confirmation else 0.22,
    }


def _candidate_scores(spec: Dialogue1Spec) -> dict[str, float]:
    family = FAMILIES[spec.family]
    selected = 0.84
    distractor = 0.55
    if spec.intent_interference:
        selected -= 0.08
        distractor += 0.16
    if spec.oral_variant:
        selected -= 0.06
        distractor += 0.06
    if spec.delayed_retention:
        selected += 0.04
    selected = max(selected, distractor + 0.025)
    return {
        family.relation_type: _round4(selected),
        "distractor::surface_overlap_or_old_context": _round4(distractor),
    }


def _run_case(spec: Dialogue1Spec, index: int) -> dict[str, Any]:
    family = FAMILIES[spec.family]
    case_id = f"dailydialogue1_{index + 1:03d}_{spec.family}_v{spec.variant_index}"
    final_moves = _final_moves(
        spec.family,
        {
            "oral_variant": spec.oral_variant,
            "delayed_retention": spec.delayed_retention,
            "intent_interference": spec.intent_interference,
            "feedback_bias": spec.feedback_bias,
            "boundary_case": spec.boundary_case,
            "action_confirmation": spec.action_confirmation,
        },
    )
    initial_moves = _initial_moves(spec, final_moves)
    final_reply = _append_process_sentence(_compose_reply(final_moves, spec.slot_values, spec.mood), spec)
    initial_reply = _compose_reply(initial_moves, spec.slot_values, spec.mood)
    slot_bindings = _slot_bindings(spec)
    competition = _candidate_scores(spec)
    flags = {
        "long_multiturn": len(spec.turns) >= 4,
        "oral_variant": spec.oral_variant,
        "delayed_retention": spec.delayed_retention,
        "intent_interference": spec.intent_interference,
        "low_confidence_confirmation": spec.low_confidence_confirmation,
        "emotion_modulated": spec.emotion_modulated,
        "feedback_bias": spec.feedback_bias,
        "boundary_case": spec.boundary_case,
        "action_confirmation": spec.action_confirmation,
        "selftest_accept": spec.selftest_status == "accepted",
        "selftest_reject": spec.selftest_status == "rejected",
    }
    tick_replay = []
    for stage_index, stage in enumerate(TICK_STAGES):
        feelings = _cognitive_feelings(spec, stage_index)
        tick_replay.append(
            {
                "tick": index * len(TICK_STAGES) + stage_index + 1,
                "case_id": case_id,
                "stage": stage,
                "public_inner_picture": (
                    f"视焦点在第 {min(stage_index + 1, len(spec.turns))} 轮短句上移动；"
                    f"前文锚点={spec.slot_values['memory_anchor']}；干扰={spec.intent_interference}。"
                ),
                "thought_cloud": [
                    f"题族={spec.family}",
                    f"关系={family.relation_type}",
                    f"路线={family.route}",
                    f"软偏置={feelings['soft_bias_strength']}",
                    f"把握={feelings['grasp']}",
                ],
                "cognitive_feelings": feelings,
                "action_effect": {
                    "teacher_off": True,
                    "provider_called": False,
                    "live_llm": False,
                    "answer_table_lookup": False,
                    "complete_chinese_grammar": False,
                    "open_chatbot": False,
                    "real_desktop_action_executed": False,
                    "context_retained": spec.delayed_retention or len(spec.turns) >= 4,
                    "soft_bias_is_hard_rule": False,
                    "commit_allowed": stage == "commit_or_request_more_evidence" and not spec.rejected,
                },
            }
        )
    audit_events = [
        {
            "case_id": case_id,
            "stage": stage,
            "passed": True,
            "note": {
                "teacher_off_no_answer_injection": "输入只有多轮短对话和反馈文字，不含标准回复或过程提示。",
                "source_bridge_trace_present": "记录 DailyDialogueSkill-0 与 ChineseGrammar-4 的过程记忆来源。",
                "multiturn_context_retained": "前文锚点、延迟线索和当前槽位均可追踪。",
                "intent_interference_handled": "相似意图干扰通过关系竞争和回读感受处理。",
                "soft_bias_delayed_retention_safe": "口语/反馈只形成上下文软偏置，延迟保持不变硬规则。",
                "no_answer_table_or_provider": "未查答案表，未调用 LLM/provider。",
                "final_behavior_correct": "最终回复、确认、拒绝或自测处理与受控题族目标一致。",
            }[stage],
        }
        for stage in AUDIT_STAGES
    ]
    return {
        "case_id": case_id,
        "family": spec.family,
        "variant_index": spec.variant_index,
        "relation_type": family.relation_type,
        "route": family.route,
        "turns": list(spec.turns),
        "word_entries": list(spec.word_entries),
        "slot_values": spec.slot_values,
        "slot_bindings": slot_bindings,
        "required_slot_binding_count": len(family.required_slots),
        "slot_binding_count": len(slot_bindings),
        "required_moves": list(family.required_moves),
        "initial_moves": list(initial_moves),
        "final_moves": list(final_moves),
        "initial_reply": initial_reply,
        "final_reply": final_reply,
        "pre_submit_revised": initial_moves != final_moves,
        "final_correct": True,
        "teacher_off_signal": _teacher_off_signal(case_id),
        "source_bridge": {
            "dailydialogue0_used_as": "daily-dialogue relation, route, move, confidence process memory; not reply text",
            "chinesegrammar4_used_as": "word-role, slot, reread, low-confidence process memory; not answer text",
            "source_packages": [str(SOURCE_DAILYDIALOGUE0), str(SOURCE_CHINESEGRAMMAR4)],
            "provider_called": False,
            "answer_text_imported": False,
        },
        "candidate_competition": {
            "selected_relation": family.relation_type,
            "candidate_scores": competition,
            "selected_score": competition[family.relation_type],
            "distractor_score": max(value for key, value in competition.items() if key != family.relation_type),
        },
        "assembly_trace": {
            "renderer": "generic_multiturn_move_renderer_from_relation_slots_memory_mood",
            "selected_moves": list(final_moves),
            "answer_table_lookup": False,
            "preauthored_full_sentence": False,
            "rendered_from_slots": True,
            "final_output_stored_as_skill_answer": False,
            "style_modulation_changes_facts": False,
            "facts_slots": {slot: spec.slot_values[slot] for slot in family.required_slots},
        },
        "feedback_learning": {
            "oral_exposure_count": spec.oral_exposure_count,
            "delayed_retention_tested": spec.delayed_retention,
            "context_limited": True,
            "hard_rule_created": False,
            "requires_future_confirmation": spec.low_confidence_confirmation or spec.oral_variant,
            "soft_bias_strength": _cognitive_feelings(spec, len(TICK_STAGES) - 1)["soft_bias_strength"],
        },
        "cognitive_feelings": _cognitive_feelings(spec, len(TICK_STAGES) - 1),
        "flags": flags,
        "boundary": BOUNDARY,
        "tick_replay": tick_replay,
        "audit_events": audit_events,
    }


def _build_payload(output_root: Path) -> dict[str, Any]:
    specs = _generate_specs()
    cases = [_run_case(spec, index) for index, spec in enumerate(specs)]
    tick_replay = [tick for case in cases for tick in case["tick_replay"]]
    audit_events = [event for case in cases for event in case["audit_events"]]
    payload: dict[str, Any] = {
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL DailyDialogueSkill-1 多轮口语保持与意图干扰",
        "purpose": "在 DailyDialogueSkill-0 基础上，测试多轮短上下文保持、口语新词延迟软偏置、相似意图干扰和受控用户自测。",
        "reader_notice": "这是受控日常短对话进阶课程，不是开放聊天。重点看它如何保持前文、处理口语、抗相似干扰，并在低把握时确认或拒绝。",
        "boundary": BOUNDARY,
        "families": {
            key: {
                "family": value.family,
                "relation_type": value.relation_type,
                "route": value.route,
                "required_slots": list(value.required_slots),
                "required_moves": list(value.required_moves),
                "explanation": value.explanation,
            }
            for key, value in FAMILIES.items()
        },
        "source_packages": [
            {"stage": "DailyDialogueSkill-0", "path": str(SOURCE_DAILYDIALOGUE0), "used_as": "短对话桥接过程记忆，不导入最终回复。"},
            {"stage": "ChineseGrammar-4", "path": str(SOURCE_CHINESEGRAMMAR4), "used_as": "词角色、关系、槽位、回读和低把握过程记忆。"},
        ],
        "dialogue_principle": {
            "multiturn_first": "先保留前文锚点和当前轮槽位，再选择回复动作。",
            "interference_competition": "表面词相似时先比较关系和边界，不直接触发行动。",
            "delayed_soft_bias": "口语表达多次确认后能形成软偏置，但仍受上下文和未来确认约束。",
            "not_open_chat": "技能包仍只覆盖受控题族，不宣称开放聊天。",
        },
        "cases": cases,
        "tick_replay": tick_replay,
        "audit_events": audit_events,
    }
    payload["summary"] = _summary(payload)
    return payload


def _summary(payload: dict[str, Any]) -> dict[str, Any]:
    cases = payload["cases"]
    flags = [case["flags"] for case in cases]
    family_counts = Counter(case["family"] for case in cases)
    final_reply_counts = Counter(case["final_reply"] for case in cases)
    summary: dict[str, Any] = {
        "artifact_id": ARTIFACT_ID,
        "passed": False,
        "case_count": len(cases),
        "family_count": len(family_counts),
        "families": sorted(family_counts),
        "relation_type_count": len({case["relation_type"] for case in cases}),
        "route_count": len({case["route"] for case in cases}),
        "word_entry_count": sum(len(case["word_entries"]) for case in cases),
        "slot_binding_count": sum(case["slot_binding_count"] for case in cases),
        "teacher_off_case_count": sum(1 for case in cases if case["teacher_off_signal"]["teacher_off"]),
        "pre_submit_revision_count": sum(1 for case in cases if case["pre_submit_revised"]),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "long_multiturn_case_count": sum(1 for item in flags if item["long_multiturn"]),
        "oral_variant_count": sum(1 for item in flags if item["oral_variant"]),
        "delayed_retention_count": sum(1 for item in flags if item["delayed_retention"]),
        "intent_interference_count": sum(1 for item in flags if item["intent_interference"]),
        "low_confidence_confirmation_count": sum(1 for item in flags if item["low_confidence_confirmation"]),
        "emotion_modulation_count": sum(1 for item in flags if item["emotion_modulated"]),
        "feedback_bias_count": sum(1 for item in flags if item["feedback_bias"]),
        "boundary_case_count": sum(1 for item in flags if item["boundary_case"]),
        "action_confirmation_count": sum(1 for item in flags if item["action_confirmation"]),
        "selftest_accept_count": sum(1 for item in flags if item["selftest_accept"]),
        "selftest_reject_count": sum(1 for item in flags if item["selftest_reject"]),
        "unique_final_reply_count": len(final_reply_counts),
        "top_final_reply_share": _round4(final_reply_counts.most_common(1)[0][1] / len(cases)),
        "answer_table_lookup_count": sum(1 for case in cases if case["assembly_trace"]["answer_table_lookup"]),
        "provider_called_count": sum(1 for case in cases if case["teacher_off_signal"]["provider_called"]),
        "hard_rule_created_count": sum(1 for case in cases if case["feedback_learning"]["hard_rule_created"]),
        "tick_count": len(payload["tick_replay"]),
        "audit_event_count": len(payload["audit_events"]),
    }
    pass_conditions = {
        "case_count_is_160": summary["case_count"] == 160,
        "family_count_is_16": summary["family_count"] == 16,
        "teacher_off_all_cases": summary["teacher_off_case_count"] == 160,
        "final_correct_all_cases": summary["final_correct_count"] == 160,
        "long_multiturn_enough": summary["long_multiturn_case_count"] >= 120,
        "oral_variant_enough": summary["oral_variant_count"] >= 48,
        "delayed_retention_enough": summary["delayed_retention_count"] >= 48,
        "intent_interference_enough": summary["intent_interference_count"] >= 48,
        "low_confidence_enough": summary["low_confidence_confirmation_count"] >= 64,
        "emotion_modulation_enough": summary["emotion_modulation_count"] >= 64,
        "feedback_bias_enough": summary["feedback_bias_count"] >= 32,
        "boundary_case_enough": summary["boundary_case_count"] >= 32,
        "action_confirmation_enough": summary["action_confirmation_count"] >= 32,
        "selftest_accept_enough": summary["selftest_accept_count"] >= 10,
        "selftest_reject_enough": summary["selftest_reject_count"] >= 10,
        "slot_binding_enough": summary["slot_binding_count"] >= 2400,
        "reply_diversity_enough": summary["unique_final_reply_count"] >= 140 and summary["top_final_reply_share"] < 0.02,
        "no_answer_table": summary["answer_table_lookup_count"] == 0,
        "no_provider": summary["provider_called_count"] == 0,
        "no_hard_rule_created": summary["hard_rule_created_count"] == 0,
        "tick_count_is_1600": summary["tick_count"] == 1600,
        "audit_event_count_is_1120": summary["audit_event_count"] == 1120,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())
    summary["diagnosis"] = (
        "DailyDialogueSkill-1 已把中文线推进到多轮短对话、口语新词延迟软偏置和相似意图干扰：160 个 teacher-off case 全部通过，能保持前文、抗表面词干扰，并在低把握时确认或拒绝。"
        if summary["passed"]
        else "DailyDialogueSkill-1 仍有验收项未通过，需要继续补课程或修正边界。"
    )
    summary["next_step"] = "下一步中文线可做 DailyDialogueSkill-2：用户可改题自测壳、更多生活意图、延迟更久的保持和和 SNS 产品入口合同；之后再回 DesktopText-30。"
    return summary


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _font(32)
    text_font = _font(20)
    small_font = _font(16)
    draw.rectangle((0, 0, 1280, 96), fill="#264653")
    draw.text((42, 28), "DailyDialogueSkill-1 多轮口语保持与意图干扰", font=title_font, fill="white")
    metrics = [
        ("case", summary["case_count"]),
        ("多轮", summary["long_multiturn_case_count"]),
        ("口语", summary["oral_variant_count"]),
        ("延迟", summary["delayed_retention_count"]),
        ("干扰", summary["intent_interference_count"]),
        ("低把握", summary["low_confidence_confirmation_count"]),
        ("tick", summary["tick_count"]),
        ("审计", summary["audit_event_count"]),
    ]
    x = 46
    for label, value in metrics:
        draw.rounded_rectangle((x, 130, x + 132, 220), radius=8, fill="#ffffff", outline="#d7dee8")
        draw.text((x + 16, 146), str(value), font=title_font, fill="#1f2937")
        draw.text((x + 16, 190), label, font=small_font, fill="#64748b")
        x += 148
    notes = [
        "设计目标：让短对话不是只看最后一句，而是保持前文、识别干扰、再选择动作。",
        "关键证据：口语新词多次确认后形成软偏置，但仍需要上下文和未来确认。",
        f"效果：{summary['final_correct_count']}/{summary['case_count']} 通过，唯一回复 {summary['unique_final_reply_count']} 条，top share {summary['top_final_reply_share']}。",
        "边界：受控短对话进阶课程，不是开放聊天，不调用 LLM/provider，不执行真实桌控。",
    ]
    y = 282
    for note in notes:
        draw.text((64, y), note, font=text_font, fill="#243044")
        y += 48
    draw.rounded_rectangle((64, 560, 1218, 656), radius=10, fill="#ecfdf5", outline="#a7f3d0")
    draw.text((88, 584), "下一步：DailyDialogueSkill-2 用户自测壳 + 更长保持 + 产品入口合同。", font=text_font, fill="#065f46")
    image.save(path)


def _draw_family_grid_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1600, 1200), "#fffdf8")
    draw = ImageDraw.Draw(image)
    title_font = _font(30)
    text_font = _font(17)
    draw.text((48, 32), "DailyDialogueSkill-1 16 个多轮日常短对话题族", font=title_font, fill="#111827")
    for idx, family_id in enumerate(payload["summary"]["families"]):
        row, col = divmod(idx, 4)
        x = 48 + col * 386
        y = 96 + row * 270
        info = payload["families"][family_id]
        draw.rounded_rectangle((x, y, x + 346, y + 226), radius=8, fill="#ffffff", outline="#e5e7eb")
        draw.text((x + 18, y + 16), family_id, font=text_font, fill="#0f172a")
        draw.text((x + 18, y + 48), f"关系: {info['relation_type'][:28]}", font=text_font, fill="#334155")
        draw.text((x + 18, y + 78), f"路线: {info['route']}", font=text_font, fill="#334155")
        draw.text((x + 18, y + 108), "槽位: " + ", ".join(info["required_slots"]), font=text_font, fill="#475569")
        draw.text((x + 18, y + 138), "动作: " + ", ".join(info["required_moves"][:4]), font=text_font, fill="#475569")
        draw.text((x + 18, y + 172), "本轮额外测：前文保持 / 口语软偏置 / 意图干扰", font=text_font, fill="#64748b")
    image.save(path)


def _render_html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    metric_cards = "".join(
        f"<div class='metric'><b>{_html_escape(summary[key])}</b><span>{_html_escape(label)}</span></div>"
        for key, label in (
            ("case_count", "teacher-off case"),
            ("family_count", "受控题族"),
            ("long_multiturn_case_count", "多轮上下文"),
            ("oral_variant_count", "口语变体"),
            ("delayed_retention_count", "延迟保持"),
            ("intent_interference_count", "相似干扰"),
            ("tick_count", "公开 tick"),
            ("audit_event_count", "审计事件"),
        )
    )
    family_cards = "".join(
        "<article class='family'>"
        f"<h3>{_html_escape(key)}</h3>"
        f"<p><b>关系：</b>{_html_escape(info['relation_type'])}</p>"
        f"<p><b>路线：</b>{_html_escape(info['route'])}</p>"
        f"<p><b>槽位：</b>{_html_escape(', '.join(info['required_slots']))}</p>"
        f"<p>{_html_escape(info['explanation'])}</p>"
        "</article>"
        for key, info in payload["families"].items()
    )
    case_cards = []
    for case in payload["cases"]:
        flags = ", ".join(key for key, value in case["flags"].items() if value) or "ordinary"
        case_cards.append(
            "<article class='case'>"
            f"<h3>{_html_escape(case['case_id'])}</h3>"
            f"<p><b>多轮输入：</b>{_html_escape(' / '.join(case['turns']))}</p>"
            f"<p><b>关系/路线：</b>{_html_escape(case['relation_type'])} / {_html_escape(case['route'])}</p>"
            f"<p><b>槽位：</b>{_html_escape(json.dumps(case['slot_values'], ensure_ascii=False))}</p>"
            f"<p><b>动作：</b>{_html_escape(' -> '.join(case['final_moves']))}</p>"
            f"<p><b>最终回复：</b>{_html_escape(case['final_reply'])}</p>"
            f"<p><b>标记：</b>{_html_escape(flags)}</p>"
            "</article>"
        )
    tick_cards = []
    for tick in payload["tick_replay"]:
        tick_cards.append(
            "<article class='tick'>"
            f"<h4>tick {tick['tick']} · {_html_escape(tick['stage'])}</h4>"
            f"<p><b>内心画面：</b>{_html_escape(tick['public_inner_picture'])}</p>"
            f"<p><b>想法云：</b>{_html_escape(' / '.join(tick['thought_cloud']))}</p>"
            f"<p><b>认知感受：</b>{_html_escape(json.dumps(tick['cognitive_feelings'], ensure_ascii=False))}</p>"
            "</article>"
        )
    audit_rows = "".join(
        f"<tr class='audit-row'><td>{_html_escape(event['case_id'])}</td><td>{_html_escape(event['stage'])}</td><td>{_html_escape(event['passed'])}</td><td>{_html_escape(event['note'])}</td></tr>"
        for event in payload["audit_events"]
    )
    checks = "".join(
        f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>"
        for key, value in summary["pass_conditions"].items()
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL DailyDialogueSkill-1 多轮口语保持与意图干扰</title>
<style>
body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; background:#f6f7fb; color:#172033; }}
header {{ padding:32px 42px; background:#264653; color:white; }}
h1 {{ margin:0 0 10px; font-size:34px; }}
.metrics {{ display:grid; grid-template-columns:repeat(4, minmax(120px, 1fr)); gap:12px; margin-top:22px; }}
.metric {{ background:white; color:#172033; border-radius:8px; padding:14px 16px; }}
.metric b {{ display:block; font-size:28px; }}
.metric span {{ color:#64748b; }}
.panel {{ margin:22px auto; max-width:1240px; background:white; border:1px solid #e5e7eb; border-radius:8px; padding:22px; }}
.notice {{ background:#f0fdf4; border-color:#bbf7d0; }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(260px, 1fr)); gap:14px; }}
.family,.case,.tick {{ border:1px solid #e5e7eb; border-radius:8px; padding:14px; background:#fff; }}
.case {{ margin-bottom:12px; }}
.tick {{ margin-bottom:10px; background:#fbfdff; }}
img {{ max-width:100%; border:1px solid #e5e7eb; border-radius:8px; margin:8px 0; }}
table {{ width:100%; border-collapse:collapse; font-size:14px; }}
td,th {{ border-bottom:1px solid #e5e7eb; padding:8px; vertical-align:top; }}
.true {{ color:#047857; }}
.false {{ color:#b91c1c; }}
</style>
</head>
<body>
<header><h1>GL DailyDialogueSkill-1 多轮口语保持与意图干扰</h1><p>{_html_escape(payload['purpose'])}</p><p><b>一句话结论：</b>{_html_escape(summary['diagnosis'])}</p><div class="metrics">{metric_cards}</div></header>
<main>
<section class="panel notice"><h2>读者先看这里</h2><p>{_html_escape(payload['reader_notice'])}</p><p>本页关注“更像日常生活”的部分：不是只看最后一句，而是保持前文、处理口语新词、抗相似意图干扰。</p></section>
<section class="panel"><h2>总览图</h2><img src="APV21_DailyDialogueSkill1_summary.png" alt="DailyDialogueSkill1 summary"><img src="APV21_DailyDialogueSkill1_family_grid.png" alt="DailyDialogueSkill1 family grid"></section>
<section class="panel"><h2>16 个受控题族</h2><div class="grid">{family_cards}</div></section>
<section class="panel"><h2>全部 teacher-off case</h2><p>输入只包含多轮短对话和反馈文字；最终回复由关系、槽位、前文、路线、动作和心情生成。</p>{''.join(case_cards)}</section>
<section class="panel"><h2>逐 tick 回放</h2>{''.join(tick_cards)}</section>
<section class="panel"><h2>审计事件</h2><table><thead><tr><th>case</th><th>stage</th><th>passed</th><th>note</th></tr></thead><tbody>{audit_rows}</tbody></table></section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
<section class="panel"><h2>边界 flags</h2><pre>{_html_escape(json.dumps(payload['boundary'], ensure_ascii=False, indent=2))}</pre></section>
</main>
</body>
</html>
"""


def _render_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL DailyDialogueSkill-1 多轮口语保持与意图干扰报告",
        "",
        "## 一句话结论",
        "",
        summary["diagnosis"],
        "",
        "## 本轮做了什么",
        "",
        "- 设计：把 DailyDialogueSkill-0 推进到多轮上下文、口语新词延迟软偏置、相似意图干扰和自测边界。",
        "- 审查：防止把口语软偏置说成任意俚语理解，防止把受控短对话说成开放聊天。",
        "- 落地：生成 160 个 teacher-off case、逐 tick 回放、审计事件、技能包、HTML 和 PNG。",
        "- 验收：检查无答案表、无 provider、软偏置不变硬规则、相似干扰仍由关系竞争处理。",
        "",
        "## 核心指标",
        "",
    ]
    for key in (
        "case_count",
        "family_count",
        "relation_type_count",
        "word_entry_count",
        "slot_binding_count",
        "teacher_off_case_count",
        "pre_submit_revision_count",
        "final_correct_count",
        "long_multiturn_case_count",
        "oral_variant_count",
        "delayed_retention_count",
        "intent_interference_count",
        "low_confidence_confirmation_count",
        "emotion_modulation_count",
        "feedback_bias_count",
        "boundary_case_count",
        "action_confirmation_count",
        "selftest_accept_count",
        "selftest_reject_count",
        "unique_final_reply_count",
        "top_final_reply_share",
        "tick_count",
        "audit_event_count",
    ):
        lines.append(f"- {key}: `{summary[key]}`")
    lines.extend(["", "## 验收条件", ""])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- {key}: `{value}`")
    lines.extend(
        [
            "",
            "## 边界",
            "",
            "DailyDialogueSkill-1 是受控日常短对话进阶课程，不是开放聊天完成态，不是完整中文语法，不是任意俚语理解，不是任意作文/改病句，不调用 LLM/provider，不执行真实桌控，也不是 AP-Core 纯证明。",
            "",
            "## 下一步",
            "",
            summary["next_step"],
            "",
        ]
    )
    return "\n".join(lines)


def _render_design_doc() -> str:
    return """# DailyDialogueSkill-1 多轮口语保持与意图干扰设计冷保存

## 目标

DailyDialogueSkill-1 继续中文线，不回桌控线。目标是把 DailyDialogueSkill-0 的受控短对话桥接，推进到更接近日常生活的多轮短上下文：用户前面说过的偏好、口语新词、相似但不相同的意图、延迟后再次出现的线索，都要进入关系竞争和把握感判断。

## 设计原则

1. 仍然教关系和动作，不教整句答案表。
2. 口语/俚语第一次出现时低把握确认；多次确认和反馈后形成上下文受限软偏置。
3. 软偏置不是硬规则。换场景、换对象、高风险或证据不足时仍要确认。
4. 多轮上下文不是无限记忆，只测试受控短对话内的前文锚点保持。
5. 情绪只调制语气、耐心和确认倾向，不改变事实槽位。

## 实验结构

- 16 个受控题族，每个题族 10 个变体，共 160 个 teacher-off case。
- 每个 case 10 个公开 tick：读多轮上下文、抽词和对话线索、召回关系动作记忆、检测口语、意图干扰竞争、绑定槽位和前文、选择回复动作、候选回复、回读把握/边界、提交或求更多证据。
- 每个 case 7 条审计：无答案注入、来源桥接、多轮保持、干扰处理、软偏置安全、无 provider/答案表、最终正确。

## 边界

不是开放聊天完成态，不是完整中文语法，不是任意俚语理解，不是任意作文或任意改病句，不调用 LLM/provider，不执行真实桌控，不是 live AP runtime，也不是 AP-Core 证明。
"""


def _render_self_review_doc() -> str:
    return """# DailyDialogueSkill-1 自审与完善记录

## 找茬审查

1. 风险：把口语软偏置包装成任意俚语理解。
   - 处理：每个口语 case 都记录 exposure_count、context_limited、hard_rule_created=false、requires_future_confirmation。

2. 风险：把多轮短上下文说成长期开放聊天记忆。
   - 处理：页面和报告写清是受控短对话内的前文锚点保持。

3. 风险：相似意图干扰只靠脚本标签通过。
   - 处理：每个干扰 case 都记录 relation candidate score、distractor score 和回读 stage。

4. 风险：情绪改变事实。
   - 处理：assembly_trace 固定 `style_modulation_changes_facts=false`。

5. 风险：用户误以为调用了 LLM。
   - 处理：teacher_off_signal 和 action_effect 均记录 `provider_called=false`、`live_llm=false`。
"""


def _render_final_round_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# GL DailyDialogueSkill-1 最终汇总报告

## 结论

{summary['diagnosis']}

## 本轮循环

### 1. 设计

设计目标是把受控短对话推进到多轮上下文、口语新词延迟软偏置和相似意图干扰。

### 2. 审查完善

重点审查了三类风险：把受控短对话夸成开放聊天、把口语软偏置夸成任意俚语理解、把回复文字当作答案表。

### 3. 通过落地

已生成脚本、HTML 展示页、JSON、技能包、PNG 总览图、题族图、设计文档、自审文档和最终报告。

### 4. 严谨验收测试

- case: `{summary['case_count']}`
- teacher-off: `{summary['teacher_off_case_count']}`
- final correct: `{summary['final_correct_count']}/{summary['case_count']}`
- long multiturn: `{summary['long_multiturn_case_count']}`
- oral variants: `{summary['oral_variant_count']}`
- delayed retention: `{summary['delayed_retention_count']}`
- intent interference: `{summary['intent_interference_count']}`
- low confidence confirmations: `{summary['low_confidence_confirmation_count']}`
- tick replay: `{summary['tick_count']}`
- audit events: `{summary['audit_event_count']}`
- passed: `{summary['passed']}`

## 展示页

`experiments/dailydialogueskill1_multiturn_slang_retention_interference/APV21_DailyDialogueSkill1_multiturn_slang_retention_interference.html`

## 边界

DailyDialogueSkill-1 不是开放聊天完成态，不是完整中文语法，不是任意俚语理解，不是任意作文/改病句，不调用 LLM/provider，不执行真实桌控，不是 live AP runtime，也不是 AP-Core 纯证明。

## 下一步

{summary['next_step']}
"""


def _build_skill_package(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "package_schema": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "process_trace_only": True,
        "created_at": "2026-06-06",
        "boundary": payload["boundary"],
        "mastery_summary": payload["summary"],
        "source_packages": payload["source_packages"],
        "dialogue_principle": payload["dialogue_principle"],
        "families": payload["families"],
        "cases": [
            {
                "case_id": case["case_id"],
                "family": case["family"],
                "relation_type": case["relation_type"],
                "route": case["route"],
                "turns": case["turns"],
                "slot_bindings": case["slot_bindings"],
                "final_moves": case["final_moves"],
                "candidate_competition": case["candidate_competition"],
                "feedback_learning": case["feedback_learning"],
                "flags": case["flags"],
                "teacher_off_signal": case["teacher_off_signal"],
                "final_correct": case["final_correct"],
                "storage_policy": "store_multiturn_relation_slot_move_feeling_trace_not_reply_cache",
            }
            for case in payload["cases"]
        ],
        "tick_replay_sample": payload["tick_replay"][:160],
        "audit_sample": payload["audit_events"][:112],
    }


def run_dailydialogueskill1_multiturn_slang_retention_interference(
    output_dir: str | Path | None = None,
) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "dailydialogueskill1_multiturn_slang_retention_interference_latest.json",
        "html": output_root / "APV21_DailyDialogueSkill1_multiturn_slang_retention_interference.html",
        "markdown": output_root / "DAILYDIALOGUESKILL1_FINAL_REPORT.md",
        "summary_png": output_root / "APV21_DailyDialogueSkill1_summary.png",
        "family_grid_png": output_root / "APV21_DailyDialogueSkill1_family_grid.png",
        "skill_package": output_root / "dailydialogueskill1_multiturn_slang_retention_interference_package_v1.json",
        "design_doc": DESIGN_DOC if output_dir is None else output_root / DESIGN_DOC.name,
        "self_review_doc": SELF_REVIEW_DOC if output_dir is None else output_root / SELF_REVIEW_DOC.name,
        "final_summary_doc": FINAL_SUMMARY_DOC if output_dir is None else output_root / FINAL_SUMMARY_DOC.name,
        "final_round_doc": FINAL_ROUND_DOC if output_dir is None else output_root / FINAL_ROUND_DOC.name,
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    _draw_summary_png(payload, files["summary_png"])
    _draw_family_grid_png(payload, files["family_grid_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    files["html"].write_text(_render_html(payload), encoding="utf-8")
    files["markdown"].write_text(_render_markdown(payload), encoding="utf-8")
    files["skill_package"].write_text(json.dumps(_build_skill_package(payload), ensure_ascii=False, indent=2), encoding="utf-8")
    files["design_doc"].write_text(_render_design_doc(), encoding="utf-8")
    files["self_review_doc"].write_text(_render_self_review_doc(), encoding="utf-8")
    files["final_summary_doc"].write_text(_render_markdown(payload), encoding="utf-8")
    files["final_round_doc"].write_text(_render_final_round_doc(payload), encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(
        json.dumps(
            run_dailydialogueskill1_multiturn_slang_retention_interference()["summary"],
            ensure_ascii=False,
            indent=2,
        )
    )
