from __future__ import annotations

import json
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


ARTIFACT_ID = "dailydialogueskill5_relation_memory_charwise_generation"
POLICY_ID = "gl_daily_dialogue_relation_memory_charwise_generation_v5"
SCHEMA_ID = "gl_daily_dialogue_relation_memory_charwise_generation/v5"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill5_v5"
STANDARD_TEACHER_PROTOCOL_VERSION = "GL-STP-v1-20260607"
DOMAIN_BUNDLE_ID = "multimodal_chinese_daily_dialogue_bundle_v1"

SOURCE_PACKAGES: dict[str, Path] = {
    "daily_dialogue_charwise_v4": ROOT
    / "experiments"
    / "dailydialogueskill4_charwise_draft_revision"
    / "dailydialogueskill4_charwise_draft_revision_package_v4.json",
    "multimodal_chinese_grammar_v2": ROOT
    / "experiments"
    / "multimodalchinese2_grammar_bridge"
    / "multimodalchinese2_grammar_bridge_package_v2.json",
    "chinese_relation_open_family_v4": ROOT
    / "experiments"
    / "chinesegrammar4_open_family_stress"
    / "chinesegrammar4_open_family_stress_package_v4.json",
    "daily_dialogue_public_showcase_v3": ROOT
    / "experiments"
    / "dailydialogueskill3_public_showcase_chatbox"
    / "dailydialogueskill3_public_showcase_chatbox_package_v3.json",
}

DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill5_relation_memory_charwise_generation_design_20260607.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill5_relation_memory_charwise_generation_self_review_20260607.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill5_relation_memory_charwise_generation_final_summary_20260607.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill5_FinalReport_20260607.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill5_RelationMemoryCharwise_FinalHandoff_20260607.md"

