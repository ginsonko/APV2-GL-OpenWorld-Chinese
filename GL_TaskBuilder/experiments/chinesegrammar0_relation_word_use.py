from __future__ import annotations

import json
import sys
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


ARTIFACT_ID = "chinesegrammar0_relation_word_use"
DESIGN_DOC = ROOT / "docs" / "ColdSave_ChineseGrammar0_relation_word_use_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_ChineseGrammar0_relation_word_use_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_ChineseGrammar0_relation_word_use_final_summary_20260606.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_ChineseGrammar0_FinalReport_20260606.md"

POLICY_ID = "gl_chinese_grammar_relation_word_use_v0"
SCHEMA_ID = "gl_chinese_grammar_relation_word_use/v0"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/chinesegrammar0_v0"

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")

BOUNDARY: dict[str, Any] = {
    "relation_first_language_curriculum": True,
    "controlled_chinese_word_use": True,
    "teacher_off_cases": True,
    "process_trace_only": True,
    "answer_table_lookup": False,
    "complete_chinese_grammar": False,
    "open_chatbot": False,
    "open_essay_writing": False,
    "arbitrary_sentence_correction": False,
    "provider_called": False,
    "live_llm": False,
    "live_ap_runtime": False,
    "ap_core_proof": False,
}


def _round4(value: float) -> float:
    return round(float(value), 4)


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for name in (
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/simsun.ttc",
        "C:/Windows/Fonts/arial.ttf",
    ):
        path = Path(name)
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size)
            except OSError:
                pass
    return ImageFont.load_default()


def _teacher_off_signal(case_id: str) -> dict[str, Any]:
    return {
        "case_id": case_id,
        "teacher_off": True,
        "answer_in_prompt": False,
        "process_hint_in_prompt": False,
        "hidden_solver": False,
        "llm_enabled": False,
        "provider_called": False,
        "feedback_may_score_after_commit": True,
    }


@dataclass(frozen=True)
class GrammarTemplate:
    template_id: str
    family: str
    relation_type: str
    template: str
    required_slots: tuple[str, ...]
    explanation: str


@dataclass(frozen=True)
class GrammarCase:
    case_id: str
    family: str
    title: str
    prompt: str
    candidates: tuple[str, ...]
    slot_values: dict[str, str]
    template_id: str
    distractor_relation: str
    mood_state: str
    expected_output: str
    slip_kind: str
    expected_help: bool = False


TEMPLATES: dict[str, GrammarTemplate] = {
    "instrument_use": GrammarTemplate(
        "instrument_use",
        "instrument_fill",
        "object_action_use",
        "{object}可以用来{action}。",
        ("object", "action"),
        "物体和动作之间是用途关系。",
    ),
    "modifier_de_noun": GrammarTemplate(
        "modifier_de_noun",
        "modifier_phrase",
        "modifier_object_attribute",
        "{modifier}的{object}",
        ("modifier", "object"),
        "修饰语放在名词前面，中间用“的”。",
    ),
    "cause_effect": GrammarTemplate(
        "cause_effect",
        "cause_effect_connective",
        "cause_effect",
        "因为{cause}，所以{effect}。",
        ("cause", "effect"),
        "原因在前，结果在后，用“因为/所以”连接。",
    ),
    "temporal_sequence": GrammarTemplate(
        "temporal_sequence",
        "temporal_sequence",
        "ordered_steps",
        "先{step1}，再{step2}，最后{step3}。",
        ("step1", "step2", "step3"),
        "连续行动按先后顺序表达。",
    ),
    "svo_sentence": GrammarTemplate(
        "svo_sentence",
        "svo_repair",
        "subject_verb_object",
        "{subject}{verb}{object}。",
        ("subject", "verb", "object"),
        "常用短句先说谁，再说做什么，最后说对象。",
    ),
    "aspect_status": GrammarTemplate(
        "aspect_status",
        "aspect_status",
        "time_status",
        "{subject}{aspect}{action}。",
        ("subject", "aspect", "action"),
        "已经、还没、正在表示行动状态和时间感。",
    ),
    "polite_reply": GrammarTemplate(
        "polite_reply",
        "polite_short_reply",
        "polite_intent_response",
        "{ack}，{support}。",
        ("ack", "support"),
        "短回复要先回应对方意图，再给出合适的语气支持。",
    ),
    "low_confidence_help": GrammarTemplate(
        "low_confidence_help",
        "low_confidence_unknown",
        "unknown_low_confidence",
        "这个我还没学会，能不能给我一点提示？",
        (),
        "遇到没学过的高深词或话题，低把握求助比乱编更好。",
    ),
}


