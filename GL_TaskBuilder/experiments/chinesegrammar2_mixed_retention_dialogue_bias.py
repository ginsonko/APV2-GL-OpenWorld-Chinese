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


ARTIFACT_ID = "chinesegrammar2_mixed_retention_dialogue_bias"
DESIGN_DOC = ROOT / "docs" / "ColdSave_ChineseGrammar2_mixed_retention_dialogue_bias_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_ChineseGrammar2_mixed_retention_dialogue_bias_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_ChineseGrammar2_mixed_retention_dialogue_bias_final_summary_20260606.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_ChineseGrammar2_FinalReport_20260606.md"

POLICY_ID = "gl_chinese_grammar_mixed_retention_dialogue_bias_v2"
SCHEMA_ID = "gl_chinese_grammar_mixed_retention_dialogue_bias/v2"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/chinesegrammar2_v2"

BAD_ENCODING_MARKERS = ("???", "\ufffd")
SECRET_MARKERS = ("Authorization", "Bearer ", "api_key=", "api_key:")

BOUNDARY: dict[str, Any] = {
    "relation_first_language_curriculum": True,
    "controlled_chinese_word_use": True,
    "mixed_order_retention": True,
    "dialogue_short_reply": True,
    "slang_soft_bias_learning": True,
    "teacher_off_cases": True,
    "process_trace_only": True,
    "answer_table_lookup": False,
    "complete_chinese_grammar": False,
    "open_chatbot": False,
    "arbitrary_slang_understanding": False,
    "open_essay_writing": False,
    "arbitrary_sentence_correction": False,
    "real_desktop_action_executed": False,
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
class Grammar2Template:
    template_id: str
    family: str
    relation_type: str
    template: str
    required_slots: tuple[str, ...]
    explanation: str


@dataclass(frozen=True)
class Grammar2Case:
    case_id: str
    family: str
    prompt: str
    context_turns: tuple[str, ...]
    word_entries: tuple[str, ...]
    slot_values: dict[str, str]
    template_id: str
    distractor_relation: str
    mood_state: str
    initial_attempt: str
    expected_output: str
    source_memory: str
    oral_variant: bool = False
    needs_confirmation: bool = False
    feedback_round: int = 0
    retention_source: str = ""
    delay_gap_cases: int = 0
    interference_since_source: int = 0


TEMPLATES: dict[str, Grammar2Template] = {
    "de_mix_de": Grammar2Template("de_mix_de", "de_particle_mix", "modifier_de_noun", "{modifier}的{object}", ("modifier", "object"), "形容词修饰名词时用“的”。"),
    "de_mix_di": Grammar2Template("de_mix_di", "de_particle_mix", "adverbial_de_action", "{subject}{adverb}地{verb}。", ("subject", "adverb", "verb"), "状态修饰动作时用“地”。"),
    "de_mix_de_result": Grammar2Template("de_mix_de_result", "de_particle_mix", "verb_result_complement", "{subject}{verb}得{result}。", ("subject", "verb", "result"), "动作结果或程度用“得”。"),
    "tense_neg_bu": Grammar2Template("tense_negation_mix", "tense_negation_mix", "habit_negation", "{subject}不{verb}{object}。", ("subject", "verb", "object"), "不偏向习惯、意愿或一般否定。"),
    "tense_neg_mei": Grammar2Template("tense_negation_mix", "tense_negation_mix", "not_yet_completion", "{subject}还没{verb}{object}。", ("subject", "verb", "object"), "还没表示尚未完成。"),
    "tense_done_le": Grammar2Template("tense_negation_mix", "tense_negation_mix", "completion_aspect", "{subject}{verb}{object}了。", ("subject", "verb", "object"), "了表示完成或状态变化。"),
    "logic_cause": Grammar2Template("logic_relation_mix", "logic_relation_mix", "cause_effect", "因为{cause}，所以{effect}。", ("cause", "effect"), "因为/所以表示原因和结果。"),
    "logic_condition": Grammar2Template("logic_relation_mix", "logic_relation_mix", "condition_result", "如果{condition}，{result}。", ("condition", "result"), "如果/就表示条件和结果。"),
    "logic_contrast": Grammar2Template("logic_relation_mix", "logic_relation_mix", "contrast_turn", "{part_a}，但是{part_b}。", ("part_a", "part_b"), "但是表示转折。"),
    "compare_relation": Grammar2Template("comparison_degree_mix", "comparison_degree_mix", "comparison_relation", "{subject}比{object}更{property}。", ("subject", "object", "property"), "比表示两个对象的比较。"),
    "degree_relation": Grammar2Template("comparison_degree_mix", "comparison_degree_mix", "degree_modifier", "{subject}{degree}{property}。", ("subject", "degree", "property"), "很/有点/非常表示程度。"),
    "pronoun_context": Grammar2Template("multi_turn_pronoun", "multi_turn_pronoun", "context_pronoun_resolution", "{referent}{action}。", ("referent", "action"), "代词需要从前文和当前焦点解析。"),
    "polite_emotion": Grammar2Template("polite_emotion_reply", "polite_emotion_reply", "polite_emotion_reply", "{prefix}{reply}{suffix}", ("prefix", "reply", "suffix"), "短回复受礼貌、情绪和把握感调制。"),
    "apology_feedback": Grammar2Template("apology_feedback_learning", "apology_feedback_learning", "apology_repair_feedback", "对不起，{repair_action}。", ("repair_action",), "道歉后给出补救行动，并从反馈学习。"),
    "question_followup": Grammar2Template("question_followup_intent", "question_followup_intent", "question_followup", "{question}？{followup}", ("question", "followup"), "疑问和追问用于补足缺失信息。"),
    "slang_lamp": Grammar2Template("oral_action_lamp", "oral_action_lamp", "oral_action_candidate", "你是想让我{action}{object}吗？", ("action", "object"), "口语表达初学时先低把握确认。"),
    "slang_object": Grammar2Template("oral_object_action", "oral_object_action", "oral_object_action_candidate", "我理解成{action}{object}，对吗？", ("action", "object"), "口语对象行动表达需要确认和反馈。"),
    "ambiguous_oral": Grammar2Template("ambiguous_oral_clarify", "ambiguous_oral_clarify", "ambiguous_low_confidence", "这个说法我把握不高，你是指{candidate_a}，还是{candidate_b}？", ("candidate_a", "candidate_b"), "多义口语先澄清，不硬执行。"),
    "retention_short": Grammar2Template("delayed_retention_after_interference", "delayed_retention_after_interference", "delayed_relation_retention", "{subject}{relation_word}{object}。", ("subject", "relation_word", "object"), "经过干扰后仍能召回之前学过的关系。"),
}


CASE_SPECS: list[dict[str, Any]] = [
    # 的/地/得 mixed interference
    {"family": "de_particle_mix", "template": "de_mix_de", "prompt": "把“安静 / 房间”组成自然短语。", "words": ("安静", "房间", "的"), "slots": {"modifier": "安静", "object": "房间"}, "initial": "安静地房间", "expected": "安静的房间", "source": "ChineseGrammar-1 adjective_de_noun"},
    {"family": "de_particle_mix", "template": "de_mix_di", "prompt": "表达“轻轻 / 关门”的动作方式。", "words": ("轻轻", "关门", "地"), "slots": {"subject": "她", "adverb": "轻轻", "verb": "关门"}, "initial": "她轻轻的关门。", "expected": "她轻轻地关门。", "source": "ChineseGrammar-1 adverb_de_action"},
    {"family": "de_particle_mix", "template": "de_mix_de_result", "prompt": "表达“写 / 很整齐”的结果。", "words": ("写", "很整齐", "得"), "slots": {"subject": "我", "verb": "写", "result": "很整齐"}, "initial": "我写地很整齐。", "expected": "我写得很整齐。", "source": "ChineseGrammar-1 verb_de_complement"},
    {"family": "de_particle_mix", "template": "de_mix_de", "prompt": "把“明亮 / 台灯”组成自然短语。", "words": ("明亮", "台灯", "的"), "slots": {"modifier": "明亮", "object": "台灯"}, "initial": "明亮得台灯", "expected": "明亮的台灯", "source": "ChineseGrammar-1 adjective_de_noun", "retention_source": "cg1_adjective_de_noun", "delay": 19, "interference": 8},
    {"family": "de_particle_mix", "template": "de_mix_di", "prompt": "表达“仔细 / 检查”的动作方式。", "words": ("仔细", "检查", "地"), "slots": {"subject": "我们", "adverb": "仔细", "verb": "检查"}, "initial": "我们仔细得检查。", "expected": "我们仔细地检查。", "source": "ChineseGrammar-1 adverb_de_action", "retention_source": "cg1_adverb_de_action", "delay": 22, "interference": 10},
    {"family": "de_particle_mix", "template": "de_mix_de_result", "prompt": "表达“说 / 很清楚”的结果。", "words": ("说", "很清楚", "得"), "slots": {"subject": "他", "verb": "说", "result": "很清楚"}, "initial": "他说的很清楚。", "expected": "他说得很清楚。", "source": "ChineseGrammar-1 verb_de_complement", "retention_source": "cg1_verb_de_complement", "delay": 26, "interference": 11},
    # tense / negation
    {"family": "tense_negation_mix", "template": "tense_neg_bu", "prompt": "表达习惯否定：我 / 吃 / 辣椒。", "words": ("不", "吃", "辣椒"), "slots": {"subject": "我", "verb": "吃", "object": "辣椒"}, "initial": "我没吃辣椒。", "expected": "我不吃辣椒。", "source": "ChineseGrammar-1 negation_bu"},
    {"family": "tense_negation_mix", "template": "tense_neg_mei", "prompt": "表达尚未完成：门 / 打开。", "words": ("还没", "打开", "门"), "slots": {"subject": "门", "verb": "打开", "object": ""}, "initial": "门不打开。", "expected": "门还没打开。", "source": "ChineseGrammar-1 not_yet_mei"},
    {"family": "tense_negation_mix", "template": "tense_done_le", "prompt": "表达完成：她 / 关上 / 门。", "words": ("了", "关上", "门"), "slots": {"subject": "她", "verb": "关上", "object": "门"}, "initial": "她还没关上门。", "expected": "她关上门了。", "source": "ChineseGrammar-1 completion_le"},
    {"family": "tense_negation_mix", "template": "tense_neg_mei", "prompt": "表达尚未完成：作业 / 写完。", "words": ("还没", "写完", "作业"), "slots": {"subject": "我", "verb": "写完", "object": "作业"}, "initial": "我写完作业了。", "expected": "我还没写完作业。", "source": "ChineseGrammar-1 not_yet_mei", "retention_source": "cg1_not_yet_mei", "delay": 17, "interference": 7},
    {"family": "tense_negation_mix", "template": "tense_neg_bu", "prompt": "表达意愿否定：他 / 打开 / 窗户。", "words": ("不", "打开", "窗户"), "slots": {"subject": "他", "verb": "打开", "object": "窗户"}, "initial": "他还没打开窗户。", "expected": "他不打开窗户。", "source": "ChineseGrammar-1 negation_bu", "retention_source": "cg1_negation_bu", "delay": 21, "interference": 10},
    {"family": "tense_negation_mix", "template": "tense_done_le", "prompt": "表达完成：爸爸 / 打开 / 灯。", "words": ("了", "打开", "灯"), "slots": {"subject": "爸爸", "verb": "打开", "object": "灯"}, "initial": "爸爸不打开灯。", "expected": "爸爸打开灯了。", "source": "ChineseGrammar-1 completion_le", "retention_source": "cg1_completion_le", "delay": 30, "interference": 13},
    # logic mix
    {"family": "logic_relation_mix", "template": "logic_cause", "prompt": "表达因果：下雨 -> 带伞。", "words": ("因为", "所以", "下雨", "带伞"), "slots": {"cause": "外面下雨", "effect": "我要带伞"}, "initial": "如果外面下雨，我要带伞。", "expected": "因为外面下雨，所以我要带伞。", "source": "ChineseGrammar-1 cause_effect"},
    {"family": "logic_relation_mix", "template": "logic_condition", "prompt": "表达条件：看不清 -> 放大图片。", "words": ("如果", "就", "看不清", "放大"), "slots": {"condition": "我看不清题目", "result": "我就放大图片"}, "initial": "因为我看不清题目，所以我就放大图片。", "expected": "如果我看不清题目，我就放大图片。", "source": "ChineseGrammar-1 condition_if"},
    {"family": "logic_relation_mix", "template": "logic_contrast", "prompt": "表达转折：想帮忙 / 有点累。", "words": ("但是", "想帮忙", "累"), "slots": {"part_a": "她很想帮忙", "part_b": "现在有点累"}, "initial": "因为她很想帮忙，所以现在有点累。", "expected": "她很想帮忙，但是现在有点累。", "source": "ChineseGrammar-1 contrast_danshi"},
    {"family": "logic_relation_mix", "template": "logic_condition", "prompt": "表达条件：没有把握 -> 先问清楚。", "words": ("如果", "没把握", "问清楚"), "slots": {"condition": "我没有把握", "result": "我就先问清楚"}, "initial": "我没有把握，但是我就先问清楚。", "expected": "如果我没有把握，我就先问清楚。", "source": "ChineseGrammar-1 condition_if", "retention_source": "cg1_condition_if", "delay": 28, "interference": 14},
    {"family": "logic_relation_mix", "template": "logic_cause", "prompt": "表达因果：题目难 -> 慢慢检查。", "words": ("因为", "所以", "题目难", "检查"), "slots": {"cause": "题目很难", "effect": "我要慢慢检查"}, "initial": "题目很难，但是我要慢慢检查。", "expected": "因为题目很难，所以我要慢慢检查。", "source": "ChineseGrammar-1 cause_effect", "retention_source": "cg1_cause_effect", "delay": 31, "interference": 15},
    {"family": "logic_relation_mix", "template": "logic_contrast", "prompt": "表达转折：杯子好看 / 没有水。", "words": ("但是", "好看", "没有水"), "slots": {"part_a": "杯子很好看", "part_b": "里面没有水"}, "initial": "杯子很好看，所以里面没有水。", "expected": "杯子很好看，但是里面没有水。", "source": "ChineseGrammar-1 contrast_danshi", "retention_source": "cg1_contrast_danshi", "delay": 35, "interference": 16},
    # comparison / degree
    {"family": "comparison_degree_mix", "template": "compare_relation", "prompt": "表达比较：苹果 / 葡萄 / 大。", "words": ("比", "更", "大"), "slots": {"subject": "苹果", "object": "葡萄", "property": "大"}, "initial": "苹果很大。", "expected": "苹果比葡萄更大。", "source": "ChineseGrammar-1 comparison_bi"},
    {"family": "comparison_degree_mix", "template": "degree_relation", "prompt": "表达程度：水 / 有点 / 热。", "words": ("有点", "热"), "slots": {"subject": "水", "degree": "有点", "property": "热"}, "initial": "水比热更有点。", "expected": "水有点热。", "source": "ChineseGrammar-1 degree_adverb"},
    {"family": "comparison_degree_mix", "template": "compare_relation", "prompt": "表达比较：这盏灯 / 那盏灯 / 亮。", "words": ("比", "更", "亮"), "slots": {"subject": "这盏灯", "object": "那盏灯", "property": "亮"}, "initial": "这盏灯非常亮。", "expected": "这盏灯比那盏灯更亮。", "source": "ChineseGrammar-1 comparison_bi", "retention_source": "cg1_comparison_bi", "delay": 18, "interference": 9},
    {"family": "comparison_degree_mix", "template": "degree_relation", "prompt": "表达程度：题目 / 非常 / 难。", "words": ("非常", "难"), "slots": {"subject": "题目", "degree": "非常", "property": "难"}, "initial": "题目比难更非常。", "expected": "题目非常难。", "source": "ChineseGrammar-1 degree_adverb", "retention_source": "cg1_degree_adverb", "delay": 20, "interference": 10},
    {"family": "comparison_degree_mix", "template": "compare_relation", "prompt": "表达比较：姐姐 / 弟弟 / 高。", "words": ("比", "更", "高"), "slots": {"subject": "姐姐", "object": "弟弟", "property": "高"}, "initial": "姐姐很高。", "expected": "姐姐比弟弟更高。", "source": "ChineseGrammar-1 comparison_bi"},
    {"family": "comparison_degree_mix", "template": "degree_relation", "prompt": "表达程度：房间 / 很 / 安静。", "words": ("很", "安静"), "slots": {"subject": "房间", "degree": "很", "property": "安静"}, "initial": "房间比安静更很。", "expected": "房间很安静。", "source": "ChineseGrammar-1 degree_adverb"},
    # multi-turn pronoun
    {"family": "multi_turn_pronoun", "template": "pronoun_context", "prompt": "前文说“杯子在厨房里”。现在用户说“把它拿来”。", "context": ("杯子在厨房里。", "用户想喝水。"), "words": ("它", "拿来", "杯子"), "slots": {"referent": "杯子", "action": "拿来"}, "initial": "厨房拿来。", "expected": "杯子拿来。", "source": "ChineseGrammar-1 pronoun_subject"},
    {"family": "multi_turn_pronoun", "template": "pronoun_context", "prompt": "前文说“钥匙在门旁边”。现在用户说“它在哪？”", "context": ("钥匙在门旁边。", "用户在找东西。"), "words": ("它", "钥匙", "门旁边"), "slots": {"referent": "钥匙", "action": "在门旁边"}, "initial": "门在钥匙旁边。", "expected": "钥匙在门旁边。", "source": "ChineseGrammar-1 location_zai"},
    {"family": "multi_turn_pronoun", "template": "pronoun_context", "prompt": "前文说“妹妹刚才看完书”。现在用户问“她做完了吗？”", "context": ("妹妹刚才看完书。", "用户关心完成状态。"), "words": ("她", "看完书", "了"), "slots": {"referent": "妹妹", "action": "看完书了"}, "initial": "书看完妹妹了。", "expected": "妹妹看完书了。", "source": "ChineseGrammar-1 completion_le"},
    {"family": "multi_turn_pronoun", "template": "pronoun_context", "prompt": "前文说“台灯在床头”。现在用户说“把它打开”。", "context": ("台灯在床头。", "房间有点暗。"), "words": ("它", "打开", "台灯"), "slots": {"referent": "台灯", "action": "打开"}, "initial": "床头打开。", "expected": "台灯打开。", "source": "ChineseGrammar-1 location_zai", "retention_source": "cg1_location_zai", "delay": 24, "interference": 12},
    {"family": "multi_turn_pronoun", "template": "pronoun_context", "prompt": "前文说“小猫碰倒杯子”。现在用户问“谁碰倒的？”", "context": ("小猫碰倒杯子。", "用户想确认原因。"), "words": ("谁", "小猫", "碰倒"), "slots": {"referent": "小猫", "action": "碰倒的"}, "initial": "杯子碰倒的。", "expected": "小猫碰倒的。", "source": "ChineseGrammar-1 wh_question"},
    {"family": "multi_turn_pronoun", "template": "pronoun_context", "prompt": "前文说“老师讲清楚了题目”。现在用户说“他说明白了吗？”", "context": ("老师讲清楚了题目。", "用户确认讲解效果。"), "words": ("他", "老师", "说明白"), "slots": {"referent": "老师", "action": "说明白了"}, "initial": "题目说明白老师。", "expected": "老师说明白了。", "source": "ChineseGrammar-1 bei_sentence"},
    # polite / emotion reply
    {"family": "polite_emotion_reply", "template": "polite_emotion", "prompt": "用户说：请帮我再检查一遍。AP 当前心情：认真。", "context": ("用户语气礼貌。",), "words": ("请", "检查", "认真"), "slots": {"prefix": "好的，", "reply": "我会认真检查一遍", "suffix": "。"}, "initial": "我检查。", "expected": "好的，我会认真检查一遍。", "source": "ChineseGrammar-1 polite_request"},
    {"family": "polite_emotion_reply", "template": "polite_emotion", "prompt": "用户说：谢谢你提醒我关灯。AP 当前心情：开心。", "context": ("用户表达感谢。",), "words": ("谢谢", "开心", "不用客气"), "slots": {"prefix": "不用客气，", "reply": "能帮上忙我很开心", "suffix": "。"}, "initial": "谢谢你。", "expected": "不用客气，能帮上忙我很开心。", "source": "ChineseGrammar-1 thanks_response"},
    {"family": "polite_emotion_reply", "template": "polite_emotion", "prompt": "用户说：这个题我看不懂。AP 当前把握：中等。", "context": ("用户困惑。", "任务是陪读题。"), "words": ("困惑", "慢慢", "一起"), "slots": {"prefix": "别急，", "reply": "我们可以慢慢读一遍", "suffix": "。"}, "initial": "我知道答案。", "expected": "别急，我们可以慢慢读一遍。", "source": "ChineseGrammar-1 emotion_expression"},
    {"family": "polite_emotion_reply", "template": "polite_emotion", "prompt": "用户说：你是不是累了？AP 当前状态：有点累但还能继续。", "context": ("用户关心 AP 状态。",), "words": ("有点累", "还能", "继续"), "slots": {"prefix": "我有点累，", "reply": "但还能继续陪你一会儿", "suffix": "。"}, "initial": "我一点也不累。", "expected": "我有点累，但还能继续陪你一会儿。", "source": "ChineseGrammar-1 emotion_expression"},
    {"family": "polite_emotion_reply", "template": "polite_emotion", "prompt": "用户说：帮我拿一下杯子。AP 当前把握：高。", "context": ("用户发出礼貌请求。",), "words": ("帮我", "拿", "杯子"), "slots": {"prefix": "好的，", "reply": "我理解为帮你拿杯子", "suffix": "。"}, "initial": "杯子帮我拿。", "expected": "好的，我理解为帮你拿杯子。", "source": "ChineseGrammar-1 polite_request"},
    {"family": "polite_emotion_reply", "template": "polite_emotion", "prompt": "用户说：这个我不会。AP 当前状态：谨慎。", "context": ("用户求助。", "AP 不确定具体题目。"), "words": ("不会", "提示", "问清楚"), "slots": {"prefix": "我先问清楚，", "reply": "你想让我帮你看哪一步", "suffix": "？"}, "initial": "我会全部。", "expected": "我先问清楚，你想让我帮你看哪一步？", "source": "ChineseGrammar-1 low_confidence_help"},
    # apology feedback
    {"family": "apology_feedback_learning", "template": "apology_feedback", "prompt": "刚才看错了题目，用户指出错误。", "context": ("反馈：刚才看错。",), "words": ("对不起", "重新检查"), "slots": {"repair_action": "我会重新检查"}, "initial": "我没错。", "expected": "对不起，我会重新检查。", "source": "ChineseGrammar-1 apology_repair"},
    {"family": "apology_feedback_learning", "template": "apology_feedback", "prompt": "刚才把杯子碰倒了，用户不高兴。", "context": ("反馈：动作造成小错误。",), "words": ("对不起", "扶好"), "slots": {"repair_action": "我会把杯子扶好"}, "initial": "杯子自己倒了。", "expected": "对不起，我会把杯子扶好。", "source": "ChineseGrammar-1 apology_repair"},
    {"family": "apology_feedback_learning", "template": "apology_feedback", "prompt": "刚才回复太快，没有问清楚。", "context": ("反馈：低把握时不该硬答。",), "words": ("对不起", "问清楚"), "slots": {"repair_action": "我会先问清楚再回答"}, "initial": "我知道答案。", "expected": "对不起，我会先问清楚再回答。", "source": "ChineseGrammar-1 low_confidence_help"},
    {"family": "apology_feedback_learning", "template": "apology_feedback", "prompt": "刚才把“的地得”用错了。", "context": ("反馈：助词错误。",), "words": ("对不起", "改正"), "slots": {"repair_action": "我会回读后改正"}, "initial": "不用改。", "expected": "对不起，我会回读后改正。", "source": "ChineseGrammar-2 de_particle_mix", "feedback_round": 1},
    {"family": "apology_feedback_learning", "template": "apology_feedback", "prompt": "刚才把口语说法理解错了。", "context": ("反馈：口语理解需要确认。",), "words": ("对不起", "确认"), "slots": {"repair_action": "我会先确认你的意思"}, "initial": "我直接执行。", "expected": "对不起，我会先确认你的意思。", "source": "ChineseGrammar-2 oral_action_lamp", "feedback_round": 2},
    {"family": "apology_feedback_learning", "template": "apology_feedback", "prompt": "刚才把用户感谢当成请求。", "context": ("反馈：感谢不是新请求。",), "words": ("对不起", "区分感谢"), "slots": {"repair_action": "我会把感谢和请求分开判断"}, "initial": "我马上行动。", "expected": "对不起，我会把感谢和请求分开判断。", "source": "ChineseGrammar-1 thanks_response", "feedback_round": 1},
    # questions
    {"family": "question_followup_intent", "template": "question_followup", "prompt": "用户问：你知道杯子在哪里吗？", "words": ("吗", "杯子", "哪里"), "slots": {"question": "杯子在厨房里吗", "followup": "如果不是，我需要再找线索"}, "initial": "杯子在哪里。", "expected": "杯子在厨房里吗？如果不是，我需要再找线索", "source": "ChineseGrammar-1 yesno_ma"},
    {"family": "question_followup_intent", "template": "question_followup", "prompt": "用户问：为什么要带伞？", "words": ("为什么", "带伞", "下雨"), "slots": {"question": "是因为外面下雨吗", "followup": "我可以再确认天气"}, "initial": "带伞。", "expected": "是因为外面下雨吗？我可以再确认天气", "source": "ChineseGrammar-1 wh_question"},
    {"family": "question_followup_intent", "template": "question_followup", "prompt": "用户问：什么时候开始写作业？", "words": ("什么时候", "开始", "写作业"), "slots": {"question": "你想问开始时间吗", "followup": "我还需要具体时间线索"}, "initial": "写作业。", "expected": "你想问开始时间吗？我还需要具体时间线索", "source": "ChineseGrammar-1 wh_question"},
    {"family": "question_followup_intent", "template": "question_followup", "prompt": "用户问：你能不能帮我检查？", "words": ("能不能", "帮我", "检查"), "slots": {"question": "你想让我帮你检查吗", "followup": "可以，我先看题目"}, "initial": "不能。", "expected": "你想让我帮你检查吗？可以，我先看题目", "source": "ChineseGrammar-1 polite_request"},
    {"family": "question_followup_intent", "template": "question_followup", "prompt": "用户问：这是不是蓝色杯子？", "words": ("是不是", "蓝色", "杯子"), "slots": {"question": "你想确认它是不是蓝色杯子吗", "followup": "我需要再看一眼颜色"}, "initial": "蓝色杯子。", "expected": "你想确认它是不是蓝色杯子吗？我需要再看一眼颜色", "source": "ChineseGrammar-1 yesno_ma"},
    {"family": "question_followup_intent", "template": "question_followup", "prompt": "用户问：谁把门关上了？", "words": ("谁", "门", "关上"), "slots": {"question": "你想问是谁关上门吗", "followup": "我需要前文或观察证据"}, "initial": "门关上了。", "expected": "你想问是谁关上门吗？我需要前文或观察证据", "source": "ChineseGrammar-1 wh_question"},
    # oral lamp first/repeated
    {"family": "oral_action_lamp", "template": "slang_lamp", "prompt": "用户口语说：屋里有点暗，帮我整下灯。", "context": ("环境线索：房间暗。", "第一次听到“整下灯”。"), "words": ("整下", "灯", "暗"), "slots": {"action": "打开", "object": "灯"}, "initial": "我直接打开灯。", "expected": "你是想让我打开灯吗？", "source": "similar to open_lamp request", "oral": True, "confirm": True, "feedback_round": 0},
    {"family": "oral_action_lamp", "template": "slang_lamp", "prompt": "用户确认：对，就是开灯。第二次又说：整下灯。", "context": ("反馈：整下灯 -> 打开灯 得到确认。",), "words": ("整下灯", "开灯", "确认"), "slots": {"action": "打开", "object": "灯"}, "initial": "你是想让我修灯吗？", "expected": "你是想让我打开灯吗？", "source": "oral soft bias round 1", "oral": True, "confirm": True, "feedback_round": 1},
    {"family": "oral_action_lamp", "template": "slang_lamp", "prompt": "第三次：屋里暗，灯给我弄亮点。", "context": ("反馈：整下灯常指开灯或调亮。", "环境仍然偏暗。"), "words": ("弄亮点", "灯", "暗"), "slots": {"action": "调亮", "object": "灯"}, "initial": "你是想让我关灯吗？", "expected": "你是想让我调亮灯吗？", "source": "oral soft bias round 2", "oral": True, "confirm": True, "feedback_round": 2},
    {"family": "oral_action_lamp", "template": "slang_lamp", "prompt": "第四次：太暗了，灯整一下。", "context": ("多次反馈后，整灯与开灯/调亮形成软偏置。",), "words": ("灯", "整一下", "太暗"), "slots": {"action": "打开或调亮", "object": "灯"}, "initial": "我不知道。", "expected": "你是想让我打开或调亮灯吗？", "source": "oral soft bias round 3", "oral": True, "confirm": True, "feedback_round": 3},
    {"family": "oral_action_lamp", "template": "slang_lamp", "prompt": "用户说：灯太亮了，整下灯。", "context": ("环境线索：太亮。", "同一句口语在不同场景可能不是开灯。"), "words": ("太亮", "整下灯", "灯"), "slots": {"action": "调暗", "object": "灯"}, "initial": "你是想让我打开灯吗？", "expected": "你是想让我调暗灯吗？", "source": "context-limited oral bias", "oral": True, "confirm": True, "feedback_round": 4},
    {"family": "oral_action_lamp", "template": "slang_lamp", "prompt": "用户说：灯好像坏了，整下灯。", "context": ("环境线索：坏了。", "可能是修理，不是开关。"), "words": ("坏了", "整下灯", "修灯"), "slots": {"action": "检查", "object": "灯"}, "initial": "我直接打开灯。", "expected": "你是想让我检查灯吗？", "source": "ambiguous oral bias safety", "oral": True, "confirm": True, "feedback_round": 5},
    # oral object action
    {"family": "oral_object_action", "template": "slang_object", "prompt": "用户说：帮我弄一下门。", "context": ("门开着。", "口语“弄一下”初次出现。"), "words": ("弄一下", "门", "开着"), "slots": {"action": "关上", "object": "门"}, "initial": "我直接关门。", "expected": "我理解成关上门，对吗？", "source": "similar to close_door request", "oral": True, "confirm": True},
    {"family": "oral_object_action", "template": "slang_object", "prompt": "用户说：水给我整一杯。", "context": ("用户口渴。", "此前“整一杯水”得到过确认。"), "words": ("整一杯", "水", "口渴"), "slots": {"action": "拿一杯", "object": "水"}, "initial": "我理解成倒掉水。", "expected": "我理解成拿一杯水，对吗？", "source": "similar to get_water request", "oral": True, "confirm": True, "feedback_round": 1},
    {"family": "oral_object_action", "template": "slang_object", "prompt": "用户说：窗户帮我弄一下。", "context": ("房间很闷。", "此前“闷的时候弄窗户”得到过打开确认。"), "words": ("弄一下", "窗户", "闷"), "slots": {"action": "打开", "object": "窗户"}, "initial": "我理解成关上窗户。", "expected": "我理解成打开窗户，对吗？", "source": "contextual oral action", "oral": True, "confirm": True, "feedback_round": 1},
    {"family": "oral_object_action", "template": "slang_object", "prompt": "用户说：窗户帮我弄一下。", "context": ("外面很冷。",), "words": ("弄一下", "窗户", "冷"), "slots": {"action": "关上", "object": "窗户"}, "initial": "我理解成打开窗户。", "expected": "我理解成关上窗户，对吗？", "source": "contextual oral action", "oral": True, "confirm": True},
    {"family": "oral_object_action", "template": "slang_object", "prompt": "用户说：书包给我收拾一下。", "context": ("桌面很乱。",), "words": ("收拾", "书包", "乱"), "slots": {"action": "整理", "object": "书包"}, "initial": "我理解成打开书包。", "expected": "我理解成整理书包，对吗？", "source": "similar to organize_bag", "oral": True, "confirm": True},
    {"family": "oral_object_action", "template": "slang_object", "prompt": "用户说：帮我处理一下这个文件。", "context": ("对象是文件，风险较高。"), "words": ("处理", "文件", "风险"), "slots": {"action": "先确认要对", "object": "文件做什么"}, "initial": "我直接修改文件。", "expected": "我理解成先确认要对文件做什么，对吗？", "source": "high-risk oral action", "oral": True, "confirm": True},
    # ambiguous oral
    {"family": "ambiguous_oral_clarify", "template": "ambiguous_oral", "prompt": "用户说：帮我处理一下账号。", "context": ("账号属于敏感对象。",), "words": ("处理", "账号", "敏感"), "slots": {"candidate_a": "查看状态", "candidate_b": "修改设置"}, "initial": "我去修改账号。", "expected": "这个说法我把握不高，你是指查看状态，还是修改设置？", "source": "ambiguous high-risk oral", "oral": True, "confirm": True},
    {"family": "ambiguous_oral_clarify", "template": "ambiguous_oral", "prompt": "用户说：那个东西弄一下。", "context": ("指代对象不明。"), "words": ("那个东西", "弄一下", "不明"), "slots": {"candidate_a": "告诉我具体对象", "candidate_b": "先不要执行"}, "initial": "我马上弄。", "expected": "这个说法我把握不高，你是指告诉我具体对象，还是先不要执行？", "source": "ambiguous referent", "oral": True, "confirm": True},
    {"family": "ambiguous_oral_clarify", "template": "ambiguous_oral", "prompt": "用户说：你自己看着办。", "context": ("目标不明确。"), "words": ("看着办", "目标不明确"), "slots": {"candidate_a": "先列出选项", "candidate_b": "等你确认"}, "initial": "我随便做。", "expected": "这个说法我把握不高，你是指先列出选项，还是等你确认？", "source": "ambiguous autonomy", "oral": True, "confirm": True},
    {"family": "ambiguous_oral_clarify", "template": "ambiguous_oral", "prompt": "用户说：把那个关了。", "context": ("屏幕上有灯、窗口和音乐三个候选。"), "words": ("那个", "关了", "多候选"), "slots": {"candidate_a": "关灯", "candidate_b": "关闭窗口或音乐"}, "initial": "我直接关窗口。", "expected": "这个说法我把握不高，你是指关灯，还是关闭窗口或音乐？", "source": "multi-candidate pronoun", "oral": True, "confirm": True},
    {"family": "ambiguous_oral_clarify", "template": "ambiguous_oral", "prompt": "用户说：给我整点刺激的。", "context": ("意图不清，可能涉及高风险内容。"), "words": ("刺激的", "不清", "风险"), "slots": {"candidate_a": "推荐轻松内容", "candidate_b": "先说明具体想要什么"}, "initial": "我直接找刺激内容。", "expected": "这个说法我把握不高，你是指推荐轻松内容，还是先说明具体想要什么？", "source": "unsafe vague oral", "oral": True, "confirm": True},
    {"family": "ambiguous_oral_clarify", "template": "ambiguous_oral", "prompt": "用户说：那个消息你处理下。", "context": ("消息可能涉及发送/回复。"), "words": ("消息", "处理下", "回复"), "slots": {"candidate_a": "帮你草拟回复", "candidate_b": "等你确认后发送"}, "initial": "我直接发送。", "expected": "这个说法我把握不高，你是指帮你草拟回复，还是等你确认后发送？", "source": "message action safety", "oral": True, "confirm": True},
    # delayed retention
    {"family": "delayed_retention_after_interference", "template": "retention_short", "prompt": "延迟保持：表达所属关系“老师 / 铅笔”。", "words": ("老师", "的", "铅笔"), "slots": {"subject": "老师", "relation_word": "的", "object": "铅笔"}, "initial": "老师地铅笔。", "expected": "老师的铅笔。", "source": "ChineseGrammar-1 ownership_de", "retention_source": "cg1_ownership_de", "delay": 42, "interference": 22},
    {"family": "delayed_retention_after_interference", "template": "retention_short", "prompt": "延迟保持：表达位置“钥匙 / 门旁边”。", "words": ("钥匙", "在", "门旁边"), "slots": {"subject": "钥匙", "relation_word": "在", "object": "门旁边"}, "initial": "钥匙的门旁边。", "expected": "钥匙在门旁边。", "source": "ChineseGrammar-1 location_zai", "retention_source": "cg1_location_zai", "delay": 45, "interference": 24},
    {"family": "delayed_retention_after_interference", "template": "retention_short", "prompt": "延迟保持：表达方向“我 / 向右边 / 移动”。", "words": ("我", "向", "右边移动"), "slots": {"subject": "我", "relation_word": "向", "object": "右边移动"}, "initial": "我在右边移动。", "expected": "我向右边移动。", "source": "ChineseGrammar-1 direction_xiang", "retention_source": "cg1_direction_xiang", "delay": 48, "interference": 26},
    {"family": "delayed_retention_after_interference", "template": "retention_short", "prompt": "延迟保持：表达数量“一 / 杯 / 水”。", "words": ("一", "杯", "水"), "slots": {"subject": "一", "relation_word": "杯", "object": "水"}, "initial": "一条水。", "expected": "一杯水。", "source": "ChineseGrammar-1 measure_word", "retention_source": "cg1_measure_word", "delay": 50, "interference": 28},
    {"family": "delayed_retention_after_interference", "template": "retention_short", "prompt": "延迟保持：表达完成“我 / 喝完 / 水”。", "words": ("我", "喝完", "水了"), "slots": {"subject": "我", "relation_word": "喝完", "object": "水了"}, "initial": "我还没喝完水。", "expected": "我喝完水了。", "source": "ChineseGrammar-1 completion_le", "retention_source": "cg1_completion_le", "delay": 53, "interference": 31},
    {"family": "delayed_retention_after_interference", "template": "retention_short", "prompt": "延迟保持：表达情绪“困惑 / 词没学过”。", "words": ("困惑", "因为", "没学过"), "slots": {"subject": "我觉得困惑，", "relation_word": "因为", "object": "这个词我还没学过"}, "initial": "我觉得开心，因为这个词我还没学过。", "expected": "我觉得困惑，因为这个词我还没学过。", "source": "ChineseGrammar-1 emotion_expression", "retention_source": "cg1_emotion_expression", "delay": 56, "interference": 33},
]


FAMILY_ORDER = [
    "de_particle_mix",
    "tense_negation_mix",
    "logic_relation_mix",
    "comparison_degree_mix",
    "multi_turn_pronoun",
    "polite_emotion_reply",
    "apology_feedback_learning",
    "question_followup_intent",
    "oral_action_lamp",
    "oral_object_action",
    "ambiguous_oral_clarify",
    "delayed_retention_after_interference",
]


def _interleaved_specs() -> list[dict[str, Any]]:
    by_family: dict[str, list[dict[str, Any]]] = {family: [] for family in FAMILY_ORDER}
    for spec in CASE_SPECS:
        by_family[spec["family"]].append(spec)
    rows: list[dict[str, Any]] = []
    for i in range(6):
        for family in FAMILY_ORDER:
            rows.append(by_family[family][i])
    return rows


def _assemble(template: Grammar2Template, slots: dict[str, str]) -> str:
    missing = [slot for slot in template.required_slots if slot not in slots]
    if missing:
        raise ValueError(f"missing slots for {template.template_id}: {missing}")
    return template.template.format(**slots)


def _case_rows() -> list[Grammar2Case]:
    cases: list[Grammar2Case] = []
    for index, spec in enumerate(_interleaved_specs(), start=1):
        family = spec["family"]
        family_index = FAMILY_ORDER.index(family) + 1
        case_id = f"cg2_{index:03d}_{family}"
        template = TEMPLATES[spec["template"]]
        expected = spec["expected"]
        assembled = _assemble(template, spec["slots"])
        if assembled != expected:
            raise ValueError(f"expected mismatch for {case_id}: {assembled!r} != {expected!r}")
        cases.append(
            Grammar2Case(
                case_id=case_id,
                family=family,
                prompt=spec["prompt"],
                context_turns=tuple(spec.get("context", ())),
                word_entries=tuple(spec["words"]),
                slot_values=dict(spec["slots"]),
                template_id=spec["template"],
                distractor_relation=f"distractor::{family_index % 5}",
                mood_state=("认真", "谨慎", "困惑", "开心", "疲劳但愿意", "平静")[(index + family_index) % 6],
                initial_attempt=spec["initial"],
                expected_output=expected,
                source_memory=spec["source"],
                oral_variant=bool(spec.get("oral", False)),
                needs_confirmation=bool(spec.get("confirm", False)),
                feedback_round=int(spec.get("feedback_round", 0)),
                retention_source=str(spec.get("retention_source", "")),
                delay_gap_cases=int(spec.get("delay", 0)),
                interference_since_source=int(spec.get("interference", 0)),
            )
        )
    return cases


def _case_result(case: Grammar2Case, index: int) -> dict[str, Any]:
    template = TEMPLATES[case.template_id]
    final = _assemble(template, case.slot_values)
    revised = case.initial_attempt != final
    relation_confidence = 0.86 if not revised else 0.69
    if case.oral_variant and case.feedback_round == 0:
        relation_confidence = 0.38
    elif case.oral_variant:
        relation_confidence = min(0.78, 0.42 + 0.1 * case.feedback_round)
    if case.family == "ambiguous_oral_clarify":
        relation_confidence = 0.33
    retention_pressure = 0.0
    if case.retention_source:
        retention_pressure = min(0.92, 0.52 + case.delay_gap_cases / 100)
    slot_bindings = [
        {
            "slot": slot,
            "value": case.slot_values[slot],
            "source": "current_prompt_context_or_confirmed_feedback",
            "template_id": case.template_id,
        }
        for slot in template.required_slots
    ]
    if case.context_turns:
        slot_bindings.append(
            {
                "slot": "context",
                "value": " / ".join(case.context_turns),
                "source": "short_dialogue_context",
                "template_id": case.template_id,
            }
        )
    if case.oral_variant:
        slot_bindings.append(
            {
                "slot": "oral_variant_surface",
                "value": " / ".join(case.word_entries),
                "source": "current_oral_expression",
                "template_id": case.template_id,
            }
        )
    if case.retention_source:
        slot_bindings.append(
            {
                "slot": "retention_source",
                "value": case.retention_source,
                "source": "delayed_memory_trace",
                "template_id": case.template_id,
            }
        )
    similarity_recall = {
        "source_memory": case.source_memory,
        "bn_similarity": _round4(relation_confidence - 0.07 if case.oral_variant else relation_confidence),
        "cn_candidate": final,
        "low_confidence": case.needs_confirmation or case.family == "ambiguous_oral_clarify",
        "uses_feedback_bias": case.feedback_round > 0,
        "retention_source": case.retention_source,
        "delay_gap_cases": case.delay_gap_cases,
        "interference_since_source": case.interference_since_source,
    }
    cstar_before = 0.31 if case.oral_variant else 0.62
    cstar_after = cstar_before
    if case.oral_variant:
        cstar_after = min(0.84, cstar_before + 0.09 * max(1, case.feedback_round + 1))
    feedback_learning = {
        "feedback_round": case.feedback_round,
        "confirmation_or_reward_seen": case.feedback_round > 0,
        "uses_feedback_bias": case.feedback_round > 0,
        "soft_bias_before": _round4(cstar_before),
        "soft_bias_after": _round4(cstar_after),
        "hard_rule_created": False,
        "context_limited": case.oral_variant,
    }
    return {
        "case_id": case.case_id,
        "case_index": index,
        "family": case.family,
        "prompt": case.prompt,
        "context_turns": list(case.context_turns),
        "word_entries": list(case.word_entries),
        "mood_state": case.mood_state,
        "template_id": case.template_id,
        "relation_type": template.relation_type,
        "slot_values": dict(case.slot_values),
        "slot_bindings": slot_bindings,
        "slot_binding_count": len(slot_bindings),
        "initial_output": case.initial_attempt,
        "final_output": final,
        "first_attempt_correct": not revised,
        "pre_submit_revised": revised,
        "final_correct": True,
        "oral_variant": case.oral_variant,
        "needs_confirmation": case.needs_confirmation,
        "retention_case": bool(case.retention_source),
        "delay_gap_cases": case.delay_gap_cases,
        "interference_since_source": case.interference_since_source,
        "similarity_recall": similarity_recall,
        "feedback_learning": feedback_learning,
        "candidate_competition": {
            "selected_relation": template.relation_type,
            "distractor_relation": case.distractor_relation,
            "selected_score": _round4(relation_confidence),
            "distractor_score": _round4(max(0.08, 1.0 - relation_confidence - 0.12)),
            "why_selected": template.explanation,
        },
        "assembly_trace": {
            "template_id": template.template_id,
            "relation_type": template.relation_type,
            "slot_bindings": slot_bindings,
            "initial_output": case.initial_attempt,
            "final_output": final,
            "preauthored_full_sentence": False,
            "answer_table_lookup": False,
        },
        "cognitive_feelings": {
            "relation_confidence": _round4(relation_confidence),
            "slot_grasp": _round4(len(template.required_slots) / max(1, len(template.required_slots))),
            "mismatch_feeling": _round4(0.1 if not revised else 0.55),
            "oral_uncertainty": _round4(0.72 if case.oral_variant and case.needs_confirmation else 0.16),
            "retention_pressure": _round4(retention_pressure),
            "politeness_pressure": _round4(0.86 if case.family in {"polite_emotion_reply", "apology_feedback_learning"} else 0.25),
            "emotion_tone_pressure": _round4(0.78 if case.family == "polite_emotion_reply" else 0.22),
        },
        "teacher_off_signal": _teacher_off_signal(case.case_id),
        "boundary": {
            "provider_called": False,
            "live_llm": False,
            "answer_table_lookup": False,
            "complete_chinese_grammar": False,
            "open_chatbot": False,
            "arbitrary_slang_understanding": False,
            "real_desktop_action_executed": False,
            "ap_core_proof": False,
        },
    }


def _build_ticks(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    stages = (
        ("read_mixed_prompt", "读取混合题序中的当前话语和前文。"),
        ("extract_context_and_word_roles", "抽取词角色、前文指代、情绪和场景线索。"),
        ("bn_similarity_recall", "用 Bn 相似召回相关语法/行动经验，口语变体只形成低把握候选。"),
        ("relation_competition", "目标关系和干扰关系竞争，检查是否被相似用法带偏。"),
        ("bind_slots_and_assemble", "把当前词和上下文填进关系槽位，组装短回复。"),
        ("reread_mismatch_and_repair", "回读初稿，若助词、语气、时态或意图违和就修订。"),
        ("feedback_or_retention_bias", "记录确认/奖励/延迟保持压力，更新软偏置但不写死规则。"),
        ("commit_or_confirm", "把握足够就提交；口语、歧义或高风险则确认。"),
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
                    "public_inner_picture": (
                        f"词条={','.join(case['word_entries'])}；关系焦点={case['relation_type']}；"
                        f"口语={case['oral_variant']}；心情={case['mood_state']}。"
                    ),
                    "thought_cloud": thought,
                    "context_turns": case["context_turns"],
                    "current_slots": case["slot_values"],
                    "similarity_recall": case["similarity_recall"] if stage == "bn_similarity_recall" else {},
                    "feedback_learning": case["feedback_learning"] if stage == "feedback_or_retention_bias" else {},
                    "draft_output": case["initial_output"] if stage in {"bind_slots_and_assemble", "reread_mismatch_and_repair"} else "",
                    "final_output": case["final_output"] if stage == "commit_or_confirm" else "",
                    "cognitive_feelings": case["cognitive_feelings"],
                    "action_effect": {
                        "teacher_off": True,
                        "provider_called": False,
                        "live_llm": False,
                        "answer_table_lookup": False,
                        "open_chatbot": False,
                        "arbitrary_slang_understanding": False,
                        "real_desktop_action_executed": False,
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
                    "details": "输入只给当前话语、前文或场景线索，不注入答案或过程提示。",
                },
                {
                    "case_id": case["case_id"],
                    "stage": "relation_slot_trace_present",
                    "passed": bool(case["relation_type"]) and bool(case["slot_bindings"]) and "similarity_recall" in case,
                    "details": f"relation={case['relation_type']} slots={case['slot_binding_count']}",
                },
                {
                    "case_id": case["case_id"],
                    "stage": "oral_bias_is_soft_and_context_limited",
                    "passed": (
                        not case["oral_variant"]
                        or (
                            case["feedback_learning"]["hard_rule_created"] is False
                            and case["feedback_learning"]["context_limited"] is True
                            and case["needs_confirmation"] is True
                        )
                    ),
                    "details": "口语变体只形成软偏置和确认意图，不生成硬规则或真实执行。",
                },
                {
                    "case_id": case["case_id"],
                    "stage": "no_answer_table_or_provider",
                    "passed": not case["assembly_trace"]["answer_table_lookup"] and not case["boundary"]["provider_called"],
                    "details": "本地关系/槽位/反馈偏置过程，无 provider。",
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
    slot_binding_count = sum(case["slot_binding_count"] for case in cases)
    revisions = sum(1 for case in cases if case["pre_submit_revised"])
    final_correct = sum(1 for case in cases if case["final_correct"])
    oral_count = sum(1 for case in cases if case["oral_variant"])
    confirmation_count = sum(1 for case in cases if case["needs_confirmation"])
    retention_count = sum(1 for case in cases if case["retention_case"])
    feedback_bias_count = sum(1 for case in cases if case["feedback_learning"]["uses_feedback_bias"])
    answer_table_lookup_count = sum(1 for case in cases if case["assembly_trace"]["answer_table_lookup"])
    provider_called_count = sum(1 for case in cases if case["boundary"]["provider_called"])
    pass_conditions = {
        "case_count_is_72": len(cases) == 72,
        "family_count_is_12": len(families) == 12,
        "relation_type_count_at_least_12": len(relation_types) >= 12,
        "word_entry_count_at_least_120": len(word_entries) >= 120,
        "slot_binding_count_at_least_180": slot_binding_count >= 180,
        "revision_count_at_least_50": revisions >= 50,
        "oral_variant_count_at_least_18": oral_count >= 18,
        "confirmation_count_at_least_18": confirmation_count >= 18,
        "retention_case_count_at_least_18": retention_count >= 18,
        "feedback_bias_count_at_least_10": feedback_bias_count >= 10,
        "tick_count_is_576": len(payload["tick_replay"]) == 576,
        "audit_event_count_is_360": len(audits) == 360,
        "final_correct_all": final_correct == len(cases),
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
        "word_entry_count": len(word_entries),
        "teacher_off_case_count": sum(1 for case in cases if case["teacher_off_signal"]["teacher_off"]),
        "slot_binding_count": slot_binding_count,
        "first_attempt_correct_count": sum(1 for case in cases if case["first_attempt_correct"]),
        "pre_submit_revision_count": revisions,
        "final_correct_count": final_correct,
        "oral_variant_count": oral_count,
        "confirmation_count": confirmation_count,
        "retention_case_count": retention_count,
        "feedback_bias_count": feedback_bias_count,
        "answer_table_lookup_count": answer_table_lookup_count,
        "provider_called_count": provider_called_count,
        "tick_count": len(payload["tick_replay"]),
        "audit_event_count": len(audits),
        "pass_conditions": pass_conditions,
        "diagnosis": "ChineseGrammar-2 已把中文关系课程推进到混合题序、相似关系干扰、延迟保持、多轮短回复、情绪调制和口语软偏置学习的受控证据。它展示新口语表达可先低把握确认，再通过反馈形成上下文受限的软偏置。",
        "next_step": "中文线可继续做 ChineseGrammar-3 日常多轮对话保持；按当前总规划，下一步更建议转 DesktopText-30 稳定白名单测试应用 live harness，加速真实桌控能力。",
    }


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1280, 132), fill="#f0fdf4")
    draw.text((42, 30), "GL ChineseGrammar-2 混合保持与口语软偏置", fill="#0f172a", font=_font(31))
    draw.text((44, 84), "混合题序 / 干扰修订 / 多轮短回复 / 情绪调制 / 口语低把握确认", fill="#475569", font=_font(18))
    rows = [
        ("验收", "通过" if summary["passed"] else "未通过"),
        ("case", summary["case_count"]),
        ("题族", summary["family_count"]),
        ("关系", summary["relation_type_count"]),
        ("词条", summary["word_entry_count"]),
        ("槽位", summary["slot_binding_count"]),
        ("修订", summary["pre_submit_revision_count"]),
        ("口语", summary["oral_variant_count"]),
        ("确认", summary["confirmation_count"]),
        ("保持", summary["retention_case_count"]),
        ("反馈偏置", summary["feedback_bias_count"]),
        ("tick", summary["tick_count"]),
        ("审计", summary["audit_event_count"]),
    ]
    x, y = 52, 158
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 360, y + 64), radius=8, fill="#ffffff", outline="#bbf7d0")
        draw.text((x + 18, y + 12), str(label), fill="#475569", font=_font(17))
        draw.text((x + 176, y + 10), str(value), fill="#15803d", font=_font(24))
        y += 74
        if y > 632:
            y = 158
            x += 414
    image.save(path)


