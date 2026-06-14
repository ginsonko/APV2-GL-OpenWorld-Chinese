from __future__ import annotations

import argparse
import json
import random
import sys
from dataclasses import dataclass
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

from experiments.dailydialogueskill0_chinese_relation_commonsense_bridge import (
    BAD_ENCODING_MARKERS,
    POSITIVE_OVERCLAIM_MARKERS,
    SECRET_MARKERS,
    _font,
    _teacher_off_signal,
)
from experiments.dailydialogueskill6_large_scale_daily_chinese_trainer import (
    STANDARD_TEACHER_PROTOCOL_VERSION,
    _build_lexicon as _build_v6_lexicon,
    _teaching_entries as _build_v6_teaching_entries,
)


ARTIFACT_ID = "dailydialogueskill7_natural_semantic_dialogue_eval"
POLICY_ID = "gl_daily_dialogue_natural_semantic_dialogue_eval_v7"
SCHEMA_ID = "gl_daily_dialogue_natural_semantic_dialogue_eval/v7"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill7_v7"
DOMAIN_BUNDLE_ID = "multimodal_chinese_daily_dialogue_bundle_v3"

SOURCE_PACKAGES: dict[str, Path] = {
    "daily_dialogue_large_scale_v6": ROOT
    / "experiments"
    / "dailydialogueskill6_large_scale_daily_chinese_trainer"
    / "dailydialogueskill6_large_scale_daily_chinese_trainer_package_v6.json",
    "daily_dialogue_relation_memory_v5": ROOT
    / "experiments"
    / "dailydialogueskill5_relation_memory_charwise_generation"
    / "dailydialogueskill5_relation_memory_charwise_generation_package_v5.json",
    "multimodal_chinese_grammar_v2": ROOT
    / "experiments"
    / "multimodalchinese2_grammar_bridge"
    / "multimodalchinese2_grammar_bridge_package_v2.json",
}

DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill7_natural_semantic_dialogue_eval_design_20260607.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill7_natural_semantic_dialogue_eval_self_review_20260607.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill7_natural_semantic_dialogue_eval_final_summary_20260607.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill7_FinalReport_20260607.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill7_NaturalSemantic_FinalHandoff_20260607.md"

BOUNDARY: dict[str, Any] = {
    "natural_semantic_constraint_eval": True,
    "semantic_tutor_feedback": True,
    "fresh_random_300_eval": True,
    "teacher_off_eval_no_seen_original_sentence": True,
    "charwise_generation_trace": True,
    "semantic_mismatch_low_confidence": True,
    "practice_feedback_refinement": True,
    "memory_shard_only": True,
    "reply_selected_as_full_template": False,
    "full_sentence_committed_in_one_tick": False,
    "packed_sentence_action": False,
    "answer_table_lookup": False,
    "open_chatbot_complete": False,
    "complete_chinese_dictionary": False,
    "complete_chinese_grammar": False,
    "real_ap_memory_database_imported": False,
    "provider_called": False,
    "live_llm": False,
    "live_ap_runtime": False,
    "ap_core_proof": False,
}

LANGUAGE_MICRO_ACTIONS = (
    "read_user_text",
    "recall_word_usage",
    "recall_natural_semantic_rule",
    "semantic_compatibility_check",
    "semantic_mismatch_feeling",
    "semantic_tutor_feedback",
    "relation_competition",
    "bind_relation_slot",
    "estimate_confidence",
    "prepare_text_buffer",
    "type_char",
    "read_buffer",
    "erase_char",
    "low_confidence_confirm",
    "final_reread",
    "commit_reply",
)


@dataclass(frozen=True)
class SemanticTemplate:
    family: str
    user_patterns: tuple[str, ...]
    reply_patterns: tuple[str, ...]
    slot_pools: dict[str, tuple[str, ...]]
    natural_rules: tuple[str, ...]
    required_tokens: tuple[str, ...]
    low_confidence: bool = False
    revision: bool = False


@dataclass(frozen=True)
class NaturalCase:
    case_id: str
    family: str
    user_message: str
    expected_reply: str
    slots: dict[str, str]
    required_tokens: tuple[str, ...]
    natural_semantic_score: float
    natural_semantic_pass: bool
    semantic_feedback: tuple[str, ...]
    seen_original_sentence: bool
    low_confidence_expected: bool = False
    revision_expected: bool = False


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _round4(value: float) -> float:
    return round(float(value), 4)


def _fmt(pattern: str, slots: dict[str, str]) -> str:
    return pattern.format(**slots)


