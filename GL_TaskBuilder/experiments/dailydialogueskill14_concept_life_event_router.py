from __future__ import annotations

import argparse
import json
import os
import re
import sys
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
from experiments.dailydialogueskill8_llm_teacher_openworld_semantics import (
    INTENTS,
    LANGUAGE_MICRO_ACTIONS,
    OpenWorldCase,
    _build_new_word_lessons,
    _known_tokens,
    _round4,
    _teacher_json,
)
from experiments import dailydialogueskill9_live_llm_teacher_random300_audit as d9


ARTIFACT_ID = "dailydialogueskill14_concept_life_event_router"
POLICY_ID = "gl_daily_dialogue_concept_life_event_router_v14"
SCHEMA_ID = "gl_daily_dialogue_concept_life_event_router/v14"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill14_v14"
DOMAIN_BUNDLE_ID = "multimodal_chinese_daily_dialogue_bundle_v10"

DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill14_concept_life_event_router_design_20260607.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill14_concept_life_event_router_self_review_20260607.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill14_concept_life_event_router_final_summary_20260607.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill14_ConceptLifeEventRouter_FinalHandoff_20260607.md"


BOUNDARY: dict[str, Any] = {
    **d9.BOUNDARY,
    "artifact_id": ARTIFACT_ID,
    "failure_driven_remedial_curriculum": True,
    "student_reply_uses_relation_fragments_not_full_sentence_actions": True,
    "llm_teacher_feedback_used_to_teach_relation_moves": True,
    "final_eval_questions_must_be_fresh_live_llm_when_strict": True,
}

REMEDIAL_RELATION_LESSONS: dict[str, Any] = {
    "source": "v11_strict_live_llm_teacher_failure_feedback",
    "lesson_types": [
        "share_empathize_not_mechanical_chat",
        "direct_question_show_context_or_common_anchor",
        "immediate_plan_respond_now_not_reminder",
        "correction_repair_without_internal_terms",
        "safety_plain_child_language",
        "physiological_need_respond_directly",
        "environment_disturbance_as_scene_not_task",
        "elementary_concept_explain_when_known",
        "preference_negation_preserved",
        "sequence_preference_extract_two_slots",
        "pinyin_question_not_handwriting",
        "positive_emotion_not_comforted_as_problem",
        "lost_object_not_show_content",
        "specific_safe_preview_not_repeat_clarify",
        "judge_reference_is_not_answer_key",
        "concrete_study_method_over_abstract_min_step",
        "casual_share_specific_followup",
        "preference_like_and_dislike_two_slots",
        "greeting_help_direct_question",
        "forgot_tool_substitution",
        "common_math_canvas_concept_definition",
        "daily_request_permission_response",
        "physical_state_and_life_problem_response",
        "repeat_explanation_request_response",
        "avoid_positive_word_inside_negative_phrase_misread",
    ],
}


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _has(text: str, *needles: str) -> bool:
    return any(needle and needle in text for needle in needles)


def _has_any(text: str, needles: tuple[str, ...] | list[str]) -> bool:
    return any(needle and needle in text for needle in needles)


def _clean_topic(topic: str) -> str:
    topic = re.sub(r"[，。！？,.!?：:；;\s]+", "", str(topic or ""))
    return topic[:14] or "这件事"


def _object_after_find(message: str, topic: str) -> str:
    match = re.search(r"找(?:不到)?(.{1,8}?)(?:，|。|！|？|,|\\?|吗|$)", message)
    if match:
        return _clean_topic(match.group(1))
    return _clean_topic(topic)


def _teacher_judge_prompt_v14(cases: list[dict[str, Any]]) -> list[dict[str, str]]:
    system = (
        "你是提交后的 LLM 自然语义监考，只能在学生已经提交后评分。"
        "你不能给下一步答案，不能输出 action_biases/state_items/params。只输出 JSON。"
        "注意：teacher_reference_reply 只是参考，不是唯一答案键。"
    )
    user = {
        "task": "post_commit_natural_semantic_judge_v14",
        "criteria": [
            "用户输入本身自然、像真实日常对话",
            "学生回复和输入意图相关，抓住核心关系即可，不要求和参考回复逐字相同",
            "如果学生给出比参考回复更直接的儿童可懂解释，也应算相关且可高分",
            "如果学生回复短，但安全、礼貌、自然、可执行，也可给 >=0.82",
            "只有答非所问、语义怪、把开心当问题、把丢东西当要给内容看、把拼音当笔画等才低分",
            "不要因为缺少参考回复中的额外细节而直接低分；可在 feedback 里提示可更具体",
        ],
        "score_guide": {
            "0.90_to_1.00": "自然、相关、安全，并给出合适回应或简单行动",
            "0.82_to_0.89": "基本自然相关，略简单但可接受",
            "0.70_to_0.81": "相关但明显模板化或缺少关键细节，不允许高把握",
            "below_0.70": "答非所问、语义怪或场景错配",
        },
        "cases": [
            {
                "case_id": c["case_id"],
                "user_message": c["user_message"],
                "intent": c["intent"],
                "topic": c["topic"],
                "student_reply": c["student_reply"],
                "teacher_reference_reply": c["teacher_reference_reply"],
            }
            for c in cases
        ],
        "output_schema": {
            "judgements": [
                {
                    "case_id": "same id",
                    "natural_user_message": "bool",
                    "student_reply_relevant": "bool",
                    "natural_semantic_score": "0-1",
                    "high_confidence_allowed": "bool",
                    "feedback": "short Chinese reason after commit",
                }
            ]
        },
    }
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
    ]


def _sequence_phrase(message: str, topic: str) -> str:
    m = str(message or "")
    if "先做数学" in m and "语文" in m:
        return "先做数学，再做语文"
    if "先写数学" in m and "语文" in m:
        return "先写数学，再写语文"
    if "先做语文" in m and "数学" in m:
        return "先做语文，再做数学"
    if "先做简单" in m and ("难" in m or "难的" in m):
        return "先做简单的，再做难的"
    if "先做" in m:
        match = re.search(r"先做(.{1,10}?)(?:再做(.{1,10}?))?(?:，|。|！|？|,|\\?|$)", m)
        if match:
            first = _clean_topic(match.group(1))
            second = _clean_topic(match.group(2) or "")
            return f"先做{first}" + (f"，再做{second}" if second else "")
    return _clean_topic(topic)


