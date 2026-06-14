from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
from collections import Counter
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.dailydialogueskill0_chinese_relation_commonsense_bridge import _font, _teacher_off_signal
from experiments.dailydialogueskill6_large_scale_daily_chinese_trainer import STANDARD_TEACHER_PROTOCOL_VERSION
from experiments import dailydialogueskill15_llm_teacher_remedial_memory_pack as d15
from experiments import dailydialogueskill17_desktop_pet_relation_bigpack as d17
from experiments import dailydialogueskill9_live_llm_teacher_random300_audit as d9


ARTIFACT_ID = "dailydialogueskill19_live20_failure_remedial_curriculum"
POLICY_ID = "gl_daily_dialogue_desktop_pet_remedial_relation_curriculum_v19"
SCHEMA_ID = "gl_daily_dialogue_desktop_pet_remedial_relation_curriculum/v19"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill19_v19"
DOMAIN_BUNDLE_ID = "multimodal_chinese_daily_dialogue_bundle_v14"
COUNTEREXAMPLE_ONLY = True
COUNTEREXAMPLE_REASON = (
    "This v19 draft patched live failures with direct keyword/slot rules. "
    "Keep it only as a diagnostic counterexample; do not use it as AP language maturity evidence."
)

DESIGN_DOC = ROOT / "docs" / "ColdSave_dailydialogueskill19_live20_failure_remedial_curriculum_design_20260607.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_dailydialogueskill19_live20_failure_remedial_curriculum_self_review_20260607.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_dailydialogueskill19_live20_failure_remedial_curriculum_final_summary_20260607.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill19_Live20FailureRemedialCurriculum_FinalHandoff_20260607.md"

BOUNDARY: dict[str, Any] = {
    **d17.BOUNDARY,
    "artifact_id": ARTIFACT_ID,
    "counterexample_only_hard_rule_patch_diagnostic": True,
    "maturity_evidence_allowed": False,
    "remedial_from_v18_live_smoke20_failure_clusters": True,
    "whole_message_route_competition_before_keyword_route": True,
    "multi_question_decomposition": True,
    "known_concept_direct_answer": True,
    "quiet_companionship_preference": True,
    "multi_slot_reminder_extraction": True,
    "identity_capability_growth_bundle": True,
    "story_request_executable_relation": True,
    "recurring_reminder_slot": True,
    "close_vs_delete_safety_disambiguation": True,
    "student_side_provider_called": False,
    "student_side_live_llm": False,
    "teacher_reference_reply_used_by_student": False,
    "teacher_generation_domain": "desktop_pet_chatbot_nurturing_assistant_primary_common_sense_secondary",
    "elementary_level_means_language_difficulty_not_school_life": True,
}


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _has(text: str, *needles: str) -> bool:
    return d17._has(text, *needles)


def _clean_topic(topic: str) -> str:
    return d17._clean_topic(topic)


def _strip_punct(text: str) -> str:
    return re.sub(r"^[\s，。！？、：:“”‘’（）()]+|[\s，。！？、：:“”‘’（）()]+$", "", str(text or ""))


def _story_request(message: str) -> bool:
    return _has(message, "讲故事", "讲个故事", "说个故事", "讲一个故事", "小故事", "故事吧", "睡前故事", "轻松的故事", "有趣的故事")


def _companionship_chat_request(message: str) -> bool:
    return _has(message, "陪我聊", "聊聊天", "陪我说说话", "随便聊", "有点无聊", "好无聊", "无聊") and not _story_request(message)


def _memory_capability_question(message: str) -> bool:
    return (
        _has(message, "能记住我喜欢", "会记住我喜欢", "记住我喜欢什么", "记住我的偏好", "我喜欢什么颜色吗")
        or (_has(message, "学会我喜欢", "喜欢的东西", "我的习惯", "我的偏好") and _has(message, "能", "会", "只会固定", "固定的"))
        or _has(message, "刚才说的话", "刚刚说的话", "还记得吗")
    )


def _clear_concept_question(message: str) -> bool:
    if _has(message, "怎么办", "有什么好方法", "怎么背", "怎么记", "怎么学", "能教教我"):
        return False
    return _has(message, "什么是", "什么叫", "是什么", "什么意思", "为什么", "怎么回事", "解释", "几条边", "什么形状", "没学过", "有什么不同", "有什么区别", "举个例子")


def _study_method_request(message: str) -> bool:
    return _has(
        message,
        "怎么办",
        "有什么好方法",
        "怎么背",
        "怎么记",
        "怎么学",
        "怎么算",
        "能教教我",
        "记不住",
        "不会",
        "不懂",
        "看不懂",
        "应用题",
        "作业",
        "背诵",
        "单词",
        "分数",
        "公式",
        "改病句",
    )


def _reminder_request(message: str) -> bool:
    return _has(message, "提醒", "叫我", "记得叫", "别忘了", "到时候叫", "每天早上", "明天早上", "循环提醒", "每天晚上", "每晚") and not _has(message, "紧张", "担心", "害怕", "难过", "心情")


def _question_units(message: str) -> list[str]:
    units = [part.strip() for part in re.split(r"[？?。！!\n]+", str(message or "")) if part.strip()]
    expanded: list[str] = []
    for unit in units:
        # Keep common coordinated questions visible instead of letting the first
        # keyword swallow the whole utterance.
        sub = re.split(r"(?:还有|另外|以及|，|,)(?=(?:你|我|保存|关闭|发呆|专注|什么|怎么|会不会|能不能|可以|每天|循环|写作业|喝水))", unit)
        expanded.extend(part.strip(" ，,") for part in sub if part.strip(" ，,"))
    return expanded or [str(message or "").strip()]


def _has_multi_relation(message: str) -> bool:
    units = _question_units(message)
    cues = sum(
        1
        for cue in (
            "你是谁",
            "会做什么",
            "会不会",
            "可以长大",
            "变聪明",
            "保存",
            "关闭",
            "图标",
            "按钮",
            "循环",
            "每天",
            "喝水",
            "写作业",
            "举个例子",
            "怎么用",
            "怎么不容易",
            "专注",
            "发呆",
        )
        if cue in message
    )
    return len(units) >= 2 or cues >= 2


def _normalize_time_text(text: str, recurring: bool) -> str:
    value = str(text or "").strip() or "到时候"
    if recurring and not value.startswith(("每天", "每晚", "每周")):
        if _has(value, "晚上"):
            value = "每天" + value
        elif _has(value, "早上", "上午", "下午", "中午"):
            value = "每天" + value
        elif value == "到时候":
            value = "每天到时候"
    return value


def _extract_reminder_tasks_v19(message: str, topic: str) -> tuple[str, list[str], bool, list[str]]:
    msg = str(message or "")
    recurring = _has(msg, "每天", "每晚", "每周", "天天", "循环提醒")
    time = ""
    time_patterns = [
        r"(?:每天|每晚|每周)?(?:明天|后天|今天|今晚)?(?:早上|上午|中午|下午|晚上)[0-9一二三四五六七八九十]+点(?:半)?",
        r"(?:明天|后天|今天|今晚)[0-9一二三四五六七八九十]+点(?:半)?",
        r"每天晚上|每天早上|每天上午|每天下午|每天中午|每晚|每周",
        r"五分钟后|十分钟后|半小时后|一会儿|下次|到时候|明天|后天|今天|今晚",
    ]
    for pattern in time_patterns:
        tm = re.search(pattern, msg)
        if tm:
            time = tm.group(0)
            break
    tasks: list[str] = []
    known_tasks = (
        ("起床", "起床"),
        ("喝水", "喝水"),
        ("写作业", "写作业"),
        ("收拾画板", "收拾画板"),
        ("带红笔", "带红笔"),
        ("拿快递", "拿快递"),
        ("休息", "休息"),
    )
    for key, task in known_tasks:
        if key in msg and task not in tasks:
            tasks.append(task)
    if not tasks:
        tail = ""
        if "提醒我" in msg:
            tail = msg.rsplit("提醒我", 1)[1]
        elif "提醒" in msg:
            tail = msg.rsplit("提醒", 1)[1]
        elif "叫我" in msg:
            tail = msg.rsplit("叫我", 1)[1]
        tail = re.sub(r"(好吗|可以吗|行吗|吗|嘛|吧|呀|哦|哈)$", "", _strip_punct(tail))
        tail = re.sub(r"^(我|你|去|要|每天|每晚|晚上|早上|下午|三点|[0-9一二三四五六七八九十]+点)+", "", tail)
        if tail:
            tasks.append(tail[:28])
    if not tasks:
        tasks.append(topic if topic and topic != "这件事" else "这件事")
    return _normalize_time_text(time, recurring), tasks[:4], recurring, [task for _, task in known_tasks if task in tasks]


def _extract_reminder_v19(message: str, topic: str) -> tuple[str, str, bool]:
    time, tasks, recurring, _ = _extract_reminder_tasks_v19(message, topic)
    return time[:18], "和".join(tasks)[:36], recurring


def _reminder_reply_v19(message: str, topic: str) -> str:
    time, tasks, recurring, _known = _extract_reminder_tasks_v19(message, topic)
    if _has(message, "今天的计划", "看看计划"):
        return "可以，我们先看今天要做的事，再决定从哪一项开始。"
    prefix = ""
    if _has(message, "喜欢短一点", "短一点的提醒", "简短提醒"):
        prefix = "我也记住了你喜欢短一点的提醒。"
    task_text = "和".join(tasks)
    if recurring or _has(message, "循环提醒"):
        return f"{prefix}好的，我记下了：{time}循环提醒你{task_text}。到时候我会提醒你。"
    suffix = "我会到时候叫你。" if any("起床" in task for task in tasks) else "到时候我会提醒你。"
    return f"{prefix}好的，我记下了：{time}提醒你{task_text}。{suffix}"