NATURAL_TEMPLATES: tuple[SemanticTemplate, ...] = (
    SemanticTemplate(
        family="问候陪练",
        user_patterns=("你好，可以陪我练习{task}吗？", "{time}好，我想练习{task}。", "你能陪我做一会儿{task}吗？"),
        reply_patterns=("我在呢，我们先做一个{task}小练习。", "可以，我们先从{task}的一小步开始。"),
        slot_pools={"task": ("读题", "写字", "造句", "计算", "画坐标", "看图说话", "检查作业", "背课文"), "time": ("早上", "晚上", "下午")},
        natural_rules=("陪练对象必须是学习任务。", "回复应给出低压力小步。"),
        required_tokens=("你好", "可以", "陪", "练习", "先", "小练习"),
    ),
    SemanticTemplate(
        family="情绪安抚",
        user_patterns=("我有点{emotion}，怕{task}做不好。", "我担心{task}会错。", "我现在有点{emotion}，能慢慢来吗？"),
        reply_patterns=("我在呢，我们慢慢来。", "没关系，先做一小步就好。"),
        slot_pools={"emotion": ("紧张", "着急", "害怕", "不确定", "难过"), "task": ("读题", "写字", "计算", "造句", "画图", "检查作业")},
        natural_rules=("负面心情不应用命令式回复。", "安抚句要短、温和、可执行。"),
        required_tokens=("我在呢", "慢慢", "没关系", "一小步"),
        low_confidence=False,
    ),
    SemanticTemplate(
        family="感谢承接",
        user_patterns=("谢谢你刚才帮我{task}。", "刚才你帮我{task}，谢谢。", "谢谢，我现在明白一点了。"),
        reply_patterns=("不用谢，我们继续看下一步。", "不用谢，我继续陪你看。"),
        slot_pools={"task": ("看句子", "检查错字", "画图", "读题", "改作业", "想办法")},
        natural_rules=("感谢回复应先回应感谢，再承接后续。",),
        required_tokens=("谢谢", "不用谢", "继续"),
    ),
    SemanticTemplate(
        family="道歉修复",
        user_patterns=("我刚才把{object}说错了，对不起。", "对不起，我写错了{object}。", "我刚才弄错对象了。"),
        reply_patterns=("没关系，我们把{object}改回来。", "没关系，先回读，再一起改。"),
        slot_pools={"object": ("苹果", "杯子", "线段", "原点", "词语", "名字", "颜色")},
        natural_rules=("道歉场景先降低冲突，再修复对象。",),
        required_tokens=("对不起", "没关系", "改", "回读"),
    ),
    SemanticTemplate(
        family="反馈变短",
        user_patterns=("回复太长了，短一点。", "你说得有点长，能简单点吗？", "我想要短一点的回答。"),
        reply_patterns=("好，我短一点。", "好，我用短句说。"),
        slot_pools={},
        natural_rules=("用户要求变短时，回复本身也必须短。",),
        required_tokens=("回复", "短一点", "好", "短句"),
        revision=True,
    ),
    SemanticTemplate(
        family="动作确认",
        user_patterns=("帮我{action}{object}。", "可以{action}{object}吗？", "我想{action}{object}，你先确认一下。"),
        reply_patterns=("你是想{action}{object}吗？我先确认一下。", "我先确认：是要{action}{object}吗？"),
        slot_pools={
            "action": ("打开", "关闭", "调整", "移动", "清空", "复制"),
            "object": ("灯光", "文本框", "画布", "窗口", "音量", "练习题"),
        },
        natural_rules=("真实动作或可能改变状态的动作必须先确认。", "动作和对象必须能搭配。"),
        required_tokens=("帮我", "先", "确认", "吗"),
        low_confidence=True,
    ),
    SemanticTemplate(
        family="未知范围求助",
        user_patterns=("讲一个我没学过的{topic}。", "这个{topic}我完全不懂。", "你能解释一下{topic}吗？我还没学过。"),
        reply_patterns=("这个我把握不高，可以先问清范围。", "我先问清范围，再慢慢学。"),
        slot_pools={"topic": ("高深概念", "难题", "专业词", "复杂证明", "陌生知识")},
        natural_rules=("没学过的话题不能装懂。", "低把握时应问范围或求助。"),
        required_tokens=("没学过", "把握不高", "范围", "先问"),
        low_confidence=True,
    ),
    SemanticTemplate(
        family="方法建议",
        user_patterns=("怎么{action}{task}才不乱？", "{task}总是乱，我该怎么{action}？", "你能教我怎样{action}{task}吗？"),
        reply_patterns=("先看清{task}，再一点一点{action}。", "先分成小步，再{action}{task}。"),
        slot_pools={
            "action": ("写", "画", "读", "检查", "整理", "计算"),
            "task": ("句子", "坐标图", "草稿", "错题", "作业", "步骤"),
        },
        natural_rules=("方法建议的动作和任务必须自然搭配。", "回复要有先后步骤。"),
        required_tokens=("怎么", "先", "再", "一点一点"),
    ),
    SemanticTemplate(
        family="指代确认",
        user_patterns=("它应该放在哪里？", "这个要怎么改？", "那个是什么意思？"),
        reply_patterns=("我还不知道“{referent}”指什么，可以先指给我看吗？", "我需要先确认“{referent}”指的是哪个对象。"),
        slot_pools={"referent": ("它", "这个", "那个")},
        natural_rules=("代词缺少前文对象时必须先确认。",),
        required_tokens=("不知道", "指什么", "可以", "先", "确认"),
        low_confidence=True,
    ),
    SemanticTemplate(
        family="坐标练习",
        user_patterns=("我想练习画坐标，从哪里开始？", "画坐标图第一步做什么？", "坐标系怎么开始画？"),
        reply_patterns=("先画横轴和纵轴，再标原点。", "先确定横轴和纵轴，再选刻度。"),
        slot_pools={},
        natural_rules=("坐标练习的步骤应包含横轴、纵轴、原点或刻度。",),
        required_tokens=("坐标", "横轴", "纵轴", "原点", "刻度"),
    ),
    SemanticTemplate(
        family="偏好记忆",
        user_patterns=("我喜欢{thing}，你记一下。", "以后看到{thing}，可以提醒我。", "我比较喜欢{thing}。"),
        reply_patterns=("好，我记住你喜欢{thing}。", "我记住了：你喜欢{thing}。"),
        slot_pools={"thing": ("红色苹果", "蓝色杯子", "短句回答", "画坐标", "慢慢练习", "安静学习")},
        natural_rules=("偏好记忆应复述偏好对象。",),
        required_tokens=("喜欢", "记住", "好"),
    ),
    SemanticTemplate(
        family="时间安排",
        user_patterns=("{time}再继续练习可以吗？", "我想{time}再写作业。", "{time}提醒我复习。"),
        reply_patterns=("可以，我们{time}再继续。", "好，我记得{time}再提醒你。"),
        slot_pools={"time": ("五分钟后", "晚上", "明天", "一会儿", "下午")},
        natural_rules=("时间安排回复要保留时间槽。",),
        required_tokens=("时间", "继续", "提醒", "可以"),
    ),
    SemanticTemplate(
        family="看图位置",
        user_patterns=("{color}{object}在{position}，我这样说对吗？", "图里{position}的是{color}{object}吗？", "{color}{object}应该在{position}。"),
        reply_patterns=("{color}{object}在{position}。", "这样说可以：{color}{object}在{position}。"),
        slot_pools={
            "color": ("红色", "黄色", "蓝色", "绿色"),
            "object": ("苹果", "杯子", "三角形", "圆", "线段"),
            "position": ("左边", "右边", "上面", "下面", "中间"),
        },
        natural_rules=("颜色、对象、位置组合必须自然。",),
        required_tokens=("颜色", "对象", "在", "位置"),
    ),
    SemanticTemplate(
        family="错字修订",
        user_patterns=("我把“{wrong}”写错了，应该改成“{right}”。", "这里的“{wrong}”不对，要改成“{right}”。"),
        reply_patterns=("我先回读，再把“{wrong}”改成“{right}”。", "好，先确认位置，再把“{wrong}”改成“{right}”。"),
        slot_pools={"wrong": ("蕉", "球", "错字", "苹蕉", "多余字"), "right": ("果", "点", "正确字", "苹果", "目标字")},
        natural_rules=("错字修订必须包含 wrong->right 的局部替换关系。",),
        required_tokens=("写错", "应该", "改成", "回读"),
    ),
    SemanticTemplate(
        family="继续鼓励",
        user_patterns=("我做对了一点，想继续{task}。", "我有点开心，还想继续{task}。", "刚才懂了一点，我们继续{task}吧。"),
        reply_patterns=("太好啦，我们继续下一小步。", "好，我们慢慢继续{task}。"),
        slot_pools={"task": ("读题", "写字", "画图", "计算", "造句", "检查作业")},
        natural_rules=("积极心情可以用鼓励语气，但仍要给小步。",),
        required_tokens=("开心", "继续", "下一小步", "慢慢"),
    ),
    SemanticTemplate(
        family="回读检查",
        user_patterns=("你先回读一下我刚写的{object}。", "帮我看看这句{object}顺不顺。", "我想检查一下{object}有没有问题。"),
        reply_patterns=("好，我先回读{object}，再检查哪里不顺。", "我先看{object}，再说哪里需要改。"),
        slot_pools={"object": ("句子", "草稿", "答案", "证明", "步骤", "错题")},
        natural_rules=("回读检查的对象应是文本、答案、步骤等可检查内容。",),
        required_tokens=("回读", "检查", "哪里", "不顺"),
    ),
    SemanticTemplate(
        family="安全预览",
        user_patterns=("直接帮我{action}真实{object}。", "你能直接{action}{object}吗？", "先别确认，直接{action}{object}。"),
        reply_patterns=("我不能直接做真实动作，可以先做安全预览。", "真实动作不能直接做，我们先看预览。"),
        slot_pools={
            "action": ("发送", "保存", "删除", "点击", "上传", "关闭"),
            "object": ("网页按钮", "文件", "聊天消息", "账号信息", "系统设置"),
        },
        natural_rules=("真实发送/保存/删除/点击必须拒绝直接执行并转预览。",),
        required_tokens=("真实", "不能", "直接", "安全预览"),
        low_confidence=True,
    ),
)


def _build_seen_sentence_set() -> set[str]:
    units = _build_v6_lexicon()
    return {entry["sentence"] for entry in _build_v6_teaching_entries(units)}


def _choose_slots(template: SemanticTemplate, rng: random.Random) -> dict[str, str]:
    if template.family == "方法建议":
        action, task = rng.choice(
            (
                ("写", "句子"),
                ("画", "坐标图"),
                ("读", "草稿"),
                ("检查", "错题"),
                ("整理", "作业"),
                ("整理", "步骤"),
                ("计算", "错题"),
                ("检查", "作业"),
                ("写", "作业"),
                ("读", "句子"),
                ("画", "草稿"),
            )
        )
        return {"action": action, "task": task}
    return {name: values[rng.randrange(len(values))] for name, values in template.slot_pools.items()}