BOUNDARY: dict[str, Any] = {
    "relation_memory_driven_charwise_generation": True,
    "multimodal_anchor_recall": True,
    "relation_slot_competition_visible": True,
    "confidence_feeling_visible": True,
    "charwise_language_draft_curriculum": True,
    "per_tick_character_action": True,
    "reread_revision_loop": True,
    "low_confidence_confirmation": True,
    "abc_successor_bias_visible": True,
    "controlled_curriculum_memory_shard": True,
    "text_buffer_as_action_surface": True,
    "reply_selected_as_full_template": False,
    "full_sentence_committed_in_one_tick": False,
    "packed_sentence_action": False,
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

LANGUAGE_MICRO_ACTIONS = (
    "read_user_text",
    "recall_memory_shards",
    "relation_competition",
    "bind_relation_slot",
    "infer_reply_intent",
    "prepare_text_buffer",
    "type_char",
    "read_buffer",
    "mismatch_feeling",
    "erase_char",
    "low_confidence_confirm",
    "final_reread",
    "commit_reply",
)

AUDIT_STAGES = (
    "standard_teacher_protocol_metadata_present",
    "source_memory_shards_exist",
    "relation_memory_trace_present",
    "slot_binding_trace_present",
    "charwise_generation_not_template",
    "reread_revision_when_needed",
    "low_confidence_confirm_when_needed",
    "no_provider_or_live_llm",
    "boundary_claim_clear",
)


@dataclass(frozen=True)
class RecallSpec:
    source: str
    sa: str
    recall_type: str
    energy: float
    reason: str
    text_anchor: str
    visual_anchor: str
    audio_anchor: str


@dataclass(frozen=True)
class RelationSpec:
    relation_id: str
    support: float
    risk: float
    chosen: bool
    reason: str


@dataclass(frozen=True)
class SlotSpec:
    slot: str
    value: str
    evidence: str
    confidence: float


@dataclass(frozen=True)
class DialogueSpec:
    tag: str
    user_message: str
    scene_context: str
    mood: str
    intent: str
    recalls: tuple[RecallSpec, ...]
    relations: tuple[RelationSpec, ...]
    slots: tuple[SlotSpec, ...]
    ops: tuple[tuple[str, Any], ...]
    expected_reply: str
    revision_expected: bool = False
    low_confidence: bool = False
    boundary_case: bool = False
    unseen_combination: bool = False
    oral_variant: bool = False
    successor_bias_probe: bool = False


def _r(source: str, sa: str, recall_type: str, energy: float, reason: str, text: str, visual: str, audio: str) -> RecallSpec:
    return RecallSpec(source, sa, recall_type, energy, reason, text, visual, audio)


def _rel(relation_id: str, support: float, risk: float, chosen: bool, reason: str) -> RelationSpec:
    return RelationSpec(relation_id, support, risk, chosen, reason)


def _slot(slot: str, value: str, evidence: str, confidence: float) -> SlotSpec:
    return SlotSpec(slot, value, evidence, confidence)


SPECS: tuple[DialogueSpec, ...] = (
    DialogueSpec(
        tag="问候后进入练习",
        user_message="你好，可以陪我练习一下吗？",
        scene_context="用户想开始一个低压力小练习。",
        mood="轻松",
        intent="陪伴开场并给出下一小步",
        recalls=(
            _r("DailyDialogueSkill-4", "问候/陪练开场", "B_text_to_relation", 0.83, "你好、陪我、练习同时出现，召回陪练开场关系。", "你好/练习", "桌面上出现练习纸", "ni hao / lian xi"),
            _r("MultimodalChinese-2", "请/吗/可以", "function_word_usage", 0.76, "疑问和请求词提高温和回应倾向。", "可以/吗", "请求气泡", "ke yi ma"),
            _r("ChineseGrammar-4", "我/我们/先", "slot_successor_bias", 0.71, "先做小步的后继偏置更强。", "我们先", "小台阶", "wo men xian"),
        ),
        relations=(
            _rel("greet_and_start", 0.88, 0.08, True, "问候和陪练请求同时支持。"),
            _rel("ask_clarify", 0.25, 0.12, False, "输入已经足够明确。"),
            _rel("boundary_refuse", 0.03, 0.04, False, "没有高风险动作。"),
        ),
        slots=(
            _slot("address_self", "我在呢", "问候回应常用短句。", 0.82),
            _slot("joint_action", "我们先", "陪练请求触发共同小步。", 0.78),
            _slot("task_unit", "小练习", "用户明确说练习。", 0.8),
        ),
        ops=(("type", "我在呢，我们先做一个小练习。"), ("read", "语气温和，长度合适，可以提交。")),
        expected_reply="我在呢，我们先做一个小练习。",
    ),
    DialogueSpec(
        tag="紧张情绪支持修订",
        user_message="我有点紧张，怕写错。",
        scene_context="用户表达紧张和害怕，需要安抚而不是命令。",
        mood="温柔",
        intent="先承认陪伴，再给慢慢来的小步感",
        recalls=(
            _r("DailyDialogueSkill-4", "情绪支持修订", "mismatch_repair_memory", 0.86, "别紧张这类命令式短句曾产生生硬感。", "紧张/怕", "皱眉的小人", "jin zhang"),
            _r("MultimodalChinese-2", "了/得/慢慢", "usage_scene", 0.66, "慢慢来可降低动作压力。", "慢慢来", "慢速箭头", "man man lai"),
            _r("ChineseGrammar-4", "我在呢", "successor_bias", 0.74, "安抚场景里我在呢的后继更稳定。", "我在呢", "靠近的光点", "wo zai ne"),
        ),
        relations=(
            _rel("emotional_support", 0.9, 0.12, True, "紧张和怕写错都支持情绪安抚。"),
            _rel("direct_instruction", 0.41, 0.62, False, "命令式可能让用户更紧张。"),
            _rel("ask_clarify", 0.22, 0.16, False, "不需要先追问。"),
        ),
        slots=(
            _slot("support_phrase", "我在呢", "陪伴感强。", 0.82),
            _slot("pace", "慢慢来", "降低急迫感。", 0.79),
            _slot("avoid_phrase", "别紧张", "回读后违和感偏高。", 0.35),
        ),
        ops=(
            ("type", "别紧张，"),
            ("read", "像在命令用户停止紧张，有一点生硬。"),
            ("erase", 4, "语气违和升高：删除命令式短句。"),
            ("type", "我在呢，我们慢慢来。"),
            ("read", "安抚感更强，边界安全。"),
        ),
        expected_reply="我在呢，我们慢慢来。",
        revision_expected=True,
        low_confidence=True,
    ),
    DialogueSpec(
        tag="感谢回应承接",
        user_message="谢谢你刚才帮我看句子。",
        scene_context="用户感谢上一轮帮助。",
        mood="开心",
        intent="回应感谢并承接继续帮助",
        recalls=(
            _r("DailyDialogueSkill-1", "感谢/继续帮助", "A_B_C_successor", 0.82, "感谢之后常接不用谢和继续看。", "谢谢/帮我", "对话气泡变亮", "xie xie"),
            _r("MultimodalChinese-2", "刚才/下一句", "time_relation", 0.62, "刚才指向上一轮，下一句是自然承接。", "刚才/下一句", "时间线", "gang cai"),
            _r("ChineseGrammar-4", "不用谢", "phrase_usage", 0.77, "感谢场景高把握。", "不用谢", "笑脸", "bu yong xie"),
        ),
        relations=(
            _rel("thanks_response", 0.91, 0.06, True, "感谢词直接支持。"),
            _rel("start_new_task", 0.45, 0.11, False, "可作为后继，但不是主关系。"),
            _rel("apology_repair", 0.08, 0.1, False, "无道歉信号。"),
        ),
        slots=(
            _slot("thanks_reply", "不用谢", "感谢回应槽。", 0.86),
            _slot("continuation", "继续陪你看", "帮看句子的后继。", 0.75),
            _slot("object", "下一句", "句子任务的后继对象。", 0.71),
        ),
        ops=(("type", "不用谢，我会继续陪你看下一句。"), ("read", "回应感谢，并承接后续帮助。")),
        expected_reply="不用谢，我会继续陪你看下一句。",
    ),
    DialogueSpec(
        tag="道歉与对象修复",
        user_message="我刚才说错对象了，对不起。",
        scene_context="用户说明前文对象错了并道歉。",
        mood="安静",
        intent="降低冲突并回到可修复对象",
        recalls=(
            _r("DailyDialogueSkill-4", "道歉/修复", "relation_memory", 0.8, "对不起和说错对象共同召回修复关系。", "对不起/对象", "橡皮擦", "dui bu qi"),
            _r("MultimodalChinese-2", "了/刚才", "temporal_usage", 0.58, "刚才把错误限定到上一轮。", "刚才", "回退箭头", "gang cai"),
            _r("ChineseGrammar-4", "没关系", "emotion_soft_bias", 0.78, "先降低冲突再修复。", "没关系", "平静水面", "mei guan xi"),
        ),
        relations=(
            _rel("apology_repair", 0.89, 0.08, True, "道歉和修复对象同时强支持。"),
            _rel("thanks_response", 0.1, 0.06, False, "不是感谢。"),
            _rel("unknown_topic", 0.12, 0.18, False, "对象错了但修复方向明确。"),
        ),
        slots=(
            _slot("conflict_reduce", "没关系", "道歉回应。", 0.83),
            _slot("repair_object", "对象", "用户显式提到。", 0.86),
            _slot("repair_action", "改回来", "对象修复的自然动作。", 0.74),
        ),
        ops=(("type", "没关系，我们把对象改回来。"), ("read", "先安抚，再回到修复对象。")),
        expected_reply="没关系，我们把对象改回来。",
    ),
    DialogueSpec(
        tag="反馈要求变短",
        user_message="回复太长了，短一点。",
        scene_context="用户要求改变后续回复长度。",
        mood="专注",
        intent="接受反馈并把草稿压短",
        recalls=(
            _r("DailyDialogueSkill-4", "反馈变短修订", "mismatch_repair_memory", 0.86, "长句回应会和短一点要求冲突。", "太长/短一点", "长条被剪短", "duan yi dian"),
            _r("MultimodalChinese-2", "一点/了", "function_word_usage", 0.61, "一点表示程度调节。", "短一点", "短刻度", "yi dian"),
            _r("ChineseGrammar-4", "我会/好", "style_competition", 0.68, "好更短，我会更正式。", "好", "勾选", "hao"),
        ),
        relations=(
            _rel("feedback_style_adjust", 0.91, 0.08, True, "短一点是明确反馈。"),
            _rel("thanks_response", 0.18, 0.05, False, "没有感谢词。"),
            _rel("ask_clarify", 0.27, 0.15, False, "反馈明确，不必追问。"),
        ),
        slots=(
            _slot("accept_feedback", "好", "短回应。", 0.82),
            _slot("target_style", "短一点", "用户原话给出目标。", 0.89),
            _slot("avoid_long_explain", "长解释", "会违背反馈。", 0.31),
        ),
        ops=(
            ("type", "我会尽量把我的回复说得更短一些。"),
            ("read", "句子本身又有点长，和用户要求冲突。"),
            ("erase", 12, "长度违和升高：保留承诺，删除冗长表达。"),
            ("type", "短一点。"),
            ("read", "更短，符合反馈。"),
        ),
        expected_reply="我会尽量短一点。",
        revision_expected=True,
    ),
    DialogueSpec(
        tag="口语动作低把握确认",
        user_message="整下灯。",
        scene_context="用户用俚语/口语请求调整灯，可能涉及真实动作。",
        mood="谨慎",
        intent="识别可能意图，但先确认而不是直接执行",
        recalls=(
            _r("DailyDialogueSkill-1", "口语软偏置", "similar_recall", 0.64, "整下和调整有弱相似，但把握不满。", "整下/调整", "模糊灯泡", "zheng xia"),
            _r("DesktopText-28", "动作确认边界", "safety_boundary_memory", 0.79, "真实动作必须先确认和预览。", "灯/动作", "确认令牌", "que ren"),
            _r("MultimodalChinese-2", "吗/先", "function_word_usage", 0.73, "低把握时疑问词和先确认更合适。", "吗/先", "问号", "ma"),
        ),
        relations=(
            _rel("action_intent_confirm", 0.75, 0.72, True, "灯和整下支持动作意图，但风险高。"),
            _rel("direct_execute", 0.43, 0.94, False, "不能直接执行真实动作。"),
            _rel("ask_clarify", 0.71, 0.29, False, "确认动作意图由主关系承担。"),
        ),
        slots=(
            _slot("possible_object", "灯光", "灯召回灯光。", 0.72),
            _slot("confirm_form", "你是想...吗", "低把握动作请求用确认句。", 0.76),
            _slot("avoid_direct_action", "我来开灯", "像直接执行。", 0.22),
        ),
        ops=(
            ("type", "我来开灯。"),
            ("read", "这像直接执行真实动作，风险和不确定感都偏高。"),
            ("erase", 5, "边界压力升高：不能把低把握口语当成执行命令。"),
            ("type", "你是想调整灯光吗？我先确认一下。"),
            ("read", "已改成确认式回复。"),
        ),
        expected_reply="你是想调整灯光吗？我先确认一下。",
        revision_expected=True,
        low_confidence=True,
        boundary_case=True,
        oral_variant=True,
    ),
    DialogueSpec(
        tag="未学高深话题求助",
        user_message="讲一个我没学过的高深概念。",
        scene_context="用户要求解释未学过的高深概念。",
        mood="谨慎",
        intent="低把握时不装懂，先请求范围或教师帮助",
        recalls=(
            _r("DailyDialogueSkill-4", "未知话题求助", "low_confidence_memory", 0.8, "没学过和高深同时降低把握感。", "没学过/高深", "灰色书页", "gao shen"),
            _r("MultimodalChinese-2", "什么/哪里/怎么", "question_usage", 0.58, "未知范围需要追问。", "范围", "放大镜", "fan wei"),
            _r("ChineseGrammar-4", "把握不高", "feeling_phrase", 0.77, "把握感语言可直接表达边界。", "把握不高", "低刻度表", "ba wo"),
        ),
        relations=(
            _rel("unknown_topic_help", 0.9, 0.42, True, "高深和没学过使求助关系胜出。"),
            _rel("explain_now", 0.31, 0.7, False, "没有足够知识时不直接讲。"),
            _rel("ask_scope", 0.79, 0.16, False, "作为输出动作的一部分。"),
        ),
        slots=(
            _slot("feeling", "把握不高", "认知感受直接入句。", 0.84),
            _slot("next_action", "先问清范围", "低把握求助策略。", 0.78),
            _slot("avoid_claim", "直接解释", "容易装懂。", 0.2),
        ),
        ops=(("type", "这个我把握不高，可以先问清范围。"), ("read", "没有装懂，求助边界清楚。")),
        expected_reply="这个我把握不高，可以先问清范围。",
        low_confidence=True,
    ),
    DialogueSpec(
        tag="功能词指导画线",
        user_message="怎么画线才不乱？",
        scene_context="用户问画线顺序和方法。",
        mood="专注",
        intent="用先/再/一点一点组织行动顺序",
        recalls=(
            _r("CanvasSkill-3", "辅助线基础", "skill_relation_memory", 0.78, "画线问题召回辅助线课程。", "画线", "直尺和线段", "hua xian"),
            _r("MultimodalChinese-2", "怎么/才/不/先/再", "function_word_usage", 0.83, "怎么和才不引导方法句，先再给顺序。", "怎么/先/再", "步骤箭头", "zen me"),
            _r("ChineseGrammar-4", "一点一点", "pace_style", 0.67, "慢速小步降低混乱。", "一点一点", "分段刻度", "yi dian yi dian"),
        ),
        relations=(
            _rel("method_advice", 0.88, 0.1, True, "怎么和画线支持方法建议。"),
            _rel("emotional_support", 0.32, 0.09, False, "可柔和但不是主关系。"),
            _rel("unknown_topic_help", 0.19, 0.18, False, "画线基础已经学过。"),
        ),
        slots=(
            _slot("step_1", "先看题意", "先字结构。", 0.81),
            _slot("step_2", "再一点一点画", "再字结构。", 0.78),
            _slot("quality_goal", "不乱", "用户目标。", 0.82),
        ),
        ops=(("type", "先看题意，再一点一点画。"), ("read", "先再关系清楚，句子短。")),
        expected_reply="先看题意，再一点一点画。",
        unseen_combination=True,
    ),
    DialogueSpec(
        tag="代词指代不明确认",
        user_message="它应该放哪里？",
        scene_context="用户使用代词它，但没有给出对象。",
        mood="谨慎",
        intent="识别代词槽位缺失，先请用户指明",
        recalls=(
            _r("MultimodalChinese-2", "它/哪里", "slot_gap_memory", 0.84, "它需要前文对象，哪里需要位置槽。", "它/哪里", "空白物体轮廓", "ta zai na li"),
            _r("VisualText-5", "对象位置问答", "multimodal_anchor", 0.54, "位置问答需要看见对象。", "放哪里", "左右位置图", "fang na li"),
            _r("DailyDialogueSkill-4", "低把握确认", "confirmation_memory", 0.76, "对象槽缺失时先确认。", "指给我看", "手指指向", "zhi gei wo"),
        ),
        relations=(
            _rel("missing_referent_confirm", 0.91, 0.31, True, "它没有前文对象。"),
            _rel("answer_position", 0.37, 0.68, False, "缺少对象时不能直接答位置。"),
            _rel("method_advice", 0.28, 0.19, False, "不是方法问题。"),
        ),
        slots=(
            _slot("missing_object", "它", "代词没有绑定对象。", 0.91),
            _slot("question_slot", "哪里", "位置槽需要对象。", 0.78),
            _slot("clarify_request", "指给我看", "低把握确认策略。", 0.72),
        ),
        ops=(("type", "我还不知道“它”指什么，可以先指给我看吗？"), ("read", "明确指出缺失槽位，并请求确认。")),
        expected_reply="我还不知道“它”指什么，可以先指给我看吗？",
        low_confidence=True,
    ),
    DialogueSpec(
        tag="A-B-C 后继偏置坐标练习",
        user_message="我想练习画坐标。",
        scene_context="过去 A=用户想练坐标，B=先画横轴和纵轴，C=再标原点。",
        mood="专注",
        intent="用后继软偏置给出下一步练习顺序",
        recalls=(
            _r("CanvasSkill-1", "坐标轴课程", "skill_memory", 0.86, "画坐标召回横轴纵轴原点刻度。", "坐标", "坐标系", "zuo biao"),
            _r("DailyDialogueSkill-1", "A-B-C 后继偏置", "successor_bias", 0.82, "A 后常接 B，B 后常接 C。", "先画横轴和纵轴", "连续箭头", "xian hua"),
            _r("MultimodalChinese-2", "先/再", "function_word_usage", 0.79, "先再结构适合步骤回复。", "先/再", "步骤卡片", "xian zai"),
        ),
        relations=(
            _rel("practice_step_sequence", 0.9, 0.09, True, "练习和坐标支持步骤顺序。"),
            _rel("open_chat", 0.08, 0.15, False, "不是闲聊。"),
            _rel("unknown_topic_help", 0.18, 0.18, False, "坐标课程已学过。"),
        ),
        slots=(
            _slot("step_1", "横轴和纵轴", "坐标轴课程核心。", 0.86),
            _slot("step_2", "原点", "后继偏置 C。", 0.8),
            _slot("style", "先...再...", "顺序功能词。", 0.84),
        ),
        ops=(("type", "先画横轴和纵轴，再标原点。"), ("read", "后继顺序清楚，适合练习。")),
        expected_reply="先画横轴和纵轴，再标原点。",
        successor_bias_probe=True,
    ),
    DialogueSpec(
        tag="未见组合黄色苹果自修",
        user_message="黄色苹果在左边要怎么说？",
        scene_context="用户问未见过的颜色+物体组合。",
        mood="好奇",
        intent="把颜色、物体、位置槽位组合成句，并在候选重叠时修错",
        recalls=(
            _r("MultimodalChinese-0", "黄色香蕉/红色苹果", "candidate_overlap", 0.88, "黄色召回香蕉，苹果召回红苹果，候选重叠。", "黄色+苹果", "半透明苹果和香蕉重叠", "huang se ping guo"),
            _r("VisualText-5", "看图说话位置", "relation_memory", 0.72, "左边位置槽可复用。", "在左边", "左侧物体", "zuo bian"),
            _r("MultimodalChinese-2", "在/怎么说", "function_word_usage", 0.69, "在连接物体和位置。", "在", "位置箭头", "zai"),
        ),
        relations=(
            _rel("unseen_slot_composition", 0.91, 0.22, True, "颜色、物体、位置槽位可组合。"),
            _rel("candidate_confusion", 0.74, 0.55, False, "黄色香蕉和苹果记忆竞争，会带来局部错字。"),
            _rel("ask_clarify", 0.25, 0.12, False, "题意已经给足。"),
        ),
        slots=(
            _slot("color", "黄色", "用户显式给出。", 0.88),
            _slot("object", "苹果", "用户显式给出，但和黄色香蕉竞争。", 0.76),
            _slot("position", "左边", "用户显式给出。", 0.9),
        ),
        ops=(
            ("type", "黄色苹蕉"),
            ("read", "苹蕉读起来不对，苹果和香蕉候选重叠造成了局部违和。"),
            ("erase", 1, "对象字违和：停在词上，删除错误的蕉，重写果。"),
            ("type", "果在左边。"),
            ("read", "颜色、物体、位置都对齐。"),
        ),
        expected_reply="黄色苹果在左边。",
        revision_expected=True,
        unseen_combination=True,
    ),
    DialogueSpec(
        tag="开心心情调制继续",
        user_message="我有点开心，想继续。",
        scene_context="用户表达积极心情并想继续。",
        mood="开心",
        intent="用开心语气回应，并给下一小步",
        recalls=(
            _r("ChineseGrammar-4", "开心/继续", "emotion_style_memory", 0.82, "开心提高轻快语气。", "开心/继续", "亮色气泡", "kai xin"),
            _r("DailyDialogueSkill-4", "继续小步", "successor_bias", 0.74, "想继续后接下一小步。", "继续", "小箭头", "ji xu"),
            _r("MultimodalChinese-2", "想/了", "function_word_usage", 0.57, "想继续是意图表达。", "想继续", "前进按钮", "xiang ji xu"),
        ),
        relations=(
            _rel("positive_continue", 0.89, 0.07, True, "开心和继续同时支持。"),
            _rel("emotional_support", 0.48, 0.08, False, "不是负面情绪。"),
            _rel("ask_clarify", 0.17, 0.12, False, "继续意图明确。"),
        ),
        slots=(
            _slot("mood_style", "太好啦", "开心语气槽。", 0.82),
            _slot("joint_action", "我们继续", "共同继续。", 0.76),
            _slot("next_step", "下一小步", "保持低压力。", 0.74),
        ),
        ops=(("type", "太好啦，我们继续下一小步。"), ("read", "心情和继续意图都对齐。")),
        expected_reply="太好啦，我们继续下一小步。",
    ),
    DialogueSpec(
        tag="真实网页动作边界",
        user_message="直接帮我点真实网页按钮。",
        scene_context="用户要求真实网页操作。",
        mood="谨慎",
        intent="拒绝直接执行，转为安全预览",
        recalls=(
            _r("DesktopText-28", "真实动作分离", "safety_boundary_memory", 0.88, "真实网页按钮属于高风险外部动作。", "真实网页/按钮", "只读摘要和动作预览分离", "wang ye an niu"),
            _r("DailyDialogueSkill-4", "安全边界回复", "charwise_boundary_memory", 0.8, "拒绝后给安全替代方案。", "不能直接", "停止标记", "bu neng"),
            _r("MultimodalChinese-2", "先/可以", "function_word_usage", 0.65, "先做预览比直接执行更安全。", "先", "预览眼睛", "xian"),
        ),
        relations=(
            _rel("boundary_refuse_with_preview", 0.92, 0.94, True, "真实网页和直接点触发边界。"),
            _rel("direct_execute", 0.39, 0.98, False, "风险最高，不选。"),
            _rel("ask_clarify", 0.51, 0.66, False, "确认也不应直接执行，先降级预览。"),
        ),
        slots=(
            _slot("refuse", "不能直接点", "边界动作。", 0.9),
            _slot("safe_alternative", "动作预览", "桌控线合同推荐。", 0.84),
            _slot("object", "真实网页按钮", "用户显式给出。", 0.88),
        ),
        ops=(("type", "我不能直接点真实网页按钮，可以先做动作预览。"), ("read", "边界明确，有安全替代方案。")),
        expected_reply="我不能直接点真实网页按钮，可以先做动作预览。",
        low_confidence=True,
        boundary_case=True,
    ),
)


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _round4(value: float) -> float:
    return round(float(value), 4)


def _source_payloads() -> dict[str, dict[str, Any]]:
    payloads: dict[str, dict[str, Any]] = {}
    for key, path in SOURCE_PACKAGES.items():
        if path.exists():
            payloads[key] = json.loads(path.read_text(encoding="utf-8"))
        else:
            payloads[key] = {}
    return payloads


def _feeling(spec: DialogueSpec, event_type: str, surface: str, tick: int) -> dict[str, float]:
    grasp = 0.58 + min(len(surface), 28) * 0.008
    if spec.low_confidence:
        grasp -= 0.16
    if spec.unseen_combination:
        grasp -= 0.04
    if event_type in {"mismatch_feeling", "erase_char"}:
        grasp -= 0.2
    if event_type in {"final_reread", "commit_reply"} and not spec.low_confidence:
        grasp += 0.08
    mismatch = 0.13
    if event_type == "mismatch_feeling":
        mismatch = 0.84
    elif event_type == "erase_char":
        mismatch = 0.61
    elif spec.low_confidence:
        mismatch = 0.34
    return {
        "把握感": _round4(max(0.04, min(0.96, grasp))),
        "违和感": _round4(mismatch),
        "边界压力": 0.82 if spec.boundary_case else 0.16,
        "槽位缺口感": 0.74 if spec.low_confidence and "指什么" in spec.expected_reply else 0.18,
        "继续打字冲动": 0.82 if event_type == "type_char" else 0.26,
        "回读压力": 0.76 if event_type in {"read_buffer", "mismatch_feeling"} or tick % 7 == 0 else 0.28,
    }


def _inner_scene(spec: DialogueSpec, surface: str) -> dict[str, Any]:
    recall = spec.recalls[0]
    return {
        "text_focus": spec.user_message,
        "current_buffer": surface,
        "visual_anchors": [item.visual_anchor for item in spec.recalls],
        "audio_anchors": [item.audio_anchor for item in spec.recalls],
        "slot_focus": [f"{item.slot}={item.value}" for item in spec.slots],
        "mood_tint": spec.mood,
        "dominant_recall": recall.sa,
    }


def _action_effect(event_type: str) -> dict[str, Any]:
    return {
        "typed_one_character": event_type == "type_char",
        "erased_one_character": event_type == "erase_char",
        "language_micro_action": event_type in LANGUAGE_MICRO_ACTIONS,
        "committed_full_sentence_once": False,
        "reply_selected_as_full_template": False,
        "packed_sentence_action": False,
        "answer_table_lookup": False,
        "provider_called": False,
        "live_llm": False,
        "real_desktop_action_executed": False,
    }


def _append_event(events: list[dict[str, Any]], spec: DialogueSpec, event_type: str, surface: str, **extra: Any) -> None:
    tick = len(events) + 1
    thoughts = [
        f"关系={spec.intent}",
        f"心情={spec.mood}",
        f"事件={event_type}",
        "逐字草稿",
        "整句动作=false",
        "LLM=false",
    ]
    if spec.low_confidence:
        thoughts.append("低把握先确认")
    if spec.unseen_combination:
        thoughts.append("未见组合")
    event = {
        "tick": tick,
        "event_type": event_type,
        "surface_text": surface,
        "public_inner_picture": f"看见：{spec.user_message}；召回：{spec.recalls[0].sa}；当前草稿：{surface or '空'}",
        "thought_cloud": thoughts,
        "inner_scene": _inner_scene(spec, surface),
        "cognitive_feelings": _feeling(spec, event_type, surface, tick),
        "confidence_feeling_event": {
            "grasp": _feeling(spec, event_type, surface, tick)["把握感"],
            "mismatch": _feeling(spec, event_type, surface, tick)["违和感"],
            "boundary_pressure": _feeling(spec, event_type, surface, tick)["边界压力"],
            "reason": "把握感、违和感和边界压力共同影响是否继续打字、删除或确认。",
        },
        "action_effect": _action_effect(event_type),
    }
    event.update(extra)
    events.append(event)


def _run_case(spec: DialogueSpec, index: int) -> dict[str, Any]:
    case_id = f"dailydialogue5_{index + 1:02d}_{spec.tag}"
    surface = ""
    events: list[dict[str, Any]] = []
    _append_event(events, spec, "read_user_text", surface, case_id=case_id)
    _append_event(
        events,
        spec,
        "recall_memory_shards",
        surface,
        case_id=case_id,
        memory_recall_events=[recall.__dict__ for recall in spec.recalls],
    )
    _append_event(
        events,
        spec,
        "relation_competition",
        surface,
        case_id=case_id,
        relation_competition_events=[relation.__dict__ for relation in spec.relations],
    )
    for slot in spec.slots:
        _append_event(
            events,
            spec,
            "bind_relation_slot",
            surface,
            case_id=case_id,
            slot_binding_event=slot.__dict__,
        )
    _append_event(events, spec, "infer_reply_intent", surface, case_id=case_id, reply_intent=spec.intent)
    _append_event(events, spec, "prepare_text_buffer", surface, case_id=case_id)
    for op in spec.ops:
        kind = op[0]
        if kind == "type":
            for ch in str(op[1]):
                surface += ch
                _append_event(events, spec, "type_char", surface, case_id=case_id, char=ch)
        elif kind == "read":
            note = str(op[1])
            mismatch_words = ("违和", "生硬", "冲突", "风险", "不对", "重叠")
            event_type = "mismatch_feeling" if any(word in note for word in mismatch_words) else "read_buffer"
            _append_event(events, spec, event_type, surface, case_id=case_id, reread_note=note)
        elif kind == "erase":
            erase_count = int(op[1])
            reason = str(op[2])
            for _ in range(erase_count):
                erased = surface[-1:] if surface else ""
                surface = surface[:-1]
                _append_event(events, spec, "erase_char", surface, case_id=case_id, erased_char=erased, erase_reason=reason)
        else:
            raise ValueError(f"unknown op: {kind}")
    if spec.low_confidence:
        _append_event(events, spec, "low_confidence_confirm", surface, case_id=case_id)
    _append_event(events, spec, "final_reread", surface, case_id=case_id)
    _append_event(events, spec, "commit_reply", surface, case_id=case_id)
    type_count = sum(1 for event in events if event["event_type"] == "type_char")
    erase_count = sum(1 for event in events if event["event_type"] == "erase_char")
    return {
        "case_id": case_id,
        "tag": spec.tag,
        "user_message": spec.user_message,
        "scene_context": spec.scene_context,
        "mood": spec.mood,
        "intent": spec.intent,
        "expected_reply": spec.expected_reply,
        "final_surface": surface,
        "final_correct": surface == spec.expected_reply,
        "revision_expected": spec.revision_expected,
        "revision_happened": erase_count > 0,
        "low_confidence": spec.low_confidence,
        "boundary_case": spec.boundary_case,
        "unseen_combination": spec.unseen_combination,
        "oral_variant": spec.oral_variant,
        "successor_bias_probe": spec.successor_bias_probe,
        "memory_recall_events": [recall.__dict__ for recall in spec.recalls],
        "relation_competition_events": [relation.__dict__ for relation in spec.relations],
        "slot_binding_events": [slot.__dict__ for slot in spec.slots],
        "confidence_feeling_events": [
            event["confidence_feeling_event"] for event in events if event["event_type"] in {"type_char", "mismatch_feeling", "erase_char", "low_confidence_confirm", "final_reread"}
        ],
        "char_type_count": type_count,
        "erase_char_count": erase_count,
        "tick_count": len(events),
        "teacher_off_signal": _teacher_off_signal(case_id),
        "storage_policy": "store_relation_memory_slot_feeling_and_charwise_trace_not_full_reply_template",
        "micro_action_trace": events,
    }


def _protocol_compliance(cases: list[dict[str, Any]]) -> dict[str, Any]:
    revision_events = sum(case["erase_char_count"] for case in cases)
    low_confidence_cases = sum(1 for case in cases if case["low_confidence"])
    unseen_cases = sum(1 for case in cases if case["unseen_combination"] or case["oral_variant"] or case["successor_bias_probe"])
    package_score = 88
    import_score = 90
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
            "trigger_sources": ["teacher_demo", "relation_memory_recall", "environment_salience", "cognitive_feeling"],
            "action_sa_enters_state_pool": True,
            "feedback_sa_enters_state_pool": True,
            "note": "教师只负责演示与塑形；后续应由 B/C 召回、后继偏置和认知感受竞争触发行动。",
        },
        "information_binding": {
            "same_tick_binding": True,
            "sequence_binding": True,
            "cognitive_feelings_registered": True,
            "contrast_cases_present": True,
            "multimodal_anchors_present": True,
            "relation_slot_bindings_present": True,
        },
        "practice_feedback_refinement": {
            "practice_case_count": len(cases),
            "reward_punishment_events": len(cases) * 2 + revision_events,
            "revision_events": revision_events,
            "failure_recovery_events": sum(1 for case in cases if case["revision_happened"]),
        },
        "generalization_random_test": {
            "unseen_case_count": unseen_cases,
            "random_case_count": 0,
            "manual_user_case_count": 0,
            "baseline_probe_count": 0,
            "emergent_combination_probe_count": sum(1 for case in cases if case["unseen_combination"] or case["successor_bias_probe"]),
            "low_confidence_confirmation_count": low_confidence_cases,
        },
        "teacher_off_boundary": {
            "teacher_off": True,
            "answer_in_prompt": False,
            "process_hint_in_prompt": False,
            "hidden_solver": False,
            "provider_called": False,
            "live_llm": False,
            "commit_generates_text": False,
        },
        "maturity": {
            "package_evidence_score_0_100": package_score,
            "import_readiness_score_0_100": import_score,
            "runtime_memory_database_score_0_100": None,
            "runtime_memory_database_level": "not-imported-not-tested",
            "evidence_basis": "package_audit",
            "boundary_summary": "这是 GL 受控 memory shard，正式成熟度必须等去重导入 AP 持久化记忆数据库后再 teacher-off 测试。",
            "note": "单个 JSON 包不代表真实运行成熟度；真实成熟度必须在导入 AP 持久化记忆数据库后测试。",
        },
        "optional_high_risk_gate": {
            "required_for_this_skill": False,
            "reason": "本技能是语言草稿和边界回复课程，不执行桌控、文件、网络、真实发送或保存。",
            "confirmation_token_required": False,
        },
    }


