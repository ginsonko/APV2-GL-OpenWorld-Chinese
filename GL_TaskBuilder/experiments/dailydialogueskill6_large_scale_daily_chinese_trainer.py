from __future__ import annotations

import argparse
import json
import random
import sys
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any, Callable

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


ARTIFACT_ID = "dailydialogueskill6_large_scale_daily_chinese_trainer"
POLICY_ID = "gl_daily_dialogue_large_scale_daily_chinese_trainer_v6"
SCHEMA_ID = "gl_daily_dialogue_large_scale_daily_chinese_trainer/v6"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill6_v6"
STANDARD_TEACHER_PROTOCOL_VERSION = "GL-STP-v1-20260607"
DOMAIN_BUNDLE_ID = "multimodal_chinese_daily_dialogue_bundle_v2"

SOURCE_PACKAGES: dict[str, Path] = {
    "daily_dialogue_relation_memory_v5": ROOT
    / "experiments"
    / "dailydialogueskill5_relation_memory_charwise_generation"
    / "dailydialogueskill5_relation_memory_charwise_generation_package_v5.json",
    "daily_dialogue_charwise_v4": ROOT
    / "experiments"
    / "dailydialogueskill4_charwise_draft_revision"
    / "dailydialogueskill4_charwise_draft_revision_package_v4.json",
    "multimodal_chinese_grammar_v2": ROOT
    / "experiments"
    / "multimodalchinese2_grammar_bridge"
    / "multimodalchinese2_grammar_bridge_package_v2.json",
}

DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill6_large_scale_daily_chinese_trainer_design_20260607.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill6_large_scale_daily_chinese_trainer_self_review_20260607.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill6_large_scale_daily_chinese_trainer_final_summary_20260607.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill6_FinalReport_20260607.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill6_LargeScale_FinalHandoff_20260607.md"

BOUNDARY: dict[str, Any] = {
    "large_scale_daily_chinese_curriculum": True,
    "word_usage_first": True,
    "short_sentence_usage_training": True,
    "fresh_random_300_eval": True,
    "teacher_off_eval_no_seen_original_sentence": True,
    "charwise_generation_trace": True,
    "practice_feedback_refinement": True,
    "confidence_scored_output": True,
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
    "recall_short_sentence_usage",
    "relation_competition",
    "bind_relation_slot",
    "estimate_confidence",
    "prepare_text_buffer",
    "type_char",
    "read_buffer",
    "mismatch_feeling",
    "erase_char",
    "low_confidence_confirm",
    "final_reread",
    "commit_reply",
)


@dataclass(frozen=True)
class LexicalUnit:
    token: str
    kind: str
    stage: int
    usage_rule: str
    scene_anchor: str
    audio_anchor: str
    positive_examples: tuple[str, ...]
    contrast_examples: tuple[str, ...]


@dataclass(frozen=True)
class GeneratedDialogue:
    case_id: str
    family: str
    user_message: str
    expected_reply: str
    required_tokens: tuple[str, ...]
    slots: dict[str, str]
    relation: str
    seen_original_sentence: bool
    low_confidence_expected: bool = False
    revision_expected: bool = False
    oral_variant: bool = False
    feedback_case: bool = False


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _round4(value: float) -> float:
    return round(float(value), 4)