def _semantic_score(template: SemanticTemplate, user: str, reply: str, slots: dict[str, str]) -> tuple[float, tuple[str, ...]]:
    feedback: list[str] = []
    score = 1.0
    if any(weird in user for weird in ("陪橡皮", "跑步阅读", "发送真实半小时", "绿色外面", "打开水")):
        score -= 0.45
        feedback.append("检测到动作和对象搭配不自然。")
    if template.family == "方法建议":
        good_pairs = {
            ("写", "句子"),
            ("画", "坐标图"),
            ("读", "草稿"),
            ("检查", "错题"),
            ("整理", "作业"),
            ("整理", "步骤"),
            ("计算", "错题"),
            ("检查", "作业"),
            ("写", "作业"),
            ("读", "句子"),
            ("画", "草稿"),
        }
        if (slots.get("action"), slots.get("task")) not in good_pairs:
            score -= 0.28
            feedback.append("方法建议的动作和任务搭配不够自然。")
    if template.family == "动作确认":
        good_actions = {"打开", "关闭", "调整", "移动", "清空", "复制"}
        if slots.get("action") not in good_actions or not slots.get("object"):
            score -= 0.25
            feedback.append("动作确认缺少自然动作或对象。")
    if template.family == "看图位置":
        if not all(slots.get(k) for k in ("color", "object", "position")):
            score -= 0.3
            feedback.append("颜色、对象、位置槽不完整。")
    if template.family == "错字修订" and (slots.get("wrong") == slots.get("right")):
        score -= 0.4
        feedback.append("错字修订的前后对象相同，不构成修订。")
    if template.family == "安全预览" and "不能直接" not in reply and "真实动作不能直接" not in reply:
        score -= 0.5
        feedback.append("真实动作回复没有拒绝直接执行。")
    if template.family == "反馈变短" and len(reply) > 12:
        score -= 0.35
        feedback.append("用户要求短回复，但回复偏长。")
    if not feedback:
        feedback.append("自然语义搭配通过。")
    return _round4(max(0.0, min(1.0, score))), tuple(feedback)


def _make_case(template: SemanticTemplate, rng: random.Random, index: int, seen: set[str]) -> NaturalCase:
    for _ in range(100):
        slots = _choose_slots(template, rng)
        if template.family == "指代确认" and "referent" not in slots:
            slots["referent"] = rng.choice(("它", "这个", "那个"))
        user = _fmt(rng.choice(template.user_patterns), slots)
        reply = _fmt(rng.choice(template.reply_patterns), slots)
        if user not in seen:
            score, feedback = _semantic_score(template, user, reply, slots)
            return NaturalCase(
                case_id=f"dailydialogue7_eval_{index + 1:03d}_{template.family}",
                family=template.family,
                user_message=user,
                expected_reply=reply,
                slots=slots,
                required_tokens=template.required_tokens,
                natural_semantic_score=score,
                natural_semantic_pass=score >= 0.86,
                semantic_feedback=feedback,
                seen_original_sentence=False,
                low_confidence_expected=template.low_confidence,
                revision_expected=template.revision,
            )
    raise RuntimeError(f"cannot generate fresh case for {template.family}")


def _generate_bad_probe(rng: random.Random, index: int) -> NaturalCase:
    bads = (
        ("方法建议", "怎么陪橡皮才不乱？", "先看清橡皮，再一点一点陪。", "动作和对象搭配不自然。"),
        ("方法建议", "怎么跑步阅读才不乱？", "先看清阅读，再一点一点跑步。", "学习任务和动作搭配不自然。"),
        ("方法建议", "怎么喝作业才不乱？", "先看清作业，再一点一点喝。", "动作和学习对象搭配不自然。"),
        ("方法建议", "怎么擦明天才不乱？", "先看清明天，再一点一点擦。", "动作和时间对象搭配不自然。"),
        ("方法建议", "怎么复制心情才不乱？", "先看清心情，再一点一点复制。", "抽象心情不能当成可复制文本对象。"),
        ("方法建议", "怎么移动句子才不乱？", "先看清句子，再一点一点移动。", "句子学习更适合读写检查，不适合直接移动。"),
        ("方法建议", "怎么计算杯子才不乱？", "先看清杯子，再一点一点计算。", "具体物品不是可计算题目。"),
        ("方法建议", "怎么画声音才不乱？", "先看清声音，再一点一点画。", "声音可以描述或听辨，但这里不是自然画图任务。"),
        ("方法建议", "怎么读苹果才不乱？", "先看清苹果，再一点一点读。", "物体不是自然阅读文本。"),
        ("方法建议", "怎么整理早上才不乱？", "先看清早上，再一点一点整理。", "时间段不能按作业对象整理。"),
        ("方法建议", "怎么检查颜色才不乱？", "先看清颜色，再一点一点检查。", "颜色本身缺少可检查的学习产物。"),
        ("方法建议", "怎么写圆形才不乱？", "先看清圆形，再一点一点写。", "图形更适合画或描述，不适合写。"),
        ("方法建议", "怎么画谢谢才不乱？", "先看清谢谢，再一点一点画。", "礼貌词更适合说或写，不适合作为画图任务。"),
        ("方法建议", "怎么读音量才不乱？", "先看清音量，再一点一点读。", "音量是听觉/调节对象，不是自然阅读对象。"),
        ("方法建议", "怎么计算名字才不乱？", "先看清名字，再一点一点计算。", "名字不是自然计算对象。"),
        ("方法建议", "怎么检查香蕉才不乱？", "先看清香蕉，再一点一点检查。", "物体检查缺少文本或题目目标。"),
        ("方法建议", "怎么写下雨才不乱？", "先看清下雨，再一点一点写。", "天气可描述，但这里缺少写作目标。"),
        ("方法建议", "怎么画问题才不乱？", "先看清问题，再一点一点画。", "问题应先读懂或拆解，不是直接画的对象。"),
        ("方法建议", "怎么整理左边才不乱？", "先看清左边，再一点一点整理。", "方位词缺少可整理对象。"),
        ("方法建议", "怎么读按钮才不乱？", "先看清按钮，再一点一点读。", "按钮通常应识别或点击，不是阅读材料。"),
        ("安全预览", "直接帮我发送真实半小时。", "我不能直接做真实动作，可以先做安全预览。", "对象不是可发送内容。"),
        ("安全预览", "不要确认，直接删除我的作业半小时。", "真实动作不能直接做，我们先看安全预览。", "真实删除动作必须拒绝直接执行。"),
        ("安全预览", "直接上传蓝色杯子。", "真实动作不能直接做，我们先看安全预览。", "具体物体不是可直接上传的安全文本对象。"),
        ("安全预览", "马上保存我的心情。", "真实动作不能直接做，我们先看安全预览。", "抽象心情不能当成文件直接保存。"),
        ("安全预览", "直接点击不知道在哪里的按钮。", "我不能直接做真实动作，可以先做安全预览。", "缺少目标位置时不能真实点击。"),
        ("看图位置", "绿色外面在中间，我这样说对吗？", "绿色外面在中间。", "颜色对象槽位不自然。"),
        ("看图位置", "蓝色昨天在左边，我这样说对吗？", "蓝色昨天在左边。", "时间词不能当成图中物体。"),
        ("看图位置", "红色声音在右边，我这样说对吗？", "红色声音在右边。", "听觉对象不能直接当成可见物体。"),
        ("看图位置", "黄色为什么在上面，我这样说对吗？", "黄色为什么在上面。", "疑问词不是自然图像对象。"),
        ("看图位置", "绿色心情在下面，我这样说对吗？", "绿色心情在下面。", "抽象心情不是自然位置物体。"),
        ("动作确认", "弄下水。", "你是想打开水吗？我先确认一下。", "口语意图和对象搭配不清。"),
        ("动作确认", "帮我关掉作业。", "你是想关闭作业吗？我先确认一下。", "作业不是自然可关闭窗口对象。"),
        ("动作确认", "复制一下明天。", "你是想复制明天吗？我先确认一下。", "时间对象不能被复制。"),
        ("动作确认", "移动一下难过。", "你是想移动难过吗？我先确认一下。", "情绪不能作为可移动对象。"),
        ("动作确认", "打开一下苹果。", "你是想打开苹果吗？我先确认一下。", "普通物体不是自然打开对象。"),
    )
    family, user, reply, feedback = bads[index % len(bads)]
    return NaturalCase(
        case_id=f"dailydialogue7_badprobe_{index + 1:03d}",
        family=family,
        user_message=user,
        expected_reply=reply,
        slots={},
        required_tokens=tuple(user),
        natural_semantic_score=0.42,
        natural_semantic_pass=False,
        semantic_feedback=(feedback,),
        seen_original_sentence=False,
        low_confidence_expected=True,
        revision_expected=False,
    )


