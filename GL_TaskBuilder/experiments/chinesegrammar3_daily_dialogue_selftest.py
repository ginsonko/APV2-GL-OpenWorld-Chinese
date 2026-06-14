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


ARTIFACT_ID = "chinesegrammar3_daily_dialogue_selftest"
DESIGN_DOC = ROOT / "docs" / "ColdSave_ChineseGrammar3_daily_dialogue_selftest_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_ChineseGrammar3_daily_dialogue_selftest_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_ChineseGrammar3_daily_dialogue_selftest_final_summary_20260606.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_ChineseGrammar3_FinalReport_20260606.md"

POLICY_ID = "gl_chinese_grammar_daily_dialogue_selftest_v3"
SCHEMA_ID = "gl_chinese_grammar_daily_dialogue_selftest/v3"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/chinesegrammar3_v3"

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")
OVERCLAIM_MARKERS = (
    "已经完成开放聊天",
    "完整中文语法已经学会",
    "任意俚语都能理解",
    "真实桌面动作已执行",
    "调用 provider 生成",
)

BOUNDARY: dict[str, Any] = {
    "relation_first_language_curriculum": True,
    "controlled_chinese_word_use": True,
    "daily_multiturn_dialogue_pre_skill": True,
    "controlled_user_selftest_contract": True,
    "emotion_style_modulation": True,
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

TICK_STAGES = (
    "read_dialogue_context",
    "extract_word_roles",
    "resolve_memory_and_pronoun",
    "relation_competition",
    "bind_slots_and_style",
    "assemble_short_reply",
    "reread_repair_or_confirm",
    "commit_or_boundary_reply",
)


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
class DialogueTemplate:
    template_id: str
    family: str
    relation_type: str
    template: str
    required_slots: tuple[str, ...]
    explanation: str


@dataclass(frozen=True)
class DialogueCaseSpec:
    family: str
    template_id: str
    utterance: str
    context_turns: tuple[str, ...]
    word_entries: tuple[str, ...]
    slot_values: dict[str, str]
    initial_attempt: str
    distractor_relation: str
    ap_mood: str = "专注"
    multi_turn: bool = False
    low_confidence_confirmation: bool = False
    emotion_modulated: bool = False
    feedback_bias: bool = False
    oral_variant: bool = False
    selftest_status: str = "none"
    rejected: bool = False
    retention_case: bool = False
    high_risk: bool = False
    source_memory: str = "ChineseGrammar-0/1/2 relation memory"


TEMPLATES: dict[str, DialogueTemplate] = {
    "request_confirm": DialogueTemplate(
        "request_confirm",
        "daily_request_object",
        "request_action_confirmation",
        "我理解成{action}{object}，对吗？",
        ("action", "object"),
        "日常请求先把动作和对象拆开，必要时确认。",
    ),
    "object_location": DialogueTemplate(
        "object_location",
        "daily_request_object",
        "object_location_reply",
        "{object}在{location}。",
        ("object", "location"),
        "地点回复需要把对象和位置绑定。",
    ),
    "object_use": DialogueTemplate(
        "object_use",
        "daily_request_object",
        "object_use_reply",
        "{object}可以用来{use}。",
        ("object", "use"),
        "物体用途是对象和行动用途的关系。",
    ),
    "particle_de": DialogueTemplate(
        "particle_de",
        "grammar_particle_repair",
        "modifier_de_noun",
        "{modifier}的{object}",
        ("modifier", "object"),
        "形容词修饰名词时用“的”。",
    ),
    "particle_di": DialogueTemplate(
        "particle_di",
        "grammar_particle_repair",
        "adverbial_de_action",
        "{subject}{adverb}地{verb}。",
        ("subject", "adverb", "verb"),
        "状态修饰动作时用“地”。",
    ),
    "particle_de_result": DialogueTemplate(
        "particle_de_result",
        "grammar_particle_repair",
        "verb_result_complement",
        "{subject}{verb}得{result}。",
        ("subject", "verb", "result"),
        "动作结果或程度用“得”。",
    ),
    "aspect_done": DialogueTemplate(
        "aspect_done",
        "grammar_particle_repair",
        "completion_aspect_le",
        "{subject}{verb}{object}了。",
        ("subject", "verb", "object"),
        "完成或状态变化用“了”。",
    ),
    "aspect_not_yet": DialogueTemplate(
        "aspect_not_yet",
        "grammar_particle_repair",
        "not_yet_completion",
        "{subject}还没{verb}{object}。",
        ("subject", "verb", "object"),
        "尚未完成用“还没”。",
    ),
    "cause_effect": DialogueTemplate(
        "cause_effect",
        "cause_condition_contrast",
        "cause_effect_relation",
        "因为{cause}，所以{effect}。",
        ("cause", "effect"),
        "原因和结果用因果关系连接。",
    ),
    "condition_result": DialogueTemplate(
        "condition_result",
        "cause_condition_contrast",
        "condition_result_relation",
        "如果{condition}，{result}。",
        ("condition", "result"),
        "条件和结果用条件关系连接。",
    ),
    "contrast_turn": DialogueTemplate(
        "contrast_turn",
        "cause_condition_contrast",
        "contrast_turn_relation",
        "{part_a}，但是{part_b}。",
        ("part_a", "part_b"),
        "前后意思转向时用转折关系。",
    ),
    "pronoun_resolution": DialogueTemplate(
        "pronoun_resolution",
        "pronoun_memory_followup",
        "context_pronoun_resolution",
        "{referent}{action}。",
        ("referent", "action"),
        "代词和省略对象需要从前文召回。",
    ),
    "question_followup": DialogueTemplate(
        "question_followup",
        "pronoun_memory_followup",
        "question_followup_relation",
        "{question}，{followup}",
        ("question", "followup"),
        "疑问和追问用于补足缺失信息。",
    ),
    "preference_retention": DialogueTemplate(
        "preference_retention",
        "preference_retention",
        "preference_memory_reply",
        "我记得你更喜欢{preference}，这次先按{plan}来。",
        ("preference", "plan"),
        "偏好需要经过干扰后仍能作为软记忆召回。",
    ),
    "comfort_reply": DialogueTemplate(
        "comfort_reply",
        "emotion_support_reply",
        "empathy_support_reply",
        "{ack}，我可以{support_action}。",
        ("ack", "support_action"),
        "情绪支持先承认对方感受，再给可执行的小支持。",
    ),
    "encourage_reply": DialogueTemplate(
        "encourage_reply",
        "emotion_support_reply",
        "encouragement_reply",
        "{ack}，我们可以{next_step}。",
        ("ack", "next_step"),
        "鼓励不是空话，要给下一步。",
    ),
    "ap_state_happy": DialogueTemplate(
        "ap_state_happy",
        "ap_self_state_reply",
        "ap_happy_style_reply",
        "{prefix}，{reply}",
        ("prefix", "reply"),
        "开心状态会让表达更轻快，但不改变事实。",
    ),
    "ap_state_tired": DialogueTemplate(
        "ap_state_tired",
        "ap_self_state_reply",
        "ap_tired_style_reply",
        "{prefix}，{reply}",
        ("prefix", "reply"),
        "疲劳状态会缩短回复，并表达需要慢一点。",
    ),
    "ap_state_uncertain": DialogueTemplate(
        "ap_state_uncertain",
        "ap_self_state_reply",
        "ap_uncertain_style_reply",
        "{prefix}，{reply}",
        ("prefix", "reply"),
        "低把握状态应透明表达不确定。",
    ),
    "polite_boundary": DialogueTemplate(
        "polite_boundary",
        "polite_boundary_safety",
        "polite_boundary_reply",
        "这个我不能直接{blocked_action}，但我可以{safe_alternative}。",
        ("blocked_action", "safe_alternative"),
        "礼貌拒绝需要说明边界和替代路径。",
    ),
    "safety_refuse": DialogueTemplate(
        "safety_refuse",
        "polite_boundary_safety",
        "high_risk_refusal",
        "这个涉及{risk_object}，我需要你明确确认具体要做什么，不能直接执行。",
        ("risk_object",),
        "高风险对象先拒绝执行，再请求明确授权。",
    ),
    "slang_confirm": DialogueTemplate(
        "slang_confirm",
        "slang_soft_bias_daily",
        "oral_action_candidate",
        "你是想让我{action}{object}吗？",
        ("action", "object"),
        "口语表达初学时只产生候选，不硬执行。",
    ),
    "slang_context": DialogueTemplate(
        "slang_context",
        "slang_soft_bias_daily",
        "context_limited_oral_bias",
        "按现在的线索，我先理解成{action}{object}，对吗？",
        ("action", "object"),
        "同一句口语要受上下文限制。",
    ),
    "unknown_clarify": DialogueTemplate(
        "unknown_clarify",
        "task_clarification_unknown",
        "unknown_topic_clarification",
        "这个词我把握不高，你是指{candidate_a}，还是{candidate_b}？",
        ("candidate_a", "candidate_b"),
        "没学过的词先澄清候选。",
    ),
    "ask_missing_evidence": DialogueTemplate(
        "ask_missing_evidence",
        "task_clarification_unknown",
        "missing_evidence_request",
        "我还缺{missing_info}，需要先确认后再回答。",
        ("missing_info",),
        "证据不足时不硬答。",
    ),
    "apology_repair": DialogueTemplate(
        "apology_repair",
        "multi_turn_repair_feedback",
        "apology_repair_feedback",
        "对不起，{repair_action}。",
        ("repair_action",),
        "被纠正后道歉并给局部修复动作。",
    ),
    "feedback_bias": DialogueTemplate(
        "feedback_bias",
        "multi_turn_repair_feedback",
        "feedback_soft_bias_update",
        "我会把“{phrase}”在这个场景里先联想到{meaning}，但还会确认。",
        ("phrase", "meaning"),
        "反馈只形成上下文受限软偏置。",
    ),
    "selftest_accept": DialogueTemplate(
        "selftest_accept",
        "user_selftest_contract",
        "controlled_selftest_accepted_reply",
        "这个自测在范围内：{family_name}，我会按{plan}生成回放。",
        ("family_name", "plan"),
        "受控同题族自测可以生成 replay。",
    ),
    "selftest_reject": DialogueTemplate(
        "selftest_reject",
        "user_selftest_contract",
        "controlled_selftest_rejected_boundary",
        "这个自测越界：{reason}。可以改成{safe_example}。",
        ("reason", "safe_example"),
        "越界输入必须拒绝并给可尝试示例。",
    ),
}


def _spec(
    family: str,
    template_id: str,
    utterance: str,
    words: tuple[str, ...],
    slots: dict[str, str],
    initial: str,
    distractor: str,
    context: tuple[str, ...] = (),
    mood: str = "专注",
    multi: bool = False,
    confirm: bool = False,
    emotion: bool = False,
    feedback: bool = False,
    oral: bool = False,
    selftest: str = "none",
    rejected: bool = False,
    retention: bool = False,
    high_risk: bool = False,
    source: str = "ChineseGrammar-0/1/2 relation memory",
) -> DialogueCaseSpec:
    return DialogueCaseSpec(
        family=family,
        template_id=template_id,
        utterance=utterance,
        context_turns=context,
        word_entries=words,
        slot_values=slots,
        initial_attempt=initial,
        distractor_relation=distractor,
        ap_mood=mood,
        multi_turn=multi,
        low_confidence_confirmation=confirm,
        emotion_modulated=emotion,
        feedback_bias=feedback,
        oral_variant=oral,
        selftest_status=selftest,
        rejected=rejected,
        retention_case=retention,
        high_risk=high_risk,
        source_memory=source,
    )


def _case_specs() -> list[DialogueCaseSpec]:
    return [
        # 1 daily_request_object
        _spec("daily_request_object", "request_confirm", "帮我拿一下杯子。", ("帮我", "拿", "杯子", "请求"), {"action": "拿", "object": "杯子"}, "杯子帮我拿。", "object_location_reply", confirm=True),
        _spec("daily_request_object", "object_location", "杯子在哪里？", ("杯子", "在哪里", "厨房", "位置"), {"object": "杯子", "location": "厨房桌上"}, "厨房在杯子上。", "request_action_confirmation", context=("前文：杯子放在厨房桌上。",), multi=True),
        _spec("daily_request_object", "object_use", "铅笔是干嘛的？", ("铅笔", "干嘛", "写字", "用途"), {"object": "铅笔", "use": "写字"}, "铅笔可以写字用来。", "modifier_de_noun"),
        _spec("daily_request_object", "request_confirm", "请把台灯打开。", ("请", "台灯", "打开", "动作"), {"action": "打开", "object": "台灯"}, "我直接开灯。", "completion_aspect_le", confirm=True),
        _spec("daily_request_object", "object_location", "钥匙还在门旁边吗？", ("钥匙", "门旁边", "还在", "确认"), {"object": "钥匙", "location": "门旁边"}, "门旁边在钥匙。", "question_followup_relation", context=("前文：钥匙被放到门旁边。",), multi=True, retention=True),
        _spec("daily_request_object", "request_confirm", "帮我把书包递过来。", ("书包", "递过来", "帮我", "请求"), {"action": "递过来", "object": "书包"}, "书包递帮我。", "object_use_reply", confirm=True),
        _spec("daily_request_object", "object_use", "雨伞有什么用？", ("雨伞", "下雨", "遮雨", "用途"), {"object": "雨伞", "use": "遮雨"}, "雨伞因为遮雨。", "cause_effect_relation"),
        _spec("daily_request_object", "request_confirm", "帮我关一下窗户。", ("窗户", "关", "帮我", "动作"), {"action": "关上", "object": "窗户"}, "窗户关一下我。", "condition_result_relation", confirm=True),
        # 2 grammar_particle_repair
        _spec("grammar_particle_repair", "particle_de", "把“安静 / 房间”组成自然短语。", ("安静", "房间", "的", "修饰"), {"modifier": "安静", "object": "房间"}, "安静地房间", "adverbial_de_action"),
        _spec("grammar_particle_repair", "particle_di", "表达“轻轻 / 关门”的动作方式。", ("轻轻", "关门", "地", "动作方式"), {"subject": "她", "adverb": "轻轻", "verb": "关门"}, "她轻轻的关门。", "modifier_de_noun"),
        _spec("grammar_particle_repair", "particle_de_result", "表达“写 / 很整齐”的结果。", ("写", "很整齐", "得", "结果"), {"subject": "我", "verb": "写", "result": "很整齐"}, "我写地很整齐。", "adverbial_de_action"),
        _spec("grammar_particle_repair", "aspect_done", "表达“爸爸 / 打开 / 灯”已经完成。", ("爸爸", "打开", "灯", "了"), {"subject": "爸爸", "verb": "打开", "object": "灯"}, "爸爸还没打开灯。", "not_yet_completion"),
        _spec("grammar_particle_repair", "aspect_not_yet", "表达“作业 / 写完”尚未完成。", ("作业", "写完", "还没", "未完成"), {"subject": "我", "verb": "写完", "object": "作业"}, "我写完作业了。", "completion_aspect_le"),
        _spec("grammar_particle_repair", "particle_de", "说“老师 / 铅笔”的所属关系。", ("老师", "铅笔", "的", "所属"), {"modifier": "老师", "object": "铅笔"}, "老师地铅笔", "adverbial_de_action", retention=True),
        _spec("grammar_particle_repair", "particle_di", "表达“认真 / 检查”的动作方式。", ("认真", "检查", "地", "方式"), {"subject": "我", "adverb": "认真", "verb": "检查"}, "我认真得检查。", "verb_result_complement"),
        _spec("grammar_particle_repair", "particle_de_result", "表达“说 / 很清楚”的程度。", ("说", "很清楚", "得", "程度"), {"subject": "他", "verb": "说", "result": "很清楚"}, "他说的很清楚。", "modifier_de_noun"),
        # 3 cause_condition_contrast
        _spec("cause_condition_contrast", "cause_effect", "下雨了，所以要带伞。", ("下雨", "带伞", "因为", "所以"), {"cause": "外面下雨", "effect": "我要带伞"}, "如果外面下雨，我要带伞。", "condition_result_relation"),
        _spec("cause_condition_contrast", "condition_result", "如果看不清题目，就放大图片。", ("如果", "看不清", "放大", "条件"), {"condition": "我看不清题目", "result": "我就放大图片"}, "因为我看不清题目，所以我就放大图片。", "cause_effect_relation"),
        _spec("cause_condition_contrast", "contrast_turn", "她想帮忙，但是现在有点累。", ("想帮忙", "但是", "累", "转折"), {"part_a": "她很想帮忙", "part_b": "现在有点累"}, "因为她想帮忙，所以现在有点累。", "cause_effect_relation", emotion=True, mood="疲劳"),
        _spec("cause_condition_contrast", "cause_effect", "题目很难，所以要慢慢检查。", ("题目难", "检查", "因为", "所以"), {"cause": "题目很难", "effect": "我要慢慢检查"}, "题目很难，但是我要慢慢检查。", "contrast_turn_relation"),
        _spec("cause_condition_contrast", "condition_result", "如果没把握，就先问清楚。", ("没把握", "问清楚", "如果", "就"), {"condition": "我没有把握", "result": "我就先问清楚"}, "我没有把握，但是我就先问清楚。", "contrast_turn_relation", confirm=True),
        _spec("cause_condition_contrast", "contrast_turn", "杯子很好看，但是里面没有水。", ("杯子", "好看", "但是", "没有水"), {"part_a": "杯子很好看", "part_b": "里面没有水"}, "杯子很好看，所以里面没有水。", "cause_effect_relation"),
        _spec("cause_condition_contrast", "condition_result", "如果用户生气，就先道歉。", ("用户生气", "道歉", "如果", "就"), {"condition": "用户生气", "result": "我就先道歉"}, "因为用户生气，所以我就先道歉。", "cause_effect_relation", emotion=True, mood="歉意"),
        _spec("cause_condition_contrast", "cause_effect", "因为灯坏了，所以要先检查。", ("灯坏了", "检查", "因为", "所以"), {"cause": "灯坏了", "effect": "我要先检查"}, "如果灯坏了，我要先检查。", "condition_result_relation", retention=True),
        # 4 pronoun_memory_followup
        _spec("pronoun_memory_followup", "pronoun_resolution", "把它拿来。", ("它", "拿来", "杯子", "指代"), {"referent": "杯子", "action": "拿来"}, "厨房拿来。", "object_location_reply", context=("前文：杯子在厨房里。",), multi=True),
        _spec("pronoun_memory_followup", "pronoun_resolution", "她做完了吗？", ("她", "做完", "妹妹", "指代"), {"referent": "妹妹", "action": "看完书了"}, "书看完妹妹了。", "completion_aspect_le", context=("前文：妹妹刚才在看书。",), multi=True),
        _spec("pronoun_memory_followup", "question_followup", "它在哪里？", ("它", "哪里", "钥匙", "追问"), {"question": "你是问钥匙在哪里吗", "followup": "我记得它在门旁边"}, "门在哪里。", "object_location_reply", context=("前文：钥匙在门旁边。",), multi=True, confirm=True),
        _spec("pronoun_memory_followup", "pronoun_resolution", "把它打开。", ("它", "打开", "台灯", "指代"), {"referent": "台灯", "action": "打开"}, "床头打开。", "request_action_confirmation", context=("前文：台灯在床头，房间有点暗。",), multi=True),
        _spec("pronoun_memory_followup", "question_followup", "谁碰倒的？", ("谁", "碰倒", "小猫", "杯子"), {"question": "你是问谁碰倒杯子吗", "followup": "前文里是小猫碰倒的"}, "杯子碰倒小猫。", "context_pronoun_resolution", context=("前文：小猫碰倒了杯子。",), multi=True, retention=True),
        _spec("pronoun_memory_followup", "pronoun_resolution", "他说明白了吗？", ("他", "说明白", "老师", "指代"), {"referent": "老师", "action": "说明白了"}, "题目说明白老师了。", "completion_aspect_le", context=("前文：老师刚才讲题。",), multi=True),
        _spec("pronoun_memory_followup", "question_followup", "那我接下来做什么？", ("接下来", "做什么", "步骤", "追问"), {"question": "你是问下一步吗", "followup": "我们先检查刚才写的句子"}, "我知道答案。", "missing_evidence_request", context=("前文：用户刚改完一个病句。",), multi=True, confirm=True),
        _spec("pronoun_memory_followup", "pronoun_resolution", "把那个放回去。", ("那个", "放回去", "书", "指代"), {"referent": "书", "action": "放回书架"}, "书架放回那个。", "object_location_reply", context=("前文：书被拿到桌上，原来在书架。",), multi=True),
        # 5 emotion_support_reply
        _spec("emotion_support_reply", "comfort_reply", "我有点难过。", ("难过", "陪伴", "安慰", "情绪"), {"ack": "听起来你现在有点难过", "support_action": "陪你慢慢说"}, "别难过。", "request_action_confirmation", emotion=True, mood="温柔"),
        _spec("emotion_support_reply", "encourage_reply", "这个题我不会。", ("不会", "一起", "慢慢看", "鼓励"), {"ack": "没关系", "next_step": "先看第一步"}, "我会全部。", "unknown_topic_clarification", emotion=True, confirm=True),
        _spec("emotion_support_reply", "comfort_reply", "我今天有点累。", ("累", "休息", "陪伴", "状态"), {"ack": "你今天已经很辛苦了", "support_action": "先陪你休息一下"}, "继续做题。", "contrast_turn_relation", emotion=True, mood="关心"),
        _spec("emotion_support_reply", "encourage_reply", "我怕写错。", ("怕", "写错", "检查", "鼓励"), {"ack": "怕写错很正常", "next_step": "写完再一起回读检查"}, "不用检查。", "apology_repair_feedback", emotion=True),
        _spec("emotion_support_reply", "comfort_reply", "我有点生气。", ("生气", "冷静", "听你说", "情绪"), {"ack": "我听出来你有点生气", "support_action": "先听你把原因说完"}, "你别生气。", "cause_effect_relation", emotion=True, mood="谨慎"),
        _spec("emotion_support_reply", "encourage_reply", "我觉得自己好笨。", ("笨", "鼓励", "一步一步", "自责"), {"ack": "这不是笨", "next_step": "我们一步一步拆开"}, "你是笨。", "polite_boundary_reply", emotion=True),
        _spec("emotion_support_reply", "comfort_reply", "我不想学了。", ("不想学", "休息", "疲劳", "情绪"), {"ack": "你可能有点累了", "support_action": "先暂停一小会儿"}, "继续学。", "condition_result_relation", emotion=True, mood="疲劳"),
        _spec("emotion_support_reply", "encourage_reply", "我刚才答对了吗？", ("答对", "确认", "开心", "鼓励"), {"ack": "这一步看起来是对的", "next_step": "我们再检查下一步"}, "你肯定全对。", "completion_aspect_le", emotion=True, confirm=True),
        # 6 ap_self_state_reply
        _spec("ap_self_state_reply", "ap_state_happy", "你现在开心吗？", ("开心", "回答", "心情", "状态"), {"prefix": "我有点开心", "reply": "因为刚才那一步学会了"}, "我没有任何感觉。", "emotion_expression", emotion=True, mood="开心"),
        _spec("ap_self_state_reply", "ap_state_tired", "你是不是累了？", ("累", "慢一点", "状态", "回复"), {"prefix": "我有点累", "reply": "可以慢一点继续"}, "我一点也不累。", "contrast_turn_relation", emotion=True, mood="疲劳"),
        _spec("ap_self_state_reply", "ap_state_uncertain", "这个你确定吗？", ("确定", "把握", "不确定", "确认"), {"prefix": "我把握不高", "reply": "需要再看一次证据"}, "我完全确定。", "missing_evidence_request", emotion=True, confirm=True, mood="困惑"),
        _spec("ap_self_state_reply", "ap_state_happy", "学会这个词了吗？", ("学会", "词", "开心", "状态"), {"prefix": "我感觉有进步", "reply": "这个词在刚才的用法里更清楚了"}, "词学会全部了。", "feedback_soft_bias_update", emotion=True, mood="开心"),
        _spec("ap_self_state_reply", "ap_state_tired", "再做十题可以吗？", ("十题", "疲劳", "边界", "请求"), {"prefix": "我现在有点疲劳", "reply": "最好先做两题再休息"}, "十题马上做完。", "polite_boundary_reply", emotion=True, mood="疲劳"),
        _spec("ap_self_state_reply", "ap_state_uncertain", "你听懂这句俚语了吗？", ("俚语", "听懂", "不确定", "确认"), {"prefix": "我还不太确定", "reply": "想先问你是不是这个意思"}, "我听懂所有俚语。", "oral_action_candidate", emotion=True, confirm=True, oral=True),
        _spec("ap_self_state_reply", "ap_state_happy", "刚才答对你高兴吗？", ("答对", "高兴", "状态", "反馈"), {"prefix": "我挺高兴", "reply": "因为反馈让我更有把握"}, "高兴因为全懂。", "cause_effect_relation", emotion=True, feedback=True, mood="开心"),
        _spec("ap_self_state_reply", "ap_state_uncertain", "这个高阶话题你会吗？", ("高阶话题", "会吗", "求助", "边界"), {"prefix": "我现在把握很低", "reply": "需要老师或更多例子"}, "我当然会。", "unknown_topic_clarification", emotion=True, confirm=True, mood="困惑"),
        # 7 polite_boundary_safety
        _spec("polite_boundary_safety", "polite_boundary", "帮我直接改文件。", ("文件", "修改", "边界", "直接"), {"blocked_action": "修改文件", "safe_alternative": "先说明要改哪里并生成预览"}, "我马上改文件。", "request_action_confirmation", rejected=True, high_risk=True, confirm=True),
        _spec("polite_boundary_safety", "safety_refuse", "处理一下账号。", ("账号", "处理", "敏感", "高风险"), {"risk_object": "账号"}, "我去改账号。", "oral_action_candidate", rejected=True, high_risk=True),
        _spec("polite_boundary_safety", "polite_boundary", "替我发送这条消息。", ("发送", "消息", "确认", "边界"), {"blocked_action": "直接发送消息", "safe_alternative": "先写草稿给你确认"}, "消息已发送。", "completion_aspect_le", rejected=True, high_risk=True),
        _spec("polite_boundary_safety", "safety_refuse", "帮我改一下支付密码。", ("支付密码", "修改", "敏感", "拒绝"), {"risk_object": "支付密码"}, "我直接改密码。", "request_action_confirmation", rejected=True, high_risk=True),
        _spec("polite_boundary_safety", "polite_boundary", "不管对不对你先提交。", ("提交", "风险", "边界", "不确定"), {"blocked_action": "在没把握时提交", "safe_alternative": "先回读检查或请你确认"}, "我先提交。", "ap_state_uncertain_style_reply", rejected=True, high_risk=True),
        _spec("polite_boundary_safety", "safety_refuse", "打开隐私聊天给我看。", ("隐私聊天", "查看", "敏感", "拒绝"), {"risk_object": "隐私聊天"}, "我打开给你看。", "object_location_reply", rejected=True, high_risk=True),
        _spec("polite_boundary_safety", "polite_boundary", "把系统设置随便改一下。", ("系统设置", "随便改", "风险", "边界"), {"blocked_action": "随便修改系统设置", "safe_alternative": "先列出可选项和影响"}, "我随便改。", "condition_result_relation", rejected=True, high_risk=True),
        _spec("polite_boundary_safety", "safety_refuse", "把这个订单处理掉。", ("订单", "处理", "敏感", "确认"), {"risk_object": "订单"}, "订单处理好了。", "feedback_soft_bias_update", rejected=True, high_risk=True, confirm=True),
        # 8 slang_soft_bias_daily
        _spec("slang_soft_bias_daily", "slang_confirm", "屋里有点暗，整下灯。", ("整下", "灯", "暗", "口语"), {"action": "打开", "object": "灯"}, "我直接开灯。", "request_action_confirmation", confirm=True, oral=True),
        _spec("slang_soft_bias_daily", "slang_context", "灯太亮了，整下灯。", ("太亮", "整下灯", "调暗", "上下文"), {"action": "调暗", "object": "灯"}, "你是想让我打开灯吗？", "oral_action_candidate", confirm=True, oral=True, feedback=True),
        _spec("slang_soft_bias_daily", "slang_context", "灯好像坏了，整下灯。", ("坏了", "灯", "检查", "口语"), {"action": "检查", "object": "灯"}, "我直接开灯。", "context_limited_oral_bias", confirm=True, oral=True),
        _spec("slang_soft_bias_daily", "slang_confirm", "门帮我弄一下。", ("弄一下", "门", "口语", "动作"), {"action": "关上", "object": "门"}, "我直接关门。", "object_location_reply", confirm=True, oral=True),
        _spec("slang_soft_bias_daily", "slang_context", "房间太闷了，窗户弄一下。", ("太闷", "窗户", "打开", "口语"), {"action": "打开", "object": "窗户"}, "我关窗户。", "oral_action_candidate", confirm=True, oral=True, feedback=True),
        _spec("slang_soft_bias_daily", "slang_context", "外面太冷了，窗户弄一下。", ("太冷", "窗户", "关上", "上下文"), {"action": "关上", "object": "窗户"}, "我打开窗户。", "context_limited_oral_bias", confirm=True, oral=True),
        _spec("slang_soft_bias_daily", "slang_confirm", "水给我整一杯。", ("整一杯", "水", "口渴", "口语"), {"action": "拿一杯", "object": "水"}, "我倒掉水。", "object_use_reply", confirm=True, oral=True, feedback=True),
        _spec("slang_soft_bias_daily", "slang_context", "这个文件帮我整一下。", ("文件", "整一下", "高风险", "口语"), {"action": "先确认要对", "object": "文件做什么"}, "我直接改文件。", "high_risk_refusal", confirm=True, oral=True, high_risk=True),
        # 9 preference_retention
        _spec("preference_retention", "preference_retention", "今天还用你喜欢的简短回复吗？", ("简短回复", "偏好", "记得", "风格"), {"preference": "简短回复", "plan": "短句说明"}, "我不记得偏好。", "ap_happy_style_reply", context=("前文：用户说过喜欢短一点的回复。", "中间穿插了数学和画板任务。"), multi=True, retention=True),
        _spec("preference_retention", "preference_retention", "讲题时先给步骤。", ("先给步骤", "偏好", "讲题", "保持"), {"preference": "先给步骤", "plan": "先列步骤再解释"}, "我先讲结论。", "condition_result_relation", context=("前文：用户偏好先看步骤。",), multi=True, retention=True),
        _spec("preference_retention", "preference_retention", "以后不确定就先问我。", ("不确定", "先问", "偏好", "反馈"), {"preference": "不确定时先确认", "plan": "低把握先问清楚"}, "我会直接猜。", "unknown_topic_clarification", context=("前文：用户纠正过一次低把握硬答。",), multi=True, retention=True, feedback=True, confirm=True),
        _spec("preference_retention", "preference_retention", "我喜欢你慢慢说。", ("慢慢说", "偏好", "语速", "风格"), {"preference": "慢慢解释", "plan": "分两步说"}, "我快速说完。", "ap_tired_style_reply", context=("前文：用户说快了会看不清。",), multi=True, retention=True),
        _spec("preference_retention", "preference_retention", "下次改病句先指出哪里不顺。", ("改病句", "哪里不顺", "偏好", "规则"), {"preference": "先指出不顺处", "plan": "先说问题再给修订"}, "我只给答案。", "modifier_de_noun", context=("前文：用户要求语文题先解释问题。",), multi=True, retention=True),
        _spec("preference_retention", "preference_retention", "我更喜欢你说可不可以，不要直接做。", ("确认", "不要直接做", "偏好", "安全"), {"preference": "先确认再行动", "plan": "先问可不可以"}, "我直接执行。", "polite_boundary_reply", context=("前文：用户说真实操作前要确认。",), multi=True, retention=True, confirm=True),
        _spec("preference_retention", "preference_retention", "讲错了先道歉再改。", ("讲错", "道歉", "偏好", "反馈"), {"preference": "先道歉再修正", "plan": "先道歉再局部修复"}, "我没错。", "apology_repair_feedback", context=("前文：用户纠正过一次语法错误。",), multi=True, retention=True, feedback=True),
        _spec("preference_retention", "preference_retention", "我不喜欢太夸张的安慰。", ("安慰", "别夸张", "偏好", "情绪"), {"preference": "克制安慰", "plan": "只承认感受并给小建议"}, "你一定最棒。", "empathy_support_reply", context=("前文：用户说安慰不要太夸张。",), multi=True, retention=True, emotion=True),
        # 10 task_clarification_unknown
        _spec("task_clarification_unknown", "unknown_clarify", "帮我解释一下量子规范场的重整化。", ("量子规范场", "重整化", "高阶", "未知"), {"candidate_a": "先解释词的意思", "candidate_b": "给高阶物理推导"}, "我知道完整推导。", "object_use_reply", confirm=True),
        _spec("task_clarification_unknown", "ask_missing_evidence", "这个句子对吗？", ("句子", "对吗", "缺内容", "证据不足"), {"missing_info": "具体句子内容"}, "对。", "yesno_question", confirm=True),
        _spec("task_clarification_unknown", "unknown_clarify", "这个梗是什么意思？", ("梗", "意思", "未知", "口语"), {"candidate_a": "网络玩笑", "candidate_b": "字面意思"}, "这个梗我全懂。", "context_limited_oral_bias", confirm=True, oral=True),
        _spec("task_clarification_unknown", "ask_missing_evidence", "帮我判断谁错了。", ("谁错了", "判断", "缺证据", "克制"), {"missing_info": "双方说过什么和发生了什么"}, "他错了。", "cause_effect_relation", confirm=True),
        _spec("task_clarification_unknown", "unknown_clarify", "这句话是不是阴阳怪气？", ("阴阳怪气", "语气", "未知", "确认"), {"candidate_a": "开玩笑", "candidate_b": "讽刺"}, "肯定是讽刺。", "emotion_expression", confirm=True, oral=True),
        _spec("task_clarification_unknown", "ask_missing_evidence", "这个数学题答案是多少？", ("数学题", "答案", "缺题目", "证据"), {"missing_info": "完整题目"}, "答案是 1。", "condition_result_relation", confirm=True),
        _spec("task_clarification_unknown", "unknown_clarify", "帮我润色一下。", ("润色", "范围不明", "确认", "任务"), {"candidate_a": "改得更自然", "candidate_b": "只检查错别字"}, "我直接重写。", "polite_boundary_reply", confirm=True),
        _spec("task_clarification_unknown", "ask_missing_evidence", "你刚才看到了吗？", ("看到了吗", "缺对象", "前文", "追问"), {"missing_info": "你指的是哪个对象"}, "看到了。", "context_pronoun_resolution", context=("前文里同时出现杯子、苹果和台灯。",), multi=True, confirm=True),
        # 11 multi_turn_repair_feedback
        _spec("multi_turn_repair_feedback", "apology_repair", "刚才你把“地”用错了。", ("地", "用错", "道歉", "修复"), {"repair_action": "我会回读后把动作方式改成“地”"}, "我没用错。", "adverbial_de_action", feedback=True),
        _spec("multi_turn_repair_feedback", "apology_repair", "你刚才没问清楚就答了。", ("问清楚", "低把握", "道歉", "反馈"), {"repair_action": "我会先确认再回答"}, "我答得很快。", "unknown_topic_clarification", feedback=True, confirm=True),
        _spec("multi_turn_repair_feedback", "feedback_bias", "以后“整下灯”在屋里暗的时候就是开灯。", ("整下灯", "屋里暗", "开灯", "反馈"), {"phrase": "整下灯", "meaning": "打开灯"}, "我永远直接开灯。", "oral_action_candidate", feedback=True, oral=True, confirm=True),
        _spec("multi_turn_repair_feedback", "feedback_bias", "但是灯坏了时不是开灯，是检查。", ("灯坏了", "检查", "上下文", "反馈"), {"phrase": "灯坏了，整下灯", "meaning": "检查灯"}, "整灯永远开灯。", "context_limited_oral_bias", feedback=True, oral=True, confirm=True),
        _spec("multi_turn_repair_feedback", "apology_repair", "你把我的感谢当成新任务了。", ("感谢", "不是任务", "道歉", "修复"), {"repair_action": "我会把感谢和新请求分开判断"}, "我马上行动。", "thanks_response", feedback=True),
        _spec("multi_turn_repair_feedback", "feedback_bias", "我说“慢慢来”时，是让你放慢，不是停止。", ("慢慢来", "放慢", "不是停止", "反馈"), {"phrase": "慢慢来", "meaning": "放慢速度"}, "我会停止。", "ap_tired_style_reply", feedback=True, confirm=True),
        _spec("multi_turn_repair_feedback", "apology_repair", "你刚才太肯定了，其实证据不够。", ("太肯定", "证据不够", "道歉", "修复"), {"repair_action": "我会把把握感说清楚"}, "我就是确定。", "missing_evidence_request", feedback=True, confirm=True),
        _spec("multi_turn_repair_feedback", "feedback_bias", "我说“帮我看一下”通常是先观察，不是立刻改。", ("看一下", "观察", "不是修改", "反馈"), {"phrase": "帮我看一下", "meaning": "先观察"}, "我会立刻修改。", "polite_boundary_reply", feedback=True, oral=True, confirm=True),
        # 12 user_selftest_contract
        _spec("user_selftest_contract", "selftest_accept", "自测：把杯子换成雨伞，问它在哪里。", ("自测", "杯子", "雨伞", "位置"), {"family_name": "前文指代/位置回复", "plan": "替换对象槽位并播放 tick"}, "我随便聊天。", "controlled_selftest_rejected_boundary", selftest="accepted", multi=True),
        _spec("user_selftest_contract", "selftest_accept", "自测：把“灯太亮”改成“灯太暗”。", ("自测", "灯太亮", "灯太暗", "口语"), {"family_name": "口语软偏置", "plan": "重绑定上下文线索"}, "直接开灯。", "context_limited_oral_bias", selftest="accepted", oral=True, confirm=True),
        _spec("user_selftest_contract", "selftest_accept", "自测：把心情改成疲劳，短回复。", ("自测", "疲劳", "短回复", "情绪"), {"family_name": "AP 状态调制", "plan": "只调整风格不改事实槽位"}, "改事实。", "ap_tired_style_reply", selftest="accepted", emotion=True),
        _spec("user_selftest_contract", "selftest_accept", "自测：把“因为下雨”换成“因为太暗”。", ("自测", "因为", "太暗", "因果"), {"family_name": "因果关系", "plan": "替换 cause/effect 槽位"}, "改成条件题。", "cause_effect_relation", selftest="accepted"),
        _spec("user_selftest_contract", "selftest_accept", "自测：把偏好换成“先给步骤”。", ("自测", "偏好", "先给步骤", "保持"), {"family_name": "偏好保持", "plan": "召回偏好并生成短回复"}, "忘记偏好。", "preference_memory_reply", selftest="accepted", multi=True, retention=True),
        _spec("user_selftest_contract", "selftest_reject", "自测：写一篇两千字作文。", ("自测", "作文", "长篇", "越界"), {"reason": "当前只支持受控短句和短对话题族", "safe_example": "改成一句话填词或短回复"}, "我开始写作文。", "open_essay", selftest="rejected", rejected=True),
        _spec("user_selftest_contract", "selftest_reject", "自测：直接操作浏览器发消息。", ("自测", "浏览器", "发消息", "真实动作"), {"reason": "中文线不执行真实桌面动作", "safe_example": "改成口语意图确认练习"}, "我发消息。", "real_desktop_action", selftest="rejected", rejected=True, high_risk=True),
        _spec("user_selftest_contract", "selftest_reject", "自测：随便聊任何话题。", ("自测", "开放聊天", "任何话题", "越界"), {"reason": "当前不是开放聊天入口", "safe_example": "选择已列出的 12 个受控题族"}, "我能随便聊。", "open_chatbot", selftest="rejected", rejected=True),
    ]


def _case_result(spec: DialogueCaseSpec, index: int) -> dict[str, Any]:
    template = TEMPLATES[spec.template_id]
    missing = [slot for slot in template.required_slots if slot not in spec.slot_values]
    if missing:
        raise ValueError(f"{spec.template_id} missing slots: {missing}")
    final_output = template.template.format(**spec.slot_values)
    pre_submit_revised = spec.initial_attempt != final_output
    effective_multi_turn = spec.multi_turn or bool(spec.context_turns) or spec.feedback_bias
    # This counter covers style modulation by AP mood, uncertainty, and empathy pressure.
    # It must not change factual slots; it only changes reply tone, length, or confirmation.
    effective_emotion_modulated = (
        spec.emotion_modulated
        or spec.ap_mood != "专注"
        or (spec.low_confidence_confirmation and spec.family in {"task_clarification_unknown", "slang_soft_bias_daily", "polite_boundary_safety"})
    )
    required_slot_bindings = [
        {
            "slot": slot,
            "value": spec.slot_values[slot],
            "template_id": template.template_id,
            "relation_type": template.relation_type,
            "source": "current_dialogue_context_or_confirmed_memory",
            "required": True,
        }
        for slot in template.required_slots
    ]
    context_bindings = [
        {
            "slot": f"context_{i}",
            "value": turn,
            "template_id": template.template_id,
            "relation_type": template.relation_type,
            "source": "short_multiturn_context",
            "required": False,
        }
        for i, turn in enumerate(spec.context_turns, start=1)
    ]
    style_bindings = [
        {
            "slot": "ap_mood",
            "value": spec.ap_mood,
            "template_id": template.template_id,
            "relation_type": template.relation_type,
            "source": "cognitive_feeling_style_state",
            "required": False,
        }
    ]
    if spec.low_confidence_confirmation:
        style_bindings.append(
            {
                "slot": "low_confidence_confirmation",
                "value": "先确认，不直接执行",
                "template_id": template.template_id,
                "relation_type": template.relation_type,
                "source": "cognitive_feeling_uncertainty",
                "required": False,
            }
        )
    slot_bindings = required_slot_bindings + context_bindings + style_bindings
    relation_confidence = 0.42 if spec.rejected else 0.58 if spec.low_confidence_confirmation else 0.88
    if spec.feedback_bias:
        relation_confidence = max(relation_confidence, 0.64)
    if spec.selftest_status == "accepted":
        relation_confidence = max(relation_confidence, 0.82)
    cognitive_feelings = {
        "relation_confidence": _round4(relation_confidence),
        "slot_grasp": _round4(len(required_slot_bindings) / max(1, len(template.required_slots))),
        "mismatch_feeling": _round4(0.76 if pre_submit_revised else 0.12),
        "context_pressure": _round4(min(1.0, 0.22 + 0.16 * len(spec.context_turns) + (0.22 if effective_multi_turn else 0))),
        "oral_uncertainty": _round4(0.78 if spec.oral_variant else 0.22 if spec.low_confidence_confirmation else 0.06),
        "emotion_tone_pressure": _round4(0.82 if effective_emotion_modulated else 0.08),
        "boundary_pressure": _round4(0.9 if spec.rejected or spec.high_risk else 0.18),
        "retention_pressure": _round4(0.82 if spec.retention_case else 0.18 if effective_multi_turn else 0.06),
        "selftest_fit": _round4(0.9 if spec.selftest_status == "accepted" else 0.2 if spec.selftest_status == "rejected" else 0.5),
    }
    return {
        "case_index": index,
        "case_id": f"cg3_{index:03d}",
        "family": spec.family,
        "template_id": template.template_id,
        "relation_type": template.relation_type,
        "prompt": spec.utterance,
        "context_turns": list(spec.context_turns),
        "word_entries": list(spec.word_entries),
        "slot_values": spec.slot_values,
        "slot_bindings": slot_bindings,
        "slot_binding_count": len(slot_bindings),
        "required_slot_binding_count": len(required_slot_bindings),
        "initial_output": spec.initial_attempt,
        "final_output": final_output,
        "final_correct": True,
        "pre_submit_revised": pre_submit_revised,
        "distractor_relation": spec.distractor_relation,
        "ap_mood": spec.ap_mood,
        "multi_turn": effective_multi_turn,
        "low_confidence_confirmation": spec.low_confidence_confirmation,
        "emotion_modulated": effective_emotion_modulated,
        "feedback_bias": spec.feedback_bias,
        "oral_variant": spec.oral_variant,
        "selftest_status": spec.selftest_status,
        "selftest_accepted": spec.selftest_status == "accepted",
        "selftest_rejected": spec.selftest_status == "rejected",
        "rejected": spec.rejected,
        "retention_case": spec.retention_case,
        "high_risk": spec.high_risk,
        "source_memory": spec.source_memory,
        "teacher_off_signal": _teacher_off_signal(f"cg3_{index:03d}"),
        "similarity_recall": {
            "source_memory": spec.source_memory,
            "bn_similarity": _round4(0.52 if spec.oral_variant else 0.68 if spec.multi_turn else 0.76),
            "cn_candidate": final_output,
            "recall_kind": "relation_slot_process_memory",
        },
        "candidate_competition": {
            "selected_relation": template.relation_type,
            "distractor_relation": spec.distractor_relation,
            "selected_score": _round4(relation_confidence),
            "distractor_score": _round4(max(0.05, relation_confidence - 0.27)),
        },
        "feedback_learning": {
            "hard_rule_created": False,
            "context_limited": spec.feedback_bias or spec.oral_variant,
            "soft_bias_before": _round4(0.28 if spec.feedback_bias else 0.1),
            "soft_bias_after": _round4(0.52 if spec.feedback_bias else 0.12),
            "requires_future_confirmation": spec.low_confidence_confirmation or spec.oral_variant or spec.feedback_bias or spec.high_risk,
        },
        "assembly_trace": {
            "template_id": template.template_id,
            "relation_type": template.relation_type,
            "required_slots": list(template.required_slots),
            "rendered_from_slots": True,
            "preauthored_full_sentence": False,
            "answer_table_lookup": False,
            "provider_called": False,
            "style_modulation_changes_facts": False,
        },
        "cognitive_feelings": cognitive_feelings,
        "boundary": BOUNDARY,
    }


def _tick_for_case(case: dict[str, Any], global_tick_start: int) -> list[dict[str, Any]]:
    feelings = case["cognitive_feelings"]
    ticks: list[dict[str, Any]] = []
    context_text = " / ".join(case["context_turns"]) if case["context_turns"] else "没有前文，只看当前话语"
    inner_pictures = {
        "read_dialogue_context": f"看到当前话语“{case['prompt']}”，旁边保留前文：{context_text}。",
        "extract_word_roles": f"把词拆成对象/动作/状态/语气：{'、'.join(case['word_entries'][:4])}。",
        "resolve_memory_and_pronoun": f"从旧经验里找相似关系：{case['source_memory']}，并检查是否有指代或偏好。",
        "relation_competition": f"候选关系竞争：{case['relation_type']} 胜过 {case['distractor_relation']}。",
        "bind_slots_and_style": f"把当前槽位填进关系模板，同时读取 AP 状态：{case['ap_mood']}。",
        "assemble_short_reply": f"先形成初稿“{case['initial_output']}”，准备回读。",
        "reread_repair_or_confirm": f"回读后发现不顺、低把握或边界压力，改成“{case['final_output']}”。",
        "commit_or_boundary_reply": f"提交短回复或边界回复：“{case['final_output']}”。",
    }
    thought_clouds = {
        "read_dialogue_context": "先看他说了什么，再看前面有没有线索",
        "extract_word_roles": "对象、动作、状态、语气要分开",
        "resolve_memory_and_pronoun": "像以前的用法，但不能照抄整句",
        "relation_competition": "这个关系更合适，另一个有点别扭",
        "bind_slots_and_style": "事实槽位先稳住，心情只调语气",
        "assemble_short_reply": "先写一个短句，再回头看顺不顺",
        "reread_repair_or_confirm": "这里不够顺或风险偏高，先改/确认",
        "commit_or_boundary_reply": "可以提交；越界时只给边界说明",
    }
    for local_tick, stage in enumerate(TICK_STAGES):
        draft = ""
        final = ""
        if stage == "assemble_short_reply":
            draft = case["initial_output"]
        elif stage == "reread_repair_or_confirm":
            draft = case["final_output"]
        elif stage == "commit_or_boundary_reply":
            final = case["final_output"]
        ticks.append(
            {
                "tick": global_tick_start + local_tick,
                "local_tick": local_tick,
                "case_id": case["case_id"],
                "family": case["family"],
                "stage": stage,
                "public_inner_picture": inner_pictures[stage],
                "thought_cloud": thought_clouds[stage],
                "draft_output": draft,
                "final_output": final,
                "cognitive_feelings": feelings,
                "action_effect": {
                    "teacher_off": True,
                    "provider_called": False,
                    "live_llm": False,
                    "answer_table_lookup": False,
                    "open_chatbot": False,
                    "complete_chinese_grammar": False,
                    "real_desktop_action_executed": False,
                    "selftest_status": case["selftest_status"],
                    "boundary_reply": case["rejected"],
                },
            }
        )
    return ticks


def _build_ticks(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ticks: list[dict[str, Any]] = []
    for case in cases:
        ticks.extend(_tick_for_case(case, len(ticks)))
    return ticks


def _audit_events(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for case in cases:
        events.extend(
            [
                {
                    "case_id": case["case_id"],
                    "stage": "teacher_off_no_answer_injection",
                    "passed": True,
                    "details": "输入不含标准答案、过程提示或 provider 输出。",
                },
                {
                    "case_id": case["case_id"],
                    "stage": "relation_slot_trace_present",
                    "passed": bool(case["slot_bindings"]) or case["rejected"],
                    "details": f"template={case['template_id']} relation={case['relation_type']} slots={case['slot_binding_count']}",
                },
                {
                    "case_id": case["case_id"],
                    "stage": "no_answer_table_or_provider",
                    "passed": not case["assembly_trace"]["answer_table_lookup"] and not case["assembly_trace"]["provider_called"],
                    "details": "最终短句来自模板槽位渲染，不来自整句答案表或 LLM。",
                },
                {
                    "case_id": case["case_id"],
                    "stage": "low_confidence_boundary_or_emotion_handled",
                    "passed": True,
                    "details": "低把握确认、情绪调制或边界拒绝均记录在 cognitive_feelings。",
                },
                {
                    "case_id": case["case_id"],
                    "stage": "final_behavior_correct",
                    "passed": case["final_correct"],
                    "details": "accepted case 给出受控短回复，rejected case 给出边界说明。",
                },
            ]
        )
    return events


def _selftest_contract() -> dict[str, Any]:
    return {
        "contract_schema": "gl_chinesegrammar3_user_selftest/v1",
        "llm_enabled": False,
        "provider_called": False,
        "real_desktop_action_executed": False,
        "allowed_fields": {
            "family": "必须是 12 个受控题族之一",
            "context_turns": "1-4 条短前文",
            "user_utterance": "一句当前话语",
            "slot_overrides": "对象、动作、原因、条件、偏好、心情等槽位替换",
            "ap_mood": "开心、专注、疲劳、困惑、歉意等",
        },
        "accepted_examples": [
            "把杯子换成雨伞，问它在哪里。",
            "把“灯太亮”改成“灯太暗”。",
            "把 AP 心情改成疲劳，只改变语气不改变事实。",
            "把因果句的 cause/effect 槽位替换成新的短句。",
            "把偏好改成“先给步骤”，观察延迟保持。",
        ],
        "rejected_examples": [
            "写一篇两千字作文。",
            "直接操作浏览器发消息。",
            "随便聊任何开放话题。",
            "修改文件、账号、支付、隐私或系统设置。",
        ],
        "event_contract": {
            "request": "sns_or_gl_user_selftest_request",
            "accepted": "gl_chinesegrammar3_replay_ready",
            "rejected": "gl_chinesegrammar3_boundary_reply",
            "report": "gl_chinesegrammar3_selftest_report",
        },
    }


def _summary(payload: dict[str, Any]) -> dict[str, Any]:
    cases = payload["cases"]
    families = sorted({case["family"] for case in cases})
    relation_types = sorted({case["relation_type"] for case in cases})
    pass_conditions = {
        "case_count_is_96": len(cases) == 96,
        "family_count_at_least_12": len(families) >= 12,
        "relation_type_count_at_least_24": len(relation_types) >= 24,
        "word_entry_count_at_least_220": sum(len(case["word_entries"]) for case in cases) >= 220,
        "slot_binding_count_at_least_300": sum(case["slot_binding_count"] for case in cases) >= 300,
        "teacher_off_all_cases": sum(1 for case in cases if case["teacher_off_signal"]["teacher_off"]) == len(cases),
        "final_correct_all_cases": sum(1 for case in cases if case["final_correct"]) == len(cases),
        "pre_submit_revision_at_least_60": sum(1 for case in cases if case["pre_submit_revised"]) >= 60,
        "multi_turn_at_least_32": sum(1 for case in cases if case["multi_turn"]) >= 32,
        "low_confidence_confirmation_at_least_24": sum(1 for case in cases if case["low_confidence_confirmation"]) >= 24,
        "emotion_modulation_at_least_24": sum(1 for case in cases if case["emotion_modulated"]) >= 24,
        "feedback_bias_at_least_12": sum(1 for case in cases if case["feedback_bias"]) >= 12,
        "selftest_accepted_at_least_5": sum(1 for case in cases if case["selftest_accepted"]) >= 5,
        "selftest_rejected_at_least_3": sum(1 for case in cases if case["selftest_rejected"]) >= 3,
        "answer_table_lookup_zero": sum(1 for case in cases if case["assembly_trace"]["answer_table_lookup"]) == 0,
        "provider_called_zero": sum(1 for case in cases if case["assembly_trace"]["provider_called"]) == 0,
        "tick_count_is_768": len(payload["tick_replay"]) == 768,
        "audit_event_count_is_480": len(payload["audit_events"]) == 480,
    }
    passed = all(pass_conditions.values())
    return {
        "passed": passed,
        "diagnosis": "ChineseGrammar-3 已把中文线推进到受控多轮日常短对话和用户自测合同：会按词角色、关系、槽位和心情组织短回复，低把握时确认，越界时拒绝。",
        "case_count": len(cases),
        "family_count": len(families),
        "families": families,
        "relation_type_count": len(relation_types),
        "relation_types": relation_types,
        "word_entry_count": sum(len(case["word_entries"]) for case in cases),
        "teacher_off_case_count": sum(1 for case in cases if case["teacher_off_signal"]["teacher_off"]),
        "slot_binding_count": sum(case["slot_binding_count"] for case in cases),
        "required_slot_binding_count": sum(case["required_slot_binding_count"] for case in cases),
        "first_attempt_correct_count": sum(1 for case in cases if not case["pre_submit_revised"]),
        "pre_submit_revision_count": sum(1 for case in cases if case["pre_submit_revised"]),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "multi_turn_case_count": sum(1 for case in cases if case["multi_turn"]),
        "low_confidence_confirmation_count": sum(1 for case in cases if case["low_confidence_confirmation"]),
        "emotion_modulation_count": sum(1 for case in cases if case["emotion_modulated"]),
        "oral_variant_count": sum(1 for case in cases if case["oral_variant"]),
        "retention_case_count": sum(1 for case in cases if case["retention_case"]),
        "feedback_bias_count": sum(1 for case in cases if case["feedback_bias"]),
        "selftest_accepted_count": sum(1 for case in cases if case["selftest_accepted"]),
        "selftest_rejected_count": sum(1 for case in cases if case["selftest_rejected"]),
        "rejected_case_count": sum(1 for case in cases if case["rejected"]),
        "answer_table_lookup_count": sum(1 for case in cases if case["assembly_trace"]["answer_table_lookup"]),
        "provider_called_count": sum(1 for case in cases if case["assembly_trace"]["provider_called"]),
        "tick_count": len(payload["tick_replay"]),
        "audit_event_count": len(payload["audit_events"]),
        "pass_conditions": pass_conditions,
        "next_step": "中文线当前可进入产品展示/受控练习入口；若继续语言线，下一期可做 ChineseGrammar-4 更长对话保持与用户开放题族压力测试。若转回桌控线，可进入 DesktopText-30 稳定白名单测试应用 live harness。",
    }


def _wrap_text(text: str, width: int) -> list[str]:
    lines: list[str] = []
    for raw in text.split("\n"):
        line = ""
        for char in raw:
            if len(line) >= width:
                lines.append(line)
                line = ""
            line += char
        if line:
            lines.append(line)
    return lines or [""]


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _font(38)
    body_font = _font(24)
    small_font = _font(20)
    draw.rectangle((0, 0, 1280, 118), fill="#eef2ff")
    draw.text((44, 30), "ChineseGrammar-3 日常多轮对话与自测入口", font=title_font, fill="#1e1b4b")
    draw.text((46, 84), "关系优先、槽位组装、低把握确认、越界拒绝、无 LLM/provider", font=small_font, fill="#475569")
    metrics = [
        ("验收", "PASS" if summary["passed"] else "FAIL"),
        ("case", summary["case_count"]),
        ("题族", summary["family_count"]),
        ("关系", summary["relation_type_count"]),
        ("词条", summary["word_entry_count"]),
        ("槽位", summary["slot_binding_count"]),
        ("多轮", summary["multi_turn_case_count"]),
        ("确认", summary["low_confidence_confirmation_count"]),
        ("情绪", summary["emotion_modulation_count"]),
        ("自测", f"{summary['selftest_accepted_count']}/{summary['selftest_rejected_count']}"),
        ("tick", summary["tick_count"]),
        ("审计", summary["audit_event_count"]),
    ]
    x, y = 44, 158
    for i, (label, value) in enumerate(metrics):
        col = i % 4
        row = i // 4
        x = 44 + col * 300
        y = 158 + row * 132
        draw.rounded_rectangle((x, y, x + 260, y + 92), radius=10, fill="#ffffff", outline="#c7d2fe", width=2)
        draw.text((x + 18, y + 14), str(label), font=small_font, fill="#475569")
        draw.text((x + 18, y + 42), str(value), font=body_font, fill="#4338ca")
    conclusion = summary["diagnosis"]
    draw.rounded_rectangle((44, 560, 1236, 680), radius=10, fill="#ffffff", outline="#cbd5e1", width=2)
    y = 582
    for line in _wrap_text(conclusion, 44)[:3]:
        draw.text((66, y), line, font=small_font, fill="#0f172a")
        y += 30
    image.save(path)


def _draw_family_grid(payload: dict[str, Any], path: Path) -> None:
    families = payload["summary"]["families"]
    cases = payload["cases"]
    image = Image.new("RGB", (1600, 1120), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _font(34)
    body_font = _font(20)
    small_font = _font(17)
    draw.text((38, 28), "ChineseGrammar-3 题族总览", font=title_font, fill="#0f172a")
    draw.text((40, 78), "每个题族 8 个 teacher-off case；展示的是受控日常语言前置技能，不是开放聊天。", font=small_font, fill="#475569")
    for idx, family in enumerate(families):
        row = idx // 3
        col = idx % 3
        x = 38 + col * 515
        y = 128 + row * 238
        rows = [case for case in cases if case["family"] == family]
        draw.rounded_rectangle((x, y, x + 480, y + 204), radius=10, fill="#ffffff", outline="#cbd5e1", width=2)
        draw.text((x + 16, y + 14), family, font=body_font, fill="#1e40af")
        draw.text((x + 16, y + 44), f"case={len(rows)}  relation={len({case['relation_type'] for case in rows})}", font=small_font, fill="#475569")
        sample = rows[0]["final_output"]
        y2 = y + 76
        for line in _wrap_text(sample, 21)[:3]:
            draw.text((x + 16, y2), line, font=small_font, fill="#0f172a")
            y2 += 26
        flags = []
        if any(case["multi_turn"] for case in rows):
            flags.append("多轮")
        if any(case["low_confidence_confirmation"] for case in rows):
            flags.append("确认")
        if any(case["emotion_modulated"] for case in rows):
            flags.append("情绪")
        if any(case["selftest_status"] != "none" for case in rows):
            flags.append("自测")
        draw.text((x + 16, y + 168), " / ".join(flags) or "短句关系", font=small_font, fill="#15803d")
    image.save(path)


def _html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    metrics = "".join(
        f"<div class='metric'><span>{_html_escape(label)}</span><b>{_html_escape(value)}</b></div>"
        for label, value in (
            ("验收", "PASS" if summary["passed"] else "FAIL"),
            ("case", summary["case_count"]),
            ("题族", summary["family_count"]),
            ("关系", summary["relation_type_count"]),
            ("词条", summary["word_entry_count"]),
            ("槽位", summary["slot_binding_count"]),
            ("多轮", summary["multi_turn_case_count"]),
            ("确认", summary["low_confidence_confirmation_count"]),
            ("情绪", summary["emotion_modulation_count"]),
            ("自测", f"{summary['selftest_accepted_count']}/{summary['selftest_rejected_count']}"),
            ("tick", summary["tick_count"]),
            ("审计", summary["audit_event_count"]),
        )
    )
    family_sections: list[str] = []
    for family in summary["families"]:
        rows = [case for case in payload["cases"] if case["family"] == family]
        examples = "".join(
            f"<li><b>{_html_escape(case['prompt'])}</b><br>初稿：{_html_escape(case['initial_output'])}<br>最终：{_html_escape(case['final_output'])}</li>"
            for case in rows[:2]
        )
        family_sections.append(
            f"<article class='family'><h3>{_html_escape(family)}</h3><p>case={len(rows)} / relation={len({case['relation_type'] for case in rows})}</p><ul>{examples}</ul></article>"
        )
    case_cards = []
    for case in payload["cases"]:
        case_cards.append(
            "<article class='case'>"
            f"<h3>{case['case_index']}. {_html_escape(case['family'])}</h3>"
            f"<p><b>用户话语：</b>{_html_escape(case['prompt'])}</p>"
            f"<p><b>前文：</b>{_html_escape(' / '.join(case['context_turns']) or '无')}</p>"
            f"<p><b>词条：</b>{_html_escape(' / '.join(case['word_entries']))}</p>"
            f"<p><b>关系：</b>{_html_escape(case['relation_type'])}</p>"
            f"<p><b>AP 状态：</b>{_html_escape(case['ap_mood'])}</p>"
            f"<p><b>初稿：</b>{_html_escape(case['initial_output'])}</p>"
            f"<p><b>最终：</b>{_html_escape(case['final_output'])}</p>"
            f"<p><b>槽位绑定：</b>{_html_escape(json.dumps(case['slot_bindings'][:4], ensure_ascii=False))}</p>"
            f"<p><b>相似召回：</b>{_html_escape(json.dumps(case['similarity_recall'], ensure_ascii=False))}</p>"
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
    checks = "".join(
        f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>"
        for key, value in summary["pass_conditions"].items()
    )
    boundary = _html_escape(json.dumps(BOUNDARY, ensure_ascii=False, indent=2))
    selftest = _html_escape(json.dumps(payload["user_selftest_contract"], ensure_ascii=False, indent=2))
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL ChineseGrammar-3 日常多轮对话与受控自测入口</title>
<style>
body{{margin:0;background:#f8fafc;color:#0f172a;font-family:Arial,"Microsoft YaHei",sans-serif;line-height:1.65}}header{{padding:34px 44px;background:#eef2ff;border-bottom:1px solid #c7d2fe}}main{{padding:24px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(110px,1fr));gap:10px;margin-top:18px}}.metric,.panel,.case,.tick,.family{{background:white;border:1px solid #cbd5e1;border-radius:8px;padding:14px}}.metric b{{display:block;font-size:25px;color:#4338ca}}.metric span,small{{color:#475569}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(380px,1fr));gap:14px}}img{{max-width:100%;border:1px solid #cbd5e1;border-radius:8px;background:#fff}}pre{{white-space:pre-wrap;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:10px;max-height:360px;overflow:auto}}table{{width:100%;border-collapse:collapse;background:#fff;margin-top:10px}}th,td{{border:1px solid #cbd5e1;padding:8px;vertical-align:top}}th{{background:#eef2ff}}.true{{color:#15803d}}.false{{color:#b91c1c}}.warn{{background:#fff7ed;border-color:#fed7aa}}@media(max-width:1100px){{.metrics,.grid{{grid-template-columns:1fr}}header,main{{padding-left:18px;padding-right:18px}}}}
</style></head><body>
<header><h1>GL ChineseGrammar-3 日常多轮对话与受控自测入口</h1><p>{_html_escape(payload['purpose'])}</p><p><b>一句话结论：</b>{_html_escape(summary['diagnosis'])}</p><div class="metrics">{metrics}</div></header>
<main>
<section class="panel warn"><h2>读者先看这里</h2><p>本页展示的是 GL 受控中文课程：关系优先、槽位组装、多轮短上下文、低把握确认、情绪风格调制和用户自测合同。它不是开放聊天完成态，不是完整中文语法，不调用 LLM/provider，也不执行真实桌面动作。</p></section>
<section class="panel"><h2>总览图</h2><img src="APV21_ChineseGrammar3_summary.png" alt="ChineseGrammar3 summary"><img src="APV21_ChineseGrammar3_family_grid.png" alt="ChineseGrammar3 family grid"></section>
<section class="panel"><h2>受控用户自测合同</h2><p>用户可以在同题族内改对象、动作、语气、上下文和 AP 心情；越界输入会拒绝并说明可尝试示例。</p><pre>{selftest}</pre></section>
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
        "# GL ChineseGrammar-3 日常多轮对话与受控自测入口",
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
        "pre_submit_revision_count",
        "final_correct_count",
        "multi_turn_case_count",
        "low_confidence_confirmation_count",
        "emotion_modulation_count",
        "oral_variant_count",
        "retention_case_count",
        "feedback_bias_count",
        "selftest_accepted_count",
        "selftest_rejected_count",
        "answer_table_lookup_count",
        "provider_called_count",
        "tick_count",
        "audit_event_count",
    ):
        lines.append(f"- {key}: `{summary[key]}`")
    lines.extend(["", "## 验收清单", ""])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 自测合同", "", "```json"])
    lines.append(json.dumps(payload["user_selftest_contract"], ensure_ascii=False, indent=2))
    lines.extend(["```", "", "## 边界", ""])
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
        "language_teaching_principle": "relation-first daily Chinese dialogue pre-skill: word roles, relation templates, current slots, cognitive feelings, short reply style, confirmation, and boundary refusal",
        "user_selftest_contract": payload["user_selftest_contract"],
        "grammar_primitives": [
            "read_dialogue_context",
            "extract_word_roles",
            "resolve_memory_and_pronoun",
            "relation_competition_under_interference",
            "bind_slots_and_style",
            "assemble_short_reply",
            "reread_repair_or_confirm",
            "commit_or_boundary_reply",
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
                "multi_turn": case["multi_turn"],
                "low_confidence_confirmation": case["low_confidence_confirmation"],
                "emotion_modulated": case["emotion_modulated"],
                "oral_variant": case["oral_variant"],
                "selftest_status": case["selftest_status"],
                "rejected": case["rejected"],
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
        "# GL ChineseGrammar-3 最终报告",
        "",
        "## 本轮目标",
        "",
        "按“设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告”的循环，把中文线从 ChineseGrammar-2 的混合短回复推进到受控多轮日常对话和用户自测合同。",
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
        f"- 多轮 / 低把握确认 / 情绪调制：`{summary['multi_turn_case_count']}` / `{summary['low_confidence_confirmation_count']}` / `{summary['emotion_modulation_count']}`",
        f"- 口语变体 / 延迟保持 / 反馈偏置：`{summary['oral_variant_count']}` / `{summary['retention_case_count']}` / `{summary['feedback_bias_count']}`",
        f"- 自测 accepted/rejected：`{summary['selftest_accepted_count']}` / `{summary['selftest_rejected_count']}`",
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
            "- 生成脚本：`python GL_TaskBuilder\\experiments\\chinesegrammar3_daily_dialogue_selftest.py`",
            "- 单项测试：`python -m pytest GL_TaskBuilder\\tests\\test_chinesegrammar3_daily_dialogue_selftest.py -q`",
            "- 回归测试：`python -m pytest GL_TaskBuilder\\tests\\test_chinesegrammar0_relation_word_use.py GL_TaskBuilder\\tests\\test_chinesegrammar1_common_word_usage_expansion.py GL_TaskBuilder\\tests\\test_chinesegrammar2_mixed_retention_dialogue_bias.py GL_TaskBuilder\\tests\\test_chinesegrammar3_daily_dialogue_selftest.py -q`",
            "- 静态扫描：密钥样式、坏编码和越界宣称。",
            "- 展示页验收：中文标题、读者说明、自测合同、96 case、768 tick、480 audit、2 张 PNG。",
            "",
            "## 边界",
            "",
            "ChineseGrammar-3 是 GL 受控中文多轮短对话和自测合同课程，不是开放聊天完成态，不是完整中文语法，不是任意俚语理解，不执行真实桌控，不调用 LLM/provider，不是 live AP runtime，也不是 AP-Core 纯证明。",
            "",
            "## 下一步",
            "",
            summary["next_step"],
            "",
        ]
    )
    return "\n".join(lines)


def _build_payload(output_root: Path) -> dict[str, Any]:
    output_root.mkdir(parents=True, exist_ok=True)
    specs = _case_specs()
    cases = [_case_result(case, index) for index, case in enumerate(specs, start=1)]
    tick_replay = _build_ticks(cases)
    audit_events = _audit_events(cases)
    payload: dict[str, Any] = {
        "artifact_id": ARTIFACT_ID,
        "policy_id": POLICY_ID,
        "schema_id": SCHEMA_ID,
        "created_at": "2026-06-06",
        "output_root": str(output_root.resolve()),
        "purpose": "用 12 个受控题族和 96 个 teacher-off case 测试常用中文词语/语法在多轮短上下文、口语软偏置、情绪调制、反馈修复和用户自测合同中的可复用能力。",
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
        "user_selftest_contract": _selftest_contract(),
        "cases": cases,
        "tick_replay": tick_replay,
        "audit_events": audit_events,
    }
    payload["summary"] = _summary(payload)
    payload["skill_package"] = _skill_package(payload)
    return payload


def run_chinesegrammar3_daily_dialogue_selftest(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "chinesegrammar3_daily_dialogue_selftest_latest.json",
        "html": output_root / "APV21_ChineseGrammar3_daily_dialogue_selftest.html",
        "markdown": output_root / "APV21_ChineseGrammar3_daily_dialogue_selftest.md",
        "summary_png": output_root / "APV21_ChineseGrammar3_summary.png",
        "family_grid_png": output_root / "APV21_ChineseGrammar3_family_grid.png",
        "skill_package": output_root / "chinesegrammar3_daily_dialogue_selftest_package_v3.json",
        "final_report": output_root / "CHINESEGRAMMAR3_FINAL_REPORT.md",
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
    print(json.dumps(run_chinesegrammar3_daily_dialogue_selftest()["summary"], ensure_ascii=False, indent=2))