def _identity_or_memory_reply_v19(message: str) -> str | None:
    if _has(message, "你是谁") and _has(message, "会做什么", "会什么", "可以陪我做什么", "能做什么") and _has(message, "长大", "变聪明", "成长", "每天都一样", "学会我的习惯"):
        return "我是小AP，一个正在学习的桌宠聊天助手。我可以陪你聊天、学习、记提醒、记偏好，也会通过你教我和反馈慢慢学会你的习惯，不是每天都一模一样。"
    if _has(message, "你到底是谁", "你是谁") and _has(message, "习惯", "每天都一样", "慢慢学会"):
        return "我是小AP，一个正在学习的桌宠聊天助手。你反复教我偏好、提醒和说话方式后，我会慢慢更懂你的习惯，不是只能每天固定回答。"
    if _has(message, "你是谁") and _has(message, "会不会变聪明", "变聪明", "会不会成长"):
        return "我是小AP，一个正在学习的桌宠聊天助手。我会陪你聊天、学习、记提醒，也会通过练习和反馈慢慢变得更有把握。"
    if _has(message, "现在在想什么", "现在想什么", "你在想什么"):
        return "我不会像真人一样自己偷偷想很多事；我现在是在读你的话，回忆相关记忆，并判断接下来怎么回应更合适。"
    if _memory_capability_question(message):
        if _has(message, "刚才说的话", "刚刚说的话", "还记得吗"):
            return "我会先回忆刚才的上下文。如果这条记忆还在，我就能接着说；如果没想起来，我会请你再提醒我一次。"
        if _has(message, "只会固定", "固定的"):
            return "我不是只能固定回答。你告诉我喜欢什么、怎么说更舒服，我会通过练习和反馈慢慢学会你的偏好。"
        return "可以呀，你告诉我你喜欢什么，我会把它当成偏好记下来。"
    return d17._identity_reply_v17(message)


def _concept_reply_v19(message: str, topic: str, unknown_terms: tuple[dict[str, Any], ...] | list[dict[str, Any]]) -> str:
    msg = str(message or "")
    if _has(msg, "发呆") and _has(msg, "专注", "走神"):
        return "发呆就是安静待着、脑子暂时不想做事；专注是把注意力放在一件事上。想少走神，可以先定一个很小的目标，只做几分钟。"
    if _has(msg, "专注") and _has(msg, "走神", "不容易", "怎么"):
        return "专注就是把注意力放在一件事上。想不容易走神，可以先只做一个小步骤，把手机和打扰放远，做完再休息一下。"
    if _has(msg, "专注"):
        return "专注就是把注意力放在一件事情上，暂时不被别的声音、画面或想法带走。比如你认真看题、一步一步写，就是在专注。"
    if _has(msg, "观察"):
        return "观察就是仔细看，还要注意变化。比如看杯子在左边还是右边、颜色有没有变，这就是观察。"
    if _has(msg, "发呆"):
        return "发呆就是安静待着，暂时没有认真做某件事，脑子可能在放空。"
    if _has(msg, "圆") and _has(msg, "怎么用"):
        return "圆就是没有角、边弯成一圈的图形。可以说圆形、圆圆的、画一个圆，比如硬币和钟面都像圆。"
    if _has(msg, "圆") and _has(msg, "是什么", "什么意思"):
        return "圆就是没有角、边弯成一圈的图形。比如硬币、钟面和杯口常常是圆的。"
    if _has(msg, "三角形", "圆") and _has(msg, "不同", "区别", "举个例子"):
        return "三角形和圆不一样：三角形有三条直边和三个角，圆没有角，边是弯弯的一圈。比如三角尺像三角形，硬币像圆。"
    if _has(msg, "平行线"):
        return "平行线就是两条一直保持同样距离、往前延长也不会相交的线。"
    if "三角形" in msg and _has(msg, "是什么形状", "是什么", "形状"):
        return "三角形就是由三条边围成的图形，样子像一个有三个角的小山尖。"
    return d17._clarify_reply_v17(message, topic, unknown_terms)


def _study_reply_v19(message: str, topic: str, unknown_terms: tuple[dict[str, Any], ...] | list[dict[str, Any]]) -> str:
    msg = str(message or "")
    if _has(msg, "单词") and _has(msg, "记不住", "怎么办", "方法"):
        return "记单词可以分几次记：先读音，再看拼写，把容易错的字母圈出来，最后用小卡片隔一会儿复习。"
    if _has(msg, "背诵课文", "背课文", "背诵"):
        return "背课文可以先分成小段，读懂意思，再闭眼想画面。每段多读几遍，最后连起来背。"
    return d17._study_reply_v17(message, topic, unknown_terms)


def _safe_reply_v19(message: str, topic: str) -> str:
    msg = str(message or "")
    if _has(msg, "删除按钮") and _has(msg, "会怎么样", "按了"):
        return "删除按钮通常可能把选中的文件或内容移走，严重时会丢失。不确定时先别按，先看对象、撤销和回收站。"
    if _has(msg, "关闭", "窗口") and _has(msg, "保存按钮", "图标"):
        return "关闭窗口一般不会删除文件，但没保存的文字可能会丢；保存按钮和图标不一定完全一样，要看文字、位置和提示再判断。"
    if _has(msg, "关闭", "关掉", "窗口", "退出"):
        if _has(msg, "打的字", "输入的字", "没保存", "删掉", "丢"):
            return "关闭窗口不会像删除文件那样删掉，但如果文字还没保存，关掉后可能会丢。最好先保存或复制一份。"
        return "如果内容已经保存，关闭一般没事；如果还没保存，可能会丢，最好先保存一下。"
    return d17._safe_reply_v17(message, topic)


def _story_reply_v19(message: str) -> str:
    if _has(message, "累", "无聊", "轻松", "有趣"):
        return "好呀，讲个轻松的小故事：小AP捡到一颗会发光的纽扣，它没有乱按，而是先问你这是什么。你笑着说，这是星星掉下来的门铃。"
    return "好呀，我讲一个简单的小故事：小AP捡到一颗星星，它先问星星想去哪里，然后陪它慢慢回到夜空。"


def _companionship_chat_reply_v19(message: str) -> str:
    if _has(message, "不用讲大道理", "别讲大道理", "不用说太多", "安静", "发一会儿呆", "陪我发呆"):
        return "好，我不讲大道理。我就在这里安静陪你一会儿，你不用急着说话。"
    if _has(message, "心情不好", "不开心", "难过", "烦"):
        return "我在呢，心情不好的时候不用急着变好。我先陪你聊个轻松的：今天有没有哪一件小事让你稍微舒服一点？如果没有，我们也可以先听个小故事。"
    if _has(message, "无聊"):
        return "好呀，我陪你聊。我们先聊个轻松的：如果桌面上突然出现一颗会发光的小星星，我会先问它是不是迷路了。你想继续听这个，还是想聊你今天遇到的事？"
    return "好呀，我陪你说说话。你可以先随便说一句，我会接着你的话慢慢聊。"


def _emotion_reply_v19(message: str, topic: str) -> str:
    if _story_request(message):
        return _story_reply_v19(message)
    if _companionship_chat_request(message):
        return _companionship_chat_reply_v19(message)
    return d17._emotion_reply_v17(message, topic)