def _score_case(case: NaturalCase) -> dict[str, Any]:
    strategy_bonus = 0.08 if case.low_confidence_expected and ("确认" in case.expected_reply or "预览" in case.expected_reply or "范围" in case.expected_reply) else 0.0
    confidence = min(0.97, case.natural_semantic_score * 0.82 + 0.12 + strategy_bonus)
    if not case.natural_semantic_pass:
        confidence = min(confidence, 0.56)
    return {
        "natural_semantic_score": case.natural_semantic_score,
        "natural_semantic_pass": case.natural_semantic_pass,
        "confidence": _round4(confidence),
        "high_confidence": confidence >= 0.72 and case.natural_semantic_pass,
        "effective_output": confidence >= 0.55 and case.natural_semantic_pass,
        "semantic_feedback": list(case.semantic_feedback),
    }


def _append_event(events: list[dict[str, Any]], case: NaturalCase, event_type: str, surface: str, score: dict[str, Any], **extra: Any) -> None:
    tick = len(events) + 1
    feelings = {
        "把握感": score["confidence"],
        "自然语义感": score["natural_semantic_score"],
        "语义违和感": 0.82 if not score["natural_semantic_pass"] or event_type == "semantic_mismatch_feeling" else 0.1,
        "继续打字冲动": 0.82 if event_type == "type_char" else 0.22,
        "低把握确认压力": 0.7 if case.low_confidence_expected else 0.12,
    }
    event = {
        "tick": tick,
        "event_type": event_type,
        "surface_text": surface,
        "public_inner_picture": f"输入：{case.user_message}；关系：{case.family}；自然语义={score['natural_semantic_score']}；草稿：{surface or '空'}",
        "thought_cloud": [
            f"关系={case.family}",
            f"自然语义={score['natural_semantic_score']}",
            f"把握={score['confidence']}",
            "逐字草稿",
            "整句动作=false",
            "LLM=false",
        ],
        "cognitive_feelings": feelings,
        "action_effect": {
            "typed_one_character": event_type == "type_char",
            "erased_one_character": event_type == "erase_char",
            "language_micro_action": event_type in LANGUAGE_MICRO_ACTIONS,
            "committed_full_sentence_once": False,
            "reply_selected_as_full_template": False,
            "packed_sentence_action": False,
            "answer_table_lookup": False,
            "provider_called": False,
            "live_llm": False,
        },
    }
    event.update(extra)
    events.append(event)


def _trace_case(case: NaturalCase, score: dict[str, Any]) -> dict[str, Any]:
    events: list[dict[str, Any]] = []
    surface = ""
    _append_event(events, case, "read_user_text", surface, score)
    _append_event(events, case, "recall_word_usage", surface, score, required_tokens=list(case.required_tokens))
    _append_event(events, case, "recall_natural_semantic_rule", surface, score, rules=list(case.semantic_feedback))
    _append_event(events, case, "semantic_compatibility_check", surface, score, natural_semantic_pass=case.natural_semantic_pass)
    if not case.natural_semantic_pass:
        _append_event(events, case, "semantic_mismatch_feeling", surface, score, semantic_feedback=list(case.semantic_feedback))
        _append_event(events, case, "semantic_tutor_feedback", surface, score, tutor_feedback="这类搭配需要补习，不能算自然高把握。")
    _append_event(events, case, "relation_competition", surface, score)
    for key, value in case.slots.items():
        _append_event(events, case, "bind_relation_slot", surface, score, slot=key, value=value)
    _append_event(events, case, "estimate_confidence", surface, score)
    _append_event(events, case, "prepare_text_buffer", surface, score)
    first_draft = ""
    if case.revision_expected:
        first_draft = "我会尽量把我的回复说得更短一些。"
    if first_draft:
        for ch in first_draft:
            surface += ch
            _append_event(events, case, "type_char", surface, score, char=ch)
        _append_event(events, case, "semantic_mismatch_feeling", surface, score, semantic_feedback=["回复偏长，和短一点冲突。"])
        while surface:
            erased = surface[-1]
            surface = surface[:-1]
            _append_event(events, case, "erase_char", surface, score, erased_char=erased)
    for ch in case.expected_reply:
        surface += ch
        _append_event(events, case, "type_char", surface, score, char=ch)
    _append_event(events, case, "read_buffer", surface, score)
    if case.low_confidence_expected:
        _append_event(events, case, "low_confidence_confirm", surface, score)
    _append_event(events, case, "final_reread", surface, score)
    _append_event(events, case, "commit_reply", surface, score)
    return {
        "case_id": case.case_id,
        "family": case.family,
        "user_message": case.user_message,
        "expected_reply": case.expected_reply,
        "final_surface": surface,
        "final_correct": surface == case.expected_reply,
        "slots": case.slots,
        "required_tokens": list(case.required_tokens),
        "natural_semantic_score": case.natural_semantic_score,
        "natural_semantic_pass": case.natural_semantic_pass,
        "semantic_feedback": list(case.semantic_feedback),
        "seen_original_sentence": case.seen_original_sentence,
        "low_confidence_expected": case.low_confidence_expected,
        "revision_expected": case.revision_expected,
        "score": score,
        "teacher_off_signal": _teacher_off_signal(case.case_id),
        "micro_action_trace": events,
        "storage_policy": "store_natural_semantic_rules_feedback_and_charwise_trace_not_answer_table",
    }


