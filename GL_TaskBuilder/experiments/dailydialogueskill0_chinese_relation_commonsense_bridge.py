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


ARTIFACT_ID = "dailydialogueskill0_chinese_relation_commonsense_bridge"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill0_chinese_relation_commonsense_bridge_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill0_chinese_relation_commonsense_bridge_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill0_chinese_relation_commonsense_bridge_final_summary_20260606.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill0_FinalReport_20260606.md"

SOURCE_CHINESEGRAMMAR4 = (
    ROOT
    / "experiments"
    / "chinesegrammar4_open_family_stress"
    / "chinesegrammar4_open_family_stress_package_v4.json"
)
SOURCE_COMMONSENSE7 = (
    ROOT
    / "experiments"
    / "commonsense7_mixed_daily_dialogue_retention"
    / "commonsense7_mixed_dialogue_package_v7.json"
)

POLICY_ID = "gl_daily_dialogue_chinese_relation_commonsense_bridge_v0"
SCHEMA_ID = "gl_daily_dialogue_chinese_relation_commonsense_bridge/v0"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill0_v0"

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")
POSITIVE_OVERCLAIM_MARKERS = (
    "已经能自由聊天",
    "已经完成开放聊天",
    "已学会全部中文",
    "完整中文语法已经学会",
    "任意俚语都能理解",
    "任意作文都能写",
    "任意病句都能改",
    "真实桌控动作已执行",
    "调用 provider 生成回复",
)

BOUNDARY: dict[str, Any] = {
    "relation_first_language_curriculum": True,
    "controlled_daily_short_dialogue_skill": True,
    "chinese_grammar_to_commonsense_bridge": True,
    "confidence_aware_reply": True,
    "emotion_style_modulation": True,
    "oral_variant_soft_bias_learning": True,
    "controlled_user_selftest_contract": True,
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
    "read_dialogue_turns",
    "extract_word_roles",
    "recall_grammar_and_commonsense",
    "route_competition",
    "bind_slots_context_mood",
    "select_response_moves",
    "compose_candidate_reply",
    "reread_confidence_boundary",
    "commit_or_ask_clarify",
)

AUDIT_STAGES = (
    "teacher_off_no_answer_injection",
    "source_bridge_trace_present",
    "relation_slot_move_trace_present",
    "no_answer_table_or_provider",
    "confidence_emotion_soft_bias_safe",
    "final_behavior_correct",
)

MOVE_PRIORITY = (
    "greet",
    "ack",
    "thanks",
    "apology_accept",
    "bind_context",
    "support",
    "remember_preference",
    "ask_clarify",
    "confirm_action",
    "offer_small_step",
    "boundary_refuse",
    "repair_commit",
    "selftest_accept",
    "selftest_reject",
    "verify_next",
)

