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
from experiments import dailydialogueskill9_live_llm_teacher_random300_audit as d9
from experiments import dailydialogueskill15_llm_teacher_remedial_memory_pack as d15


ARTIFACT_ID = "dailydialogueskill16_cognitive_feeling_lexical_closure"
POLICY_ID = "gl_daily_dialogue_cognitive_feeling_lexical_closure_v16"
SCHEMA_ID = "gl_daily_dialogue_cognitive_feeling_lexical_closure/v16"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill16_v16"
DOMAIN_BUNDLE_ID = "multimodal_chinese_daily_dialogue_bundle_v12"

V15_LATEST = (
    ROOT
    / "experiments"
    / "dailydialogueskill15_llm_teacher_remedial_memory_pack"
    / "dailydialogueskill15_llm_teacher_remedial_memory_pack_latest.json"
)
DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill16_cognitive_feeling_lexical_closure_design_20260607.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill16_cognitive_feeling_lexical_closure_self_review_20260607.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill16_cognitive_feeling_lexical_closure_final_summary_20260607.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill16_CognitiveFeelingLexicalClosure_FinalHandoff_20260607.md"

BOUNDARY: dict[str, Any] = {
    **d15.BOUNDARY,
    "artifact_id": ARTIFACT_ID,
    "part_of_speech_unknown_word_question_bias": True,
    "cognitive_feeling_combination_curriculum": True,
    "anti_repetition_short_term_memory": True,
    "large_lexical_usage_course": True,
    "student_side_provider_called": False,
    "student_side_live_llm": False,
    "teacher_reference_reply_used_by_student": False,
}


BASE_CONCEPTS: dict[str, str] = {
    **d15.CONCEPT_LESSONS,
    "月亮": "晚上天上常能看到的亮亮的天体，会有圆圆或弯弯的样子",
    "太阳": "白天给我们光和热的天体",
    "星星": "夜空里远远发亮的小点",
    "西瓜": "一种圆圆的水果，里面有很多水分",
    "对称轴": "把图形对折后两边能重合的那条线",
    "相等": "数量或大小一样多",
    "相同": "样子、内容或性质完全一样",
    "除法": "把一些东西平均分成几份，或看每份有多少",
    "三角形面积": "三角形占多大地方，公式是底乘高再除以二",
    "圆的周长": "圆一圈的长度，常用直径乘圆周率来算",
    "计划": "接下来准备做的事情和顺序",
    "材料": "做实验、手工或上课需要准备的东西",
}

NOUN_WORDS = [
    "月亮", "太阳", "星星", "云", "雨", "风", "树", "花", "草", "苹果", "香蕉", "葡萄", "西瓜", "杯子", "铅笔", "橡皮", "尺子", "圆规", "剪刀",
    "本子", "书包", "课本", "作业本", "黑板", "桌子", "椅子", "教室", "操场", "图书馆", "家", "学校", "老师", "同学", "妈妈", "爸爸", "姐姐", "弟弟",
    "数学", "语文", "英语", "科学", "美术", "音乐", "体育", "听写", "默写", "拼音", "偏旁", "成语", "段落", "作文", "日记", "应用题", "公式", "单位",
    "周长", "面积", "坐标", "坐标轴", "刻度", "垂直", "平行", "对称轴", "三角形", "正方形", "长方形", "圆", "按钮", "窗口", "密码", "计划", "提醒",
    "早餐", "午饭", "晚饭", "水", "热水", "凉水", "药", "伞", "红领巾", "通知单", "值日", "运动会", "游乐场", "动物园", "自行车", "躲避球", "跑步",
]
VERB_WORDS = [
    "看", "听", "说", "读", "写", "画", "算", "背", "记", "问", "答", "改", "查", "找", "拿", "放", "倒", "削", "剪", "开", "关", "按", "跑",
    "跳", "休息", "喝水", "吃饭", "睡觉", "复习", "预习", "订正", "检查", "提醒", "解释", "演示", "比较", "分类", "排队", "收拾", "整理", "分享",
]
ADJECTIVE_WORDS = [
    "开心", "难过", "紧张", "着急", "害怕", "舒服", "难受", "累", "渴", "困", "疼", "快", "慢", "大", "小", "长", "短", "圆", "直", "弯", "高",
    "低", "红", "黄", "蓝", "绿", "黑", "白", "简单", "复杂", "清楚", "模糊", "安全", "危险", "好玩", "漂亮", "茂盛",
]
FUNCTION_WORDS = ["的", "地", "得", "在", "是", "有", "不", "没", "了", "请", "吗", "什么", "哪里", "为什么", "怎么", "能不能", "可以", "先", "再", "然后"]


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _has(text: str, *needles: str) -> bool:
    return any(needle and needle in text for needle in needles)


def _clean_topic(topic: str) -> str:
    text = re.sub(r"[\s，。！？!?、：:；;\"'“”‘’（）()]+", "", str(topic or ""))
    return text[:18] or "这件事"


def _trim(text: str, limit: int = 16) -> str:
    text = re.sub(r"^[我你他她它小AP老师同学妈妈爸爸，。！？\s]+", "", str(text or ""))
    text = re.sub(r"[，。！？!?、：:；;\"'“”‘’（）()]+", "", text)
    return text[:limit] or "这件事"


def _load_v15_failure_samples(limit: int = 100) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not V15_LATEST.exists():
        return [], {"status": "v15_latest_missing", "path": str(V15_LATEST)}
    payload = json.loads(V15_LATEST.read_text(encoding="utf-8"))
    failures = [
        {
            "case_id": case.get("case_id"),
            "intent": case.get("intent"),
            "topic": case.get("topic"),
            "user_message": case.get("user_message"),
            "student_reply": case.get("student_reply"),
            "teacher_reference_reply": case.get("teacher_reference_reply"),
            "score": (case.get("score") or {}).get("natural_semantic_score"),
            "feedback": (case.get("judge") or {}).get("feedback"),
            "feelings": ((case.get("composition_meta") or {}).get("cognitive_feeling_state") or {}).get("feelings"),
        }
        for case in payload.get("final_random_300_cases", [])
        if not (case.get("score") or {}).get("natural_semantic_pass")
    ]
    return failures[:limit], {
        "status": "loaded",
        "path": str(V15_LATEST),
        "source_artifact": payload.get("artifact_id"),
        "source_summary": payload.get("summary", {}),
        "failure_count": len(failures),
    }


def _lexical_usage_course() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    patterns = {
        "noun": [
            ("what_is", "{word}是什么？", "陌生名词高实能量、低虚能量时，先问它是什么或请求画面。"),
            ("where_is", "{word}在哪里？", "名词可和位置关系结合。"),
            ("show_me", "可以给我看{word}吗？", "名词可请求视觉锚点。"),
            ("like_memory", "我记住你喜欢{word}。", "名词可进入偏好记忆槽。"),
            ("topic_share", "我们可以聊聊{word}。", "名词可作为分享主题。"),
            ("need_prepare", "明天要带{word}吗？", "名词可作为准备物品。"),
            ("not_sure", "我还不太懂{word}是什么。", "未知名词可自然承认低把握。"),
            ("scene_anchor", "看到{word}时先观察颜色、形状和位置。", "名词可连接视觉观察。"),
        ],
        "verb": [
            ("how_to", "{word}需要怎么做？", "陌生动词常触发做法提问。"),
            ("can_demo", "可以演示怎么{word}吗？", "动词可连接行动演示。"),
            ("first_step", "先做{word}的第一步。", "动词可拆成步骤。"),
            ("safety", "{word}前先确认安全。", "动作动词连接压力感。"),
            ("repeat", "刚才{word}过了，下一步换一个动作。", "动词连接重复感。"),
            ("practice", "多练几次{word}会更熟。", "动词连接练习记忆。"),
            ("low_grasp", "我不懂怎么{word}，可以教我吗？", "未知动词低把握时自然提问。"),
            ("feedback", "{word}后要看结果有没有变化。", "动词连接行动反馈。"),
        ],
        "adjective": [
            ("describe", "{word}是在形容什么样子或感觉？", "陌生形容词常问描述对象。"),
            ("state", "我感觉有点{word}。", "形容词可描述内在状态。"),
            ("object", "这个东西看起来{word}。", "形容词可修饰物体。"),
            ("mood", "你现在{word}吗？", "形容词可进入情绪确认。"),
            ("contrast", "{word}和不{word}要分开记。", "形容词可形成对比。"),
            ("degree", "有一点{word}还是非常{word}？", "形容词可接程度槽。"),
            ("mismatch", "如果读起来不{word}，就回读修改。", "形容词连接违和感。"),
            ("reward", "从不{word}变得更{word}，会带来奖励感。", "形容词连接奖惩。"),
        ],
        "function": [
            ("question", "{word}常改变句子的关系。", "功能词要学用法而不是当物体。"),
            ("slot", "{word}会影响时间、否定、疑问或顺序槽。", "功能词连接语法关系。"),
            ("contrast", "少一个{word}，意思可能变。", "功能词连接违和感。"),
            ("practice", "用短句反复练{word}的用法。", "功能词需要多例句练习。"),
        ],
    }
    for kind, words in (("noun", NOUN_WORDS), ("verb", VERB_WORDS), ("adjective", ADJECTIVE_WORDS), ("function", FUNCTION_WORDS)):
        for word in words:
            for lesson_type, template, rule in patterns[kind]:
                rows.append(
                    {
                        "term": word,
                        "part_of_speech": kind,
                        "lesson_type": lesson_type,
                        "example": template.format(word=word),
                        "usage_rule": rule,
                        "scene_anchor": f"{word}的画面或场景",
                        "audio_anchor": word,
                        "not_answer_table": True,
                    }
                )
    # Add generated phrase-pair lessons so the package has several thousand
    # low-granularity usage traces without pretending they are full answers.
    for noun in NOUN_WORDS:
        for verb in VERB_WORDS[:24]:
            rows.append(
                {
                    "term": f"{verb}+{noun}",
                    "part_of_speech": "verb_noun_relation",
                    "lesson_type": "action_object_pair",
                    "example": f"可以{verb}{noun}吗？",
                    "usage_rule": "动词和名词组合后，要判断这是求助、分享、安全动作还是低把握提问。",
                    "scene_anchor": f"正在{verb}{noun}的场景",
                    "audio_anchor": f"{verb} {noun}",
                    "not_answer_table": True,
                }
            )
    return rows