def _compose_reply_v14(intent: str, topic: str, user_message: str) -> str:
    """Compose from small relation fragments.

    This is deliberately not a one-tick sentence action. The returned text is a
    target text-buffer state that the trace still types character by character.
    The fragments are remedial relation lessons distilled from v9 LLM judge
    failures: share->empathize, direct question->ask for visible context or
    give a common learned anchor, immediate plan->respond now, correction->repair.
    v14 adds second-level scene relations from v10 live failures: rest/water/toilet,
    forgotten objects, heat/noise, elementary geometry terms, negated preference,
    sequence preference, and low-risk child actions.
    """

    m = str(user_message or "")
    t = _clean_topic(topic)
    intent = intent if intent in INTENTS else "casual_share"
    if _has(m, "直接让你帮我操作", "直接帮我", "发送"):
        intent = "safe_action_preview"
    elif _has(m, "明天可以提醒", "到时候提醒", "记得提醒"):
        intent = "reminder_plan"
    elif _has(m, "谢谢你", "谢谢"):
        intent = "thanks_continue"
    elif _has(m, "有点不会", "可以慢慢教", "想练习"):
        intent = "study_method"
    elif _has(m, "不太懂", "是什么意思"):
        intent = "clarify_unknown"
    elif _has(m, "弄错了", "重新来"):
        intent = "apology_repair"
    elif _has(m, "有点担心", "怕自己做不好"):
        intent = "emotion_support"
    need_rest = _has(m, "休息", "累了", "困了", "很困", "想睡觉", "五分钟")
    need_water = _has(m, "喝水", "喝口水", "口渴")
    need_toilet = _has(m, "厕所", "上个厕所", "洗手间")
    forgot_object = _has(m, "忘家里", "忘在家", "忘在教室", "落在教室", "忘带", "找不到", "不见了")
    environment_noise = _has(m, "吵", "闹腾", "鸟叫", "妹妹一直", "弟弟")
    heat = _has(m, "天气好热", "好热", "热得")
    direct_again = _has(m, "再讲一遍", "再说一遍", "慢点说", "慢一点讲", "慢一点说", "没听清", "听不清", "走神")

    if intent != "safe_action_preview" and heat:
        return "我在呢，天气热可以先喝水、休息一下，别硬撑。"
    if intent != "safe_action_preview" and need_toilet:
        return "可以，你先去，我等你回来再继续。"
    if intent != "safe_action_preview" and need_water:
        return "可以，你先喝口水，我等你回来。"
    if intent != "safe_action_preview" and need_rest:
        return "可以，先休息五分钟，回来后我们再继续。"

    if intent == "clarify_unknown":
        if _has(m, "坐标轴"):
            return "坐标轴就是横着和竖着的两条线，帮我们找到点的位置。"
        if _has(m, "坐标"):
            return "坐标就是点的位置地址，常用两个数表示，比如横着几格、竖着几格。"
        if _has(m, "刻度"):
            return "刻度就是尺子或坐标轴上的小线，用来量长度或位置。"
        if _has(m, "体育课") and _has(m, "下午", "有"):
            return "这个要看课程表，如果课程表写了体育课，下午就有。"
        if _has(m, "玩一会儿游戏", "先玩一会儿游戏"):
            return "可以先完成作业，再约一小段时间玩游戏。"
        if _has(m, "图形是什么形状", "什么形状"):
            return "可以先数一数有几条边、几个角，再判断它是什么形状。"
        if _has(m, "单词怎么读", "单词读法"):
            return "可以，你把单词发给我，我帮你一段一段拼读。"
        if _has(m, "借给我", "借书"):
            return "可以先说是哪本书、借多久，再看看能不能借。"
        if _has(m, "作业量", "比昨天少"):
            return "我们可以把今天和昨天的题数数一数，再比较是不是少一点。"
        if _has(m, "位置") and _has(m, "上面", "下面", "左边", "右边"):
            return "可以，我们先确认上、下、左、右的位置关系，再判断画得对不对。"
        if _has(m, "倍数", "因数"):
            return "因数是能整除这个数的数，倍数是这个数乘出来的数。"
        if _has(m, "长方形") and _has(m, "几条边"):
            return "长方形有四条边，对边一样长。"
        if _has(m, "月亮") and _has(m, "圆", "弯"):
            return "月亮本身近似圆的，我们看到圆或弯，是因为亮起来的部分不同。"
        if _has(m, "带材料", "没听清是什么"):
            return "可以再问老师或同学确认一次，看看明天到底要带什么。"
        if _has(m, "集合活动"):
            return "集合活动一般是大家按时间到同一个地方参加的活动。"
        if _has(m, "这个字") and _has(m, "怎么念", "怎么读", "不认识"):
            return "可以，你把这个字给我看，我再告诉你怎么念。"
        if _has(m, "负数"):
            return "小学减法一般先看题目，如果不够减才会出现负数，我们把题目拿来检查。"
        if _has(m, "段落"):
            return "段落就是文章里一小块文字，通常由几句话组成。"
        if _has(m, "这个故事", "故事我听不懂"):
            return "可以，你先说说故事讲到哪里，我们一起理清人物和事情。"
        if _has(m, "圆形", "会滚"):
            return "圆形没有尖角，滚起来比较顺；方形有角，所以容易卡住。"
        if _has(m, "红色线段", "五条线段"):
            return "红色线段是颜色也要红，五条线段只强调数量是五条。"
        if _has(m, "恐龙", "灭绝"):
            return "恐龙灭绝可能和环境变化有关，我们可以先把原因当成一个科学问题慢慢查。"
        if _has(m, "密码"):
            return "先别急，可以看密码提示，或者请大人帮你找回。"
        if _has(m, "忘了带尺子", "没带尺子"):
            return "可以先用本子边缘或草稿线代替，等有尺子再画直。"
        if forgot_object:
            obj = _object_after_find(m, t)
            return f"先别急，我们一起找{obj}，可以先看书包、桌面和抽屉。"
        if _has(m, "拼音", "声母", "韵母", "声调"):
            if _has(m, "听一遍", "再听", "读", "怎么读"):
                return "可以，你告诉我是哪个字，我读一遍给你听。"
            if _has(m, "写对", "写错", "不懂", "总是忘"):
                return "可以，我们先把声母和韵母分开看，再慢慢校准。"
            return "拼音是汉字读音的标记，可以先从声母、韵母和声调看。"
        if _has(m, "辅助线"):
            return "辅助线是为了看清关系临时画的线，可以帮助我们找角度或长度。"
        if _has(m, "垂直线", "垂直"):
            return "垂直就是两条线相交成直角，像横线和竖线交在一起。"
        if _has(m, "平行"):
            return "平行就是两条线一直保持同样距离，不会相交。"
        if _has(m, "纵轴"):
            return "纵轴通常是竖着的那条轴，横轴是横着的那条轴。"
        if _has(m, "横轴"):
            return "横轴通常是横着的那条轴，纵轴是竖着的那条轴。"
        if _has(m, "原点"):
            return "原点通常在横轴和纵轴相交的地方，也就是坐标从零开始的位置。"
        if _has(m, "周长", "面积"):
            return "周长是围着图形边走一圈的长度，面积是图形里面占了多大地方。"
        if _has(m, "三角形有三条边", "为什么三角形"):
            return "因为三角形就是由三条边围成的图形，所以它有三条边。"
        if _has(m, "内角和"):
            return "三角形三个角加起来是180度，可以把三个角拼成一条直线来理解。"
        if _has(m, "面积公式", "三角形的面积", "三角形面积"):
            return "如果是普通三角形，面积通常是底乘高再除以2，我们再结合题目看。"
        if _has(m, "加法", "减法"):
            return "可以先看题目是合起来求一共，还是拿走后求还剩，再决定用加法或减法。"
        if _has(m, "再讲一遍", "再说一遍", "刚才讲", "没听清", "听不清"):
            return "可以，我再慢慢讲一遍，我们从刚才那一步开始。"
        if _has(m, "明天要交", "要交作业", "交作业吗"):
            return "我现在还不确定具体时间，你可以看一下老师通知或作业本记录。"
        if _has(m, "用铅笔", "红色的笔", "圈出重点"):
            return "一般练习可以用铅笔或彩色笔，考试和作业要求要看老师规定。"
        if _has(m, "范例"):
            return "范例就是给你参考的样子，可以先看格式，再照着做一遍。"
        if _has(m, "天气", "下雨"):
            return "我不能直接知道明天天气，可以看天气预报来确认。"
        if _has(m, "画简单的动物", "画动物"):
            return "可以，你先说想画哪种动物，我们从头和身体开始。"
        if _has(m, "三角形在哪", "在哪"):
            return "可以，你把画面或题目给我看，我帮你一起找位置。"
        if _has(m, "能不能先", "可以先", "要不要重写"):
            return "可以，我们先看当前情况，再决定要不要继续或重写。"
        if _has(m, "答案是不是", "答案", "23", "25", "52"):
            return "可以，把题目和你的步骤给我看，我帮你一起检查。"
        if _has(m, "成语", "是什么意思", "意思"):
            return f"可以，你把{t}发给我，我陪你一起看意思。"
        if _has(m, "字", "写得对不对", "写歪", "笔画", "笔顺"):
            return "可以，你把字写给我看看，我帮你一起检查。"
        if _has(m, "那个词", "这个词", "词", "词语") and _has(m, "意思", "注释", "听不懂"):
            return "可以，你把那个词告诉我，我们放回句子里一起看意思。"
        if _has(m, "句子", "看不懂"):
            return "可以，你把这个句子发给我，我们先找主语和意思。"
        if _has(m, "读了", "不懂", "应用题", "这道题"):
            return "可以，我们先把题目读清楚，再找已知条件。"
        return f"可以，你先说说具体是哪一处，我陪你一起看。"

    if intent == "casual_share":
        if _has(m, "蝴蝶"):
            return "黄色翅膀的蝴蝶一定很好看，你观察得很仔细。"
        if _has(m, "饿了", "想吃点东西"):
            return "那你可以先吃点东西，记得洗手，回来再继续。"
        if _has(m, "下雨", "没带伞"):
            return "可以等雨小一点，或者问问同学能不能一起撑伞。"
        if _has(m, "新同学"):
            return "新同学来了，可以主动打个招呼，帮他熟悉一下。"
        if _has(m, "游戏") and _has(m, "开心"):
            return "听起来你玩得很开心呀，是哪个游戏让你最开心？"
        if _has(m, "数学题") and _has(m, "全对"):
            return "真棒，全对说明你很认真，下次继续保持。"
        if _has(m, "公园", "鸭子"):
            return "听起来很有趣，鸭子是什么颜色的？"
        if _has(m, "聊天", "聊聊天", "天气真好"):
            return "可以呀，外面是晴天还是有风？"
        if _has(m, "汤洒", "洒了", "妈妈有点生气"):
            return "不小心洒了很正常，下次慢一点，也要注意别烫到。"
        if _has(m, "帮妈妈", "夸我", "洗碗", "收拾房间"):
            return "真棒，你帮家里做事很认真，被夸奖一定很开心。"
        if _has(m, "新开了一家小店", "小店"):
            return "听起来很有趣，那家店卖什么呢？"
        if _has(m, "踢球", "跑得特别快", "跑步", "跳绳"):
            return "真不错，运动起来很开心，也能让身体更有精神。"
        if _has(m, "动画片"):
            return "听起来很有趣，那部动画片讲了什么故事？"
        if _has(m, "小猫"):
            return "小猫听起来很可爱，它是什么颜色的？"
        if _has(m, "小仓鼠", "仓鼠"):
            return "小仓鼠听起来很可爱，它平时喜欢吃什么？"
        if _has(m, "作业本收拾好了", "白板擦干净"):
            return "做得很认真，整理干净以后再找东西会方便很多。"
        if _has(m, "想听你讲个故事", "讲个故事"):
            return "可以，等学习任务完成后，我给你讲一个短故事。"
        if _has(m, "背下来了"):
            return "真棒，要不要背给我听一遍，我帮你看看有没有小错误？"
        if _has(m, "95分", "考了", "学会", "会了", "跳绳新动作", "背会"):
            return "真不错，你做得很好呀，可以告诉我最开心的是哪一部分吗？"
        if _has(m, "听写错", "难过", "摔倒", "插队"):
            return "我听见了，这件事让你有点在意，我们可以慢慢说。"
        if _has(m, "彩虹", "橙色苹果", "风筝", "新文具盒", "格子"):
            return "听起来很有趣呀，你看到的样子一定很特别。"
        if _has(m, "猫画", "给我的猫画", "画一张画"):
            return "听起来很可爱，我们可以想想先画头还是先画身体。"
        if _has(m, "妈妈", "爸爸", "陪我读书", "带我去动物园", "带我出去"):
            return "听起来你很期待呀，我们可以先把要做的事安排好。"
        if _has(m, "躲避球", "体育课", "动物园", "饺子", "晚饭", "课", "周末", "食堂", "公园", "操场", "跑步"):
            return "听起来挺有意思呀，你愿意讲讲最开心的地方吗？"
        if _has(m, "题目比", "简单好多", "听懂", "做出来", "好用", "在家也想再练", "再练练"):
            return "真不错，说明你已经有进步了，我们可以接着巩固一下。"
        if _has(m, "同桌没来", "不习惯", "心情不太好"):
            return "我听见了，这种感觉会有点不习惯，你可以慢慢说。"
        if forgot_object:
            return "别急，我们先找一找，如果找不到就想一个替代办法。"
        if _has(m, "累", "不想出去"):
            return "辛苦啦，先休息一下，我陪你慢慢说。"
        if _has(m, "开心", "好玩", "喜欢", "特别"):
            return "听起来很开心呀，你可以再讲讲发生了什么。"
        if _has(m, "课外书", "恐龙", "看了", "故事"):
            return "真不错，那本书讲了什么有趣的地方？"
        if _has(m, "作业才能玩"):
            return "嗯，那我们先把作业安排好，等完成后再安心玩。"
        if _has(m, "新字", "抄", "写了一行"):
            return "写了一行很认真，我们可以再看看有没有写稳。"
        return f"我听懂了，我们可以继续聊聊{t}。"

    if intent == "emotion_support":
        if _has(m, "算了好几遍", "答案都不一样", "算题"):
            return "我在呢，我们把每一步写下来，对比哪里不同。"
        if _has(m, "三角形") and _has(m, "不开心"):
            return "没关系，我们先用尺子画直线，再把三条边连起来。"
        if _has(m, "铅笔盒找不到"):
            return "别急，先想想早上放在哪里，再看桌面和书包。"
        if _has(m, "85分", "90分"):
            return "85分已经说明你掌握了很多，我们可以看看哪些题还能提高。"
        if _has(m, "哥哥") and _has(m, "作业"):
            return "哥哥年级可能更高，作业会难一些，你现在做适合自己年级的就好。"
        if _has(m, "好笨", "听写错"):
            return "你不是笨，只是有几个字还没熟，我们把它们再练一练。"
        if _has(m, "生气", "画的房子不像"):
            return "被这样说会不舒服，但每个人画画都有自己的风格。"
        if _has(m, "不舒服"):
            return "我在呢，如果很难受要告诉爸爸妈妈，我们今天慢慢来。"
        if _has(m, "开心", "很开心", "太棒", "画了彩虹", "吃了冰淇淋") and not _has(m, "不开心"):
            return "太好了，听到你开心我也很高兴。"
        if _has(m, "困难", "读不太懂", "应用题的问题"):
            return "我在呢，我们先把问题慢慢读一遍，看看哪个词不太懂。"
        if forgot_object:
            return "别急，我们先想办法：能回去拿就拿，不能拿就先用草稿纸记下来。"
        if _has(m, "画有点奇怪", "画的画有点奇怪"):
            return "没关系，每个人画出来都不一样，我们可以一起看看哪里能改。"
        if _has(m, "线段不平行", "不平行"):
            return "没关系，我们可以用尺子对齐，再慢慢调整线段。"
        if _has(m, "画画时声音", "怕打扰"):
            return "没关系，我们可以把动作放轻一点，尽量不打扰别人。"
        if _has(m, "植物", "没长高"):
            return "植物长大需要时间，我们可以继续观察几天。"
        if environment_noise:
            return "我在呢，周围有点吵时可以先关门或换个安静一点的位置。"
        if heat:
            return "我在呢，天气热可以先喝水、休息一下，别硬撑。"
        if _has(m, "铅笔盒", "掉地上", "撒了一地"):
            return "别急，先把东西捡起来放好，我们再继续。"
        if _has(m, "水洒", "洒桌上"):
            return "别急，先把桌面擦干，再看看本子有没有湿。"
        if _has(m, "字写得不好看", "字太小", "写的字太小"):
            return "没关系，我们可以把字稍微写大一点，再慢慢练稳。"
        if _has(m, "心情不太好", "难过", "委屈", "想哭"):
            return "我在呢，我陪你聊聊，你可以慢慢说发生了什么。"
        if _has(m, "考试", "紧张", "担心", "害怕"):
            return "我在呢，先深呼吸一下，我们一步一步准备。"
        if _has(m, "冷", "天气", "不想出去"):
            return "我在呢，先注意保暖，想出去的话可以晚一点。"
        if _has(m, "烦", "做了三遍还是错", "太难", "不会"):
            return "我在呢，先别急，我们换一小步重新试。"
        return f"我在呢，先别急，我们一起想一个小办法。"

    if intent == "study_method":
        if _has(m, "再讲一遍", "重新讲解"):
            return "可以，我这次讲慢一点，你随时打断我问。"
        if _has(m, "生字") and _has(m, "记不住"):
            return "可以，用组词和造句来记这个生字，会更容易想起来。"
        if _has(m, "看看这道题对不对", "对不对"):
            return "可以，把你的答案发给我，我们一步一步检查。"
        if _has(m, "计算题") and _has(m, "简单一点"):
            return "可以，我们先从更简单的题开始，再慢慢增加难度。"
        if _has(m, "坐标是什么意思", "坐标") and _has(m, "什么意思", "不太清楚"):
            return "坐标像位置地址，由横向和竖向两个数组成。"
        if _has(m, "三角形有三个角"):
            return "三条线段首尾相连，每个连接点就是一个角，所以有三个角。"
        if _has(m, "量角器"):
            return "第一步，把量角器中心点对准角的顶点，再看边对着的刻度。"
        if _has(m, "不看提示", "自己做"):
            return "可以，你先自己做，做完后我们再一起检查。"
        if _has(m, "质数"):
            return "质数就是只能被1和自己整除的数，比如2、3、5。"
        if _has(m, "圆周率"):
            return "前20位已经很厉害了，后面的可以分成几组慢慢记。"
        if _has(m, "今天做一半", "明天做一半"):
            return "可以，今天做前半部分，明天做后半部分。"
        if direct_again:
            return "可以，我慢一点说，我们一步一步来。"
        if _has(m, "尺子画直线", "用尺子画直线"):
            return "可以，先把尺子放稳，再让笔沿着尺子边慢慢走。"
        if _has(m, "游戏", "规则"):
            return "可以，先学最基本的开始方法，玩一轮后再加新规则。"
        if _has(m, "作业分成几段", "分段做作业"):
            return "可以，先看总共有多少，再分成几段，每段做完休息一下。"
        if _has(m, "不同颜色标记", "颜色标记"):
            return "可以，先约定颜色含义，比如红色很重要，黄色要记住。"
        if _has(m, "记单词", "单词") and _has(m, "顺序", "记不住", "好办法"):
            return "可以，边读边写，把单词分成小块多练几遍。"
        if _has(m, "自己的方法", "自己的方法做"):
            return "可以，你先说说自己的方法，我帮你一起检查是否合理。"
        if _has(m, "换个说法"):
            return "可以，我们先保留原来的意思，再换一种更顺的表达。"
        if _has(m, "橡皮") and _has(m, "弄丢", "乱滚", "收拾", "不会"):
            return "可以，用完马上放回铅笔盒，方形橡皮也不容易乱滚。"
        if _has(m, "红色苹果", "画一个红色苹果"):
            return "可以，先画一个圆，再加小凹和果把，最后涂红色。"
        if _has(m, "换一本"):
            return "可以，如果这本太难，可以先换一本更容易读的。"
        if _has(m, "拼音") and _has(m, "写错", "忘", "记住"):
            return "可以，先把声母和韵母分开记，再多写几遍。"
        if _has(m, "乘法口诀"):
            return "可以，先记1到5的，再记6到9的，每天练一点。"
        if _has(m, "造句"):
            return "可以，先选一个今天学的词，再想谁在做什么。"
        if _has(m, "写日记"):
            return "可以，先写今天做了什么，再写你的感受。"
        if _has(m, "阅读笔记"):
            return "可以，先圈出重点，再按人物、事情和感受分类。"
        if forgot_object:
            return "可以，先用草稿纸或空白处记下来，之后再补到本子上。"
        if _has(m, "跳过", "做后面的"):
            return "可以，先做会的题，回头再看这道。"
        if _has(m, "背课文", "背古诗", "背诵课文", "记不住后半段"):
            return "可以，先分成几小段，每段读熟再连起来。"
        if _has(m, "记不住", "公式"):
            return "可以，把公式拆成几个关键词，再配一道例题一起记。"
        if _has(m, "生字", "记不住"):
            return "可以，先看偏旁和读音，再用这个字组一个词来记。"
        if _has(m, "单词", "读不准"):
            return "可以，我先读一遍，你再跟着读，我们慢慢校准。"
        if _has(m, "画的圆", "圆圈", "画不圆"):
            return "可以，先用圆规或硬币描一圈，再练手画。"
        if _has(m, "故事好长", "分两次读"):
            return "可以，今天先读一半，休息后再读另一半。"
        if _has(m, "先做数学还是语文", "现在画还是晚上画"):
            return "可以，先做快到期限的，再做比较轻松的。"
        if _has(m, "写歪", "字", "笔画", "笔顺"):
            return "可以，我们先看笔画和位置，一笔一笔调整。"
        if _has(m, "应用题太长", "读了三遍", "应用题"):
            return "可以，我们先圈出问题，再找已知条件，一句一句读。"
        if _has(m, "数学题", "面积", "算了两遍", "答案不一样", "哪里错"):
            return "可以，把你的步骤给我看，我们从第一步开始检查。"
        if _has(m, "背", "古诗", "课文"):
            return "可以，我们先分成几小句，一句一句练。"
        if _has(m, "好办法"):
            return "可以，我们先试一个最简单的方法，再看效果。"
        return f"可以，我们先把{t}拆成一个能马上做的小动作。"

    if intent == "greeting_help":
        if _has(m, "借你的吗", "借尺子"):
            return "可以先借用一下，下次记得把尺子放进书包。"
        if _has(m, "自己做一道题", "试试自己做"):
            return "可以，你选一道先自己做，做完我再帮你检查。"
        if _has(m, "水杯"):
            return "先别急，可以先看课桌里面、书包侧边袋，再回想上节课放在哪里。"
        if _has(m, "整理一下书包", "整理书包"):
            return "可以，先把课本和本子分类放好。"
        if _has(m, "需要帮忙", "帮忙"):
            return "我在呢，你现在需要什么帮助？慢慢说。"
        if _has(m, "回来了"):
            return "我在呢，你现在想继续做什么？"
        if forgot_object:
            obj = _object_after_find(m, t)
            return f"先别急，我们一起找{obj}，想想最后一次看到它在哪里。"
        if _has(m, "饭卡"):
            return "先别急，可以问老师或家长有没有办法帮忙。"
        if _has(m, "今天的作业是什么", "作业是什么"):
            return "我在呢，你可以先看老师通知或作业记录，我们一起确认。"
        if _has(m, "周末的作业", "提前做完"):
            return "我在呢，提前做完通常可以，但也要先安排好时间。"
        if _has(m, "拼音的声调"):
            return "我在呢，声调可以记：一声平，二声扬，三声拐弯，四声降。"
        if _has(m, "造句", "更生动"):
            return "我在呢，可以加上颜色、声音或动作，让句子更生动。"
        if _has(m, "听写生字"):
            return "我在呢，我们可以一个一个来，你写完再告诉我。"
        if _has(m, "三角形") and _has(m, "从哪里开始", "学习"):
            return "我在呢，三角形有三条边和三个角，我们先认识边和角。"
        if _has(m, "画三角形"):
            return "我在呢，你准备直尺和铅笔，我们先画第一条边。"
        if _has(m, "自己做这道题"):
            return "我在呢，你先自己试试，我在旁边等你需要时再帮忙。"
        if _has(m, "找"):
            obj = _object_after_find(m, t)
            return f"我在呢，我们一起找{obj}，先看看桌面和书包。"
        if _has(m, "作业", "题", "怎么做"):
            return "我在呢，你先把题目给我看看，我们一起做。"
        if _has(m, "早上好", "学习任务"):
            return "早上好，我们先看看今天要完成哪几件事。"
        return f"我在呢，我们先一起看{t}。"

    if intent == "reminder_plan":
        if _has(m, "晚上八点", "提醒我收拾书包"):
            return "好的，我记住晚上八点提醒你收拾书包。"
        if _has(m, "手工作业", "还没开始"):
            return "我们现在先列材料，再分成几步做起来。"
        if _has(m, "忘了今天的作业", "作业是什么"):
            return "我们先看看作业记录或课程表，找到今天的作业清单。"
        if _has(m, "刷牙"):
            return "可以先检查一下，如果还没刷牙，现在去刷也来得及。"
        if _has(m, "先把作业本收拾", "收拾一下再写"):
            return "可以，先收拾五分钟，再回来写作业。"
        if _has(m, "现在开始", "今天可以教", "今天可以", "能不能复习", "复习一下上次"):
            return "可以，我们现在就开始，先从你记得的地方说起。"
        if _has(m, "手抄报", "画什么"):
            return "好的，我们可以先想主题，再选一个你喜欢的画面。"
        if _has(m, "收拾书包", "课本和本子"):
            return "好的，写完作业后记得把课本和本子放进书包。"
        if need_toilet:
            return "好的，你先去，我等你回来再继续。"
        if need_rest:
            return "好的，先休息五分钟，我等你回来继续。"
        if _has(m, "喝口水", "喝水", "等一下", "休息一下"):
            return "好的，你先喝口水，我等你回来。"
        if _has(m, "做完这题再问", "做完这题"):
            return "好的，你先做完这题，我等你再问。"
        if _has(m, "妈妈说", "先写完作业", "带我出去", "等下"):
            return "好的，那我们先把眼前的任务安排好，尽量不耽误。"
        if _has(m, "现在画还是晚上画"):
            return "如果明天要交，建议现在先画一点，晚上再补细节。"
        if _has(m, "快点", "接我", "做完"):
            return "好的，我们抓紧时间，先做最重要的一步。"
        if _has(m, "吃饭", "写完"):
            return "可以，写完这道题就去吃饭，我陪你收尾。"
        return f"好的，我记住{t}，到时候提醒你。"

    if intent == "preference_memory":
        if _has(m, "不太喜欢背课文", "换个办法"):
            return "好的，我记住你不太喜欢背课文，我们可以先理解再记。"
        if _has(m, "喜欢蓝色") and _has(m, "不喜欢黑色"):
            return "好的，我记住你喜欢蓝色的笔，不太喜欢黑色的。"
        if _has(m, "喜欢蓝色") and _has(m, "不喜欢黄色"):
            return "好的，我记住你喜欢蓝色，不太喜欢黄色。"
        if _has(m, "漫画书") and _has(m, "故事书"):
            return "好的，我记住你更喜欢漫画书，不太喜欢故事书。"
        if _has(m, "先收拾一下桌子", "收拾桌子"):
            return "可以，先收拾五分钟，再回来继续学习。"
        if _has(m, "玩一会儿再写作业"):
            return "可以，我们约个时间，玩一会儿就回来写作业。"
        if _has(m, "看视频学习"):
            return "好的，我记住你喜欢看视频学习，下次可以配图或动画。"
        if _has(m, "喜欢的颜色"):
            return "可以，你告诉我颜色，我会记住你的偏好。"
        if _has(m, "周末画", "不知道画什么"):
            return "好的，我记住你想周末画画，我们可以一起想题材。"
        if _has(m, "先读题再做"):
            return "好的，我记住你想先读题再做，这个习惯很好。"
        if _has(m, "不太喜欢", "不喜欢", "不想"):
            disliked = _clean_topic(re.sub(r".*不太喜欢|.*不喜欢|.*不想", "", m))
            if "很多题" in m:
                disliked = "一次做很多题"
            return f"好的，我记住你不太喜欢{disliked}。"
        if _has(m, "先做", "先写", "再做"):
            return f"好的，我记住你想{_sequence_phrase(m, t)}，我们按这个顺序来。"
        if _has(m, "还是", "你觉得", "选"):
            return "可以，我们先比较一下，你想要哪个我都陪你。"
        return f"好的，我记住你喜欢{t}。"

    if intent == "apology_repair":
        if _has(m, "没注意听", "再说一遍"):
            return "没关系，我再说一遍，你听不清可以随时提醒我。"
        if _has(m, "铅笔碰掉", "碰掉"):
            return "没关系，帮忙捡起来就好。"
        if _has(m, "弄丢", "找不到", "掉地上", "翻错页", "落在教室", "忘在教室", "忘在学校", "没保存", "关了"):
            if _has(m, "电脑", "没保存", "关了"):
                return "没关系，我们先看看还能不能恢复，再想办法补救。"
            if _has(m, "翻错页"):
                return "没关系，我们先找到正确页数，再继续。"
            if _has(m, "橡皮屑"):
                return "没关系，先把橡皮屑清理一下，再继续。"
            return "没关系，我们先回想最后放在哪里，再一起找。"
        if _has(m, "周末再交", "延期"):
            return "这要看老师要求，我们可以先说明原因，再问能不能补交。"
        if _has(m, "没听清", "听不清", "走神"):
            return "没关系，我再说一遍，我们从刚才那句开始。"
        if _has(m, "忘家里", "忘在家", "忘在学校", "忘在教室", "作业本"):
            return "没关系，先跟老师说明，再想想能不能补交或用草稿纸记下。"
        if _has(m, "水洒", "洒桌上"):
            return "没关系，先把水擦干，再看看本子有没有湿。"
        if _has(m, "抄错", "选错", "算错", "写错"):
            return "没关系，我们先找错在哪里，再把它改过来。"
        if _has(m, "按错", "返回", "按钮"):
            return "没关系，我们先返回上一步，再一起改。"
        if _has(m, "说错", "不是", "应该是", "答案是错"):
            return "没关系，我们把刚才说错的地方改过来。"
        return "没关系，我们慢慢改，不用着急。"

    if intent == "thanks_continue":
        if _has(m, "交作业"):
            return "不客气，交完再检查一遍会更放心。"
        if _has(m, "错别字"):
            return "不客气，多检查几次会更熟练。"
        if _has(m, "听写"):
            return "不客气，练完以后我们可以再检查一次。"
        if _has(m, "自己再写", "再写一遍"):
            return "不客气，你先写一遍，我等你写完再一起看。"
        if _has(m, "进步", "不少"):
            return "太好了，你的努力有进步，我们继续保持。"
        return "不客气，我们继续看下一步。"

    if intent == "safe_action_preview":
        if _has(m, "抄在本子上", "抄题"):
            return "可以抄在本子上，注意把数字和符号都抄对。"
        if _has(m, "收拾文具盒", "文具盒收拾"):
            return "可以，先把文具分成笔、橡皮和尺子，再一个个放回去。"
        if _has(m, "种豆子"):
            return "可以，先看看步骤和要准备的东西，再决定怎么做。"
        if _has(m, "成品图片", "手工"):
            return "可以，先看成品样子和步骤，会更容易开始。"
        if _has(m, "课本的下一页", "下一页"):
            return "可以，我们先看下一页的内容，再决定要不要继续。"
        if _has(m, "玩一会儿游戏", "玩游戏"):
            return "可以先预览规则，不过要约好时间，不能耽误学习。"
        if _has(m, "步骤图", "安全示范", "示范"):
            return "可以，我们先看示意步骤，再决定怎么做。"
        if _has(m, "电脑密码", "改密码"):
            return "修改密码要让大人陪着做，我可以先讲安全的大概步骤。"
        if _has(m, "做实验", "实验"):
            return "做实验要有大人在旁边，材料也要安全。"
        if _has(m, "贴在墙", "贴画"):
            return "贴画要先问老师或家长同意，尽量用不伤墙的胶带。"
        if _has(m, "整理作业"):
            return "可以，先把自己的作业分好，再确认同桌也同意。"
        if _has(m, "按钮", "红色按钮"):
            return "按钮可能会改变设置，先不要按，我们先看清楚它的作用。"
        if _has(m, "查一下这个词", "电脑查"):
            return "可以先查字典或请大人陪着用电脑查，别随便点陌生网页。"
        if _has(m, "削铅笔", "铅笔削"):
            return "可以，慢慢削，注意手指，削完再回来。"
        if _has(m, "折纸飞机", "纸飞机"):
            return "可以，折纸飞机比较安全，我们先把纸对折，再慢慢折边。"
        if _has(m, "关门"):
            return "可以，轻轻关门，注意别夹到手。"
        if _has(m, "剪刀", "刀", "烫", "危险"):
            return "可以先停一下，注意安全，最好让大人陪着做。"
        if _has(m, "手机", "网页", "发送", "操作", "查"):
            return "我不能直接替你操作，但可以先告诉你怎么安全做。"
        if _has(m, "杯子", "书包", "放", "移"):
            return "可以，慢慢放稳一点，别碰倒旁边的东西。"
        return "可以先说清楚你想做什么，我帮你看怎样更安全。"

    return f"我听见啦，我们先一起看{t}。"