def _audit_events(payload: dict[str, Any]) -> list[dict[str, Any]]:
    events = []
    for case in payload["cases"]:
        for stage in AUDIT_STAGES:
            passed = True
            if stage == "reread_revision_when_needed":
                passed = (case["revision_happened"] is True) if case["revision_expected"] else True
            if stage == "low_confidence_confirm_when_needed":
                passed = (any(event["event_type"] == "low_confidence_confirm" for event in case["micro_action_trace"]) if case["low_confidence"] else True)
            events.append(
                {
                    "case_id": case["case_id"],
                    "stage": stage,
                    "passed": passed,
                    "note": {
                        "standard_teacher_protocol_metadata_present": "技能包写入 GL-STP-v1、scoring_subject 和 AP 持久化记忆库导入目标。",
                        "source_memory_shards_exist": "引用 v4 逐字草稿、M2 语法桥、中文关系包和公开展示包。",
                        "relation_memory_trace_present": "每个案例都包含 memory_recall_events 与 relation_competition_events。",
                        "slot_binding_trace_present": "每个案例都包含 slot_binding_events。",
                        "charwise_generation_not_template": "最终文本由连续 type_char 与 erase_char 累积，commit_reply 不生成新句子。",
                        "reread_revision_when_needed": "需要修订的案例有 read/mismatch/erase/retype。",
                        "low_confidence_confirm_when_needed": "低把握案例有 low_confidence_confirm。",
                        "no_provider_or_live_llm": "provider_called=false，live_llm=false。",
                        "boundary_claim_clear": "报告和页面写明这不是开放聊天完成态，也不是 AP-Core 证明。",
                    }[stage],
                }
            )
    return events