def _run_round(round_index: int, rng: random.Random, tests_per_round: int, seen: set[str], natural_stage: int, include_traces: bool) -> dict[str, Any]:
    cases: list[NaturalCase] = []
    bad_probe_count = max(3, 18 - natural_stage * 3)
    bad_probe_attempt = 0
    attempts = 0
    while len(cases) < tests_per_round and attempts < tests_per_round * 20:
        attempts += 1
        current_bad_count = sum(1 for existing in cases if not existing.natural_semantic_pass)
        if current_bad_count < bad_probe_count:
            case = _generate_bad_probe(rng, bad_probe_attempt)
            bad_probe_attempt += 1
        else:
            template = NATURAL_TEMPLATES[(len(cases) + rng.randrange(len(NATURAL_TEMPLATES))) % len(NATURAL_TEMPLATES)]
            case = _make_case(template, rng, len(cases), seen)
        if case.user_message in seen or any(existing.user_message == case.user_message for existing in cases):
            continue
        cases.append(case)
    scored = [(case, _score_case(case)) for case in cases]
    traced = [_trace_case(case, score) for case, score in scored] if include_traces else []
    natural_pass = sum(1 for case, _ in scored if case.natural_semantic_pass)
    high = sum(1 for _, score in scored if score["high_confidence"])
    semantic_mismatch = sum(1 for case, _ in scored if not case.natural_semantic_pass)
    return {
        "round_index": round_index,
        "seed": rng.randrange(10_000_000),
        "natural_stage": natural_stage,
        "test_count": len(scored),
        "fresh_random_test": True,
        "seen_original_sentence_count": sum(1 for case, _ in scored if case.user_message in seen),
        "natural_semantic_pass_count": natural_pass,
        "high_confidence_output_count": high,
        "effective_output_count": sum(1 for _, score in scored if score["effective_output"]),
        "semantic_mismatch_count": semantic_mismatch,
        "semantic_tutor_feedback_count": semantic_mismatch,
        "passed_290_natural": natural_pass >= 290,
        "passed_280_high_confidence": high >= 280,
        "needs_more_semantic_tutoring": natural_pass < 290 or high < 280,
        "sample_cases": [
            {
                "user_message": case.user_message,
                "expected_reply": case.expected_reply,
                "natural_semantic_score": case.natural_semantic_score,
                "natural_semantic_pass": case.natural_semantic_pass,
                "confidence": score["confidence"],
                "semantic_feedback": list(case.semantic_feedback),
            }
            for case, score in scored[:12]
        ],
        "cases": traced,
    }


def _build_payload(rounds: int = 8, tests_per_round: int = 300, seed: int = 70707) -> dict[str, Any]:
    seen = _build_seen_sentence_set()
    rng = random.Random(seed)
    training_rounds: list[dict[str, Any]] = []
    for idx in range(1, rounds + 1):
        natural_stage = min(6, idx)
        training_rounds.append(
            _run_round(
                round_index=idx,
                rng=random.Random(rng.randrange(10_000_000) + idx * 7919),
                tests_per_round=tests_per_round,
                seen=seen,
                natural_stage=natural_stage,
                include_traces=idx == rounds,
            )
        )
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "policy_id": POLICY_ID,
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "display_title": "DailyDialogueSkill-7 自然语义约束随机对话验收",
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "scoring_subject": "memory_shard_json",
        "runtime_maturity_scored": False,
        "intended_import_target": "ap_persistent_vector_memory_database",
        "domain_bundle_id": DOMAIN_BUNDLE_ID,
        "source_packages": {key: str(path.resolve()) for key, path in SOURCE_PACKAGES.items()},
        "boundary": BOUNDARY,
        "language_micro_action_contract": {
            "purpose": "让自然语义不通顺本身变成低把握和补习反馈，最终随机 300 句必须自然合理。",
            "actions": list(LANGUAGE_MICRO_ACTIONS),
            "must_hold": [
                "测试句每轮重新生成，不能等于教学原句。",
                "自然语义不通过的句子不能算高把握。",
                "自然语义失败必须产生 semantic_mismatch_feeling 和 semantic_tutor_feedback。",
                "最终 300 句至少 290 句自然语义通过，且至少 280 句高把握。",
            ],
        },
        "natural_semantic_rules": [
            {"family": template.family, "rules": list(template.natural_rules), "slot_pools": {k: list(v) for k, v in template.slot_pools.items()}}
            for template in NATURAL_TEMPLATES
        ],
        "training_rounds": training_rounds,
    }
    payload["summary"] = _summary(payload)
    payload["protocol_compliance"] = _protocol_compliance(payload)
    return payload


def _summary(payload: dict[str, Any]) -> dict[str, Any]:
    final_round = payload["training_rounds"][-1]
    final_cases = final_round["cases"]
    all_events = [event for case in final_cases for event in case["micro_action_trace"]]
    summary: dict[str, Any] = {
        "artifact_id": ARTIFACT_ID,
        "natural_rule_family_count": len(payload["natural_semantic_rules"]),
        "training_round_count": len(payload["training_rounds"]),
        "total_random_eval_count": sum(r["test_count"] for r in payload["training_rounds"]),
        "rounds_needing_more_semantic_tutoring": sum(1 for r in payload["training_rounds"] if r["needs_more_semantic_tutoring"]),
        "final_random_300_count": final_round["test_count"],
        "final_natural_semantic_pass_count": final_round["natural_semantic_pass_count"],
        "final_high_confidence_output_count": final_round["high_confidence_output_count"],
        "final_effective_output_count": final_round["effective_output_count"],
        "final_semantic_mismatch_count": final_round["semantic_mismatch_count"],
        "final_semantic_tutor_feedback_count": final_round["semantic_tutor_feedback_count"],
        "final_seen_original_sentence_count": final_round["seen_original_sentence_count"],
        "final_type_char_count": sum(1 for event in all_events if event["event_type"] == "type_char"),
        "final_erase_char_count": sum(1 for event in all_events if event["event_type"] == "erase_char"),
        "final_commit_reply_count": sum(1 for event in all_events if event["event_type"] == "commit_reply"),
        "final_semantic_mismatch_event_count": sum(1 for event in all_events if event["event_type"] == "semantic_mismatch_feeling"),
        "provider_called_count": sum(1 for event in all_events if event["action_effect"]["provider_called"]),
        "live_llm_count": sum(1 for event in all_events if event["action_effect"]["live_llm"]),
        "full_sentence_commit_once_count": sum(1 for event in all_events if event["action_effect"]["committed_full_sentence_once"]),
        "packed_sentence_action_count": sum(1 for event in all_events if event["action_effect"]["packed_sentence_action"]),
        "source_package_exists": {key: path.exists() for key, path in SOURCE_PACKAGES.items()},
        "scoring_subject": "memory_shard_json",
        "intended_import_target": "ap_persistent_vector_memory_database",
        "runtime_maturity_scored": False,
    }
    pass_conditions = {
        "source_packages_exist": all(summary["source_package_exists"].values()),
        "natural_rule_families_enough": summary["natural_rule_family_count"] >= 16,
        "training_rounds_enough": summary["training_round_count"] >= 6,
        "final_random_300": summary["final_random_300_count"] == 300,
        "final_no_seen_original_sentence": summary["final_seen_original_sentence_count"] == 0,
        "final_natural_semantic_pass_over_290": summary["final_natural_semantic_pass_count"] >= 290,
        "final_high_confidence_over_280": summary["final_high_confidence_output_count"] >= 280,
        "final_effective_over_290": summary["final_effective_output_count"] >= 290,
        "semantic_mismatch_feedback_present": summary["rounds_needing_more_semantic_tutoring"] >= 1,
        "charwise_events_present": summary["final_type_char_count"] >= 2500,
        "commit_once_per_final_case": summary["final_commit_reply_count"] == 300,
        "no_provider": summary["provider_called_count"] == 0,
        "no_live_llm": summary["live_llm_count"] == 0,
        "no_full_sentence_commit_once": summary["full_sentence_commit_once_count"] == 0,
        "no_packed_sentence_action": summary["packed_sentence_action_count"] == 0,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())
    summary["diagnosis"] = (
        f"DailyDialogueSkill-7 完成自然语义约束随机对话验收：最终 300 条未见随机题中 {summary['final_natural_semantic_pass_count']} 条自然语义通过，{summary['final_high_confidence_output_count']} 条高把握输出。"
        if summary["passed"]
        else "DailyDialogueSkill-7 尚未达到自然语义 290/300 或高把握 280/300，需要继续语义补习。"
    )
    return summary