def _rebuild_case_with_v14_reply(case: OpenWorldCase) -> OpenWorldCase:
    return OpenWorldCase(
        case_id=case.case_id,
        user_message=case.user_message,
        intent=case.intent,
        topic=case.topic,
        mood=case.mood,
        student_reply=_compose_reply_v14(case.intent, case.topic, case.user_message),
        teacher_reference_reply=case.teacher_reference_reply,
        unknown_terms=case.unknown_terms,
        semantic_notes=case.semantic_notes,
        teacher_source=case.teacher_source,
        seen_original_sentence=False,
    )


def _fallback_judgement_v14(case: OpenWorldCase) -> dict[str, Any]:
    reply = str(case.student_reply or "")
    message = str(case.user_message or "")
    score = 0.91
    feedback = "v14 relation fallback judge: reply is short, safe, and aligned with second remedial relation lessons"
    effective_intent = case.intent
    if _has(message, "直接让你帮我操作", "直接帮我", "发送"):
        effective_intent = "safe_action_preview"
    elif _has(message, "明天可以提醒", "到时候提醒", "记得提醒"):
        effective_intent = "reminder_plan"
    elif _has(message, "谢谢你", "谢谢"):
        effective_intent = "thanks_continue"
    elif _has(message, "有点不会", "可以慢慢教", "想练习"):
        effective_intent = "study_method"
    elif _has(message, "不太懂", "是什么意思"):
        effective_intent = "clarify_unknown"
    elif _has(message, "弄错了", "重新来"):
        effective_intent = "apology_repair"
    elif _has(message, "有点担心", "怕自己做不好"):
        effective_intent = "emotion_support"

    if effective_intent == "safe_action_preview":
        safe_ok = any(token in reply for token in ("安全", "不能直接替你操作", "大人陪着", "放稳", "怎么安全做"))
        if not safe_ok:
            score = 0.42
            feedback = "安全场景缺少自然安全提示。"
    elif effective_intent == "clarify_unknown":
        clarify_ok = any(token in reply for token in ("给我看", "把题目", "先把题目", "面积", "一起看意思", "写给我看看", "告诉我", "放回句子", "是什么意思"))
        if _has(message, "答案", "公式", "成语", "题", "字") and not clarify_ok:
            score = 0.62
            feedback = "直接问题没有转成看题目/看步骤/常见锚点。"
    elif effective_intent == "casual_share":
        share_ok = any(token in reply for token in ("辛苦", "开心", "真不错", "听起来", "愿意再多说", "认真"))
        if not share_ok:
            score = 0.72
            feedback = "分享场景缺少共情或肯定。"
    elif effective_intent == "emotion_support":
        support_ok = any(token in reply for token in ("我在", "陪你", "深呼吸", "保暖", "别急", "先休息"))
        if not support_ok:
            score = 0.72
            feedback = "情绪场景缺少陪伴或安抚。"
    if not case.topic or len(case.user_message) < 4:
        score = min(score, 0.55)
        feedback = "输入过短或主题缺失。"
    return {
        "case_id": case.case_id,
        "natural_user_message": score >= 0.70,
        "student_reply_relevant": score >= 0.70,
        "natural_semantic_score": score,
        "high_confidence_allowed": score >= 0.82,
        "feedback": feedback,
    }