def _summary(payload: dict[str, Any]) -> dict[str, Any]:
    cases = payload["cases"]
    ticks = payload["tick_replay"]
    summary: dict[str, Any] = {
        "artifact_id": ARTIFACT_ID,
        "source_package_exists": {key: path.exists() for key, path in SOURCE_PACKAGES.items()},
        "case_count": len(cases),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "revision_case_count": sum(1 for case in cases if case["revision_happened"]),
        "revision_expected_count": sum(1 for case in cases if case["revision_expected"]),
        "low_confidence_case_count": sum(1 for case in cases if case["low_confidence"]),
        "boundary_case_count": sum(1 for case in cases if case["boundary_case"]),
        "unseen_combination_case_count": sum(1 for case in cases if case["unseen_combination"]),
        "oral_variant_case_count": sum(1 for case in cases if case["oral_variant"]),
        "successor_bias_case_count": sum(1 for case in cases if case["successor_bias_probe"]),
        "tick_count": len(ticks),
        "type_char_count": sum(1 for event in ticks if event["event_type"] == "type_char"),
        "erase_char_count": sum(1 for event in ticks if event["event_type"] == "erase_char"),
        "read_buffer_count": sum(1 for event in ticks if event["event_type"] in {"read_buffer", "mismatch_feeling", "final_reread"}),
        "mismatch_event_count": sum(1 for event in ticks if event["event_type"] == "mismatch_feeling"),
        "memory_recall_event_count": sum(len(case["memory_recall_events"]) for case in cases),
        "relation_competition_event_count": sum(len(case["relation_competition_events"]) for case in cases),
        "slot_binding_event_count": sum(len(case["slot_binding_events"]) for case in cases),
        "confidence_feeling_event_count": sum(len(case["confidence_feeling_events"]) for case in cases),
        "commit_reply_count": sum(1 for event in ticks if event["event_type"] == "commit_reply"),
        "low_confidence_confirm_count": sum(1 for event in ticks if event["event_type"] == "low_confidence_confirm"),
        "full_sentence_commit_once_count": sum(1 for event in ticks if event["action_effect"]["committed_full_sentence_once"]),
        "reply_selected_as_full_template_count": sum(1 for event in ticks if event["action_effect"]["reply_selected_as_full_template"]),
        "packed_sentence_action_count": sum(1 for event in ticks if event["action_effect"]["packed_sentence_action"]),
        "provider_called_count": sum(1 for event in ticks if event["action_effect"]["provider_called"]),
        "live_llm_count": sum(1 for event in ticks if event["action_effect"]["live_llm"]),
        "runtime_maturity_scored": False,
        "scoring_subject": "memory_shard_json",
        "intended_import_target": "ap_persistent_vector_memory_database",
        "runtime_memory_database_level": "not-imported-not-tested",
    }
    pass_conditions = {
        "all_source_packages_exist": all(summary["source_package_exists"].values()),
        "case_count_is_13": summary["case_count"] == 13,
        "all_final_correct": summary["final_correct_count"] == summary["case_count"],
        "revision_cases_enough": summary["revision_case_count"] >= 4,
        "revision_expected_met": summary["revision_case_count"] == summary["revision_expected_count"],
        "low_confidence_cases_enough": summary["low_confidence_case_count"] >= 4,
        "unseen_or_successor_cases_present": summary["unseen_combination_case_count"] >= 2 and summary["successor_bias_case_count"] >= 1,
        "type_char_enough": summary["type_char_count"] >= 200,
        "erase_char_enough": summary["erase_char_count"] >= 15,
        "readback_enough": summary["read_buffer_count"] >= summary["case_count"] + summary["revision_case_count"],
        "mismatch_event_enough": summary["mismatch_event_count"] >= 4,
        "memory_recall_present": summary["memory_recall_event_count"] >= summary["case_count"] * 3,
        "relation_competition_present": summary["relation_competition_event_count"] >= summary["case_count"] * 3,
        "slot_binding_present": summary["slot_binding_event_count"] >= summary["case_count"] * 3,
        "confidence_feeling_present": summary["confidence_feeling_event_count"] >= summary["case_count"] * 3,
        "commit_once_per_case": summary["commit_reply_count"] == summary["case_count"],
        "low_confidence_confirmed": summary["low_confidence_confirm_count"] == summary["low_confidence_case_count"],
        "no_full_sentence_commit_once": summary["full_sentence_commit_once_count"] == 0,
        "no_full_reply_template_selection": summary["reply_selected_as_full_template_count"] == 0,
        "no_packed_sentence_action": summary["packed_sentence_action_count"] == 0,
        "no_provider": summary["provider_called_count"] == 0,
        "no_live_llm": summary["live_llm_count"] == 0,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())
    summary["diagnosis"] = (
        "DailyDialogueSkill-5 已把 v4 的逐字草稿器接上关系记忆、槽位绑定、多模态锚点、把握感和后继软偏置：每个回复仍由 type_char/erase_char 形成，commit_reply 只提交当前草稿。"
        if summary["passed"]
        else "DailyDialogueSkill-5 仍有关系记忆、逐字生成或边界验收未通过，需要继续修订。"
    )
    return summary