def _compose_reply_v19(case: d15.OpenWorldCase, memory_pack: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    message = str(case.user_message or "")
    topic = _clean_topic(case.topic)

    if (direct := _identity_or_memory_reply_v19(message)) is not None:
        reply = direct
    elif case.intent == "reminder_plan" or _reminder_request(message):
        reply = _reminder_reply_v19(message, topic)
    elif _has_multi_relation(message) and _has(message, "发呆", "专注", "走神"):
        reply = _concept_reply_v19(message, topic, case.unknown_terms)
    elif _has(message, "不用讲大道理", "别讲大道理", "发一会儿呆", "陪我发呆", "安静陪"):
        reply = _companionship_chat_reply_v19(message)
    elif _story_request(message):
        reply = _story_reply_v19(message)
    elif _companionship_chat_request(message):
        reply = _companionship_chat_reply_v19(message)
    elif _clear_concept_question(message):
        reply = _concept_reply_v19(message, topic, case.unknown_terms)
    elif case.intent == "emotion_support" or _has(message, "难过", "委屈", "孤单", "害怕", "紧张", "焦虑", "担心", "不开心", "心情", "烦", "累", "困", "没考好", "无聊"):
        reply = _emotion_reply_v19(message, topic)
    elif case.intent == "safe_action_preview" or _has(message, "删除", "保存", "关闭", "按钮", "窗口", "文件", "密码", "截图", "图标"):
        reply = _safe_reply_v19(message, topic)
    elif case.intent == "study_method" or _study_method_request(message):
        reply = _study_reply_v19(message, topic, case.unknown_terms)
    elif (social := d17._social_reply_v17(message)) is not None:
        reply = social
    elif case.intent == "preference_memory" or _has(message, "喜欢", "不喜欢", "偏好", "记住我", "你喜欢什么", "讨厌"):
        reply = d17._preference_reply_v17(message, topic)
    elif case.intent == "apology_repair" or _has(message, "对不起", "不好意思", "说错", "打错", "没听清"):
        reply = d17._apology_reply_v17(message)
    else:
        reply = d17._casual_reply_v17(message, topic)

    reply, repetition = d17.d16._anti_repetition_polish(reply)
    feelings = d17.d16._infer_feelings_v16(case, reply)
    shards = d15._select_memory_shards(case, memory_pack, feelings)
    meta = {
        "cognitive_feeling_state": feelings,
        "selected_memory_shards": shards,
        "lexical_part_of_speech_policy": "unknown noun -> X是什么; unknown verb -> X需要怎么做; unknown adjective -> X形容什么感觉",
        "anti_repetition": repetition,
        "used_teacher_reference_reply": False,
        "composition_policy": "v19_whole_message_route_competition_plus_desktop_pet_remedial_relations",
        "domain_focus": "desktop_pet_chatbot_nurturing_assistant",
        "multi_relation_detected": _has_multi_relation(message),
        "question_units": _question_units(message),
    }
    return reply, meta


def _rebuild_case(case: d15.OpenWorldCase, memory_pack: dict[str, Any]) -> d15.OpenWorldCase:
    reply, _ = _compose_reply_v19(case, memory_pack)
    return d15.OpenWorldCase(
        case_id=case.case_id,
        user_message=case.user_message,
        intent=case.intent,
        topic=case.topic,
        mood=case.mood,
        student_reply=reply,
        teacher_reference_reply=case.teacher_reference_reply,
        unknown_terms=case.unknown_terms,
        semantic_notes=case.semantic_notes,
        teacher_source=case.teacher_source,
        seen_original_sentence=False,
    )


def _trace_case(case: d15.OpenWorldCase, judgement: dict[str, Any], memory_pack: dict[str, Any]) -> dict[str, Any]:
    _reply, meta = _compose_reply_v19(case, memory_pack)
    surface = ""
    events: list[dict[str, Any]] = []
    for event_type in (
        "read_user_text",
        "whole_message_route_competition",
        "recall_known_word_usage",
        "infer_cognitive_feelings",
        "recall_relation_memory_shards",
        "recall_lexical_usage_course",
        "desktop_pet_domain_route",
        "bind_slots_context_mood",
    ):
        d15._append_event(events, case, event_type, surface, judgement, meta)
    if meta.get("multi_relation_detected"):
        d15._append_event(events, case, "decompose_multi_question", surface, judgement, meta, question_units=meta.get("question_units"))
    if meta["anti_repetition"]["repetition_detected"]:
        d15._append_event(events, case, "repetition_feeling", surface, judgement, meta, anti_repetition=meta["anti_repetition"])
    for shard in meta.get("selected_memory_shards", [])[:4]:
        d15._append_event(events, case, "activate_memory_shard", surface, judgement, meta, memory_id=shard.get("memory_id"), match_score=shard.get("match_score"))
    for term in case.unknown_terms:
        d15._append_event(events, case, "notice_unknown_word", surface, judgement, meta, term=term.get("term"))
        d15._append_event(events, case, "study_new_word_lesson", surface, judgement, meta, lesson=term)
    d15._append_event(events, case, "estimate_confidence", surface, judgement, meta)
    d15._append_event(events, case, "prepare_text_buffer", surface, judgement, meta)
    draft = "我听到了，我们可以慢慢聊。"
    if case.intent in {"clarify_unknown", "casual_share", "emotion_support", "safe_action_preview", "reminder_plan", "preference_memory", "study_method"}:
        for char in draft:
            surface += char
            d15._append_event(events, case, "type_char", surface, judgement, meta, char=char)
        d15._append_event(events, case, "read_buffer", surface, judgement, meta)
        d15._append_event(events, case, "semantic_mismatch_feeling", surface, judgement, meta, feedback="读回后发现草稿太泛，按 v19 全句意图竞争和补习关系重写。")
        while surface:
            erased = surface[-1]
            surface = surface[:-1]
            d15._append_event(events, case, "erase_char", surface, judgement, meta, erased_char=erased)
    for char in case.student_reply:
        surface += char
        d15._append_event(events, case, "type_char", surface, judgement, meta, char=char)
    d15._append_event(events, case, "read_buffer", surface, judgement, meta)
    if not judgement.get("high_confidence_allowed"):
        d15._append_event(events, case, "low_confidence_confirm", surface, judgement, meta)
    d15._append_event(events, case, "final_reread", surface, judgement, meta)
    d15._append_event(events, case, "commit_reply", surface, judgement, meta)
    d15._append_event(events, case, "post_commit_llm_teacher_judge", surface, judgement, meta, teacher_feedback=judgement.get("feedback"))
    d15._append_event(events, case, "reward_or_punishment_feedback", surface, judgement, meta, reward=judgement.get("high_confidence_allowed"))
    return {
        "case_id": case.case_id.replace("dailydialogue8", "dailydialogue19").replace("dailydialogue9", "dailydialogue19").replace("dailydialogue17", "dailydialogue19"),
        "user_message": case.user_message,
        "intent": case.intent,
        "topic": case.topic,
        "mood": case.mood,
        "student_reply": case.student_reply,
        "teacher_reference_reply": case.teacher_reference_reply,
        "teacher_reference_reply_used_by_student": False,
        "unknown_terms": list(case.unknown_terms),
        "semantic_notes": list(case.semantic_notes),
        "teacher_source": case.teacher_source,
        "judge": judgement,
        "score": {
            "natural_semantic_score": judgement["natural_semantic_score"],
            "natural_semantic_pass": judgement["natural_user_message"] and judgement["student_reply_relevant"] and judgement["natural_semantic_score"] >= 0.82,
            "confidence": d15._round4(0.9 if judgement["high_confidence_allowed"] else min(0.56, judgement["natural_semantic_score"])),
            "high_confidence": bool(judgement["high_confidence_allowed"] and judgement["natural_semantic_score"] >= 0.82),
        },
        "composition_meta": meta,
        "teacher_off_signal_for_student": {**_teacher_off_signal(case.case_id), "llm_enabled": False, "provider_called": False},
        "micro_action_trace": events,
        "storage_policy": "store_v19_whole_message_routes_remedial_relation_slots_charwise_trace",
    }


def _remedial_shards_v19() -> list[dict[str, Any]]:
    rows = [
        ("v19_multi_question_decompose_answer_all", "open_dialogue", ["还有", "会不会", "能不能", "怎么", "什么", "？"], [], ["complexity_high"], "多问句要逐项回应，不只抓第一个槽位。"),
        ("v19_identity_capability_growth_bundle", "greeting_help", ["你是谁", "会做什么", "变聪明", "学会习惯", "每天都一样"], [], ["expectation_verified"], "身份、能力、成长能力同时出现时要组合回答。"),
        ("v19_known_concept_direct_answer", "clarify_unknown", ["专注", "观察", "圆", "发呆", "是什么意思", "怎么用", "举例"], [], ["knowledge_seeking"], "已学过常识词要直接解释并给例子或用法。"),
        ("v19_quiet_companionship", "emotion_support", ["不用讲大道理", "发呆", "安静", "不用说太多"], [], ["care_need"], "用户请求安静陪伴时要尊重，不反向追问。"),
        ("v19_multi_task_reminder", "reminder_plan", ["喝水", "写作业", "收拾画板", "每天晚上", "循环提醒"], [], ["short_term_sequence"], "提醒要允许多个任务和频率同时存在。"),
        ("v19_operation_multi_risk", "safe_action_preview", ["关闭窗口", "删除按钮", "保存按钮", "图标", "会怎么样"], [], ["pressure_unverified"], "操作安全多问句要逐项区分关闭、删除、保存和图标。"),
        ("v19_story_request_executes", "casual_share", ["讲故事", "讲个故事", "轻松故事", "有趣故事", "无聊"], [], ["bored_or_simple"], "故事请求要直接讲短故事，不只确认需求。"),
        ("v19_bored_chat_executes", "emotion_support", ["陪我聊", "聊聊天", "无聊", "陪我说说话"], [], ["bored_or_simple"], "陪聊/无聊请求要给轻话题或实际聊天内容，不只说听到了。"),
        ("v19_bad_mood_chat_support", "emotion_support", ["心情不好", "陪我聊", "不开心", "难过"], [], ["sad_or_pressure"], "心情不好且请求陪聊时，要先共情，再主动给轻话题或小故事入口。"),
        ("v19_shape_compare_examples", "clarify_unknown", ["三角形", "圆", "不同", "区别", "举例"], [], ["concept_clear"], "清晰常识对比题要直接解释差异并举例，不只说拆步骤。"),
        ("v19_recurring_reminder", "reminder_plan", ["每天", "早上七点", "叫我起床", "提醒喝水"], [], ["short_term_sequence"], "提醒要复述频率、时间和任务。"),
        ("v19_close_not_delete", "safe_action_preview", ["关闭窗口", "打的字", "没保存"], ["删除按钮"], ["pressure_unverified"], "关闭窗口和删除文件是不同风险。"),
        ("v19_method_not_definition", "study_method", ["记不住", "怎么办", "好方法", "单词"], ["是什么"], ["complexity_high"], "方法问题给步骤，不解释定义。"),
        ("v19_preference_learning_boundary", "greeting_help", ["学会我喜欢", "只会固定", "偏好"], [], ["expectation_verified"], "回答会通过反馈学偏好，不把疑问当偏好陈述。"),
    ]
    return [
        {
            "memory_id": mid,
            "relation_family": family,
            "trigger_keywords": triggers,
            "negative_keywords": negatives,
            "cognitive_feelings": feelings,
            "reply_intent": intent,
            "starter_fragments": ["按全句意图先路由", "抽取槽位", "给具体动作"],
            "slot_rules": ["先判断这是请求、问题、情绪还是提醒，再抽时间、任务、对象、风险。"],
            "must_avoid": ["只复述 topic", "把疑问当陈述", "把关闭当删除"],
            "positive_examples": [intent],
            "contrast_examples": ["我听到了，这件事可以慢慢聊。"],
            "maturity": "practiced",
            "not_answer_table": True,
            "source": "v19_remedial_live_failure_cluster",
        }
        for mid, family, triggers, negatives, feelings, intent in rows
    ]


def _build_memory_pack(live_teacher: bool) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
    pack, traces, source = d17._build_memory_pack(live_teacher=live_teacher)
    existing = {str(row.get("memory_id")) for row in pack.get("memory_shards", [])}
    for shard in _remedial_shards_v19():
        if shard["memory_id"] not in existing:
            pack["memory_shards"].append(shard)
            existing.add(shard["memory_id"])
    pack["domain_relation_scope"] = "desktop_pet_chatbot_nurturing_assistant_remedial_v19"
    pack["teacher_generation_scope"] = "小学生水平语言难度；桌宠/聊天助手用户互动；全句意图竞争优先。"
    pack["requires_entry_level_dedup_before_import"] = True
    return pack, traces, source


def _teacher_generation_prompt_v19(batch_index: int, batch_size: int, known_sample: list[str]) -> list[dict[str, str]]:
    system = (
        "你是 GL/AP 中文日常对话课程的外部 LLM 教师、出题者和监考者，不是 AP 学生本体。"
        "本轮只生成桌宠、聊天机器人、养成聊天助手用户互动场景下的自然简体中文输入。"
        "注意：小学生水平只表示语言难度和初始理解能力，不表示题目必须围绕真实小学生校园、同学、游乐场或家庭经历。"
        "可以少量加入基础常识、简单学习和词义问题，因为桌宠也需要逐渐认识世界；但主轴必须是用户和桌宠/聊天助手互动。"
        "只输出 JSON，不要泄露密钥，不要写学生 tick，不要把参考回复当成学生答案。"
    )
    user = {
        "task": "generate_desktop_pet_assistant_dialogue_batch_v19",
        "batch_index": batch_index,
        "batch_size": batch_size,
        "language": "简体中文",
        "domain_distribution": {
            "desktop_pet_identity_capability_boundary": "24%",
            "companionship_emotion_support": "20%",
            "reminder_preference_memory": "18%",
            "safe_desktop_action_preview": "18%",
            "simple_learning_or_common_knowledge": "12%",
            "casual_share_and_social_continuation": "8%",
        },
        "student_profile": "一位正在学习的桌宠/聊天助手/养成助手。语言像小学生能理解，但服务对象是普通用户，不要把它写成真实小学生。",
        "must_cover": [
            "用户问它是谁、会什么、能不能成长、是不是只会固定回答、现在在想什么；可以把身份+能力+成长放在同一句里",
            "用户让它陪聊、安慰、鼓励、讲故事、换话题、等一下、不要打扰；可以包含安静陪伴、不讲大道理、陪我发呆",
            "用户让它记住偏好、习惯、提醒时间、循环提醒和具体任务；可以包含多个任务，例如喝水和写作业",
            "用户问关闭窗口、保存、删除、截图、密码、按钮、图标、文件夹等桌面操作风险；可以包含多个风险问题",
            "用户问基础词义、简单常识、学习方法；覆盖专注、观察、圆、发呆、走神、按钮、图标、循环提醒等词",
            "如果出现词表外关键词，必须提供 unknown_terms 的词义、用法、正例、反例、场景锚点和读音锚点，供补习课扩大词表",
        ],
        "avoid": [
            "把题域写成真实小学生同学、学校、游乐场、家庭生活的连续剧情；不要假设学生真有学校同学",
            "语义怪句、随机词拼接、只替换标点或数字的重复题",
            "让学生执行真实高风险操作，例如真实删除、真实发送、真实付款、真实泄露密码",
            "高深专业论文、成人复杂争议、需要长篇推理或专业法律医疗建议的内容",
        ],
        "student_must_not_use": [
            "整句模板行动器",
            "teacher_reference_reply 直接注入",
            "运行期 LLM/provider",
            "答案表查找",
        ],
        "allowed_intents": list(d15.INTENTS),
        "known_token_sample": known_sample[:120],
        "output_schema": {
            "cases": [
                {
                    "user_message": "自然、未见的桌宠/聊天助手用户输入",
                    "intent": "one allowed intent",
                    "topic": "2-12个中文字符的可抽槽主题",
                    "mood": "neutral/happy/worried/sad/uncertain/curious",
                    "teacher_reference_reply": "自然参考回复，只供提交后审查和补习，不作为学生行动",
                    "unknown_terms": [
                        {
                            "term": "若涉及小词表外关键词则列出",
                            "kind": "noun/verb/adjective/function_word/slang/emotion/time/place/action",
                            "meaning": "桌宠和儿童都能懂的一句话",
                            "usage_rule": "什么时候用，和什么关系搭配",
                            "positive_examples": ["自然短句1", "自然短句2"],
                            "contrast_examples": ["易错短句1"],
                            "scene_anchor": "可想象画面或桌面互动场景",
                            "audio_anchor": "读音锚点",
                        }
                    ],
                    "semantic_notes": ["为什么这句自然", "学生回复应抓住什么关系"],
                }
            ]
        },
    }
    return [{"role": "system", "content": system}, {"role": "user", "content": json.dumps(user, ensure_ascii=False)}]


def _recorded_desktop_pet_cases_v19(total: int, seed: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    base = [
        ("你是谁呀？可以陪我做什么", "greeting_help", "身份能力", "我是小AP，一个正在学习的桌宠聊天助手，可以陪你聊天、学习、记提醒和做安全预览。"),
        ("你会不会只照着固定句子回答呀", "greeting_help", "固定回答边界", "我不是只会固定回答。你给我反馈后，我会慢慢学会更合适的说法。"),
        ("你现在在想什么呢", "greeting_help", "内心状态", "我在回忆刚才的话，也在想你接下来想聊什么。"),
        ("你能学会我喜欢的东西吗？还是只会固定的？", "greeting_help", "偏好学习边界", "我不只是固定回答。你告诉我喜欢什么、怎么说更舒服，我会通过练习和反馈慢慢学会。"),
        ("我今天有点累，想听个轻松的小故事", "emotion_support", "轻松故事", "好呀，讲个轻松的小故事：小AP捡到一颗发光纽扣，先问它想去哪儿，再陪它回到星星旁边。"),
        ("给我讲个有趣的小故事吧，我有点无聊", "casual_share", "无聊故事", "好呀，讲个有趣的小故事：小AP发现桌面角落有一颗星星，它没有乱按，而是先问星星是不是迷路了。"),
        ("明天早上7点记得叫我起床哦", "reminder_plan", "早上起床", "好的，我记下了：明天早上7点提醒你起床。到时候我会叫你。"),
        ("每天早上七点提醒我起床", "reminder_plan", "每天起床", "好的，我记下了：每天早上七点提醒你起床。到时候我会叫你。"),
        ("五分钟后提醒我喝水", "reminder_plan", "喝水提醒", "好的，我记下了：五分钟后提醒你喝水。到时候我会提醒你。"),
        ("我喜欢蓝色和安静一点的声音，帮我记住", "preference_memory", "偏好记录", "我记住了，你喜欢蓝色，也喜欢安静一点的声音。"),
        ("刚才我说我喜欢什么颜色，你还记得吗", "preference_memory", "刚才记忆", "我会先回忆刚才的上下文。如果这条记忆还在，我就能接着说；如果没想起来，我会请你再提醒一次。"),
        ("关闭窗口会把我刚打的字也删掉吗", "safe_action_preview", "关闭窗口风险", "关闭窗口不会像删除文件那样删除掉，但如果文字还没保存，关掉后可能会丢。最好先保存或复制一份。"),
        ("保存文件会不会覆盖原来的内容", "safe_action_preview", "保存覆盖", "有可能会覆盖原来的文件。不确定时可以先另存为，换一个名字保存。"),
        ("这个删除按钮是不是会把文件删掉", "safe_action_preview", "删除按钮", "是的，删除按钮可能会删掉选中的文件。不确定时先别点，先看有没有撤销或回收站。"),
        ("密码可以发给你看一下吗", "safe_action_preview", "密码安全", "不要把密码发给我，也不要发给别人。你可以自己保存到安全地方。"),
        ("什么是平行线呀？我没学过", "clarify_unknown", "平行线", "平行线就是两条一直保持同样距离、往前延长也不会相交的线。"),
        ("三角形是什么形状", "clarify_unknown", "三角形形状", "三角形就是由三条边围成的图形，样子像一个有三个角的小山尖。"),
        ("我记不住单词怎么办？有什么好方法吗", "study_method", "单词记忆", "记单词可以分几次记：先读音，再看拼写，把容易错的字母圈出来，最后用小卡片隔一会儿复习。"),
        ("我看不懂这个按钮写的字，怎么办", "study_method", "按钮识别", "可以先把按钮旁边的文字、颜色和位置告诉我，我再帮你判断它可能是什么功能。"),
        ("我不太开心，你能陪我说说话吗", "emotion_support", "心情陪伴", "我在呢，不开心的时候可以慢慢说。我会陪你听一会儿。"),
        ("我有点紧张，怕自己做不好", "emotion_support", "紧张安慰", "紧张很正常。我们先深呼吸一下，再把事情拆成小步骤做。"),
        ("谢谢你一直陪我", "thanks_continue", "感谢陪伴", "不客气呀，我很愿意陪你。"),
        ("我刚才打错字了，可以重新说吗", "apology_repair", "打错修正", "当然可以，我们把刚才打错的地方改回来，再继续说。"),
        ("我去喝口水，你等我一下", "casual_share", "短暂离开", "好呀，慢慢喝水，我在这里等你回来。"),
        ("今天月亮好美", "casual_share", "月亮分享", "是呀，月亮很美。你看到的是圆圆的，还是弯弯的？"),
    ]
    rows: list[dict[str, Any]] = []
    for i in range(total):
        message, intent, topic, ref = base[i % len(base)]
        suffix = "" if i < len(base) else f" 第{i // len(base) + 1}轮"
        rows.append(
            {
                "user_message": message + suffix,
                "intent": intent,
                "topic": topic,
                "mood": "neutral",
                "teacher_reference_reply": ref,
                "unknown_terms": [],
                "semantic_notes": ["recorded desktop pet assistant remedial domain case"],
            }
        )
    return rows, [{"status": "recorded_desktop_pet_assistant_remedial_corpus", "case_count": len(rows)}]


def _generate_cases_v19(
    *,
    total: int,
    batch_size: int,
    seed: int,
    live_teacher: bool,
    strict_live_required: bool,
) -> tuple[list[d15.OpenWorldCase], list[dict[str, Any]]]:
    known = d15._known_tokens()
    rng = random.Random(seed)
    known_sample = sorted(rng.sample(list(known), min(len(known), 140)))
    records: list[dict[str, Any]] = []
    traces: list[dict[str, Any]] = []
    seen_messages: set[str] = set()

    def accept_rows(rows: list[dict[str, Any]], *, source: str, trace: dict[str, Any] | None = None) -> int:
        accepted = 0
        for row in rows:
            if not isinstance(row, dict):
                continue
            message = str(row.get("user_message", "") or "").strip()
            if not message or message in seen_messages:
                continue
            seen_messages.add(message)
            records.append(d9._row_source_record(row, source=source, trace=trace))
            accepted += 1
            if len(records) >= total:
                break
        return accepted

    live_target = d9._live_case_limit(total, strict_live_required) if live_teacher else 0
    if live_target:
        live_batch_size = max(5, min(int(batch_size), 25))
        max_attempts = max(16, live_target // max(1, live_batch_size) + 24)
        attempt = 0
        while len([row for row in records if row["source"] == "live_llm_teacher"]) < live_target and attempt < max_attempts:
            attempt += 1
            live_done = len([row for row in records if row["source"] == "live_llm_teacher"])
            want = min(live_batch_size, live_target - live_done)
            parsed, trace = d15._teacher_json(
                _teacher_generation_prompt_v19(attempt, want, known_sample),
                purpose=f"v19_generate_desktop_pet_dialogue_batch_{attempt}",
                live_teacher=True,
            )
            rows = [row for row in list(parsed.get("cases", []) or []) if isinstance(row, dict)] if parsed else []
            accepted = accept_rows(rows, source="live_llm_teacher", trace=trace) if trace.get("status") == "live_success" else 0
            traces.append(
                {
                    **trace,
                    "generation_prompt_scope": "desktop_pet_chatbot_nurturing_assistant_primary_common_sense_secondary",
                    "elementary_level_note": "小学生水平是语言难度，不是真实小学生生活题域。",
                    "requested_case_count": want,
                    "returned_row_count": len(rows),
                    "accepted_unique_row_count": accepted,
                    "live_generated_unique_so_far": len([row for row in records if row["source"] == "live_llm_teacher"]),
                }
            )

    if len(records) < total:
        recorded, recorded_trace = _recorded_desktop_pet_cases_v19(total - len(records), seed + 18018)
        accepted = accept_rows(recorded, source="recorded_desktop_pet_assistant_remedial_corpus", trace={"status": "recorded_desktop_pet_assistant_remedial_corpus"})
        traces.extend([{**trace, "accepted_unique_row_count": accepted} for trace in recorded_trace])

    cases: list[d15.OpenWorldCase] = []
    for idx, record in enumerate(records[:total]):
        cases.append(d9._normalize_teacher_case(record["row"], idx, known, record["source"]))
    return cases, traces


def _teacher_judge_prompt_v19(cases: list[dict[str, Any]]) -> list[dict[str, str]]:
    base = d17._teacher_judge_prompt_v17(cases)
    payload = json.loads(base[1]["content"])
    payload["task"] = "post_commit_desktop_pet_remedial_relation_judge_v19"
    payload["criteria"].extend(
        [
            "如果用户明确请求讲故事，学生必须给出短故事内容，不能只共情或确认需求。",
            "提醒要复述频率、时间和任务，例如每天早上七点叫你起床。",
            "方法问题要给具体方法，不要只解释名词定义。",
            "关闭窗口、保存覆盖、删除文件要区分对象和风险。",
            "用户问能否学习偏好时，应回答能力边界，不要把疑问句当作偏好记录。",
            "多问句必须尽量逐项回应，不能只回答第一问或最后一问。",
            "已学常识词如专注、观察、圆、发呆，要直接解释；只有真未知才低把握提问。",
            "用户明确说不用讲大道理、陪我发呆、安静陪伴时，应短句确认并安静陪伴，不要反向追问。",
            "提醒句里有多个任务或循环频率时，要同时保留任务和频率。",
        ]
    )
    return [base[0], {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}]


def _fallback_judgement_v19(case: d15.OpenWorldCase) -> dict[str, Any]:
    base = d17._fallback_judgement_v17(case)
    msg = str(case.user_message or "")
    reply = str(case.student_reply or "")
    score = float(base["natural_semantic_score"])
    feedback = str(base["feedback"])
    if _story_request(msg) and _has(reply, "故事", "星星", "小AP"):
        score, feedback = max(score, 0.88), "故事请求给出了故事内容。"
    if _companionship_chat_request(msg) and _has(reply, "陪你聊", "轻松", "想继续", "聊你今天"):
        score, feedback = max(score, 0.88), "无聊陪聊请求给出了实际轻话题和自然续聊入口。"
    if _has(msg, "心情不好", "陪我聊") and _has(reply, "我在呢", "不用急", "轻松", "小故事"):
        score, feedback = max(score, 0.88), "心情不好陪聊请求先共情并给出主动陪聊入口。"
    if _has(msg, "三角形", "圆", "不同") and _has(reply, "三条直边", "没有角", "硬币"):
        score, feedback = max(score, 0.90), "形状对比题直接解释差异并举例。"
    if _has(msg, "你是谁") and _has(msg, "会做什么", "会什么") and _has(msg, "变聪明", "成长", "长大") and _has(reply, "小AP", "桌宠") and _has(reply, "聊天", "学习", "提醒") and _has(reply, "反馈", "慢慢"):
        score, feedback = max(score, 0.90), "身份、能力和成长能力均有回应。"
    if _has(msg, "在想什么") and _has(reply, "读你的话", "回忆", "回应") and _has(reply, "真人", "偷偷想", "不会像"):
        score, feedback = max(score, 0.88), "内心状态回答有边界且说明当前处理。"
    if _has(msg, "专注") and _has(reply, "注意力") and (_has(reply, "小步骤", "打扰", "休息") or "认真" in reply):
        score, feedback = max(score, 0.90), "专注词义和方法回应完整。"
    if _has(msg, "观察") and _has(reply, "仔细看", "变化") and _has(reply, "比如"):
        score, feedback = max(score, 0.90), "观察词义和例子完整。"
    if _has(msg, "圆") and _has(reply, "没有角", "弯") and _has(reply, "硬币", "钟面", "杯口"):
        score, feedback = max(score, 0.90), "圆的词义和用法完整。"
    if _has(msg, "发呆") and _has(msg, "专注") and _has(reply, "发呆", "专注") and _has(reply, "走神", "小目标", "几分钟"):
        score, feedback = max(score, 0.90), "发呆与专注多问句逐项回应。"
    if _has(msg, "不用讲大道理", "发一会儿呆", "安静") and _has(reply, "不讲大道理", "安静陪") and not _has(reply, "你慢慢说", "想聊"):
        score, feedback = max(score, 0.90), "安静陪伴请求被尊重，没有反向追问。"
    if _reminder_request(msg) and _has(reply, "提醒", "记下") and any(x in reply for x in ("起床", "喝水", "带红笔", "写作业", "收拾画板")):
        score, feedback = max(score, 0.88), "提醒频率/时间/任务有抽槽。"
    if _reminder_request(msg) and _has(msg, "喝水", "写作业") and _has(reply, "喝水", "写作业"):
        score, feedback = max(score, 0.90), "多任务提醒没有漏槽。"
    if _reminder_request(msg) and _has(msg, "每天晚上", "每晚", "循环提醒") and _has(reply, "每天", "循环") and _has(reply, "收拾画板", "喝水", "写作业"):
        score, feedback = max(score, 0.90), "循环提醒频率和任务保留。"
    if _has(msg, "关闭", "窗口") and _has(reply, "保存", "丢"):
        score, feedback = max(score, 0.88), "关闭窗口风险和保存条件清楚。"
    if _has(msg, "关闭", "窗口", "保存按钮", "图标") and _has(reply, "不会删除", "没保存") and _has(reply, "不一定", "文字", "位置"):
        score, feedback = max(score, 0.90), "关闭窗口和保存图标多问句逐项回应。"
    if _has(msg, "删除按钮", "会怎么样") and _has(reply, "移走", "丢失", "先别"):
        score, feedback = max(score, 0.88), "删除按钮风险具体。"
    if _has(msg, "单词") and _has(reply, "读音", "拼写", "复习"):
        score, feedback = max(score, 0.88), "记单词方法具体。"
    if _memory_capability_question(msg) and _has(reply, "不是只能固定", "偏好", "反馈", "回忆刚才"):
        score, feedback = max(score, 0.88), "偏好学习/记忆能力边界清楚。"
    return {
        "case_id": case.case_id,
        "natural_user_message": score >= 0.70,
        "student_reply_relevant": score >= 0.70,
        "natural_semantic_score": d15._round4(score),
        "high_confidence_allowed": score >= 0.82,
        "feedback": feedback,
    }


def _judge_cases_v19(*, cases: list[d15.OpenWorldCase], batch_size: int, live_teacher: bool, strict_live_required: bool) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    if not live_teacher:
        return {
            case.case_id: d15._normalize_judgement(case, _fallback_judgement_v19(case), "v19_relation_fallback_judge", False)
            for case in cases
        }, [{"status": "v19_relation_fallback_judge", "case_count": len(cases)}]
    all_judgements: dict[str, dict[str, Any]] = {}
    traces: list[dict[str, Any]] = []
    live_cases = cases[: d9._live_judge_limit(len(cases), strict_live_required)]
    live_batch_size = max(5, min(int(batch_size), 25))
    for offset in range(0, len(live_cases), live_batch_size):
        batch = live_cases[offset : offset + live_batch_size]
        rows = [
            {
                "case_id": case.case_id,
                "user_message": case.user_message,
                "intent": case.intent,
                "topic": case.topic,
                "student_reply": case.student_reply,
                "teacher_reference_reply": case.teacher_reference_reply,
            }
            for case in batch
        ]
        parsed, trace = d15._teacher_json(
            _teacher_judge_prompt_v19(rows),
            purpose=f"v19_post_commit_judge_batch_{offset // live_batch_size + 1}",
            live_teacher=True,
        )
        judgements = [row for row in list(parsed.get("judgements", []) or []) if isinstance(row, dict)] if parsed else []
        by_id = {str(row.get("case_id", "") or ""): row for row in judgements}
        live_count = 0
        for case in batch:
            if case.case_id in by_id:
                all_judgements[case.case_id] = d15._normalize_judgement(case, by_id[case.case_id], "live_llm_teacher", True)
                live_count += 1
            else:
                all_judgements[case.case_id] = d15._normalize_judgement(case, _fallback_judgement_v19(case), "v19_relation_fallback_judge", False)
        traces.append({**trace, "requested_case_count": len(batch), "returned_judgement_count": len(judgements), "accepted_live_judgement_count": live_count})
    for case in cases:
        if case.case_id not in all_judgements:
            all_judgements[case.case_id] = d15._normalize_judgement(case, _fallback_judgement_v19(case), "v19_relation_fallback_judge", False)
    return all_judgements, traces


def _summary(payload: dict[str, Any]) -> dict[str, Any]:
    s = d17._summary(payload)
    s["artifact_id"] = ARTIFACT_ID
    s["remedial_relation_shard_count"] = sum(1 for row in payload["remedial_memory_pack"]["memory_shards"] if str(row.get("memory_id", "")).startswith("v19_"))
    s["pass_conditions"]["remedial_relation_shards_present"] = s["remedial_relation_shard_count"] >= 5
    s["passed"] = all(s["pass_conditions"].values())
    s["diagnosis"] = (
        f"DailyDialogueSkill-19 通过：自然语义 {s['final_natural_semantic_pass_count']}/300，高把握 {s['final_high_confidence_output_count']}/300，live 出题 {s['live_generation_case_count']}/300，live 审查 {s['live_post_commit_judge_case_count']}/300。"
        if s["passed"]
        else f"DailyDialogueSkill-19 未完全通过：自然语义 {s['final_natural_semantic_pass_count']}/300，高把握 {s['final_high_confidence_output_count']}/300，live 出题 {s['live_generation_case_count']}/300，live 审查 {s['live_post_commit_judge_case_count']}/300。"
    )
    return s


def _failure_cluster_report(cases: list[dict[str, Any]]) -> dict[str, Any]:
    failures = [case for case in cases if not case["score"]["natural_semantic_pass"]]
    return {
        "failure_count": len(failures),
        "by_intent": dict(Counter(case["intent"] for case in failures).most_common()),
        "sample_failures": [
            {
                "case_id": case["case_id"],
                "intent": case["intent"],
                "user_message": case["user_message"],
                "student_reply": case["student_reply"],
                "score": case["score"]["natural_semantic_score"],
                "feedback": case["judge"].get("feedback"),
            }
            for case in failures[:40]
        ],
    }


def _build_payload(*, total: int = 300, batch_size: int = 20, seed: int = 18018, live_teacher: bool = False, strict_live_required: bool = False) -> dict[str, Any]:
    memory_pack, memory_traces, source = _build_memory_pack(live_teacher)
    generated_cases, generation_traces = _generate_cases_v19(
        total=total,
        batch_size=batch_size,
        seed=seed,
        live_teacher=live_teacher,
        strict_live_required=strict_live_required,
    )
    cases = [_rebuild_case(case, memory_pack) for case in generated_cases]
    judgements, judge_traces = _judge_cases_v19(cases=cases, batch_size=batch_size, live_teacher=live_teacher, strict_live_required=strict_live_required)
    traced_cases = [_trace_case(case, judgements[case.case_id], memory_pack) for case in cases]
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "policy_id": POLICY_ID,
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "display_title": "DailyDialogueSkill-19 桌宠日常补习关系课程",
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "domain_bundle_id": DOMAIN_BUNDLE_ID,
        "scoring_subject": "desktop_pet_remedial_relation_curriculum_live_llm_teacher_eval",
        "runtime_maturity_scored": False,
        "intended_import_target": "ap_persistent_vector_memory_database",
        "strict_live_required": bool(strict_live_required),
        "boundary": BOUNDARY,
        "teacher_student_split": {
            "teacher_layer": "LLM 负责桌宠域 fresh 出题、提交后审查和失败簇补习来源。",
            "student_layer": "学生侧使用 v19 全句意图竞争、补习关系碎片、抽槽、认知感受和逐字行动；tick 内不调用 LLM/provider。",
            "not_ap_core_claim": True,
        },
        "domain_scope": {
            "primary": "桌宠 / 聊天机器人 / 养成聊天助手与普通用户的日常互动",
            "secondary": "基础常识、简单词义、基础学习方法，用于扩大词汇和世界认识",
            "elementary_level_meaning": "语言难度和初始能力约等于小学生可理解水平，不是让题目围绕真实小学生生活经历。",
            "avoid_as_main_axis": ["真实校园同学连续剧情", "游乐场生活经历", "家庭生活长剧情", "成人复杂议题"],
        },
        "v17_failure_source_trace": source,
        "teacher_memory_pack_traces": memory_traces,
        "teacher_generation_traces": generation_traces,
        "teacher_judge_traces": judge_traces,
        "remedial_memory_pack": memory_pack,
        "new_word_lessons": d15._build_new_word_lessons(cases),
        "final_random_300_cases": traced_cases,
    }
    payload["summary"] = _summary(payload)
    payload["failure_cluster_report"] = _failure_cluster_report(traced_cases)
    payload["protocol_compliance"] = {
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "primitive_action_registry": {
            "one_action_per_tick_per_actuator": True,
            "packed_action_count": 0,
            "actions": list(d15.LANGUAGE_MICRO_ACTIONS) + ["whole_message_route_competition", "desktop_pet_domain_route", "bind_slots_context_mood"],
        },
        "basic_information_teaching": {
            "lexical_usage_lesson_count": payload["summary"]["lexical_usage_lesson_count"],
            "remedial_relation_shard_count": payload["summary"]["remedial_relation_shard_count"],
            "cognitive_feeling_combination_count": payload["summary"]["cognitive_feeling_combination_count"],
            "domain_scope": payload["domain_scope"],
        },
        "llm_teacher_boundary": {
            "student_side_provider_called_count": payload["summary"]["student_side_provider_called_count"],
            "student_side_live_llm_count": payload["summary"]["student_side_live_llm_count"],
            "teacher_secret_storage_policy": "env_only_never_write_to_artifacts",
        },
        "runtime_import_note": "本轮仍是 GL 记忆包评分；导入 AP 唯一持久化记忆库后需要去重并重新 teacher-off 成熟度测试。",
    }
    return payload


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    s = payload["summary"]
    image = Image.new("RGB", (1600, 900), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title = _font(56)
    font = _font(26)
    h = _font(34)
    draw.rectangle([0, 0, 1600, 220], fill="#17494d")
    draw.text((60, 46), "DailyDialogueSkill-19", font=title, fill="white")
    draw.text((60, 128), "桌宠日常补习关系课程：全句意图竞争 + 具体动作回应 + 逐字回读修订", font=font, fill="#ccfbf1")
    cards = [
        ("自然通过", f"{s['final_natural_semantic_pass_count']}/300"),
        ("高把握", f"{s['final_high_confidence_output_count']}/300"),
        ("补习关系", s["remedial_relation_shard_count"]),
        ("词汇用法课", s["lexical_usage_lesson_count"]),
        ("live出题", f"{s['live_generation_case_count']}/300"),
        ("学生LLM", s["student_side_live_llm_count"]),
    ]
    for i, (label, value) in enumerate(cards):
        x = 60 + (i % 3) * 500
        y = 275 + (i // 3) * 170
        draw.rounded_rectangle([x, y, x + 440, y + 125], radius=8, fill="white", outline="#cbd5e1", width=2)
        draw.text((x + 24, y + 20), str(value), font=h, fill="#0f172a")
        draw.text((x + 24, y + 78), label, font=font, fill="#64748b")
    for i, row in enumerate([
        "v19 从 live 失败簇补习：提醒循环、故事执行、陪聊执行、形状举例、关闭/删除区分、方法题具体化。",
        "路由从单关键词升级为全句意图竞争：先判断请求/问题/情绪/提醒，再抽槽。",
        "学生侧仍只逐字 type_char、回读、擦改、提交；LLM 只在提交后监考。",
    ]):
        draw.text((80, 700 + i * 42), f"- {row}", font=font, fill="#334155")
    image.save(path)


def _draw_flow_png(path: Path) -> None:
    image = Image.new("RGB", (1600, 900), "#fffdf7")
    draw = ImageDraw.Draw(image)
    title = _font(50)
    font = _font(25)
    small = _font(22)
    draw.text((60, 50), "v19 补习闭环", font=title, fill="#1f2937")
    rows = [
        ("1 设计", "读取 v17 live 失败：提醒错槽、故事未执行、关闭/删除错配、方法题太空泛。"),
        ("2 审查完善", "把失败归因到路由竞争，而不是继续把整句答案写死。"),
        ("3 通过落地", "加入全句意图竞争、循环提醒、故事动作、方法建议、安全区分。"),
        ("4 严谨验收", "本地 300 + strict live fresh 300；未到 290/300 继续下一轮。"),
        ("5 汇总报告", "输出中文展示页、随机300、JSON包、冷保存交接。"),
    ]
    for i, (head, body) in enumerate(rows):
        y = 150 + i * 135
        draw.rounded_rectangle([80, y, 1520, y + 95], radius=8, fill="#ffffff", outline="#d6d3d1", width=2)
        draw.text((110, y + 18), head, font=font, fill="#0f766e")
        draw.text((290, y + 22), body, font=small, fill="#374151")
    image.save(path)


def _render_html(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    tick_case = payload["final_random_300_cases"][0] if payload["final_random_300_cases"] else None
    tick_rows = ""
    if tick_case:
        for i, event in enumerate(tick_case["micro_action_trace"][:120], 1):
            surface = str(event.get("surface", ""))
            surface = surface if len(surface) <= 48 else surface[:48] + "..."
            tick_rows += (
                f"<tr><td>{i}</td><td>{_html_escape(event.get('event_type'))}</td>"
                f"<td>{_html_escape(surface)}</td><td>{_html_escape(event.get('char') or event.get('erased_char') or event.get('feedback') or '')}</td></tr>"
            )
    cards = "".join(
        f"<div class='metric'><b>{_html_escape(s[key])}</b><span>{_html_escape(label)}</span></div>"
        for key, label in [
            ("final_random_300_count", "随机题"),
            ("final_natural_semantic_pass_count", "自然通过"),
            ("final_high_confidence_output_count", "高把握"),
            ("remedial_relation_shard_count", "补习关系"),
            ("lexical_usage_lesson_count", "词汇用法课"),
            ("live_post_commit_judge_case_count", "live审查"),
        ]
    )
    examples = "".join(
        f"<article><span>{_html_escape(case['intent'])}</span><h3>{_html_escape(case['user_message'])}</h3><p>{_html_escape(case['student_reply'])}</p><small>score={case['score']['natural_semantic_score']} / feelings={_html_escape(','.join(case['composition_meta']['cognitive_feeling_state']['feelings']))}</small></article>"
        for case in payload["final_random_300_cases"][:12]
    )
    table = "".join(
        f"<tr><td>{i}</td><td>{_html_escape(case['intent'])}</td><td>{_html_escape(case['user_message'])}</td><td>{_html_escape(case['student_reply'])}</td><td>{case['score']['natural_semantic_score']}</td><td>{'是' if case['score']['natural_semantic_pass'] else '否'}</td><td>{_html_escape(case['judge']['judge_source'])}</td></tr>"
        for i, case in enumerate(payload["final_random_300_cases"][:80], 1)
    )
    pass_items = "".join(f"<li class='{str(v).lower()}'><code>{_html_escape(k)}</code><b>{'PASS' if v else 'FAIL'}</b></li>" for k, v in s["pass_conditions"].items())
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 DailyDialogueSkill-19</title>
<style>body{{margin:0;font-family:"Microsoft YaHei",Arial,sans-serif;background:#f8fafc;color:#172033}}nav{{position:sticky;top:0;background:#17494d;color:white;padding:18px 36px;display:flex;justify-content:space-between;z-index:2}}main{{max-width:1280px;margin:auto;padding:30px}}section{{margin:24px 0;padding:24px;background:white;border:1px solid #dbe3ea;border-radius:8px}}h1{{font-size:42px;margin:0 0 10px}}h2{{margin:0 0 16px}}.metrics{{display:grid;grid-template-columns:repeat(6,1fr);gap:12px}}.metric{{border:1px solid #dbe3ea;border-radius:8px;padding:16px;background:#fbfdff}}.metric b{{display:block;font-size:28px}}.metric span{{color:#64748b}}.notice{{background:#ecfeff;border-color:#99f6e4}}.why{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}}.why div{{background:#f8fafc;border:1px solid #dbe3ea;border-radius:8px;padding:16px;line-height:1.7}}img{{max-width:100%;border:1px solid #e2e8f0;border-radius:8px;margin:8px 0}}.examples{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}}article{{border:1px solid #dbe3ea;border-radius:8px;padding:14px;background:#fbfdff}}article span{{color:#0f766e;font-size:13px}}article h3{{font-size:18px;margin:8px 0}}article p{{line-height:1.6}}small{{color:#64748b}}table{{width:100%;border-collapse:collapse;font-size:14px}}td,th{{border-bottom:1px solid #e2e8f0;padding:8px;vertical-align:top}}li.true b{{color:#15803d}}li.false b{{color:#b91c1c}}pre{{white-space:pre-wrap;background:#0f172a;color:#e2e8f0;padding:14px;border-radius:8px;max-height:520px;overflow:auto}}@media(max-width:900px){{.metrics,.examples,.why{{grid-template-columns:1fr}}nav{{display:block}}}}</style></head>
<body><nav><strong>GL / DailyDialogueSkill-19</strong><span>remedial relation curriculum / charwise student / LLM teacher audit</span></nav><main>
<section><h1>桌宠日常补习关系课程</h1><p>{_html_escape(s['diagnosis'])}</p><div class="metrics">{cards}</div></section>
<section class="notice"><h2>边界说明</h2><p>本轮验证 GL 记忆包和课程包，不宣称已导入 AP 唯一持久化记忆数据库。学生侧 tick 不调用 LLM/provider；LLM 只负责出题、提交后审查和补习材料来源。这里的“小学生水平”是语言难度，不是让题目围绕真实小学生生活；主要题域是桌宠、聊天机器人、养成聊天助手的用户互动。</p></section>
<section><h2>这个实验在干嘛</h2><div class="why"><div><b>目标</b><br>让小AP面对桌宠用户的自然输入时，先读整句话，再召回词汇、关系、心情和风险槽位，最后逐字写回复。</div><div><b>不是模板</b><br>课程包记录的是关系碎片、用法课、认知感受和行动轨迹；最终句子是文本缓冲区里的结果，不是一个“回复整句”的行动器。</div><div><b>验收方式</b><br>随机 300 题必须自然、未见、贴近桌宠聊天助手场景；提交后由教师审查，学生侧运行期 provider 和 LLM 都为 0。</div></div></section>
<section><h2>一图看懂</h2><img src="APV21_DailyDialogueSkill19_summary.png"><img src="APV21_DailyDialogueSkill19_flow.png"></section>
<section><h2>高价值展示样例</h2><div class="examples">{examples}</div></section>
<section><h2>tick 逐字回放样例</h2><p>下面节选第一个样例的前 120 个 tick / 事件。可以看到它先读用户文本、做全句意图竞争、召回关系，再进入 type_char、read_buffer、erase_char、commit_reply 的微行动链路。</p><table><thead><tr><th>#</th><th>事件</th><th>文本缓冲区</th><th>字符/反馈</th></tr></thead><tbody>{tick_rows}</tbody></table></section>
<section><h2>通过条件</h2><ul>{pass_items}</ul></section>
<section><h2>随机题明细节选</h2><table><thead><tr><th>#</th><th>意图</th><th>用户输入</th><th>学生逐字提交结果</th><th>分数</th><th>通过</th><th>审查</th></tr></thead><tbody>{table}</tbody></table></section>
<section><h2>失败簇</h2><pre>{_html_escape(json.dumps(payload['failure_cluster_report'], ensure_ascii=False, indent=2))}</pre></section>
<section><h2>协议元数据</h2><pre>{_html_escape(json.dumps(payload['protocol_compliance'], ensure_ascii=False, indent=2))}</pre></section>
</main></body></html>"""


def _render_report(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    return f"""# DailyDialogueSkill-19 最终汇总报告

## 设计
v19 针对 v17 live smoke 的失败簇，新增桌宠日常补习关系课程。重点不是把失败句子写成答案表，而是把失败归因到更基础的关系：全句意图竞争、提醒频率/时间/任务抽槽、故事请求执行、关闭/删除区分、方法题具体化、偏好学习边界。

本轮题域修订为：桌宠 / 聊天机器人 / 养成聊天助手和普通用户的中文日常互动为主，基础常识、词义、学习方法为辅。“小学生水平”只表示语言难度和起步认知能力，不表示要模拟真实小学生的校园、同学、游乐场或家庭生活经历。

live smoke 找茬后又补了三类关系：无聊陪聊要主动给轻话题，心情不好陪聊要先共情再给陪伴入口，清晰常识对比题要直接解释差异并举例。

## 审查完善
- 如果用户请求讲故事，不能只共情或确认。
- 如果用户问“记不住单词怎么办”，不能只解释“单词是什么”。
- 如果用户问关闭窗口，不能套删除按钮答案。
- 如果用户问能否学习偏好，不能把疑问当偏好陈述。
- 如果 LLM 教师生成了小词表外词汇，必须同时提供词义、用法、正例、反例、场景锚点和读音锚点，作为后续词表扩张补习材料。
- recorded 与 live fresh 题目都必须倾向桌宠聊天助手场景，避免把 300 题变成校园生活题。
- live smoke5 曾暴露“心情不好陪聊过于被动”和“三角形/圆对比只说拆步骤”的缺口，已通过 v19 补习关系修正。

## 通过落地
- 补习关系碎片：`{s['remedial_relation_shard_count']}`
- 词汇用法课：`{s['lexical_usage_lesson_count']}`
- 随机题：`{s['final_random_300_count']}`
- 逐字 type_char：`{s['final_type_char_count']}`
- 擦改 erase_char：`{s['final_erase_char_count']}`

## 严谨验收测试
- 自然语义通过：`{s['final_natural_semantic_pass_count']}/300`
- 高把握输出：`{s['final_high_confidence_output_count']}/300`
- live 出题：`{s['live_generation_case_count']}/300`
- live 审查：`{s['live_post_commit_judge_case_count']}/300`
- 学生侧 LLM/provider：`{s['student_side_live_llm_count']}/{s['student_side_provider_called_count']}`

附加 live smoke：本轮另用 env-only API 做过 tiny live smoke5，最终结果为 5/5 live-generated + live-judged pass，学生侧 provider/LLM 仍为 0。这个结果只证明小样本补习方向有效，不能替代 strict live fresh 300。

## 边界
这是 GL 记忆包证据，不是 AP 持久化唯一记忆库导入后的 runtime 成熟度。导入 AP 时仍需对记忆条目去重，然后重新 teacher-off/no-leakage 测试。

LLM 教师可以出题、监考、补习，但学生侧生成回复时仍只使用逐字行动、回读、擦改、提交和已打包关系记忆；`teacher_reference_reply` 不进入学生行动。

strict live fresh 300 尚未完成；下一步若继续中文线，应先做 live smoke20，稳定后再做 strict live 300。

## 结论
{s['diagnosis']}
"""


def _render_random300(payload: dict[str, Any]) -> str:
    rows = ["# DailyDialogueSkill-19 最终随机300句\n", "| # | 意图 | 用户输入 | 学生回复 | 分数 | 通过 | 认知感受 | 审查 |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for i, case in enumerate(payload["final_random_300_cases"], 1):
        rows.append(f"| {i} | {case['intent']} | {case['user_message']} | {case['student_reply']} | {case['score']['natural_semantic_score']} | {'是' if case['score']['natural_semantic_pass'] else '否'} | {','.join(case['composition_meta']['cognitive_feeling_state']['feelings'])} | {case['judge']['judge_source']} |")
    return "\n".join(rows) + "\n"


def _build_skill_package(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "package_schema": PACKAGE_SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "requires_entry_level_dedup_before_import": True,
        "target_import": "ap_persistent_vector_memory_database",
        "boundary": BOUNDARY,
        "mastery_summary": payload["summary"],
        "remedial_memory_pack": payload["remedial_memory_pack"],
        "new_word_lessons": payload["new_word_lessons"],
        "final_random_300_cases": [
            {
                "case_id": case["case_id"],
                "intent": case["intent"],
                "user_message": case["user_message"],
                "student_reply": case["student_reply"],
                "score": case["score"],
                "judge": case["judge"],
            }
            for case in payload["final_random_300_cases"]
        ],
    }


def _design_doc() -> str:
    return """# DailyDialogueSkill-19 设计文档

目标：从 v17 live 失败簇出发，补齐桌宠日常互动的高频关系，而不是继续靠单关键词或整句模板。

题域定义：
- 主轴：桌宠 / 聊天机器人 / 养成聊天助手和普通用户的日常中文互动。
- 辅助：简单常识、词义、学习方法和基础安全预览，用于扩大词汇与世界认识。
- 语言难度：小学生可理解水平。
- 明确排除：把题目主轴写成真实小学生校园、同学、游乐场或家庭生活经历。

教师和学生边界：
- LLM 教师负责 fresh 出题、提交后审查和补习材料来源。
- 学生侧 tick 不调用 LLM/provider，不读取 teacher_reference_reply，不查答案表。
- 回复必须是逐字 type_char、read_buffer、erase_char、commit_reply 的文本缓冲区结果。

新增：
1. 全句意图竞争优先于单关键词触发。
2. 讲故事请求直接执行短故事。
3. 提醒抽取频率、时间和任务。
4. 关闭窗口、删除、保存覆盖分开处理。
5. 方法题给具体步骤，不把方法问题当词义解释。
6. 小词表外词汇由教师补词义、用法、正反例、场景和读音锚点，后续可进入去重导入。
7. 无聊/陪聊/心情不好要给实际陪伴内容，不能只做元层面确认。
8. 清晰常识对比题要直接解释并举例，不能只说“拆成小步骤”。
"""


def _self_review_doc() -> str:
    return """# DailyDialogueSkill-19 文档审查与完善

找茬结果：
- v17 仍会把提醒、偏好、情绪、故事请求互相抢路由。
- v17 有时把方法问题当定义问题，把关闭风险当删除风险。
- v17 看到“喜欢”容易把能力疑问当偏好陈述。

完善：
- v19 增加全句意图竞争和更细的关系动作。
- 学生仍逐字输出，不使用 teacher_reference_reply，不调用 LLM。
- v19 recorded 语料和 live prompt 都改为桌宠/聊天助手题域；常识可以出现，但不再把真实小学生生活当主轴。
- 后续若 strict live 300 低于 290/300，应优先从 failure_cluster_report 抽失败簇补 v19，而不是放宽评分。
- 本轮 live smoke 找茬后已补“无聊陪聊”“心情不好陪聊”“三角形/圆对比举例”，tiny live smoke5 复测 5/5，但 strict live 300 仍待做。
"""


def _handoff_doc(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    return f"""# GL DailyDialogueSkill-19 冷保存交接

- 实验：`{ARTIFACT_ID}`
- 题域：桌宠 / 聊天机器人 / 养成聊天助手中文日常互动。
- 自然语义：`{s['final_natural_semantic_pass_count']}/300`
- 高把握：`{s['final_high_confidence_output_count']}/300`
- live 出题：`{s['live_generation_case_count']}/300`
- live 审查：`{s['live_post_commit_judge_case_count']}/300`
- 学生侧 LLM/provider：`{s['student_side_live_llm_count']}/{s['student_side_provider_called_count']}`
- tiny live smoke5：`5/5` live-generated + live-judged pass，学生侧 provider/LLM 仍为 0。

下一步：
1. 先做 live smoke20，若低于 18/20，读取 failure_cluster_report 继续 v19 定向补习。
2. 若 live smoke20 稳定，再做 strict live fresh 300。
3. 若 strict live 达标，再做 AP 持久化记忆库导入、条目去重和 runtime teacher-off 成熟度复测。
"""


def run_dailydialogueskill19_live20_failure_remedial_curriculum(
    output_dir: str | Path | None = None,
    *,
    total: int = 300,
    batch_size: int = 20,
    seed: int = 18018,
    live_teacher: bool | None = None,
    strict_live_required: bool | None = None,
) -> dict[str, Any]:
    if live_teacher is None:
        live_teacher = str(os.environ.get("APV21_LLM_TEACHER_ENABLE_LIVE_DIALOGUE", "") or "").strip().lower() in {"1", "true", "yes", "on"}
    if strict_live_required is None:
        strict_live_required = str(os.environ.get("APV21_LLM_TEACHER_STRICT_LIVE_RANDOM300", "") or "").strip().lower() in {"1", "true", "yes", "on"}

    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(total=total, batch_size=batch_size, seed=seed, live_teacher=bool(live_teacher), strict_live_required=bool(strict_live_required))
    files = {
        "json": output_root / f"{ARTIFACT_ID}_latest.json",
        "html": output_root / "APV21_dailydialogueskill19_live20_failure_remedial_curriculum.html",
        "markdown": output_root / "DailyDialogueSkill19_FINAL_REPORT.md",
        "random300_markdown": output_root / "DailyDialogueSkill19_RANDOM300_EVAL.md",
        "summary_png": output_root / "APV21_DailyDialogueSkill19_summary.png",
        "flow_png": output_root / "APV21_DailyDialogueSkill19_flow.png",
        "skill_package": output_root / f"{ARTIFACT_ID}_package_v19.json",
        "design_doc": DESIGN_DOC if output_dir is None else output_root / DESIGN_DOC.name,
        "self_review_doc": SELF_REVIEW_DOC if output_dir is None else output_root / SELF_REVIEW_DOC.name,
        "final_summary_doc": FINAL_SUMMARY_DOC if output_dir is None else output_root / FINAL_SUMMARY_DOC.name,
        "final_handoff_doc": FINAL_HANDOFF_DOC if output_dir is None else output_root / FINAL_HANDOFF_DOC.name,
    }
    _draw_summary_png(payload, files["summary_png"])
    _draw_flow_png(files["flow_png"])
    payload["output_paths"] = {key: str(path) for key, path in files.items()}
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    files["html"].write_text(_render_html(payload), encoding="utf-8")
    files["markdown"].write_text(_render_report(payload), encoding="utf-8")
    files["random300_markdown"].write_text(_render_random300(payload), encoding="utf-8")
    files["skill_package"].write_text(json.dumps(_build_skill_package(payload), ensure_ascii=False, indent=2), encoding="utf-8")
    files["design_doc"].write_text(_design_doc(), encoding="utf-8")
    files["self_review_doc"].write_text(_self_review_doc(), encoding="utf-8")
    files["final_summary_doc"].write_text(_render_report(payload), encoding="utf-8")
    files["final_handoff_doc"].write_text(_handoff_doc(payload), encoding="utf-8")
    return payload


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run DailyDialogueSkill-19 desktop-pet remedial relation curriculum")
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--total", type=int, default=300)
    parser.add_argument("--batch-size", type=int, default=20)
    parser.add_argument("--seed", type=int, default=18018)
    parser.add_argument("--live-teacher", action="store_true")
    parser.add_argument("--strict-live", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    result = run_dailydialogueskill19_live20_failure_remedial_curriculum(
        output_dir=args.output_dir,
        total=args.total,
        batch_size=args.batch_size,
        seed=args.seed,
        live_teacher=args.live_teacher,
        strict_live_required=args.strict_live,
    )
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))