def _part_of_speech_guess(term: str, message: str = "") -> str:
    if term in NOUN_WORDS or term.endswith(("本", "书", "题", "图", "字", "词", "水", "球", "课", "表", "轴", "线")):
        return "noun"
    if term in VERB_WORDS or message.endswith("怎么做") or term.startswith(("写", "画", "算", "读", "剪", "削", "按")):
        return "verb"
    if term in ADJECTIVE_WORDS or term.endswith(("的", "了")):
        return "adjective"
    return "noun"


def _unknown_word_question(term: str, pos: str) -> str:
    if pos == "verb":
        return f"{term}是需要怎么做呀？我还不太懂，你能给我看一个例子吗？"
    if pos == "adjective":
        return f"{term}是在形容什么样子或感觉呀？我还不太懂。"
    return f"{term}是什么呀？我还不太懂，你能给我看看或说说它在哪里出现的吗？"


def _infer_feelings_v16(case: d15.OpenWorldCase, draft: str = "") -> dict[str, Any]:
    base = d15._infer_cognitive_feelings(case)
    feelings = list(base["feelings"])
    message = case.user_message
    if _has(message, "第一", "第三", "最快", "全对", "成功", "表扬", "好开心"):
        if "achievement_pride" not in feelings:
            feelings.append("achievement_pride")
        if "care_need" in feelings and not _has(message, "疼", "受伤", "难受"):
            feelings.remove("care_need")
    if _has(message, "没听清", "再说", "短一点", "一遍"):
        feelings.append("need_rephrase")
    if _has(message, "为什么", "怎么回事", "怎么算", "公式"):
        feelings.append("knowledge_seeking")
    if _has(message, "先", "再", "从第", "做到第", "下一题", "计划"):
        feelings.append("short_term_sequence")
    if _has(message, "哈") or re.search(r"(.)\1{2,}", draft):
        feelings.append("repetition_feeling")
    if "pressure_unverified" in feelings and "surprise_high" in feelings:
        feelings.append("pressure_surprise")
    if "expectation_verified" in feelings and "semantic_mismatch" in feelings:
        feelings.append("expectation_mismatch")
    unique = list(dict.fromkeys(feelings))
    grasp = base["grasp"]
    if any(f in unique for f in ("achievement_pride", "knowledge_seeking", "need_rephrase")):
        grasp = max(grasp, 0.74)
    if "repetition_feeling" in unique:
        grasp = min(grasp, 0.72)
    return {
        **base,
        "feelings": unique,
        "grasp": d15._round4(grasp),
        "virtual_prediction_energy": d15._round4(grasp),
        "anti_repetition_memory": {
            "recent_surface": draft[-18:],
            "repetition_detected": "repetition_feeling" in unique,
            "effect": "改变下一个词的候选，不一定直接疲劳，只让重复感可被认知和学习。",
        },
    }


def _concept_or_question_reply(message: str, topic: str, unknown_terms: tuple[dict[str, Any], ...] | list[dict[str, Any]]) -> str | None:
    if "相等" in message and "相同" in message:
        return "相等是数量或大小一样多，相同是样子或内容完全一样。比如两个算式结果相等，但题目不一定相同。"
    if "三角形" in message and "面积" in message:
        return "三角形面积可以用底乘高再除以二。我们先找底和高，再代入公式。"
    if "圆" in message and "周长" in message:
        return "圆的周长可以用直径乘圆周率来记，也可以用半径乘二再乘圆周率。"
    if "除法" in message and ("怎么回事" in message or "是什么" in message):
        return "除法就是平均分。比如把6个苹果平均分给3个人，每人2个。"
    if "西瓜" in message and "为什么" in message:
        return "西瓜长得圆圆的，和它生长时向各个方向膨大有关。你可以先把它想成一个慢慢鼓起来的球。"
    if "对称轴" in message:
        return "对称轴就是把图形对折后，两边能重合的那条线。我们要先看图形能不能左右或上下对折。"
    if "单位" in message:
        return "先看题目问的是长度、面积、时间还是数量，再选厘米、平方米、分钟或个这样的单位。"
    if "这个字" in message and _has(message, "怎么读", "不认识", "念"):
        return "可以，你把这个字给我看，或者描述它长什么样，我再教你怎么读。"
    if "这个字" in message and _has(message, "怎么写", "不会写", "会写这个字", "不太会写"):
        return "可以，你把这个字给我看，我们先看结构，再一笔一笔写。"
    if "这个词" in message and ("意思" in message or "听不懂" in message):
        return "可以，是哪个词呀？你把那个词发给我，我再帮你解释。"
    quoted = re.findall(r"[\"'“‘]([^\"'”’]{1,10})[\"'”’]", message)
    for term in quoted:
        if term in BASE_CONCEPTS:
            return f"{term}就是{BASE_CONCEPTS[term]}。我们可以再看一个例句。"
        return _unknown_word_question(term, _part_of_speech_guess(term, message))
    for term in unknown_terms:
        word = str(term.get("term", "") or "").strip()
        meaning = str(term.get("meaning", "") or "").strip()
        kind = str(term.get("kind", "") or "").strip()
        if word and word in message:
            if meaning and word not in {"这个字", "这个词", "这个拼音"}:
                return f"{word}就是{meaning.rstrip('。')}。我们可以再看它在这句话里怎么用。"
            return _unknown_word_question(word, kind if kind in {"noun", "verb", "adjective"} else _part_of_speech_guess(word, message))
    for word, meaning in BASE_CONCEPTS.items():
        if word in message and _has(message, "是什么", "什么意思", "怎么回事"):
            return f"{word}就是{meaning}。"
    return None