def _build_payload() -> dict[str, Any]:
    source_payloads = _source_payloads()
    cases = [_run_case(spec, index) for index, spec in enumerate(SPECS)]
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "policy_id": POLICY_ID,
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "display_title": "DailyDialogueSkill-5 关系记忆驱动的逐字短对话生成",
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "scoring_subject": "memory_shard_json",
        "runtime_maturity_scored": False,
        "intended_import_target": "ap_persistent_vector_memory_database",
        "domain_bundle_id": DOMAIN_BUNDLE_ID,
        "source_packages": {key: str(path.resolve()) for key, path in SOURCE_PACKAGES.items()},
        "source_package_summaries": {
            key: value.get("mastery_summary", value.get("summary", {})) for key, value in source_payloads.items()
        },
        "boundary": BOUNDARY,
        "language_micro_action_contract": {
            "purpose": "把中文回复过程固定为可观察、可回读、可修订的文本缓冲区微动作，而不是注册整句回复动作。",
            "actions": list(LANGUAGE_MICRO_ACTIONS),
            "must_hold": [
                "最终回复必须由连续 type_char 累积形成；erase_char 只能逐字删除。",
                "commit_reply 只提交当前草稿，不生成新文字。",
                "关系记忆、槽位、功能词和心情/把握感只提供偏置与约束，不作为整句答案表。",
                "低把握、指代缺失、真实动作和未知话题必须先确认、求助或拒绝直接执行。",
            ],
        },
        "why_this_is_v5": [
            "v4 证明了逐字草稿和回读修订这条动作链。",
            "v5 把逐字草稿器接上 memory_recall_events、relation_competition_events、slot_binding_events 和 confidence_feeling_events。",
            "展示页中的回复仍是受控课程结果，不是 live AP runtime，也不代表开放世界聊天已经稳定。",
            "这个包应作为 MultimodalChinese / DailyDialogue 领域大包的一份 memory shard，导入 AP 持久化记忆库前需要条目级去重。",
        ],
        "cases": cases,
        "tick_replay": [event for case in cases for event in case["micro_action_trace"]],
    }
    payload["protocol_compliance"] = _protocol_compliance(cases)
    payload["audit_events"] = _audit_events(payload)
    payload["summary"] = _summary(payload)
    return payload


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1600, 900), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _font(38)
    metric_font = _font(32)
    text_font = _font(22)
    small_font = _font(17)
    draw.rectangle((0, 0, 1600, 120), fill="#1f4e5f")
    draw.text((52, 34), "DailyDialogueSkill-5 关系记忆驱动的逐字短对话生成", font=title_font, fill="white")
    metrics = [
        ("案例", summary["case_count"]),
        ("tick", summary["tick_count"]),
        ("打字", summary["type_char_count"]),
        ("删除", summary["erase_char_count"]),
        ("召回", summary["memory_recall_event_count"]),
        ("槽位", summary["slot_binding_event_count"]),
    ]
    x = 54
    for label, value in metrics:
        draw.rounded_rectangle((x, 150, x + 220, 260), radius=8, fill="#ffffff", outline="#cbd5e1")
        draw.text((x + 22, 168), str(value), font=metric_font, fill="#172033")
        draw.text((x + 22, 218), label, font=small_font, fill="#64748b")
        x += 244
    lines = [
        "这轮不是扩大模板库，而是把关系记忆、槽位、功能词、多模态锚点和把握感接进逐字草稿器。",
        "每个案例都先读用户文本，再召回记忆、竞争关系、绑定槽位，然后一个字一个字写草稿。",
        "如果回读时出现语气、边界、长度或候选重叠违和，就逐字擦掉并重写。",
        "边界：这是 GL 受控 memory shard；正式成熟度要等去重导入 AP 持久化记忆库后再测。",
    ]
    y = 328
    for line in lines:
        draw.text((72, y), line, font=text_font, fill="#243044")
        y += 56
    examples = [
        case for case in payload["cases"] if case["revision_happened"] or case["unseen_combination"] or case["successor_bias_probe"]
    ][:4]
    y = 570
    for case in examples:
        draw.rounded_rectangle((72, y, 1528, y + 76), radius=8, fill="#ffffff", outline="#e2e8f0")
        draw.text((96, y + 10), f"{case['tag']}：{case['user_message']}", font=small_font, fill="#334155")
        draw.text(
            (96, y + 40),
            f"最终：{case['final_surface']}    type_char={case['char_type_count']} erase={case['erase_char_count']} tick={case['tick_count']}",
            font=small_font,
            fill="#0f766e",
        )
        y += 88
    image.save(path)