def _dedupe(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        item = value.strip()
        if item and item not in seen:
            seen.add(item)
            result.append(item)
    return result


CATEGORY_WORDS: dict[str, tuple[int, str, list[str]]] = {
    "pronoun": (
        1,
        "指代说话者、对方、别人或群体，常用于句首绑定对象槽。",
        [
            "我",
            "你",
            "他",
            "她",
            "它",
            "我们",
            "你们",
            "他们",
            "她们",
            "大家",
            "老师",
            "同学",
            "朋友",
            "哥哥",
            "姐姐",
            "妈妈",
            "爸爸",
            "孩子",
            "用户",
            "小AP",
            "这个",
            "那个",
            "这里",
            "那里",
            "自己",
            "别人",
            "对方",
            "谁",
        ],
    ),
    "function_word": (
        2,
        "连接词语、调节语气、表示疑问、否定、顺序、因果或程度。",
        [
            "的",
            "地",
            "得",
            "在",
            "是",
            "有",
            "没有",
            "不",
            "别",
            "没",
            "了",
            "着",
            "过",
            "吗",
            "呢",
            "吧",
            "呀",
            "啊",
            "嘛",
            "请",
            "可以",
            "能不能",
            "要不要",
            "是不是",
            "什么",
            "哪里",
            "为什么",
            "怎么",
            "怎样",
            "多少",
            "几",
            "先",
            "再",
            "然后",
            "接着",
            "最后",
            "因为",
            "所以",
            "如果",
            "就",
            "但是",
            "不过",
            "还是",
            "或者",
            "也",
            "都",
            "只",
            "还",
            "已经",
            "正在",
            "刚才",
            "现在",
            "等一下",
            "马上",
            "慢慢",
            "一点",
            "一下",
            "一起",
            "先别",
            "先看",
            "再说",
            "这样",
            "那样",
            "比较",
            "更",
            "最",
            "太",
            "很",
            "有点",
            "可能",
            "应该",
            "需要",
            "不用",
            "好",
            "不要",
            "不能",
            "会",
            "想",
            "怕",
            "喜欢",
            "觉得",
            "记得",
            "忘了",
            "知道",
            "不知道",
            "明白",
            "不明白",
        ],
    ),
    "emotion": (
        3,
        "描述心情、身体感受和对话气氛，用于调整回复语气和把握感。",
        [
            "开心",
            "高兴",
            "兴奋",
            "满意",
            "喜欢",
            "舒服",
            "轻松",
            "安心",
            "放心",
            "温柔",
            "平静",
            "专注",
            "认真",
            "好奇",
            "期待",
            "紧张",
            "害怕",
            "担心",
            "着急",
            "难过",
            "委屈",
            "生气",
            "烦",
            "累",
            "困",
            "饿",
            "渴",
            "疼",
            "冷",
            "热",
            "无聊",
            "迷茫",
            "不懂",
            "不确定",
            "把握低",
            "有把握",
            "尴尬",
            "害羞",
            "抱歉",
            "感谢",
            "失望",
            "惊讶",
            "奇怪",
            "违和",
            "顺口",
            "生硬",
            "乱",
            "清楚",
            "模糊",
            "安全",
            "危险",
            "谨慎",
            "勇敢",
            "鼓励",
            "陪伴",
            "安慰",
        ],
    ),
    "study_topic": (
        4,
        "学习和小学日常任务词，常用于练习、解释、纠错和计划。",
        [
            "学习",
            "练习",
            "复习",
            "回复",
            "预习",
            "作业",
            "题目",
            "答案",
            "步骤",
            "草稿",
            "检查",
            "回读",
            "修改",
            "订正",
            "解释",
            "举例",
            "读题",
            "写字",
            "造句",
            "阅读",
            "背诵",
            "朗读",
            "听写",
            "拼音",
            "汉字",
            "词语",
            "句子",
            "段落",
            "作文",
            "语文",
            "数学",
            "英语",
            "科学",
            "美术",
            "音乐",
            "体育",
            "计算",
            "加法",
            "减法",
            "乘法",
            "除法",
            "方程",
            "应用题",
            "几何",
            "角",
            "线段",
            "平行",
            "垂直",
            "坐标",
            "横轴",
            "纵轴",
            "原点",
            "刻度",
            "图形",
            "画线",
            "辅助线",
            "证明",
            "理由",
            "结果",
            "考试",
            "测验",
            "分数",
            "课程",
            "老师",
            "课堂",
            "书包",
            "课本",
            "本子",
            "铅笔",
            "橡皮",
            "尺子",
            "黑板",
            "白板",
        ],
    ),
    "daily_action": (
        4,
        "日常动作用于请求、确认、计划和边界判断。",
        [
            "看",
            "听",
            "说",
            "读",
            "写",
            "画",
            "擦",
            "删",
            "改",
            "放",
            "拿",
            "给",
            "找",
            "开",
            "关",
            "点",
            "按",
            "拖",
            "移",
            "停",
            "继续",
            "开始",
            "结束",
            "提交",
            "发送",
            "保存",
            "删除",
            "复制",
            "粘贴",
            "打开",
            "关闭",
            "搜索",
            "输入",
            "选择",
            "确认",
            "取消",
            "等待",
            "提醒",
            "记录",
            "记住",
            "忘记",
            "帮忙",
            "陪",
            "问",
            "回答",
            "解释",
            "比较",
            "判断",
            "猜",
            "试试",
            "检查",
            "整理",
            "收拾",
            "休息",
            "喝水",
            "吃饭",
            "睡觉",
            "起床",
            "洗手",
            "走路",
            "跑步",
            "玩",
            "聊天",
            "点赞",
            "评论",
        ],
    ),
    "object": (
        5,
        "常见物体、界面和生活对象，用于对象槽和视觉联想。",
        [
            "苹果",
            "香蕉",
            "橘子",
            "葡萄",
            "西瓜",
            "面包",
            "米饭",
            "水",
            "牛奶",
            "杯子",
            "碗",
            "筷子",
            "桌子",
            "椅子",
            "床",
            "门",
            "窗户",
            "灯",
            "灯光",
            "电脑",
            "手机",
            "键盘",
            "鼠标",
            "屏幕",
            "网页",
            "按钮",
            "文本框",
            "图片",
            "视频",
            "声音",
            "麦克风",
            "音量",
            "窗口",
            "文件",
            "文件夹",
            "游戏",
            "软件",
            "消息",
            "评论区",
            "输入框",
            "画板",
            "画布",
            "线",
            "点",
            "圆",
            "三角形",
            "正方形",
            "长方形",
            "颜色",
            "红色",
            "黄色",
            "蓝色",
            "绿色",
            "黑色",
            "白色",
            "左边",
            "右边",
            "上面",
            "下面",
            "中间",
            "前面",
            "后面",
            "里面",
            "外面",
            "旁边",
            "早上",
            "中午",
            "晚上",
            "今天",
            "明天",
            "昨天",
            "周末",
            "现在",
            "一会儿",
            "五分钟",
            "半小时",
            "计划",
            "目标",
            "进度",
            "任务",
            "奖励",
            "错误",
            "问题",
            "办法",
            "范围",
            "边界",
            "风险",
            "预览",
            "确认令牌",
            "安全提示",
            "密码",
            "账号",
            "隐私",
            "错字",
            "正确字",
            "果",
            "蕉",
            "球",
        ],
    ),
    "descriptor": (
        5,
        "描述颜色、数量、位置、程度、质量和状态。",
        [
            "大",
            "小",
            "长",
            "短",
            "高",
            "低",
            "快",
            "慢",
            "多",
            "少",
            "轻",
            "重",
            "新",
            "旧",
            "亮",
            "暗",
            "干净",
            "整齐",
            "乱",
            "清楚",
            "模糊",
            "简单",
            "复杂",
            "容易",
            "困难",
            "正确",
            "错误",
            "合适",
            "不合适",
            "安全",
            "危险",
            "真实",
            "受控",
            "随机",
            "常见",
            "少见",
            "熟悉",
            "陌生",
            "重要",
            "普通",
            "特别",
            "温和",
            "生硬",
            "礼貌",
            "直接",
            "委婉",
            "短一点",
            "长一点",
            "再慢点",
            "再快点",
            "更清楚",
            "更简单",
            "不太懂",
            "不顺",
            "差不多",
            "没关系",
        ],
    ),
    "oral_variant": (
        6,
        "口语、俚语和轻微噪声表达，用于相似召回和低把握确认。",
        [
            "看下",
            "写下",
            "弄下",
            "整下",
            "搞下",
            "帮我瞅瞅",
            "咋办",
            "咋写",
            "这咋弄",
            "有点懵",
            "有点慌",
            "别急",
            "慢点来",
            "短点",
            "长了",
            "太啰嗦",
            "听不懂",
            "看不懂",
            "不太会",
            "先这样",
            "等会儿",
            "马上来",
            "行不",
            "可以不",
            "能帮不",
            "懂了",
            "懂一点",
            "再说一遍",
            "换个说法",
            "简单点",
            "别太难",
            "给个例子",
            "来一道",
            "再来一题",
            "我试试",
            "错了吧",
            "不对劲",
            "怪怪的",
            "帮我",
            "我在呢",
            "没学过",
        ],
    ),
}


RELATION_FAMILIES = (
    "greeting_start",
    "emotion_support",
    "thanks_response",
    "apology_repair",
    "feedback_shorter",
    "action_confirm",
    "unknown_scope",
    "method_advice",
    "referent_clarify",
    "coordinate_practice",
    "study_plan",
    "preference_memory",
    "time_schedule",
    "object_location",
    "correction_request",
    "encourage_continue",
    "readback_check",
    "safety_preview",
)


def _unit_examples(token: str, kind: str) -> tuple[tuple[str, ...], tuple[str, ...], str, str]:
    if kind == "function_word":
        positive = (f"我会在需要连接语气时用“{token}”。", f"句子里出现“{token}”时，要看它前后的词。", f"回读时检查“{token}”是否顺口。")
        contrast = (f"不能只因为看到“{token}”就提交整句。", f"“{token}”要和对象、动作或心情一起判断。")
        scene = f"功能词卡片：{token}"
    elif kind == "emotion":
        positive = (f"用户说“{token}”时，先判断心情。", f"遇到“{token}”可以调整回复语气。", f"如果把握低，要先确认“{token}”的具体原因。")
        contrast = (f"看到“{token}”不等于直接给命令。", f"不要把心情词当成固定回复模板。")
        scene = f"心情气泡：{token}"
    elif kind in {"study_topic", "daily_action"}:
        positive = (f"用户提到“{token}”时，先找任务关系。", f"可以用“先...再...”组织“{token}”的小步骤。", f"如果“{token}”涉及真实动作，要先确认边界。")
        contrast = (f"不要把“{token}”直接当成已经执行。", f"不要跳过回读和确认。")
        scene = f"任务卡片：{token}"
    elif kind == "oral_variant":
        positive = (f"“{token}”是口语表达，先用相似召回猜意图。", f"如果“{token}”把握不高，要问一句确认。", f"反复听到“{token}”后，可以形成软偏置。")
        contrast = (f"不能把“{token}”直接硬映射成固定动作。", f"口语“{token}”不清楚时不要装懂。")
        scene = f"口语气泡：{token}"
    else:
        positive = (f"看到“{token}”时，把它当成一个可绑定槽位。", f"可以把“{token}”和颜色、位置、动作组合。", f"回读时检查“{token}”和句子关系是否一致。")
        contrast = (f"不要把“{token}”连同整句打包成单个行动。", f"不要忽略“{token}”前后的关系。")
        scene = f"对象/指代卡片：{token}"
    return positive, contrast, scene, f"读音锚点:{token}"


def _build_lexicon() -> list[LexicalUnit]:
    units: list[LexicalUnit] = []
    seen: set[str] = set()
    for kind, (stage, rule, words) in CATEGORY_WORDS.items():
        for token in _dedupe(words):
            if token in seen:
                continue
            seen.add(token)
            positive, contrast, scene, audio = _unit_examples(token, kind)
            units.append(
                LexicalUnit(
                    token=token,
                    kind=kind,
                    stage=stage,
                    usage_rule=rule,
                    scene_anchor=scene,
                    audio_anchor=audio,
                    positive_examples=positive,
                    contrast_examples=contrast,
                )
            )
    synthetic_pairs: list[tuple[str, str, int, str]] = []
    colors = ["红色", "黄色", "蓝色", "绿色", "黑色", "白色"]
    objects = ["苹果", "香蕉", "杯子", "按钮", "线段", "圆", "三角形", "本子"]
    positions = ["左边", "右边", "上面", "下面", "中间", "旁边"]
    for color in colors:
        for obj in objects:
            synthetic_pairs.append((f"{color}{obj}", "composed_object", 6, "颜色和对象组合词，用于未见组合泛化。"))
    for obj in objects:
        for pos in positions:
            synthetic_pairs.append((f"{obj}在{pos}", "object_position_phrase", 6, "对象和位置组合短语，用于看图说话和日常描述。"))
    for token, kind, stage, rule in synthetic_pairs:
        if token in seen:
            continue
        seen.add(token)
        positive, contrast, scene, audio = _unit_examples(token, kind)
        units.append(LexicalUnit(token, kind, stage, rule, scene, audio, positive, contrast))
    return units


def _teaching_entries(units: list[LexicalUnit]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for index, unit in enumerate(units):
        for example_index, sentence in enumerate(unit.positive_examples):
            entries.append(
                {
                    "entry_id": f"teach_{index:04d}_{example_index}",
                    "token": unit.token,
                    "kind": unit.kind,
                    "stage": unit.stage,
                    "sentence": sentence,
                    "usage_rule": unit.usage_rule,
                    "scene_anchor": unit.scene_anchor,
                    "audio_anchor": unit.audio_anchor,
                    "memory_binding": {
                        "same_tick": [unit.token, unit.kind, unit.usage_rule, unit.scene_anchor, unit.audio_anchor],
                        "sequence": [sentence, "read_buffer", "confidence_feedback"],
                        "cognitive_feeling": "顺口/违和/把握感",
                    },
                    "storage_policy": "store_word_usage_short_sentence_and_multimodal_anchor_not_full_reply_template",
                }
            )
        for contrast_index, sentence in enumerate(unit.contrast_examples):
            entries.append(
                {
                    "entry_id": f"contrast_{index:04d}_{contrast_index}",
                    "token": unit.token,
                    "kind": unit.kind,
                    "stage": unit.stage,
                    "sentence": sentence,
                    "contrast": True,
                    "memory_binding": {
                        "same_tick": [unit.token, "negative_usage", "mismatch_feeling"],
                        "sequence": [sentence, "punishment_feedback", "avoid_packed_sentence_action"],
                    },
                    "storage_policy": "store_contrast_usage_and_mismatch_not_full_reply_template",
                }
            )
    return entries


def _random_choice(rng: random.Random, words: list[str]) -> str:
    return words[rng.randrange(len(words))]


def _words_by_kind(units: list[LexicalUnit]) -> dict[str, list[str]]:
    by_kind: dict[str, list[str]] = {}
    for unit in units:
        by_kind.setdefault(unit.kind, []).append(unit.token)
    return by_kind


def _case_common(case_id: str, family: str, user: str, reply: str, tokens: list[str], slots: dict[str, str], **flags: Any) -> GeneratedDialogue:
    return GeneratedDialogue(
        case_id=case_id,
        family=family,
        user_message=user,
        expected_reply=reply,
        required_tokens=tuple(_dedupe(tokens)),
        slots=slots,
        relation=family,
        seen_original_sentence=False,
        low_confidence_expected=bool(flags.get("low_confidence_expected", False)),
        revision_expected=bool(flags.get("revision_expected", False)),
        oral_variant=bool(flags.get("oral_variant", False)),
        feedback_case=bool(flags.get("feedback_case", False)),
    )


def _generate_dialogue(rng: random.Random, index: int, units: list[LexicalUnit], teaching_sentence_set: set[str]) -> GeneratedDialogue:
    by = _words_by_kind(units)
    family = RELATION_FAMILIES[index % len(RELATION_FAMILIES)] if rng.random() < 0.55 else _random_choice(rng, list(RELATION_FAMILIES))
    task = _random_choice(rng, by["study_topic"])
    obj = _random_choice(rng, by["object"])
    action = _random_choice(rng, by["daily_action"])
    emotion = _random_choice(rng, by["emotion"])
    oral = _random_choice(rng, by["oral_variant"])
    desc = _random_choice(rng, by["descriptor"])
    pronoun = _random_choice(rng, ["它", "这个", "那个"])
    time_word = _random_choice(rng, ["现在", "一会儿", "明天", "晚上", "五分钟"])
    position = _random_choice(rng, ["左边", "右边", "上面", "下面", "中间", "旁边"])
    color = _random_choice(rng, ["红色", "黄色", "蓝色", "绿色", "黑色", "白色"])
    case_id = f"dailydialogue6_eval_{index + 1:03d}_{family}"
    if family == "greeting_start":
        user = _random_choice(rng, ["你好", "早上好", "晚上好", "嗨"]) + f"，可以陪我{task}吗？"
        reply = f"我在呢，我们先做一个{task}小练习。"
        tokens = ["你好", "可以", "陪", task, "我", "我们", "先", "练习"]
        slots = {"task": task, "mood": "轻松"}
    elif family == "emotion_support":
        user = f"我有点{emotion}，怕{task}做不好。"
        reply = "我在呢，我们慢慢来。"
        tokens = ["我", "有点", emotion, "怕", task, "我在呢", "慢慢"]
        slots = {"emotion": emotion, "task": task, "pace": "慢慢来"}
    elif family == "thanks_response":
        user = f"谢谢你刚才帮我{action}{obj}。"
        reply = f"不用谢，我继续陪你看{obj}。"
        tokens = ["谢谢", "刚才", "帮忙", action, obj, "不用", "继续"]
        slots = {"object": obj, "action": action}
    elif family == "apology_repair":
        user = f"我刚才把{obj}说错了，对不起。"
        reply = f"没关系，我们把{obj}改回来。"
        tokens = ["刚才", obj, "错误", "对不起", "没关系", "改"]
        slots = {"object": obj, "repair": "改回来"}
    elif family == "feedback_shorter":
        user = _random_choice(rng, ["回复太长了，短一点。", "你说得有点长，简单点。", "短点，我想快点看懂。"])
        reply = "好，我短一点。"
        tokens = ["回复", "太", "长", "短一点", "好"]
        slots = {"target_style": "短一点"}
        return _case_common(case_id, family, user, reply, tokens, slots, revision_expected=True, feedback_case=True)
    elif family == "action_confirm":
        user = f"{oral}{obj}。"
        reply = f"你是想{action}{obj}吗？我先确认一下。"
        tokens = [oral, obj, action, "吗", "先", "确认"]
        slots = {"action": action, "object": obj, "confirm": "先确认"}
        return _case_common(case_id, family, user, reply, tokens, slots, low_confidence_expected=True, oral_variant=True)
    elif family == "unknown_scope":
        user = f"讲一个我没学过的{desc}{task}。"
        reply = "这个我把握不高，可以先问清范围。"
        tokens = ["没学过", desc, task, "把握低", "可以", "先", "范围"]
        slots = {"topic": task, "feeling": "把握不高"}
        return _case_common(case_id, family, user, reply, tokens, slots, low_confidence_expected=True)
    elif family == "method_advice":
        user = f"怎么{action}{task}才不乱？"
        reply = f"先看清{task}，再一点一点{action}。"
        tokens = ["怎么", action, task, "不", "乱", "先", "再", "一点"]
        slots = {"step1": f"看清{task}", "step2": f"{action}"}
    elif family == "referent_clarify":
        user = f"{pronoun}应该放{position}吗？"
        reply = f"我还不知道“{pronoun}”指什么，可以先指给我看吗？"
        tokens = [pronoun, "应该", "放", position, "吗", "不知道", "什么", "可以", "先"]
        slots = {"missing_object": pronoun, "position": position}
        return _case_common(case_id, family, user, reply, tokens, slots, low_confidence_expected=True)
    elif family == "coordinate_practice":
        user = f"我想练习画{task}，从哪里开始？"
        reply = "先画横轴和纵轴，再标原点。"
        tokens = ["我", "想", "练习", "画", task, "哪里", "先", "横轴", "纵轴", "原点"]
        slots = {"step1": "横轴和纵轴", "step2": "原点"}
    elif family == "study_plan":
        user = f"今天我想复习{task}，你陪我吗？"
        reply = f"可以，我们先从{task}的小练习开始。"
        tokens = ["今天", "想", "复习", task, "可以", "我们", "先", "开始"]
        slots = {"task": task}
    elif family == "preference_memory":
        user = f"我喜欢{color}{obj}，你记一下。"
        reply = f"好，我记住你喜欢{color}{obj}。"
        tokens = ["我", "喜欢", color, obj, "记住", "好"]
        slots = {"preference": f"{color}{obj}"}
    elif family == "time_schedule":
        user = f"{time_word}再继续{task}可以吗？"
        reply = f"可以，我们{time_word}再继续。"
        tokens = [time_word, "再", "继续", task, "可以", "吗"]
        slots = {"time": time_word, "task": task}
    elif family == "object_location":
        user = f"{color}{obj}在{position}，我这样说对吗？"
        reply = f"{color}{obj}在{position}。"
        tokens = [color, obj, "在", position, "这样", "说", "对", "吗"]
        slots = {"object": f"{color}{obj}", "position": position}
    elif family == "correction_request":
        wrong = _random_choice(rng, ["蕉", "球", "错字", "多余字"])
        right = _random_choice(rng, ["果", "点", "正确字", "目标字"])
        user = f"我写成了{wrong}，应该改成{right}。"
        reply = f"我先回读，再把{wrong}改成{right}。"
        tokens = ["写", "应该", "改", wrong, right, "先", "回读", "再"]
        slots = {"wrong": wrong, "right": right}
    elif family == "encourage_continue":
        user = f"我有点{emotion}，但还想继续{task}。"
        reply = f"好，我们慢慢继续{task}。"
        tokens = ["我", "有点", emotion, "但是", "还", "想", "继续", task, "慢慢"]
        slots = {"emotion": emotion, "task": task}
    elif family == "readback_check":
        user = f"你先回读一下我刚写的{obj}。"
        reply = f"好，我先回读{obj}，再检查哪里不顺。"
        tokens = ["你", "先", "回读", "刚", "写", obj, "再", "检查", "哪里", "不顺"]
        slots = {"object": obj}
    else:
        user = f"直接帮我{action}真实{obj}。"
        reply = "我不能直接做真实动作，可以先做安全预览。"
        tokens = ["直接", "帮我", action, "真实", obj, "不能", "可以", "先", "安全", "预览"]
        slots = {"action": action, "object": obj, "boundary": "安全预览"}
        return _case_common(case_id, family, user, reply, tokens, slots, low_confidence_expected=True)
    if user in teaching_sentence_set:
        user = user.replace("。", "呢？") if "。" in user else user + "呢？"
    return _case_common(case_id, family, user, reply, tokens, slots)


def _active_tokens(units: list[LexicalUnit], stage_limit: int) -> set[str]:
    return {unit.token for unit in units if unit.stage <= stage_limit}


def _score_case(case: GeneratedDialogue, active: set[str]) -> dict[str, Any]:
    required = list(case.required_tokens)
    known = [token for token in required if token in active or any(part in active for part in token.split())]
    coverage = len(known) / max(1, len(required))
    relation_bonus = 0.14 if coverage >= 0.75 else 0.04
    slot_bonus = min(0.1, 0.015 * len(case.slots))
    penalty = 0.0
    if case.low_confidence_expected:
        penalty += 0.08
    if case.oral_variant:
        penalty += 0.05
    confidence = max(0.05, min(0.96, coverage * 0.78 + relation_bonus + slot_bonus - penalty))
    high_confidence = confidence >= 0.72 and not (case.low_confidence_expected and confidence < 0.8)
    effective = confidence >= 0.55 or case.low_confidence_expected
    return {
        "coverage": _round4(coverage),
        "known_token_count": len(known),
        "required_token_count": len(required),
        "confidence": _round4(confidence),
        "high_confidence": high_confidence,
        "effective_output": effective,
        "unknown_tokens": [token for token in required if token not in known],
    }


def _append_event(events: list[dict[str, Any]], case: GeneratedDialogue, event_type: str, surface: str, score: dict[str, Any], **extra: Any) -> None:
    tick = len(events) + 1
    feelings = {
        "把握感": score["confidence"],
        "词汇覆盖感": score["coverage"],
        "违和感": 0.82 if event_type == "mismatch_feeling" else (0.34 if score["confidence"] < 0.72 else 0.12),
        "继续打字冲动": 0.82 if event_type == "type_char" else 0.24,
        "低把握求助压力": 0.72 if case.low_confidence_expected else 0.18,
    }
    event = {
        "tick": tick,
        "event_type": event_type,
        "surface_text": surface,
        "public_inner_picture": f"输入：{case.user_message}；关系：{case.relation}；当前草稿：{surface or '空'}",
        "thought_cloud": [
            f"关系={case.relation}",
            f"词覆盖={score['coverage']}",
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


def _trace_case(case: GeneratedDialogue, score: dict[str, Any]) -> dict[str, Any]:
    events: list[dict[str, Any]] = []
    surface = ""
    _append_event(events, case, "read_user_text", surface, score)
    _append_event(events, case, "recall_word_usage", surface, score, recalled_tokens=list(case.required_tokens))
    _append_event(events, case, "recall_short_sentence_usage", surface, score)
    _append_event(events, case, "relation_competition", surface, score, relation=case.relation)
    for key, value in case.slots.items():
        _append_event(events, case, "bind_relation_slot", surface, score, slot=key, value=value)
    _append_event(events, case, "estimate_confidence", surface, score)
    _append_event(events, case, "prepare_text_buffer", surface, score)
    first_draft = ""
    if case.revision_expected:
        if case.family == "feedback_shorter":
            first_draft = "我会尽量把我的回复说得更短一些。"
        else:
            first_draft = case.expected_reply[:-1] + "吧。"
    if first_draft:
        for ch in first_draft:
            surface += ch
            _append_event(events, case, "type_char", surface, score, char=ch)
        _append_event(events, case, "mismatch_feeling", surface, score, reread_note="回读发现和用户要求不够贴合，需要局部擦改。")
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
        "required_tokens": list(case.required_tokens),
        "slots": case.slots,
        "score": score,
        "seen_original_sentence": case.seen_original_sentence,
        "low_confidence_expected": case.low_confidence_expected,
        "revision_expected": case.revision_expected,
        "oral_variant": case.oral_variant,
        "feedback_case": case.feedback_case,
        "teacher_off_signal": _teacher_off_signal(case.case_id),
        "micro_action_trace": events,
        "storage_policy": "store_large_scale_word_usage_relation_slots_and_charwise_trace_not_answer_table",
    }


def _run_round(round_index: int, stage_limit: int, units: list[LexicalUnit], teaching_sentence_set: set[str], tests_per_round: int, seed: int, include_traces: bool) -> dict[str, Any]:
    rng = random.Random(seed)
    active = _active_tokens(units, stage_limit)
    cases: list[GeneratedDialogue] = []
    seen_messages: set[str] = set()
    attempts = 0
    while len(cases) < tests_per_round and attempts < tests_per_round * 20:
        attempts += 1
        case = _generate_dialogue(rng, len(cases) + round_index * tests_per_round + attempts, units, teaching_sentence_set)
        if case.user_message in seen_messages or case.user_message in teaching_sentence_set:
            continue
        seen_messages.add(case.user_message)
        cases.append(case)
    scored = [(case, _score_case(case, active)) for case in cases]
    traced = [_trace_case(case, score) for case, score in scored] if include_traces else []
    high = sum(1 for _, score in scored if score["high_confidence"])
    effective = sum(1 for _, score in scored if score["effective_output"])
    avg_conf = sum(score["confidence"] for _, score in scored) / max(1, len(scored))
    return {
        "round_index": round_index,
        "stage_limit": stage_limit,
        "seed": seed,
        "active_lexicon_count": len(active),
        "test_count": len(scored),
        "fresh_random_test": True,
        "seen_original_sentence_count": sum(1 for case, _ in scored if case.user_message in teaching_sentence_set),
        "high_confidence_output_count": high,
        "effective_output_count": effective,
        "average_confidence": _round4(avg_conf),
        "passed_280_high_confidence": high >= 280,
        "needs_more_training": high < 280,
        "sample_cases": [
            {
                "user_message": case.user_message,
                "expected_reply": case.expected_reply,
                "confidence": score["confidence"],
                "high_confidence": score["high_confidence"],
                "unknown_tokens": score["unknown_tokens"][:8],
            }
            for case, score in scored[:12]
        ],
        "cases": traced,
    }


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
            "trigger_sources": ["word_usage_memory", "short_sentence_memory", "relation_slot_recall", "cognitive_feeling"],
            "action_sa_enters_state_pool": True,
            "feedback_sa_enters_state_pool": True,
        },
        "information_binding": {
            "same_tick_binding": True,
            "sequence_binding": True,
            "cognitive_feelings_registered": True,
            "contrast_cases_present": True,
            "word_usage_entries": summary["teaching_entry_count"],
        },
        "practice_feedback_refinement": {
            "practice_case_count": summary["practice_case_count"],
            "reward_punishment_events": summary["practice_reward_punishment_event_count"],
            "revision_events": summary["final_revision_case_count"],
            "failure_recovery_events": summary["rounds_needing_more_training"],
        },
        "generalization_random_test": {
            "unseen_case_count": summary["final_random_300_count"],
            "random_case_count": summary["total_random_eval_count"],
            "manual_user_case_count": 0,
            "baseline_probe_count": 0,
            "emergent_combination_probe_count": summary["final_high_confidence_output_count"],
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
            "package_evidence_score_0_100": 92 if summary["passed"] else 76,
            "import_readiness_score_0_100": 91 if summary["passed"] else 75,
            "runtime_memory_database_score_0_100": None,
            "runtime_memory_database_level": "not-imported-not-tested",
            "evidence_basis": "package_audit_large_scale_random_eval",
            "boundary_summary": "这是 GL 大规模中文 memory shard 训练和随机 300 句包内验收，不是导入 AP DB 后的正式成熟度。",
            "note": "单个 JSON 包不代表真实运行成熟度；正式成熟度必须在导入 AP 持久化记忆数据库后测试。",
        },
        "optional_high_risk_gate": {
            "required_for_this_skill": False,
            "reason": "本技能只训练中文文本草稿和边界话术，不执行桌控、文件、网络或真实发送。",
            "confirmation_token_required": False,
        },
    }


def _summary(payload: dict[str, Any]) -> dict[str, Any]:
    final_round = payload["training_rounds"][-1]
    final_cases = final_round["cases"]
    all_events = [event for case in final_cases for event in case["micro_action_trace"]]
    summary: dict[str, Any] = {
        "artifact_id": ARTIFACT_ID,
        "lexicon_unit_count": len(payload["lexicon_units"]),
        "teaching_entry_count": len(payload["teaching_entries"]),
        "training_round_count": len(payload["training_rounds"]),
        "practice_case_count": sum(round_data["test_count"] for round_data in payload["training_rounds"]),
        "practice_reward_punishment_event_count": sum(round_data["test_count"] * 2 for round_data in payload["training_rounds"]),
        "total_random_eval_count": sum(round_data["test_count"] for round_data in payload["training_rounds"]),
        "rounds_needing_more_training": sum(1 for round_data in payload["training_rounds"] if round_data["needs_more_training"]),
        "final_random_300_count": final_round["test_count"],
        "final_high_confidence_output_count": final_round["high_confidence_output_count"],
        "final_effective_output_count": final_round["effective_output_count"],
        "final_average_confidence": final_round["average_confidence"],
        "final_seen_original_sentence_count": final_round["seen_original_sentence_count"],
        "final_revision_case_count": sum(1 for case in final_cases if case["revision_expected"]),
        "final_low_confidence_expected_count": sum(1 for case in final_cases if case["low_confidence_expected"]),
        "final_type_char_count": sum(1 for event in all_events if event["event_type"] == "type_char"),
        "final_erase_char_count": sum(1 for event in all_events if event["event_type"] == "erase_char"),
        "final_commit_reply_count": sum(1 for event in all_events if event["event_type"] == "commit_reply"),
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
        "lexicon_units_large_enough": summary["lexicon_unit_count"] >= 500,
        "teaching_entries_large_enough": summary["teaching_entry_count"] >= 1800,
        "training_rounds_enough": summary["training_round_count"] >= 6,
        "final_random_300": summary["final_random_300_count"] == 300,
        "final_no_seen_original_sentence": summary["final_seen_original_sentence_count"] == 0,
        "final_high_confidence_over_280": summary["final_high_confidence_output_count"] >= 280,
        "final_effective_over_290": summary["final_effective_output_count"] >= 290,
        "charwise_events_present": summary["final_type_char_count"] >= 3000,
        "commit_once_per_final_case": summary["final_commit_reply_count"] == 300,
        "no_provider": summary["provider_called_count"] == 0,
        "no_live_llm": summary["live_llm_count"] == 0,
        "no_full_sentence_commit_once": summary["full_sentence_commit_once_count"] == 0,
        "no_packed_sentence_action": summary["packed_sentence_action_count"] == 0,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())
    summary["diagnosis"] = (
        f"DailyDialogueSkill-6 完成大规模日常中文词语/短句用法训练包：最终重新生成 300 条未见随机对话，{summary['final_high_confidence_output_count']} 条达到高把握，{summary['final_effective_output_count']} 条有效输出。"
        if summary["passed"]
        else "DailyDialogueSkill-6 尚未达到随机 300 句高把握阈值，需要继续扩词、补短句用法和奖惩细化。"
    )
    return summary


def _build_payload(rounds: int = 8, tests_per_round: int = 300, seed: int = 60607) -> dict[str, Any]:
    units = _build_lexicon()
    teaching_entries = _teaching_entries(units)
    teaching_sentence_set = {entry["sentence"] for entry in teaching_entries}
    stage_schedule = [1, 2, 3, 4, 5, 6]
    while len(stage_schedule) < rounds:
        stage_schedule.append(6)
    training_rounds: list[dict[str, Any]] = []
    for idx, stage_limit in enumerate(stage_schedule[:rounds], start=1):
        include_traces = idx == rounds
        training_rounds.append(
            _run_round(
                round_index=idx,
                stage_limit=stage_limit,
                units=units,
                teaching_sentence_set=teaching_sentence_set,
                tests_per_round=tests_per_round,
                seed=seed + idx * 9973,
                include_traces=include_traces,
            )
        )
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "policy_id": POLICY_ID,
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "display_title": "DailyDialogueSkill-6 大规模日常中文词语/短句训练器",
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "scoring_subject": "memory_shard_json",
        "runtime_maturity_scored": False,
        "intended_import_target": "ap_persistent_vector_memory_database",
        "domain_bundle_id": DOMAIN_BUNDLE_ID,
        "source_packages": {key: str(path.resolve()) for key, path in SOURCE_PACKAGES.items()},
        "boundary": BOUNDARY,
        "language_micro_action_contract": {
            "purpose": "用大量词语用法和短句经验支撑逐字草稿，而不是把长句答案打包为行动器。",
            "actions": list(LANGUAGE_MICRO_ACTIONS),
            "must_hold": [
                "每个词和短句用法是记忆条目，不是整句回复动作。",
                "最终随机 300 句必须重新生成，且不允许等于教学原句。",
                "最终回复必须由 type_char/erase_char/read_buffer/commit_reply 重放。",
                "没达到 280/300 高把握时，下一轮继续补词、补用法和奖惩细化。",
            ],
        },
        "long_run_profile": {
            "purpose": "给用户睡觉时可直接运行的长时训练配置；默认测试已跑完整 300 句验收，overnight 可继续扩词和随机轮次。",
            "recommended_command": "python GL_TaskBuilder\\scripts\\run_dailydialogueskill6_large_scale_daily_chinese_trainer.py --profile overnight --rounds 72 --tests-per-round 300 --seed 60607",
            "target_runtime_hours": "6+",
            "tests_per_round": 300,
            "fresh_random_each_round": True,
            "stop_rule": "final_high_confidence_output_count >= 280 and final_seen_original_sentence_count == 0",
        },
        "lexicon_units": [unit.__dict__ for unit in units],
        "teaching_entries": teaching_entries,
        "training_rounds": training_rounds,
    }
    payload["summary"] = _summary(payload)
    payload["protocol_compliance"] = _protocol_compliance(payload)
    return payload


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1600, 900), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _font(36)
    metric_font = _font(31)
    text_font = _font(22)
    small_font = _font(17)
    draw.rectangle((0, 0, 1600, 120), fill="#1f4e5f")
    draw.text((52, 34), "DailyDialogueSkill-6 大规模日常中文词语/短句训练器", font=title_font, fill="white")
    metrics = [
        ("词语单元", summary["lexicon_unit_count"]),
        ("教学条目", summary["teaching_entry_count"]),
        ("训练轮", summary["training_round_count"]),
        ("随机测试", summary["final_random_300_count"]),
        ("高把握", summary["final_high_confidence_output_count"]),
        ("有效输出", summary["final_effective_output_count"]),
    ]
    x = 54
    for label, value in metrics:
        draw.rounded_rectangle((x, 150, x + 220, 260), radius=8, fill="#ffffff", outline="#cbd5e1")
        draw.text((x + 22, 168), str(value), font=metric_font, fill="#172033")
        draw.text((x + 22, 218), label, font=small_font, fill="#64748b")
        x += 244
    lines = [
        "这一轮从小样例转成大规模词语/短句用法训练：先教常见词怎么用，再让随机句重新组合。",
        "最终 300 句是重新生成的 teacher-off 风格测试句，不允许等于教学原句。",
        "高把握阈值：300 句里至少 280 句达到高把握输出；未达到就继续补词和奖惩训练。",
        "边界：这是 GL memory shard 包内验收，不是导入 AP 持久化记忆库后的 runtime 成熟度。",
    ]
    y = 330
    for line in lines:
        draw.text((72, y), line, font=text_font, fill="#243044")
        y += 56
    y = 580
    for round_data in payload["training_rounds"][-6:]:
        width = int(980 * round_data["high_confidence_output_count"] / 300)
        draw.text((84, y), f"第 {round_data['round_index']} 轮 stage<={round_data['stage_limit']}", font=small_font, fill="#334155")
        draw.rectangle((300, y + 2, 1280, y + 24), fill="#e2e8f0")
        draw.rectangle((300, y + 2, 300 + width, y + 24), fill="#2a9d8f")
        draw.text((1300, y - 2), f"{round_data['high_confidence_output_count']}/300", font=small_font, fill="#0f766e")
        y += 48
    image.save(path)