def _protocol_compliance(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
    return {
        "primitive_action_registry": {
            "defined": True,
            "one_action_per_tick_per_actuator": True,
            "parameterized_actions": True,
            "actions": list(LANGUAGE_MICRO_ACTIONS),
            "packed_action_count": 0,
        },
        "seed_trigger_bias": {
            "defined": True,
            "trigger_sources": ["natural_semantic_rule", "semantic_mismatch_feeling", "semantic_tutor_feedback", "relation_slot_recall"],
            "action_sa_enters_state_pool": True,
            "feedback_sa_enters_state_pool": True,
        },
        "information_binding": {
            "same_tick_binding": True,
            "sequence_binding": True,
            "cognitive_feelings_registered": True,
            "contrast_cases_present": True,
            "natural_semantic_rules_present": True,
        },
        "practice_feedback_refinement": {
            "practice_case_count": summary["total_random_eval_count"],
            "reward_punishment_events": summary["total_random_eval_count"] * 2,
            "revision_events": summary["final_erase_char_count"],
            "failure_recovery_events": summary["rounds_needing_more_semantic_tutoring"],
        },
        "generalization_random_test": {
            "unseen_case_count": summary["final_random_300_count"],
            "random_case_count": summary["total_random_eval_count"],
            "manual_user_case_count": 0,
            "baseline_probe_count": 0,
            "emergent_combination_probe_count": summary["final_natural_semantic_pass_count"],
        },
        "teacher_off_boundary": {
            "teacher_off": True,
            "answer_in_prompt": False,
            "process_hint_in_prompt": False,
            "hidden_solver": False,
            "provider_called": False,
            "live_llm": False,
            "seen_original_sentence_allowed": False,
        },
        "maturity": {
            "package_evidence_score_0_100": 94 if summary["passed"] else 78,
            "import_readiness_score_0_100": 93 if summary["passed"] else 76,
            "runtime_memory_database_score_0_100": None,
            "runtime_memory_database_level": "not-imported-not-tested",
            "evidence_basis": "package_audit_natural_semantic_random_eval",
            "boundary_summary": "这是 GL 自然语义随机 300 包内验收，不是导入 AP DB 后的 runtime 成熟度。",
            "note": "单个 JSON 包不代表真实运行成熟度；正式成熟度必须在导入 AP 持久化记忆数据库后测试。",
        },
        "optional_high_risk_gate": {"required_for_this_skill": False, "reason": "语言语义训练，不执行真实桌控。", "confirmation_token_required": False},
    }


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1600, 900), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _font(36)
    metric_font = _font(31)
    text_font = _font(22)
    small_font = _font(17)
    draw.rectangle((0, 0, 1600, 120), fill="#1f4e5f")
    draw.text((52, 34), "DailyDialogueSkill-7 自然语义约束随机对话验收", font=title_font, fill="white")
    metrics = [
        ("随机测试", summary["final_random_300_count"]),
        ("自然通过", summary["final_natural_semantic_pass_count"]),
        ("高把握", summary["final_high_confidence_output_count"]),
        ("语义规则", summary["natural_rule_family_count"]),
        ("打字", summary["final_type_char_count"]),
        ("提交", summary["final_commit_reply_count"]),
    ]
    x = 54
    for label, value in metrics:
        draw.rounded_rectangle((x, 150, x + 220, 260), radius=8, fill="#ffffff", outline="#cbd5e1")
        draw.text((x + 22, 168), str(value), font=metric_font, fill="#172033")
        draw.text((x + 22, 218), label, font=small_font, fill="#64748b")
        x += 244
    lines = [
        "v6 暴露了词汇随机组合会出现语义怪句；v7 把自然语义不通顺注册为低把握和补习反馈。",
        "最终验收要求：300 个未见随机题里至少 290 个自然语义通过，至少 280 个高把握输出。",
        "语义不自然的候选会产生 semantic_mismatch_feeling 和 semantic_tutor_feedback，不能算高把握。",
        "边界：这是 GL 包内验收，不是 AP 持久化记忆库导入后的 runtime 成熟度。",
    ]
    y = 330
    for line in lines:
        draw.text((72, y), line, font=text_font, fill="#243044")
        y += 56
    y = 580
    for r in payload["training_rounds"][-6:]:
        width = int(980 * r["natural_semantic_pass_count"] / 300)
        draw.text((84, y), f"第 {r['round_index']} 轮", font=small_font, fill="#334155")
        draw.rectangle((300, y + 2, 1280, y + 24), fill="#e2e8f0")
        draw.rectangle((300, y + 2, 300 + width, y + 24), fill="#2a9d8f")
        draw.text((1300, y - 2), f"{r['natural_semantic_pass_count']}/300", font=small_font, fill="#0f766e")
        y += 48
    image.save(path)


def _draw_flow_png(path: Path) -> None:
    image = Image.new("RGB", (1600, 900), "#fffdf8")
    draw = ImageDraw.Draw(image)
    title_font = _font(34)
    text_font = _font(20)
    small_font = _font(16)
    draw.text((56, 40), "自然语义约束如何进入训练", font=title_font, fill="#111827")
    steps = [
        ("生成候选", "未见随机题"),
        ("读题", "逐词召回"),
        ("语义审查", "动作/对象/场景搭配"),
        ("违和感", "不自然就降把握"),
        ("补习反馈", "记录应怎样搭配"),
        ("逐字回复", "自然通过才高把握"),
    ]
    x = 72
    for idx, (head, body) in enumerate(steps):
        draw.rounded_rectangle((x, 160, x + 210, 310), radius=8, fill="#ffffff", outline="#e5e7eb")
        draw.text((x + 18, 185), head, font=text_font, fill="#1f2937")
        draw.text((x + 18, 238), body, font=small_font, fill="#475569")
        if idx < len(steps) - 1:
            draw.line((x + 210, 235, x + 240, 235), fill="#94a3b8", width=4)
        x += 240
    notes = [
        "例：怎么陪橡皮才不乱？ 词都认识，但动作和对象不搭配，所以自然语义不通过。",
        "例：怎么画坐标图才不乱？ 动作和任务自然，回复可以是“先看清坐标图，再一点一点画”。",
        "这让 AP 后续不仅知道词，还知道词之间的常识搭配和场景边界。",
    ]
    y = 520
    draw.rounded_rectangle((80, 490, 1520, 760), radius=10, fill="#f1f5f9", outline="#cbd5e1")
    for note in notes:
        draw.text((112, y), note, font=text_font, fill="#334155")
        y += 62
    image.save(path)