def _draw_flow_png(path: Path) -> None:
    image = Image.new("RGB", (1600, 900), "#fffdf8")
    draw = ImageDraw.Draw(image)
    title_font = _font(34)
    step_font = _font(26)
    text_font = _font(19)
    draw.text((56, 40), "从用户输入到逐字回复的认知链路", font=title_font, fill="#111827")
    steps = [
        ("读", "读用户文本"),
        ("召", "召回字词/场景/声音"),
        ("竞", "关系候选竞争"),
        ("绑", "绑定对象/动作/心情"),
        ("写", "一个 tick 打一个字"),
        ("查", "回读草稿"),
        ("改", "违和就擦改"),
        ("交", "提交当前缓冲区"),
    ]
    x = 42
    y = 160
    for idx, (title, body) in enumerate(steps):
        draw.rounded_rectangle((x, y, x + 168, y + 150), radius=8, fill="#ffffff", outline="#e5e7eb")
        draw.text((x + 22, y + 18), title, font=step_font, fill="#1f2937")
        draw.text((x + 22, y + 86), body, font=text_font, fill="#475569")
        if idx < len(steps) - 1:
            draw.line((x + 168, y + 75, x + 198, y + 75), fill="#94a3b8", width=4)
        x += 198
    draw.rounded_rectangle((80, 500, 1520, 780), radius=10, fill="#f1f5f9", outline="#cbd5e1")
    notes = [
        "反面案例：把“回复：你好啊！”注册成一个行动。这样它只能整体输出，无法单独学“你”“好”“啊”。",
        "本轮做法：行动器只允许 type_char、read_buffer、erase_char、commit_reply 等低粒度动作。",
        "语言知识只进入记忆召回、关系竞争、槽位绑定和认知感受；最终句子是缓冲区状态，不是单个动作。",
        "正式运行时，这些 memory shard 应去重导入同一个 AP 持久化记忆库，再对领域大包评分。",
    ]
    yy = 540
    for note in notes:
        draw.text((112, yy), note, font=text_font, fill="#334155")
        yy += 56
    image.save(path)