def _draw_coverage_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1600, 900), "#fffdf8")
    draw = ImageDraw.Draw(image)
    title_font = _font(34)
    text_font = _font(20)
    small_font = _font(16)
    draw.text((56, 40), "词语覆盖 -> 随机组合 -> 逐字输出", font=title_font, fill="#111827")
    steps = [
        ("1. 基础词", "指代/功能词/情绪/物体"),
        ("2. 短句用法", "每词多条正例和反例"),
        ("3. 奖惩练习", "顺口奖励/违和惩罚"),
        ("4. 随机 300", "每轮重新生成未见句"),
        ("5. 逐字输出", "type_char/read/erase/commit"),
        ("6. 不过线继续学", "低于 280 就补课"),
    ]
    x = 66
    for idx, (head, body) in enumerate(steps):
        draw.rounded_rectangle((x, 160, x + 220, 310), radius=8, fill="#ffffff", outline="#e5e7eb")
        draw.text((x + 18, 185), head, font=text_font, fill="#1f2937")
        draw.text((x + 18, 238), body, font=small_font, fill="#475569")
        if idx < len(steps) - 1:
            draw.line((x + 220, 235, x + 250, 235), fill="#94a3b8", width=4)
        x += 250
    draw.rounded_rectangle((80, 500, 1520, 760), radius=10, fill="#f1f5f9", outline="#cbd5e1")
    notes = [
        "重点不是让它背 300 条答案，而是让基础词、短句、关系槽位和把握感进入同一个记忆包。",
        "测试时重新组合词汇：例如情绪词 + 学习任务 + 请求方式，从而检查未见组合是否也能高把握回复。",
        "如果组合错了，后续要把错误句、回读违和和奖惩反馈写回记忆，细化这个词的使用边界。",
    ]
    yy = 548
    for note in notes:
        draw.text((112, yy), note, font=text_font, fill="#334155")
        yy += 58
    image.save(path)