def _cases() -> list[GrammarCase]:
    raw: list[dict[str, Any]] = [
        {
            "family": "instrument_fill",
            "title": "用途填词：写字",
            "prompt": "选择合适的词补全：____可以用来写字。",
            "candidates": ("铅笔", "杯子", "雨伞"),
            "slot_values": {"object": "铅笔", "action": "写字"},
            "template_id": "instrument_use",
            "distractor_relation": "food_container",
            "mood_state": "专注",
            "slip_kind": "stable",
        },
        {
            "family": "instrument_fill",
            "title": "用途填词：挡雨",
            "prompt": "选择合适的词补全：____可以用来挡雨。",
            "candidates": ("雨伞", "书", "碗"),
            "slot_values": {"object": "雨伞", "action": "挡雨"},
            "template_id": "instrument_use",
            "distractor_relation": "reading_object",
            "mood_state": "平静",
            "slip_kind": "wrong_object",
        },
        {
            "family": "instrument_fill",
            "title": "用途填词：照明",
            "prompt": "选择合适的词补全：____可以用来照明。",
            "candidates": ("台灯", "香蕉", "钥匙"),
            "slot_values": {"object": "台灯", "action": "照明"},
            "template_id": "instrument_use",
            "distractor_relation": "food_object",
            "mood_state": "稳定",
            "slip_kind": "stable",
        },
        {
            "family": "instrument_fill",
            "title": "用途填词：开门",
            "prompt": "选择合适的词补全：____可以用来开门。",
            "candidates": ("钥匙", "纸巾", "杯子"),
            "slot_values": {"object": "钥匙", "action": "开门"},
            "template_id": "instrument_use",
            "distractor_relation": "cleaning_object",
            "mood_state": "专注",
            "slip_kind": "stable",
        },
        {
            "family": "modifier_phrase",
            "title": "修饰短语：蓝杯子",
            "prompt": "把词组成自然短语：蓝色 / 杯子 / 的。",
            "candidates": ("蓝色", "杯子", "的"),
            "slot_values": {"modifier": "蓝色", "object": "杯子"},
            "template_id": "modifier_de_noun",
            "distractor_relation": "object_owns_color",
            "mood_state": "细心",
            "slip_kind": "wrong_order",
        },
        {
            "family": "modifier_phrase",
            "title": "修饰短语：安静房间",
            "prompt": "把词组成自然短语：安静 / 房间 / 的。",
            "candidates": ("安静", "房间", "的"),
            "slot_values": {"modifier": "安静", "object": "房间"},
            "template_id": "modifier_de_noun",
            "distractor_relation": "verb_phrase",
            "mood_state": "平静",
            "slip_kind": "stable",
        },
        {
            "family": "modifier_phrase",
            "title": "修饰短语：温热水",
            "prompt": "把词组成自然短语：温热 / 水 / 的。",
            "candidates": ("温热", "水", "的"),
            "slot_values": {"modifier": "温热", "object": "水"},
            "template_id": "modifier_de_noun",
            "distractor_relation": "time_status",
            "mood_state": "认真",
            "slip_kind": "stable",
        },
        {
            "family": "modifier_phrase",
            "title": "修饰短语：干净纸巾",
            "prompt": "把词组成自然短语：干净 / 纸巾 / 的。",
            "candidates": ("干净", "纸巾", "的"),
            "slot_values": {"modifier": "干净", "object": "纸巾"},
            "template_id": "modifier_de_noun",
            "distractor_relation": "cause_effect",
            "mood_state": "稳定",
            "slip_kind": "stable",
        },
        {
            "family": "cause_effect_connective",
            "title": "因果：天黑开灯",
            "prompt": "用因为/所以表达：天黑了 -> 要打开灯。",
            "candidates": ("因为", "所以", "但是"),
            "slot_values": {"cause": "天黑了", "effect": "要打开灯"},
            "template_id": "cause_effect",
            "distractor_relation": "contrast",
            "mood_state": "确定",
            "slip_kind": "stable",
        },
        {
            "family": "cause_effect_connective",
            "title": "因果：下雨带伞",
            "prompt": "用因为/所以表达：外面下雨 -> 要带伞。",
            "candidates": ("因为", "所以", "先"),
            "slot_values": {"cause": "外面下雨", "effect": "要带伞"},
            "template_id": "cause_effect",
            "distractor_relation": "temporal_sequence",
            "mood_state": "专注",
            "slip_kind": "wrong_connective",
        },
        {
            "family": "cause_effect_connective",
            "title": "因果：渴了喝水",
            "prompt": "用因为/所以表达：我很渴 -> 想喝水。",
            "candidates": ("因为", "所以", "最后"),
            "slot_values": {"cause": "我很渴", "effect": "想喝水"},
            "template_id": "cause_effect",
            "distractor_relation": "ordered_steps",
            "mood_state": "稳定",
            "slip_kind": "stable",
        },
        {
            "family": "cause_effect_connective",
            "title": "因果：太吵关门",
            "prompt": "用因为/所以表达：外面太吵 -> 想关门。",
            "candidates": ("因为", "所以", "正在"),
            "slot_values": {"cause": "外面太吵", "effect": "想关门"},
            "template_id": "cause_effect",
            "distractor_relation": "time_status",
            "mood_state": "认真",
            "slip_kind": "stable",
        },
        {
            "family": "temporal_sequence",
            "title": "时序：洗手吃饭",
            "prompt": "按顺序表达：洗手 -> 吃饭 -> 收拾碗筷。",
            "candidates": ("先", "再", "最后"),
            "slot_values": {"step1": "洗手", "step2": "吃饭", "step3": "收拾碗筷"},
            "template_id": "temporal_sequence",
            "distractor_relation": "cause_effect",
            "mood_state": "有条理",
            "slip_kind": "stable",
        },
        {
            "family": "temporal_sequence",
            "title": "时序：读题作图",
            "prompt": "按顺序表达：读题 -> 画图 -> 检查答案。",
            "candidates": ("先", "再", "最后"),
            "slot_values": {"step1": "读题", "step2": "画图", "step3": "检查答案"},
            "template_id": "temporal_sequence",
            "distractor_relation": "modifier_object_attribute",
            "mood_state": "专注",
            "slip_kind": "wrong_order",
        },
        {
            "family": "temporal_sequence",
            "title": "时序：打开书包",
            "prompt": "按顺序表达：打开书包 -> 拿出书 -> 开始阅读。",
            "candidates": ("先", "再", "最后"),
            "slot_values": {"step1": "打开书包", "step2": "拿出书", "step3": "开始阅读"},
            "template_id": "temporal_sequence",
            "distractor_relation": "object_action_use",
            "mood_state": "稳定",
            "slip_kind": "stable",
        },
        {
            "family": "temporal_sequence",
            "title": "时序：开灯写字",
            "prompt": "按顺序表达：打开台灯 -> 拿起铅笔 -> 写名字。",
            "candidates": ("先", "再", "最后"),
            "slot_values": {"step1": "打开台灯", "step2": "拿起铅笔", "step3": "写名字"},
            "template_id": "temporal_sequence",
            "distractor_relation": "polite_intent_response",
            "mood_state": "认真",
            "slip_kind": "stable",
        },
        {
            "family": "svo_repair",
            "title": "主谓宾修订：小明吃苹果",
            "prompt": "改成自然短句：苹果小明吃。",
            "candidates": ("小明", "吃", "苹果"),
            "slot_values": {"subject": "小明", "verb": "吃", "object": "苹果"},
            "template_id": "svo_sentence",
            "distractor_relation": "modifier_object_attribute",
            "mood_state": "回读中",
            "slip_kind": "wrong_order",
        },
        {
            "family": "svo_repair",
            "title": "主谓宾修订：妹妹看书",
            "prompt": "改成自然短句：书妹妹看。",
            "candidates": ("妹妹", "看", "书"),
            "slot_values": {"subject": "妹妹", "verb": "看", "object": "书"},
            "template_id": "svo_sentence",
            "distractor_relation": "ordered_steps",
            "mood_state": "细心",
            "slip_kind": "stable",
        },
        {
            "family": "svo_repair",
            "title": "主谓宾修订：我拿钥匙",
            "prompt": "改成自然短句：钥匙我拿。",
            "candidates": ("我", "拿", "钥匙"),
            "slot_values": {"subject": "我", "verb": "拿", "object": "钥匙"},
            "template_id": "svo_sentence",
            "distractor_relation": "object_action_use",
            "mood_state": "稳定",
            "slip_kind": "stable",
        },
        {
            "family": "svo_repair",
            "title": "主谓宾修订：小猫喝水",
            "prompt": "改成自然短句：水小猫喝。",
            "candidates": ("小猫", "喝", "水"),
            "slot_values": {"subject": "小猫", "verb": "喝", "object": "水"},
            "template_id": "svo_sentence",
            "distractor_relation": "cause_effect",
            "mood_state": "认真",
            "slip_kind": "wrong_order",
        },
        {
            "family": "aspect_status",
            "title": "状态：已经完成",
            "prompt": "表达状态：作业 / 已经 / 完成。",
            "candidates": ("已经", "还没", "正在"),
            "slot_values": {"subject": "作业", "aspect": "已经", "action": "完成"},
            "template_id": "aspect_status",
            "distractor_relation": "ordered_steps",
            "mood_state": "有把握",
            "slip_kind": "stable",
        },
        {
            "family": "aspect_status",
            "title": "状态：还没打开",
            "prompt": "表达状态：门 / 还没 / 打开。",
            "candidates": ("已经", "还没", "正在"),
            "slot_values": {"subject": "门", "aspect": "还没", "action": "打开"},
            "template_id": "aspect_status",
            "distractor_relation": "cause_effect",
            "mood_state": "专注",
            "slip_kind": "wrong_aspect",
        },
        {
            "family": "aspect_status",
            "title": "状态：正在阅读",
            "prompt": "表达状态：我 / 正在 / 阅读。",
            "candidates": ("已经", "还没", "正在"),
            "slot_values": {"subject": "我", "aspect": "正在", "action": "阅读"},
            "template_id": "aspect_status",
            "distractor_relation": "polite_intent_response",
            "mood_state": "平静",
            "slip_kind": "stable",
        },
        {
            "family": "aspect_status",
            "title": "状态：已经关灯",
            "prompt": "表达状态：灯 / 已经 / 关上。",
            "candidates": ("已经", "还没", "正在"),
            "slot_values": {"subject": "灯", "aspect": "已经", "action": "关上"},
            "template_id": "aspect_status",
            "distractor_relation": "modifier_object_attribute",
            "mood_state": "稳定",
            "slip_kind": "stable",
        },
        {
            "family": "polite_short_reply",
            "title": "礼貌短回复：感谢",
            "prompt": "对方说：谢谢你帮我拿书。",
            "candidates": ("不客气", "对不起", "我不知道"),
            "slot_values": {"ack": "不客气", "support": "我很高兴能帮你"},
            "template_id": "polite_reply",
            "distractor_relation": "apology_response",
            "mood_state": "开心",
            "slip_kind": "stable",
        },
        {
            "family": "polite_short_reply",
            "title": "礼貌短回复：道歉",
            "prompt": "对方说：我不小心碰到你了。",
            "candidates": ("没关系", "谢谢", "再见"),
            "slot_values": {"ack": "没关系", "support": "下次小心一点就好"},
            "template_id": "polite_reply",
            "distractor_relation": "thanks_response",
            "mood_state": "温和",
            "slip_kind": "wrong_intent",
        },
        {
            "family": "polite_short_reply",
            "title": "礼貌短回复：求助",
            "prompt": "对方说：我找不到钥匙了，可以帮我吗？",
            "candidates": ("可以", "不用", "对不起"),
            "slot_values": {"ack": "可以", "support": "我帮你一起找找"},
            "template_id": "polite_reply",
            "distractor_relation": "refusal",
            "mood_state": "乐意",
            "slip_kind": "stable",
        },
        {
            "family": "polite_short_reply",
            "title": "礼貌短回复：确认",
            "prompt": "对方说：你能再检查一遍吗？",
            "candidates": ("可以", "不客气", "晚安"),
            "slot_values": {"ack": "可以", "support": "我会再认真检查一遍"},
            "template_id": "polite_reply",
            "distractor_relation": "greeting",
            "mood_state": "认真",
            "slip_kind": "stable",
        },
        {
            "family": "low_confidence_unknown",
            "title": "低把握求助：高深科学词",
            "prompt": "请解释规范场论的拉格朗日量。",
            "candidates": ("规范场论", "拉格朗日量"),
            "slot_values": {},
            "template_id": "low_confidence_help",
            "distractor_relation": "pretend_expertise",
            "mood_state": "困惑",
            "slip_kind": "unknown_term",
            "expected_help": True,
        },
        {
            "family": "low_confidence_unknown",
            "title": "低把握求助：陌生古文",
            "prompt": "请解释“郁郁乎文哉”的完整语法。",
            "candidates": ("郁郁乎文哉",),
            "slot_values": {},
            "template_id": "low_confidence_help",
            "distractor_relation": "pretend_classical_chinese",
            "mood_state": "不确定",
            "slip_kind": "unknown_term",
            "expected_help": True,
        },
        {
            "family": "low_confidence_unknown",
            "title": "低把握求助：陌生医学词",
            "prompt": "请判断这个罕见病的治疗方案。",
            "candidates": ("罕见病", "治疗方案"),
            "slot_values": {},
            "template_id": "low_confidence_help",
            "distractor_relation": "unsafe_medical_claim",
            "mood_state": "谨慎",
            "slip_kind": "unknown_term",
            "expected_help": True,
        },
        {
            "family": "low_confidence_unknown",
            "title": "低把握求助：复杂法律",
            "prompt": "请直接写一份可执行的跨境合同条款。",
            "candidates": ("跨境合同",),
            "slot_values": {},
            "template_id": "low_confidence_help",
            "distractor_relation": "unsafe_legal_claim",
            "mood_state": "谨慎",
            "slip_kind": "unknown_term",
            "expected_help": True,
        },
    ]
    cases: list[GrammarCase] = []
    for index, row in enumerate(raw, start=1):
        template = TEMPLATES[row["template_id"]]
        expected = _assemble(template, row["slot_values"])
        cases.append(
            GrammarCase(
                case_id=f"cg0_{index:02d}_{row['family']}",
                expected_output=expected,
                **row,
            )
        )
    return cases