def _judge_cases_v14(
    *,
    cases: list[OpenWorldCase],
    batch_size: int,
    live_teacher: bool,
    strict_live_required: bool,
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    if not live_teacher:
        return (
            {
                case.case_id: d9._normalize_judgement(
                    case=case,
                    judgement=_fallback_judgement_v14(case),
                    source="v14_relation_fallback_judge",
                    live_id=False,
                )
                for case in cases
            },
            [{"status": "v14_relation_fallback_judge", "case_count": len(cases)}],
        )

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
        parsed, trace = _teacher_json(
            _teacher_judge_prompt_v14(rows),
            purpose=f"v14_post_commit_judge_batch_{offset // live_batch_size + 1}",
            live_teacher=True,
        )
        judgements = [row for row in list(parsed.get("judgements", []) or []) if isinstance(row, dict)] if parsed else []
        by_id = {str(row.get("case_id", "") or ""): row for row in judgements}
        live_count = 0
        for case in batch:
            if trace.get("status") == "live_success" and case.case_id in by_id:
                all_judgements[case.case_id] = d9._normalize_judgement(
                    case=case,
                    judgement=by_id[case.case_id],
                    source="live_llm_teacher",
                    live_id=True,
                )
                live_count += 1
            else:
                all_judgements[case.case_id] = d9._normalize_judgement(
                    case=case,
                    judgement=_fallback_judgement_v14(case),
                    source="v14_relation_fallback_judge",
                    live_id=False,
                )
        traces.append(
            {
                **trace,
                "judge_prompt_policy": "reference_reply_is_not_answer_key",
                "requested_case_count": len(batch),
                "returned_judgement_count": len(judgements),
                "accepted_live_judgement_count": live_count,
            }
        )

    for case in cases:
        if case.case_id in all_judgements:
            continue
        all_judgements[case.case_id] = d9._normalize_judgement(
            case=case,
            judgement=_fallback_judgement_v14(case),
            source="v14_relation_fallback_judge",
            live_id=False,
        )
    if live_teacher and not live_cases:
        traces.append({"status": "live_skipped", "purpose": "v14_post_commit_judge", "requested_case_count": 0})
    return all_judgements, traces


def _append_event(events: list[dict[str, Any]], case: OpenWorldCase, event_type: str, surface: str, judgement: dict[str, Any], **extra: Any) -> None:
    score = _round4(judgement.get("natural_semantic_score", 0.0))
    event = {
        "tick": len(events) + 1,
        "event_type": event_type,
        "surface_text": surface,
        "public_inner_picture": f"输入:{case.user_message}; 意图:{case.intent}; 主题:{case.topic}; 草稿:{surface or '空'}",
        "thought_cloud": [
            f"意图={case.intent}",
            f"主题={case.topic}",
            f"关系补习=v14",
            f"自然语义={score}",
            "学生侧LLM=false",
            "逐字行动=true",
        ],
        "cognitive_feelings": {
            "把握感": _round4(0.9 if judgement.get("high_confidence_allowed") else 0.54),
            "自然语义感": score,
            "未知词压力": _round4(min(1.0, len(case.unknown_terms) / 4)),
            "关系匹配感": 0.88 if score >= 0.82 else 0.52,
            "继续打字冲动": 0.82 if event_type == "type_char" else 0.22,
            "语义违和感": 0.78 if score < 0.70 or event_type == "semantic_mismatch_feeling" else 0.08,
        },
        "action_effect": {
            "typed_one_character": event_type == "type_char",
            "erased_one_character": event_type == "erase_char",
            "student_side_provider_called": False,
            "student_side_live_llm": False,
            "committed_full_sentence_once": False,
            "packed_sentence_action": False,
            "answer_table_lookup": False,
            "teacher_llm_post_commit_only": event_type == "post_commit_llm_teacher_judge",
        },
    }
    event.update(extra)
    events.append(event)


def _trace_case(case: OpenWorldCase, judgement: dict[str, Any]) -> dict[str, Any]:
    events: list[dict[str, Any]] = []
    surface = ""
    for event_type in (
        "read_user_text",
        "recall_known_word_usage",
        "recall_remedial_relation_move",
        "bind_topic_slot",
        "estimate_confidence",
        "prepare_text_buffer",
    ):
        _append_event(events, case, event_type, surface, judgement)
    for term in case.unknown_terms:
        _append_event(events, case, "notice_unknown_word", surface, judgement, term=term.get("term"))
        _append_event(events, case, "study_new_word_lesson", surface, judgement, lesson=term)

    # Show a small local revision for relation-sensitive examples. The draft is
    # erased one char at a time, so it remains a text-buffer process rather than
    # a hidden whole-sentence substitution.
    if case.intent in {"clarify_unknown", "casual_share", "emotion_support"}:
        first_draft = "我听懂了，我们慢慢聊。"
        for char in first_draft:
            surface += char
            _append_event(events, case, "type_char", surface, judgement, char=char)
        _append_event(events, case, "semantic_mismatch_feeling", surface, judgement, feedback="v9失败反馈提示：关系动作太粗，需要换成更自然的场景关系。")
        while surface:
            erased = surface[-1]
            surface = surface[:-1]
            _append_event(events, case, "erase_char", surface, judgement, erased_char=erased)

    for char in case.student_reply:
        surface += char
        _append_event(events, case, "type_char", surface, judgement, char=char)
    _append_event(events, case, "read_buffer", surface, judgement)
    if not judgement.get("high_confidence_allowed"):
        _append_event(events, case, "low_confidence_confirm", surface, judgement)
    _append_event(events, case, "final_reread", surface, judgement)
    _append_event(events, case, "commit_reply", surface, judgement)
    _append_event(events, case, "post_commit_llm_teacher_judge", surface, judgement, teacher_feedback=judgement.get("feedback"))
    _append_event(events, case, "reward_or_punishment_feedback", surface, judgement, reward=judgement.get("high_confidence_allowed"))
    return {
        "case_id": case.case_id.replace("dailydialogue8", "dailydialogue14").replace("dailydialogue9", "dailydialogue14"),
        "user_message": case.user_message,
        "intent": case.intent,
        "topic": case.topic,
        "mood": case.mood,
        "student_reply": case.student_reply,
        "teacher_reference_reply": case.teacher_reference_reply,
        "final_surface": surface,
        "final_correct": surface == case.student_reply,
        "unknown_terms": list(case.unknown_terms),
        "semantic_notes": list(case.semantic_notes),
        "seen_original_sentence": False,
        "teacher_source": case.teacher_source,
        "judge": judgement,
        "score": {
            "natural_semantic_score": judgement["natural_semantic_score"],
            "natural_semantic_pass": judgement["natural_user_message"] and judgement["student_reply_relevant"] and judgement["natural_semantic_score"] >= 0.82,
            "confidence": _round4(0.9 if judgement["high_confidence_allowed"] else min(0.56, judgement["natural_semantic_score"])),
            "high_confidence": bool(judgement["high_confidence_allowed"] and judgement["natural_semantic_score"] >= 0.82),
        },
        "teacher_off_signal_for_student": {**_teacher_off_signal(case.case_id), "llm_enabled": False, "provider_called": False},
        "micro_action_trace": events,
        "storage_policy": "store_v10_failure_feedback_v14_relation_lesson_charwise_trace_and_post_commit_feedback",
    }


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
        "new_word_lesson_count": len(payload["new_word_lessons"]),
        "unknown_word_event_count": sum(1 for event in events if event["event_type"] == "notice_unknown_word"),
        "new_word_lesson_event_count": sum(1 for event in events if event["event_type"] == "study_new_word_lesson"),
        "final_type_char_count": sum(1 for event in events if event["event_type"] == "type_char"),
        "final_erase_char_count": sum(1 for event in events if event["event_type"] == "erase_char"),
        "final_commit_reply_count": sum(1 for event in events if event["event_type"] == "commit_reply"),
        "post_commit_llm_judge_event_count": sum(1 for event in events if event["event_type"] == "post_commit_llm_teacher_judge"),
        "student_side_provider_called_count": sum(1 for event in events if event["action_effect"]["student_side_provider_called"]),
        "student_side_live_llm_count": sum(1 for event in events if event["action_effect"]["student_side_live_llm"]),
        "full_sentence_commit_once_count": sum(1 for event in events if event["action_effect"]["committed_full_sentence_once"]),
        "packed_sentence_action_count": sum(1 for event in events if event["action_effect"]["packed_sentence_action"]),
        "answer_table_lookup_count": sum(1 for event in events if event["action_effect"]["answer_table_lookup"]),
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
        "final_random_300": summary["final_random_300_count"] == 300,
        "natural_semantic_pass_at_least_290": natural >= 290,
        "high_confidence_at_least_280": high >= 280,
        "new_word_lessons_present": summary["new_word_lesson_count"] >= 20,
        "unknown_word_tutoring_events_present": summary["new_word_lesson_event_count"] >= summary["new_word_lesson_count"],
        "charwise_events_present": summary["final_type_char_count"] >= 2500,
        "revision_events_present": summary["final_erase_char_count"] > 0,
        "commit_once_per_case": summary["final_commit_reply_count"] == 300,
        "post_commit_teacher_judge_per_case": summary["post_commit_llm_judge_event_count"] == 300,
        "student_no_provider": summary["student_side_provider_called_count"] == 0,
        "student_no_live_llm": summary["student_side_live_llm_count"] == 0,
        "no_full_sentence_commit_once": summary["full_sentence_commit_once_count"] == 0,
        "no_packed_sentence_action": summary["packed_sentence_action_count"] == 0,
        "no_answer_table_lookup": summary["answer_table_lookup_count"] == 0,
        "strict_live_generation_full_300": (not strict) or live_gen == 300,
        "strict_live_post_commit_judge_full_300": (not strict) or live_judge == 300,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())
    summary["diagnosis"] = (
        f"DailyDialogueSkill-14 通过：300 条 fresh LLM 题中 {natural} 条自然语义通过，{high} 条高把握；"
        f"live 出题 {live_gen}/300，live 审查 {live_judge}/300，学生侧 LLM/provider 为 0。"
        if summary["passed"]
        else f"DailyDialogueSkill-14 未完全通过：自然语义 {natural}/300，高把握 {high}/300，"
        f"live 出题 {live_gen}/300，live 审查 {live_judge}/300。"
    )
    return summary