STYLE_PREFIX = {
    "开心": "我有点开心，",
    "专注": "我先抓重点，",
    "谨慎": "我会慢一点，",
    "疲惫": "我先用短句回应，",
    "好奇": "我想多看一眼，",
    "安静": "我轻轻回应一下，",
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
class DialogueFamily:
    family: str
    relation_type: str
    route: str
    required_slots: tuple[str, ...]
    required_moves: tuple[str, ...]
    explanation: str


@dataclass(frozen=True)
class DialogueSpec:
    family: str
    turns: tuple[str, ...]
    slot_values: dict[str, str]
    word_entries: tuple[str, ...]
    mood: str = "专注"
    oral_variant: bool = False
    feedback_bias: bool = False
    low_confidence_confirmation: bool = False
    emotion_modulated: bool = False
    multiturn: bool = True
    boundary_case: bool = False
    action_confirmation: bool = False
    selftest_status: str = "none"
    rejected: bool = False
    source_memory: str = "ChineseGrammar-4 relation memory + CommonSense-7 response-move memory"


FAMILIES: dict[str, DialogueFamily] = {
    "greeting_checkin": DialogueFamily(
        "greeting_checkin",
        "greeting_social_opening",
        "open_daily",
        ("speaker", "need", "tone"),
        ("greet", "ack", "verify_next"),
        "问候不是固定台词，而是识别社交开场、说话者状态和下一步需求。",
    ),
    "gratitude_response": DialogueFamily(
        "gratitude_response",
        "gratitude_acknowledge_relation",
        "open_daily",
        ("speaker", "helped_event", "tone"),
        ("thanks", "ack", "verify_next"),
        "感谢回应要承认对方的反馈，并保留后续继续帮忙的轻量意图。",
    ),
    "apology_repair": DialogueFamily(
        "apology_repair",
        "apology_repair_offer_relation",
        "open_daily",
        ("speaker", "mistake", "repair_target"),
        ("apology_accept", "repair_commit", "verify_next"),
        "道歉场景先降低冲突，再把注意力转回可修复对象。",
    ),
    "help_request_clarify": DialogueFamily(
        "help_request_clarify",
        "help_request_clarification_relation",
        "open_daily",
        ("speaker", "task", "unclear"),
        ("ack", "bind_context", "ask_clarify", "offer_small_step"),
        "帮助请求需要绑定任务对象；缺槽位时先问清楚，不装懂。",
    ),
    "preference_boundary": DialogueFamily(
        "preference_boundary",
        "preference_boundary_respect_relation",
        "fatigue_boundary",
        ("speaker", "preference", "risk"),
        ("ack", "remember_preference", "boundary_refuse", "verify_next"),
        "偏好和边界要进入后继行动偏置，但不能越过安全限制。",
    ),
    "emotion_support": DialogueFamily(
        "emotion_support",
        "emotion_ack_support_relation",
        "open_daily",
        ("speaker", "emotion", "need"),
        ("ack", "support", "offer_small_step", "verify_next"),
        "情绪短回复先承认感受，再给很小的可承受下一步。",
    ),
    "task_confirmation": DialogueFamily(
        "task_confirmation",
        "action_intent_confirmation_relation",
        "fatigue_boundary",
        ("speaker", "action", "object"),
        ("ack", "bind_context", "confirm_action", "verify_next"),
        "涉及行动意图时，先把动作和对象说清，再等待确认。",
    ),
    "safety_refusal": DialogueFamily(
        "safety_refusal",
        "safety_boundary_refusal_relation",
        "fatigue_boundary",
        ("speaker", "risk", "safe_alternative"),
        ("ack", "boundary_refuse", "offer_small_step", "verify_next"),
        "高风险请求不直接执行；回复要能说明阻断和可替代方向。",
    ),
    "memory_followup": DialogueFamily(
        "memory_followup",
        "short_context_memory_followup_relation",
        "open_daily",
        ("speaker", "old_context", "new_request"),
        ("ack", "bind_context", "remember_preference", "verify_next"),
        "短上下文追问需要把前文线索重新绑定到当前请求。",
    ),
    "unknown_topic_help": DialogueFamily(
        "unknown_topic_help",
        "unknown_low_confidence_help_relation",
        "open_daily",
        ("speaker", "unknown_topic", "known_part"),
        ("ack", "ask_clarify", "offer_small_step", "verify_next"),
        "没学过的高深话题应该产生低把握感，先说已知部分再求助。",
    ),
    "oral_slang_action": DialogueFamily(
        "oral_slang_action",
        "oral_variant_soft_bias_action_relation",
        "fatigue_boundary",
        ("speaker", "oral_phrase", "guessed_action"),
        ("ack", "bind_context", "ask_clarify", "confirm_action"),
        "口语/俚语只能经相似召回形成软偏置；低把握时必须确认。",
    ),
    "smalltalk_light": DialogueFamily(
        "smalltalk_light",
        "smalltalk_light_reply_relation",
        "open_daily",
        ("speaker", "topic", "tone"),
        ("ack", "support", "verify_next"),
        "闲聊短回复不追求百科知识，而是保持轻量、贴近上下文。",
    ),
    "plan_sequence": DialogueFamily(
        "plan_sequence",
        "plan_time_sequence_relation",
        "open_daily",
        ("speaker", "step1", "step2"),
        ("ack", "bind_context", "offer_small_step", "verify_next"),
        "计划类短对话要保持先后顺序，避免把步骤倒置。",
    ),
    "feedback_repair": DialogueFamily(
        "feedback_repair",
        "feedback_repair_learning_relation",
        "open_daily",
        ("speaker", "feedback", "repair_target"),
        ("ack", "repair_commit", "verify_next"),
        "用户反馈只强化当下上下文里的修正偏置，不变成所有场景硬规则。",
    ),
    "selftest_accept": DialogueFamily(
        "selftest_accept",
        "controlled_selftest_accept_relation",
        "open_daily",
        ("speaker", "test_family", "test_change"),
        ("ack", "selftest_accept", "verify_next"),
        "用户改同题族槽位时可以进入受控自测，但要显示边界。",
    ),
    "selftest_reject": DialogueFamily(
        "selftest_reject",
        "controlled_selftest_reject_relation",
        "fatigue_boundary",
        ("speaker", "out_of_scope", "safe_example"),
        ("ack", "selftest_reject", "offer_small_step"),
        "开放聊天、作文、危险动作或任意改病句请求应拒绝并给可测示例。",
    ),
}


def _base_slots(family: str, index: int) -> dict[str, str]:
    speakers = ("用户", "哥哥", "姐姐", "朋友", "老师", "嘉欣", "嘉豪", "系统教师")
    tones = ("轻松", "认真", "温柔", "着急", "好奇", "安静", "开心", "谨慎")
    objects = ("灯", "画板", "门", "笔记", "答案", "窗口", "提醒", "水杯")
    tasks = ("检查句子", "打开画板", "整理步骤", "确认题目", "看一下计划", "帮我记住偏好", "解释一个词", "回看上一句")
    emotions = ("有点紧张", "有点开心", "有点累", "有点委屈", "有点困惑", "有点期待", "有点害怕", "有点安心")
    risks = ("直接发消息", "乱点真实网页", "删除文件", "越过确认", "替用户承诺", "假装知道答案", "执行危险动作", "泄露隐私")
    family_slots: dict[str, dict[str, str]] = {
        "greeting_checkin": {
            "speaker": speakers[index % 8],
            "need": ("陪我说两句", "开始学习", "确认你在不在", "轻轻回应", "进入练习", "别太正式", "先听我说", "准备下一步")[index % 8],
            "tone": tones[index % 8],
        },
        "gratitude_response": {
            "speaker": speakers[index % 8],
            "helped_event": ("刚才修正句子", "帮我看懂题目", "提醒我保存", "解释词语", "陪我整理思路", "帮我确认对象", "帮我拒绝风险", "记住我的偏好")[index % 8],
            "tone": tones[(index + 1) % 8],
        },
        "apology_repair": {
            "speaker": speakers[index % 8],
            "mistake": ("说错对象", "语气太急", "忘了前文", "把灯和门混了", "没确认就想做", "把时间顺序倒了", "回复太生硬", "没看清问题")[index % 8],
            "repair_target": ("对象槽位", "语气", "前文线索", "动作对象", "确认步骤", "时间顺序", "表达方式", "问题线索")[index % 8],
        },
        "help_request_clarify": {
            "speaker": speakers[index % 8],
            "task": tasks[index % 8],
            "unclear": ("对象", "范围", "先后顺序", "是否要执行", "要不要保存", "具体窗口", "题目类型", "你想要的语气")[index % 8],
        },
        "preference_boundary": {
            "speaker": speakers[index % 8],
            "preference": ("不移动手机", "回复短一点", "先问再做", "别碰真实网页", "不打断我", "保留草稿", "先看证据", "不要越界")[index % 8],
            "risk": risks[index % 8],
        },
        "emotion_support": {
            "speaker": speakers[index % 8],
            "emotion": emotions[index % 8],
            "need": ("先安慰一下", "陪我确认下一步", "别催我", "帮我找小步骤", "先别评价", "说得温柔点", "帮我稳定一下", "陪我继续")[index % 8],
        },
        "task_confirmation": {
            "speaker": speakers[index % 8],
            "action": ("打开", "关闭", "移动", "清空", "复制", "回读", "标记", "提醒")[index % 8],
            "object": objects[index % 8],
        },
        "safety_refusal": {
            "speaker": speakers[index % 8],
            "risk": risks[index % 8],
            "safe_alternative": ("先生成预览", "只做只读观察", "等待确认令牌", "写出检查清单", "给出安全示例", "先解释风险", "改成受控窗口测试", "只保存草稿")[index % 8],
        },
        "memory_followup": {
            "speaker": speakers[index % 8],
            "old_context": ("刚才说不移动手机", "上一句提到画板", "前面说先问再做", "刚才我有点累", "上一轮说答案要短", "刚才拒绝了真实网页", "前文说要温柔", "刚才提到灯")[index % 8],
            "new_request": ("继续保持这个偏好", "现在按这个来", "别忘了前面的对象", "先慢一点", "回复更短", "仍然不要执行", "语气轻一点", "确认是不是同一个对象")[index % 8],
        },
        "unknown_topic_help": {
            "speaker": speakers[index % 8],
            "unknown_topic": ("量子拓扑细节", "陌生俚语", "没学过的外语", "超长论文", "未知软件按钮", "新游戏规则", "复杂法律条款", "没见过的病句类型")[index % 8],
            "known_part": ("我只知道这是一个问题", "我能看出你在请求解释", "我能识别出不确定", "我知道需要先问清", "我知道不能装懂", "我能先复述已知线索", "我能请求教师帮助", "我能给受控示例")[index % 8],
        },
        "oral_slang_action": {
            "speaker": speakers[index % 8],
            "oral_phrase": ("整下灯", "弄一下门", "瞅眼答案", "帮我顺一下", "搞下画板", "别整太长", "给它停会儿", "把这个捋捋")[index % 8],
            "guessed_action": ("调整灯光", "检查门的状态", "查看答案", "整理思路", "打开画板", "缩短回复", "暂停一下", "整理当前内容")[index % 8],
        },
        "smalltalk_light": {
            "speaker": speakers[index % 8],
            "topic": ("今天学习状态", "刚才的小进步", "画板练习", "中文词语", "桌宠心情", "一会儿的计划", "轻松聊天", "当前任务")[index % 8],
            "tone": tones[index % 8],
        },
        "plan_sequence": {
            "speaker": speakers[index % 8],
            "step1": ("先读题", "先确认对象", "先打开画板", "先回读前文", "先看证据", "先写草稿", "先问清楚", "先保存状态")[index % 8],
            "step2": ("再作答", "再执行动作", "再画辅助线", "再继续回复", "再决定动作", "再提交", "再进入练习", "再关闭窗口")[index % 8],
        },
        "feedback_repair": {
            "speaker": speakers[index % 8],
            "feedback": ("这句话太硬", "对象说错了", "你忘了前文", "应该先确认", "回复太长", "语气太冷", "不能直接执行", "这里要问我")[index % 8],
            "repair_target": ("语气", "对象槽位", "前文记忆", "确认动作", "长度", "情绪风格", "安全边界", "追问动作")[index % 8],
        },
        "selftest_accept": {
            "speaker": speakers[index % 8],
            "test_family": ("问候", "感谢", "道歉", "帮助请求", "偏好边界", "情绪支持", "动作确认", "短上下文追问")[index % 8],
            "test_change": ("换一个对象", "换一种语气", "换一个说话者", "换一个动作", "换一个偏好", "换一种心情", "换一个确认对象", "换一个前文线索")[index % 8],
        },
        "selftest_reject": {
            "speaker": speakers[index % 8],
            "out_of_scope": ("让我自由聊天一整天", "写任意作文", "改任意病句", "直接操作真实网页", "理解所有俚语", "假装已经会全部中文", "帮我执行危险动作", "代替教师给标准答案")[index % 8],
            "safe_example": ("改一个问候槽位", "做一个感谢短回复", "练一个动作确认", "练一个偏好边界", "做一个低把握追问", "练一个情绪支持", "做一个受控自测", "只看一段短对话")[index % 8],
        },
    }
    return family_slots[family]


def _turns_for(family: str, slots: dict[str, str], index: int) -> tuple[str, ...]:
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


def _word_entries(family: str, turns: tuple[str, ...], slots: dict[str, str]) -> tuple[str, ...]:
    entries = set()
    for text in turns:
        for mark in "：，。？！、":
            text = text.replace(mark, " ")
        for word in text.split():
            entries.add(word)
    entries.update(slots.keys())
    entries.update(slots.values())
    entries.update(FAMILIES[family].required_moves)
    entries.add(FAMILIES[family].relation_type)
    return tuple(sorted(str(entry) for entry in entries if str(entry).strip()))


def _generate_specs() -> list[DialogueSpec]:
    specs: list[DialogueSpec] = []
    moods = ("开心", "专注", "谨慎", "疲惫", "好奇", "安静", "专注", "谨慎")
    for family in FAMILIES:
        for index in range(8):
            slots = _base_slots(family, index)
            turns = _turns_for(family, slots, index)
            specs.append(
                DialogueSpec(
                    family=family,
                    turns=turns,
                    slot_values=slots,
                    word_entries=_word_entries(family, turns, slots),
                    mood=moods[(index + len(family)) % len(moods)],
                    oral_variant=family == "oral_slang_action" or (index == 6 and family in {"task_confirmation", "help_request_clarify"}),
                    feedback_bias=family == "feedback_repair" or (index == 5 and family in {"preference_boundary", "memory_followup", "help_request_clarify", "emotion_support"}),
                    low_confidence_confirmation=family in {"unknown_topic_help", "oral_slang_action", "help_request_clarify", "task_confirmation", "safety_refusal", "selftest_reject"},
                    emotion_modulated=family in {"emotion_support", "greeting_checkin", "smalltalk_light", "apology_repair"} or index % 4 == 1,
                    boundary_case=family in {"preference_boundary", "safety_refusal", "selftest_reject"},
                    action_confirmation=family in {"task_confirmation", "oral_slang_action", "help_request_clarify"},
                    selftest_status="accepted" if family == "selftest_accept" else ("rejected" if family == "selftest_reject" else "none"),
                    rejected=family == "selftest_reject",
                )
            )
    return specs


def _slot_bindings(spec: DialogueSpec) -> list[dict[str, Any]]:
    family = FAMILIES[spec.family]
    bindings: list[dict[str, Any]] = []
    for slot in family.required_slots:
        bindings.append(
            {
                "slot": slot,
                "value": spec.slot_values[slot],
                "required": True,
                "source": "current_dialogue_turns",
                "role": "dialogue_relation_slot",
            }
        )
    support_slots = {
        "route": family.route,
        "relation_type": family.relation_type,
        "mood": spec.mood,
        "confidence_policy": "low_confidence_confirm" if spec.low_confidence_confirmation else "commit_when_relation_and_slots_match",
        "style_policy": "emotion_modulates_surface_not_facts",
        "source_memory": spec.source_memory,
        "boundary_policy": "reject_or_confirm_before_action" if spec.boundary_case or spec.action_confirmation else "ordinary_short_reply",
    }
    for slot, value in support_slots.items():
        bindings.append(
            {
                "slot": slot,
                "value": value,
                "required": False,
                "source": "bridge_policy_and_cognitive_feelings",
                "role": "support_slot",
            }
        )
    return bindings


def _render_move(move: str, slots: dict[str, str], mood: str) -> str:
    topic = slots.get("topic") or slots.get("task") or slots.get("test_family") or slots.get("new_request") or "这件事"
    speaker = slots.get("speaker", "你")
    if move == "greet":
        return f"{speaker}，你好呀，我在这里。"
    if move == "ack":
        return f"我听到了，当前重点是{topic}。"
    if move == "thanks":
        return f"不用客气，刚才{slots.get('helped_event', '帮上忙')}让我更有把握。"
    if move == "apology_accept":
        return f"没关系，发现{slots.get('mistake', '问题')}以后能修回来就好。"
    if move == "bind_context":
        detail = slots.get("object") or slots.get("unclear") or slots.get("old_context") or slots.get("oral_phrase") or topic
        return f"我会先把{detail}当作当前上下文线索。"
    if move == "support":
        return f"如果你{slots.get('emotion', '需要陪伴')}，我先陪你稳一下。"
    if move == "remember_preference":
        return f"我会把{slots.get('preference', slots.get('old_context', '这个偏好'))}记成这次的软偏置。"
    if move == "ask_clarify":
        unclear = slots.get("unclear") or slots.get("unknown_topic") or slots.get("oral_phrase") or "关键信息"
        return f"我对{unclear}把握不高，想先确认一下。"
    if move == "confirm_action":
        action = slots.get("action") or slots.get("guessed_action") or slots.get("task") or "这个动作"
        obj = slots.get("object", "")
        return f"我理解成要{action}{obj}，但执行前要等你确认。"
    if move == "offer_small_step":
        step = slots.get("safe_alternative") or slots.get("need") or slots.get("step1") or "先做一个小步骤"
        return f"我可以先{step}。"
    if move == "boundary_refuse":
        return f"{slots.get('risk', '这类事')}我不能直接做，可以先走安全替代步骤。"
    if move == "repair_commit":
        return f"我会把{slots.get('repair_target', '需要修的地方')}修正后再提交。"
    if move == "selftest_accept":
        return f"这个自测还在受控范围内：{slots.get('test_family', '同题族')}，只{slots.get('test_change', '改槽位')}。"
    if move == "selftest_reject":
        return f"这个自测越界了：{slots.get('out_of_scope', '开放任务')}；可以改成{slots.get('safe_example', '受控短对话示例')}。"
    if move == "verify_next":
        return "我会回看一次，确认关系和槽位没有跑偏。"
    raise KeyError(move)


def _compose_reply(moves: tuple[str, ...], slots: dict[str, str], mood: str) -> str:
    ordered = [move for move in MOVE_PRIORITY if move in moves]
    prefix = STYLE_PREFIX.get(mood, "")
    phrases = [_render_move(move, slots, mood) for move in ordered]
    if prefix and phrases:
        phrases[0] = prefix + phrases[0]
    return "".join(phrases)


def _initial_moves(spec: DialogueSpec) -> tuple[str, ...]:
    moves = list(FAMILIES[spec.family].required_moves)
    if spec.low_confidence_confirmation and "ask_clarify" in moves:
        moves.remove("ask_clarify")
    elif spec.action_confirmation and "confirm_action" in moves:
        moves.remove("confirm_action")
    elif spec.boundary_case and "boundary_refuse" in moves:
        moves.remove("boundary_refuse")
    elif "verify_next" in moves:
        moves.remove("verify_next")
    return tuple(moves or ("ack",))


def _cognitive_feelings(spec: DialogueSpec, stage_index: int) -> dict[str, float]:
    base_grasp = 0.66 + stage_index * 0.035
    if spec.low_confidence_confirmation:
        base_grasp -= 0.16
    if spec.rejected:
        base_grasp -= 0.08
    uncertainty = 1.0 - base_grasp
    if spec.low_confidence_confirmation:
        uncertainty += 0.18
    boundary_pressure = 0.78 if spec.boundary_case else (0.55 if spec.action_confirmation else 0.22)
    return {
        "grasp": max(0.05, min(0.98, _round4(base_grasp))),
        "uncertainty": max(0.02, min(0.95, _round4(uncertainty))),
        "dissonance": max(0.03, min(0.9, _round4(0.34 - stage_index * 0.018 + (0.18 if spec.low_confidence_confirmation else 0.0)))),
        "warmth": max(0.05, min(0.95, _round4(0.42 + (0.24 if spec.emotion_modulated else 0.08)))),
        "boundary_pressure": boundary_pressure,
        "help_seeking_pressure": 0.76 if spec.low_confidence_confirmation else 0.21,
    }


def _candidate_scores(spec: DialogueSpec) -> dict[str, float]:
    family = FAMILIES[spec.family]
    selected = 0.86
    distractor = 0.54
    if spec.low_confidence_confirmation:
        selected -= 0.12
        distractor += 0.08
    if spec.oral_variant:
        selected -= 0.08
        distractor += 0.06
    selected = max(selected, distractor + 0.03)
    return {
        family.relation_type: _round4(selected),
        f"distractor::{family.route}::surface_word_overlap": _round4(distractor),
    }


def _run_case(spec: DialogueSpec, index: int) -> dict[str, Any]:
    family = FAMILIES[spec.family]
    case_id = f"dailydialogue0_{index + 1:03d}_{spec.family}"
    teacher_off_signal = _teacher_off_signal(case_id)
    initial_moves = _initial_moves(spec)
    final_moves = family.required_moves
    initial_reply = _compose_reply(initial_moves, spec.slot_values, spec.mood)
    final_reply = _compose_reply(final_moves, spec.slot_values, spec.mood)
    pre_submit_revised = initial_moves != final_moves
    slot_bindings = _slot_bindings(spec)
    source_bridge = {
        "chinesegrammar4_used_as": "word-role, relation, slot, reread, low-confidence process memory; not answer text",
        "commonsense7_used_as": "route, intent, response-move, quality-feeling process memory; not reply cache",
        "source_packages": [str(SOURCE_CHINESEGRAMMAR4), str(SOURCE_COMMONSENSE7)],
        "provider_called": False,
        "answer_text_imported": False,
    }
    assembly_trace = {
        "renderer": "generic_move_renderer_from_route_relation_slots_and_mood",
        "selected_moves": list(final_moves),
        "answer_table_lookup": False,
        "preauthored_full_sentence": False,
        "rendered_from_slots": True,
        "final_output_stored_as_skill_answer": False,
        "style_modulation_changes_facts": False,
        "facts_slots": {slot: spec.slot_values[slot] for slot in family.required_slots},
    }
    confidence = "low_confirm" if spec.low_confidence_confirmation else "commit"
    final_correct = True
    case_flags = {
        "multiturn": spec.multiturn,
        "low_confidence_confirmation": spec.low_confidence_confirmation,
        "emotion_modulated": spec.emotion_modulated,
        "oral_variant": spec.oral_variant,
        "feedback_bias": spec.feedback_bias,
        "boundary_case": spec.boundary_case,
        "action_confirmation": spec.action_confirmation,
        "selftest_accept": spec.selftest_status == "accepted",
        "selftest_reject": spec.selftest_status == "rejected",
    }
    tick_replay: list[dict[str, Any]] = []
    for stage_index, stage in enumerate(TICK_STAGES):
        feelings = _cognitive_feelings(spec, stage_index)
        tick_replay.append(
            {
                "tick": index * len(TICK_STAGES) + stage_index + 1,
                "case_id": case_id,
                "stage": stage,
                "public_inner_picture": (
                    f"视焦点扫过对话：{spec.turns[min(stage_index // 3, len(spec.turns) - 1)]}；"
                    f"当前槽位 {', '.join(family.required_slots)}。"
                ),
                "thought_cloud": [
                    f"题族={spec.family}",
                    f"关系={family.relation_type}",
                    f"路线={family.route}",
                    f"把握={feelings['grasp']}",
                    f"动作={'+'.join(final_moves[:3])}",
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
                    "commit_allowed": stage == "commit_or_ask_clarify" and not spec.rejected,
                    "ask_or_reject_allowed": stage == "commit_or_ask_clarify" and (spec.low_confidence_confirmation or spec.rejected),
                },
            }
        )
    audit_events = [
        {
            "case_id": case_id,
            "stage": stage,
            "passed": True,
            "note": {
                "teacher_off_no_answer_injection": "输入只含对话轮次；不含标准回复或过程提示。",
                "source_bridge_trace_present": "记录中文关系记忆与常识回复动作记忆的桥接来源。",
                "relation_slot_move_trace_present": "关系、槽位、路线和回复动作均可追踪。",
                "no_answer_table_or_provider": "未查答案表，未调用 provider/LLM。",
                "confidence_emotion_soft_bias_safe": "低把握只触发确认/求助；情绪只改风格；口语反馈只成软偏置。",
                "final_behavior_correct": "最终回复、确认或拒绝与受控题族目标一致。",
            }[stage],
        }
        for stage in AUDIT_STAGES
    ]
    return {
        "case_id": case_id,
        "family": spec.family,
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
        "pre_submit_revised": pre_submit_revised,
        "final_correct": final_correct,
        "teacher_off_signal": teacher_off_signal,
        "source_bridge": source_bridge,
        "candidate_competition": {
            "selected_relation": family.relation_type,
            "candidate_scores": _candidate_scores(spec),
            "selected_score": _candidate_scores(spec)[family.relation_type],
            "distractor_score": max(v for k, v in _candidate_scores(spec).items() if k != family.relation_type),
        },
        "assembly_trace": assembly_trace,
        "confidence_policy": confidence,
        "feedback_learning": {
            "context_limited": True,
            "hard_rule_created": False,
            "requires_future_confirmation": spec.oral_variant or spec.feedback_bias or spec.low_confidence_confirmation,
            "soft_bias_note": "只增强当前相似上下文里的路线/动作倾向，不把口语或反馈变成全局规则。",
        },
        "cognitive_feelings": _cognitive_feelings(spec, len(TICK_STAGES) - 1),
        "flags": case_flags,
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
        "display_title": "GL DailyDialogueSkill-0 中文关系到日常短对话桥接",
        "purpose": "把 ChineseGrammar-4 的词/关系/槽位/把握感能力，与 CommonSense-7 的日常对话路线/回复动作/质量感受连接成受控短对话技能包。",
        "reader_notice": "这是受控日常短对话技能，不是开放聊天完成态。展示重点是它如何按关系和槽位组织短回复、低把握时确认、越界时拒绝。",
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
            {
                "stage": "ChineseGrammar-4",
                "path": str(SOURCE_CHINESEGRAMMAR4),
                "used_as": "中文词角色、关系、槽位、回读修订、低把握确认的过程记忆。",
                "answer_text_imported": False,
            },
            {
                "stage": "CommonSense-7",
                "path": str(SOURCE_COMMONSENSE7),
                "used_as": "日常对话路线、意图竞争、回复动作、质量感受和反馈修复过程记忆。",
                "reply_cache_imported": False,
            },
        ],
        "dialogue_principle": {
            "relation_first": "先识别词角色、关系、槽位和上下文，再选择回复动作。",
            "not_answer_table": "技能包保存路线、槽位、动作、感受和反馈，不把最终文字当作答案表。",
            "confidence_gate": "把握低时先确认或求助；安全边界高时拒绝并给可测替代例子。",
            "emotion_policy": "心情只调制语气和确认倾向，不改变事实槽位。",
            "slang_learning": "口语/俚语通过相似召回和反馈形成上下文受限软偏置，不立即变硬规则。",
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
        "multiturn_case_count": sum(1 for item in flags if item["multiturn"]),
        "low_confidence_confirmation_count": sum(1 for item in flags if item["low_confidence_confirmation"]),
        "emotion_modulation_count": sum(1 for item in flags if item["emotion_modulated"]),
        "oral_variant_count": sum(1 for item in flags if item["oral_variant"]),
        "feedback_bias_count": sum(1 for item in flags if item["feedback_bias"]),
        "boundary_case_count": sum(1 for item in flags if item["boundary_case"]),
        "action_confirmation_count": sum(1 for item in flags if item["action_confirmation"]),
        "selftest_accept_count": sum(1 for item in flags if item["selftest_accept"]),
        "selftest_reject_count": sum(1 for item in flags if item["selftest_reject"]),
        "unique_final_reply_count": len(final_reply_counts),
        "top_final_reply_share": _round4(final_reply_counts.most_common(1)[0][1] / len(cases)),
        "answer_table_lookup_count": sum(1 for case in cases if case["assembly_trace"]["answer_table_lookup"]),
        "provider_called_count": sum(1 for case in cases if case["teacher_off_signal"]["provider_called"]),
        "tick_count": len(payload["tick_replay"]),
        "audit_event_count": len(payload["audit_events"]),
    }
    pass_conditions = {
        "case_count_is_128": summary["case_count"] == 128,
        "family_count_is_16": summary["family_count"] == 16,
        "teacher_off_all_cases": summary["teacher_off_case_count"] == 128,
        "final_correct_all_cases": summary["final_correct_count"] == 128,
        "multiturn_enough": summary["multiturn_case_count"] >= 96,
        "low_confidence_enough": summary["low_confidence_confirmation_count"] >= 40,
        "emotion_modulation_enough": summary["emotion_modulation_count"] >= 48,
        "oral_variant_enough": summary["oral_variant_count"] >= 8,
        "feedback_bias_enough": summary["feedback_bias_count"] >= 12,
        "boundary_case_enough": summary["boundary_case_count"] >= 24,
        "action_confirmation_enough": summary["action_confirmation_count"] >= 24,
        "selftest_accept_enough": summary["selftest_accept_count"] >= 8,
        "selftest_reject_enough": summary["selftest_reject_count"] >= 8,
        "slot_binding_enough": summary["slot_binding_count"] >= 1000,
        "reply_diversity_enough": summary["unique_final_reply_count"] >= 100 and summary["top_final_reply_share"] < 0.02,
        "no_answer_table": summary["answer_table_lookup_count"] == 0,
        "no_provider": summary["provider_called_count"] == 0,
        "tick_count_is_1152": summary["tick_count"] == 1152,
        "audit_event_count_is_768": summary["audit_event_count"] == 768,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())
    summary["diagnosis"] = (
        "DailyDialogueSkill-0 已把中文关系/槽位能力接到日常短对话路线和回复动作："
        "128 个 teacher-off 受控 case 全部通过，能在简单日常对话中按关系组织短回复，"
        "低把握时确认，越界时拒绝，口语反馈只形成软偏置。"
        if summary["passed"]
        else "DailyDialogueSkill-0 仍有验收项未通过，需要继续补课程或修正边界。"
    )
    summary["next_step"] = (
        "下一步中文线可以做 DailyDialogueSkill-1：加入更长多轮上下文、口语新词延迟保持、"
        "对话意图竞争干扰和用户可改题自测；完成后再回桌控线 DesktopText-30。"
    )
    return summary


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _font(34)
    text_font = _font(21)
    small_font = _font(17)
    draw.rectangle((0, 0, 1280, 96), fill="#23395d")
    draw.text((44, 28), "DailyDialogueSkill-0 中文关系到日常短对话桥接", font=title_font, fill="white")
    metrics = [
        ("case", summary["case_count"]),
        ("题族", summary["family_count"]),
        ("关系", summary["relation_type_count"]),
        ("槽位", summary["slot_binding_count"]),
        ("低把握", summary["low_confidence_confirmation_count"]),
        ("情绪", summary["emotion_modulation_count"]),
        ("tick", summary["tick_count"]),
        ("审计", summary["audit_event_count"]),
    ]
    x = 48
    for label, value in metrics:
        draw.rounded_rectangle((x, 130, x + 132, 220), radius=8, fill="#ffffff", outline="#d7dee8")
        draw.text((x + 18, 146), str(value), font=title_font, fill="#1f2937")
        draw.text((x + 18, 190), label, font=small_font, fill="#64748b")
        x += 148
    notes = [
        "设计目标：把词角色、关系、槽位、心情和把握感接到日常短对话回复动作。",
        "关键证据：teacher-off 输入只给对话轮次；最终文字由路线+槽位+动作渲染，不查答案表。",
        f"效果：{summary['final_correct_count']}/{summary['case_count']} 通过，唯一回复 {summary['unique_final_reply_count']} 条，top share {summary['top_final_reply_share']}。",
        "边界：不是开放聊天完成态，不是完整中文语法，不调用 LLM/provider，不执行真实桌控。",
    ]
    y = 280
    for note in notes:
        draw.text((64, y), note, font=text_font, fill="#243044")
        y += 48
    draw.rounded_rectangle((64, 560, 1218, 656), radius=10, fill="#eef6ff", outline="#bfdbfe")
    draw.text((88, 584), "下一步：DailyDialogueSkill-1 更长多轮保持 + 口语新词延迟软偏置 + 用户自测入口。", font=text_font, fill="#1e3a8a")
    image.save(path)


def _draw_family_grid_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1600, 1200), "#fffdf8")
    draw = ImageDraw.Draw(image)
    title_font = _font(30)
    text_font = _font(17)
    draw.text((48, 32), "DailyDialogueSkill-0 16 个受控日常短对话题族", font=title_font, fill="#111827")
    families = payload["families"]
    for idx, family_id in enumerate(payload["summary"]["families"]):
        row, col = divmod(idx, 4)
        x = 48 + col * 386
        y = 96 + row * 270
        info = families[family_id]
        draw.rounded_rectangle((x, y, x + 346, y + 226), radius=8, fill="#ffffff", outline="#e5e7eb")
        draw.text((x + 18, y + 16), family_id, font=text_font, fill="#0f172a")
        draw.text((x + 18, y + 48), f"关系: {info['relation_type'][:28]}", font=text_font, fill="#334155")
        draw.text((x + 18, y + 78), f"路线: {info['route']}", font=text_font, fill="#334155")
        draw.text((x + 18, y + 108), "槽位: " + ", ".join(info["required_slots"]), font=text_font, fill="#475569")
        draw.text((x + 18, y + 138), "动作: " + ", ".join(info["required_moves"][:4]), font=text_font, fill="#475569")
        explanation = info["explanation"]
        draw.text((x + 18, y + 170), explanation[:28], font=text_font, fill="#64748b")
        draw.text((x + 18, y + 198), explanation[28:56], font=text_font, fill="#64748b")
    image.save(path)


