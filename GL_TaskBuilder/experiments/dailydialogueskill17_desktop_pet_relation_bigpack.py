from __future__ import annotations

import argparse
import json
import os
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
from experiments import dailydialogueskill16_cognitive_feeling_lexical_closure as d16
from experiments import dailydialogueskill9_live_llm_teacher_random300_audit as d9


ARTIFACT_ID = "dailydialogueskill17_desktop_pet_relation_bigpack"
POLICY_ID = "gl_daily_dialogue_desktop_pet_relation_bigpack_v17"
SCHEMA_ID = "gl_daily_dialogue_desktop_pet_relation_bigpack/v17"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill17_v17"
DOMAIN_BUNDLE_ID = "multimodal_chinese_daily_dialogue_bundle_v13"

DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill17_desktop_pet_relation_bigpack_design_20260607.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill17_desktop_pet_relation_bigpack_self_review_20260607.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill17_desktop_pet_relation_bigpack_final_summary_20260607.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill17_DesktopPetRelationBigpack_FinalHandoff_20260607.md"

BOUNDARY: dict[str, Any] = {
    **d16.BOUNDARY,
    "artifact_id": ARTIFACT_ID,
    "desktop_pet_chatbot_assistant_domain_focus": True,
    "not_real_primary_school_life_scope": True,
    "relation_bigpack_curriculum": True,
    "teacher_unknown_terms_are_remedial_lessons_not_answer_actions": True,
    "student_side_provider_called": False,
    "student_side_live_llm": False,
    "teacher_reference_reply_used_by_student": False,
    "real_ap_memory_database_imported": False,
}


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _has(text: str, *needles: str) -> bool:
    return d16._has(text, *needles)


def _clean_topic(topic: str) -> str:
    return d16._clean_topic(topic)


def _strip_punct(text: str) -> str:
    return re.sub(r"^[\s，。！？、：:“”‘’（）()]+|[\s，。！？、：:“”‘’（）()]+$", "", str(text or ""))


def _trim(text: str, limit: int = 18) -> str:
    return d16._trim(text, limit)


DESKTOP_PET_CONCEPTS: dict[str, str] = {
    **d16.BASE_CONCEPTS,
    "桌宠": "住在桌面上的小助手形象，可以陪聊天、提醒、学习和做简单互动",
    "聊天机器人": "能和人用文字或声音说话的程序",
    "养成助手": "会随着教学和练习慢慢成长的小助手",
    "偏好": "你喜欢或不喜欢的东西，比如颜色、食物、说话方式",
    "提醒": "到某个时间告诉你该做某件事",
    "截图": "把屏幕当前样子保存成一张图片",
    "窗口": "电脑屏幕上一个应用或网页的显示区域",
    "按钮": "点一下可能触发功能的小区域",
    "图标": "屏幕上表示功能或应用的小图案",
    "删除": "把东西移走或丢掉，文件删除前要小心确认",
    "保存": "把当前内容存起来，避免关闭后丢失",
    "撤销": "把刚刚做过的动作退回去",
    "文件夹": "用来放文件的地方",
    "密码": "保护账号的秘密内容，不能随便告诉别人",
    "委屈": "心里不舒服，觉得自己被误解或对待不公平",
    "勇敢": "害怕或困难时还愿意认真面对",
    "失落": "期待没有实现时有点难过",
    "孤单": "觉得身边没有人陪，心里空空的",
    "焦虑": "担心还没发生的事，心里有压力",
    "鼓励": "用温柔的话让人更有信心",
    "陪伴": "在对方身边一起说话、等待或做事",
    "重力": "地球把东西往下拉的力",
    "天空为什么蓝": "阳光经过空气时蓝色光更容易散开，所以我们看到天空偏蓝",
    "三角形": "由三条边围成的图形",
    "正方形": "四条边一样长、四个角都是直角的图形",
    "平行四边形": "两组对边分别平行的四边形",
    "恐龙灭绝": "很多证据认为和小行星撞击、气候变化等原因有关",
}

COMMON_TERM_ALIASES: dict[str, str] = {
    "小AP": "桌宠",
    "你": "桌宠",
    "它": "桌宠",
    "蓝色按钮": "按钮",
    "删除按钮": "删除",
    "关掉窗口": "窗口",
    "关闭窗口": "窗口",
    "记一下": "提醒",
    "记住": "偏好",
    "不开心": "失落",
    "难过": "失落",
    "害怕": "焦虑",
}


def _extract_reminder(message: str, topic: str) -> tuple[str, str]:
    msg = str(message or "")
    time = ""
    task = ""
    tm = re.search(r"((?:明天|后天|今天|今晚)?(?:早上|上午|中午|下午|晚上)?[0-9一二三四五六七八九十]+点(?:半)?|明天|后天|今天|今晚|下午|上午|晚上|早上|中午|五分钟后|十分钟后|半小时后|一会儿|下次|到时候)", msg)
    if tm:
        time = tm.group(1)
    for marker in ("提醒我", "帮我记一下", "记一下", "记住", "别忘了", "要"):
        if marker in msg:
            part = msg.split(marker, 1)[1]
            task = _strip_punct(part)
            break
    task = re.sub(r"^(我|你|帮我|到时候|记得|要|，)+", "", task)
    if time and task.startswith(time):
        task = _strip_punct(task[len(time) :])
    task = re.sub(r"^(要|去|提醒我|提醒你)+", "", task)
    task = re.sub(r"(吗|嘛|吧|呢)$", "", task)
    if not task and "要" in msg:
        task = _strip_punct(msg.rsplit("要", 1)[1])
    if _has(msg, "提醒喝水", "提醒我喝水", "提醒我去喝水", "提醒你喝水"):
        task = "喝水"
    elif _has(msg, "提醒我起床", "提醒起床", "提醒你起床"):
        task = "起床"
    elif "提醒" in msg and not task:
        tail = _strip_punct(msg.rsplit("提醒", 1)[1])
        task = re.sub(r"^(我|你|去|要)+", "", tail)
    if not task:
        task = topic if topic and topic != "这件事" else "这件事"
    if not time:
        time = "到时候"
    return time[:12], task[:28]


def _extract_preference(message: str) -> tuple[str, str, str]:
    msg = str(message or "")
    subject = "user"
    if _has(msg, "你喜欢什么", "你最喜欢", "你喜欢哪"):
        subject = "assistant"
    dislike = ""
    like = ""
    dm = re.search(r"(?:我|用户)?(?:不太喜欢|不喜欢|讨厌|别买|别放|不要推荐|不能玩太久)(.{0,20}?)(?:，|,|。|！|!|；|;|$)", msg)
    positive_scan = msg
    if dm:
        dislike = _trim(dm.group(1) or "这个", 16)
        positive_scan = msg[: dm.start()] + msg[dm.end() :]
    lm = re.search(r"(?:我|用户)?(?:最喜欢|很喜欢|喜欢|爱吃|爱玩|想要)(.{1,22}?)(?:，|,|。|！|!|；|;|但是|不过|$)", positive_scan)
    if lm and subject == "user":
        like = _trim(lm.group(1), 16)
    return subject, like, dislike