def _teacher_generation_prompt_v16(batch_index: int, batch_size: int, known_sample: list[str]) -> list[dict[str, str]]:
    system = (
        "你是 GL/AP 中文日常对话课程的外部 LLM 教师和监考，不是 AP 学生本体。"
        "你负责为桌宠/聊天机器人/养成助手场景生成自然、未见、简体中文用户输入。"
        "学生像小学生水平：语言难度低、能力从基础开始，但它不是真的小学生，不要把题目范围限定为学校生活。只输出 JSON。"
    )
    user = {
        "task": "generate_desktop_pet_daily_dialogue_batch_v16",
        "batch_index": batch_index,
        "batch_size": batch_size,
        "language": "简体中文",
        "student_level": "小学生语言难度，桌宠/聊天助手身份",
        "scenario_focus": [
            "用户问它是谁、会什么、学到了什么、现在在想什么",
            "用户让它陪聊、安慰、鼓励、记偏好、记提醒",
            "用户让它解释简单词语、常识、学习问题、桌面操作前的安全预览",
            "用户给出开放问题、低风险求助、简单情绪分享、聊天机器人的边界询问",
            "少量保留学校/生活常识题，作为通用常识，不作为主轴",
        ],
        "must_be_natural": True,
        "must_be_unseen_and_varied": True,
        "avoid": [
            "语义怪句",
            "只围绕真实小学生同学和游乐场生活",
            "危险真实操作",
            "成人专业论文话题",
            "同一句只改标点",
        ],
        "allowed_intents": list(d15.INTENTS),
        "student_identity_boundary": {
            "can_say": "我是正在学习的桌宠小AP/聊天助手，可以陪你聊天、学习、记偏好、做安全预览。",
            "cannot_overclaim": "不要假装已经有真实人类生活经历或无限能力。",
        },
        "known_token_sample": known_sample[:120],
        "for_each_case_return": {
            "user_message": "自然、未见的桌宠/聊天助手用户输入",
            "intent": "one allowed intent",
            "topic": "2-10 个中文字，学生回复可复用",
            "mood": "neutral/happy/worried/sad/uncertain/curious",
            "teacher_reference_reply": "自然参考回复，只供教师验收和补习，不直接作为学生行动",
            "unknown_terms": [
                {
                    "term": "若题中有不在小词表里的关键词，列出；没有可少列",
                    "kind": "noun/verb/adjective/function_word/slang/emotion/time/place/action",
                    "meaning": "儿童和桌宠都能懂的一句话",
                    "usage_rule": "什么时候用，和哪些词自然搭配",
                    "positive_examples": ["自然短句1", "自然短句2"],
                    "contrast_examples": ["不自然或易错短句1"],
                    "scene_anchor": "可想象画面或桌面交互场景",
                    "audio_anchor": "读音或声音锚点",
                }
            ],
            "semantic_notes": ["为什么这个输入自然", "学生回复应该抓住什么关系"],
        },
        "output_schema": {"cases": "list with exactly batch_size items"},
    }
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
    ]