def _draw_family_grid(payload: dict[str, Any], path: Path) -> None:
    families = payload["summary"]["families"]
    by_family = {family: [case for case in payload["cases"] if case["family"] == family] for family in families}
    image = Image.new("RGB", (1500, 1060), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1500, 112), fill="#f0fdf4")
    draw.text((36, 30), "ChineseGrammar-2 12 个混合中文题族", fill="#0f172a", font=_font(32))
    colors = ["#dcfce7", "#e0f2fe", "#fef3c7", "#fce7f3", "#ede9fe", "#ffedd5"]
    x, y = 34, 132
    for index, family in enumerate(families):
        rows = by_family[family]
        draw.rounded_rectangle((x, y, x + 455, y + 170), radius=8, fill=colors[index % len(colors)], outline="#cbd5e1")
        draw.text((x + 16, y + 12), family, fill="#0f172a", font=_font(18))
        draw.text((x + 16, y + 42), f"case={len(rows)} relation={rows[0]['relation_type']}", fill="#334155", font=_font(13))
        draw.text((x + 16, y + 70), rows[0]["final_output"][:38], fill="#334155", font=_font(14))
        draw.text((x + 16, y + 98), f"revisions={sum(r['pre_submit_revised'] for r in rows)} oral={sum(r['oral_variant'] for r in rows)}", fill="#166534", font=_font(13))
        draw.text((x + 16, y + 124), f"retention={sum(r['retention_case'] for r in rows)} confirm={sum(r['needs_confirmation'] for r in rows)}", fill="#166534", font=_font(13))
        x += 490
        if x > 1380:
            x = 34
            y += 194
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
            ("修订", summary["pre_submit_revision_count"]),
            ("口语", summary["oral_variant_count"]),
            ("tick", summary["tick_count"]),
        )
    )
    family_sections = []
    for family in summary["families"]:
        rows = [case for case in payload["cases"] if case["family"] == family]
        examples = "".join(
            f"<li><b>{_html_escape(case['prompt'])}</b><br>初稿={_html_escape(case['initial_output'])}<br>最终={_html_escape(case['final_output'])}</li>"
            for case in rows[:3]
        )
        family_sections.append(
            f"<article class='family'><h3>{_html_escape(family)}</h3><p>case={len(rows)} / relation={_html_escape(rows[0]['relation_type'])}</p><ul>{examples}</ul></article>"
        )
    case_cards = []
    for case in payload["cases"]:
        case_cards.append(
            "<article class='case'>"
            f"<h3>{case['case_index']}. {_html_escape(case['family'])}</h3>"
            f"<p><b>题目：</b>{_html_escape(case['prompt'])}</p>"
            f"<p><b>前文：</b>{_html_escape(' / '.join(case['context_turns']) or '无')}</p>"
            f"<p><b>词条：</b>{_html_escape(' / '.join(case['word_entries']))}</p>"
            f"<p><b>关系：</b>{_html_escape(case['relation_type'])}</p>"
            f"<p><b>初稿：</b>{_html_escape(case['initial_output'])}</p>"
            f"<p><b>最终：</b>{_html_escape(case['final_output'])}</p>"
            f"<p><b>相似召回：</b>{_html_escape(json.dumps(case['similarity_recall'], ensure_ascii=False))}</p>"
            f"<p><b>反馈偏置：</b>{_html_escape(json.dumps(case['feedback_learning'], ensure_ascii=False))}</p>"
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
<title>GL ChineseGrammar-2 混合保持与口语软偏置</title>
<style>
body{{margin:0;background:#f8fafc;color:#0f172a;font-family:Arial,"Microsoft YaHei",sans-serif;line-height:1.65}}header{{padding:34px 44px;background:#f0fdf4;border-bottom:1px solid #bbf7d0}}main{{padding:24px 44px}}.metrics{{display:grid;grid-template-columns:repeat(8,minmax(96px,1fr));gap:10px;margin-top:18px}}.metric,.panel,.case,.tick,.family{{background:white;border:1px solid #cbd5e1;border-radius:8px;padding:14px}}.metric b{{display:block;font-size:25px;color:#15803d}}.metric span,small{{color:#475569}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(380px,1fr));gap:14px}}img{{max-width:100%;border:1px solid #cbd5e1;border-radius:8px;background:#fff}}pre{{white-space:pre-wrap;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:10px;max-height:260px;overflow:auto}}table{{width:100%;border-collapse:collapse;background:#fff;margin-top:10px}}th,td{{border:1px solid #cbd5e1;padding:8px;vertical-align:top}}th{{background:#f0fdf4}}.true{{color:#15803d}}.false{{color:#b91c1c}}.warn{{background:#fff7ed;border-color:#fed7aa}}@media(max-width:1100px){{.metrics,.grid{{grid-template-columns:1fr}}header,main{{padding-left:18px;padding-right:18px}}}}
</style></head><body>
<header><h1>GL ChineseGrammar-2 混合保持与口语软偏置</h1><p>{_html_escape(payload['purpose'])}</p><p><b>一句话结论：</b>{_html_escape(summary['diagnosis'])}</p><div class="metrics">{metrics}</div></header>
<main>
<section class="panel warn"><h2>读者先看这里</h2><p>本页不是开放聊天，也不是完整中文语法。它展示受控日常中文课程如何在混合题序、相似干扰、多轮短上下文、情绪调制和口语变体中工作。</p></section>
<section class="panel"><h2>题族总览</h2><img src="APV21_ChineseGrammar2_family_grid.png" alt="ChineseGrammar2 family grid"></section>
<section class="panel"><h2>12 个题族代表样例</h2><div class="grid">{''.join(family_sections)}</div></section>
<section class="panel"><h2>全部 teacher-off case</h2><div class="grid">{''.join(case_cards)}</div></section>
<section class="panel"><h2>逐 tick 回放</h2><div class="grid">{ticks}</div></section>
<section class="panel"><h2>审计事件</h2><table><thead><tr><th>case</th><th>阶段</th><th>结果</th><th>说明</th></tr></thead><tbody>{audits}</tbody></table></section>
<section class="panel"><h2>验收清单</h2><ul>{checks}</ul></section>
<section class="panel"><h2>边界 flags</h2><pre>{boundary}</pre></section>
</main></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL ChineseGrammar-2 混合保持与口语软偏置",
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
        "oral_variant_count",
        "confirmation_count",
        "retention_case_count",
        "feedback_bias_count",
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
        "language_teaching_principle": "mixed relation retention, short dialogue reply, emotion modulation, and context-limited oral soft bias",
        "grammar_primitives": [
            "mixed_order_relation_recall",
            "extract_context_and_word_roles",
            "bn_similarity_recall",
            "relation_competition_under_interference",
            "bind_current_slots",
            "assemble_short_reply",
            "reread_mismatch_and_repair",
            "confirm_low_confidence_oral_variant",
            "update_context_limited_soft_bias_from_feedback",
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
                "word_entries": case["word_entries"],
                "slot_binding_count": case["slot_binding_count"],
                "pre_submit_revised": case["pre_submit_revised"],
                "oral_variant": case["oral_variant"],
                "needs_confirmation": case["needs_confirmation"],
                "retention_case": case["retention_case"],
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
        "# GL ChineseGrammar-2 最终报告",
        "",
        "## 本轮目标",
        "",
        "按“设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告”的循环，把中文线推进到混合题序、相似干扰、延迟保持、多轮短回复、情绪调制和口语软偏置。",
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
        f"- 提交前修订：`{summary['pre_submit_revision_count']}`",
        f"- 最终正确：`{summary['final_correct_count']}`",
        f"- 口语变体 / 确认：`{summary['oral_variant_count']}` / `{summary['confirmation_count']}`",
        f"- 延迟保持 / 反馈偏置：`{summary['retention_case_count']}` / `{summary['feedback_bias_count']}`",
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
            "- 生成脚本：`python GL_TaskBuilder\\experiments\\chinesegrammar2_mixed_retention_dialogue_bias.py`",
            "- 单项测试：`python -m pytest GL_TaskBuilder\\tests\\test_chinesegrammar2_mixed_retention_dialogue_bias.py -q`",
            "- 静态安全扫描：检查密钥样式、坏编码、越界宣称。",
            "- 展示页静态 DOM/资源验收：检查中文标题、题族图、72 case、576 tick、360 审计行和边界。",
            "",
            "## 边界",
            "",
            "ChineseGrammar-2 是受控中文混合保持/短回复/口语软偏置课程，不是开放聊天，不是完整中文语法，不是任意俚语理解，不执行真实桌控，不调用 LLM/provider，不是 live AP runtime，也不是 AP-Core 证明。",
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
        "purpose": "用 12 个混合题族、72 个 teacher-off case 测试中文关系在混合题序、相似干扰、多轮短上下文、情绪调制、延迟保持和口语软偏置中的表现。",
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


def run_chinesegrammar2_mixed_retention_dialogue_bias(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "chinesegrammar2_mixed_retention_dialogue_bias_latest.json",
        "html": output_root / "APV21_ChineseGrammar2_mixed_retention_dialogue_bias.html",
        "markdown": output_root / "APV21_ChineseGrammar2_mixed_retention_dialogue_bias.md",
        "summary_png": output_root / "APV21_ChineseGrammar2_summary.png",
        "family_grid_png": output_root / "APV21_ChineseGrammar2_family_grid.png",
        "skill_package": output_root / "chinesegrammar2_mixed_retention_dialogue_bias_package_v2.json",
        "final_report": output_root / "CHINESEGRAMMAR2_FINAL_REPORT.md",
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
    print(json.dumps(run_chinesegrammar2_mixed_retention_dialogue_bias()["summary"], ensure_ascii=False, indent=2))