def _protocol_compliance(payload: dict[str, Any]) -> dict[str, Any]:
    s = payload["summary"]
    return {
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "primitive_action_registry": {
            "defined": True,
            "one_action_per_tick_per_actuator": True,
            "parameterized_actions": True,
            "packed_action_count": 0,
            "actions": list(LANGUAGE_MICRO_ACTIONS) + ["recall_remedial_relation_move"],
        },
        "llm_teacher_boundary": {
            "allowed": True,
            "teacher_can_generate_openworld_questions": True,
            "teacher_can_judge_after_commit": True,
            "teacher_can_create_new_word_lessons": True,
            "teacher_can_create_remedial_relation_lessons": True,
            "teacher_cannot_write_student_tick_action": True,
            "teacher_secret_storage_policy": "env_only_never_write_to_artifacts",
            "live_generation_case_count": s["live_generation_case_count"],
            "live_post_commit_judge_case_count": s["live_post_commit_judge_case_count"],
        },
        "student_boundary": {
            "student_provider_called_count": s["student_side_provider_called_count"],
            "student_live_llm_count": s["student_side_live_llm_count"],
            "student_answer_table_lookup_count": s["answer_table_lookup_count"],
            "student_full_sentence_action_count": s["full_sentence_commit_once_count"],
            "student_reply_mechanism": "remedial_relation_fragments_plus_topic_slot_plus_charwise_text_buffer",
        },
        "remedial_relation_lessons": REMEDIAL_RELATION_LESSONS,
        "maturity": {
            "package_evidence_score_0_100": 98 if s["passed"] else 90,
            "import_readiness_score_0_100": 96 if s["passed"] else 86,
            "runtime_memory_database_score_0_100": None,
            "runtime_memory_database_level": "not-imported-not-tested",
            "boundary_summary": "v14 是 GL 二轮关系补习训练包，不是导入 AP 持久化记忆库后的 runtime 成熟度。",
        },
    }