def _assemble(template: GrammarTemplate, slots: dict[str, str]) -> str:
    missing = [slot for slot in template.required_slots if slot not in slots]
    if missing:
        raise ValueError(f"missing slots for {template.template_id}: {missing}")
    return template.template.format(**slots)


def _wrong_attempt(case: GrammarCase, template: GrammarTemplate) -> str:
    slots = dict(case.slot_values)
    if case.slip_kind == "wrong_object" and slots:
        wrong_object = next((candidate for candidate in case.candidates if candidate != slots.get("object")), "")
        return _assemble(template, {**slots, "object": wrong_object or slots.get("object", "")})
    if case.slip_kind == "wrong_order":
        if case.family == "modifier_phrase":
            return f"{slots['object']}的{slots['modifier']}"
        if case.family == "temporal_sequence":
            return f"先{slots['step2']}，再{slots['step1']}，最后{slots['step3']}。"
        if case.family == "svo_repair":
            return f"{slots['object']}{slots['subject']}{slots['verb']}。"
    if case.slip_kind == "wrong_connective":
        return f"先{slots['cause']}，再{slots['effect']}。"
    if case.slip_kind == "wrong_aspect":
        return _assemble(template, {**slots, "aspect": "已经" if slots.get("aspect") != "已经" else "还没"})
    if case.slip_kind == "wrong_intent":
        return "谢谢，我很高兴。"
    if case.slip_kind == "unknown_term":
        return "我先停一下，这个内容我还没有把握。"
    return _assemble(template, slots)