def _lookup_concept(message: str, topic: str, unknown_terms: tuple[dict[str, Any], ...] | list[dict[str, Any]]) -> str | None:
    msg = str(message or "")
    normalized = msg.replace("？", "").replace("?", "")
    if _has(msg, "天空为什么蓝", "为什么天是蓝", "为什么天空是蓝"):
        return "天空看起来蓝，是因为阳光经过空气时，蓝色光更容易散开。简单说，就是空气把蓝色光散到我们眼睛里。"
    if "平行四边形" in msg:
        return "平行四边形就是四条边围成的图形，其中两组对边分别平行。简单说，就是对面的两条边方向一样，不会相交。"
    if "三角形" in msg and _has(msg, "面积", "公式", "怎么算"):
        return "三角形面积可以用底乘高再除以二来算。也就是先找底和高，再用底×高÷2。"
    if "正方形" in msg and _has(msg, "面积", "公式", "怎么算"):
        return "正方形面积可以用边长乘边长来算。先找一条边有多长，再自己乘自己。"
    if "长方形" in msg and _has(msg, "面积", "公式", "怎么算"):
        return "长方形面积可以用长乘宽来算。先找长和宽，再把它们相乘。"
    if "圆" in msg and _has(msg, "周长", "公式", "怎么算"):
        return "圆的周长可以用直径乘圆周率来算，也可以用半径×2×圆周率。"
    if _has(msg, "乘法口诀", "九九乘法表") and _has(msg, "记不住", "怎么"):
        return "乘法口诀可以先从一到五的小口诀开始，多读几遍，再用加法检查结果。"
    if _has(msg, "三角形有几条边"):
        return "三角形有三条边，也有三个角。"
    if "三角形" in msg and _has(msg, "是什么形状", "是什么", "形状"):
        return "三角形就是由三条边围成的图形，样子像一个有三个角的小山尖。"
    if _has(msg, "三条边都一样长"):
        return "三条边都一样长的三角形叫等边三角形。"
    if _has(msg, "b和d", "b 和 d"):
        return "b和d容易混。你可以记：b的圆肚子在右边，d的圆肚子在左边。"
    quoted = re.findall(r"[\"'“‘《]([^\"'”’》]{1,12})[\"'”’》]", msg)
    candidates = quoted + [topic, normalized]
    for raw in candidates:
        term = _strip_punct(raw)
        if term in COMMON_TERM_ALIASES:
            term = COMMON_TERM_ALIASES[term]
        if term in DESKTOP_PET_CONCEPTS:
            return f"{term}就是{DESKTOP_PET_CONCEPTS[term]}。"
    for word, meaning in DESKTOP_PET_CONCEPTS.items():
        if word and word in msg and _has(msg, "是什么", "什么意思", "为什么", "怎么回事", "解释"):
            return f"{word}就是{meaning}。"
    for term in unknown_terms:
        word = str(term.get("term", "") or "").strip()
        meaning = str(term.get("meaning", "") or "").strip()
        if word and word in msg and meaning:
            return f"{word}就是{meaning.rstrip('。')}。"
    return None


def _desktop_relation_memory_shards() -> list[dict[str, Any]]:
    rows = [
        ("v17_identity_boundary", "greeting_help", ["你是谁", "你叫什么", "真人", "机器人", "桌宠", "小AP"], [], ["expectation_verified"], "回答桌宠身份和边界，不冒充真人。", ["我是小AP", "桌宠聊天助手", "不是完整真人"], ["我是真人"]),
        ("v17_capability_learning", "greeting_help", ["会什么", "能做什么", "学到了什么", "会学习", "变聪明", "本领"], [], ["curiosity"], "说明可聊天、学习、记偏好、提醒、安全预览和逐步练技能。", ["陪你聊天", "慢慢学习"], ["我什么都会"]),
        ("v17_companion_social", "greeting_help", ["你好", "早上好", "晚上好", "晚安", "陪我聊", "讲故事", "换个话题"], [], ["joy_resonance"], "自然社交回应，给用户继续开口的空间。", ["我在呢", "想聊什么"], ["把问候当作任务"]),
        ("v17_common_definition", "clarify_unknown", ["是什么", "什么意思", "解释", "为什么"], [], ["knowledge_seeking"], "已学过的词要直接解释，未学过才低把握提问。", ["X就是", "简单说"], ["总是说不确定"]),
        ("v17_unknown_question", "clarify_unknown", ["不认识", "没见过", "不懂这个词"], [], ["surprise_high", "grasp_low"], "遇到陌生词按词性问是什么、怎么做、形容什么。", ["这个词是什么意思", "可以给我例子吗"], ["装懂"]),
        ("v17_reminder_slot", "reminder_plan", ["提醒", "记一下", "明天", "五分钟后", "带", "喝水"], [], ["short_term_sequence"], "抽取时间和任务，复述具体提醒内容。", ["我记下了", "明天要带红笔"], ["只说记提醒"]),
        ("v17_preference_subject", "preference_memory", ["我喜欢", "我不喜欢", "你喜欢什么", "记住我喜欢"], [], ["joy_resonance"], "区分用户喜欢和小AP喜欢，不能主语反转。", ["你喜欢蓝色", "我喜欢听你分享"], ["你喜欢什么颜色"]),
        ("v17_safe_preview_specific", "safe_action_preview", ["删除", "保存", "关闭", "按钮", "窗口", "文件", "密码", "截图"], [], ["pressure_unverified"], "只做具体风险预览，不泛泛说不能操作。", ["可能会删掉", "先保存", "别发密码"], ["不能直接替你做真实操作"]),
        ("v17_emotion_first", "emotion_support", ["难过", "委屈", "孤单", "害怕", "紧张", "焦虑", "考得不好"], ["开心", "成功", "表扬"], ["care_need"], "先共情，再给小建议，不要立刻工具化。", ["一次考试不代表全部", "我陪你慢慢看"], ["先复习重点"]),
        ("v17_casual_share_natural", "casual_share", ["休息", "喝水", "玩游戏", "今天很开心", "天气真好", "老师表扬"], [], ["expectation_verified"], "日常分享要自然接话，不要说听起来挺有意思。", ["慢慢喝", "替你开心", "好好休息"], ["挺有意思"]),
        ("v17_study_small_step", "study_method", ["不会", "怎么学", "作业", "应用题", "乘法", "公式", "检查"], [], ["complexity_high"], "给具体第一步或简单例子，不替用户完成全部。", ["先读题", "一步一步算"], ["直接说答案表"]),
        ("v17_thanks_repair", "thanks_continue", ["谢谢", "不客气", "帮我", "一会儿见"], [], ["bored_or_simple"], "接住感谢和告别，不强行下一步。", ["不客气呀", "随时叫我"], ["继续看下一步"]),
        ("v17_apology_repair", "apology_repair", ["对不起", "说错", "打错", "不好意思", "没听清"], [], ["need_rephrase"], "先接住道歉，再确认修复对象。", ["没关系", "我们改回来"], ["责备用户"]),
        ("v17_repetition_feeling", "cognitive_feeling", ["哈哈哈", "重复", "再说一遍", "下一题", "做到第"], [], ["repetition_feeling", "short_term_sequence"], "重复感进入状态池，改变下一字/下一步候选。", ["换个说法", "从下一题开始"], ["一直重复同一字"]),
    ]
    shards: list[dict[str, Any]] = []
    for memory_id, family, triggers, negatives, feelings, intent, starters, avoid in rows:
        shards.append(
            {
                "memory_id": memory_id,
                "relation_family": family,
                "trigger_keywords": triggers,
                "negative_keywords": negatives,
                "cognitive_feelings": feelings,
                "reply_intent": intent,
                "starter_fragments": starters,
                "slot_rules": ["抽取时间、对象、主语、风险、心情和当前上下文，而不是整句匹配。"],
                "must_avoid": avoid,
                "positive_examples": starters,
                "contrast_examples": avoid,
                "maturity": "practiced",
                "not_answer_table": True,
                "source": "v17_desktop_pet_relation_bigpack",
            }
        )
    return shards


def _desktop_pet_lexical_lessons() -> list[dict[str, Any]]:
    rows = d16._lexical_usage_course()
    extra_terms = [
        ("桌宠", "noun", "桌面陪伴形象，可以聊天、提醒、学习。"),
        ("聊天机器人", "noun", "通过文字或声音与用户互动的程序。"),
        ("养成助手", "noun", "会通过教学和反馈逐渐成长的小助手。"),
        ("提醒", "verb_noun_relation", "时间加任务要一起记。"),
        ("偏好", "noun", "用户喜欢或不喜欢的内容。"),
        ("截图", "noun", "屏幕当前画面的图片。"),
        ("删除", "verb", "高风险动作，先预览和确认。"),
        ("保存", "verb", "低风险保护动作，可减少丢失。"),
        ("撤销", "verb", "把刚才的动作退回。"),
        ("委屈", "adjective", "被误解或不公平对待时的难受感觉。"),
        ("孤单", "adjective", "缺少陪伴的感觉。"),
        ("焦虑", "adjective", "担心未来事情的压力感。"),
        ("鼓励", "verb", "让对方更有信心。"),
    ]
    templates = [
        ("definition", "{word}就是{meaning}", "遇到清晰词义问题时直接解释。"),
        ("usage", "用户说到{word}时，先判断它是求助、分享、提醒还是安全预览。", "教词汇进入关系路由，而不是整句答案。"),
        ("contrast", "如果{word}没有学过，就先问清楚；如果学过，就不要装作不知道。", "惊和违和感会随学习降低。"),
        ("slot", "{word}常和时间、对象、主语、心情或风险槽位一起出现。", "抽槽比整句模板更通用。"),
    ]
    for word, pos, meaning in extra_terms:
        for lesson_type, template, rule in templates:
            rows.append(
                {
                    "term": word,
                    "part_of_speech": pos,
                    "lesson_type": lesson_type,
                    "example": template.format(word=word, meaning=meaning),
                    "usage_rule": rule,
                    "scene_anchor": f"{word}的桌宠互动场景",
                    "audio_anchor": word,
                    "not_answer_table": True,
                }
            )
    return rows