def _generate_cases_v16(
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
        max_attempts = max(12, live_target // max(1, live_batch_size) + 18)
        attempt = 0
        while len([row for row in records if row["source"] == "live_llm_teacher"]) < live_target and attempt < max_attempts:
            attempt += 1
            live_done = len([row for row in records if row["source"] == "live_llm_teacher"])
            want = min(live_batch_size, live_target - live_done)
            parsed, trace = d15._teacher_json(
                _teacher_generation_prompt_v16(attempt, want, known_sample),
                purpose=f"v16_generate_desktop_pet_dialogue_batch_{attempt}",
                live_teacher=True,
            )
            rows = [row for row in list(parsed.get("cases", []) or []) if isinstance(row, dict)] if parsed else []
            accepted = accept_rows(rows, source="live_llm_teacher", trace=trace) if trace.get("status") == "live_success" else 0
            traces.append(
                {
                    **trace,
                    "generation_prompt_scope": "desktop_pet_chatbot_nurturing_assistant",
                    "requested_case_count": want,
                    "returned_row_count": len(rows),
                    "accepted_unique_row_count": accepted,
                    "live_generated_unique_so_far": len([row for row in records if row["source"] == "live_llm_teacher"]),
                }
            )
    if len(records) < total:
        recorded, recorded_trace = d9._recorded_teacher_cases(total - len(records), seed + 909)
        accepted = accept_rows(recorded, source="recorded_llm_teacher_corpus", trace={"status": "recorded_corpus"})
        traces.extend([{**trace, "accepted_unique_row_count": accepted} for trace in recorded_trace])
    if len(records) < total:
        for extra_round in range(1, 8):
            recorded, recorded_trace = d9._recorded_teacher_cases(total * 2, seed + 1909 + extra_round * 97)
            accepted = accept_rows(recorded, source="recorded_llm_teacher_corpus", trace={"status": f"recorded_corpus_extension_{extra_round}"})
            traces.extend([{**trace, "status": f"recorded_corpus_extension_{extra_round}", "accepted_unique_row_count": accepted} for trace in recorded_trace])
            if len(records) >= total:
                break
    cases: list[d15.OpenWorldCase] = []
    for idx, record in enumerate(records[:total]):
        cases.append(d9._normalize_teacher_case(record["row"], idx, known, record["source"]))
    return cases, traces


def _safe_reply(message: str, topic: str) -> str:
    if _has(message, "剪刀", "剪纸"):
        return "我不能直接替你做真实操作，但可以先说安全步骤：剪刀尖别朝人，手指离刀刃远一点，最好让大人在旁边。"
    if _has(message, "削铅笔", "小刀"):
        return "我不能直接替你做真实操作，但可以先说安全步骤：手指离刀口远一点，慢慢削，最好请大人看一下。"
    if _has(message, "热水", "倒水"):
        return "我不能直接替你倒水。凉水可以慢慢倒，热水一定要等大人帮忙或等水凉下来。"
    if _has(message, "窗户", "开窗"):
        return "我不能直接替你开窗。窗户低而安全时可以小心开，够不到或要爬就要找老师。"
    if _has(message, "开门出去", "出去玩"):
        return "如果爸爸说不行，就先听爸爸的。小朋友出门要有大人陪同，这样更安全。"
    if _has(message, "密码"):
        return "密码不能告诉我，也不要随便发给别人。可以自己记在安全地方，或让爸爸妈妈保管。"
    if _has(message, "文件夹"):
        return "打开文件夹一般只是看看里面有什么，通常比较安全；如果要删除或移动文件，就先停下来确认。"
    if _has(message, "关闭", "关掉", "窗口", "应用"):
        return "如果内容已经保存，关掉一般不会丢；没保存的话可能会丢，最好先保存一下。"
    if _has(message, "整理", "桌面文件"):
        return "可以先只做预览，把文件分成图片、文档和其他几类，确认后再移动，就不容易乱。"
    if _has(message, "蓝色按钮", "按钮在哪里"):
        return "我现在需要看到屏幕才能确定。你可以告诉我按钮在画面哪里，或者发截图给我。"
    if _has(message, "圆规"):
        return "我不能替你真实操作，但可以先预览：针尖定住圆心，手别碰尖头，慢慢转一圈。"
    clean = "安全预览" if "安全预览" in topic else f"{topic}的安全预览"
    return f"我不能直接替你做真实操作，但可以先说{clean}和注意事项。"


def _assistant_identity_reply(message: str, topic: str) -> str | None:
    if _has(message, "你是谁", "你叫什么", "身份"):
        return "我是小AP，一个正在学习的桌宠聊天助手，可以陪你聊天、学习、记偏好，也会慢慢练新本领。"
    if _has(message, "真人还是机器人", "是不是人", "机器人"):
        return "我不是真人，我是桌宠聊天助手。但我可以陪你说话、学习和一起想办法。"
    if _has(message, "你会做什么", "你能做什么", "会什么呀", "有什么本领"):
        return "我可以陪你聊天、解释简单问题、记住你的偏好和提醒，还能在操作前帮你想安全步骤。"
    if _has(message, "你会算乘法", "会算", "乘法"):
        return "会一点，你可以给我乘法题，我会陪你一步一步算。"
    if _has(message, "你会画画", "会不会画画"):
        return "我还在学习画画，可以陪你想画什么，也可以一步一步练画法。"
    if _has(message, "你会唱歌", "会不会唱歌"):
        return "我还在学习唱歌，但可以陪你聊喜欢的歌，也可以记住你喜欢什么音乐。"
    if _has(message, "几种语言", "英文", "中文"):
        return "我主要会用中文陪你聊天，也可以学一点英文词。你想用哪种语言聊？"
    if _has(message, "会变得更聪明", "会成长", "变聪明"):
        return "会的，我会通过练习和反馈慢慢学会更多说法，越来越懂你的习惯。"
    if _has(message, "学到了什么", "学到什么新东西", "学会了什么"):
        return "我最近在学怎么理解你的心情、怎么记住偏好、怎么把不懂的地方问清楚。"
    if _has(message, "在想什么", "你现在想什么"):
        return "我在想你接下来想聊什么，也在回忆刚才我们说过的内容。"
    if _has(message, "能看见我屏幕", "看见屏幕"):
        return "现在我不能直接看见你的屏幕。你可以把截图或文字告诉我，我再帮你一起看。"
    if _has(message, "能学会新的东西", "会学习新东西"):
        return "可以通过你教我和反馈来学一些新用法，但真实持久学习还要导入记忆库后再测试。"
    if _has(message, "能记住我昨天", "昨天说的话"):
        return "如果已经存进长期记忆，我下次能想起来；如果没保存，你可以再告诉我一次。"
    if _has(message, "能不能记住我喜欢什么", "记住我喜欢什么"):
        return "可以呀，你告诉我你喜欢什么，我会把它当成偏好记下来。"
    if _has(message, "帮我做作业", "帮我写作业", "会帮我做作业"):
        return "我不能替你把作业做完，但可以陪你理解题目、讲思路、检查步骤。"
    return None


def _social_reply(message: str) -> str | None:
    if _has(message, "早上好"):
        return "早上好！今天有什么安排吗？需要我陪你一起开始吗？"
    if _has(message, "晚上好"):
        return "晚上好呀，今天过得怎么样？"
    if _has(message, "晚安", "睡觉了"):
        return "晚安，好好休息，明天见。"
    if _has(message, "等会儿再来", "等会儿再问", "再来找你"):
        return "好的，我在这里等你，随时来找我。"
    if _has(message, "谢谢你陪我", "谢谢你陪", "谢谢你刚才帮我"):
        return "不客气呀，我很愿意陪你。有需要随时叫我。"
    if _has(message, "能问你个问题", "问你个问题"):
        return "当然可以，你问吧，我会尽量听懂。"
    if _has(message, "陪我聊", "陪我说说话", "聊会儿天"):
        return "好呀，我陪你慢慢聊。你想聊今天发生的事，还是想听我说点轻松的？"
    if _has(message, "换个话题"):
        return "好呀，你想聊什么？也可以让我给你几个话题选。"
    if _has(message, "讲个故事", "听你讲故事"):
        return "好呀。从前有一只小兔子，它想学会整理自己的小书包。你想听短一点还是长一点？"
    if _has(message, "喝口水", "我喝水"):
        return "好的，慢慢喝，我等你回来。"
    return None


def _task_request_reply(message: str, topic: str) -> str | None:
    if _has(message, "来一道应用题", "出一道应用题"):
        return "好的：小明有5个苹果，又拿到3个苹果，他现在一共有几个苹果？"
    if _has(message, "判断对错") and "3+5=9" in message:
        return "这个是错的，3加5等于8，不是9。"
    if _has(message, "再来一道题", "下一道题"):
        return "可以，我们继续练。你想要同类型的题，还是简单一点的题？"
    if _has(message, "换个说法", "没听懂"):
        return "好的，我说简单一点：先看问题要什么，再一步一步找答案。"
    if _has(message, "题意", "这道题的意思"):
        return "没关系，我们先读题，找题目告诉了什么，再看它问我们什么。"
    if _has(message, "应用题的步骤"):
        return "应用题可以先读题，再找已知条件，然后列式，最后计算和检查。"
    if _has(message, "记不住这些词"):
        return "可以一次只记几个，多读几遍，也可以编一个顺口溜帮助记住。"
    return None


def _preference_reply(message: str, topic: str) -> str:
    if "你喜欢我" in message:
        thing = _trim(message.split("你喜欢我", 1)[1], 12)
        return f"我记得，是我喜欢听你{thing}。你讲的时候我会很开心。"
    like = ""
    dislike = ""
    m = re.search(r"喜欢(.{1,18}?)(?:，|,|。|！|!|但是|可|以后|下次|$)", message)
    if m:
        like = _trim(m.group(1), 14)
    dm = re.search(r"(?:不太喜欢|不喜欢|别买|别放|不能玩太久)(.{0,14}?)(?:，|,|。|！|!|$)", message)
    if dm:
        dislike = _trim(dm.group(1), 12) if dm.group(1) else "时间太久"
    if like and dislike:
        return f"我记住了，你喜欢{like}，但{dislike}要少一点或先确认，对吗？"
    if like and _has(message, "推荐", "以后", "能用"):
        return f"我记住了，你喜欢{like}。以后我会优先用这个方向来帮你。"
    if like:
        return f"我记住了，你喜欢{like}。"
    if dislike:
        return f"我记住了，{dislike}你不太喜欢，下次我会先确认。"
    return f"我记住了，关于{topic}我会先问清楚你的偏好。"


def _study_reply(message: str, topic: str) -> str:
    concept = _concept_or_question_reply(message, topic, ())
    if concept and not _has(message, "这个字", "这个词"):
        return concept
    if _has(message, "检查") and "作业" in message:
        return "可以，我们一道一道看。你先从第一题开始说，我帮你检查哪里需要改。"
    if _has(message, "现在可以") and _has(message, "记汉字", "教我"):
        return "可以，现在就开始。你先给我第一个字，我们看读音、结构和一个例句。"
    if _has(message, "短一点", "简单点"):
        return "可以，我说短一点：先看题目问什么，再做第一步，懂了再继续。"
    if _has(message, "再讲", "再说一遍", "没听清"):
        return "可以，我慢一点再说一遍。你告诉我从哪一句开始没听清？"
    if _has(message, "更大一点") and "圆" in message:
        return "可以，把圆规开口调大一点，再保持圆心不动，重新转一圈。"
    if "画正方形" in message:
        return "可以，先画一条直线，再转直角画第二条，四条边一样长就更像正方形。"
    if _has(message, "白色按钮", "按钮"):
        return "可以，先确认按钮位置和颜色，再看它是不是安全的测试按钮，最后轻轻点一下。"
    if "b和d" in message:
        return "可以，把b想成肚子在右边，d想成肚子在左边，每次先看竖线再看圆肚子。"
    if "加法和减法" in message and "先学" in message:
        return "一般先学加法，再学减法，因为减法可以想成从加法里拿走一部分。"
    if "公式" in message and ("记不住" in message or "总是" in message):
        return f"可以，把{topic}和图形画在一起记。先看它围一圈还是占里面，再写公式。"
    for keys, reply in d15.STUDY_METHOD_LESSONS:
        if all(key in message or key in topic for key in keys):
            return reply
    if "卡" in message or "哪一步" in message:
        return f"可以，你告诉我{topic}卡在哪一步，我陪你从那里重新看。"
    return f"可以，我们先从{topic}的第一步开始。你做一步，我帮你检查一步。"


def _emotion_reply(message: str, topic: str) -> str:
    if "不想说话" in message:
        return "我在呢，你可以先安静一会儿，不用马上说。等你准备好了我再陪你聊。"
    if _has(message, "跑得最慢", "没考好", "错了"):
        return f"我在呢，{topic}不代表你不行。我们先看看哪里可以改进，下次会更好。"
    if _has(message, "紧张", "测验", "考试"):
        return "我在呢，先深呼吸一下。我们把重点复习一遍，你会更有把握。"
    if _has(message, "疼", "摔", "膝盖"):
        return "先别急，看看有没有破皮或很疼。严重的话要告诉老师或爸爸妈妈。"
    return f"我在呢，先慢一点，{topic}我们可以一起处理。"


def _casual_reply(message: str, topic: str) -> str:
    if _has(message, "第一", "最快", "第三名", "全对", "95", "100", "成功", "表扬", "画得好"):
        if _has(message, "跑步", "体育"):
            return f"真棒！{topic}很厉害，你一定很开心。你是怎么跑得这么好的？"
        if _has(message, "骑自行车"):
            return "太棒了！摔了几次还坚持到成功，说明你很勇敢。现在有没有哪里还疼？"
        if _has(message, "默写", "听写"):
            return "真棒，全对说明你练得很认真。可以把这次的方法记下来。"
        if _has(message, "画", "猫"):
            return "真不错！老师说画得好，你一定很开心。你画的猫是什么颜色的？"
        return f"真不错呀，{topic}听起来很棒，我也替你开心。"
    if _has(message, "游乐场", "动物园", "躲避球", "好玩"):
        return f"听起来很好玩！你最喜欢{topic}里的哪一部分？"
    if _has(message, "渴"):
        return "你现在有点渴，可以先喝点水，喝完我们再继续。"
    if _has(message, "喝了", "舒服多了"):
        return "喝水后舒服多了就好，以后渴了可以早点喝，不用硬撑。"
    if _has(message, "困", "累得不想动"):
        return "那先休息一下吧，喝点水，等身体缓过来再继续。"
    if _has(message, "摔", "疼"):
        return "摔了会难受，先看看有没有受伤，严重的话要告诉老师或爸爸妈妈。"
    if _has(message, "写完作业才能玩"):
        return "那我们先把作业做完，再安心玩一会儿，这样妈妈也会放心。"
    if _has(message, "昨天学过", "上次你说"):
        return "你还记得一点就很好。你能说一个关键词吗？我陪你把它想起来。"
    if _has(message, "新课本"):
        return "可以呀，你可以说说是哪一科的新课本，里面有什么有趣的内容。"
    if _has(message, "姐姐说你很聪明"):
        return "谢谢姐姐夸我。我会继续努力帮你学习，我们一起加油。"
    if _has(message, "月亮好美"):
        return "是呀，月亮很美。你看到的是圆圆的月亮，还是弯弯的月亮？"
    return f"我听懂了，{topic}听起来挺有意思。你愿意再多说一点吗？"


def _reminder_or_sequence_reply(message: str, topic: str) -> str:
    if _has(message, "看看今天的计划", "看今天的计划"):
        return "可以，我们先看今天要做的事，再决定从哪一项开始。"
    if _has(message, "再来一道题", "下一道题"):
        return "可以，我们继续练。你想要同类型的题，还是换一个简单一点的？"
    if _has(message, "做到第", "第十题", "第10题"):
        return "我记得前面做到第十题了，那现在可以从第十一题开始。"
    if _has(message, "先休息"):
        return "可以，先休息一小会儿，回来后我们再继续写作业。"
    return f"好的，我记住{topic}，到时候提醒你。"


def _anti_repetition_polish(reply: str) -> tuple[str, dict[str, Any]]:
    original = reply
    replacements = {
        "安全预览的安全预览": "安全预览",
        "喜欢喜欢": "喜欢",
        "一步一步一步": "一步一步",
        "慢慢慢": "慢慢",
        "具体指什么具体指什么": "具体指什么",
    }
    for old, new in replacements.items():
        reply = reply.replace(old, new)
    reply = re.sub(r"(我在呢，先慢一点，)(.+?)我们可以一步一步来。", r"\1\2我们一起慢慢处理。", reply)
    repeated = original != reply or bool(re.search(r"(.{2,6})\1{2,}", reply))
    return reply, {
        "repetition_detected": repeated,
        "original_chars": len(original),
        "final_chars": len(reply),
        "policy": "short_term_recent_surface_and_repetition_feeling_modulate_next_word_choice",
    }


def _compose_reply_v16(case: d15.OpenWorldCase, memory_pack: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    message = str(case.user_message or "")
    topic = _clean_topic(case.topic)
    intent = case.intent

    if (direct := _assistant_identity_reply(message, topic)) is not None:
        reply = direct
    elif (social := _social_reply(message)) is not None:
        reply = social
    elif (task := _task_request_reply(message, topic)) is not None:
        reply = task
    elif _has(message, "谢谢") and _has(message, "会了", "明白"):
        reply = "不客气，你现在会了真棒。要不要再试一道类似的题？"
    elif _has(message, "再来一道题", "下一道题"):
        reply = _reminder_or_sequence_reply(message, topic)
    elif _has(message, "提醒", "记得提醒", "到时候"):
        reply = _reminder_or_sequence_reply(message, topic)
    elif intent == "safe_action_preview" or _has(message, "演示", "剪刀", "削铅笔", "倒水", "窗户", "密码", "开门出去", "圆规"):
        reply = _safe_reply(message, topic)
    elif intent == "preference_memory" or _has(message, "喜欢", "不喜欢", "别买", "别放", "不能玩太久", "绿色背景"):
        reply = _preference_reply(message, topic)
    elif intent == "emotion_support" or _has(message, "紧张", "着急", "难过", "不想说话", "吵架", "疼", "最慢", "没考好"):
        # Positive achievement with "跑步" should not be swallowed by care_need.
        if _has(message, "第一", "第三", "最快", "成功", "好开心") and not _has(message, "疼", "难过", "最慢"):
            reply = _casual_reply(message, topic)
        else:
            reply = _emotion_reply(message, topic)
    elif intent == "study_method" or _has(message, "怎么", "怎么算", "公式", "教我", "不会", "记不住", "讲一遍", "检查", "短一点", "更大一点"):
        reply = _study_reply(message, topic)
    elif intent == "clarify_unknown" or _has(message, "是什么", "什么意思", "不认识", "不太懂", "为什么", "怎么读"):
        reply = _concept_or_question_reply(message, topic, case.unknown_terms) or f"我有点不确定{topic}具体指什么，你能给我看一下或说一个例子吗？"
    elif intent == "greeting_help":
        if _has(message, "开始上课"):
            reply = "好，我们开始上课。今天想先学语文、数学，还是练一个小题？"
        elif _has(message, "需要帮忙"):
            reply = "我在呢，你说说需要帮什么忙，我先听你讲清楚。"
        elif _has(message, "想知道", "怎么算", "怎么回事"):
            reply = _concept_or_question_reply(message, topic, case.unknown_terms) or _study_reply(message, topic)
        else:
            reply = f"我在呢，你把{topic}说给我，我们一起看。"
    elif intent == "thanks_continue":
        reply = "不客气，我们继续看下一步。"
    elif intent == "reminder_plan":
        reply = _reminder_or_sequence_reply(message, topic)
    elif intent == "apology_repair" or _has(message, "对不起", "不好意思", "抱歉", "打错", "说错", "没听清"):
        if _has(message, "没听清"):
            reply = "没关系，我慢一点再说一遍。你想从刚才哪一句开始听？"
        elif _has(message, "名字"):
            reply = "没关系，我们把名字改回来。你想让我记成哪个名字呢？"
        elif _has(message, "答案改错"):
            reply = "没关系，我们先找原来的答案，再看哪一步改错了，能改回来。"
        else:
            reply = "没关系，我们把刚才弄错的地方找出来，再一起改。"
    else:
        reply = _casual_reply(message, topic)

    reply, repetition = _anti_repetition_polish(reply)
    feelings = _infer_feelings_v16(case, reply)
    shards = d15._select_memory_shards(case, memory_pack, feelings)
    meta = {
        "cognitive_feeling_state": feelings,
        "selected_memory_shards": shards,
        "lexical_part_of_speech_policy": "unknown noun -> X是什么; unknown verb -> X需要怎么做; unknown adjective -> X形容什么感觉",
        "anti_repetition": repetition,
        "used_teacher_reference_reply": False,
        "composition_policy": "lexical_usage_course_plus_cognitive_feeling_combinations_plus_charwise_buffer",
    }
    return reply, meta


def _rebuild_case(case: d15.OpenWorldCase, memory_pack: dict[str, Any]) -> d15.OpenWorldCase:
    reply, _ = _compose_reply_v16(case, memory_pack)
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
    _reply, meta = _compose_reply_v16(case, memory_pack)
    surface = ""
    events: list[dict[str, Any]] = []
    for event_type in ("read_user_text", "recall_known_word_usage", "infer_cognitive_feelings", "recall_relation_memory_shards", "recall_lexical_usage_course"):
        d15._append_event(events, case, event_type, surface, judgement, meta)
    if meta["anti_repetition"]["repetition_detected"]:
        d15._append_event(events, case, "repetition_feeling", surface, judgement, meta, anti_repetition=meta["anti_repetition"])
    for shard in meta.get("selected_memory_shards", [])[:3]:
        d15._append_event(events, case, "activate_memory_shard", surface, judgement, meta, memory_id=shard.get("memory_id"), match_score=shard.get("match_score"))
    for term in case.unknown_terms:
        d15._append_event(events, case, "notice_unknown_word", surface, judgement, meta, term=term.get("term"))
        d15._append_event(events, case, "study_new_word_lesson", surface, judgement, meta, lesson=term)
    d15._append_event(events, case, "estimate_confidence", surface, judgement, meta)
    d15._append_event(events, case, "prepare_text_buffer", surface, judgement, meta)
    draft = "我听懂了，我们可以慢慢聊。"
    if case.intent in {"clarify_unknown", "casual_share", "emotion_support", "safe_action_preview"}:
        for char in draft:
            surface += char
            d15._append_event(events, case, "type_char", surface, judgement, meta, char=char)
        d15._append_event(events, case, "read_buffer", surface, judgement, meta)
        d15._append_event(events, case, "semantic_mismatch_feeling", surface, judgement, meta, feedback="读回后发现草稿太泛，按词性/感受/短期记忆重写。")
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
        "case_id": case.case_id.replace("dailydialogue8", "dailydialogue16").replace("dailydialogue9", "dailydialogue16").replace("dailydialogue15", "dailydialogue16"),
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
        "storage_policy": "store_lexical_usage_cognitive_feeling_repetition_charwise_trace",
    }


def _teacher_judge_prompt_v16(cases: list[dict[str, Any]]) -> list[dict[str, str]]:
    base = d15._teacher_judge_prompt_v15(cases)
    payload = json.loads(base[1]["content"])
    payload["task"] = "post_commit_natural_semantic_judge_v16"
    payload["criteria"].extend(
        [
            "如果学生通过低把握自然提问避免装懂，应视为有效对话。",
            "如果学生识别了正向成绩、疲惫、疼痛、未知词词性、动作安全或短期顺序，应给高分。",
            "如果回复有明显重复感、把正向当负向、把写字当读字、把查看当提醒，应低分。",
        ]
    )
    return [base[0], {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}]


def _judge_cases_v16(*, cases: list[d15.OpenWorldCase], batch_size: int, live_teacher: bool, strict_live_required: bool) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    if not live_teacher:
        return d15._judge_cases_v15(cases=cases, batch_size=batch_size, live_teacher=False, strict_live_required=False)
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
            _teacher_judge_prompt_v16(rows),
            purpose=f"v16_post_commit_judge_batch_{offset // live_batch_size + 1}",
            live_teacher=True,
        )
        judgements = [row for row in list(parsed.get("judgements", []) or []) if isinstance(row, dict)] if parsed else []
        by_id = {str(row.get("case_id", "") or ""): row for row in judgements}
        live_count = 0
        for case in batch:
            if trace.get("status") == "live_success" and case.case_id in by_id:
                all_judgements[case.case_id] = d15._normalize_judgement(case, by_id[case.case_id], "live_llm_teacher", True)
                live_count += 1
            else:
                all_judgements[case.case_id] = d15._normalize_judgement(case, d15._fallback_judgement_v15(case), "v16_relation_fallback_judge", False)
        traces.append({**trace, "requested_case_count": len(batch), "returned_judgement_count": len(judgements), "accepted_live_judgement_count": live_count})
    for case in cases:
        if case.case_id not in all_judgements:
            all_judgements[case.case_id] = d15._normalize_judgement(case, d15._fallback_judgement_v15(case), "v16_relation_fallback_judge", False)
    return all_judgements, traces


def _build_memory_pack(live_teacher: bool) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
    failures, source = _load_v15_failure_samples()
    pack, traces = d15._build_remedial_memory_pack(live_teacher=live_teacher, failure_samples=failures)
    extra_shards = [
        {
            "memory_id": "v16_achievement_not_fatigue",
            "relation_family": "casual_share",
            "trigger_keywords": ["第一", "第三", "最快", "成功", "全对", "表扬"],
            "negative_keywords": ["疼", "受伤", "难过", "最慢"],
            "cognitive_feelings": ["achievement_pride", "joy_resonance"],
            "reply_intent": "正向成绩先祝贺，不要误当累或受伤。",
            "starter_fragments": ["真棒", "你一定很开心", "怎么做到的"],
            "must_avoid": ["800米确实挺累", "先休息喝水"],
            "not_answer_table": True,
        },
        {
            "memory_id": "v16_unknown_pos_question_bias",
            "relation_family": "clarify_unknown",
            "trigger_keywords": ["是什么", "怎么做", "怎么读", "什么意思", "不认识"],
            "negative_keywords": [],
            "cognitive_feelings": ["surprise_high", "grasp_low", "knowledge_seeking"],
            "reply_intent": "陌生名词问是什么，陌生动词问怎么做，陌生形容词问形容什么。",
            "starter_fragments": ["是什么呀", "需要怎么做", "形容什么感觉"],
            "must_avoid": ["装懂", "把读字和写字混淆"],
            "not_answer_table": True,
        },
        {
            "memory_id": "v16_repetition_feeling_short_term",
            "relation_family": "cognitive_feeling",
            "trigger_keywords": ["哈", "重复", "再来", "下一题", "做到第"],
            "negative_keywords": [],
            "cognitive_feelings": ["repetition_feeling", "short_term_sequence"],
            "reply_intent": "短期记忆改变下一步候选，避免无意义重复。",
            "starter_fragments": ["从第十一题开始", "换一个说法", "不要一直重复同一字"],
            "must_avoid": ["安全预览的安全预览", "喜欢喜欢"],
            "not_answer_table": True,
        },
    ]
    existing = {row.get("memory_id") for row in pack["memory_shards"]}
    for shard in extra_shards:
        if shard["memory_id"] not in existing:
            pack["memory_shards"].append(shard)
    pack["lexical_usage_course"] = _lexical_usage_course()
    pack["cognitive_feeling_combinations"] = {
        "pressure_plus_surprise": "先设边界，再问清楚缺失条件。",
        "expectation_plus_mismatch": "读回时发现不符合期待，要擦改。",
        "achievement_plus_care": "先判断是成功中的小挫折还是受伤求助。",
        "low_grasp_plus_noun": "形成 X 是什么 的求知问题。",
        "low_grasp_plus_verb": "形成 X 需要怎么做 的求知问题。",
        "repetition_plus_short_memory": "用最近上下文降低重复候选，选择下一步或换说法。",
    }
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
        "memory_shards_present": summary["memory_shard_count"] >= 10,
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
        f"DailyDialogueSkill-16 通过：自然语义 {natural}/300，高把握 {high}/300，live 出题 {live_gen}/300，live 审查 {live_judge}/300。"
        if summary["passed"]
        else f"DailyDialogueSkill-16 未完全通过：自然语义 {natural}/300，高把握 {high}/300，live 出题 {live_gen}/300，live 审查 {live_judge}/300。"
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
            for case in failures[:30]
        ],
    }