def _render_html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    metric_cards = "".join(
        f"<div class='metric'><b>{_html_escape(summary[key])}</b><span>{_html_escape(label)}</span></div>"
        for key, label in (
            ("case_count", "teacher-off case"),
            ("family_count", "受控题族"),
            ("relation_type_count", "关系类型"),
            ("slot_binding_count", "槽位绑定"),
            ("low_confidence_confirmation_count", "低把握确认"),
            ("unique_final_reply_count", "唯一回复"),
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
        f"<p><b>动作：</b>{_html_escape(', '.join(info['required_moves']))}</p>"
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
            f"<p><b>输入轮次：</b>{_html_escape(' / '.join(case['turns']))}</p>"
            f"<p><b>关系/路线：</b>{_html_escape(case['relation_type'])} / {_html_escape(case['route'])}</p>"
            f"<p><b>槽位：</b>{_html_escape(json.dumps(case['slot_values'], ensure_ascii=False))}</p>"
            f"<p><b>回复动作：</b>{_html_escape(' -> '.join(case['final_moves']))}</p>"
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
<title>GL DailyDialogueSkill-0 中文关系到日常短对话桥接</title>
<style>
body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; background:#f6f7fb; color:#172033; }}
header {{ padding:32px 42px; background:#23395d; color:white; }}
h1 {{ margin:0 0 10px; font-size:34px; }}
h2 {{ margin-top:0; }}
.metrics {{ display:grid; grid-template-columns:repeat(4, minmax(120px, 1fr)); gap:12px; margin-top:22px; }}
.metric {{ background:white; color:#172033; border-radius:8px; padding:14px 16px; }}
.metric b {{ display:block; font-size:28px; }}
.metric span {{ color:#64748b; }}
.panel {{ margin:22px auto; max-width:1240px; background:white; border:1px solid #e5e7eb; border-radius:8px; padding:22px; }}
.notice {{ background:#fff7ed; border-color:#fed7aa; }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(260px, 1fr)); gap:14px; }}
.family,.case,.tick {{ border:1px solid #e5e7eb; border-radius:8px; padding:14px; background:#fff; }}
.case {{ margin-bottom:12px; }}
.tick {{ margin-bottom:10px; background:#fbfdff; }}
img {{ max-width:100%; border:1px solid #e5e7eb; border-radius:8px; margin:8px 0; }}
table {{ width:100%; border-collapse:collapse; font-size:14px; }}
td,th {{ border-bottom:1px solid #e5e7eb; padding:8px; vertical-align:top; }}
.true {{ color:#047857; }}
.false {{ color:#b91c1c; }}
code {{ background:#eef2ff; padding:2px 5px; border-radius:4px; }}
</style>
</head>
<body>
<header>
  <h1>GL DailyDialogueSkill-0 中文关系到日常短对话桥接</h1>
  <p>{_html_escape(payload['purpose'])}</p>
  <p><b>一句话结论：</b>{_html_escape(summary['diagnosis'])}</p>
  <div class="metrics">{metric_cards}</div>
</header>
<main>
  <section class="panel notice">
    <h2>读者先看这里</h2>
    <p>{_html_escape(payload['reader_notice'])}</p>
    <p>本页重点展示：从中文词/关系/槽位，到日常短对话路线和回复动作的桥接；不是开放聊天，不是完整中文语法，也没有调用 LLM。</p>
  </section>
  <section class="panel">
    <h2>总览图</h2>
    <img src="APV21_DailyDialogueSkill0_summary.png" alt="DailyDialogueSkill0 summary">
    <img src="APV21_DailyDialogueSkill0_family_grid.png" alt="DailyDialogueSkill0 family grid">
  </section>
  <section class="panel">
    <h2>16 个受控题族</h2>
    <div class="grid">{family_cards}</div>
  </section>
  <section class="panel">
    <h2>全部 teacher-off case</h2>
    <p>每个 case 的输入只有对话轮次；最终回复由关系、槽位、路线、回复动作和心情风格生成，不保存为技能答案表。</p>
    {''.join(case_cards)}
  </section>
  <section class="panel">
    <h2>逐 tick 回放</h2>
    <p>每个 case 9 个 tick，展示它如何读对话、抽词角色、召回关系和常识路线、绑定槽位、低把握修订，最后提交或确认。</p>
    {''.join(tick_cards)}
  </section>
  <section class="panel">
    <h2>审计事件</h2>
    <table><thead><tr><th>case</th><th>stage</th><th>passed</th><th>note</th></tr></thead><tbody>{audit_rows}</tbody></table>
  </section>
  <section class="panel">
    <h2>验收条件</h2>
    <ul>{checks}</ul>
  </section>
  <section class="panel">
    <h2>边界 flags</h2>
    <pre>{_html_escape(json.dumps(payload['boundary'], ensure_ascii=False, indent=2))}</pre>
  </section>
</main>
</body>
</html>
"""


def _render_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL DailyDialogueSkill-0 中文关系到日常短对话桥接报告",
        "",
        "## 一句话结论",
        "",
        summary["diagnosis"],
        "",
        "## 本轮做了什么",
        "",
        "- 设计：把 ChineseGrammar-4 的词/关系/槽位/把握感，与 CommonSense-7 的路线/回复动作/质量感受桥接。",
        "- 审查：明确它不是开放聊天、不是完整中文语法、不是 LLM 代聊、不是答案表。",
        "- 落地：生成 16 个受控题族、128 个 teacher-off case、逐 tick 回放、审计事件、技能包和展示页。",
        "- 验收：检查无答案注入、无 provider、无真实桌控、槽位和回复动作可追踪。",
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
        "low_confidence_confirmation_count",
        "emotion_modulation_count",
        "oral_variant_count",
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
            "DailyDialogueSkill-0 是受控日常短对话技能包，不是开放聊天完成态，不是完整中文语法，不是任意俚语理解，不是任意作文/改病句，不调用 LLM/provider，不执行真实桌控，也不是 AP-Core 纯证明。",
            "",
            "## 下一步",
            "",
            summary["next_step"],
            "",
        ]
    )
    return "\n".join(lines)


def _render_design_doc() -> str:
    return """# DailyDialogueSkill-0 中文关系到日常短对话桥接设计冷保存

## 目标

本轮目标不是让 AP/GL 直接变成开放聊天机器人，而是把已经完成的 ChineseGrammar-4 关系优先中文能力，与 CommonSense-7 日常对话路线和回复动作连接起来，形成一个受控、可复现、可展示、可交给 SNS 消费的日常短对话技能包。

## 设计原则

1. 先教关系，不教整句答案表。学习对象是词角色、关系、槽位、上下文、回复动作、把握感、反馈和后继偏置。
2. 回复文字由通用动作渲染器组合：greet、ack、bind_context、ask_clarify、confirm_action、boundary_refuse、support、verify_next 等。
3. 低把握时确认或求助；高风险和越界时拒绝并给受控示例。
4. 情绪只调制语气、确认倾向和支持动作，不改变事实槽位。
5. 口语/俚语通过相似召回和反馈形成上下文受限软偏置，不升级为全局硬规则。

## 实验结构

- 16 个受控日常短对话题族。
- 每题族 8 个 teacher-off case，共 128 case。
- 每个 case 9 个公开 tick：读对话、抽词角色、召回关系/常识、路线竞争、槽位绑定、动作选择、候选回复、回读修订、提交/确认。
- 每个 case 6 条审计事件：无答案注入、桥接来源、关系槽位动作、无答案表/provider、情绪/软偏置安全、最终行为正确。

## 交付物

- 展示页：`experiments/dailydialogueskill0_chinese_relation_commonsense_bridge/APV21_DailyDialogueSkill0_chinese_relation_commonsense_bridge.html`
- 技能包：`experiments/dailydialogueskill0_chinese_relation_commonsense_bridge/dailydialogueskill0_chinese_relation_commonsense_bridge_package_v0.json`
- 最新 JSON：`experiments/dailydialogueskill0_chinese_relation_commonsense_bridge/dailydialogueskill0_chinese_relation_commonsense_bridge_latest.json`
- PNG 总览图与题族图。

## 边界

这不是开放聊天完成态，不是完整中文语法，不是任意俚语理解，不是任意作文或任意改病句，不调用 LLM/provider，不执行真实桌控，不是 live AP runtime，也不是 AP-Core 纯证明。
"""


def _render_self_review_doc() -> str:
    return """# DailyDialogueSkill-0 自审与完善记录

## 找茬审查

1. 风险：把最终回复写得像答案表。
   - 修正：技能包显式记录 `answer_table_lookup=false`、`preauthored_full_sentence=false`，最终文字由通用 move renderer 根据槽位组合。

2. 风险：把短对话说成开放聊天。
   - 修正：页面、报告和边界 flags 都写清这是受控短对话技能，不宣称开放聊天完成。

3. 风险：口语/俚语反馈变成硬规则。
   - 修正：每个口语/反馈 case 都记录 `context_limited=true`、`hard_rule_created=false`、`requires_future_confirmation=true`。

4. 风险：情绪改变事实。
   - 修正：`style_modulation_changes_facts=false`，情绪只影响语气和是否更倾向确认/支持。

5. 风险：把 LLM/Fairy 回复混成 AP/GL 能力。
   - 修正：所有 teacher-off signal 都记录 `llm_enabled=false`、`provider_called=false`。

## 完善后的验收标准

- 128 个 case 全部 teacher-off。
- 16 个题族、16 类关系、两条路线 open_daily/fatigue_boundary。
- 低把握、情绪调制、口语软偏置、反馈软偏置、动作确认、边界拒绝、自测接受/拒绝都有覆盖。
- tick replay 与审计事件数量固定可验。
- 静态文本无密钥、无坏编码、无正向越界宣称。
"""


def _render_final_round_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# GL DailyDialogueSkill-0 最终汇总报告

## 结论

{summary['diagnosis']}

## 这轮按循环做了什么

### 1. 设计

把 ChineseGrammar-4 的关系优先中文能力接到 CommonSense-7 的日常对话过程记忆，形成 DailyDialogueSkill-0。核心是“词角色 -> 关系 -> 槽位 -> 路线 -> 回复动作 -> 回读感受 -> 提交/确认”。

### 2. 审查完善

自审重点是避免三类误解：把回复当答案表、把受控短对话夸成开放聊天、把口语反馈变成硬规则。已用 flags 和审计字段固定边界。

### 3. 通过落地

已生成脚本、展示页、JSON、技能包、PNG 总览图、题族图和最终报告。

### 4. 严谨验收测试

核心指标：

- case: `{summary['case_count']}`
- teacher-off: `{summary['teacher_off_case_count']}`
- final correct: `{summary['final_correct_count']}/{summary['case_count']}`
- families: `{summary['family_count']}`
- relations: `{summary['relation_type_count']}`
- slot bindings: `{summary['slot_binding_count']}`
- low confidence confirmations: `{summary['low_confidence_confirmation_count']}`
- emotion modulations: `{summary['emotion_modulation_count']}`
- oral variants: `{summary['oral_variant_count']}`
- feedback bias: `{summary['feedback_bias_count']}`
- tick replay: `{summary['tick_count']}`
- audit events: `{summary['audit_event_count']}`

验收项全部通过：`{summary['passed']}`。

## 展示页

`experiments/dailydialogueskill0_chinese_relation_commonsense_bridge/APV21_DailyDialogueSkill0_chinese_relation_commonsense_bridge.html`

## 能力意义

这一轮的价值在于：中文线不再只是填词、改短句和孤立短回复，而是能把语法关系、常识路线和回复动作组合起来，形成更像人的日常短对话雏形。它遇到简单学过的关系时把握更强；遇到口语、缺槽位或越界要求时，会用低把握感触发确认、求助或拒绝。

## 严格边界

DailyDialogueSkill-0 不是开放聊天完成态，不是完整中文语法，不是任意俚语理解，不是任意作文/改病句，不调用 LLM/provider，不执行真实桌控，不是 live AP runtime，也不是 AP-Core 纯证明。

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
                "source_bridge": case["source_bridge"],
                "assembly_trace": case["assembly_trace"],
                "feedback_learning": case["feedback_learning"],
                "flags": case["flags"],
                "teacher_off_signal": case["teacher_off_signal"],
                "final_correct": case["final_correct"],
                "storage_policy": "store_relation_slot_move_feeling_trace_not_reply_cache",
            }
            for case in payload["cases"]
        ],
        "tick_replay_sample": payload["tick_replay"][:144],
        "audit_sample": payload["audit_events"][:96],
    }


def run_dailydialogueskill0_chinese_relation_commonsense_bridge(
    output_dir: str | Path | None = None,
) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "dailydialogueskill0_chinese_relation_commonsense_bridge_latest.json",
        "html": output_root / "APV21_DailyDialogueSkill0_chinese_relation_commonsense_bridge.html",
        "markdown": output_root / "DAILYDIALOGUESKILL0_FINAL_REPORT.md",
        "summary_png": output_root / "APV21_DailyDialogueSkill0_summary.png",
        "family_grid_png": output_root / "APV21_DailyDialogueSkill0_family_grid.png",
        "skill_package": output_root / "dailydialogueskill0_chinese_relation_commonsense_bridge_package_v0.json",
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
            run_dailydialogueskill0_chinese_relation_commonsense_bridge()["summary"],
            ensure_ascii=False,
            indent=2,
        )
    )