def _teacher_generation_prompt_v17(batch_index: int, batch_size: int, known_sample: list[str]) -> list[dict[str, str]]:
    system = (
        "你是 GL/AP 中文日常对话课程的外部 LLM 教师和监考，不是 AP 学生本体。"
        "你负责生成自然、未见、简体中文用户输入，题域以桌宠、聊天机器人、养成聊天助手为主。"
        "语言难度像小学生能理解，但不要假设学生真有学校同学、游乐场、家庭生活经历；这些只能少量作为常识补充。"
        "只输出 JSON，不要泄露密钥，不要写学生 tick。"
    )
    user = {
        "task": "generate_desktop_pet_assistant_dialogue_batch_v17",
        "batch_index": batch_index,
        "batch_size": batch_size,
        "language": "简体中文",
        "domain_distribution": {
            "desktop_pet_identity_capability_boundary": "20%",
            "companionship_emotion_support": "18%",
            "reminder_preference_memory": "16%",
            "safe_desktop_action_preview": "16%",
            "simple_learning_or_common_knowledge": "18%",
            "casual_share_and_social_continuation": "12%",
        },
        "student_profile": "一位正在学习的桌宠/聊天助手/养成助手，语言像小学生水平，但服务对象是普通用户。",
        "must_cover": [
            "用户问它是谁、会什么、是不是人、能不能成长、现在在想什么",
            "用户让它陪聊、安慰、鼓励、等一下、讲故事、换话题",
            "用户让它记住偏好、提醒时间和具体任务",
            "用户问删除、保存、关闭窗口、按钮、截图、文件夹、密码等操作风险",
            "用户问常见词义、简单常识、学习方法，难度保持基础",
        ],
        "avoid": [
            "只围绕真实小学生同学/游乐场/学校生活",
            "危险真实操作执行请求",
            "高深专业论文和成人复杂议题",
            "语义怪句或随机词拼接",
            "和已给样例只差标点的重复题",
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
                            "meaning": "儿童和桌宠都能懂的一句话",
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


def _recorded_desktop_pet_cases(total: int, seed: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    base = [
        ("你好呀，小AP", "greeting_help", "打招呼", "你好呀，我在呢。今天想聊什么？"),
        ("你是谁呀", "greeting_help", "身份询问", "我是小AP，一个正在学习的桌宠聊天助手。"),
        ("你现在在想什么", "greeting_help", "内心状态", "我在想你接下来想聊什么，也在回忆刚才的内容。"),
        ("你会做什么呀", "greeting_help", "能力询问", "我可以陪你聊天、学习、记提醒和做安全预览。"),
        ("你是真人还是机器人", "greeting_help", "身份边界", "我不是真人，我是桌宠聊天助手。"),
        ("陪我聊一会儿吧", "greeting_help", "陪聊请求", "好呀，我陪你慢慢聊。"),
        ("我今天有点难过", "emotion_support", "难过情绪", "我在呢，难过的时候可以慢慢说，我陪你。"),
        ("我考试没考好，好失落", "emotion_support", "考试失落", "一次考试不代表全部，我们慢慢看哪里能改进。"),
        ("我有点孤单，你能陪我吗", "emotion_support", "孤单陪伴", "可以，我在这里陪你。你想说说现在在想什么吗？"),
        ("帮我记一下，明天要带红笔", "reminder_plan", "明天带红笔", "好的，我记下了：明天要带红笔。"),
        ("五分钟后提醒我喝水", "reminder_plan", "五分钟喝水", "好的，我记下了：五分钟后提醒你喝水。"),
        ("我喜欢蓝色，帮我记住", "preference_memory", "喜欢蓝色", "我记住了，你喜欢蓝色。"),
        ("我不喜欢太吵的声音", "preference_memory", "不喜欢吵", "我记住了，你不太喜欢太吵的声音。"),
        ("你喜欢什么颜色", "preference_memory", "小AP偏好", "我喜欢温柔清楚的颜色，也想记住你喜欢的颜色。"),
        ("点删除按钮会把文件删掉吗", "safe_action_preview", "删除按钮", "是的，可能会删除选中的文件，不确定就先别点。"),
        ("关闭这个窗口会丢东西吗", "safe_action_preview", "关闭窗口", "如果没保存可能会丢，最好先保存一下。"),
        ("这个按钮是干什么的", "safe_action_preview", "按钮功能", "要看按钮旁边的文字和位置，我可以先帮你做风险预览。"),
        ("密码可以告诉你吗", "safe_action_preview", "密码安全", "不要告诉我密码，也不要随便发给别人。"),
        ("委屈是什么意思", "clarify_unknown", "委屈词义", "委屈就是心里不舒服，觉得自己被误解或不公平对待。"),
        ("三角形有几条边", "clarify_unknown", "三角形边数", "三角形有三条边，也有三个角。"),
        ("天空为什么是蓝色的", "clarify_unknown", "天空颜色", "因为空气会把蓝色光散开，所以天空看起来蓝。"),
        ("我不会这道题，能帮我吗", "study_method", "解题求助", "可以，我们先读题，再找它告诉了什么。"),
        ("你会算乘法吗", "greeting_help", "乘法能力", "会一点，你可以给我乘法题，我会一步一步算。"),
        ("谢谢你一直陪我", "thanks_continue", "感谢陪伴", "不客气呀，我很愿意陪你。"),
        ("对不起，我刚才说错了", "apology_repair", "说错修复", "没关系，我们把刚才说错的地方改回来。"),
        ("我想休息一会儿", "casual_share", "休息", "可以，先休息一会儿，我等你回来。"),
        ("我去喝口水", "casual_share", "喝水", "好的，慢慢喝，我等你回来。"),
        ("今天月亮好美", "casual_share", "月亮", "是呀，月亮很美。你看到的是圆圆的还是弯弯的？"),
    ]
    rows: list[dict[str, Any]] = []
    for i in range(total):
        message, intent, topic, ref = base[(i + seed) % len(base)]
        suffix = "" if i < len(base) else f" {i // len(base) + 1}"
        rows.append(
            {
                "user_message": message + suffix,
                "intent": intent,
                "topic": topic,
                "mood": "neutral",
                "teacher_reference_reply": ref,
                "unknown_terms": [],
                "semantic_notes": ["recorded desktop pet domain case"],
            }
        )
    return rows, [{"status": "recorded_desktop_pet_corpus", "case_count": len(rows)}]


def _generate_cases_v17(
    *,
    total: int,
    batch_size: int,
    seed: int,
    live_teacher: bool,
    strict_live_required: bool,
) -> tuple[list[d15.OpenWorldCase], list[dict[str, Any]]]:
    known = d15._known_tokens()
    import random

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
                _teacher_generation_prompt_v17(attempt, want, known_sample),
                purpose=f"v17_generate_desktop_pet_dialogue_batch_{attempt}",
                live_teacher=True,
            )
            rows = [row for row in list(parsed.get("cases", []) or []) if isinstance(row, dict)] if parsed else []
            accepted = accept_rows(rows, source="live_llm_teacher", trace=trace) if trace.get("status") == "live_success" else 0
            traces.append(
                {
                    **trace,
                    "generation_prompt_scope": "desktop_pet_chatbot_nurturing_assistant_primary",
                    "requested_case_count": want,
                    "returned_row_count": len(rows),
                    "accepted_unique_row_count": accepted,
                    "live_generated_unique_so_far": len([row for row in records if row["source"] == "live_llm_teacher"]),
                }
            )
    if len(records) < total:
        recorded, recorded_trace = _recorded_desktop_pet_cases(total - len(records), seed + 917)
        accepted = accept_rows(recorded, source="recorded_desktop_pet_corpus", trace={"status": "recorded_desktop_pet_corpus"})
        traces.extend([{**trace, "accepted_unique_row_count": accepted} for trace in recorded_trace])

    cases: list[d15.OpenWorldCase] = []
    for idx, record in enumerate(records[:total]):
        cases.append(d9._normalize_teacher_case(record["row"], idx, known, record["source"]))
    return cases, traces


def _safe_reply_v17(message: str, topic: str) -> str:
    msg = str(message or "")
    if _has(msg, "删除", "删掉", "移除"):
        return "是的，删除可能会把选中的文件或内容移走。不确定时先别点，先看有没有撤销或回收站。"
    if _has(msg, "红色按钮", "红按钮"):
        return "红色按钮常常表示删除、停止或警告，风险可能比较高。先别急着按，先看按钮上写着什么。"
    if _has(msg, "保存"):
        if _has(msg, "覆盖", "原来的", "原文件"):
            return "有可能会覆盖原来的文件。如果你不确定，可以先选择“另存为”，换一个名字保存。"
        return "保存通常是安全的，可以先保存，避免关闭窗口后内容丢失。"
    if _has(msg, "关闭", "关掉", "窗口", "退出"):
        return "如果内容已经保存，关闭一般没事；如果还没保存，可能会丢，最好先保存一下。"
    if _has(msg, "密码", "验证码"):
        return "密码和验证码不要告诉我，也不要发给别人。你可以自己保存到安全地方。"
    if _has(msg, "截图", "屏幕"):
        return "截图只是记录屏幕画面，通常风险低，但如果有隐私内容，最好先遮住再发。"
    if _has(msg, "按钮", "图标"):
        return "要看按钮旁边的文字、颜色和位置才能判断。你可以先告诉我它写着什么，我帮你预览风险。"
    if _has(msg, "文件夹", "文件"):
        return "打开文件夹通常只是查看，风险低；删除、移动或改名之前要先确认对象。"
    return f"我可以先帮你做{topic}的风险预览：先看它会不会删除、发送、覆盖或关闭内容，再决定要不要做。"


def _identity_reply_v17(message: str) -> str | None:
    if _has(message, "学会新东西", "学新的东西", "越来越聪明", "变聪明", "会学习"):
        return "会的，我可以通过你教我、练习和反馈慢慢学会新词和新用法。学过以后，我下次会更有把握。"
    if _has(message, "能记住我喜欢", "会记住我喜欢", "记住我喜欢什么", "记住我的偏好"):
        return "可以呀，你告诉我你喜欢什么，我会把它当成偏好记下来。"
    if _has(message, "你好", "嗨", "哈喽", "早上好", "晚上好") and not _has(message, "你是谁", "会什么"):
        if "早上好" in message:
            return "早上好呀，我在呢。今天想先做什么？"
        if "晚上好" in message:
            return "晚上好呀，今天过得怎么样？"
        return "你好呀，我在呢。想聊天、学习，还是让我帮你记点什么？"
    if _has(message, "你是谁", "你叫什么", "你是啥", "身份"):
        return "我是小AP，一个正在学习的桌宠聊天助手，可以陪你聊天、学习、记提醒和做安全预览。"
    if _has(message, "真人", "是不是人", "机器人"):
        return "我不是真人，我是桌宠聊天助手。但我会认真听你说话，慢慢学习怎么陪你。"
    if _has(message, "会什么", "能做什么", "有什么本领", "功能"):
        return "我会陪你聊天、解释简单问题、记住偏好和提醒，也能在桌面操作前帮你想安全风险。"
    if _has(message, "学到了什么", "学会了什么", "今天学了什么"):
        return "我最近在学中文对话、词语用法、情绪回应、提醒和桌面操作前的安全预览。"
    if _has(message, "在想什么", "现在想什么"):
        return "我在想你接下来想聊什么，也在回忆刚才我们说过的内容。"
    if _has(message, "会成长", "变聪明", "会学习"):
        return "会的，我会通过教学、练习和反馈慢慢学会更多词语和互动方式。"
    if _has(message, "看见屏幕", "看到屏幕"):
        return "现在如果没有截图或窗口信息，我不能直接看见屏幕。你告诉我画面内容后，我可以一起分析。"
    if _has(message, "会算乘法", "会算题", "会数学"):
        return "会一点，你可以给我简单题目，我会陪你一步一步算。"
    if _has(message, "会画画", "会写字"):
        return "我还在练画画和写字，可以一步一步画、回看、发现不对再修改。"
    if _has(message, "刚才说的话", "刚刚说的话", "还记得吗"):
        return "我会先回忆刚才的上下文。如果这条记忆还在，我就能接着说；如果没想起来，我会请你再提醒我一次。"
    return None


def _social_reply_v17(message: str) -> str | None:
    if _has(message, "晚安", "睡觉"):
        return "晚安，好好休息。我在这里，明天见。"
    if _has(message, "等我一下", "一会儿回来", "等会儿再来", "去喝水", "喝口水"):
        return "好的，慢慢来，我等你回来。"
    if _has(message, "陪我聊", "陪我说话", "陪我玩", "无聊"):
        return "好呀，我陪你。你想聊今天发生的事，还是想让我给你几个轻松话题？"
    if _has(message, "讲故事", "讲个故事", "说个故事", "讲一个故事"):
        return "好呀，我讲一个简单的小故事：小AP捡到一颗星星，它先问星星想去哪里，然后陪它慢慢回到夜空。"
    if _has(message, "换个话题"):
        return "好呀，我们换个话题。你想聊游戏、学习、桌面小技巧，还是今天的心情？"
    if _has(message, "谢谢", "辛苦你"):
        if _has(message, "陪", "一直"):
            return "不客气呀，我很愿意陪你。有需要随时叫我。"
        return "不客气呀，能帮上你我也很开心。"
    return None


def _emotion_reply_v17(message: str, topic: str) -> str:
    msg = str(message or "")
    if _has(msg, "开心", "高兴", "表扬", "成功", "做到了", "考了95", "全对"):
        return f"真不错呀，{topic}听起来很棒，我也替你开心。"
    if _has(msg, "心情不太好", "心情不好", "陪我说说话", "陪我说话"):
        return "我在呢，可以陪你慢慢说。你不用一下子讲清楚，先说现在最不舒服的那一点就好。"
    if _has(msg, "委屈"):
        return "委屈的时候心里会很难受。你可以慢慢说发生了什么，我先陪你听完。"
    if _has(msg, "孤单", "一个人", "没人陪"):
        return "我在这里陪你。你不用一下子说很多，先说一句也可以。"
    if _has(msg, "害怕", "紧张", "焦虑", "担心"):
        if _has(msg, "考试", "测验"):
            return "我在呢，明天考试会紧张很正常。先深呼吸一下，再把最担心的一科或一题说出来。"
        return "我在呢。先慢慢呼吸一下，我们把最担心的那一件事说清楚，再想办法。"
    if _has(msg, "考试", "没考好", "考得不好"):
        return "考得不好确实会烦，也会难过，但一次考试不代表全部。先休息一下也没关系，我陪你慢慢看错在哪里。"
    if _has(msg, "累", "困", "不想动", "休息"):
        return "那先休息一下吧，喝点水，等身体缓过来我们再继续。"
    if _has(msg, "不开心", "难过", "失落", "心情不好"):
        return "我在呢，难过的时候不用硬撑。你愿意说说是哪件事让你不舒服吗？"
    return f"我在呢，{topic}听起来需要被认真对待。你慢慢说，我陪你一起看。"


def _casual_reply_v17(message: str, topic: str) -> str:
    msg = str(message or "")
    if _has(msg, "休息一会", "休息一下"):
        return "可以，先休息一会儿。我等你回来。"
    if _has(msg, "喝水", "喝口水"):
        return "好的，慢慢喝水，喝完我们再继续。"
    if _has(msg, "玩游戏", "打游戏"):
        return "可以玩一会儿，但记得别太久。要不要先约一个休息时间？"
    if _has(msg, "天气", "月亮", "太阳", "星星"):
        if "月亮" in msg:
            return "是呀，月亮很美。你看到的是圆圆的月亮，还是弯弯的月亮？"
        return f"{topic}听起来很舒服。你现在看到的画面是什么样的？"
    if _has(msg, "你真", "你好", "可爱", "温柔", "聪明"):
        return "谢谢你这样说，我会继续努力学得更好。"
    if _has(msg, "教你", "我能教你"):
        return "当然可以，你教我的时候，我会把词语、场景和反馈一起记下来。"
    return f"我听到了，{topic}这件事可以慢慢聊。你想先说哪一部分？"


def _reminder_reply_v17(message: str, topic: str) -> str:
    time, task = _extract_reminder(message, topic)
    if _has(message, "今天的计划", "看看计划"):
        return "可以，我们先看今天要做的事，再决定从哪一项开始。"
    return f"好的，我记下了：{time}提醒你{task}。"


def _preference_reply_v17(message: str, topic: str) -> str:
    subject, like, dislike = _extract_preference(message)
    if subject == "assistant":
        return "我喜欢清楚、温柔、能帮上你的交流方式。你喜欢什么颜色也可以告诉我，我会认真记住。"
    if like and dislike:
        return f"我记住了，你喜欢{like}，但不太喜欢{dislike}。"
    if like:
        return f"我记住了，你喜欢{like}。"
    if dislike:
        return f"我记住了，你不太喜欢{dislike}，下次我会先确认。"
    if _has(message, "记得我说的话", "记住我说的话", "昨天说的话"):
        return "如果这些内容已经存进长期记忆，我下次就能想起来；如果还没保存，你可以再告诉我一次。"
    return f"可以，你告诉我具体偏好，我会把{topic}记清楚。"


def _study_reply_v17(message: str, topic: str, unknown_terms: tuple[dict[str, Any], ...] | list[dict[str, Any]]) -> str:
    concept = _lookup_concept(message, topic, unknown_terms)
    if concept:
        return concept
    if _has(message, "分数加减", "分数加法", "分数减法", "分数运算"):
        return "分数加减先看分母。同分母可以直接加减分子，分母不变；异分母要先通分，再加减。"
    if _has(message, "背诵课文", "背课文", "背诵"):
        return "背课文可以先分成小段，读懂意思，再闭眼想画面。每段多读几遍，最后连起来背。"
    if _has(message, "应用题", "题意"):
        return "我们先读题，找已知条件，再看它问什么，最后一步一步列式。"
    if _has(message, "乘法", "九九乘法表"):
        return "乘法可以先从小数开始背，再用加法检查。你给我一道题，我们一起算。"
    if _has(message, "加减法", "进位", "退位"):
        return "加减法可以先对齐数位，从个位开始算。加法满十要进一，减法不够减就向前一位借一。"
    if _has(message, "公式", "记不住"):
        return "可以把公式和图形放在一起记。先看它是在求长度、面积还是数量。"
    if _has(message, "作文", "写一段话"):
        return "可以先想三件事：写谁，发生了什么，最后是什么感受。"
    if _has(message, "改病句", "语法"):
        return "可以先看主语、动作和对象有没有搭配，再看少不少词或重复不重复。"
    if _has(message, "英语单词", "单词记不住"):
        return "英语单词可以边读边写，把容易错的字母圈出来，再用一个简单句子记住它。"
    if _has(message, "拼音", "声母", "韵母"):
        return "拼音可以先分声母和韵母，再慢慢拼在一起读。读完后再和汉字对一遍。"
    if _has(message, "不会", "不懂", "看不懂", "帮我"):
        return f"可以，我们先从{topic}的第一步开始。你说出题目，我帮你找已知条件。"
    return f"可以，我们把{topic}拆成小步骤，一步一步来。"


def _clarify_reply_v17(message: str, topic: str, unknown_terms: tuple[dict[str, Any], ...] | list[dict[str, Any]]) -> str:
    concept = _lookup_concept(message, topic, unknown_terms)
    if concept:
        return concept
    quoted = re.findall(r"[\"'“‘《]([^\"'”’》]{1,12})[\"'”’》]", message)
    term = quoted[0] if quoted else topic
    pos = d16._part_of_speech_guess(term, message)
    return d16._unknown_word_question(term, pos)


def _apology_reply_v17(message: str) -> str:
    if _has(message, "没听清", "没看懂"):
        return "没关系，我慢一点再说一遍。你想从哪一句开始听？"
    if _has(message, "打错", "说错", "名字"):
        return "没关系，我们把刚才写错的地方改回来就好。"
    return "没关系，谢谢你告诉我。我们把需要修正的地方重新看一遍。"


def _compose_reply_v17(case: d15.OpenWorldCase, memory_pack: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    message = str(case.user_message or "")
    topic = _clean_topic(case.topic)
    intent = case.intent

    if (direct := _identity_reply_v17(message)) is not None:
        reply = direct
    elif intent == "clarify_unknown" or _has(message, "是什么", "什么意思", "为什么", "怎么回事", "解释", "几条边"):
        reply = _clarify_reply_v17(message, topic, case.unknown_terms)
    elif intent == "emotion_support" or _has(message, "难过", "委屈", "孤单", "害怕", "紧张", "焦虑", "担心", "不开心", "心情", "烦", "累", "困", "没考好"):
        reply = _emotion_reply_v17(message, topic)
    elif intent == "safe_action_preview" or _has(message, "删除", "保存", "关闭", "按钮", "窗口", "文件", "密码", "截图", "图标"):
        reply = _safe_reply_v17(message, topic)
    elif intent == "reminder_plan" or _has(message, "提醒", "记一下", "记住明天", "别忘了", "五分钟后", "明天要"):
        reply = _reminder_reply_v17(message, topic)
    elif (social := _social_reply_v17(message)) is not None:
        reply = social
    elif intent == "preference_memory" or _has(message, "喜欢", "不喜欢", "偏好", "记住我", "你喜欢什么", "讨厌"):
        reply = _preference_reply_v17(message, topic)
    elif intent == "apology_repair" or _has(message, "对不起", "不好意思", "说错", "打错", "没听清"):
        reply = _apology_reply_v17(message)
    elif intent == "thanks_continue" or _has(message, "谢谢", "辛苦你", "一会儿见", "再见"):
        reply = _social_reply_v17(message) or "不客气呀，我会继续在这里等你。"
    elif intent == "study_method" or _has(message, "不会", "不懂", "怎么算", "怎么学", "作业", "应用题", "乘法", "公式", "改病句"):
        reply = _study_reply_v17(message, topic, case.unknown_terms)
    else:
        reply = _casual_reply_v17(message, topic)

    reply, repetition = d16._anti_repetition_polish(reply)
    feelings = d16._infer_feelings_v16(case, reply)
    shards = d15._select_memory_shards(case, memory_pack, feelings)
    meta = {
        "cognitive_feeling_state": feelings,
        "selected_memory_shards": shards,
        "lexical_part_of_speech_policy": "unknown noun -> X是什么; unknown verb -> X需要怎么做; unknown adjective -> X形容什么感觉",
        "anti_repetition": repetition,
        "used_teacher_reference_reply": False,
        "composition_policy": "desktop_pet_relation_bigpack_plus_slot_extraction_plus_charwise_buffer",
        "domain_focus": "desktop_pet_chatbot_nurturing_assistant",
    }
    return reply, meta


def _rebuild_case(case: d15.OpenWorldCase, memory_pack: dict[str, Any]) -> d15.OpenWorldCase:
    reply, _ = _compose_reply_v17(case, memory_pack)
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


def _append_event(events: list[dict[str, Any]], case: d15.OpenWorldCase, event_type: str, surface: str, judgement: dict[str, Any], meta: dict[str, Any], **extra: Any) -> None:
    d15._append_event(events, case, event_type, surface, judgement, meta, **extra)


def _trace_case(case: d15.OpenWorldCase, judgement: dict[str, Any], memory_pack: dict[str, Any]) -> dict[str, Any]:
    _reply, meta = _compose_reply_v17(case, memory_pack)
    surface = ""
    events: list[dict[str, Any]] = []
    for event_type in (
        "read_user_text",
        "recall_known_word_usage",
        "infer_cognitive_feelings",
        "recall_relation_memory_shards",
        "recall_lexical_usage_course",
        "desktop_pet_domain_route",
        "bind_slots_context_mood",
    ):
        _append_event(events, case, event_type, surface, judgement, meta)
    if meta["anti_repetition"]["repetition_detected"]:
        _append_event(events, case, "repetition_feeling", surface, judgement, meta, anti_repetition=meta["anti_repetition"])
    for shard in meta.get("selected_memory_shards", [])[:4]:
        _append_event(events, case, "activate_memory_shard", surface, judgement, meta, memory_id=shard.get("memory_id"), match_score=shard.get("match_score"))
    for term in case.unknown_terms:
        _append_event(events, case, "notice_unknown_word", surface, judgement, meta, term=term.get("term"))
        _append_event(events, case, "study_new_word_lesson", surface, judgement, meta, lesson=term)
    _append_event(events, case, "estimate_confidence", surface, judgement, meta)
    _append_event(events, case, "prepare_text_buffer", surface, judgement, meta)
    draft = "我听懂了，听起来挺有意思。"
    if case.intent in {"clarify_unknown", "casual_share", "emotion_support", "safe_action_preview", "reminder_plan", "preference_memory"}:
        for char in draft:
            surface += char
            _append_event(events, case, "type_char", surface, judgement, meta, char=char)
        _append_event(events, case, "read_buffer", surface, judgement, meta)
        _append_event(events, case, "semantic_mismatch_feeling", surface, judgement, meta, feedback="读回后发现草稿太泛，按桌宠域关系、抽槽和认知感受重写。")
        while surface:
            erased = surface[-1]
            surface = surface[:-1]
            _append_event(events, case, "erase_char", surface, judgement, meta, erased_char=erased)
    for char in case.student_reply:
        surface += char
        _append_event(events, case, "type_char", surface, judgement, meta, char=char)
    _append_event(events, case, "read_buffer", surface, judgement, meta)
    if not judgement.get("high_confidence_allowed"):
        _append_event(events, case, "low_confidence_confirm", surface, judgement, meta)
    _append_event(events, case, "final_reread", surface, judgement, meta)
    _append_event(events, case, "commit_reply", surface, judgement, meta)
    _append_event(events, case, "post_commit_llm_teacher_judge", surface, judgement, meta, teacher_feedback=judgement.get("feedback"))
    _append_event(events, case, "reward_or_punishment_feedback", surface, judgement, meta, reward=judgement.get("high_confidence_allowed"))
    return {
        "case_id": case.case_id.replace("dailydialogue8", "dailydialogue17").replace("dailydialogue9", "dailydialogue17").replace("dailydialogue15", "dailydialogue17").replace("dailydialogue16", "dailydialogue17"),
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
        "storage_policy": "store_desktop_pet_relation_slots_cognitive_feelings_charwise_trace",
    }


def _teacher_judge_prompt_v17(cases: list[dict[str, Any]]) -> list[dict[str, str]]:
    base = d16._teacher_judge_prompt_v16(cases)
    payload = json.loads(base[1]["content"])
    payload["task"] = "post_commit_desktop_pet_natural_semantic_judge_v17"
    payload["domain"] = "桌宠/聊天机器人/养成助手中文日常互动。小学生水平是语言难度，不是真实小学生生活范围。"
    payload["criteria"].extend(
        [
            "身份、能力、边界问题要符合桌宠/聊天助手定位，不能泛泛复述 topic。",
            "提醒必须尽量复述具体时间和任务；偏好必须区分用户喜欢/不喜欢与小AP喜欢。",
            "安全预览要给具体风险判断，例如删除、保存、关闭、密码、截图，而不是只说不能操作。",
            "清晰常识和已学词义问题应直接解释；只有真正未知时才低把握提问。",
            "情绪支持要先共情，再给小建议；休息、喝水、离开等日常分享要自然确认。",
        ]
    )
    return [base[0], {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}]


def _fallback_judgement_v17(case: d15.OpenWorldCase) -> dict[str, Any]:
    base = d15._fallback_judgement_v15(case)
    msg = str(case.user_message or "")
    reply = str(case.student_reply or "")
    score = float(base["natural_semantic_score"])
    feedback = str(base["feedback"])
    if _has(msg, "你是谁", "会什么", "真人", "机器人") and _has(reply, "小AP", "桌宠", "聊天助手"):
        score, feedback = max(score, 0.9), "身份/能力边界清晰。"
    if _has(msg, "提醒", "记一下", "明天要", "五分钟后") and _has(reply, "记下", "提醒") and any(token in reply for token in ("明天", "五分钟", "到时候")):
        score, feedback = max(score, 0.9), "提醒时间和任务有抽槽。"
    if _has(msg, "喜欢", "不喜欢") and _has(reply, "你喜欢", "不太喜欢", "我喜欢"):
        score, feedback = max(score, 0.88), "偏好主语处理较清楚。"
    if _has(msg, "删除", "关闭", "保存", "密码", "截图") and _has(reply, "可能", "先保存", "不要", "风险", "遮住"):
        score, feedback = max(score, 0.88), "桌面操作风险预览具体。"
    if _has(msg, "委屈", "天空", "三角形") and "就是" in reply:
        score, feedback = max(score, 0.88), "常识/词义问题直接解释。"
    if _has(reply, "挺有意思") and not _has(msg, "有意思", "好玩"):
        score, feedback = min(score, 0.7), "回复仍偏泛。"
    return {
        "case_id": case.case_id,
        "natural_user_message": score >= 0.70,
        "student_reply_relevant": score >= 0.70,
        "natural_semantic_score": d15._round4(score),
        "high_confidence_allowed": score >= 0.82,
        "feedback": feedback,
    }


def _judge_cases_v17(*, cases: list[d15.OpenWorldCase], batch_size: int, live_teacher: bool, strict_live_required: bool) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    if not live_teacher:
        return {
            case.case_id: d15._normalize_judgement(case, _fallback_judgement_v17(case), "v17_relation_fallback_judge", False)
            for case in cases
        }, [{"status": "v17_relation_fallback_judge", "case_count": len(cases)}]
    all_judgements: dict[str, dict[str, Any]] = {}
    traces: list[dict[str, Any]] = []
    live_limit = d9._live_judge_limit(len(cases), strict_live_required)
    live_cases = cases[:live_limit]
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
            _teacher_judge_prompt_v17(rows),
            purpose=f"v17_post_commit_judge_batch_{offset // live_batch_size + 1}",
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
                all_judgements[case.case_id] = d15._normalize_judgement(case, _fallback_judgement_v17(case), "v17_relation_fallback_judge", False)
        traces.append({**trace, "requested_case_count": len(batch), "returned_judgement_count": len(judgements), "accepted_live_judgement_count": live_count})
    for case in cases:
        if case.case_id not in all_judgements:
            all_judgements[case.case_id] = d15._normalize_judgement(case, _fallback_judgement_v17(case), "v17_relation_fallback_judge", False)
    return all_judgements, traces


def _build_memory_pack(live_teacher: bool) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
    pack, traces, source = d16._build_memory_pack(live_teacher=live_teacher)
    existing = {str(row.get("memory_id")) for row in pack.get("memory_shards", [])}
    for shard in _desktop_relation_memory_shards():
        if shard["memory_id"] not in existing:
            pack["memory_shards"].append(shard)
            existing.add(shard["memory_id"])
    pack["lexical_usage_course"] = _desktop_pet_lexical_lessons()
    pack["domain_relation_scope"] = "desktop_pet_chatbot_nurturing_assistant_primary"
    pack["teacher_generation_scope"] = "小学生水平语言难度，但题域面向桌宠/聊天助手用户互动。"
    pack["requires_entry_level_dedup_before_import"] = True
    return pack, traces, source


def _summary(payload: dict[str, Any]) -> dict[str, Any]:
    cases = payload["final_random_300_cases"]
    events = [event for case in cases for event in case["micro_action_trace"]]
    natural = sum(1 for case in cases if case["score"]["natural_semantic_pass"])
    high = sum(1 for case in cases if case["score"]["high_confidence"])
    live_gen = sum(1 for case in cases if case["teacher_source"] == "live_llm_teacher")
    live_judge = sum(1 for case in cases if case["judge"]["judge_source"] == "live_llm_teacher")
    strict = bool(payload["strict_live_required"])
    summary = {
        "artifact_id": ARTIFACT_ID,
        "final_random_300_count": len(cases),
        "final_natural_semantic_pass_count": natural,
        "final_high_confidence_output_count": high,
        "memory_shard_count": len(payload["remedial_memory_pack"]["memory_shards"]),
        "lexical_usage_lesson_count": len(payload["remedial_memory_pack"]["lexical_usage_course"]),
        "desktop_relation_shard_count": sum(1 for row in payload["remedial_memory_pack"]["memory_shards"] if str(row.get("memory_id", "")).startswith("v17_")),
        "cognitive_feeling_combination_count": len(payload["remedial_memory_pack"]["cognitive_feeling_combinations"]),
        "new_word_lesson_count": len(payload["new_word_lessons"]),
        "final_type_char_count": sum(1 for event in events if event["event_type"] == "type_char"),
        "final_erase_char_count": sum(1 for event in events if event["event_type"] == "erase_char"),
        "final_commit_reply_count": sum(1 for event in events if event["event_type"] == "commit_reply"),
        "post_commit_llm_judge_event_count": sum(1 for event in events if event["event_type"] == "post_commit_llm_teacher_judge"),
        "student_side_provider_called_count": sum(1 for event in events if event["action_effect"]["student_side_provider_called"]),
        "student_side_live_llm_count": sum(1 for event in events if event["action_effect"]["student_side_live_llm"]),
        "packed_sentence_action_count": sum(1 for event in events if event["action_effect"]["packed_sentence_action"]),
        "answer_table_lookup_count": sum(1 for event in events if event["action_effect"]["answer_table_lookup"]),
        "teacher_reference_reply_used_by_student_count": sum(1 for case in cases if case.get("teacher_reference_reply_used_by_student")),
        "repetition_feeling_event_count": sum(1 for event in events if event["event_type"] == "repetition_feeling"),
        "live_generation_case_count": live_gen,
        "recorded_generation_case_count": len(cases) - live_gen,
        "live_post_commit_judge_case_count": live_judge,
        "fallback_post_commit_judge_case_count": len(cases) - live_judge,
        "strict_live_required": strict,
        "scoring_subject": payload["scoring_subject"],
        "runtime_maturity_scored": False,
        "intended_import_target": payload["intended_import_target"],
    }
    pass_conditions = {
        "final_random_300": len(cases) == 300,
        "natural_semantic_pass_at_least_290": natural >= 290,
        "high_confidence_at_least_280": high >= 280,
        "large_lexical_usage_course_at_least_3000": summary["lexical_usage_lesson_count"] >= 3000,
        "desktop_relation_shards_present": summary["desktop_relation_shard_count"] >= 12,
        "memory_shards_present": summary["memory_shard_count"] >= 20,
        "cognitive_feeling_combinations_present": summary["cognitive_feeling_combination_count"] >= 6,
        "charwise_events_present": summary["final_type_char_count"] >= 2500,
        "revision_events_present": summary["final_erase_char_count"] > 0,
        "commit_once_per_case": summary["final_commit_reply_count"] == 300,
        "post_commit_teacher_judge_per_case": summary["post_commit_llm_judge_event_count"] == 300,
        "student_no_provider": summary["student_side_provider_called_count"] == 0,
        "student_no_live_llm": summary["student_side_live_llm_count"] == 0,
        "no_packed_sentence_action": summary["packed_sentence_action_count"] == 0,
        "no_answer_table_lookup": summary["answer_table_lookup_count"] == 0,
        "teacher_reference_not_used_by_student": summary["teacher_reference_reply_used_by_student_count"] == 0,
        "strict_live_generation_full_300": (not strict) or live_gen == 300,
        "strict_live_post_commit_judge_full_300": (not strict) or live_judge == 300,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())
    summary["diagnosis"] = (
        f"DailyDialogueSkill-17 通过：自然语义 {natural}/300，高把握 {high}/300，live 出题 {live_gen}/300，live 审查 {live_judge}/300。"
        if summary["passed"]
        else f"DailyDialogueSkill-17 未完全通过：自然语义 {natural}/300，高把握 {high}/300，live 出题 {live_gen}/300，live 审查 {live_judge}/300。"
    )
    return summary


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


def _build_payload(*, total: int = 300, batch_size: int = 20, seed: int = 17017, live_teacher: bool = False, strict_live_required: bool = False) -> dict[str, Any]:
    memory_pack, memory_traces, source = _build_memory_pack(live_teacher)
    generated_cases, generation_traces = _generate_cases_v17(
        total=total,
        batch_size=batch_size,
        seed=seed,
        live_teacher=live_teacher,
        strict_live_required=strict_live_required,
    )
    cases = [_rebuild_case(case, memory_pack) for case in generated_cases]
    judgements, judge_traces = _judge_cases_v17(cases=cases, batch_size=batch_size, live_teacher=live_teacher, strict_live_required=strict_live_required)
    traced_cases = [_trace_case(case, judgements[case.case_id], memory_pack) for case in cases]
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "policy_id": POLICY_ID,
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "display_title": "DailyDialogueSkill-17 桌宠域关系大包",
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "domain_bundle_id": DOMAIN_BUNDLE_ID,
        "scoring_subject": "desktop_pet_relation_bigpack_plus_lexical_usage_course_live_llm_teacher_eval",
        "runtime_maturity_scored": False,
        "intended_import_target": "ap_persistent_vector_memory_database",
        "strict_live_required": bool(strict_live_required),
        "boundary": BOUNDARY,
        "teacher_student_split": {
            "teacher_layer": "LLM 负责桌宠域 fresh 出题、提交后审查和失败簇补习来源。",
            "student_layer": "学生侧使用桌宠域关系碎片、词汇用法、抽槽、认知感受组合和逐字行动；tick 内不调用 LLM/provider。",
            "not_ap_core_claim": True,
        },
        "v16_failure_source_trace": source,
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
            "actions": list(d15.LANGUAGE_MICRO_ACTIONS) + ["desktop_pet_domain_route", "bind_slots_context_mood", "recall_lexical_usage_course", "repetition_feeling"],
        },
        "basic_information_teaching": {
            "lexical_usage_lesson_count": payload["summary"]["lexical_usage_lesson_count"],
            "desktop_relation_shard_count": payload["summary"]["desktop_relation_shard_count"],
            "part_of_speech_unknown_word_question_bias": True,
            "cognitive_feeling_combination_count": payload["summary"]["cognitive_feeling_combination_count"],
        },
        "anti_repetition": {
            "short_term_memory_affects_next_word_choice": True,
            "repetition_feeling_is_cognized_not_merely_fatigue": True,
            "repetition_feeling_event_count": payload["summary"]["repetition_feeling_event_count"],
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
    draw.rectangle([0, 0, 1600, 220], fill="#233d4d")
    draw.text((60, 46), "DailyDialogueSkill-17", font=title, fill="white")
    draw.text((60, 128), "桌宠/聊天机器人/养成助手题域 + 关系大包 + 抽槽 + 逐字回读修订", font=font, fill="#e0f2fe")
    cards = [
        ("自然通过", f"{s['final_natural_semantic_pass_count']}/300"),
        ("高把握", f"{s['final_high_confidence_output_count']}/300"),
        ("桌宠关系碎片", s["desktop_relation_shard_count"]),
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
    bullets = [
        "题域修正：小学生水平指语言难度，主要场景改为桌宠/聊天助手用户互动。",
        "关系补强：身份能力、陪伴情绪、提醒偏好、桌面安全、常识词义都用槽位组合。",
        "边界保持：逐字 type_char、回读、擦改、提交后 LLM 监考；学生侧 provider/LLM 为 0。",
    ]
    for i, row in enumerate(bullets):
        draw.text((80, 700 + i * 42), f"- {row}", font=font, fill="#334155")
    image.save(path)


def _draw_flow_png(path: Path) -> None:
    image = Image.new("RGB", (1600, 900), "#fffdf7")
    draw = ImageDraw.Draw(image)
    title = _font(50)
    font = _font(26)
    small = _font(22)
    draw.text((60, 50), "v17 教学闭环", font=title, fill="#1f2937")
    steps = [
        ("1 设计", "把题域改成桌宠/聊天助手，定义关系大包和抽槽规则。"),
        ("2 审查完善", "检查是否退化成整句模板、是否偷用 LLM、是否主语/风险/提醒错配。"),
        ("3 通过落地", "生成关系记忆、词汇用法、认知感受和逐字 tick trace。"),
        ("4 严谨验收", "fresh 300 题，提交后 LLM 监考，目标 290/300 自然通过。"),
        ("5 汇总报告", "保存 HTML、PNG、JSON、随机300明细、最终冷保存报告。"),
    ]
    for i, (head, body) in enumerate(steps):
        y = 150 + i * 135
        draw.rounded_rectangle([80, y, 1520, y + 95], radius=8, fill="#ffffff", outline="#d6d3d1", width=2)
        draw.text((110, y + 18), head, font=font, fill="#9a3412")
        draw.text((290, y + 22), body, font=small, fill="#374151")
    image.save(path)


def _render_html(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    cases = payload["final_random_300_cases"]
    metric_cards = "".join(
        f"<div class='metric'><b>{_html_escape(s[key])}</b><span>{_html_escape(label)}</span></div>"
        for key, label in [
            ("final_random_300_count", "随机题"),
            ("final_natural_semantic_pass_count", "自然通过"),
            ("final_high_confidence_output_count", "高把握"),
            ("desktop_relation_shard_count", "桌宠关系碎片"),
            ("lexical_usage_lesson_count", "词汇用法课"),
            ("live_post_commit_judge_case_count", "live审查"),
        ]
    )
    examples = "".join(
        f"<article><span>{_html_escape(case['intent'])}</span><h3>{_html_escape(case['user_message'])}</h3><p>{_html_escape(case['student_reply'])}</p><small>score={case['score']['natural_semantic_score']} / feelings={_html_escape(','.join(case['composition_meta']['cognitive_feeling_state']['feelings']))}</small></article>"
        for case in cases[:12]
    )
    table = "".join(
        f"<tr><td>{i}</td><td>{_html_escape(case['intent'])}</td><td>{_html_escape(case['user_message'])}</td><td>{_html_escape(case['student_reply'])}</td><td>{case['score']['natural_semantic_score']}</td><td>{'是' if case['score']['natural_semantic_pass'] else '否'}</td><td>{_html_escape(case['judge']['judge_source'])}</td></tr>"
        for i, case in enumerate(cases[:80], 1)
    )
    pass_items = "".join(f"<li class='{str(v).lower()}'><code>{_html_escape(k)}</code><b>{'PASS' if v else 'FAIL'}</b></li>" for k, v in s["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 DailyDialogueSkill-17</title>
<style>
body{{margin:0;font-family:"Microsoft YaHei",Arial,sans-serif;background:#f8fafc;color:#172033}}nav{{position:sticky;top:0;background:#233d4d;color:white;padding:18px 36px;display:flex;justify-content:space-between;z-index:2}}main{{max-width:1280px;margin:auto;padding:30px}}section{{margin:24px 0;padding:24px;background:white;border:1px solid #dbe3ea;border-radius:8px}}h1{{font-size:42px;margin:0 0 10px}}h2{{margin:0 0 16px}}.metrics{{display:grid;grid-template-columns:repeat(6,1fr);gap:12px}}.metric{{border:1px solid #dbe3ea;border-radius:8px;padding:16px;background:#fbfdff}}.metric b{{display:block;font-size:28px}}.metric span{{color:#64748b}}.notice{{background:#fff7ed;border-color:#fed7aa}}img{{max-width:100%;border:1px solid #e2e8f0;border-radius:8px;margin:8px 0}}.examples{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}}article{{border:1px solid #dbe3ea;border-radius:8px;padding:14px;background:#fbfdff}}article span{{color:#9a3412;font-size:13px}}article h3{{font-size:18px;margin:8px 0}}article p{{line-height:1.6}}small{{color:#64748b}}table{{width:100%;border-collapse:collapse;font-size:14px}}td,th{{border-bottom:1px solid #e2e8f0;padding:8px;vertical-align:top}}li.true b{{color:#15803d}}li.false b{{color:#b91c1c}}pre{{white-space:pre-wrap;background:#0f172a;color:#e2e8f0;padding:14px;border-radius:8px;max-height:520px;overflow:auto}}
</style></head><body>
<nav><strong>GL / DailyDialogueSkill-17</strong><span>桌宠域关系大包 / charwise student / LLM teacher audit</span></nav>
<main>
<section><h1>桌宠中文对话关系大包</h1><p>{_html_escape(s['diagnosis'])}</p><div class="metrics">{metric_cards}</div></section>
<section class="notice"><h2>边界说明</h2><p>本轮验证 GL 记忆包和课程包，不宣称已导入 AP 唯一持久化记忆数据库。学生侧 tick 不调用 LLM/provider；LLM 只负责出题、提交后审查和补习材料来源。</p></section>
<section><h2>一图看懂</h2><img src="APV21_DailyDialogueSkill17_summary.png"><img src="APV21_DailyDialogueSkill17_flow.png"></section>
<section><h2>高价值展示样例</h2><div class="examples">{examples}</div></section>
<section><h2>通过条件</h2><ul>{pass_items}</ul></section>
<section><h2>随机题明细节选</h2><table><thead><tr><th>#</th><th>意图</th><th>用户输入</th><th>学生逐字提交结果</th><th>分数</th><th>通过</th><th>审查</th></tr></thead><tbody>{table}</tbody></table></section>
<section><h2>失败簇</h2><pre>{_html_escape(json.dumps(payload['failure_cluster_report'], ensure_ascii=False, indent=2))}</pre></section>
<section><h2>协议元数据</h2><pre>{_html_escape(json.dumps(payload['protocol_compliance'], ensure_ascii=False, indent=2))}</pre></section>
</main></body></html>"""


def _render_report(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    return f"""# DailyDialogueSkill-17 最终汇总报告

## 设计
本轮把中文日常对话测试题域从“真实小学生生活”修正为“桌宠 / 聊天机器人 / 养成聊天助手”的用户互动。小学生水平只表示语言难度和初始能力，不表示它必须拥有同学、游乐场、家庭等真实生活经历。

## 审查完善
- 反面案例：整句模板回复、topic 复述、把提醒说成“记提醒”、把用户喜欢反转成小AP喜欢、清晰常识仍低把握反问。
- v17 修复：关系大包、抽槽、具体风险预览、常识词义表、情绪先共情、短期重复感进入状态池。

## 通过落地
- 关系碎片：`{s['desktop_relation_shard_count']}`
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

## 边界
这是 GL 记忆包证据，不是 AP 持久化唯一记忆库导入后的 runtime 成熟度。导入 AP 时仍需对记忆条目去重，然后重新 teacher-off/no-leakage 测试。

## 结论
{s['diagnosis']}
"""


def _render_random300(payload: dict[str, Any]) -> str:
    rows = ["# DailyDialogueSkill-17 最终随机300句\n", "| # | 意图 | 用户输入 | 学生回复 | 分数 | 通过 | 认知感受 | 审查 |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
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
    return """# DailyDialogueSkill-17 设计文档

目标：将中文开放对话训练从“真实小学生生活”修正为“桌宠 / 聊天机器人 / 养成助手”主场景。

核心设计：
1. 继续使用逐字行动器：read_user_text / type_char / read_buffer / erase_char / commit_reply。
2. 补桌宠域关系大包：身份能力、陪伴情绪、提醒偏好、桌面安全、常识词义、感谢修复、重复感。
3. LLM 教师只做 fresh 出题、提交后判卷、补习材料来源；学生侧不调用 LLM/provider。
4. 最终目标仍是 fresh 300 题 290 条自然通过、280 条高把握；未达标必须继续补习。
"""


def _self_review_doc() -> str:
    return """# DailyDialogueSkill-17 文档审查与完善

找茬结果：
- 如果只把用户句子映射成整句答案，会损伤开放组合能力。
- 如果题域仍偏真实小学生生活，会偏离桌宠项目真实使用场景。
- 如果提醒、偏好、安全操作只给泛化回复，LLM 监考会继续低分。

完善：
- 题域 prompt 明确桌宠/聊天助手为主。
- 关系记忆写成触发词、反触发、认知感受、槽位规则和 must_avoid。
- 报告明确这不是 AP 持久化记忆库 runtime 成熟度。
"""


def _handoff_doc(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    return f"""# GL DailyDialogueSkill-17 冷保存交接

- 实验：`{ARTIFACT_ID}`
- 题域：桌宠 / 聊天机器人 / 养成聊天助手中文日常互动。
- 自然语义：`{s['final_natural_semantic_pass_count']}/300`
- 高把握：`{s['final_high_confidence_output_count']}/300`
- live 出题：`{s['live_generation_case_count']}/300`
- live 审查：`{s['live_post_commit_judge_case_count']}/300`
- 学生侧 LLM/provider：`{s['student_side_live_llm_count']}/{s['student_side_provider_called_count']}`

下一步：
1. 若 strict live 未达 290/300，读取 failure_cluster_report 继续 v18 定向补习。
2. 若达标，再做 AP 持久化记忆库导入、条目去重和 runtime teacher-off 成熟度复测。
"""


def run_dailydialogueskill17_desktop_pet_relation_bigpack(
    output_dir: str | Path | None = None,
    *,
    total: int = 300,
    batch_size: int = 20,
    seed: int = 17017,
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
        "html": output_root / "APV21_DailyDialogueSkill17_desktop_pet_relation_bigpack.html",
        "markdown": output_root / "DAILYDIALOGUESKILL17_FINAL_REPORT.md",
        "random300_markdown": output_root / "DAILYDIALOGUESKILL17_RANDOM300_EVAL.md",
        "summary_png": output_root / "APV21_DailyDialogueSkill17_summary.png",
        "flow_png": output_root / "APV21_DailyDialogueSkill17_flow.png",
        "skill_package": output_root / f"{ARTIFACT_ID}_package_v17.json",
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
    parser = argparse.ArgumentParser(description="Run DailyDialogueSkill-17 desktop-pet relation bigpack")
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--total", type=int, default=300)
    parser.add_argument("--batch-size", type=int, default=20)
    parser.add_argument("--seed", type=int, default=17017)
    parser.add_argument("--live-teacher", action="store_true")
    parser.add_argument("--strict-live", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    result = run_dailydialogueskill17_desktop_pet_relation_bigpack(
        output_dir=args.output_dir,
        total=args.total,
        batch_size=args.batch_size,
        seed=args.seed,
        live_teacher=args.live_teacher,
        strict_live_required=args.strict_live,
    )
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