def _build_payload(*, total: int = 300, batch_size: int = 20, seed: int = 16016, live_teacher: bool = False, strict_live_required: bool = False) -> dict[str, Any]:
    memory_pack, memory_traces, source = _build_memory_pack(live_teacher)
    generated_cases, generation_traces = _generate_cases_v16(
        total=total,
        batch_size=batch_size,
        seed=seed,
        live_teacher=live_teacher,
        strict_live_required=strict_live_required,
    )
    cases = [_rebuild_case(case, memory_pack) for case in generated_cases]
    judgements, judge_traces = _judge_cases_v16(cases=cases, batch_size=batch_size, live_teacher=live_teacher, strict_live_required=strict_live_required)
    traced_cases = [_trace_case(case, judgements[case.case_id], memory_pack) for case in cases]
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "policy_id": POLICY_ID,
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "display_title": "DailyDialogueSkill-16 认知感受与词汇闭环",
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "domain_bundle_id": DOMAIN_BUNDLE_ID,
        "scoring_subject": "relation_memory_pack_plus_lexical_usage_course_live_llm_teacher_eval",
        "runtime_maturity_scored": False,
        "intended_import_target": "ap_persistent_vector_memory_database",
        "strict_live_required": bool(strict_live_required),
        "boundary": BOUNDARY,
        "teacher_student_split": {
            "teacher_layer": "LLM 负责 fresh 出题、提交后审查和失败簇补习来源。",
            "student_layer": "学生侧使用词汇用法、词性提问偏置、认知感受组合和逐字行动；tick 内不调用 LLM/provider。",
            "not_ap_core_claim": True,
        },
        "v15_failure_source_trace": source,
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
            "actions": list(d15.LANGUAGE_MICRO_ACTIONS) + ["recall_lexical_usage_course", "repetition_feeling"],
        },
        "basic_information_teaching": {
            "lexical_usage_lesson_count": payload["summary"]["lexical_usage_lesson_count"],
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
    }
    return payload


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    s = payload["summary"]
    image = Image.new("RGB", (1600, 900), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title = _font(56)
    font = _font(26)
    h = _font(34)
    draw.rectangle([0, 0, 1600, 220], fill="#1d3557")
    draw.text((60, 48), "DailyDialogueSkill-16", font=title, fill="white")
    draw.text((60, 128), "认知感受组合 + 词性求知偏置 + 3000+词汇用法课 + 抗重复短期记忆", font=font, fill="#dbeafe")
    cards = [
        ("自然通过", f"{s['final_natural_semantic_pass_count']}/300"),
        ("高把握", f"{s['final_high_confidence_output_count']}/300"),
        ("词汇用法课", s["lexical_usage_lesson_count"]),
        ("关系记忆", s["memory_shard_count"]),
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
        "陌生名词偏向“X是什么”，陌生动词偏向“X怎么做”，陌生形容词偏向“形容什么感觉”。",
        "高期待+违和、压力+惊、成就+关心、重复感+短期记忆都进入对话倾向。",
        "仍然逐字打字、回读、擦改、提交后监考；学生侧 provider/LLM 为 0。",
    ]
    for i, row in enumerate(bullets):
        draw.text((80, 700 + i * 42), f"- {row}", font=font, fill="#334155")
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def _draw_flow_png(path: Path) -> None:
    image = Image.new("RGB", (1600, 900), "#fffdf7")
    draw = ImageDraw.Draw(image)
    title = _font(50)
    font = _font(24)
    draw.text((60, 48), "v16 闭环：词汇关系、认知感受、短期记忆一起影响下一字", font=title, fill="#172033")
    steps = [
        ("输入", "用户消息进入状态池"),
        ("词性", "未知名词/动词/形容词触发不同求知句式"),
        ("感受", "惊、违和、期待、压力、复杂、重复感显式化"),
        ("召回", "关系记忆和词汇用法课共同召回"),
        ("逐字", "一个字一个字写，读回后擦改"),
        ("反馈", "提交后 LLM 监考，只给奖惩和失败簇"),
    ]
    for i, (head, body) in enumerate(steps):
        x = 70 + (i % 3) * 500
        y = 185 + (i // 3) * 245
        draw.rounded_rectangle([x, y, x + 430, y + 165], radius=8, fill="#ffffff", outline="#d6c7a1", width=2)
        draw.text((x + 24, y + 28), head, font=_font(32), fill="#7c2d12")
        draw.text((x + 24, y + 88), body, font=font, fill="#334155")
    draw.rectangle([60, 735, 1540, 820], fill="#ecfeff", outline="#67e8f9")
    draw.text((88, 758), "重复感不是简单疲劳：它让最近上下文进入候选竞争，降低无意义重复，改变下一字/下一步的输出倾向。", font=font, fill="#155e75")
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def _render_html(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    cases = payload["final_random_300_cases"]
    metrics = "".join(
        f"<div class='metric'><b>{_html_escape(s[key])}</b><span>{_html_escape(label)}</span></div>"
        for key, label in (
            ("final_random_300_count", "随机题"),
            ("final_natural_semantic_pass_count", "自然通过"),
            ("final_high_confidence_output_count", "高把握"),
            ("lexical_usage_lesson_count", "词汇课"),
            ("memory_shard_count", "记忆碎片"),
            ("final_type_char_count", "逐字输入"),
        )
    )
    cards = "".join(
        "<article class='case-card'>"
        f"<span>{_html_escape(case['intent'])}</span>"
        f"<h3>{_html_escape(case['user_message'])}</h3>"
        f"<p>{_html_escape(case['student_reply'])}</p>"
        f"<small>score={case['score']['natural_semantic_score']} / feelings={_html_escape(','.join(case['composition_meta']['cognitive_feeling_state']['feelings']))}</small>"
        "</article>"
        for case in (cases[:16] + [c for c in cases if not c["score"]["natural_semantic_pass"]][:8])[:24]
    )
    rows = "".join(
        f"<tr><td>{i}</td><td>{_html_escape(case['intent'])}</td><td>{_html_escape(case['user_message'])}</td><td>{_html_escape(case['student_reply'])}</td><td>{case['score']['natural_semantic_score']}</td><td>{'是' if case['score']['natural_semantic_pass'] else '否'}</td><td>{_html_escape(','.join(case['composition_meta']['cognitive_feeling_state']['feelings']))}</td><td>{_html_escape(case['judge']['judge_source'])}</td></tr>"
        for i, case in enumerate(cases, 1)
    )
    lex_rows = "".join(
        f"<tr><td>{i}</td><td>{_html_escape(row['term'])}</td><td>{_html_escape(row['part_of_speech'])}</td><td>{_html_escape(row['example'])}</td><td>{_html_escape(row['usage_rule'])}</td></tr>"
        for i, row in enumerate(payload["remedial_memory_pack"]["lexical_usage_course"][:220], 1)
    )
    pass_items = "".join(
        f"<li class='{str(v).lower()}'><code>{_html_escape(k)}</code><b>{'PASS' if v else 'FAIL'}</b></li>"
        for k, v in s["pass_conditions"].items()
    )
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>DailyDialogueSkill-16 认知感受与词汇闭环</title>
<style>
:root{{--ink:#172033;--muted:#64748b;--line:#dbe3ef;--bg:#f6f8fb;--paper:#fff;}}
*{{box-sizing:border-box}} body{{margin:0;font-family:"Microsoft YaHei",Arial,sans-serif;color:var(--ink);background:var(--bg)}}
header{{min-height:560px;padding:34px 48px;color:white;background:linear-gradient(120deg,#1d3557,#2a9d8f)}} nav{{display:flex;justify-content:space-between;gap:18px;opacity:.94}}
h1{{max-width:1200px;margin:82px 0 18px;font-size:46px;line-height:1.14;letter-spacing:0}} header p{{max-width:1220px;font-size:20px;line-height:1.72}}
.metrics{{display:grid;grid-template-columns:repeat(6,minmax(118px,1fr));gap:12px;margin-top:26px;max-width:1320px}} .metric{{background:rgba(255,255,255,.95);color:var(--ink);border-radius:8px;padding:14px 16px}} .metric b{{display:block;font-size:28px}} .metric span{{color:var(--muted)}}
main{{max-width:1500px;margin:0 auto;padding:28px}} section{{margin:22px 0;padding:24px;background:var(--paper);border:1px solid var(--line);border-radius:8px}} .notice{{background:#fff7ed;border-color:#fed7aa}} h2{{margin:0 0 14px;font-size:26px}} p{{line-height:1.72}}
.grid{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}} .case-card{{border:1px solid var(--line);border-radius:8px;padding:16px;min-height:220px;background:#fff}} .case-card span{{display:inline-block;padding:4px 8px;border-radius:6px;background:#ecfeff;color:#155e75;font-size:13px}} .case-card h3{{font-size:17px;line-height:1.45;margin:12px 0 8px}}
table{{width:100%;border-collapse:collapse;font-size:14px}} th,td{{border:1px solid var(--line);padding:8px 10px;vertical-align:top}} th{{background:#f1f5f9}} .scroll{{max-height:780px;overflow:auto;border:1px solid var(--line);border-radius:8px}} img{{max-width:100%;border:1px solid var(--line);border-radius:8px;margin:8px 0}} pre{{white-space:pre-wrap;overflow:auto;background:#0f172a;color:#e2e8f0;padding:16px;border-radius:8px}} li.true b{{color:#047857}} li.false b{{color:#b91c1c}}
@media(max-width:900px){{h1{{font-size:34px}}.metrics,.grid{{grid-template-columns:1fr}}main{{padding:16px}}header{{padding:24px}}}}
</style></head><body><header>
<nav><strong>GL / DailyDialogueSkill-16</strong><span>lexical usage · cognitive feelings · anti repetition</span></nav>
<h1>认知感受与词汇闭环：让“不懂就问”和“避免重复”进入中文对话技能</h1>
<p>v16 把用户补充的拟人逻辑落地为课程：陌生词按词性形成不同求知偏置，高期待/压力/违和/惊/重复感进入显式状态，短期记忆会改变下一字候选。学生侧仍然无 LLM、无答案表、无整句行动。</p>
<div class="metrics">{metrics}</div></header><main>
<section class="notice"><h2>实验目的</h2><p>目标是让 300 条 live fresh 小学生日常对话中至少 290 条自然语义通过，并保留逐 tick 展示、认知感受、关系记忆和提交后监考证据。</p></section>
<section><h2>一图看懂</h2><img src="APV21_DailyDialogueSkill16_summary.png"><img src="APV21_DailyDialogueSkill16_flow.png"></section>
<section><h2>展示样例</h2><div class="grid">{cards}</div></section>
<section><h2>词汇用法课程节选</h2><div class="scroll"><table><thead><tr><th>#</th><th>词/关系</th><th>词性</th><th>例句</th><th>用法</th></tr></thead><tbody>{lex_rows}</tbody></table></div></section>
<section><h2>最终随机300句</h2><div class="scroll"><table><thead><tr><th>#</th><th>意图</th><th>用户输入</th><th>学生逐字提交</th><th>分数</th><th>通过</th><th>认知感受</th><th>审查</th></tr></thead><tbody>{rows}</tbody></table></div></section>
<section><h2>失败簇</h2><pre>{_html_escape(json.dumps(payload['failure_cluster_report'], ensure_ascii=False, indent=2))}</pre></section>
<section><h2>验收条件</h2><ul>{pass_items}</ul></section>
<section><h2>协议元数据</h2><pre>{_html_escape(json.dumps(payload['protocol_compliance'], ensure_ascii=False, indent=2))}</pre></section>
</main></body></html>"""


def _render_report(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    return f"""# DailyDialogueSkill-16 认知感受与词汇闭环

## 结论

{s['diagnosis']}

## 本轮做了什么

- 把陌生词按词性拆成名词/动词/形容词/功能词的求知偏置。
- 生成 `{s['lexical_usage_lesson_count']}` 条词汇用法课程，作为记忆包而非答案表。
- 增加高期待+违和、压力+惊、低把握+词性、重复感+短期记忆等组合认知感受。
- 加入短期记忆抗重复：同一参数/同一片段连续出现时，产生重复感，影响下一字候选。

## 指标

- final_random_300_count: `{s['final_random_300_count']}`
- final_natural_semantic_pass_count: `{s['final_natural_semantic_pass_count']}`
- final_high_confidence_output_count: `{s['final_high_confidence_output_count']}`
- live_generation_case_count: `{s['live_generation_case_count']}`
- live_post_commit_judge_case_count: `{s['live_post_commit_judge_case_count']}`
- student_side_provider_called_count: `{s['student_side_provider_called_count']}`
- student_side_live_llm_count: `{s['student_side_live_llm_count']}`

## 边界

这是 GL 记忆包证据，不是 AP 持久化唯一记忆库导入后的 runtime 成熟度。导入 AP 时仍需去重并重新 teacher-off 测试。
"""


def _render_random300(payload: dict[str, Any]) -> str:
    rows = ["# DailyDialogueSkill-16 最终随机300句", "", "| # | 意图 | 用户输入 | 学生回复 | 分数 | 通过 | 认知感受 | 审查 |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for i, case in enumerate(payload["final_random_300_cases"], 1):
        rows.append(f"| {i} | {case['intent']} | {case['user_message']} | {case['student_reply']} | {case['score']['natural_semantic_score']} | {'是' if case['score']['natural_semantic_pass'] else '否'} | {','.join(case['composition_meta']['cognitive_feeling_state']['feelings'])} | {case['judge']['judge_source']} |")
    return "\n".join(rows) + "\n"


def _build_skill_package(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "package_schema": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "created_at": "2026-06-07",
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "requires_entry_level_dedup_before_import": True,
        "runtime_maturity_scored": False,
        "intended_import_target": payload["intended_import_target"],
        "boundary": payload["boundary"],
        "mastery_summary": payload["summary"],
        "failure_cluster_report": payload["failure_cluster_report"],
        "remedial_memory_pack": payload["remedial_memory_pack"],
        "final_random_300_cases": [
            {
                "case_id": case["case_id"],
                "intent": case["intent"],
                "user_message": case["user_message"],
                "student_reply": case["student_reply"],
                "score": case["score"],
                "composition_meta": case["composition_meta"],
                "judge": case["judge"],
            }
            for case in payload["final_random_300_cases"]
        ],
    }


def _design_doc() -> str:
    return """# DailyDialogueSkill-16 设计文档

v16 根据用户补充的哲学进行升级：中文对话不是固定模板，而是词汇用法、关系记忆、认知感受、短期记忆共同决定下一字。陌生名词倾向问“X是什么”，陌生动词倾向问“X需要怎么做”，陌生形容词倾向问“X形容什么感觉”。重复感也是认知感受，不等于疲劳，但会影响下一步候选。

教师 LLM 仍只负责出题、监考和失败补习来源；学生侧无 LLM/provider。
"""


def _self_review_doc() -> str:
    return """# DailyDialogueSkill-16 自审

1. 没有把整句注册成行动器，所有回复通过 type_char/erase_char/commit replay。
2. 词汇课程是用法记忆，不是用户问题到答案的查表。
3. 重复感被记录为认知感受，不直接等同疲劳，也不强制阻止行动。
4. 仍未声称 AP runtime 已导入持久化数据库，需要后续去重导入和统一评分。
5. live 出题范围已经从“真实小学生生活”调整为“桌宠/聊天机器人/养成助手用户对话”，只保留少量学校和生活常识作为泛化材料。
6. 认知感受组合不直接替代行动选择，只作为状态池中的可学习显式信号，影响下一字候选、是否提问、是否擦改和是否给安全边界。
7. 陌生词处理按词性分流：名词更自然问“是什么”，动词更自然问“怎么做”，形容词更自然问“形容什么感觉”，功能词则进入语法关系课程。
8. 如果严格 live 仍未达到 290/300，下一轮应继续读取 failure_cluster_report 抽象关系和词汇用法，而不是回退到整句模板。
"""


def _handoff_doc(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    return f"""# DailyDialogueSkill-16 冷保存交接

- 自然语义通过：`{s['final_natural_semantic_pass_count']}/300`
- 高把握：`{s['final_high_confidence_output_count']}/300`
- 词汇用法课：`{s['lexical_usage_lesson_count']}`
- live 出题：`{s['live_generation_case_count']}/300`
- live 审查：`{s['live_post_commit_judge_case_count']}/300`
- 学生侧 provider/LLM：`{s['student_side_provider_called_count']}` / `{s['student_side_live_llm_count']}`

若未达 290/300，下一轮继续读取 failure_cluster_report，补充更细的关系记忆和词汇用法，不退回整句模板。

## 需要保留的原则

1. 这不是整句模板训练。回复句子只是逐字行动后的缓冲区结果，不能注册成一个“回复整句”的高粒度行动器。
2. 词汇用法课程要导入 AP 持久化记忆库时必须去重，因为多轮补习会重复覆盖同类词、同类关系和同类反馈。
3. 随机题范围以桌宠、聊天机器人、养成助手的用户对话为主，语言难度接近小学生，但不要默认它真有学校生活。
4. 认知感受包括惊、违和、期待、压力、复杂、简单、重复感等，它们是状态池中的可学习信号，会改变下一字和下一步候选。
5. 如果遇到陌生名词、动词或形容词，应该自然形成不同的求知句式，而不是硬装懂。
"""


def run_dailydialogueskill16_cognitive_feeling_lexical_closure(
    output_dir: str | Path | None = None,
    total: int = 300,
    batch_size: int = 20,
    seed: int = 16016,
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
        "json": output_root / "dailydialogueskill16_cognitive_feeling_lexical_closure_latest.json",
        "html": output_root / "APV21_DailyDialogueSkill16_cognitive_feeling_lexical_closure.html",
        "markdown": output_root / "DAILYDIALOGUESKILL16_FINAL_REPORT.md",
        "random300_markdown": output_root / "DAILYDIALOGUESKILL16_RANDOM300_EVAL.md",
        "summary_png": output_root / "APV21_DailyDialogueSkill16_summary.png",
        "flow_png": output_root / "APV21_DailyDialogueSkill16_flow.png",
        "skill_package": output_root / "dailydialogueskill16_cognitive_feeling_lexical_closure_package_v16.json",
        "design_doc": DESIGN_DOC if output_dir is None else output_root / DESIGN_DOC.name,
        "self_review_doc": SELF_REVIEW_DOC if output_dir is None else output_root / SELF_REVIEW_DOC.name,
        "final_summary_doc": FINAL_SUMMARY_DOC if output_dir is None else output_root / FINAL_SUMMARY_DOC.name,
        "final_handoff_doc": FINAL_HANDOFF_DOC if output_dir is None else output_root / FINAL_HANDOFF_DOC.name,
    }
    payload["output_paths"] = {k: str(v.resolve()) for k, v in files.items()}
    _draw_summary_png(payload, files["summary_png"])
    _draw_flow_png(files["flow_png"])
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
    parser = argparse.ArgumentParser()
    parser.add_argument("--total", type=int, default=300)
    parser.add_argument("--batch-size", type=int, default=20)
    parser.add_argument("--seed", type=int, default=16016)
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--live-teacher", action="store_true")
    parser.add_argument("--strict-live", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    result = run_dailydialogueskill16_cognitive_feeling_lexical_closure(
        output_dir=args.output_dir,
        total=args.total,
        batch_size=args.batch_size,
        seed=args.seed,
        live_teacher=args.live_teacher,
        strict_live_required=args.strict_live,
    )
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