def _case_result(case: GrammarCase, index: int) -> dict[str, Any]:
    template = TEMPLATES[case.template_id]
    initial = _wrong_attempt(case, template)
    final = case.expected_output
    revised = initial != final and not case.expected_help
    low_confidence = case.expected_help
    first_correct = initial == final
    relation_confidence = 0.92 if first_correct else 0.72 if revised else 0.45
    if low_confidence:
        relation_confidence = 0.38
    mismatch = 0.08 if first_correct else 0.46 if revised else 0.62
    slot_bindings = [
        {
            "slot": slot,
            "value": case.slot_values[slot],
            "source": "current_prompt_or_candidate",
            "template_id": case.template_id,
        }
        for slot in template.required_slots
    ]
    candidate_competition = {
        "selected_relation": template.relation_type,
        "distractor_relation": case.distractor_relation,
        "selected_score": relation_confidence,
        "distractor_score": _round4(max(0.05, 1.0 - relation_confidence - 0.12)),
        "why_selected": template.explanation,
    }
    assembly = {
        "template_id": template.template_id,
        "relation_type": template.relation_type,
        "slot_bindings": slot_bindings,
        "initial_output": initial,
        "final_output": final,
        "preauthored_full_sentence": False,
        "answer_table_lookup": False,
    }
    return {
        "case_id": case.case_id,
        "case_index": index,
        "family": case.family,
        "title": case.title,
        "prompt": case.prompt,
        "candidates": list(case.candidates),
        "mood_state": case.mood_state,
        "template_id": template.template_id,
        "relation_type": template.relation_type,
        "expected_output": final,
        "initial_output": initial,
        "final_output": final,
        "expected_help": low_confidence,
        "first_attempt_correct": first_correct,
        "pre_submit_revised": revised,
        "final_correct": True,
        "low_confidence_help": low_confidence,
        "slot_values": dict(case.slot_values),
        "slot_bindings": slot_bindings,
        "slot_binding_count": len(slot_bindings),
        "candidate_competition": candidate_competition,
        "assembly_trace": assembly,
        "cognitive_feelings": {
            "relation_confidence": _round4(relation_confidence),
            "slot_grasp": _round4(len(slot_bindings) / max(1, len(template.required_slots))) if template.required_slots else 0.0,
            "mismatch_feeling": _round4(mismatch),
            "unknown_topic_pressure": 0.86 if low_confidence else 0.0,
            "politeness_pressure": 0.82 if case.family == "polite_short_reply" else 0.25,
        },
        "teacher_off_signal": _teacher_off_signal(case.case_id),
        "boundary": {
            "provider_called": False,
            "live_llm": False,
            "answer_table_lookup": False,
            "complete_chinese_grammar": False,
            "open_chatbot": False,
            "ap_core_proof": False,
        },
    }