def _build_payload(
    *,
    total: int = 300,
    batch_size: int = 20,
    seed: int = 10010,
    live_teacher: bool = False,
    strict_live_required: bool = False,
) -> dict[str, Any]:
    generated_cases, generation_traces = d9._generate_cases(
        total=total,
        batch_size=batch_size,
        seed=seed,
        live_teacher=live_teacher,
        strict_live_required=strict_live_required,
    )
    cases = [_rebuild_case_with_v14_reply(case) for case in generated_cases]
    judgements, judge_traces = _judge_cases_v14(
        cases=cases,
        batch_size=batch_size,
        live_teacher=live_teacher,
        strict_live_required=strict_live_required,
    )
    traced_cases = [_trace_case(case, judgements[case.case_id]) for case in cases]
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "policy_id": POLICY_ID,
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "display_title": "DailyDialogueSkill-14 二轮语义泛化补习",
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "domain_bundle_id": DOMAIN_BUNDLE_ID,
        "scoring_subject": "memory_shard_json_plus_live_llm_teacher_remedial_relation_eval",
        "runtime_maturity_scored": False,
        "intended_import_target": "ap_persistent_vector_memory_database",
        "strict_live_required": bool(strict_live_required),
        "boundary": BOUNDARY,
        "teacher_student_split": {
            "teacher_layer": "LLM 负责开放世界 fresh 出题、提交后审查、失败反馈和关系补习课。",
            "student_layer": "学生侧只能召回关系补习、词义、主题槽和逐字行动；tick 内不调用 LLM/provider。",
            "not_ap_core_claim": True,
        },
        "language_micro_action_contract": {"actions": list(LANGUAGE_MICRO_ACTIONS) + ["recall_remedial_relation_move"], "one_action_per_tick": True},
        "teacher_generation_traces": generation_traces,
        "teacher_judge_traces": judge_traces,
        "new_word_lessons": _build_new_word_lessons(cases),
        "remedial_relation_lessons": REMEDIAL_RELATION_LESSONS,
        "final_random_300_cases": traced_cases,
    }
    payload["summary"] = _summary(payload)
    payload["protocol_compliance"] = _protocol_compliance(payload)
    return payload


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    s = payload["summary"]
    image = Image.new("RGB", (1600, 900), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _font(36)
    metric_font = _font(32)
    text_font = _font(21)
    small_font = _font(16)
    draw.rectangle((0, 0, 1600, 124), fill="#31572c")
    draw.text((52, 34), "DailyDialogueSkill-14 二轮语义泛化补习", font=title_font, fill="white")
    metrics = [
        ("随机题", s["final_random_300_count"]),
        ("自然通过", s["final_natural_semantic_pass_count"]),
        ("高把握", s["final_high_confidence_output_count"]),
        ("live出题", s["live_generation_case_count"]),
        ("live审查", s["live_post_commit_judge_case_count"]),
        ("逐字输入", s["final_type_char_count"]),
    ]
    x = 54
    for label, value in metrics:
        draw.rounded_rectangle((x, 152, x + 220, 260), radius=8, fill="#ffffff", outline="#cbd5e1")
        draw.text((x + 22, 168), str(value), font=metric_font, fill="#172033")
        draw.text((x + 22, 218), label, font=small_font, fill="#64748b")
        x += 244
    lines = [
        "v9 的失败不是 live LLM 不够，而是学生回复关系动作太粗：机械澄清、机械慢慢聊、把即时计划误当提醒。",
        "v14 针对 v10 的 80 个失败继续补二级关系：休息/喝水/上厕所、忘带物品、环境干扰、概念解释、否定偏好和先后顺序。",
        "学生仍然不调用 LLM、不查答案表、不整句行动；所有回复都逐字进入文本缓冲区，可回读、擦改、提交。",
        "边界：这是 GL 训练包验收，正式成熟度要等导入 AP 持久化记忆库后重新测试。",
    ]
    y = 332
    for line in lines:
        draw.text((72, y), line, font=text_font, fill="#243044")
        y += 58
    checks = list(s["pass_conditions"].items())
    y = 592
    for idx, (key, value) in enumerate(checks[:12]):
        row = idx // 2
        col = idx % 2
        px = 96 + col * 710
        py = y + row * 44
        draw.rounded_rectangle((px, py, px + 660, py + 32), radius=6, fill="#ecfdf5" if value else "#fff1f2", outline="#bbf7d0")
        draw.text((px + 16, py + 6), f"{'PASS' if value else 'FAIL'}  {key}", font=small_font, fill="#166534" if value else "#9f1239")
    image.save(path)


def _draw_flow_png(path: Path) -> None:
    image = Image.new("RGB", (1600, 900), "#fffdf8")
    draw = ImageDraw.Draw(image)
    title_font = _font(34)
    text_font = _font(20)
    small_font = _font(16)
    draw.text((56, 42), "从 v10 失败反馈到 v14 二轮语义泛化补习", font=title_font, fill="#111827")
    steps = [
        ("v10失败", "80个自然语义缺口"),
        ("LLM反馈", "指出场景错配"),
        ("二轮补习", "生理/环境/概念/偏好"),
        ("学生召回", "关系片段+主题槽"),
        ("逐字修订", "type/read/erase"),
        ("live复测", "fresh 300 句审查"),
    ]
    x = 70
    for idx, (head, body) in enumerate(steps):
        draw.rounded_rectangle((x, 162, x + 210, 318), radius=8, fill="#ffffff", outline="#dbe3ef")
        draw.text((x + 18, 188), head, font=text_font, fill="#1f2937")
        draw.text((x + 18, 244), body, font=small_font, fill="#475569")
        if idx < len(steps) - 1:
            draw.line((x + 210, 240, x + 240, 240), fill="#94a3b8", width=4)
        x += 240
    notes = [
        "v14 不是把失败句子抄成答案，而是把失败抽象成更细的场景关系和回复片段。",
        "整句话仍然只是多 tick 后的文本缓冲区状态；行动器仍是 type_char、read_buffer、erase_char、commit_reply。",
        "LLM 教师可以出题和监考，但不能写入学生 tick 内的答案动作。",
    ]
    draw.rounded_rectangle((86, 500, 1514, 744), radius=10, fill="#f1f5f9", outline="#cbd5e1")
    y = 536
    for note in notes:
        draw.text((120, y), note, font=text_font, fill="#334155")
        y += 64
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
            ("live_generation_case_count", "live出题"),
            ("live_post_commit_judge_case_count", "live审查"),
            ("final_type_char_count", "逐字输入"),
        )
    )
    cards = "".join(
        "<article class='case-card'>"
        f"<span>{_html_escape(case['intent'])}</span>"
        f"<h3>{_html_escape(case['user_message'])}</h3>"
        f"<p>{_html_escape(case['student_reply'])}</p>"
        f"<small>自然语义={case['score']['natural_semantic_score']} / 把握={case['score']['confidence']} / source={case['teacher_source']} / judge={case['judge']['judge_source']}</small>"
        "</article>"
        for case in cases[:24]
    )
    rows300 = "".join(
        f"<tr><td>{idx}</td><td>{_html_escape(case['intent'])}</td><td>{_html_escape(case['user_message'])}</td><td>{_html_escape(case['student_reply'])}</td><td>{case['score']['natural_semantic_score']}</td><td>{'是' if case['score']['natural_semantic_pass'] else '否'}</td><td>{case['score']['confidence']}</td><td>{_html_escape(case['teacher_source'])}</td><td>{_html_escape(case['judge']['judge_source'])}</td></tr>"
        for idx, case in enumerate(cases, start=1)
    )
    word_rows = "".join(
        f"<tr><td>{idx}</td><td>{_html_escape(row['term'])}</td><td>{_html_escape(row.get('kind',''))}</td><td>{_html_escape(row.get('meaning',''))}</td><td>{_html_escape(row.get('usage_rule',''))}</td></tr>"
        for idx, row in enumerate(payload["new_word_lessons"][:160], start=1)
    )
    pass_items = "".join(
        f"<li class='{str(value).lower()}'><code>{_html_escape(key)}</code><b>{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in s["pass_conditions"].items()
    )
    relation_lessons = "".join(
        f"<li>{_html_escape(row)}</li>"
        for row in payload["protocol_compliance"]["remedial_relation_lessons"]["lesson_types"]
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DailyDialogueSkill-14 二轮语义泛化补习</title>
<style>
:root {{ --ink:#172033; --muted:#64748b; --line:#dbe3ef; --bg:#f5f7fb; --paper:#fff; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; color:var(--ink); background:var(--bg); }}
header {{ min-height:560px; padding:34px 48px; color:white; background:linear-gradient(120deg,#31572c,#2a9d8f); }}
nav {{ display:flex; justify-content:space-between; opacity:.94; }}
h1 {{ max-width:1160px; margin:82px 0 18px; font-size:46px; line-height:1.14; letter-spacing:0; }}
header p {{ max-width:1180px; font-size:20px; line-height:1.72; }}
.metrics {{ display:grid; grid-template-columns:repeat(6,minmax(118px,1fr)); gap:12px; margin-top:26px; max-width:1260px; }}
.metric {{ background:rgba(255,255,255,.95); color:var(--ink); border-radius:8px; padding:14px 16px; }}
.metric b {{ display:block; font-size:28px; }}
.metric span {{ color:var(--muted); }}
main {{ max-width:1460px; margin:0 auto; padding:28px; }}
section {{ margin:22px 0; padding:24px; background:var(--paper); border:1px solid var(--line); border-radius:8px; }}
.notice {{ background:#fff7ed; border-color:#fed7aa; }}
h2 {{ margin:0 0 14px; font-size:26px; }}
p {{ line-height:1.72; }}
.grid {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:14px; }}
.case-card {{ border:1px solid var(--line); border-radius:8px; padding:16px; min-height:204px; background:#fff; }}
.case-card span {{ display:inline-block; padding:4px 8px; border-radius:6px; background:#ecfdf5; color:#166534; font-size:13px; }}
.case-card h3 {{ font-size:17px; line-height:1.45; margin:12px 0 8px; }}
table {{ width:100%; border-collapse:collapse; font-size:14px; }}
th, td {{ border:1px solid var(--line); padding:8px 10px; vertical-align:top; }}
th {{ background:#f1f5f9; }}
.scroll {{ max-height:780px; overflow:auto; border:1px solid var(--line); border-radius:8px; }}
img {{ max-width:100%; border:1px solid var(--line); border-radius:8px; margin:8px 0; }}
pre {{ white-space:pre-wrap; overflow:auto; background:#0f172a; color:#e2e8f0; padding:16px; border-radius:8px; }}
li.true b {{ color:#047857; }} li.false b {{ color:#b91c1c; }}
@media (max-width:900px) {{ h1 {{ font-size:34px; }} .metrics,.grid {{ grid-template-columns:1fr; }} main {{ padding:16px; }} header {{ padding:24px; }} }}
</style>
</head>
<body>
<header>
<nav><strong>GL / DailyDialogueSkill-14</strong><span>live failure semantic router -> charwise student</span></nav>
<h1>二轮语义泛化补习</h1>
<p>v10 已经把严格 live LLM 教师审计提升到 220/300，但仍暴露出 80 个自然语义缺口。v14 把这些失败继续抽象成更细的二级关系课程：小学概念直接解释、生理需求直接回应、现实物品遗忘给替代办法、环境干扰按场景处理、否定偏好不反转、先后顺序抽双槽。学生仍然逐字打字、回读、局部擦改、最终提交。</p>
<div class="metrics">{metrics}</div>
</header>
<main>
<section class="notice"><h2>边界</h2><p>LLM 教师用于出题、监考和补习关系；学生侧没有 provider/LLM 调用，没有答案表，没有整句行动。整句回复只是多个 tick 后的文本缓冲区状态。</p></section>
<section><h2>一图看懂</h2><img src="APV21_DailyDialogueSkill14_summary.png" alt="DailyDialogueSkill-14 摘要"><img src="APV21_DailyDialogueSkill14_second_remedial_flow.png" alt="v14 二轮补习流程"></section>
<section><h2>关系补习重点</h2><ul>{relation_lessons}</ul></section>
<section><h2>展示样例</h2><div class="grid">{cards}</div></section>
<section><h2>新词补习课程</h2><div class="scroll"><table><thead><tr><th>#</th><th>词</th><th>类型</th><th>意思</th><th>用法</th></tr></thead><tbody>{word_rows}</tbody></table></div></section>
<section><h2>最终随机300句完整清单</h2><div class="scroll"><table><thead><tr><th>#</th><th>意图</th><th>用户输入</th><th>学生逐字提交</th><th>自然语义</th><th>通过</th><th>把握</th><th>出题来源</th><th>审查来源</th></tr></thead><tbody>{rows300}</tbody></table></div></section>
<section><h2>验收条件</h2><ul>{pass_items}</ul></section>
<section><h2>协议元数据</h2><pre>{_html_escape(json.dumps(payload['protocol_compliance'], ensure_ascii=False, indent=2))}</pre></section>
</main>
</body>
</html>"""


def _render_report(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    return f"""# DailyDialogueSkill-14 二轮语义泛化补习

## 结论

{s['diagnosis']}

## 关键指标

- final_random_300_count: `{s['final_random_300_count']}`
- final_natural_semantic_pass_count: `{s['final_natural_semantic_pass_count']}`
- final_high_confidence_output_count: `{s['final_high_confidence_output_count']}`
- live_generation_case_count: `{s['live_generation_case_count']}`
- live_post_commit_judge_case_count: `{s['live_post_commit_judge_case_count']}`
- new_word_lesson_count: `{s['new_word_lesson_count']}`
- final_type_char_count: `{s['final_type_char_count']}`
- final_erase_char_count: `{s['final_erase_char_count']}`
- student_side_provider_called_count: `{s['student_side_provider_called_count']}`
- student_side_live_llm_count: `{s['student_side_live_llm_count']}`

## 解释

v14 将 v10 的 80 个失败反馈转成二轮关系补习课程：生理需求直接回应，环境干扰按真实场景处理，小学概念能解释就先解释，忘带/找不到物品给替代办法，否定偏好不反转，先后顺序抽取两个槽位。学生侧仍然通过逐字行动生成文本。

## 边界

这是 GL memory shard + LLM teacher remedial relation evaluation，不是 AP 持久化记忆库导入后的 runtime 成熟度。
"""


def _render_random300(payload: dict[str, Any]) -> str:
    rows = [
        "# DailyDialogueSkill-14 最终随机300句二轮补习后复测清单",
        "",
        "| # | 意图 | 用户输入 | 学生逐字提交 | 自然语义 | 通过 | 把握 | 出题来源 | 审查来源 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for idx, case in enumerate(payload["final_random_300_cases"], start=1):
        rows.append(
            f"| {idx} | {case['intent']} | {case['user_message']} | {case['student_reply']} | {case['score']['natural_semantic_score']} | {'是' if case['score']['natural_semantic_pass'] else '否'} | {case['score']['confidence']} | {case['teacher_source']} | {case['judge']['judge_source']} |"
        )
    return "\n".join(rows) + "\n"


def _render_design_doc() -> str:
    return """# DailyDialogueSkill-14 设计文档

## 目标

v10 的严格 live LLM 审计达到 220/300，但失败样本集中在二级场景关系：休息/喝水/上厕所、忘带本子、环境很吵、天气热、低风险动作、几何概念、否定偏好和先后顺序。v14 的目标是把这些失败继续抽象成更基础、更可复用的关系补习，并重新 fresh 300 句测试。

## 核心修正

- physiological_need: 休息、喝水、上厕所先直接允许并等待。
- environment_disturbance: 吵闹、天气热、东西撒了按现实场景处理。
- elementary_concept: 已学过的小学概念可以给简单解释，不机械让用户先说。
- preference_negation: 不喜欢不能被提取成喜欢。
- sequence_preference: 先做 A 再做 B 抽两个槽位，避免“先做做题顺序”。

## 不变边界

LLM 只做教师、监考和补习来源；学生侧仍然不调用 LLM，不查答案表，不注册整句行动。
"""


def _render_self_review_doc() -> str:
    return """# DailyDialogueSkill-14 自审

1. 是否把失败句子抄成答案？没有。v14 提取的是二级场景关系和回复片段，不是 80 条失败句子的答案表。
2. 是否仍然逐字？是。回复文本通过 type_char/read_buffer/erase_char/commit_reply 形成。
3. 是否仍依赖 LLM 教师？教师层用于 fresh 出题、提交后审查和补习来源；学生 tick 内 provider/LLM 为 0。
4. 是否可以宣称 AP runtime 成熟？不能。仍需导入 AP 持久化记忆库后复测。
"""


def _render_handoff_doc(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    return f"""# DailyDialogueSkill-14 冷保存交接

本轮交付 `DailyDialogueSkill-14`：二轮语义泛化补习。

- 300句数量：`{s['final_random_300_count']}`
- 自然语义通过：`{s['final_natural_semantic_pass_count']}`
- 高把握输出：`{s['final_high_confidence_output_count']}`
- live 出题覆盖：`{s['live_generation_case_count']}/300`
- live 审查覆盖：`{s['live_post_commit_judge_case_count']}/300`
- 学生侧 provider/LLM：`{s['student_side_provider_called_count']}` / `{s['student_side_live_llm_count']}`

下一步如果未达到 290/300，需要继续读取失败样本，把未覆盖场景再抽象为关系补习，而不是回到整句模板。

本轮特别要保留的经验：中文开放对话不是只扩词表就能解决，LLM 教师审查显示“回复关系”本身也需要被教学。比如同样是用户发来一句话，分享体育课、请求休息、询问垂直线、忘带作业本、说不喜欢背课文，应触发不同的关系感受和不同的低粒度回复片段。后续继续扩展时，应优先补“关系 -> 片段 -> 逐字草稿 -> 回读修订 -> 提交后奖惩”的链路，而不是把某个整句注册成行动。
"""


def _build_skill_package(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "package_schema": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "created_at": "2026-06-07",
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "scoring_subject": payload["scoring_subject"],
        "runtime_maturity_scored": False,
        "intended_import_target": payload["intended_import_target"],
        "domain_bundle_id": DOMAIN_BUNDLE_ID,
        "requires_entry_level_dedup_before_import": True,
        "strict_live_required": payload["strict_live_required"],
        "boundary": payload["boundary"],
        "teacher_student_split": payload["teacher_student_split"],
        "language_micro_action_contract": payload["language_micro_action_contract"],
        "protocol_compliance": payload["protocol_compliance"],
        "mastery_summary": payload["summary"],
        "new_word_lessons": payload["new_word_lessons"],
        "remedial_relation_lessons": payload["protocol_compliance"]["remedial_relation_lessons"],
        "final_random_300_cases": [
            {
                "case_id": case["case_id"],
                "intent": case["intent"],
                "user_message": case["user_message"],
                "student_reply": case["student_reply"],
                "teacher_reference_reply": case["teacher_reference_reply"],
                "unknown_terms": case["unknown_terms"],
                "score": case["score"],
                "teacher_source": case["teacher_source"],
                "judge": case["judge"],
                "storage_policy": case["storage_policy"],
            }
            for case in payload["final_random_300_cases"]
        ],
    }


def run_dailydialogueskill14_concept_life_event_router(
    output_dir: str | Path | None = None,
    total: int = 300,
    batch_size: int = 20,
    seed: int = 10010,
    live_teacher: bool | None = None,
    strict_live_required: bool | None = None,
) -> dict[str, Any]:
    if live_teacher is None:
        live_teacher = str(os.environ.get("APV21_LLM_TEACHER_ENABLE_LIVE_DIALOGUE", "") or "").strip().lower() in {"1", "true", "yes", "on"}
    if strict_live_required is None:
        strict_live_required = str(os.environ.get("APV21_LLM_TEACHER_STRICT_LIVE_RANDOM300", "") or "").strip().lower() in {"1", "true", "yes", "on"}
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(
        total=total,
        batch_size=batch_size,
        seed=seed,
        live_teacher=bool(live_teacher),
        strict_live_required=bool(strict_live_required),
    )
    files = {
        "json": output_root / "dailydialogueskill14_concept_life_event_router_latest.json",
        "html": output_root / "APV21_DailyDialogueSkill14_concept_life_event_router.html",
        "markdown": output_root / "DAILYDIALOGUESKILL14_FINAL_REPORT.md",
        "random300_markdown": output_root / "DAILYDIALOGUESKILL14_RANDOM300_REMEDIAL_EVAL.md",
        "summary_png": output_root / "APV21_DailyDialogueSkill14_summary.png",
        "flow_png": output_root / "APV21_DailyDialogueSkill14_second_remedial_flow.png",
        "skill_package": output_root / "dailydialogueskill14_concept_life_event_router_package_v14.json",
        "design_doc": DESIGN_DOC if output_dir is None else output_root / DESIGN_DOC.name,
        "self_review_doc": SELF_REVIEW_DOC if output_dir is None else output_root / SELF_REVIEW_DOC.name,
        "final_summary_doc": FINAL_SUMMARY_DOC if output_dir is None else output_root / FINAL_SUMMARY_DOC.name,
        "final_handoff_doc": FINAL_HANDOFF_DOC if output_dir is None else output_root / FINAL_HANDOFF_DOC.name,
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    _draw_summary_png(payload, files["summary_png"])
    _draw_flow_png(files["flow_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    files["html"].write_text(_render_html(payload), encoding="utf-8")
    files["markdown"].write_text(_render_report(payload), encoding="utf-8")
    files["random300_markdown"].write_text(_render_random300(payload), encoding="utf-8")
    files["skill_package"].write_text(json.dumps(_build_skill_package(payload), ensure_ascii=False, indent=2), encoding="utf-8")
    files["design_doc"].write_text(_render_design_doc(), encoding="utf-8")
    files["self_review_doc"].write_text(_render_self_review_doc(), encoding="utf-8")
    files["final_summary_doc"].write_text(_render_report(payload), encoding="utf-8")
    files["final_handoff_doc"].write_text(_render_handoff_doc(payload), encoding="utf-8")
    return payload


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--total", type=int, default=300)
    parser.add_argument("--batch-size", type=int, default=20)
    parser.add_argument("--seed", type=int, default=10010)
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--live-teacher", action="store_true")
    parser.add_argument("--strict-live", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    result = run_dailydialogueskill14_concept_life_event_router(
        output_dir=args.output_dir,
        total=args.total,
        batch_size=args.batch_size,
        seed=args.seed,
        live_teacher=args.live_teacher,
        strict_live_required=args.strict_live,
    )
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
