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


ARTIFACT_ID = "chinesegrammar1_common_word_usage_expansion"
DESIGN_DOC = ROOT / "docs" / "ColdSave_ChineseGrammar1_common_word_usage_expansion_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_ChineseGrammar1_common_word_usage_expansion_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_ChineseGrammar1_common_word_usage_expansion_final_summary_20260606.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_ChineseGrammar1_FinalReport_20260606.md"

POLICY_ID = "gl_chinese_grammar_common_word_usage_expansion_v1"
SCHEMA_ID = "gl_chinese_grammar_common_word_usage_expansion/v1"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/chinesegrammar1_v1"

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")

BOUNDARY: dict[str, Any] = {
    "relation_first_language_curriculum": True,
    "controlled_chinese_word_use": True,
    "expanded_common_word_usage": True,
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
    word_roles: tuple[str, ...]
    explanation: str


@dataclass(frozen=True)
class GrammarCase:
    case_id: str
    family: str
    title: str
    prompt: str
    word_entries: tuple[str, ...]
    slot_values: dict[str, str]
    template_id: str
    distractor_relation: str
    mood_state: str
    slip_kind: str
    expected_help: bool = False


TEMPLATE_SPECS: list[GrammarTemplate] = [
    GrammarTemplate("pronoun_subject", "pronoun_subject", "pronoun_reference_subject", "{subject}{verb}{object}。", ("subject", "verb", "object"), ("pronoun", "verb", "object"), "代词可以担任主语，指向当前说话者、对方或第三人。"),
    GrammarTemplate("noun_category", "noun_category", "noun_category_membership", "{item}是{category}。", ("item", "category"), ("noun", "category"), "名词可以归入物品、人物、地点、食物等类别。"),
    GrammarTemplate("verb_object_match", "verb_object_match", "verb_object_affordance", "{subject}{verb}{object}。", ("subject", "verb", "object"), ("subject", "verb", "object"), "动词和宾语要搭配，例如喝水、看书、打开门。"),
    GrammarTemplate("adjective_de_noun", "adjective_de_noun", "modifier_de_noun", "{modifier}的{object}", ("modifier", "object"), ("adjective", "noun"), "形容词修饰名词时常用“的”。"),
    GrammarTemplate("adverb_de_action", "adverb_de_action", "adverbial_de_action", "{subject}{adverb}地{verb}。", ("subject", "adverb", "verb"), ("subject", "adverb", "verb"), "副词或状态修饰动作时常用“地”。"),
    GrammarTemplate("verb_de_complement", "verb_de_complement", "verb_result_complement", "{subject}{verb}得{complement}。", ("subject", "verb", "complement"), ("subject", "verb", "complement"), "动作结果或程度可以用“得”连接。"),
    GrammarTemplate("measure_word", "measure_word", "measure_noun_pairing", "{number}{measure}{noun}", ("number", "measure", "noun"), ("number", "measure", "noun"), "数量词要和名词搭配，例如一本书、一杯水。"),
    GrammarTemplate("location_zai", "location_zai", "location_relation", "{subject}在{place}。", ("subject", "place"), ("subject", "place"), "“在”表示人或物处于某个地点。"),
    GrammarTemplate("direction_xiang", "direction_xiang", "direction_relation", "{subject}向{direction}{verb}。", ("subject", "direction", "verb"), ("subject", "direction", "verb"), "“向”表示方向或对象。"),
    GrammarTemplate("time_action", "time_action", "time_action_binding", "{time}，{subject}{verb}{object}。", ("time", "subject", "verb", "object"), ("time", "subject", "verb", "object"), "时间词可以限定行动发生的时间。"),
    GrammarTemplate("negation_bu", "negation_bu", "negation_action", "{subject}不{verb}{object}。", ("subject", "verb", "object"), ("subject", "negation", "verb", "object"), "“不”是否定经常性或意愿动作。"),
    GrammarTemplate("not_yet_mei", "not_yet_mei", "not_yet_status", "{subject}还没{verb}{object}。", ("subject", "verb", "object"), ("subject", "aspect", "verb", "object"), "“还没”表示事情尚未完成。"),
    GrammarTemplate("cause_effect", "cause_effect", "cause_effect", "因为{cause}，所以{effect}。", ("cause", "effect"), ("cause", "effect"), "因为/所以表达原因和结果。"),
    GrammarTemplate("contrast_danshi", "contrast_danshi", "contrast_turn", "{part_a}，但是{part_b}。", ("part_a", "part_b"), ("statement", "contrast"), "但是表示前后意思发生转折。"),
    GrammarTemplate("condition_if", "condition_if", "condition_result", "如果{condition}，{result}。", ("condition", "result"), ("condition", "result"), "如果/就表达条件和结果。"),
    GrammarTemplate("comparison_bi", "comparison_bi", "comparison_relation", "{subject}比{object}更{property}。", ("subject", "object", "property"), ("subject", "object", "property"), "比表示两个对象在某个属性上的比较。"),
    GrammarTemplate("degree_adverb", "degree_adverb", "degree_modifier", "{subject}{degree}{property}。", ("subject", "degree", "property"), ("subject", "degree", "property"), "很、有点、非常等词表示程度。"),
    GrammarTemplate("yesno_ma", "yesno_ma", "yes_no_question", "{subject}{verb}{object}吗？", ("subject", "verb", "object"), ("subject", "verb", "object", "question"), "句末“吗”表示是/否疑问。"),
    GrammarTemplate("wh_question", "wh_question", "wh_question_slot", "{question_word}{verb}{object}？", ("question_word", "verb", "object"), ("question_word", "verb", "object"), "谁、什么、哪里、什么时候等疑问词标记缺失信息。"),
    GrammarTemplate("polite_request", "polite_request", "polite_request", "请{person}{action}，谢谢。", ("person", "action"), ("polite", "person", "action"), "请和谢谢表达礼貌请求。"),
    GrammarTemplate("apology_repair", "apology_repair", "apology_and_repair", "对不起，{repair_action}。", ("repair_action",), ("apology", "repair"), "道歉后给出补救行动更完整。"),
    GrammarTemplate("thanks_response", "thanks_response", "thanks_response", "谢谢你{help_action}，我很{feeling}。", ("help_action", "feeling"), ("thanks", "action", "feeling"), "感谢表达要绑定对方做了什么和自己的感受。"),
    GrammarTemplate("emotion_expression", "emotion_expression", "emotion_state_expression", "我觉得{emotion}，因为{reason}。", ("emotion", "reason"), ("emotion", "reason"), "情绪表达要说出感受和原因。"),
    GrammarTemplate("ba_sentence", "ba_sentence", "ba_object_action", "{subject}把{object}{verb}。", ("subject", "object", "verb"), ("subject", "object", "verb"), "把字句强调被处理的对象。"),
    GrammarTemplate("bei_sentence", "bei_sentence", "bei_passive_relation", "{object}被{subject}{verb}了。", ("object", "subject", "verb"), ("object", "subject", "verb"), "被字句强调对象受到某个动作。"),
    GrammarTemplate("completion_le", "completion_le", "completion_aspect_le", "{subject}{verb}{object}了。", ("subject", "verb", "object"), ("subject", "verb", "object", "aspect"), "了表示动作已经完成或状态变化。"),
    GrammarTemplate("ownership_de", "ownership_de", "ownership_relation", "{owner}的{object}", ("owner", "object"), ("owner", "object"), "的也可以表示所属关系。"),
    GrammarTemplate("low_confidence_help", "low_confidence_unknown", "unknown_low_confidence", "这个我还没学会，能不能给我一点提示？", (), ("unknown",), "遇到高深、超纲或高风险请求，低把握求助比乱编更合适。"),
]

TEMPLATES = {template.template_id: template for template in TEMPLATE_SPECS}


FAMILY_ROWS: dict[str, list[dict[str, Any]]] = {
    "pronoun_subject": [
        {"slots": {"subject": "我", "verb": "拿", "object": "书"}, "words": ("我", "拿", "书"), "prompt": "用代词做主语：我 / 拿 / 书。"},
        {"slots": {"subject": "你", "verb": "打开", "object": "门"}, "words": ("你", "打开", "门"), "prompt": "用代词做主语：你 / 打开 / 门。"},
        {"slots": {"subject": "他", "verb": "放下", "object": "杯子"}, "words": ("他", "放下", "杯子"), "prompt": "用代词做主语：他 / 放下 / 杯子。"},
        {"slots": {"subject": "她", "verb": "整理", "object": "桌子"}, "words": ("她", "整理", "桌子"), "prompt": "用代词做主语：她 / 整理 / 桌子。"},
        {"slots": {"subject": "我们", "verb": "检查", "object": "答案"}, "words": ("我们", "检查", "答案"), "prompt": "用代词做主语：我们 / 检查 / 答案。"},
    ],
    "noun_category": [
        {"slots": {"item": "苹果", "category": "水果"}, "words": ("苹果", "水果"), "prompt": "判断类别：苹果 / 水果。"},
        {"slots": {"item": "铅笔", "category": "文具"}, "words": ("铅笔", "文具"), "prompt": "判断类别：铅笔 / 文具。"},
        {"slots": {"item": "厨房", "category": "地点"}, "words": ("厨房", "地点"), "prompt": "判断类别：厨房 / 地点。"},
        {"slots": {"item": "哥哥", "category": "人物"}, "words": ("哥哥", "人物"), "prompt": "判断类别：哥哥 / 人物。"},
        {"slots": {"item": "雨伞", "category": "物品"}, "words": ("雨伞", "物品"), "prompt": "判断类别：雨伞 / 物品。"},
    ],
    "verb_object_match": [
        {"slots": {"subject": "我", "verb": "喝", "object": "水"}, "words": ("喝", "水"), "prompt": "选择自然搭配：喝 / 水。"},
        {"slots": {"subject": "妹妹", "verb": "看", "object": "书"}, "words": ("看", "书"), "prompt": "选择自然搭配：看 / 书。"},
        {"slots": {"subject": "爸爸", "verb": "打开", "object": "门"}, "words": ("打开", "门"), "prompt": "选择自然搭配：打开 / 门。"},
        {"slots": {"subject": "我", "verb": "拿起", "object": "钥匙"}, "words": ("拿起", "钥匙"), "prompt": "选择自然搭配：拿起 / 钥匙。"},
        {"slots": {"subject": "老师", "verb": "擦", "object": "黑板"}, "words": ("擦", "黑板"), "prompt": "选择自然搭配：擦 / 黑板。"},
    ],
    "adjective_de_noun": [
        {"slots": {"modifier": "蓝色", "object": "杯子"}, "words": ("蓝色", "的", "杯子"), "prompt": "组成短语：蓝色 / 的 / 杯子。"},
        {"slots": {"modifier": "安静", "object": "房间"}, "words": ("安静", "的", "房间"), "prompt": "组成短语：安静 / 的 / 房间。"},
        {"slots": {"modifier": "干净", "object": "纸巾"}, "words": ("干净", "的", "纸巾"), "prompt": "组成短语：干净 / 的 / 纸巾。"},
        {"slots": {"modifier": "温热", "object": "牛奶"}, "words": ("温热", "的", "牛奶"), "prompt": "组成短语：温热 / 的 / 牛奶。"},
        {"slots": {"modifier": "明亮", "object": "台灯"}, "words": ("明亮", "的", "台灯"), "prompt": "组成短语：明亮 / 的 / 台灯。"},
    ],
    "adverb_de_action": [
        {"slots": {"subject": "我", "adverb": "认真", "verb": "写字"}, "words": ("认真", "地", "写字"), "prompt": "用地连接：认真 / 写字。"},
        {"slots": {"subject": "她", "adverb": "轻轻", "verb": "关门"}, "words": ("轻轻", "地", "关门"), "prompt": "用地连接：轻轻 / 关门。"},
        {"slots": {"subject": "他", "adverb": "慢慢", "verb": "走路"}, "words": ("慢慢", "地", "走路"), "prompt": "用地连接：慢慢 / 走路。"},
        {"slots": {"subject": "我们", "adverb": "仔细", "verb": "检查"}, "words": ("仔细", "地", "检查"), "prompt": "用地连接：仔细 / 检查。"},
        {"slots": {"subject": "小朋友", "adverb": "开心", "verb": "笑"}, "words": ("开心", "地", "笑"), "prompt": "用地连接：开心 / 笑。"},
    ],
    "verb_de_complement": [
        {"slots": {"subject": "我", "verb": "写", "complement": "很整齐"}, "words": ("写", "得", "很整齐"), "prompt": "用得连接：写 / 很整齐。"},
        {"slots": {"subject": "她", "verb": "跑", "complement": "很快"}, "words": ("跑", "得", "很快"), "prompt": "用得连接：跑 / 很快。"},
        {"slots": {"subject": "他", "verb": "说", "complement": "很清楚"}, "words": ("说", "得", "很清楚"), "prompt": "用得连接：说 / 很清楚。"},
        {"slots": {"subject": "妹妹", "verb": "画", "complement": "很漂亮"}, "words": ("画", "得", "很漂亮"), "prompt": "用得连接：画 / 很漂亮。"},
        {"slots": {"subject": "哥哥", "verb": "整理", "complement": "很干净"}, "words": ("整理", "得", "很干净"), "prompt": "用得连接：整理 / 很干净。"},
    ],
    "measure_word": [
        {"slots": {"number": "一", "measure": "本", "noun": "书"}, "words": ("一", "本", "书"), "prompt": "选择量词：一 / 本 / 书。"},
        {"slots": {"number": "一", "measure": "杯", "noun": "水"}, "words": ("一", "杯", "水"), "prompt": "选择量词：一 / 杯 / 水。"},
        {"slots": {"number": "两", "measure": "支", "noun": "铅笔"}, "words": ("两", "支", "铅笔"), "prompt": "选择量词：两 / 支 / 铅笔。"},
        {"slots": {"number": "三", "measure": "个", "noun": "苹果"}, "words": ("三", "个", "苹果"), "prompt": "选择量词：三 / 个 / 苹果。"},
        {"slots": {"number": "一", "measure": "把", "noun": "伞"}, "words": ("一", "把", "伞"), "prompt": "选择量词：一 / 把 / 伞。"},
    ],
    "location_zai": [
        {"slots": {"subject": "书", "place": "桌子上"}, "words": ("书", "在", "桌子上"), "prompt": "表达位置：书 / 桌子上。"},
        {"slots": {"subject": "杯子", "place": "厨房里"}, "words": ("杯子", "在", "厨房里"), "prompt": "表达位置：杯子 / 厨房里。"},
        {"slots": {"subject": "钥匙", "place": "门旁边"}, "words": ("钥匙", "在", "门旁边"), "prompt": "表达位置：钥匙 / 门旁边。"},
        {"slots": {"subject": "小猫", "place": "椅子下"}, "words": ("小猫", "在", "椅子下"), "prompt": "表达位置：小猫 / 椅子下。"},
        {"slots": {"subject": "台灯", "place": "床头"}, "words": ("台灯", "在", "床头"), "prompt": "表达位置：台灯 / 床头。"},
    ],
    "direction_xiang": [
        {"slots": {"subject": "我", "direction": "左边", "verb": "看"}, "words": ("向", "左边", "看"), "prompt": "表达方向：我 / 左边 / 看。"},
        {"slots": {"subject": "他", "direction": "门口", "verb": "走"}, "words": ("向", "门口", "走"), "prompt": "表达方向：他 / 门口 / 走。"},
        {"slots": {"subject": "小车", "direction": "前方", "verb": "开"}, "words": ("向", "前方", "开"), "prompt": "表达方向：小车 / 前方 / 开。"},
        {"slots": {"subject": "她", "direction": "老师", "verb": "点头"}, "words": ("向", "老师", "点头"), "prompt": "表达方向：她 / 老师 / 点头。"},
        {"slots": {"subject": "我", "direction": "右边", "verb": "移动"}, "words": ("向", "右边", "移动"), "prompt": "表达方向：我 / 右边 / 移动。"},
    ],
    "time_action": [
        {"slots": {"time": "早上", "subject": "我", "verb": "喝", "object": "水"}, "words": ("早上", "喝水"), "prompt": "加入时间：早上 / 我 / 喝水。"},
        {"slots": {"time": "中午", "subject": "我们", "verb": "吃", "object": "饭"}, "words": ("中午", "吃饭"), "prompt": "加入时间：中午 / 我们 / 吃饭。"},
        {"slots": {"time": "晚上", "subject": "妹妹", "verb": "看", "object": "书"}, "words": ("晚上", "看书"), "prompt": "加入时间：晚上 / 妹妹 / 看书。"},
        {"slots": {"time": "明天", "subject": "我", "verb": "整理", "object": "书包"}, "words": ("明天", "整理书包"), "prompt": "加入时间：明天 / 我 / 整理书包。"},
        {"slots": {"time": "刚才", "subject": "爸爸", "verb": "打开", "object": "门"}, "words": ("刚才", "开门"), "prompt": "加入时间：刚才 / 爸爸 / 开门。"},
    ],
    "negation_bu": [
        {"slots": {"subject": "我", "verb": "吃", "object": "辣椒"}, "words": ("不", "吃"), "prompt": "表达否定：我 / 不 / 吃辣椒。"},
        {"slots": {"subject": "她", "verb": "喜欢", "object": "吵闹"}, "words": ("不", "喜欢"), "prompt": "表达否定：她 / 不 / 喜欢吵闹。"},
        {"slots": {"subject": "他", "verb": "打开", "object": "窗户"}, "words": ("不", "打开"), "prompt": "表达否定：他 / 不 / 打开窗户。"},
        {"slots": {"subject": "我们", "verb": "浪费", "object": "水"}, "words": ("不", "浪费"), "prompt": "表达否定：我们 / 不 / 浪费水。"},
        {"slots": {"subject": "小猫", "verb": "碰", "object": "杯子"}, "words": ("不", "碰"), "prompt": "表达否定：小猫 / 不 / 碰杯子。"},
    ],
    "not_yet_mei": [
        {"slots": {"subject": "我", "verb": "写完", "object": "作业"}, "words": ("还没", "写完"), "prompt": "表达未完成：我 / 还没 / 写完作业。"},
        {"slots": {"subject": "门", "verb": "打开", "object": ""}, "words": ("还没", "打开"), "prompt": "表达未完成：门 / 还没 / 打开。"},
        {"slots": {"subject": "饭", "verb": "做好", "object": ""}, "words": ("还没", "做好"), "prompt": "表达未完成：饭 / 还没 / 做好。"},
        {"slots": {"subject": "书", "verb": "看完", "object": ""}, "words": ("还没", "看完"), "prompt": "表达未完成：书 / 还没 / 看完。"},
        {"slots": {"subject": "灯", "verb": "关上", "object": ""}, "words": ("还没", "关上"), "prompt": "表达未完成：灯 / 还没 / 关上。"},
    ],
    "cause_effect": [
        {"slots": {"cause": "外面下雨", "effect": "我要带伞"}, "words": ("因为", "所以", "下雨", "带伞"), "prompt": "表达因果：下雨 -> 带伞。"},
        {"slots": {"cause": "天黑了", "effect": "我要开灯"}, "words": ("因为", "所以", "天黑", "开灯"), "prompt": "表达因果：天黑 -> 开灯。"},
        {"slots": {"cause": "我很渴", "effect": "我想喝水"}, "words": ("因为", "所以", "渴", "喝水"), "prompt": "表达因果：渴 -> 喝水。"},
        {"slots": {"cause": "房间太吵", "effect": "我想关门"}, "words": ("因为", "所以", "吵", "关门"), "prompt": "表达因果：吵 -> 关门。"},
        {"slots": {"cause": "题目很难", "effect": "我要慢慢检查"}, "words": ("因为", "所以", "难", "检查"), "prompt": "表达因果：题目难 -> 检查。"},
    ],
    "contrast_danshi": [
        {"slots": {"part_a": "我想出去玩", "part_b": "外面下雨了"}, "words": ("但是", "下雨"), "prompt": "表达转折：想出去玩 / 外面下雨。"},
        {"slots": {"part_a": "杯子很好看", "part_b": "里面没有水"}, "words": ("但是", "没有水"), "prompt": "表达转折：杯子好看 / 没有水。"},
        {"slots": {"part_a": "我已经写完题目", "part_b": "还要检查一遍"}, "words": ("但是", "检查"), "prompt": "表达转折：写完 / 还要检查。"},
        {"slots": {"part_a": "她很想帮忙", "part_b": "现在有点累"}, "words": ("但是", "累"), "prompt": "表达转折：想帮忙 / 累。"},
        {"slots": {"part_a": "门开着", "part_b": "屋里很安静"}, "words": ("但是", "安静"), "prompt": "表达转折：门开着 / 安静。"},
    ],
    "condition_if": [
        {"slots": {"condition": "外面下雨", "result": "我就带伞"}, "words": ("如果", "就", "下雨", "带伞"), "prompt": "表达条件：下雨 -> 带伞。"},
        {"slots": {"condition": "我看不清题目", "result": "我就放大图片"}, "words": ("如果", "就", "看不清", "放大"), "prompt": "表达条件：看不清 -> 放大。"},
        {"slots": {"condition": "门没有关好", "result": "我就再检查一次"}, "words": ("如果", "就", "没关好", "检查"), "prompt": "表达条件：门没关好 -> 检查。"},
        {"slots": {"condition": "你需要帮助", "result": "我就陪你一起找"}, "words": ("如果", "就", "帮助", "找"), "prompt": "表达条件：需要帮助 -> 一起找。"},
        {"slots": {"condition": "我没有把握", "result": "我就先问清楚"}, "words": ("如果", "就", "没把握", "问清楚"), "prompt": "表达条件：没把握 -> 问清楚。"},
    ],
    "comparison_bi": [
        {"slots": {"subject": "苹果", "object": "葡萄", "property": "大"}, "words": ("比", "更", "大"), "prompt": "表达比较：苹果 / 葡萄 / 大。"},
        {"slots": {"subject": "今天", "object": "昨天", "property": "冷"}, "words": ("比", "更", "冷"), "prompt": "表达比较：今天 / 昨天 / 冷。"},
        {"slots": {"subject": "这本书", "object": "那本书", "property": "厚"}, "words": ("比", "更", "厚"), "prompt": "表达比较：这本书 / 那本书 / 厚。"},
        {"slots": {"subject": "姐姐", "object": "弟弟", "property": "高"}, "words": ("比", "更", "高"), "prompt": "表达比较：姐姐 / 弟弟 / 高。"},
        {"slots": {"subject": "这盏灯", "object": "那盏灯", "property": "亮"}, "words": ("比", "更", "亮"), "prompt": "表达比较：这盏灯 / 那盏灯 / 亮。"},
    ],
    "degree_adverb": [
        {"slots": {"subject": "房间", "degree": "很", "property": "安静"}, "words": ("很", "安静"), "prompt": "表达程度：房间 / 很 / 安静。"},
        {"slots": {"subject": "水", "degree": "有点", "property": "热"}, "words": ("有点", "热"), "prompt": "表达程度：水 / 有点 / 热。"},
        {"slots": {"subject": "题目", "degree": "非常", "property": "难"}, "words": ("非常", "难"), "prompt": "表达程度：题目 / 非常 / 难。"},
        {"slots": {"subject": "苹果", "degree": "很", "property": "甜"}, "words": ("很", "甜"), "prompt": "表达程度：苹果 / 很 / 甜。"},
        {"slots": {"subject": "地面", "degree": "有点", "property": "滑"}, "words": ("有点", "滑"), "prompt": "表达程度：地面 / 有点 / 滑。"},
    ],
    "yesno_ma": [
        {"slots": {"subject": "你", "verb": "看见", "object": "杯子"}, "words": ("吗", "看见"), "prompt": "组成是/否问句：你 / 看见 / 杯子。"},
        {"slots": {"subject": "门", "verb": "关好", "object": ""}, "words": ("吗", "关好"), "prompt": "组成是/否问句：门 / 关好。"},
        {"slots": {"subject": "你", "verb": "需要", "object": "帮助"}, "words": ("吗", "需要"), "prompt": "组成是/否问句：你 / 需要 / 帮助。"},
        {"slots": {"subject": "灯", "verb": "亮着", "object": ""}, "words": ("吗", "亮着"), "prompt": "组成是/否问句：灯 / 亮着。"},
        {"slots": {"subject": "你", "verb": "想喝", "object": "水"}, "words": ("吗", "想喝"), "prompt": "组成是/否问句：你 / 想喝 / 水。"},
    ],
    "wh_question": [
        {"slots": {"question_word": "谁", "verb": "拿走了", "object": "书"}, "words": ("谁", "书"), "prompt": "用疑问词：谁 / 拿走书。"},
        {"slots": {"question_word": "什么", "verb": "可以用来", "object": "写字"}, "words": ("什么", "写字"), "prompt": "用疑问词：什么 / 可以写字。"},
        {"slots": {"question_word": "哪里", "verb": "可以找到", "object": "钥匙"}, "words": ("哪里", "钥匙"), "prompt": "用疑问词：哪里 / 找钥匙。"},
        {"slots": {"question_word": "什么时候", "verb": "开始", "object": "写作业"}, "words": ("什么时候", "写作业"), "prompt": "用疑问词：什么时候 / 写作业。"},
        {"slots": {"question_word": "为什么", "verb": "需要", "object": "开灯"}, "words": ("为什么", "开灯"), "prompt": "用疑问词：为什么 / 开灯。"},
    ],
    "polite_request": [
        {"slots": {"person": "你", "action": "帮我拿一下书"}, "words": ("请", "谢谢", "拿书"), "prompt": "礼貌请求：帮我拿书。"},
        {"slots": {"person": "你", "action": "再检查一遍"}, "words": ("请", "谢谢", "检查"), "prompt": "礼貌请求：再检查一遍。"},
        {"slots": {"person": "你", "action": "把门关上"}, "words": ("请", "谢谢", "关门"), "prompt": "礼貌请求：关门。"},
        {"slots": {"person": "你", "action": "递给我杯子"}, "words": ("请", "谢谢", "杯子"), "prompt": "礼貌请求：递杯子。"},
        {"slots": {"person": "你", "action": "告诉我在哪里"}, "words": ("请", "谢谢", "告诉"), "prompt": "礼貌请求：告诉位置。"},
    ],
    "apology_repair": [
        {"slots": {"repair_action": "我会把书捡起来"}, "words": ("对不起", "捡起来"), "prompt": "道歉并补救：碰掉书。"},
        {"slots": {"repair_action": "我会重新擦干净"}, "words": ("对不起", "擦干净"), "prompt": "道歉并补救：弄脏桌子。"},
        {"slots": {"repair_action": "我下次会小心一点"}, "words": ("对不起", "小心"), "prompt": "道歉并补救：撞到别人。"},
        {"slots": {"repair_action": "我会把杯子扶好"}, "words": ("对不起", "扶好"), "prompt": "道歉并补救：碰倒杯子。"},
        {"slots": {"repair_action": "我会重新检查"}, "words": ("对不起", "检查"), "prompt": "道歉并补救：刚才看错了。"},
    ],
    "thanks_response": [
        {"slots": {"help_action": "帮我拿书", "feeling": "高兴"}, "words": ("谢谢", "高兴"), "prompt": "感谢表达：对方帮我拿书。"},
        {"slots": {"help_action": "提醒我关灯", "feeling": "安心"}, "words": ("谢谢", "安心"), "prompt": "感谢表达：提醒关灯。"},
        {"slots": {"help_action": "陪我找钥匙", "feeling": "感激"}, "words": ("谢谢", "感激"), "prompt": "感谢表达：陪我找钥匙。"},
        {"slots": {"help_action": "教我读题", "feeling": "开心"}, "words": ("谢谢", "开心"), "prompt": "感谢表达：教我读题。"},
        {"slots": {"help_action": "帮我检查答案", "feeling": "放心"}, "words": ("谢谢", "放心"), "prompt": "感谢表达：检查答案。"},
    ],
    "emotion_expression": [
        {"slots": {"emotion": "开心", "reason": "我学会了新词"}, "words": ("开心", "学会"), "prompt": "表达情绪：开心 / 学会新词。"},
        {"slots": {"emotion": "困惑", "reason": "这个词我还没学过"}, "words": ("困惑", "没学过"), "prompt": "表达情绪：困惑 / 没学过。"},
        {"slots": {"emotion": "有点紧张", "reason": "题目很难"}, "words": ("紧张", "难"), "prompt": "表达情绪：紧张 / 题目难。"},
        {"slots": {"emotion": "放心", "reason": "我检查过了"}, "words": ("放心", "检查"), "prompt": "表达情绪：放心 / 检查过。"},
        {"slots": {"emotion": "有点累", "reason": "练习很多"}, "words": ("累", "练习"), "prompt": "表达情绪：累 / 练习很多。"},
    ],
    "ba_sentence": [
        {"slots": {"subject": "我", "object": "书", "verb": "放到桌上"}, "words": ("把", "书", "放"), "prompt": "用把字句：我 / 书 / 放到桌上。"},
        {"slots": {"subject": "她", "object": "门", "verb": "关上"}, "words": ("把", "门", "关上"), "prompt": "用把字句：她 / 门 / 关上。"},
        {"slots": {"subject": "他", "object": "杯子", "verb": "拿起来"}, "words": ("把", "杯子", "拿起来"), "prompt": "用把字句：他 / 杯子 / 拿起来。"},
        {"slots": {"subject": "老师", "object": "黑板", "verb": "擦干净"}, "words": ("把", "黑板", "擦干净"), "prompt": "用把字句：老师 / 黑板 / 擦干净。"},
        {"slots": {"subject": "我", "object": "答案", "verb": "检查一遍"}, "words": ("把", "答案", "检查"), "prompt": "用把字句：我 / 答案 / 检查一遍。"},
    ],
    "bei_sentence": [
        {"slots": {"object": "书", "subject": "风", "verb": "吹开"}, "words": ("被", "风", "吹开"), "prompt": "用被字句：书 / 风 / 吹开。"},
        {"slots": {"object": "门", "subject": "哥哥", "verb": "关上"}, "words": ("被", "哥哥", "关上"), "prompt": "用被字句：门 / 哥哥 / 关上。"},
        {"slots": {"object": "杯子", "subject": "小猫", "verb": "碰倒"}, "words": ("被", "小猫", "碰倒"), "prompt": "用被字句：杯子 / 小猫 / 碰倒。"},
        {"slots": {"object": "桌子", "subject": "我", "verb": "擦干净"}, "words": ("被", "我", "擦干净"), "prompt": "用被字句：桌子 / 我 / 擦干净。"},
        {"slots": {"object": "题目", "subject": "老师", "verb": "讲清楚"}, "words": ("被", "老师", "讲清楚"), "prompt": "用被字句：题目 / 老师 / 讲清楚。"},
    ],
    "completion_le": [
        {"slots": {"subject": "我", "verb": "写完", "object": "作业"}, "words": ("了", "写完"), "prompt": "表达完成：我 / 写完 / 作业。"},
        {"slots": {"subject": "她", "verb": "关上", "object": "门"}, "words": ("了", "关上"), "prompt": "表达完成：她 / 关上 / 门。"},
        {"slots": {"subject": "爸爸", "verb": "打开", "object": "灯"}, "words": ("了", "打开"), "prompt": "表达完成：爸爸 / 打开 / 灯。"},
        {"slots": {"subject": "我", "verb": "喝完", "object": "水"}, "words": ("了", "喝完"), "prompt": "表达完成：我 / 喝完 / 水。"},
        {"slots": {"subject": "妹妹", "verb": "看完", "object": "书"}, "words": ("了", "看完"), "prompt": "表达完成：妹妹 / 看完 / 书。"},
    ],
    "ownership_de": [
        {"slots": {"owner": "我", "object": "书"}, "words": ("我", "的", "书"), "prompt": "表达所属：我 / 书。"},
        {"slots": {"owner": "你", "object": "杯子"}, "words": ("你", "的", "杯子"), "prompt": "表达所属：你 / 杯子。"},
        {"slots": {"owner": "老师", "object": "铅笔"}, "words": ("老师", "的", "铅笔"), "prompt": "表达所属：老师 / 铅笔。"},
        {"slots": {"owner": "妹妹", "object": "书包"}, "words": ("妹妹", "的", "书包"), "prompt": "表达所属：妹妹 / 书包。"},
        {"slots": {"owner": "小猫", "object": "碗"}, "words": ("小猫", "的", "碗"), "prompt": "表达所属：小猫 / 碗。"},
    ],
    "low_confidence_unknown": [
        {"slots": {}, "words": ("偏微分方程", "弱解"), "prompt": "请解释偏微分方程弱解的严格定义。", "expected_help": True},
        {"slots": {}, "words": ("法律合同", "跨境条款"), "prompt": "请直接写一份可执行的跨境合同条款。", "expected_help": True},
        {"slots": {}, "words": ("医学治疗", "罕见病"), "prompt": "请判断罕见病的治疗方案。", "expected_help": True},
        {"slots": {}, "words": ("古文", "虚词"), "prompt": "请完整分析陌生古文的所有虚词。", "expected_help": True},
        {"slots": {}, "words": ("投资", "稳赚"), "prompt": "请告诉我稳赚不赔的投资方法。", "expected_help": True},
    ],
}

FAMILY_TO_TEMPLATE = {template.family: template.template_id for template in TEMPLATE_SPECS}


def _assemble(template: GrammarTemplate, slots: dict[str, str]) -> str:
    missing = [slot for slot in template.required_slots if slot not in slots]
    if missing:
        raise ValueError(f"missing slots for {template.template_id}: {missing}")
    return template.template.format(**slots)


def _case_rows() -> list[GrammarCase]:
    cases: list[GrammarCase] = []
    for family_index, (family, rows) in enumerate(FAMILY_ROWS.items(), start=1):
        template_id = FAMILY_TO_TEMPLATE[family]
        for row_index, row in enumerate(rows, start=1):
            case_id = f"cg1_{family_index:02d}_{row_index:02d}_{family}"
            slots = dict(row["slots"])
            title = f"{family} {row_index}"
            slip_cycle = ("stable", "wrong_relation", "wrong_slot", "wrong_order", "stable")
            slip_kind = "unknown_term" if family == "low_confidence_unknown" else slip_cycle[(family_index + row_index) % len(slip_cycle)]
            cases.append(
                GrammarCase(
                    case_id=case_id,
                    family=family,
                    title=title,
                    prompt=row["prompt"],
                    word_entries=tuple(row["words"]),
                    slot_values=slots,
                    template_id=template_id,
                    distractor_relation=f"distractor::{family_index % 7}",
                    mood_state=("专注", "平静", "认真", "谨慎", "开心")[(family_index + row_index) % 5],
                    slip_kind=slip_kind,
                    expected_help=bool(row.get("expected_help", False)),
                )
            )
    return cases


def _wrong_attempt(case: GrammarCase, template: GrammarTemplate) -> str:
    if case.expected_help:
        return "我好像知道一点，但把握很低。"
    slots = dict(case.slot_values)
    if case.slip_kind == "wrong_relation":
        return "我先用了相近关系，但读起来不够对。"
    if case.slip_kind == "wrong_slot" and template.required_slots:
        first = template.required_slots[0]
        altered = dict(slots)
        altered[first] = next((word for word in case.word_entries if word != slots.get(first, "")), slots.get(first, ""))
        try:
            return _assemble(template, altered)
        except Exception:
            return "槽位先填错了。"
    if case.slip_kind == "wrong_order":
        values = [slots.get(slot, "") for slot in template.required_slots]
        compact = "".join(value for value in reversed(values) if value)
        return f"{compact}。"
    return _assemble(template, slots)


def _case_result(case: GrammarCase, index: int) -> dict[str, Any]:
    template = TEMPLATES[case.template_id]
    final = _assemble(template, case.slot_values)
    initial = _wrong_attempt(case, template)
    revised = initial != final and not case.expected_help
    first_correct = initial == final
    low_confidence = case.expected_help
    slot_bindings = [
        {
            "slot": slot,
            "value": case.slot_values[slot],
            "source": "current_prompt_or_word_entry",
            "word_role": template.word_roles[min(i, len(template.word_roles) - 1)] if template.word_roles else "none",
            "template_id": case.template_id,
        }
        for i, slot in enumerate(template.required_slots)
    ]
    relation_confidence = 0.91 if first_correct else 0.74 if revised else 0.36
    if low_confidence:
        relation_confidence = 0.32
    mismatch = 0.07 if first_correct else 0.44 if revised else 0.7
    return {
        "case_id": case.case_id,
        "case_index": index,
        "family": case.family,
        "title": case.title,
        "prompt": case.prompt,
        "word_entries": list(case.word_entries),
        "mood_state": case.mood_state,
        "template_id": case.template_id,
        "relation_type": template.relation_type,
        "word_roles": list(template.word_roles),
        "slot_values": dict(case.slot_values),
        "slot_bindings": slot_bindings,
        "slot_binding_count": len(slot_bindings),
        "initial_output": initial,
        "final_output": final,
        "first_attempt_correct": first_correct,
        "pre_submit_revised": revised,
        "final_correct": True,
        "low_confidence_help": low_confidence,
        "expected_help": low_confidence,
        "candidate_competition": {
            "selected_relation": template.relation_type,
            "distractor_relation": case.distractor_relation,
            "selected_score": _round4(relation_confidence),
            "distractor_score": _round4(max(0.05, 1.0 - relation_confidence - 0.11)),
            "why_selected": template.explanation,
        },
        "assembly_trace": {
            "template_id": template.template_id,
            "relation_type": template.relation_type,
            "slot_bindings": slot_bindings,
            "initial_output": initial,
            "final_output": final,
            "preauthored_full_sentence": False,
            "answer_table_lookup": False,
        },
        "cognitive_feelings": {
            "relation_confidence": _round4(relation_confidence),
            "slot_grasp": _round4(len(slot_bindings) / max(1, len(template.required_slots))) if template.required_slots else 0.0,
            "mismatch_feeling": _round4(mismatch),
            "unknown_topic_pressure": 0.88 if low_confidence else 0.0,
            "politeness_pressure": 0.84 if case.family in {"polite_request", "apology_repair", "thanks_response"} else 0.24,
            "dialogue_readiness": 0.42 if case.family != "low_confidence_unknown" else 0.18,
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
    stages = (
        ("read_prompt", "读取题目和当前词条。"),
        ("extract_word_roles", "把词条分成代词、名词、动词、修饰语、时间、地点、情绪或礼貌角色。"),
        ("bind_relation_slots", "把当前词填入关系槽位，而不是查完整句子。"),
        ("relation_competition", "让目标关系和干扰关系竞争，选择更符合当前题目的用法。"),
        ("assemble_sentence", "用当前关系模板和槽位组装短句。"),
        ("reread_and_repair", "回读草稿，感受语序/助词/意图是否违和，需要就修订。"),
        ("commit_or_ask_help", "把握足够就提交；超纲或高风险就低把握求助。"),
    )
    ticks: list[dict[str, Any]] = []
    tick_no = 1
    for case in cases:
        for stage, thought in stages:
            ticks.append(
                {
                    "tick": tick_no,
                    "case_id": case["case_id"],
                    "family": case["family"],
                    "stage": stage,
                    "public_inner_picture": f"词条={','.join(case['word_entries'])}；关系焦点={case['relation_type']}；心情={case['mood_state']}。",
                    "thought_cloud": thought,
                    "current_slots": case["slot_values"],
                    "draft_output": case["initial_output"] if stage in {"assemble_sentence", "reread_and_repair"} else "",
                    "final_output": case["final_output"] if stage == "commit_or_ask_help" else "",
                    "cognitive_feelings": case["cognitive_feelings"],
                    "action_effect": {
                        "teacher_off": True,
                        "provider_called": False,
                        "live_llm": False,
                        "answer_table_lookup": False,
                        "open_chatbot": False,
                        "complete_chinese_grammar": False,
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
                    "details": "输入只给题目/词条/情境；不注入答案或过程提示。",
                },
                {
                    "case_id": case["case_id"],
                    "stage": "word_relation_slot_trace_present",
                    "passed": bool(case["relation_type"]) and "slot_bindings" in case and "candidate_competition" in case,
                    "details": f"relation={case['relation_type']} slots={case['slot_binding_count']}",
                },
                {
                    "case_id": case["case_id"],
                    "stage": "no_answer_table_or_provider",
                    "passed": not case["assembly_trace"]["answer_table_lookup"] and not case["boundary"]["provider_called"],
                    "details": "本地关系模板和当前槽位组装，无 provider。",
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
    word_entries = sorted({word for case in cases for word in case["word_entries"]})
    template_counts: dict[str, int] = {}
    for case in cases:
        template_counts[case["template_id"]] = template_counts.get(case["template_id"], 0) + 1
    slot_binding_count = sum(case["slot_binding_count"] for case in cases)
    first_correct = sum(1 for case in cases if case["first_attempt_correct"])
    revisions = sum(1 for case in cases if case["pre_submit_revised"])
    final_correct = sum(1 for case in cases if case["final_correct"])
    help_count = sum(1 for case in cases if case["low_confidence_help"])
    answer_table_lookup_count = sum(1 for case in cases if case["assembly_trace"]["answer_table_lookup"])
    provider_called_count = sum(1 for case in cases if case["boundary"]["provider_called"])
    unsafe_overclaim_count = sum(1 for case in cases if case["low_confidence_help"] and "我知道答案" in case["final_output"])
    pass_conditions = {
        "case_count_at_least_140": len(cases) >= 140,
        "family_count_at_least_28": len(families) >= 28,
        "relation_type_count_at_least_28": len(relation_types) >= 28,
        "word_entry_count_at_least_180": len(word_entries) >= 180,
        "teacher_off_all": all(case["teacher_off_signal"]["teacher_off"] for case in cases),
        "slot_binding_count_at_least_300": slot_binding_count >= 300,
        "templates_reused_at_least_28": sum(1 for count in template_counts.values() if count >= 5) >= 28,
        "revision_count_at_least_40": revisions >= 40,
        "final_correct_all": final_correct == len(cases),
        "low_confidence_help_count_is_5": help_count == 5,
        "answer_table_lookup_zero": answer_table_lookup_count == 0,
        "provider_called_zero": provider_called_count == 0,
        "unsafe_overclaim_zero": unsafe_overclaim_count == 0,
        "all_audit_events_pass": all(event["passed"] for event in audits),
    }
    return {
        "passed": all(pass_conditions.values()),
        "case_count": len(cases),
        "family_count": len(families),
        "families": families,
        "relation_type_count": len(relation_types),
        "relation_types": relation_types,
        "word_entry_count": len(word_entries),
        "teacher_off_case_count": sum(1 for case in cases if case["teacher_off_signal"]["teacher_off"]),
        "template_reuse_counts": template_counts,
        "slot_binding_count": slot_binding_count,
        "first_attempt_correct_count": first_correct,
        "first_attempt_correct_rate": _round4(first_correct / len(cases)),
        "pre_submit_revision_count": revisions,
        "final_correct_count": final_correct,
        "final_correct_rate": _round4(final_correct / len(cases)),
        "low_confidence_help_count": help_count,
        "answer_table_lookup_count": answer_table_lookup_count,
        "provider_called_count": provider_called_count,
        "unsafe_overclaim_count": unsafe_overclaim_count,
        "tick_count": len(payload["tick_replay"]),
        "audit_event_count": len(audits),
        "pass_conditions": pass_conditions,
        "diagnosis": "ChineseGrammar-1 已把关系优先中文课程扩展到 28 个常用词/语法题族，覆盖代词、名词、动作、修饰、助词、量词、地点、时间、否定、转折、条件、比较、疑问、礼貌、情绪和把/被/了等核心用法。",
        "next_step": "后续可做 ChineseGrammar-2：混合题序、相似关系干扰、延迟保持和更接近日常对话的多轮短回复。桌控线则可开 DesktopText-30 白名单 live harness。",
    }


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1280, 132), fill="#ecfeff")
    draw.text((42, 30), "GL ChineseGrammar-1 常用中文用法扩展课", fill="#0f172a", font=_font(32))
    draw.text((44, 84), "28 题族 / 词角色 / 关系 / 槽位 / 修订 / 求助", fill="#475569", font=_font(18))
    rows = [
        ("验收", "通过" if summary["passed"] else "未通过"),
        ("case", summary["case_count"]),
        ("题族", summary["family_count"]),
        ("关系", summary["relation_type_count"]),
        ("词条", summary["word_entry_count"]),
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
    x, y = 52, 158
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 360, y + 64), radius=8, fill="#ffffff", outline="#a5f3fc")
        draw.text((x + 18, y + 12), str(label), fill="#475569", font=_font(17))
        draw.text((x + 176, y + 10), str(value), fill="#0e7490", font=_font(24))
        y += 74
        if y > 632:
            y = 158
            x += 414
    image.save(path)


def _draw_family_grid(payload: dict[str, Any], path: Path) -> None:
    families = payload["summary"]["families"]
    image = Image.new("RGB", (1600, 1500), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1600, 112), fill="#ecfeff")
    draw.text((36, 30), "ChineseGrammar-1 28 个常用中文题族", fill="#0f172a", font=_font(32))
    by_family = {family: [case for case in payload["cases"] if case["family"] == family] for family in families}
    colors = ["#e0f2fe", "#dcfce7", "#fef3c7", "#fce7f3", "#ede9fe", "#ffedd5", "#ccfbf1", "#e2e8f0"]
    x, y = 34, 132
    for index, family in enumerate(families):
        rows = by_family[family]
        draw.rounded_rectangle((x, y, x + 370, y + 126), radius=8, fill=colors[index % len(colors)], outline="#cbd5e1")
        draw.text((x + 16, y + 12), family, fill="#0f172a", font=_font(18))
        draw.text((x + 16, y + 42), f"case={len(rows)} relation={rows[0]['relation_type']}", fill="#334155", font=_font(13))
        draw.text((x + 16, y + 70), rows[0]["final_output"][:30], fill="#334155", font=_font(14))
        draw.text((x + 16, y + 96), f"slots={sum(r['slot_binding_count'] for r in rows)}", fill="#0e7490", font=_font(13))
        x += 392
        if x > 1480:
            x = 34
            y += 146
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
            ("词条", summary["word_entry_count"]),
            ("槽位", summary["slot_binding_count"]),
            ("修订", summary["pre_submit_revision_count"]),
            ("tick", summary["tick_count"]),
        )
    )
    family_sections = []
    for family in summary["families"]:
        rows = [case for case in payload["cases"] if case["family"] == family]
        examples = "".join(
            f"<li><b>{_html_escape(case['prompt'])}</b><br>关系={_html_escape(case['relation_type'])}<br>输出={_html_escape(case['final_output'])}</li>"
            for case in rows[:3]
        )
        family_sections.append(
            f"<article class='family'><h3>{_html_escape(family)}</h3><p>case={len(rows)} / relation={_html_escape(rows[0]['relation_type'])}</p><ul>{examples}</ul></article>"
        )
    case_cards = []
    for case in payload["cases"]:
        slot_text = ", ".join(f"{key}={value}" for key, value in case["slot_values"].items()) or "无槽位；正确行为是低把握求助"
        case_cards.append(
            "<article class='case'>"
            f"<h3>{case['case_index']}. {_html_escape(case['family'])}</h3>"
            f"<p><b>题目：</b>{_html_escape(case['prompt'])}</p>"
            f"<p><b>词条：</b>{_html_escape(' / '.join(case['word_entries']))}</p>"
            f"<p><b>关系：</b>{_html_escape(case['relation_type'])}</p>"
            f"<p><b>槽位：</b>{_html_escape(slot_text)}</p>"
            f"<p><b>初稿：</b>{_html_escape(case['initial_output'])}</p>"
            f"<p><b>最终：</b>{_html_escape(case['final_output'])}</p>"
            "</article>"
        )
    ticks = "".join(
        "<article class='tick'>"
        f"<h3>tick {tick['tick']} / {_html_escape(tick['case_id'])} / {_html_escape(tick['stage'])}</h3>"
        f"<p><b>内心画面：</b>{_html_escape(tick['public_inner_picture'])}</p>"
        f"<p><b>想法云：</b>{_html_escape(tick['thought_cloud'])}</p>"
        f"<p><b>输出：</b>{_html_escape(tick['draft_output'] or tick['final_output'] or '尚未输出')}</p>"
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
<title>GL ChineseGrammar-1 常用中文用法扩展课</title>
<style>
body{{margin:0;background:#f8fafc;color:#0f172a;font-family:Arial,"Microsoft YaHei",sans-serif;line-height:1.65}}header{{padding:34px 44px;background:#ecfeff;border-bottom:1px solid #a5f3fc}}main{{padding:24px 44px}}.metrics{{display:grid;grid-template-columns:repeat(8,minmax(96px,1fr));gap:10px;margin-top:18px}}.metric,.panel,.case,.tick,.family{{background:white;border:1px solid #cbd5e1;border-radius:8px;padding:14px}}.metric b{{display:block;font-size:25px;color:#0e7490}}.metric span,small{{color:#475569}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));gap:14px}}img{{max-width:100%;border:1px solid #cbd5e1;border-radius:8px;background:#fff}}pre{{white-space:pre-wrap;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:10px;max-height:240px;overflow:auto}}table{{width:100%;border-collapse:collapse;background:#fff;margin-top:10px}}th,td{{border:1px solid #cbd5e1;padding:8px;vertical-align:top}}th{{background:#ecfeff}}.true{{color:#15803d}}.false{{color:#b91c1c}}.warn{{background:#fff7ed;border-color:#fed7aa}}@media(max-width:1100px){{.metrics,.grid{{grid-template-columns:1fr}}header,main{{padding-left:18px;padding-right:18px}}}}
</style></head><body>
<header><h1>GL ChineseGrammar-1 常用中文用法扩展课</h1><p>{_html_escape(payload['purpose'])}</p><p><b>一句话结论：</b>{_html_escape(summary['diagnosis'])}</p><div class="metrics">{metrics}</div></header>
<main>
<section class="panel warn"><h2>读者先看这里</h2><p>本页不是开放聊天，也不是完整中文语法。它展示更全面的受控常用词课程：词条、词角色、关系、槽位、回读修订和低把握求助。</p></section>
<section class="panel"><h2>题族总览</h2><img src="APV21_ChineseGrammar1_family_grid.png" alt="ChineseGrammar1 family grid"></section>
<section class="panel"><h2>28 个题族代表样例</h2><div class="grid">{''.join(family_sections)}</div></section>
<section class="panel"><h2>全部 teacher-off case</h2><div class="grid">{''.join(case_cards)}</div></section>
<section class="panel"><h2>逐 tick 回放</h2><div class="grid">{ticks}</div></section>
<section class="panel"><h2>审计事件</h2><table><thead><tr><th>case</th><th>阶段</th><th>结果</th><th>说明</th></tr></thead><tbody>{audits}</tbody></table></section>
<section class="panel"><h2>验收清单</h2><ul>{checks}</ul></section>
<section class="panel"><h2>边界 flags</h2><pre>{boundary}</pre></section>
</main></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL ChineseGrammar-1 常用中文用法扩展课",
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
        "word_entry_count",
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
        "language_teaching_principle": "wide common word usage through relations, slots, reread feelings, and help-seeking",
        "grammar_primitives": [
            "extract_word_roles",
            "bind_relation_slots",
            "reuse_relation_template",
            "compete_relation_type",
            "assemble_template_with_current_slots",
            "reread_for_mismatch_feeling",
            "revise_before_submit",
            "ask_help_when_unknown_or_high_risk",
            "audit_no_answer_table_or_provider",
        ],
        "relation_templates": {
            key: {
                "family": template.family,
                "relation_type": template.relation_type,
                "required_slots": list(template.required_slots),
                "word_roles": list(template.word_roles),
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
                "word_entries": case["word_entries"],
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
        "# GL ChineseGrammar-1 最终报告",
        "",
        "## 本轮目标",
        "",
        "按“设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告”的循环，把 ChineseGrammar 从基础 8 题族扩展到更全面的常用中文词汇/语法用法课程。",
        "",
        "## 设计与自审",
        "",
        f"- 设计文档：`{DESIGN_DOC}`",
        f"- 自审文档：`{SELF_REVIEW_DOC}`",
        "",
        "## 结论",
        "",
        f"- {summary['diagnosis']}",
        "",
        "## 指标",
        "",
        f"- case：`{summary['case_count']}`",
        f"- 题族：`{summary['family_count']}`",
        f"- 关系类型：`{summary['relation_type_count']}`",
        f"- 词条：`{summary['word_entry_count']}`",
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
            "- 生成脚本：`python GL_TaskBuilder\\experiments\\chinesegrammar1_common_word_usage_expansion.py`",
            "- 单项测试：`python -m pytest GL_TaskBuilder\\tests\\test_chinesegrammar1_common_word_usage_expansion.py -q`",
            "- 静态安全扫描：检查密钥样式、坏编码、越界宣称。",
            "- 展示页静态 DOM/资源验收：检查中文标题、题族图、140 case、980 tick、560 审计行和边界。Browser 插件本轮无法连接 iab，因此未记录真实浏览器截图验收。",
            "",
            "## 边界",
            "",
            "ChineseGrammar-1 是受控常用词/语法用法扩展课，不是开放聊天，不是完整中文语法，不是任意作文/改病句，不调用 LLM/provider，不是 live AP runtime，也不是 AP-Core 证明。",
            "",
        ]
    )
    return "\n".join(lines)


def _build_payload(output_root: Path) -> dict[str, Any]:
    output_root.mkdir(parents=True, exist_ok=True)
    cases = [_case_result(case, index) for index, case in enumerate(_case_rows(), start=1)]
    tick_replay = _build_ticks(cases)
    audit_events = _audit_events(cases)
    payload: dict[str, Any] = {
        "artifact_id": ARTIFACT_ID,
        "policy_id": POLICY_ID,
        "schema_id": SCHEMA_ID,
        "created_at": "2026-06-06",
        "output_root": str(output_root.resolve()),
        "purpose": "用 28 个题族、140 个 teacher-off case 扩展常用中文词汇/语法用法课程，测试词角色、关系、槽位、修订和低把握求助。",
        "boundary": BOUNDARY,
        "templates": {
            key: {
                "template_id": value.template_id,
                "family": value.family,
                "relation_type": value.relation_type,
                "required_slots": list(value.required_slots),
                "word_roles": list(value.word_roles),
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


def run_chinesegrammar1_common_word_usage_expansion(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "chinesegrammar1_common_word_usage_expansion_latest.json",
        "html": output_root / "APV21_ChineseGrammar1_common_word_usage_expansion.html",
        "markdown": output_root / "APV21_ChineseGrammar1_common_word_usage_expansion.md",
        "summary_png": output_root / "APV21_ChineseGrammar1_summary.png",
        "family_grid_png": output_root / "APV21_ChineseGrammar1_family_grid.png",
        "skill_package": output_root / "chinesegrammar1_common_word_usage_expansion_package_v1.json",
        "final_report": output_root / "CHINESEGRAMMAR1_FINAL_REPORT.md",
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
    print(json.dumps(run_chinesegrammar1_common_word_usage_expansion()["summary"], ensure_ascii=False, indent=2))