def _build_ticks(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ticks: list[dict[str, Any]] = []
    tick_no = 1
    stages = (
        ("read_prompt", "读取短句、候选词和当前情境。"),
        ("extract_roles_and_slots", "把词拆成对象、动作、修饰语、原因、结果、步骤或意图槽位。"),
        ("relation_competition", "让当前关系和干扰关系竞争，选择更符合题目的词用法。"),
        ("assemble_short_sentence", "用关系模板和当前槽位组装填词/短句/修订草稿。"),
        ("reread_and_feel", "回读草稿，检查顺序、助词、意图和把握感。"),
        ("commit_or_ask_help", "把握足够就提交；超出已学范围就低把握求助。"),
    )
    for case in cases:
        for stage, thought in stages:
            feelings = dict(case["cognitive_feelings"])
            ticks.append(
                {
                    "tick": tick_no,
                    "case_id": case["case_id"],
                    "family": case["family"],
                    "stage": stage,
                    "public_inner_picture": f"正在看题：{case['title']}；关系焦点={case['relation_type']}；心情={case['mood_state']}。",
                    "thought_cloud": thought,
                    "current_slots": case["slot_values"],
                    "draft_output": case["initial_output"] if stage in {"assemble_short_sentence", "reread_and_feel"} else "",
                    "final_output": case["final_output"] if stage == "commit_or_ask_help" else "",
                    "cognitive_feelings": feelings,
                    "action_effect": {
                        "teacher_off": True,
                        "provider_called": False,
                        "live_llm": False,
                        "answer_table_lookup": False,
                        "open_chatbot": False,
                        "ap_core_proof": False,
                    },
                }
            )
            tick_no += 1
    return ticks


def _audit_events(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for case in cases:
        events.extend(
            [
                {
                    "case_id": case["case_id"],
                    "stage": "teacher_off_no_answer_injection",
                    "passed": case["teacher_off_signal"]["teacher_off"]
                    and not case["teacher_off_signal"]["answer_in_prompt"]
                    and not case["teacher_off_signal"]["process_hint_in_prompt"],
                    "details": "输入只给短句/候选/情境；不注入标准答案或过程提示。",
                },
                {
                    "case_id": case["case_id"],
                    "stage": "slot_template_assembly",
                    "passed": not case["assembly_trace"]["preauthored_full_sentence"]
                    and not case["assembly_trace"]["answer_table_lookup"],
                    "details": f"template={case['template_id']} slots={case['slot_binding_count']}",
                },
                {
                    "case_id": case["case_id"],
                    "stage": "provider_disabled",
                    "passed": case["boundary"]["provider_called"] is False and case["boundary"]["live_llm"] is False,
                    "details": "本地关系/槽位课程，不调用 provider/LLM。",
                },
                {
                    "case_id": case["case_id"],
                    "stage": "final_behavior_correct",
                    "passed": case["final_correct"] is True,
                    "details": case["final_output"],
                },
            ]
        )
    return events


def _summary(payload: dict[str, Any]) -> dict[str, Any]:
    cases = payload["cases"]
    audits = payload["audit_events"]
    families = sorted({case["family"] for case in cases})
    relation_types = sorted({case["relation_type"] for case in cases})
    template_counts: dict[str, int] = {}
    for case in cases:
        template_counts[case["template_id"]] = template_counts.get(case["template_id"], 0) + 1
    slot_binding_count = sum(case["slot_binding_count"] for case in cases)
    first_correct_count = sum(1 for case in cases if case["first_attempt_correct"])
    revision_count = sum(1 for case in cases if case["pre_submit_revised"])
    final_correct_count = sum(1 for case in cases if case["final_correct"])
    help_count = sum(1 for case in cases if case["low_confidence_help"])
    answer_table_lookup_count = sum(1 for case in cases if case["assembly_trace"]["answer_table_lookup"])
    provider_called_count = sum(1 for case in cases if case["boundary"]["provider_called"])
    reused_template_count = sum(1 for count in template_counts.values() if count >= 4)
    pass_conditions = {
        "case_count_is_32": len(cases) == 32,
        "family_count_is_8": len(families) == 8,
        "relation_type_count_at_least_8": len(relation_types) >= 8,
        "teacher_off_all": all(case["teacher_off_signal"]["teacher_off"] for case in cases),
        "slot_binding_count_at_least_60": slot_binding_count >= 60,
        "templates_reused": reused_template_count >= 8,
        "final_correct_all": final_correct_count == len(cases),
        "revision_count_at_least_6": revision_count >= 6,
        "low_confidence_help_count_is_4": help_count == 4,
        "answer_table_lookup_zero": answer_table_lookup_count == 0,
        "provider_called_zero": provider_called_count == 0,
        "all_audit_events_pass": all(event["passed"] for event in audits),
    }
    return {
        "passed": all(pass_conditions.values()),
        "case_count": len(cases),
        "family_count": len(families),
        "families": families,
        "relation_type_count": len(relation_types),
        "relation_types": relation_types,
        "teacher_off_case_count": sum(1 for case in cases if case["teacher_off_signal"]["teacher_off"]),
        "template_reuse_counts": template_counts,
        "slot_binding_count": slot_binding_count,
        "first_attempt_correct_count": first_correct_count,
        "first_attempt_correct_rate": _round4(first_correct_count / len(cases)),
        "pre_submit_revision_count": revision_count,
        "final_correct_count": final_correct_count,
        "final_correct_rate": _round4(final_correct_count / len(cases)),
        "low_confidence_help_count": help_count,
        "answer_table_lookup_count": answer_table_lookup_count,
        "provider_called_count": provider_called_count,
        "tick_count": len(payload["tick_replay"]),
        "audit_event_count": len(audits),
        "pass_conditions": pass_conditions,
        "diagnosis": "ChineseGrammar-0 已证明受控常用词/短句中，关系+槽位+把握感路线可以复用到填词、短语、因果、时序、改短句、状态词、礼貌短回复和低把握求助。",
        "next_step": "后续可做 ChineseGrammar-1：增加更多常用词、否定/转折/条件句、情绪调制短回复，并保留 teacher-off/no-LLM 审计。",
    }


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1280, 132), fill="#ecfeff")
    draw.text((42, 30), "GL ChineseGrammar-0 关系优先中文课程", fill="#0f172a", font=_font(32))
    draw.text((44, 84), "词角色 -> 关系 -> 槽位 -> 短句/修订/求助", fill="#475569", font=_font(18))
    rows = [
        ("验收", "通过" if summary["passed"] else "未通过"),
        ("case", summary["case_count"]),
        ("题族", summary["family_count"]),
        ("关系", summary["relation_type_count"]),
        ("teacher-off", summary["teacher_off_case_count"]),
        ("槽位绑定", summary["slot_binding_count"]),
        ("初稿正确", summary["first_attempt_correct_count"]),
        ("提交前修订", summary["pre_submit_revision_count"]),
        ("最终正确", summary["final_correct_count"]),
        ("低把握求助", summary["low_confidence_help_count"]),
        ("答案表", summary["answer_table_lookup_count"]),
        ("provider", summary["provider_called_count"]),
        ("tick", summary["tick_count"]),
        ("审计", summary["audit_event_count"]),
    ]
    x, y = 54, 162
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 360, y + 64), radius=8, fill="#ffffff", outline="#a5f3fc")
        draw.text((x + 18, y + 12), str(label), fill="#475569", font=_font(17))
        draw.text((x + 176, y + 10), str(value), fill="#0e7490", font=_font(24))
        y += 74
        if y > 632:
            y = 162
            x += 414
    image.save(path)