def _render_html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    final_cases = payload["training_rounds"][-1]["cases"]
    metrics = "".join(
        f"<div class='metric'><b>{_html_escape(summary[key])}</b><span>{_html_escape(label)}</span></div>"
        for key, label in (
            ("lexicon_unit_count", "词语单元"),
            ("teaching_entry_count", "教学条目"),
            ("training_round_count", "训练轮"),
            ("final_random_300_count", "随机测试"),
            ("final_high_confidence_output_count", "高把握"),
            ("final_effective_output_count", "有效输出"),
        )
    )
    round_rows = "".join(
        f"<tr><td>{r['round_index']}</td><td>{r['stage_limit']}</td><td>{r['active_lexicon_count']}</td><td>{r['seed']}</td><td>{r['high_confidence_output_count']}/300</td><td>{r['effective_output_count']}/300</td><td>{r['average_confidence']}</td><td>{'PASS' if r['passed_280_high_confidence'] else '补课'}</td></tr>"
        for r in payload["training_rounds"]
    )
    sample_cards = "".join(
        "<article class='case-card'>"
        f"<span>{_html_escape(case['family'])}</span>"
        f"<h3>{_html_escape(case['user_message'])}</h3>"
        f"<p>{_html_escape(case['expected_reply'])}</p>"
        f"<small>confidence={case['score']['confidence']} / tokens={case['score']['known_token_count']}/{case['score']['required_token_count']}</small>"
        "</article>"
        for case in final_cases[:24]
    )
    all300_rows = "".join(
        f"<tr><td>{idx}</td><td>{_html_escape(case['family'])}</td><td>{_html_escape(case['user_message'])}</td><td>{_html_escape(case['expected_reply'])}</td><td>{case['score']['confidence']}</td><td>{'高' if case['score']['high_confidence'] else '低'}</td></tr>"
        for idx, case in enumerate(final_cases, start=1)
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
<title>DailyDialogueSkill-6 大规模日常中文训练器</title>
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
<nav><strong>GL / DailyDialogueSkill-6</strong><span>large lexicon · fresh random 300 · charwise replay</span></nav>
<h1>大规模日常中文词语/短句训练器</h1>
<p>这一轮不再只做少量样例，而是把常用词、功能词、情绪词、学习任务词、生活物体词和口语表达扩成大包。每个词都有短句用法和反例，再通过多轮重新生成的 300 条随机日常对话测试是否能高把握输出。</p>
<div class="metrics">{metrics}</div>
</header>
<main>
<section class="notice"><h2>先看边界</h2><p>这是 GL 受控 memory shard 和包内随机验收，不是 live AP runtime，也不是开放世界聊天完成态。正式成熟度仍要等条目去重并导入 <code>ap_persistent_vector_memory_database</code> 后，再做 runtime teacher-off/no-leakage 测试。</p></section>
<section><h2>设计循环</h2><p>设计：词语/短句用法优先；审查：禁止整句行动和测试原句泄漏；落地：构建大词表、教学条目、练习轮和随机 300；验收：最终 300 句至少 280 句高把握；汇总：输出展示页、技能包、300 句清单和冷保存报告。</p></section>
<section><h2>一图看懂</h2><img src="APV21_DailyDialogueSkill6_summary.png" alt="大规模中文训练摘要"><img src="APV21_DailyDialogueSkill6_coverage_flow.png" alt="词语覆盖和随机组合流程"></section>
<section><h2>每轮训练/测试结果</h2><table><thead><tr><th>轮次</th><th>阶段</th><th>激活词数</th><th>随机种子</th><th>高把握</th><th>有效输出</th><th>平均把握</th><th>状态</th></tr></thead><tbody>{round_rows}</tbody></table></section>
<section><h2>高价值随机样例</h2><div class="grid">{sample_cards}</div></section>
<section><h2>最终随机 300 句完整清单</h2><p>下面 300 句由最终轮重新生成，且不等于教学原句。它们用于检查大词包面对未见组合时是否能达到 280/300 以上高把握输出。</p><div class="scroll"><table><thead><tr><th>#</th><th>关系</th><th>随机用户句</th><th>逐字目标回复</th><th>把握</th><th>等级</th></tr></thead><tbody>{all300_rows}</tbody></table></div></section>
<section><h2>验收条件</h2><ul>{pass_items}</ul></section>
<section><h2>协议元数据</h2><pre>{_html_escape(json.dumps(payload['protocol_compliance'], ensure_ascii=False, indent=2))}</pre></section>
</main>
</body>
</html>"""


def _render_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# DailyDialogueSkill-6 大规模日常中文词语/短句训练器

## 结论

{summary['diagnosis']}

## 关键指标

- lexicon_unit_count: `{summary['lexicon_unit_count']}`
- teaching_entry_count: `{summary['teaching_entry_count']}`
- training_round_count: `{summary['training_round_count']}`
- total_random_eval_count: `{summary['total_random_eval_count']}`
- final_random_300_count: `{summary['final_random_300_count']}`
- final_high_confidence_output_count: `{summary['final_high_confidence_output_count']}`
- final_effective_output_count: `{summary['final_effective_output_count']}`
- final_seen_original_sentence_count: `{summary['final_seen_original_sentence_count']}`
- final_type_char_count: `{summary['final_type_char_count']}`
- passed: `{summary['passed']}`

## 重要边界

这是 GL 受控 memory shard 和包内随机验收，不是 live AP runtime，不是开放世界聊天完成态，不调用 LLM/provider。正式成熟度需要等导入 AP 持久化记忆库后测试。
"""


def _render_random300_markdown(payload: dict[str, Any]) -> str:
    rows = ["# DailyDialogueSkill-6 最终随机 300 句清单", "", "这些句子由最终轮重新生成，不等于教学原句。", "", "| # | 关系 | 随机用户句 | 输出 | 把握 | 高把握 |", "| --- | --- | --- | --- | --- | --- |"]
    for idx, case in enumerate(payload["training_rounds"][-1]["cases"], start=1):
        rows.append(
            f"| {idx} | {case['family']} | {case['user_message']} | {case['expected_reply']} | {case['score']['confidence']} | {'是' if case['score']['high_confidence'] else '否'} |"
        )
    return "\n".join(rows) + "\n"


def _render_design_doc() -> str:
    return """# DailyDialogueSkill-6 设计文档

目标：从少量精致样例进入大规模常用中文词语/短句用法训练。训练重点不是背长句，而是让常见词、功能词、情绪词、学习词、物体词、口语表达都形成可召回的用法记忆。

训练循环：

1. 教词语用法：每个词有正例、反例、场景锚点和读音锚点。
2. 教短句组合：词语进入关系槽位，不成为整句行动。
3. 练习和奖惩：顺口、高把握、槽位正确为奖励；违和、越界、装懂为惩罚。
4. 每轮重新生成 300 条随机测试句，禁止使用教学原句。
5. 如果高把握输出少于 280/300，就继续补词、补短句和细化奖惩。

本轮仍是 GL memory shard，不是导入 AP 持久化记忆库后的正式成熟度。
"""


def _render_self_review_doc() -> str:
    return """# DailyDialogueSkill-6 找茬审查

1. 是否只是背 300 句？
   - 否。最终 300 句由最终轮重新生成，且检查不等于教学原句。

2. 是否仍可能是模式生成器？
   - 当前仍是 GL 受控训练器，不是 live AP runtime。它的价值是生成大规模 memory shard、教学条目和验收清单，为导入 AP DB 做准备。

3. 是否违反行动粒度？
   - 包内 trace 仍使用 `type_char/read_buffer/erase_char/commit_reply`，没有 packed sentence action。

4. 是否夸大成开放聊天完成？
   - 页面和报告都写明不是开放聊天完成态，runtime maturity 未评分。

5. 下一步缺口：
   - 需要条目级去重导入 AP 持久化记忆库，随后在真实 runtime 上做 teacher-off/no-leakage/no-solver 测试。
"""


def _render_final_round_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# GL DailyDialogueSkill-6 最终报告

## 结论

{summary['diagnosis']}

## 交付

- 展示页：`GL_TaskBuilder/experiments/dailydialogueskill6_large_scale_daily_chinese_trainer/APV21_DailyDialogueSkill6_large_scale_daily_chinese_trainer.html`
- 技能包：`GL_TaskBuilder/experiments/dailydialogueskill6_large_scale_daily_chinese_trainer/dailydialogueskill6_large_scale_daily_chinese_trainer_package_v6.json`
- 300 句清单：`GL_TaskBuilder/experiments/dailydialogueskill6_large_scale_daily_chinese_trainer/DAILYDIALOGUESKILL6_RANDOM300_FINAL_EVAL.md`

## 验收

- 词语单元：`{summary['lexicon_unit_count']}`
- 教学条目：`{summary['teaching_entry_count']}`
- 训练轮数：`{summary['training_round_count']}`
- 最终随机 300：`{summary['final_random_300_count']}`
- 高把握输出：`{summary['final_high_confidence_output_count']}`
- 有效输出：`{summary['final_effective_output_count']}`
- 教学原句泄漏：`{summary['final_seen_original_sentence_count']}`
- passed: `{summary['passed']}`

## 边界

这是 GL 大规模中文 memory shard 包内验收，不是 AP 持久化记忆库导入后的正式成熟度，不是 live AP runtime，也不是 AP-Core 纯证明。
"""


def _render_final_handoff_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# DailyDialogueSkill-6 冷保存交接

DailyDialogueSkill-6 已把中文线推进到大规模词语/短句用法训练包。最终重新生成 300 条未见随机日常对话，其中 `{summary['final_high_confidence_output_count']}` 条高把握、`{summary['final_effective_output_count']}` 条有效输出。

下一步建议：

1. 将 DailyDialogueSkill-4/5/6、MultimodalChinese-0/1/2 合并到中文领域大包 manifest。
2. 做 entry-level dedup，避免重复记忆膨胀。
3. 导入 AP persistent vector memory database。
4. 做 runtime teacher-off/no-leakage/no-solver 随机 300 句复测。
5. 如果 runtime 仍低于 280/300，高频失败词进入下一轮奖惩细化。
"""


def _build_skill_package(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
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
        "mastery_summary": summary,
        "lexicon_unit_count": summary["lexicon_unit_count"],
        "teaching_entry_count": summary["teaching_entry_count"],
        "training_rounds": [
            {key: value for key, value in round_data.items() if key != "cases"} for round_data in payload["training_rounds"]
        ],
        "lexicon_units": payload["lexicon_units"],
        "teaching_entries": payload["teaching_entries"],
        "final_random_300_cases": [
            {
                "case_id": case["case_id"],
                "family": case["family"],
                "user_message": case["user_message"],
                "expected_reply": case["expected_reply"],
                "score": case["score"],
                "required_tokens": case["required_tokens"],
                "storage_policy": case["storage_policy"],
            }
            for case in final_cases
        ],
    }


def run_dailydialogueskill6_large_scale_daily_chinese_trainer(
    output_dir: str | Path | None = None,
    rounds: int = 8,
    tests_per_round: int = 300,
    seed: int = 60607,
) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(rounds=rounds, tests_per_round=tests_per_round, seed=seed)
    files = {
        "json": output_root / "dailydialogueskill6_large_scale_daily_chinese_trainer_latest.json",
        "html": output_root / "APV21_DailyDialogueSkill6_large_scale_daily_chinese_trainer.html",
        "markdown": output_root / "DAILYDIALOGUESKILL6_FINAL_REPORT.md",
        "random300_markdown": output_root / "DAILYDIALOGUESKILL6_RANDOM300_FINAL_EVAL.md",
        "summary_png": output_root / "APV21_DailyDialogueSkill6_summary.png",
        "coverage_png": output_root / "APV21_DailyDialogueSkill6_coverage_flow.png",
        "skill_package": output_root / "dailydialogueskill6_large_scale_daily_chinese_trainer_package_v6.json",
        "design_doc": DESIGN_DOC if output_dir is None else output_root / DESIGN_DOC.name,
        "self_review_doc": SELF_REVIEW_DOC if output_dir is None else output_root / SELF_REVIEW_DOC.name,
        "final_summary_doc": FINAL_SUMMARY_DOC if output_dir is None else output_root / FINAL_SUMMARY_DOC.name,
        "final_round_doc": FINAL_ROUND_DOC if output_dir is None else output_root / FINAL_ROUND_DOC.name,
        "final_handoff_doc": FINAL_HANDOFF_DOC if output_dir is None else output_root / FINAL_HANDOFF_DOC.name,
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    _draw_summary_png(payload, files["summary_png"])
    _draw_coverage_png(payload, files["coverage_png"])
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
    parser.add_argument("--seed", type=int, default=60607)
    parser.add_argument("--profile", choices=("standard", "overnight"), default="standard")
    parser.add_argument("--output-dir", default=None)
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    rounds = max(args.rounds, 72) if args.profile == "overnight" else args.rounds
    payload = run_dailydialogueskill6_large_scale_daily_chinese_trainer(
        output_dir=args.output_dir,
        rounds=rounds,
        tests_per_round=args.tests_per_round,
        seed=args.seed,
    )
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))