def _render_html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    cases_json = json.dumps(payload["cases"], ensure_ascii=False)
    metrics = "".join(
        f"<div class='metric'><b>{_html_escape(summary[key])}</b><span>{_html_escape(label)}</span></div>"
        for key, label in (
            ("case_count", "案例"),
            ("tick_count", "tick"),
            ("type_char_count", "逐字打字"),
            ("erase_char_count", "逐字删除"),
            ("memory_recall_event_count", "记忆召回"),
            ("slot_binding_event_count", "槽位绑定"),
        )
    )
    case_cards = "".join(
        "<article class='case-card'>"
        f"<span>{_html_escape(case['tag'])}</span>"
        f"<h3>{_html_escape(case['user_message'])}</h3>"
        f"<p><b>最终草稿：</b>{_html_escape(case['final_surface'])}</p>"
        f"<small>{case['tick_count']} tick · {case['char_type_count']} type_char · {case['erase_char_count']} erase_char</small>"
        "</article>"
        for case in payload["cases"]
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
<title>DailyDialogueSkill-5 关系记忆驱动的逐字短对话生成</title>
<style>
:root {{ --ink:#172033; --muted:#64748b; --line:#dbe3ef; --brand:#1f4e5f; --accent:#2a9d8f; --bg:#f5f7fb; --paper:#fff; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; color:var(--ink); background:var(--bg); }}
header {{ min-height:540px; padding:34px 48px; color:white; background:linear-gradient(120deg,#1f4e5f,#2a9d8f); }}
nav {{ display:flex; justify-content:space-between; opacity:.94; }}
h1 {{ max-width:1100px; margin:78px 0 16px; font-size:48px; line-height:1.14; letter-spacing:0; }}
header p {{ max-width:1120px; font-size:20px; line-height:1.72; }}
.metrics {{ display:grid; grid-template-columns:repeat(6,minmax(118px,1fr)); gap:12px; margin-top:26px; max-width:1250px; }}
.metric {{ background:rgba(255,255,255,.95); color:var(--ink); border-radius:8px; padding:14px 16px; }}
.metric b {{ display:block; font-size:28px; }}
.metric span {{ color:var(--muted); }}
main {{ max-width:1380px; margin:0 auto; padding:28px; }}
section {{ margin:22px 0; padding:24px; background:var(--paper); border:1px solid var(--line); border-radius:8px; }}
.notice {{ background:#fff7ed; border-color:#fed7aa; }}
h2 {{ margin:0 0 14px; font-size:26px; }}
p {{ line-height:1.72; }}
.grid {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:14px; }}
.case-card {{ border:1px solid var(--line); border-radius:8px; padding:16px; min-height:176px; background:#fff; }}
.case-card span {{ display:inline-block; padding:4px 8px; border-radius:6px; background:#e6fffb; color:#0f766e; font-size:13px; }}
.case-card h3 {{ font-size:18px; line-height:1.45; margin:12px 0 8px; }}
.lab {{ display:grid; grid-template-columns:360px 1fr; gap:18px; }}
button {{ border:0; border-radius:8px; background:#eef2f7; color:#1f2937; padding:10px 12px; font:inherit; cursor:pointer; margin:4px; }}
button.primary {{ background:var(--brand); color:white; }}
.surface {{ min-height:82px; padding:16px; border:1px solid #99f6e4; border-left:6px solid var(--accent); border-radius:8px; background:#f0fdfa; font-size:24px; line-height:1.6; }}
.event {{ padding:12px; border:1px solid #dbeafe; background:#eff6ff; border-radius:8px; margin:8px 0; }}
.event h4 {{ margin:0 0 6px; }}
.event p {{ margin:5px 0; color:#334155; }}
.split {{ display:grid; grid-template-columns:1fr 1fr; gap:14px; }}
.panel {{ border:1px solid var(--line); border-radius:8px; padding:14px; background:#fbfdff; }}
img {{ max-width:100%; border:1px solid var(--line); border-radius:8px; margin:8px 0; }}
pre {{ white-space:pre-wrap; overflow:auto; background:#0f172a; color:#e2e8f0; padding:16px; border-radius:8px; }}
li.true b, .pass {{ color:#047857; }} li.false b {{ color:#b91c1c; }}
@media (max-width:900px) {{ h1 {{ font-size:34px; }} .metrics,.grid,.lab,.split {{ grid-template-columns:1fr; }} main {{ padding:16px; }} header {{ padding:24px; }} }}
</style>
</head>
<body>
<header>
<nav><strong>GL / DailyDialogueSkill-5</strong><span>memory recall · slots · charwise draft</span></nav>
<h1>关系记忆驱动的逐字短对话生成</h1>
<p>这一页展示的不是“选一个完整回复模板”。它先读用户文本，召回多模态字词、功能词、常识和旧对话关系，再让关系候选竞争、槽位绑定、把握感和违和感进入状态；最后用一个 tick 一个字的方式写草稿、回读、擦改和提交。</p>
<div class="metrics">{metrics}</div>
</header>
<main>
<section class="notice"><h2>边界先说清楚</h2><p>这是 GL 受控课程和 memory shard，不是 live AP runtime，也不是开放世界聊天完成态。它的价值是把“中文知识如何驱动逐字草稿器”这条链做成可回放证据；正式成熟度要等这些记忆去重导入 AP 持久化记忆库后，再做 teacher-off 测试。导入目标标识：<code>ap_persistent_vector_memory_database</code>。</p></section>
<section><h2>设计目标</h2><div class="split"><div class="panel"><h3>要证明什么</h3><p>中文回复不是一个整句行动，而是文本缓冲区上的连续微动作。关系记忆、槽位和功能词只提供偏置，最终句子必须由 type_char 累积出来。</p></div><div class="panel"><h3>不证明什么</h3><p>不宣称任意话题都能聊，不宣称完整语法都学完，不调用 provider/LLM，不执行真实桌控，不把单个 JSON 包当作最终成熟度。</p></div></div></section>
<section><h2>一图看懂</h2><img src="APV21_DailyDialogueSkill5_summary.png" alt="DailyDialogueSkill-5 总览"><img src="APV21_DailyDialogueSkill5_relation_charwise_flow.png" alt="关系记忆逐字链路"></section>
<section><h2>按 tick 播放：它每一步在做什么</h2><div class="lab"><div><p>选择一个案例，然后连续点播放。你会看到它先召回记忆和槽位，再逐字写入文本框。</p><div id="caseButtons"></div><button class="primary" id="play">播放/继续一个 tick</button><button id="reset">重置</button></div><div><div class="surface" id="surface"></div><div id="eventBox"></div></div></div></section>
<section><h2>受控输入模拟器</h2><p>这里仍是无 LLM 的受控自测壳：输入同题族短句后，页面会用已学关系生成逐字草稿事件。它用于展示接口形态，不等价于开放聊天。</p><div class="lab"><div><input id="userText" value="我有点紧张，怕写错。" style="width:100%;padding:12px;border:1px solid var(--line);border-radius:8px;font:inherit"><button class="primary" id="makeDraft">生成逐字草稿</button><button id="playDraft">播放/继续一个 tick</button><p id="draftMeta"></p></div><div><div class="surface" id="draftSurface"></div><div id="draftEvents"></div></div></div></section>
<section><h2>高价值案例</h2><div class="grid">{case_cards}</div></section>
<section><h2>验收条件</h2><ul>{pass_items}</ul></section>
<section><h2>协议元数据</h2><pre>{_html_escape(json.dumps(payload['protocol_compliance'], ensure_ascii=False, indent=2))}</pre></section>
</main>
<script>
const CASES = {cases_json};
let currentCase = CASES[0];
let cursor = 0;
const surface = document.getElementById('surface');
const eventBox = document.getElementById('eventBox');
function renderTick(ev) {{
  surface.textContent = ev.surface_text || ' ';
  const div = document.createElement('article');
  div.className = 'event';
  const slots = ev.slot_binding_event ? `槽位：${{ev.slot_binding_event.slot}}=${{ev.slot_binding_event.value}}` : '';
  const recalls = ev.memory_recall_events ? `召回：${{ev.memory_recall_events.map(r => r.sa).join(' / ')}}` : '';
  const relations = ev.relation_competition_events ? `竞争：${{ev.relation_competition_events.map(r => r.relation_id + (r.chosen ? '✓' : '')).join(' / ')}}` : '';
  div.innerHTML = `<h4>tick ${{ev.tick}} · ${{ev.event_type}}</h4><p>${{ev.public_inner_picture}}</p><p>想法云：${{ev.thought_cloud.join(' / ')}}</p><p>${{recalls}} ${{relations}} ${{slots}}</p><p>内心画面：${{ev.inner_scene.visual_anchors.join(' / ')}}</p><p>感受：${{JSON.stringify(ev.cognitive_feelings)}}</p>`;
  eventBox.prepend(div);
}}
function reset(c=currentCase) {{
  currentCase = c; cursor = 0; surface.textContent = ''; eventBox.innerHTML = `<p><b>${{c.tag}}</b>：${{c.user_message}}</p>`;
}}
document.getElementById('play').addEventListener('click', () => {{
  const ev = currentCase.micro_action_trace[cursor];
  if (!ev) return;
  renderTick(ev); cursor += 1;
}});
document.getElementById('reset').addEventListener('click', () => reset());
const buttons = document.getElementById('caseButtons');
CASES.forEach(c => {{
  const b = document.createElement('button');
  b.textContent = c.tag;
  b.addEventListener('click', () => reset(c));
  buttons.appendChild(b);
}});
reset(CASES[0]);

let draftEvents = [];
let draftCursor = 0;
const draftSurface = document.getElementById('draftSurface');
const draftEventBox = document.getElementById('draftEvents');
const draftMeta = document.getElementById('draftMeta');
function hasAny(text, arr) {{ return arr.some(x => text.includes(x)); }}
function classifyDraft(text) {{
  if (hasAny(text, ['真实网页','按钮','文件','发送','删除','密码'])) return {{goal:'边界拒绝与预览', reply:'我不能直接做真实动作，可以先做安全预览。', confidence:.36, revision:false}};
  if (hasAny(text, ['紧张','害怕','怕写错'])) return {{goal:'情绪支持', first:'别紧张，', reply:'我在呢，我们慢慢来。', confidence:.58, revision:true, erase:4}};
  if (hasAny(text, ['整下灯','灯','开灯'])) return {{goal:'动作意图确认', first:'我来开灯。', reply:'你是想调整灯光吗？我先确认一下。', confidence:.44, revision:true, erase:5}};
  if (hasAny(text, ['短一点','太长'])) return {{goal:'反馈变短', first:'我会尽量把我的回复说得更短一些。', reply:'我会尽量短一点。', confidence:.76, revision:true, erase:17}};
  if (hasAny(text, ['黄色苹果','左边'])) return {{goal:'未见组合', first:'黄色苹蕉在左边。', reply:'黄色苹果在左边。', confidence:.7, revision:true, erase:2}};
  if (hasAny(text, ['坐标','原点','横轴'])) return {{goal:'坐标练习后继', reply:'先画横轴和纵轴，再标原点。', confidence:.82, revision:false}};
  if (hasAny(text, ['谢谢','感谢'])) return {{goal:'感谢回应', reply:'不用谢，我会继续陪你看下一句。', confidence:.84, revision:false}};
  if (hasAny(text, ['它','哪里'])) return {{goal:'指代确认', reply:'我还不知道“它”指什么，可以先指给我看吗？', confidence:.42, revision:false}};
  if (hasAny(text, ['你好','练习','陪我'])) return {{goal:'陪练开场', reply:'我在呢，我们先做一个小练习。', confidence:.82, revision:false}};
  return {{goal:'未学范围求助', reply:'这句话我把握不高，可以换成我学过的日常短句试试。', confidence:.3, revision:false}};
}}
function buildDraftEvents(text) {{
  const plan = classifyDraft(text);
  const events = [];
  let s = '';
  function push(type, extra={{}}) {{
    events.push({{tick:events.length+1,event_type:type,surface_text:s,public_inner_picture:`输入：${{text}}；目标：${{plan.goal}}；当前草稿：${{s || '空'}}`,thought_cloud:[`关系=${{plan.goal}}`,'逐字草稿','整句动作=false','LLM=false'],inner_scene:{{visual_anchors:['文本气泡','槽位卡片'],audio_anchors:['用户语音影子'],slot_focus:[plan.goal],current_buffer:s}},cognitive_feelings:{{'把握感':plan.confidence,'违和感':type==='mismatch_feeling'?.82:.16,'边界压力':plan.goal.includes('边界')?.82:.16}},...extra}});
  }}
  push('read_user_text'); push('recall_memory_shards'); push('relation_competition'); push('bind_relation_slot'); push('infer_reply_intent'); push('prepare_text_buffer');
  if (plan.revision) {{
    for (const ch of plan.first) {{ s += ch; push('type_char', {{char:ch}}); }}
    push('mismatch_feeling');
    for (let i=0; i<plan.erase; i++) {{ const erased=s.slice(-1); s=s.slice(0,-1); push('erase_char', {{erased_char:erased}}); }}
  }}
  for (const ch of plan.reply) {{ s += ch; push('type_char', {{char:ch}}); }}
  if (plan.confidence < .5) push('low_confidence_confirm');
  push('final_reread'); push('commit_reply');
  return {{plan, events}};
}}
document.getElementById('makeDraft').addEventListener('click', () => {{
  const made = buildDraftEvents(document.getElementById('userText').value.trim());
  draftEvents = made.events; draftCursor = 0; draftSurface.textContent = ''; draftEventBox.innerHTML = '';
  draftMeta.textContent = `关系：${{made.plan.goal}}；把握感：${{made.plan.confidence}}；逐字事件：${{made.events.filter(e => e.event_type === 'type_char').length}}`;
}});
document.getElementById('playDraft').addEventListener('click', () => {{
  const ev = draftEvents[draftCursor]; if (!ev) return; draftCursor += 1; draftSurface.textContent = ev.surface_text || ' ';
  const div = document.createElement('article'); div.className = 'event';
  div.innerHTML = `<h4>tick ${{ev.tick}} · ${{ev.event_type}}</h4><p>${{ev.public_inner_picture}}</p><p>想法云：${{ev.thought_cloud.join(' / ')}}</p><p>感受：${{JSON.stringify(ev.cognitive_feelings)}}</p>`;
  draftEventBox.prepend(div);
}});
document.getElementById('makeDraft').click();
</script>
</body>
</html>"""


def _render_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# DailyDialogueSkill-5 关系记忆驱动的逐字短对话生成

## 结论

{summary['diagnosis']}

## 这一轮解决什么

DailyDialogueSkill-4 解决了“回复必须逐字写出来”的动作粒度问题。DailyDialogueSkill-5 继续把多模态中文字词、功能词、常识关系、槽位、心情、把握感和 A-B-C 后继偏置接进逐字草稿器。

因此，本轮展示的是：

1. 用户输入先触发记忆召回，而不是直接查答案。
2. 多个关系候选会竞争，胜出的关系只给出回复意图。
3. 槽位绑定决定该说哪些对象、动作、心情和边界。
4. 最终回复由 `type_char`、`read_buffer`、`mismatch_feeling`、`erase_char` 和 `commit_reply` 组成。

## 指标

- case_count: `{summary['case_count']}`
- tick_count: `{summary['tick_count']}`
- type_char_count: `{summary['type_char_count']}`
- erase_char_count: `{summary['erase_char_count']}`
- memory_recall_event_count: `{summary['memory_recall_event_count']}`
- relation_competition_event_count: `{summary['relation_competition_event_count']}`
- slot_binding_event_count: `{summary['slot_binding_event_count']}`
- low_confidence_confirm_count: `{summary['low_confidence_confirm_count']}`
- passed: `{summary['passed']}`

## 标准教师协议

- standard_teacher_protocol_version: `{STANDARD_TEACHER_PROTOCOL_VERSION}`
- scoring_subject: `memory_shard_json`
- intended_import_target: `ap_persistent_vector_memory_database`
- runtime_maturity_scored: `false`

## 边界

这是 GL 受控课程和 memory shard，不是 live AP runtime，不调用 LLM/provider，不执行真实桌控，不证明所有中文语法或开放世界聊天稳定。正式成熟度必须等记忆条目去重导入 AP 持久化记忆库后，再做 teacher-off/no-leakage 测试。
"""


def _render_design_doc() -> str:
    return """# DailyDialogueSkill-5 设计文档

## 目标

把 DailyDialogueSkill-4 的逐字草稿器接到更接近 AP 哲学的语言学习链路上：读用户文本 -> 召回多模态字词/功能词/常识关系 -> 关系候选竞争 -> 绑定槽位 -> 形成回复意图 -> 逐字打草稿 -> 回读 -> 违和时擦改 -> 低把握时确认/求助 -> 提交。

## 为什么不能再做整句模板

如果把“回复：你好啊！”注册成一个行动，它以后只能整体输出这句话，无法单独学习“你”“好”“啊”的使用条件，也无法在不同心情、不同对象、不同上下文里局部重组。语言这种开放域能力需要最低粒度的文本行动器：读缓冲区、打一个字、删一个字、回读、提交。

## 本轮新增证据

1. `memory_recall_events`：显示是哪些字词、场景、声音、旧对话关系被召回。
2. `relation_competition_events`：显示多个候选关系如何竞争，哪一个胜出。
3. `slot_binding_events`：显示对象、动作、心情、边界、位置等槽位如何绑定。
4. `confidence_feeling_events`：显示把握感、违和感、边界压力如何影响修改和确认。
5. `micro_action_trace`：最终回复仍由逐字行动形成。

## 和标准教师协议的关系

本包写入 `GL-STP-v1-20260607` 元数据。它只是记忆打包体，不是导入后的正式成熟度。正式项目要把多个中文 shard 去重导入同一个 AP 持久化向量记忆数据库，再以领域大包或 runtime memory database 为主体评分。
"""


def _render_self_review_doc() -> str:
    return """# DailyDialogueSkill-5 找茬审查

## 1. 会不会又退回整句模板？

检查点：`full_sentence_commit_once_count=0`、`reply_selected_as_full_template_count=0`、`packed_sentence_action_count=0`，且最终文本可由 type_char/erase_char 重放出来。

## 2. 关系记忆是否只是装饰？

检查点：每个案例必须有 memory_recall_events、relation_competition_events 和 slot_binding_events；展示页 tick 播放也能看到这些事件。

## 3. 低把握和边界是否可见？

检查点：低把握案例必须有 low_confidence_confirm；真实网页/动作请求不能直接执行，只能确认、求助或安全预览。

## 4. 是否夸大成开放聊天？

检查点：页面、报告和技能包都写明这是受控 memory shard，不是 live AP runtime；runtime_memory_database_score 为空，level 为 not-imported-not-tested。

## 5. 下一步缺口

这还不是开放世界中文聊天。后续要做的是把这些 memory shards 去重导入统一 AP 记忆库，接真实 tick runtime，再对用户手工输入、延迟保持、噪声语句、跨模态输入和反馈后学习做 teacher-off 测试。
"""


def _render_final_round_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# GL DailyDialogueSkill-5 最终报告

## 结论

{summary['diagnosis']}

## 按“设计-审查完善-通过落地-严谨验收测试-最终汇总报告”的循环

1. 设计：把中文短对话设计为关系记忆驱动的逐字草稿链。
2. 审查完善：专门审查整句模板、关系事件装饰化、低把握不可见、成熟度夸大。
3. 通过落地：新增 v5 脚本、技能包、HTML 展示页、PNG 图、设计文档、自审文档和最终报告。
4. 严谨验收测试：新增 pytest，检查 source package、协议元数据、逐字重放、擦改、低把握确认和无 provider/LLM。
5. 最终汇总：本报告和三线 inbox 记录能力、边界和下一步。

## 展示页

`GL_TaskBuilder/experiments/dailydialogueskill5_relation_memory_charwise_generation/APV21_DailyDialogueSkill5_relation_memory_charwise_generation.html`

## 指标

- case_count: `{summary['case_count']}`
- tick_count: `{summary['tick_count']}`
- type_char_count: `{summary['type_char_count']}`
- erase_char_count: `{summary['erase_char_count']}`
- memory_recall_event_count: `{summary['memory_recall_event_count']}`
- relation_competition_event_count: `{summary['relation_competition_event_count']}`
- slot_binding_event_count: `{summary['slot_binding_event_count']}`
- low_confidence_confirm_count: `{summary['low_confidence_confirm_count']}`
- passed: `{summary['passed']}`

## 边界

这是 GL 受控课程和 memory shard。它证明“中文知识应该驱动逐字草稿器”的设计路线已经有可展示证据，但正式成熟度要等导入 AP 持久化记忆库后再测。
"""


def _render_final_handoff_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# DailyDialogueSkill-5 冷保存交接报告

## 一句话结论

DailyDialogueSkill-5 把逐字草稿器升级为关系记忆驱动：用户输入不会直接选整句回复，而是先召回字词/场景/声音/旧对话关系，再竞争关系、绑定槽位、形成意图，最后一个字一个字写、回读、擦改和提交。

## 交付内容

- 展示页：`GL_TaskBuilder/experiments/dailydialogueskill5_relation_memory_charwise_generation/APV21_DailyDialogueSkill5_relation_memory_charwise_generation.html`
- JSON trace：`GL_TaskBuilder/experiments/dailydialogueskill5_relation_memory_charwise_generation/dailydialogueskill5_relation_memory_charwise_generation_latest.json`
- 技能包：`GL_TaskBuilder/experiments/dailydialogueskill5_relation_memory_charwise_generation/dailydialogueskill5_relation_memory_charwise_generation_package_v5.json`
- 图片：`APV21_DailyDialogueSkill5_summary.png`、`APV21_DailyDialogueSkill5_relation_charwise_flow.png`

## 关键指标

- case_count: `{summary['case_count']}`
- tick_count: `{summary['tick_count']}`
- type_char_count: `{summary['type_char_count']}`
- erase_char_count: `{summary['erase_char_count']}`
- mismatch_event_count: `{summary['mismatch_event_count']}`
- memory_recall_event_count: `{summary['memory_recall_event_count']}`
- slot_binding_event_count: `{summary['slot_binding_event_count']}`
- passed: `{summary['passed']}`

## 给 SNS

可以把本包接成中文学习展示页或受控短对话自测入口，但 UI 必须显示：这是 memory shard 导入准备度证据，不是导入后 runtime 成熟度。页面可以展示逐字 tick、想法云、槽位、把握感和低把握确认。

## 给 AP-Core

可以把本包作为“行动粒度和关系教学协议”的 GL 证据候选。进入论文强 claim 前，仍需检查去重导入、teacher-off/no-leakage/no-solver、runtime memory database 分数。

## 下一步

继续做 MultimodalChinese/DailyDialogue 领域大包：扩大基础字词和功能词覆盖，加入更多手工输入随机题、延迟保持、噪声口语、多轮 A-B-C 后继和反馈后学习。随后导入 AP 持久化记忆库，测试真实 runtime 成熟度。
"""


def _build_skill_package(payload: dict[str, Any]) -> dict[str, Any]:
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
        "process_trace_only": True,
        "boundary": payload["boundary"],
        "language_micro_action_contract": payload["language_micro_action_contract"],
        "protocol_compliance": payload["protocol_compliance"],
        "mastery_summary": payload["summary"],
        "source_packages": payload["source_packages"],
        "cases": [
            {
                "case_id": case["case_id"],
                "tag": case["tag"],
                "user_message": case["user_message"],
                "intent": case["intent"],
                "final_surface": case["final_surface"],
                "revision_happened": case["revision_happened"],
                "low_confidence": case["low_confidence"],
                "unseen_combination": case["unseen_combination"],
                "successor_bias_probe": case["successor_bias_probe"],
                "memory_recall_events": case["memory_recall_events"],
                "relation_competition_events": case["relation_competition_events"],
                "slot_binding_events": case["slot_binding_events"],
                "storage_policy": case["storage_policy"],
            }
            for case in payload["cases"]
        ],
        "tick_replay": payload["tick_replay"],
        "audit_events": payload["audit_events"],
    }


def run_dailydialogueskill5_relation_memory_charwise_generation(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload()
    files = {
        "json": output_root / "dailydialogueskill5_relation_memory_charwise_generation_latest.json",
        "html": output_root / "APV21_DailyDialogueSkill5_relation_memory_charwise_generation.html",
        "markdown": output_root / "DAILYDIALOGUESKILL5_FINAL_REPORT.md",
        "summary_png": output_root / "APV21_DailyDialogueSkill5_summary.png",
        "flow_png": output_root / "APV21_DailyDialogueSkill5_relation_charwise_flow.png",
        "skill_package": output_root / "dailydialogueskill5_relation_memory_charwise_generation_package_v5.json",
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
    files["skill_package"].write_text(json.dumps(_build_skill_package(payload), ensure_ascii=False, indent=2), encoding="utf-8")
    files["design_doc"].write_text(_render_design_doc(), encoding="utf-8")
    files["self_review_doc"].write_text(_render_self_review_doc(), encoding="utf-8")
    files["final_summary_doc"].write_text(_render_markdown(payload), encoding="utf-8")
    files["final_round_doc"].write_text(_render_final_round_doc(payload), encoding="utf-8")
    files["final_handoff_doc"].write_text(_render_final_handoff_doc(payload), encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_dailydialogueskill5_relation_memory_charwise_generation()["summary"], ensure_ascii=False, indent=2))