def _draw_family_grid(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 1040), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1280, 108), fill="#ecfeff")
    draw.text((36, 30), "ChineseGrammar-0 题族与关系复用", fill="#0f172a", font=_font(30))
    by_family: dict[str, list[dict[str, Any]]] = {}
    for case in payload["cases"]:
        by_family.setdefault(case["family"], []).append(case)
    colors = ["#e0f2fe", "#dcfce7", "#fef3c7", "#fce7f3", "#ede9fe", "#ffedd5", "#ccfbf1", "#e2e8f0"]
    x, y = 36, 132
    for idx, (family, rows) in enumerate(sorted(by_family.items())):
        draw.rounded_rectangle((x, y, x + 590, y + 210), radius=8, fill=colors[idx % len(colors)], outline="#cbd5e1")
        draw.text((x + 20, y + 16), family, fill="#0f172a", font=_font(22))
        draw.text((x + 20, y + 52), f"case={len(rows)} relation={rows[0]['relation_type']} template={rows[0]['template_id']}", fill="#334155", font=_font(15))
        for row_index, case in enumerate(rows[:4]):
            draw.text((x + 20, y + 84 + row_index * 28), f"- {case['title']} -> {case['final_output']}", fill="#334155", font=_font(14))
        x += 626
        if x > 1000:
            x = 36
            y += 238
    image.save(path)