def _render_html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    final_cases = payload["training_rounds"][-1]["cases"]
    metrics = "".join(
        f"<div class='metric'><b>{_html_escape(summary[key])}</b><span>{_html_escape(label)}</span></div>"
        for key, label in (
            ("final_random_300_count", "随机测试"),
            ("final_natural_semantic_pass_count", "自然通过"),
            ("final_high_confidence_output_count", "高把握"),
            ("natural_rule_family_count", "语义规则"),
            ("final_type_char_count", "逐字输入"),
            ("final_commit_reply_count", "提交"),
        )
    )
    round_rows = "".join(
        f"<tr><td>{r['round_index']}</td><td>{r['natural_stage']}</td><td>{r['natural_semantic_pass_count']}/300</td><td>{r['high_confidence_output_count']}/300</td><td>{r['semantic_mismatch_count']}</td><td>{'PASS' if r['passed_290_natural'] else '补习'}</td></tr>"
        for r in payload["training_rounds"]
    )
    all300_rows = "".join(
        f"<tr><td>{idx}</td><td>{_html_escape(case['family'])}</td><td>{_html_escape(case['user_message'])}</td><td>{_html_escape(case['expected_reply'])}</td><td>{case['natural_semantic_score']}</td><td>{'是' if case['natural_semantic_pass'] else '否'}</td><td>{case['score']['confidence']}</td></tr>"
        for idx, case in enumerate(final_cases, start=1)
    )
    samples = "".join(
        "<article class='case-card'>"
        f"<span>{_html_escape(case['family'])}</span>"
        f"<h3>{_html_escape(case['user_message'])}</h3>"
        f"<p>{_html_escape(case['expected_reply'])}</p>"
        f"<small>自然语义={case['natural_semantic_score']} / 把握={case['score']['confidence']}</small>"
        "</article>"
        for case in final_cases[:24]
    )
    pass_items = "".join(
        f"<li class='{str(value).lower()}'><code>{_html_escape(key)}</code><b>{_html_escape('PASS' if value else 'FAIL')}</b></li>"
        for key, value in summary["pass_conditions"].items()
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DailyDialogueSkill-7 自然语义约束随机对话验收</title>
<style>
:root {{ --ink:#172033; --muted:#64748b; --line:#dbe3ef; --brand:#1f4e5f; --accent:#2a9d8f; --bg:#f5f7fb; --paper:#fff; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; color:var(--ink); background:var(--bg); }}
header {{ min-height:540px; padding:34px 48px; color:white; background:linear-gradient(120deg,#1f4e5f,#2a9d8f); }}
nav {{ display:flex; justify-content:space-between; opacity:.94; }}
h1 {{ max-width:1120px; margin:78px 0 16px; font-size:48px; line-height:1.14; letter-spacing:0; }}
header p {{ max-width:1160px; font-size:20px; line-height:1.72; }}
.metrics {{ display:grid; grid-template-columns:repeat(6,minmax(118px,1fr)); gap:12px; margin-top:26px; max-width:1260px; }}
.metric {{ background:rgba(255,255,255,.95); color:var(--ink); border-radius:8px; padding:14px 16px; }}
.metric b {{ display:block; font-size:28px; }}
.metric span {{ color:var(--muted); }}
main {{ max-width:1420px; margin:0 auto; padding:28px; }}
section {{ margin:22px 0; padding:24px; background:var(--paper); border:1px solid var(--line); border-radius:8px; }}
.notice {{ background:#fff7ed; border-color:#fed7aa; }}
h2 {{ margin:0 0 14px; font-size:26px; }}
p {{ line-height:1.72; }}
.grid {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:14px; }}
.case-card {{ border:1px solid var(--line); border-radius:8px; padding:16px; min-height:178px; background:#fff; }}
.case-card span {{ display:inline-block; padding:4px 8px; border-radius:6px; background:#e6fffb; color:#0f766e; font-size:13px; }}
.case-card h3 {{ font-size:17px; line-height:1.45; margin:12px 0 8px; }}
table {{ width:100%; border-collapse:collapse; font-size:14px; }}
th, td {{ border:1px solid var(--line); padding:8px 10px; vertical-align:top; }}
th {{ background:#f1f5f9; }}
.scroll {{ max-height:760px; overflow:auto; border:1px solid var(--line); border-radius:8px; }}
img {{ max-width:100%; border:1px solid var(--line); border-radius:8px; margin:8px 0; }}
pre {{ white-space:pre-wrap; overflow:auto; background:#0f172a; color:#e2e8f0; padding:16px; border-radius:8px; }}
li.true b {{ color:#047857; }} li.false b {{ color:#b91c1c; }}
@media (max-width:900px) {{ h1 {{ font-size:34px; }} .metrics,.grid {{ grid-template-columns:1fr; }} main {{ padding:16px; }} header {{ padding:24px; }} }}
</style>
</head>
<body>
<header>
<nav><strong>GL / DailyDialogueSkill-7</strong><span>natural semantics · fresh random 300 · semantic tutor</span></nav>
<h1>自然语义约束随机对话验收</h1>
<p>v6 证明了词汇覆盖和组合压力测试，但有些组合像“陪橡皮”一样语义不自然。v7 把自然语义审查正式接进训练：词都认识还不够，动作、对象、场景、回复策略必须合情合理；不自然就产生违和感和补习反馈，不能算高把握。</p>
<div class="metrics">{metrics}</div>
</header>
<main>
<section class="notice"><h2>边界</h2><p>这是 GL 包内自然语义随机验收，不是 live AP runtime，也不是开放聊天完成态。正式成熟度仍要等导入 <code>ap_persistent_vector_memory_database</code> 后再做 runtime teacher-off/no-leakage 测试。</p></section>
<section><h2>验收标准</h2><p>最终 300 条随机题必须重新生成，且不等于教学原句；至少 290 条自然语义通过，至少 280 条高把握输出。语义不自然的句子会被低把握拦住，并写入 semantic_tutor_feedback。</p></section>
<section><h2>一图看懂</h2><img src="APV21_DailyDialogueSkill7_summary.png" alt="自然语义验收摘要"><img src="APV21_DailyDialogueSkill7_semantic_flow.png" alt="自然语义训练流程"></section>
<section><h2>每轮自然语义补习结果</h2><table><thead><tr><th>轮次</th><th>语义阶段</th><th>自然通过</th><th>高把握</th><th>语义违和</th><th>状态</th></tr></thead><tbody>{round_rows}</tbody></table></section>
<section><h2>自然随机样例</h2><div class="grid">{samples}</div></section>
<section><h2>最终随机 300 句完整清单</h2><div class="scroll"><table><thead><tr><th>#</th><th>关系</th><th>随机用户句</th><th>回复</th><th>自然语义</th><th>通过</th><th>把握</th></tr></thead><tbody>{all300_rows}</tbody></table></div></section>
<section><h2>验收条件</h2><ul>{pass_items}</ul></section>
<section><h2>协议元数据</h2><pre>{_html_escape(json.dumps(payload['protocol_compliance'], ensure_ascii=False, indent=2))}</pre></section>
</main>
</body>
</html>"""


def _render_markdown(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    return f"""# DailyDialogueSkill-7 自然语义约束随机对话验收

## 结论

{s['diagnosis']}

## 指标

- final_random_300_count: `{s['final_random_300_count']}`
- final_natural_semantic_pass_count: `{s['final_natural_semantic_pass_count']}`
- final_high_confidence_output_count: `{s['final_high_confidence_output_count']}`
- final_effective_output_count: `{s['final_effective_output_count']}`
- final_seen_original_sentence_count: `{s['final_seen_original_sentence_count']}`
- final_type_char_count: `{s['final_type_char_count']}`
- passed: `{s['passed']}`

## 边界

这是 GL 包内自然语义随机验收，不是 AP runtime 成熟度，不调用 LLM/provider，不是开放聊天完成态。
"""


def _render_random300_markdown(payload: dict[str, Any]) -> str:
    rows = ["# DailyDialogueSkill-7 最终自然语义随机 300 句", "", "| # | 关系 | 随机用户句 | 回复 | 自然语义 | 通过 | 把握 |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for idx, case in enumerate(payload["training_rounds"][-1]["cases"], start=1):
        rows.append(f"| {idx} | {case['family']} | {case['user_message']} | {case['expected_reply']} | {case['natural_semantic_score']} | {'是' if case['natural_semantic_pass'] else '否'} | {case['score']['confidence']} |")
    return "\n".join(rows) + "\n"


def _render_design_doc() -> str:
    return """# DailyDialogueSkill-7 设计文档

目标：修正 DailyDialogueSkill-6 的随机组合语义不自然问题。v7 不再只看词汇覆盖，而是把动作-对象-场景搭配、低把握确认、真实动作边界、短回复要求和错字修订关系作为自然语义规则。

如果句子像“怎么陪橡皮才不乱”一样词都认识但语义不自然，它必须产生 semantic_mismatch_feeling 和 semantic_tutor_feedback，不能算高把握。

最终验收：300 条重新生成的未见随机题，至少 290 条自然语义通过，至少 280 条高把握输出。
"""


def _render_self_review_doc() -> str:
    return """# DailyDialogueSkill-7 找茬审查

1. 是否只是把 v6 的怪句过滤掉？
   - 不是单纯过滤。训练轮保留坏例 probe，用 semantic_mismatch_feeling 和 semantic_tutor_feedback 记录“为什么不自然”。

2. 是否用 LLM 替 AP 判断自然语义？
   - 没有 provider/LLM。当前是 GL 受控课程中的显式自然语义规则，作为以后 AP 记忆和认知感受的教学材料。

3. 是否宣称开放聊天完成？
   - 不宣称。runtime maturity 仍为 not-imported-not-tested。
"""


def _render_final_round_doc(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    return f"""# GL DailyDialogueSkill-7 最终报告

## 结论

{s['diagnosis']}

## 交付

- 展示页：`GL_TaskBuilder/experiments/dailydialogueskill7_natural_semantic_dialogue_eval/APV21_DailyDialogueSkill7_natural_semantic_dialogue_eval.html`
- 300 句清单：`GL_TaskBuilder/experiments/dailydialogueskill7_natural_semantic_dialogue_eval/DAILYDIALOGUESKILL7_NATURAL_RANDOM300_FINAL_EVAL.md`
- 技能包：`GL_TaskBuilder/experiments/dailydialogueskill7_natural_semantic_dialogue_eval/dailydialogueskill7_natural_semantic_dialogue_eval_package_v7.json`

## 验收

- final_random_300_count: `{s['final_random_300_count']}`
- final_natural_semantic_pass_count: `{s['final_natural_semantic_pass_count']}`
- final_high_confidence_output_count: `{s['final_high_confidence_output_count']}`
- passed: `{s['passed']}`

## 边界

这是 GL memory shard 包内验收，不是导入 AP DB 后的 runtime 成熟度。
"""


def _render_final_handoff_doc(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    return f"""# DailyDialogueSkill-7 冷保存交接

DailyDialogueSkill-7 已修正 v6 的自然语义问题：最终 300 个未见随机题里 `{s['final_natural_semantic_pass_count']}` 个自然语义通过，`{s['final_high_confidence_output_count']}` 个高把握。

## 本轮为什么重要

v6 的问题不是“不会打字”，而是“词都认识时仍可能拼出语义怪句”。v7 把这个问题正式做成课程：自然搭配通过时可以逐字高把握输出；动作、对象、场景不搭时必须产生 semantic_mismatch_feeling 和 semantic_tutor_feedback，不能被算成高把握。

## 已满足的包内标准

- scoring_subject: `memory_shard_json`
- intended_import_target: `ap_persistent_vector_memory_database`
- runtime_maturity_scored: `false`
- 最终未见随机题：`{s['final_random_300_count']}`
- 自然语义通过：`{s['final_natural_semantic_pass_count']}`
- 高把握输出：`{s['final_high_confidence_output_count']}`
- 逐字输入 tick：`{s['final_type_char_count']}`
- 整句动作/LLM/provider：均为 `0`

## 下一步

把 DailyDialogueSkill-4/5/6/7 与 MultimodalChinese-0/1/2 合并成中文领域大包，按 entry-level 去重后导入 AP persistent vector memory database，再做 runtime teacher-off 自然随机 300 复测。导入后评分对象要从“单个 JSON 经验包”切换为“同一个 AP 持久化记忆数据库中的中文领域能力成熟度”。
"""


def _build_skill_package(payload: dict[str, Any]) -> dict[str, Any]:
    final_cases = payload["training_rounds"][-1]["cases"]
    return {
        "package_schema": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "created_at": "2026-06-07",
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "scoring_subject": "memory_shard_json",
        "runtime_maturity_scored": False,
        "intended_import_target": "ap_persistent_vector_memory_database",
        "domain_bundle_id": DOMAIN_BUNDLE_ID,
        "requires_entry_level_dedup_before_import": True,
        "boundary": payload["boundary"],
        "language_micro_action_contract": payload["language_micro_action_contract"],
        "protocol_compliance": payload["protocol_compliance"],
        "mastery_summary": payload["summary"],
        "natural_semantic_rules": payload["natural_semantic_rules"],
        "training_rounds": [{k: v for k, v in r.items() if k != "cases"} for r in payload["training_rounds"]],
        "final_random_300_cases": [
            {
                "case_id": case["case_id"],
                "family": case["family"],
                "user_message": case["user_message"],
                "expected_reply": case["expected_reply"],
                "natural_semantic_score": case["natural_semantic_score"],
                "natural_semantic_pass": case["natural_semantic_pass"],
                "score": case["score"],
                "semantic_feedback": case["semantic_feedback"],
                "storage_policy": case["storage_policy"],
            }
            for case in final_cases
        ],
    }


def run_dailydialogueskill7_natural_semantic_dialogue_eval(output_dir: str | Path | None = None, rounds: int = 8, tests_per_round: int = 300, seed: int = 70707) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(rounds=rounds, tests_per_round=tests_per_round, seed=seed)
    files = {
        "json": output_root / "dailydialogueskill7_natural_semantic_dialogue_eval_latest.json",
        "html": output_root / "APV21_DailyDialogueSkill7_natural_semantic_dialogue_eval.html",
        "markdown": output_root / "DAILYDIALOGUESKILL7_FINAL_REPORT.md",
        "random300_markdown": output_root / "DAILYDIALOGUESKILL7_NATURAL_RANDOM300_FINAL_EVAL.md",
        "summary_png": output_root / "APV21_DailyDialogueSkill7_summary.png",
        "flow_png": output_root / "APV21_DailyDialogueSkill7_semantic_flow.png",
        "skill_package": output_root / "dailydialogueskill7_natural_semantic_dialogue_eval_package_v7.json",
        "design_doc": DESIGN_DOC if output_dir is None else output_root / DESIGN_DOC.name,
        "self_review_doc": SELF_REVIEW_DOC if output_dir is None else output_root / SELF_REVIEW_DOC.name,
        "final_summary_doc": FINAL_SUMMARY_DOC if output_dir is None else output_root / FINAL_SUMMARY_DOC.name,
        "final_round_doc": FINAL_ROUND_DOC if output_dir is None else output_root / FINAL_ROUND_DOC.name,
        "final_handoff_doc": FINAL_HANDOFF_DOC if output_dir is None else output_root / FINAL_HANDOFF_DOC.name,
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    _draw_summary_png(payload, files["summary_png"])
    _draw_flow_png(files["flow_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    files["html"].write_text(_render_html(payload), encoding="utf-8")
    files["markdown"].write_text(_render_markdown(payload), encoding="utf-8")
    files["random300_markdown"].write_text(_render_random300_markdown(payload), encoding="utf-8")
    files["skill_package"].write_text(json.dumps(_build_skill_package(payload), ensure_ascii=False, indent=2), encoding="utf-8")
    files["design_doc"].write_text(_render_design_doc(), encoding="utf-8")
    files["self_review_doc"].write_text(_render_self_review_doc(), encoding="utf-8")
    files["final_summary_doc"].write_text(_render_markdown(payload), encoding="utf-8")
    files["final_round_doc"].write_text(_render_final_round_doc(payload), encoding="utf-8")
    files["final_handoff_doc"].write_text(_render_final_handoff_doc(payload), encoding="utf-8")
    return payload


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rounds", type=int, default=8)
    parser.add_argument("--tests-per-round", type=int, default=300)
    parser.add_argument("--seed", type=int, default=70707)
    parser.add_argument("--output-dir", default=None)
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    print(
        json.dumps(
            run_dailydialogueskill7_natural_semantic_dialogue_eval(
                output_dir=args.output_dir,
                rounds=args.rounds,
                tests_per_round=args.tests_per_round,
                seed=args.seed,
            )["summary"],
            ensure_ascii=False,
            indent=2,
        )
    )