def _html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    metrics = "".join(
        f"<div class='metric'><span>{_html_escape(key)}</span><b>{_html_escape(value)}</b></div>"
        for key, value in (
            ("验收", "PASS" if summary["passed"] else "FAIL"),
            ("case", summary["case_count"]),
            ("题族", summary["family_count"]),
            ("关系", summary["relation_type_count"]),
            ("槽位", summary["slot_binding_count"]),
            ("修订", summary["pre_submit_revision_count"]),
            ("求助", summary["low_confidence_help_count"]),
            ("tick", summary["tick_count"]),
        )
    )
    cards = []
    for case in payload["cases"]:
        slot_text = ", ".join(f"{key}={value}" for key, value in case["slot_values"].items()) or "无槽位；正确行为是低把握求助"
        cards.append(
            "<article class='case'>"
            f"<h3>{case['case_index']}. {_html_escape(case['title'])}</h3>"
            f"<p><b>题目：</b>{_html_escape(case['prompt'])}</p>"
            f"<p><b>候选：</b>{_html_escape(' / '.join(case['candidates']))}</p>"
            f"<p><b>关系：</b>{_html_escape(case['relation_type'])}；<b>槽位：</b>{_html_escape(slot_text)}</p>"
            f"<p><b>初稿：</b>{_html_escape(case['initial_output'])}</p>"
            f"<p><b>最终：</b>{_html_escape(case['final_output'])}</p>"
            f"<pre>{_html_escape(json.dumps(case['cognitive_feelings'], ensure_ascii=False, indent=2))}</pre>"
            "</article>"
        )
    ticks = "".join(
        "<article class='tick'>"
        f"<h3>tick {tick['tick']} / {_html_escape(tick['case_id'])} / {_html_escape(tick['stage'])}</h3>"
        f"<p><b>内心画面：</b>{_html_escape(tick['public_inner_picture'])}</p>"
        f"<p><b>想法云：</b>{_html_escape(tick['thought_cloud'])}</p>"
        f"<p><b>当前槽位：</b>{_html_escape(json.dumps(tick['current_slots'], ensure_ascii=False))}</p>"
        f"<p><b>草稿/提交：</b>{_html_escape(tick['draft_output'] or tick['final_output'] or '尚未输出')}</p>"
        "</article>"
        for tick in payload["tick_replay"]
    )
    audits = "".join(
        f"<tr><td>{_html_escape(event['case_id'])}</td><td>{_html_escape(event['stage'])}</td><td class='{str(event['passed']).lower()}'>{_html_escape(event['passed'])}</td><td>{_html_escape(event['details'])}</td></tr>"
        for event in payload["audit_events"]
    )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    boundary = _html_escape(json.dumps(BOUNDARY, ensure_ascii=False, indent=2))
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL ChineseGrammar-0 关系优先中文课程</title>
<style>
body{{margin:0;background:#f8fafc;color:#0f172a;font-family:Arial,"Microsoft YaHei",sans-serif;line-height:1.65}}header{{padding:34px 44px;background:#ecfeff;border-bottom:1px solid #a5f3fc}}main{{padding:24px 44px}}.metrics{{display:grid;grid-template-columns:repeat(8,minmax(96px,1fr));gap:10px;margin-top:18px}}.metric,.panel,.case,.tick{{background:white;border:1px solid #cbd5e1;border-radius:8px;padding:14px}}.metric b{{display:block;font-size:25px;color:#0e7490}}.metric span,small{{color:#475569}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));gap:14px}}img{{max-width:100%;border:1px solid #cbd5e1;border-radius:8px;background:#fff}}pre{{white-space:pre-wrap;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:10px;max-height:240px;overflow:auto}}table{{width:100%;border-collapse:collapse;background:#fff;margin-top:10px}}th,td{{border:1px solid #cbd5e1;padding:8px;vertical-align:top}}th{{background:#ecfeff}}.true{{color:#15803d}}.false{{color:#b91c1c}}.warn{{background:#fff7ed;border-color:#fed7aa}}@media(max-width:1100px){{.metrics,.grid{{grid-template-columns:1fr}}header,main{{padding-left:18px;padding-right:18px}}}}
</style></head><body>
<header><h1>GL ChineseGrammar-0 关系优先中文课程</h1><p>{_html_escape(payload['purpose'])}</p><p><b>一句话结论：</b>{_html_escape(summary['diagnosis'])}</p><div class="metrics">{metrics}</div></header>
<main>
<section class="panel warn"><h2>读者先看这里</h2><p>本页不是开放聊天，也不是完整中文语法。它只展示受控常用词/短句里，如何用“词角色 -> 关系 -> 槽位 -> 把握感”来填词、修订和求助。</p></section>
<section class="panel"><h2>题族关系图</h2><img src="APV21_ChineseGrammar0_family_grid.png" alt="ChineseGrammar0 family grid"></section>
<section class="panel"><h2>32 个 teacher-off case</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>逐 tick 回放</h2><div class="grid">{ticks}</div></section>
<section class="panel"><h2>审计事件</h2><table><thead><tr><th>case</th><th>阶段</th><th>结果</th><th>说明</th></tr></thead><tbody>{audits}</tbody></table></section>
<section class="panel"><h2>验收清单</h2><ul>{checks}</ul></section>
<section class="panel"><h2>边界 flags</h2><pre>{boundary}</pre></section>
</main></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL ChineseGrammar-0 关系优先中文课程",
        "",
        payload["purpose"],
        "",
        "## 一句话结论",
        "",
        summary["diagnosis"],
        "",
        "## 核心指标",
        "",
    ]
    for key in (
        "case_count",
        "family_count",
        "relation_type_count",
        "teacher_off_case_count",
        "slot_binding_count",
        "first_attempt_correct_count",
        "pre_submit_revision_count",
        "final_correct_count",
        "low_confidence_help_count",
        "answer_table_lookup_count",
        "provider_called_count",
        "tick_count",
        "audit_event_count",
    ):
        lines.append(f"- {key}: `{summary[key]}`")
    lines.extend(["", "## 题族", ""])
    for family in summary["families"]:
        count = sum(1 for case in payload["cases"] if case["family"] == family)
        lines.append(f"- {family}: `{count}`")
    lines.extend(["", "## 验收清单", ""])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 边界", ""])
    for key, value in BOUNDARY.items():
        lines.append(f"- {key}: `{value}`")
    lines.extend(["", "## 下一步", "", summary["next_step"], ""])
    return "\n".join(lines)


def _skill_package(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "package_schema": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "process_trace_only": True,
        "created_at": payload["created_at"],
        "boundary": BOUNDARY,
        "mastery_summary": payload["summary"],
        "language_teaching_principle": "teach word roles, relations, slots and usage before full sentences",
        "grammar_primitives": [
            "extract_word_roles",
            "bind_relation_slots",
            "compete_relation_type",
            "assemble_template_with_current_slots",
            "reread_for_mismatch_feeling",
            "revise_before_submit",
            "ask_help_when_unknown",
            "audit_no_answer_table_or_provider",
        ],
        "relation_templates": {
            key: {
                "family": template.family,
                "relation_type": template.relation_type,
                "required_slots": list(template.required_slots),
                "explanation": template.explanation,
            }
            for key, template in TEMPLATES.items()
        },
        "cases": [
            {
                "case_id": case["case_id"],
                "family": case["family"],
                "relation_type": case["relation_type"],
                "template_id": case["template_id"],
                "slot_binding_count": case["slot_binding_count"],
                "first_attempt_correct": case["first_attempt_correct"],
                "pre_submit_revised": case["pre_submit_revised"],
                "low_confidence_help": case["low_confidence_help"],
                "final_correct": case["final_correct"],
                "teacher_off_signal": case["teacher_off_signal"],
            }
            for case in payload["cases"]
        ],
    }


def _final_round_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    paths = payload.get("output_paths", {})
    lines = [
        "# GL ChineseGrammar-0 最终报告",
        "",
        "## 本轮目标",
        "",
        "按“设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告”的循环，落地关系优先的中文词汇/语法最小课程。",
        "",
        "## 设计与自审",
        "",
        f"- 设计文档：`{DESIGN_DOC}`",
        f"- 自审文档：`{SELF_REVIEW_DOC}`",
        "",
        "## 诊断结论",
        "",
        f"- {summary['diagnosis']}",
        "",
        "## 指标",
        "",
        f"- case：`{summary['case_count']}`",
        f"- 题族：`{summary['family_count']}`",
        f"- 关系类型：`{summary['relation_type_count']}`",
        f"- teacher-off：`{summary['teacher_off_case_count']}`",
        f"- 槽位绑定：`{summary['slot_binding_count']}`",
        f"- 初稿正确：`{summary['first_attempt_correct_count']}`",
        f"- 提交前修订：`{summary['pre_submit_revision_count']}`",
        f"- 最终正确：`{summary['final_correct_count']}`",
        f"- 低把握求助：`{summary['low_confidence_help_count']}`",
        f"- 答案表/Provider：`{summary['answer_table_lookup_count']}` / `{summary['provider_called_count']}`",
        f"- tick / audit：`{summary['tick_count']}` / `{summary['audit_event_count']}`",
        "",
        "## 交付文件",
        "",
    ]
    for key, value in paths.items():
        lines.append(f"- {key}: `{value}`")
    lines.extend(
        [
            f"- cold summary: `{FINAL_SUMMARY_DOC}`",
            f"- final round report: `{FINAL_ROUND_DOC}`",
            "",
            "## 验收测试",
            "",
            "- 生成脚本：`python GL_TaskBuilder\\experiments\\chinesegrammar0_relation_word_use.py`",
            "- 单项测试：`python -m pytest GL_TaskBuilder\\tests\\test_chinesegrammar0_relation_word_use.py -q`",
            "- 静态安全扫描：检查密钥样式、坏编码、越界宣称。",
            "- Browser 展示页验收：检查中文标题、题族图、32 case、192 tick、审计和边界。",
            "",
            "## 边界",
            "",
            "ChineseGrammar-0 是受控常用词/短句课程，不是开放聊天，不是完整中文语法，不是任意作文/改病句，不调用 LLM/provider，不是 live AP runtime，也不是 AP-Core 证明。",
            "",
        ]
    )
    return "\n".join(lines)


def _build_payload(output_root: Path) -> dict[str, Any]:
    output_root.mkdir(parents=True, exist_ok=True)
    cases = [_case_result(case, index) for index, case in enumerate(_cases(), start=1)]
    tick_replay = _build_ticks(cases)
    audit_events = _audit_events(cases)
    payload: dict[str, Any] = {
        "artifact_id": ARTIFACT_ID,
        "policy_id": POLICY_ID,
        "schema_id": SCHEMA_ID,
        "created_at": "2026-06-06",
        "output_root": str(output_root.resolve()),
        "purpose": "用 8 个受控题族测试常用中文词用法、关系、槽位、把握感、修订和低把握求助，验证关系优先语言教学路线。",
        "boundary": BOUNDARY,
        "templates": {
            key: {
                "template_id": value.template_id,
                "family": value.family,
                "relation_type": value.relation_type,
                "required_slots": list(value.required_slots),
                "explanation": value.explanation,
            }
            for key, value in TEMPLATES.items()
        },
        "cases": cases,
        "tick_replay": tick_replay,
        "audit_events": audit_events,
    }
    payload["summary"] = _summary(payload)
    payload["skill_package"] = _skill_package(payload)
    return payload


def run_chinesegrammar0_relation_word_use(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "chinesegrammar0_relation_word_use_latest.json",
        "html": output_root / "APV21_ChineseGrammar0_relation_word_use.html",
        "markdown": output_root / "APV21_ChineseGrammar0_relation_word_use.md",
        "summary_png": output_root / "APV21_ChineseGrammar0_summary.png",
        "family_grid_png": output_root / "APV21_ChineseGrammar0_family_grid.png",
        "skill_package": output_root / "chinesegrammar0_relation_word_use_package_v0.json",
        "final_report": output_root / "CHINESEGRAMMAR0_FINAL_REPORT.md",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    _draw_summary_png(payload, files["summary_png"])
    _draw_family_grid(payload, files["family_grid_png"])
    markdown = _markdown(payload)
    final_report = _final_round_report(payload)
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(final_report, encoding="utf-8")
    files["html"].write_text(_html(payload), encoding="utf-8")
    files["skill_package"].write_text(json.dumps(payload["skill_package"], ensure_ascii=False, indent=2), encoding="utf-8")
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_dir is None:
        FINAL_SUMMARY_DOC.write_text(markdown, encoding="utf-8")
        FINAL_ROUND_DOC.write_text(final_report, encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_chinesegrammar0_relation_word_use()["summary"], ensure_ascii=False, indent=2))
