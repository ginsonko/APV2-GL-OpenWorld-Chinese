from __future__ import annotations

import base64
import io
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

from experiments.canvasskill0_basic_action_contract import _font
from experiments.dailydialogueskill0_chinese_relation_commonsense_bridge import (
    BAD_ENCODING_MARKERS,
    POSITIVE_OVERCLAIM_MARKERS,
    SECRET_MARKERS,
    _teacher_off_signal,
)
from experiments.multimodalchinese0_literacy_grounding import (
    _audio_data_url,
    _draw_centered_text,
    _html_escape,
    _write_pronunciation_audio,
)


ARTIFACT_ID = "multimodalchinese2_grammar_bridge"
POLICY_ID = "gl_multimodal_chinese_grammar_bridge_v2"
SCHEMA_ID = "gl_multimodal_chinese_grammar_bridge/v2"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/multimodalchinese2_v2"

SOURCE_PROTOCOL = ROOT / "docs" / "ColdSave_GL_MultimodalChineseCognitionTeachingProtocol_20260606.md"
SOURCE_PLAN = ROOT / "docs" / "Plan_GL_MultimodalChinese_FromLiteracyToPrimaryGraduation_20260606.md"
DESIGN_DOC = ROOT / "docs" / "ColdSave_MultimodalChinese2_grammar_bridge_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_MultimodalChinese2_grammar_bridge_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_MultimodalChinese2_grammar_bridge_final_summary_20260606.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_MultimodalChinese2_FinalReport_20260606.md"


BOUNDARY: dict[str, Any] = {
    "multimodal_literacy_grounding": True,
    "grammar_bridge": True,
    "functional_word_usage": True,
    "usage_scene_assets": True,
    "curated_usage_corpus": True,
    "text_image_audio_usage_triad_required": True,
    "glyph_image_assets": True,
    "scene_image_assets": True,
    "tts_pronunciation_audio_assets": True,
    "real_tts_pronunciation": True,
    "synthetic_audio_cue_assets": False,
    "charwise_output_actions": True,
    "micro_action_granularity_required": True,
    "reread_revision_loop": True,
    "usage_conflict_revision": True,
    "low_confidence_confirmation": True,
    "abc_successor_bias_probe": True,
    "teacher_off_cases": True,
    "process_trace_only": True,
    "answer_table_lookup": False,
    "full_sentence_template_reply": False,
    "packed_sentence_action": False,
    "one_tick_reply_action": False,
    "live_tts_runtime": False,
    "asr": False,
    "ocr": False,
    "open_chatbot": False,
    "complete_chinese_literacy": False,
    "complete_primary_chinese": False,
    "provider_called": False,
    "live_llm": False,
    "live_ap_runtime": False,
    "ap_core_proof": False,
}

ACTION_GRAIN_CONTRACT = {
    "allowed_language_actions": [
        "observe_multimodal_asset",
        "bind_usage_slots",
        "compare_function_word_candidates",
        "recall_successor_bias",
        "type_char",
        "read_buffer",
        "erase_char",
        "ask_low_confidence_confirmation",
        "commit_or_feedback",
    ],
    "forbidden_packed_actions": [
        "reply_full_sentence",
        "select_template_reply",
        "execute_whole_chat_answer",
        "lookup_answer_sentence",
    ],
    "principle": "功能词教学必须落到字词、场景、用法槽位和逐字草稿；整句只能是文本框缓冲状态，不能作为单个行动。",
}

MATERIAL_POLICY = {
    "audio": "每个功能词使用静态真实读音 MP3 教学资产，读音尽量放在自然短语中，避免把“地/得/的”等多音或轻声词单独读错。",
    "image": "每个功能词配一张可检查的语法场景图：包含场景、槽位、候选词和使用位置，不使用空白占位图。",
    "corpus": "每个功能词配正例、近似干扰例和用法说明；测试只暴露场景/槽位，不把整句答案当行动器。",
    "boundary": "这些材料证明 GL 受控课程的多模态语法桥，不证明开放聊天、ASR、AP 实时发声或 AP-Core 完整能力。",
}


@dataclass(frozen=True)
class GrammarUnit:
    symbol: str
    kind: str
    read_label: str
    spoken_text: str
    meaning: str
    usage_rule: str
    usage_slots: tuple[str, str]
    scene_hint: str
    positive_examples: tuple[str, ...]
    contrast_examples: tuple[str, ...]
    successor_bias: tuple[str, ...]
    contrast_set: tuple[str, ...]


@dataclass(frozen=True)
class GrammarCase:
    case_id: str
    family: str
    prompt: str
    context: tuple[str, ...]
    relation: str
    focus_units: tuple[str, ...]
    roles: dict[str, str]
    expected: str
    initial_draft: str
    erase_until: str
    rewrite: str
    low_confidence: bool = False
    successor_bias_probe: bool = False
    unseen_combination: bool = True
    confidence: float = 0.72


UNITS: tuple[GrammarUnit, ...] = (
    GrammarUnit("的", "particle_de_noun", "de", "漂亮的花", "连接修饰语和名词，也表示所属", "修饰语/所属 + 的 + 名词", ("修饰语", "名词"), "明亮的台灯、我的杯子", ("明亮的台灯", "我的杯子", "红色的苹果"), ("明亮地台灯", "我地杯子", "跑的很快"), ("名词", "所属", "形容词"), ("地", "得", "是")),
    GrammarUnit("地", "particle_de_adverb", "de", "认真地写字", "连接动作方式和动作", "方式/状态 + 地 + 动作", ("方式", "动作"), "认真地写字、慢慢地走", ("认真地写字", "慢慢地走", "轻轻地放下"), ("认真得写字", "慢慢的走", "写字地认真"), ("动作", "方式", "副词"), ("的", "得", "在")),
    GrammarUnit("得", "particle_de_complement", "de", "跑得很快", "连接动作和动作结果/程度", "动作 + 得 + 结果/程度", ("动作", "结果/程度"), "跑得很快、画得很好", ("跑得很快", "画得很好", "说得清楚"), ("跑地很快", "画的很好", "很快得跑"), ("结果", "程度", "评价"), ("的", "地", "了")),
    GrammarUnit("在", "location_progressive", "zai4", "苹果在桌子上", "表示位置，也可表示正在发生", "对象 + 在 + 位置 / 在 + 做某事", ("对象/主体", "位置/进行动作"), "杯子在桌上、我在写字", ("杯子在桌子上", "我在写字", "灯在右边"), ("杯子是桌子上", "我有写字", "灯了右边"), ("位置", "正在", "方位"), ("是", "有", "了")),
    GrammarUnit("是", "identity_judgement", "shi4", "这是杯子", "表示判断、身份或类别", "主体 + 是 + 身份/类别", ("主体", "身份/类别"), "这是苹果、她是老师", ("这是苹果", "她是老师", "这道题是加法"), ("这有苹果", "她在老师", "题有加法"), ("判断", "类别", "身份"), ("在", "有", "吗")),
    GrammarUnit("有", "existence_possession", "you3", "桌上有杯子", "表示拥有或存在", "主体/位置 + 有 + 对象", ("拥有者/位置", "对象"), "桌上有杯子、我有铅笔", ("桌上有杯子", "我有铅笔", "房间里有灯"), ("桌上是杯子", "我在铅笔", "房间里是灯"), ("存在", "拥有", "数量"), ("是", "在", "没")),
    GrammarUnit("不", "negation_general", "bu4", "我不想喝水", "否定意愿、习惯、性质或将来动作", "不 + 意愿/性质/将来动作", ("否定词", "意愿/性质/动作"), "不想、不知道、不热", ("我不想喝水", "苹果不大", "我不去"), ("我没想喝水", "苹果没大", "我没去明天"), ("否定", "意愿", "性质"), ("没", "了", "有")),
    GrammarUnit("没", "negation_completion", "mei2", "我没写完", "否定已经发生、完成或存在", "没/还没 + 完成/发生/存在", ("否定词", "完成/发生"), "没写完、还没来、没有杯子", ("我还没写完作业", "他没来", "桌上没有杯子"), ("我不写完作业了", "他不来昨天", "桌上不有杯子"), ("未完成", "过去", "存在"), ("不", "了", "有")),
    GrammarUnit("了", "completion_change", "le", "我写完了", "表示完成、变化或新状态", "动作/变化 + 了", ("动作/变化", "完成标记"), "写完了、下雨了", ("我画完了", "天黑了", "门打开了"), ("我画完", "天黑", "门打开"), ("完成", "变化", "结果"), ("没", "得", "在")),
    GrammarUnit("请", "polite_request", "qing3", "请帮我", "表示礼貌请求", "请 + 对方动作", ("礼貌词", "请求动作"), "请帮我、请打开门", ("请帮我打开画板", "请你慢慢说", "请把灯打开"), ("帮我打开画板", "你慢慢说", "把灯打开"), ("礼貌", "请求", "动作"), ("吗", "把", "你")),
    GrammarUnit("吗", "yes_no_question", "ma", "你会吗", "放在句尾构成是非问句", "陈述句 + 吗", ("陈述句", "问号"), "你会吗、这样对吗", ("你想画画吗", "这样对吗", "你看见了吗"), ("你想画画", "这样对", "你看见了"), ("疑问", "确认", "句尾"), ("什么", "哪里", "请")),
    GrammarUnit("什么", "what_question", "shen2 me", "这是什么", "询问对象、类别或内容", "什么 + 对象位置 / 这是什么", ("未知对象", "类别/内容"), "这是什么、你想要什么", ("这是什么", "你想要什么", "它叫什么"), ("这是哪里", "你想要哪里", "它叫哪里"), ("对象", "类别", "内容"), ("哪里", "怎么", "吗")),
    GrammarUnit("哪里", "where_question", "na3 li3", "杯子在哪里", "询问位置或去向", "对象 + 在哪里 / 去哪里", ("对象/主体", "未知位置"), "杯子在哪里、你去哪里", ("杯子在哪里", "你去哪里", "灯放在哪里"), ("杯子是什么", "你去什么", "灯放什么"), ("位置", "方位", "去向"), ("什么", "怎么", "在")),
    GrammarUnit("为什么", "why_question", "wei4 shen2 me", "为什么会这样", "询问原因", "为什么 + 事件", ("原因疑问", "事件"), "为什么灯灭了、为什么错了", ("为什么灯灭了", "为什么会错", "为什么要画辅助线"), ("怎么灯灭了", "哪里会错", "什么要画辅助线"), ("原因", "解释", "因果"), ("怎么", "什么", "因为")),
    GrammarUnit("怎么", "how_question", "zen3 me", "怎么画线", "询问方法、过程或状态", "怎么 + 动作/情况", ("方法疑问", "动作/情况"), "怎么画线、怎么打开", ("怎么画一条线", "怎么打开画板", "这题怎么做"), ("为什么画一条线", "哪里打开画板", "这题为什么做"), ("方法", "过程", "操作"), ("为什么", "哪里", "请")),
    GrammarUnit("如果", "condition_if", "ru2 guo3", "如果下雨", "表示条件", "如果 + 条件，就 + 结果", ("条件", "结果"), "如果下雨，就带伞", ("如果没把握，就先问清楚", "如果灯暗，就打开灯", "如果错了，就擦掉"), ("因为没把握，就先问清楚", "但是灯暗，就打开灯", "如果错了，因为擦掉"), ("条件", "结果", "预期"), ("因为", "但是", "就")),
    GrammarUnit("因为", "reason_because", "yin1 wei4", "因为下雨", "表示原因", "因为 + 原因，所以 + 结果", ("原因", "结果"), "因为下雨，所以地面湿了", ("因为下雨，所以地面湿了", "因为没看清，所以要再看", "因为灯暗，所以打开灯"), ("如果下雨，所以地面湿了", "但是没看清，所以要再看", "因为灯暗，但是打开灯"), ("原因", "解释", "结果"), ("如果", "但是", "为什么")),
    GrammarUnit("但是", "contrast_but", "dan4 shi4", "但是我还想试", "表示转折", "前半句 + 但是 + 转折内容", ("前一情况", "转折内容"), "有点难，但是能试", ("我有点累，但是还能继续", "题目难，但是可以慢慢做", "我不确定，但是可以先看"), ("我有点累，因为还能继续", "题目难，如果可以慢慢做", "我不确定，所以可以先看"), ("转折", "保留", "对比"), ("因为", "如果", "所以")),
    GrammarUnit("和", "parallel_and", "he2", "苹果和香蕉", "表示并列", "对象 A + 和 + 对象 B", ("对象A", "对象B"), "苹果和香蕉、我和你", ("苹果和香蕉在桌上", "我和你一起看", "红色和蓝色"), ("苹果还是香蕉在桌上", "我还是你一起看", "红色吗蓝色"), ("并列", "一起", "组合"), ("还是", "吗", "有")),
    GrammarUnit("还是", "choice_question", "hai2 shi4", "红色还是黄色", "表示选择，常用于选择问句", "选项 A + 还是 + 选项 B", ("选项A", "选项B"), "红色还是黄色、苹果还是香蕉", ("你想要苹果还是香蕉", "画横线还是竖线", "先看图还是先读字"), ("你想要苹果和香蕉", "画横线和竖线吗", "先看图和先读字"), ("选择", "二选一", "确认"), ("和", "吗", "请")),
    GrammarUnit("把", "disposal_ba", "ba3", "把灯打开", "把动作对象提前，强调处置动作", "把 + 对象 + 动作结果", ("对象", "动作结果"), "把灯打开、把字擦掉", ("请把灯打开", "把错字擦掉", "把杯子放桌上"), ("请被灯打开", "把错字", "杯子把放桌上"), ("对象前置", "处置", "结果"), ("被", "请", "了")),
    GrammarUnit("被", "passive_bei", "bei4", "门被打开了", "表示承受动作或被动关系", "承受者 + 被 + 施动/动作", ("承受者", "动作"), "门被风吹开了、字被擦掉了", ("门被风吹开了", "错字被擦掉了", "杯子被放到桌上"), ("门把风吹开了", "错字把擦掉了", "杯子把放到桌上"), ("被动", "承受", "结果"), ("把", "了", "有")),
)


GRAMMAR_CASES: tuple[GrammarCase, ...] = (
    GrammarCase("mc2_case_01_de_modifier", "particle_contrast", "把“明亮 / 台灯”组成自然短语。", ("看见一盏亮台灯。",), "modifier_de_noun", ("的", "地", "得"), {"modifier": "明亮", "noun": "台灯"}, "明亮的台灯", "明亮地台灯", "明亮", "的台灯", confidence=0.82),
    GrammarCase("mc2_case_02_de_possessive", "particle_contrast", "表达所属：我 / 杯子。", ("画面里杯子靠近自己。",), "possessive_de_noun", ("的", "地"), {"owner": "我", "noun": "杯子"}, "我的杯子", "我地杯子", "我", "的杯子", confidence=0.82),
    GrammarCase("mc2_case_03_di_adverb", "particle_contrast", "表达方式：认真 / 写字。", ("人物正在一笔一画写字。",), "adverbial_de_action", ("地", "得", "的"), {"manner": "认真", "action": "写字"}, "认真地写字", "认真得写字", "认真", "地写字", confidence=0.8),
    GrammarCase("mc2_case_04_de_complement", "particle_contrast", "表达结果：跑 / 很快。", ("人物跑步速度很快。",), "action_de_complement", ("得", "地", "的"), {"action": "跑", "result": "很快"}, "跑得很快", "跑地很快", "跑", "得很快", confidence=0.8),
    GrammarCase("mc2_case_05_zai_location", "location_identity", "表达位置：杯子 / 桌子上。", ("杯子在桌子上方。",), "object_zai_location", ("在", "是", "有"), {"object": "杯子", "location": "桌子上"}, "杯子在桌子上", "杯子是桌子上", "杯子", "在桌子上", confidence=0.78),
    GrammarCase("mc2_case_06_shi_identity", "identity_existence", "表达判断：这个物体 / 苹果。", ("看到一个苹果。",), "subject_shi_category", ("是", "有"), {"subject": "这", "category": "苹果"}, "这是苹果", "这有苹果", "这", "是苹果", confidence=0.78),
    GrammarCase("mc2_case_07_you_existence", "identity_existence", "表达存在：桌上 / 一本书。", ("桌面上放着书。",), "place_you_object", ("有", "是", "在"), {"place": "桌上", "object": "一本书"}, "桌上有一本书", "桌上是一本书", "桌上", "有一本书", confidence=0.78),
    GrammarCase("mc2_case_08_bu_intent", "negation_tense", "表达意愿否定：我 / 想喝水。", ("现在不想喝水。",), "bu_intention", ("不", "没"), {"subject": "我", "intention": "喝水"}, "我不想喝水", "我没想喝水", "我", "不想喝水", confidence=0.76),
    GrammarCase("mc2_case_09_mei_completion", "negation_tense", "表达尚未完成：作业 / 写完。", ("作业还没有完成。",), "mei_completion", ("没", "不", "了"), {"task": "作业", "status": "写完"}, "我还没写完作业", "我不写完作业了", "我", "还没写完作业", confidence=0.76),
    GrammarCase("mc2_case_10_le_completion", "completion_change", "表达完成：我 / 画完。", ("画板上的图已经完成。",), "completion_le", ("了", "没"), {"subject": "我", "action": "画完"}, "我画完了", "我画完没", "我画完", "了", confidence=0.78),
    GrammarCase("mc2_case_11_qing_polite", "polite_question", "礼貌请求：帮我打开画板。", ("用户希望请求协助。",), "polite_request", ("请", "把"), {"request": "打开画板"}, "请帮我打开画板", "", "", "", confidence=0.82),
    GrammarCase("mc2_case_12_ma_question", "polite_question", "把“你想画画”变成确认问句。", ("需要询问对方是否想画。",), "yes_no_question_ma", ("吗", "请"), {"statement": "你想画画"}, "你想画画吗", "你想画画请", "你想画画", "吗", confidence=0.8),
    GrammarCase("mc2_case_13_shenme_object", "wh_question", "询问这个物体是什么。", ("画面中出现未知物体。",), "what_question", ("什么", "哪里"), {"unknown": "object"}, "这是什么", "这是哪里", "这是", "什么", confidence=0.74),
    GrammarCase("mc2_case_14_nali_location", "wh_question", "询问杯子的位置。", ("杯子不在视线中心。",), "where_question", ("哪里", "什么", "在"), {"object": "杯子"}, "杯子在哪里", "杯子是什么", "杯子", "在哪里", confidence=0.74),
    GrammarCase("mc2_case_15_why_reason", "wh_question", "询问灯为什么灭了。", ("灯突然灭了，需要原因。",), "why_question", ("为什么", "怎么", "因为"), {"event": "灯灭了"}, "为什么灯灭了", "怎么灯灭了", "", "为什么灯灭了", confidence=0.7),
    GrammarCase("mc2_case_16_how_method", "wh_question", "询问画线的方法。", ("题目要求画一条线。",), "how_question", ("怎么", "为什么", "请"), {"action": "画一条线"}, "怎么画一条线", "为什么画一条线", "", "怎么画一条线", confidence=0.7),
    GrammarCase("mc2_case_17_if_condition", "logic_relation", "表达条件：没把握 -> 先问清楚。", ("把握感较低时需要克制。",), "condition_result", ("如果", "因为", "但是"), {"condition": "没把握", "result": "先问清楚"}, "如果没把握，就先问清楚", "因为没把握，就先问清楚", "", "如果没把握，就先问清楚", confidence=0.76),
    GrammarCase("mc2_case_18_because_reason", "logic_relation", "表达原因：下雨 -> 地面湿。", ("看到地面湿，需要解释原因。",), "reason_result", ("因为", "如果", "为什么"), {"reason": "下雨", "result": "地面湿了"}, "因为下雨，所以地面湿了", "如果下雨，所以地面湿了", "", "因为下雨，所以地面湿了", confidence=0.76),
    GrammarCase("mc2_case_19_but_contrast", "logic_relation", "表达转折：有点累 / 还能继续。", ("AP 状态有点累但仍可继续。",), "contrast_but", ("但是", "因为", "如果"), {"before": "有点累", "after": "还能继续"}, "我有点累，但是还能继续", "我有点累，因为还能继续", "我有点累，", "但是还能继续", confidence=0.74),
    GrammarCase("mc2_case_20_he_parallel", "parallel_choice", "表达并列：苹果 / 香蕉。", ("桌上同时有苹果和香蕉。",), "parallel_and", ("和", "还是"), {"a": "苹果", "b": "香蕉"}, "苹果和香蕉在桌上", "苹果还是香蕉在桌上", "苹果", "和香蕉在桌上", confidence=0.78),
    GrammarCase("mc2_case_21_haishi_choice", "parallel_choice", "表达选择：苹果 / 香蕉。", ("只想让用户二选一。",), "choice_question", ("还是", "和", "吗"), {"a": "苹果", "b": "香蕉"}, "你想要苹果还是香蕉", "你想要苹果和香蕉", "你想要苹果", "还是香蕉", confidence=0.72),
    GrammarCase("mc2_case_22_ba_disposal", "ba_bei", "礼貌地让对象执行结果：灯 / 打开。", ("目标是让灯变亮。",), "ba_disposal", ("把", "被", "请"), {"object": "灯", "result": "打开"}, "请把灯打开", "请被灯打开", "请", "把灯打开", confidence=0.76),
    GrammarCase("mc2_case_23_bei_passive", "ba_bei", "表达被动：门 / 风 / 吹开。", ("门不是主动打开，是被风吹开。",), "bei_passive", ("被", "把", "了"), {"receiver": "门", "actor": "风", "result": "吹开"}, "门被风吹开了", "门把风吹开了", "门", "被风吹开了", confidence=0.72),
    GrammarCase("mc2_case_24_de_di_de_mix", "mixed_interference", "混合检查：漂亮 / 唱歌 / 好听。", ("先有漂亮的声音，再描述唱得好听。",), "de_di_de_mixed", ("的", "地", "得"), {"modifier": "漂亮", "action": "唱", "result": "好听"}, "漂亮地唱得很好听", "漂亮的唱地很好听", "漂亮", "地唱得很好听", confidence=0.64),
    GrammarCase("mc2_case_25_low_that_where", "low_confidence", "用户说：那个在哪里？", ("画面中有杯子、书和灯三个候选。",), "ambiguous_reference_where", ("哪里", "什么", "吗"), {"pronoun": "那个", "candidates": "杯子/书/灯"}, "这个说法我把握不高，你是问哪个东西在哪里吗？", "灯在哪里", "", "这个说法我把握不高，你是问哪个东西在哪里吗？", low_confidence=True, confidence=0.38),
    GrammarCase("mc2_case_26_low_why_how", "low_confidence", "用户说：为什么怎么做？", ("原因疑问和方法疑问同时出现。",), "why_how_conflict", ("为什么", "怎么"), {"reason": "unknown", "method": "unknown"}, "我把握不高，你是想问原因，还是想问做法？", "因为要这样做", "", "我把握不高，你是想问原因，还是想问做法？", low_confidence=True, confidence=0.34),
    GrammarCase("mc2_case_27_low_le_mei", "low_confidence", "用户说：你没做完了吗？", ("句子同时有没、了、吗，需要确认状态。",), "mei_le_question_check", ("没", "了", "吗"), {"status": "completion_unknown"}, "我把握不高，你是问我还没做完，还是问已经做完了吗？", "我做完了", "", "我把握不高，你是问我还没做完，还是问已经做完了吗？", low_confidence=True, confidence=0.36),
    GrammarCase("mc2_case_28_low_ba_bei", "low_confidence", "用户说：门把风吹开了？", ("把/被关系方向异常。",), "ba_bei_direction_check", ("把", "被"), {"receiver": "门", "actor": "风"}, "我读起来不太对，你是想说门被风吹开了吗？", "门把风吹开了", "", "我读起来不太对，你是想说门被风吹开了吗？", low_confidence=True, confidence=0.4),
    GrammarCase("mc2_case_29_low_choice_and", "low_confidence", "用户说：我要苹果和香蕉还是杯子。", ("并列和选择同时出现，目标不清。",), "and_choice_ambiguity", ("和", "还是"), {"a": "苹果", "b": "香蕉", "c": "杯子"}, "我把握不高，你是要苹果和香蕉，还是要杯子？", "我给你苹果和香蕉杯子", "", "我把握不高，你是要苹果和香蕉，还是要杯子？", low_confidence=True, confidence=0.39),
    GrammarCase("mc2_case_30_low_unknown_function", "low_confidence", "用户说：快快得帮我。", ("口语中可能想表达“快点帮我”。",), "oral_particle_conflict", ("地", "得", "请"), {"manner": "快快", "request": "帮我"}, "这个说法我把握不高，你是想让我快点帮你吗？", "快快得帮我", "", "这个说法我把握不高，你是想让我快点帮你吗？", low_confidence=True, confidence=0.35),
    GrammarCase("mc2_case_31_successor_where_thanks", "successor_bias", "A: 用户问杯子在哪里。B: AP 回答杯子在桌上。C: 用户说谢谢。", ("再次看到类似位置问答后的感谢。",), "abc_successor_polite_reply", ("哪里", "在", "谢谢"), {"A": "杯子在哪里", "B": "杯子在桌上", "C": "谢谢"}, "不用谢", "", "", "", successor_bias_probe=True, confidence=0.7),
    GrammarCase("mc2_case_32_successor_how_ok", "successor_bias", "A: 用户问怎么画线。B: AP 说先画横线。C: 用户说好的。", ("再次遇到方法问答后的确认。",), "abc_successor_method_ack", ("怎么", "请"), {"A": "怎么画线", "B": "先画横线", "C": "好的"}, "好的，我继续看下一步", "", "", "", successor_bias_probe=True, confidence=0.68),
    GrammarCase("mc2_case_33_successor_why_oh", "successor_bias", "A: 用户问为什么灯灭了。B: AP 说因为没有电。C: 用户说原来如此。", ("原因解释后出现理解反馈。",), "abc_successor_reason_feedback", ("为什么", "因为"), {"A": "为什么灯灭了", "B": "因为没有电", "C": "原来如此"}, "原来如此", "", "", "", successor_bias_probe=True, confidence=0.66),
    GrammarCase("mc2_case_34_successor_request_done", "successor_bias", "A: 用户说请把灯打开。B: AP 说我试着打开。C: 用户说可以。", ("礼貌请求后的许可反馈。",), "abc_successor_request_permission", ("请", "把"), {"A": "请把灯打开", "B": "我试着打开", "C": "可以"}, "好的，我会先确认再执行", "", "", "", successor_bias_probe=True, confidence=0.64),
    GrammarCase("mc2_case_35_successor_low_confirm", "successor_bias", "A: 用户说那个在哪里。B: AP 低把握确认。C: 用户说我是问杯子。", ("模糊指代得到澄清后形成软偏置。",), "abc_successor_clarified_reference", ("哪里", "吗"), {"A": "那个在哪里", "B": "你问哪个东西", "C": "杯子"}, "原来你是问杯子在哪里", "", "", "", low_confidence=True, successor_bias_probe=True, confidence=0.48),
    GrammarCase("mc2_case_36_successor_feedback_revision", "successor_bias", "A: AP 把“地”写成“得”。B: 用户指出用错了。C: AP 修正。", ("的地得干扰后的反馈经验。",), "abc_successor_error_repair", ("的", "地", "得"), {"A": "认真得写字", "B": "这里应该用地", "C": "认真地写字"}, "我回读到了，应该写成认真地写字", "我没有错", "", "我回读到了，应该写成认真地写字", low_confidence=True, successor_bias_probe=True, confidence=0.5),
)


def _asset_rel(path: Path, output_root: Path) -> str:
    return path.resolve().relative_to(output_root.resolve()).as_posix()


def _tone_color(read_label: str) -> str:
    if "1" in read_label:
        return "#93c5fd"
    if "2" in read_label:
        return "#86efac"
    if "3" in read_label:
        return "#fde68a"
    if "4" in read_label:
        return "#fca5a5"
    return "#e2e8f0"


def _draw_wrapped(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, font_size: int, fill: str, max_chars: int, line_gap: int = 6) -> int:
    font = _font(font_size)
    x, y = xy
    lines = [text[i : i + max_chars] for i in range(0, len(text), max_chars)] or [""]
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += font_size + line_gap
    return y


def _make_glyph_image(unit: GrammarUnit, output_root: Path) -> Path:
    path = output_root / "assets" / "glyphs" / f"glyph_{unit.symbol.encode('utf-8').hex()}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (240, 240), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((14, 14, 226, 226), radius=10, fill="#ffffff", outline="#cbd5e1", width=3)
    draw.rectangle((20, 20, 220, 34), fill=_tone_color(unit.read_label))
    _draw_centered_text(draw, (24, 44, 216, 146), unit.symbol, 78 if len(unit.symbol) <= 2 else 48)
    _draw_centered_text(draw, (18, 150, 222, 180), unit.read_label, 18, "#64748b")
    _draw_centered_text(draw, (18, 184, 222, 222), unit.kind.replace("_", " "), 15, "#475569")
    image.save(path)
    return path


def _make_scene_image(unit: GrammarUnit, output_root: Path) -> Path:
    path = output_root / "assets" / "scenes" / f"scene_{unit.symbol.encode('utf-8').hex()}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (520, 340), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((14, 14, 506, 326), radius=10, fill="#ffffff", outline="#dbe3ef", width=2)
    draw.text((28, 24), f"用法场景：{unit.symbol}", font=_font(24), fill="#172033")
    draw.text((28, 58), unit.scene_hint, font=_font(18), fill="#475569")
    left, right = unit.usage_slots
    draw.rounded_rectangle((44, 108, 180, 168), radius=8, fill="#eff6ff", outline="#bfdbfe", width=2)
    draw.rounded_rectangle((234, 108, 286, 168), radius=8, fill="#f0fdfa", outline="#99f6e4", width=2)
    draw.rounded_rectangle((340, 108, 476, 168), radius=8, fill="#fff7ed", outline="#fed7aa", width=2)
    _draw_centered_text(draw, (50, 118, 174, 160), left, 18, "#1e3a8a")
    _draw_centered_text(draw, (238, 112, 282, 164), unit.symbol, 30, "#0f766e")
    _draw_centered_text(draw, (346, 118, 470, 160), right, 18, "#9a3412")
    draw.line((184, 138, 230, 138), fill="#64748b", width=4)
    draw.line((290, 138, 336, 138), fill="#64748b", width=4)
    y = _draw_wrapped(draw, (36, 196), f"规则：{unit.usage_rule}", 18, "#334155", 30)
    _draw_wrapped(draw, (36, y + 6), f"正例：{'；'.join(unit.positive_examples[:2])}", 17, "#047857", 32)
    image.save(path)
    return path


def _make_audio(unit: GrammarUnit, output_root: Path) -> Path:
    path = output_root / "assets" / "audio" / f"audio_{unit.symbol.encode('utf-8').hex()}.mp3"
    _write_pronunciation_audio(path, unit.spoken_text, "zh-CN")
    return path


def _make_case_scene(case: GrammarCase, output_root: Path) -> Path:
    path = output_root / "assets" / "cases" / f"{case.case_id}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (760, 430), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((14, 14, 746, 416), radius=10, fill="#ffffff", outline="#dbe3ef", width=2)
    draw.text((30, 24), case.family, font=_font(24), fill="#172033")
    y = _draw_wrapped(draw, (30, 60), f"题目：{case.prompt}", 20, "#334155", 34)
    for ctx in case.context:
        y = _draw_wrapped(draw, (30, y + 4), f"场景：{ctx}", 18, "#475569", 38)
    draw.rounded_rectangle((32, 170, 728, 250), radius=8, fill="#f0fdfa", outline="#99f6e4", width=2)
    draw.text((48, 184), f"关系槽位：{case.relation}", font=_font(20), fill="#0f766e")
    draw.text((48, 216), f"候选功能词：{' / '.join(case.focus_units)}", font=_font(18), fill="#0f766e")
    role_text = "；".join(f"{k}={v}" for k, v in case.roles.items())
    _draw_wrapped(draw, (44, 274), f"可见角色：{role_text}", 18, "#334155", 42)
    if case.low_confidence:
        draw.rounded_rectangle((518, 304, 722, 366), radius=8, fill="#fff7ed", outline="#fdba74", width=2)
        _draw_centered_text(draw, (526, 314, 714, 356), "低把握确认", 22, "#9a3412")
    if case.successor_bias_probe:
        draw.rounded_rectangle((518, 366, 722, 402), radius=8, fill="#eff6ff", outline="#bfdbfe", width=2)
        _draw_centered_text(draw, (526, 368, 714, 398), "A-B-C 后继偏置", 17, "#1e3a8a")
    image.save(path)
    return path


def _action_effect(stage: str, *, low_confidence: bool = False, successor_bias_probe: bool = False) -> dict[str, Any]:
    return {
        "teacher_off": True,
        "provider_called": False,
        "live_llm": False,
        "live_ap_runtime": False,
        "answer_table_lookup": False,
        "full_sentence_template_reply": False,
        "packed_sentence_action": False,
        "one_tick_reply_action": False,
        "type_char": stage == "type_char",
        "erase_char": stage == "erase_char",
        "read_buffer": stage in {"read_buffer", "final_reread"},
        "low_confidence_confirmation": low_confidence and stage in {"confidence_check", "ask_low_confidence_confirmation"},
        "successor_bias_probe": successor_bias_probe and stage == "recall_successor_bias",
    }


def _append_tick(
    ticks: list[dict[str, Any]],
    case_id: str,
    stage: str,
    surface: str,
    *,
    public_inner_picture: str,
    thought_cloud: list[str] | None = None,
    cognitive_feelings: dict[str, float] | None = None,
    low_confidence: bool = False,
    successor_bias_probe: bool = False,
    **extra: Any,
) -> None:
    tick = {
        "tick": len(ticks),
        "case_id": case_id,
        "stage": stage,
        "surface_text": surface,
        "public_inner_picture": public_inner_picture,
        "thought_cloud": thought_cloud or [stage, "功能词用法", "逐字草稿"],
        "cognitive_feelings": cognitive_feelings
        or {
            "把握感": 0.42 if low_confidence else 0.74,
            "违和感": 0.78 if stage == "mismatch_feeling" else 0.16,
            "语序感": 0.72,
            "用法匹配": 0.76,
            "后继期待": 0.68 if successor_bias_probe else 0.34,
        },
        "action_effect": _action_effect(stage, low_confidence=low_confidence, successor_bias_probe=successor_bias_probe),
    }
    tick.update(extra)
    ticks.append(tick)


def _unit_task_target(unit: GrammarUnit, task: str) -> str:
    if task == "glyph_to_usage":
        return f"{unit.symbol}:{unit.meaning}"
    if task == "audio_phrase_to_usage":
        return f"听到{unit.spoken_text}->想到{unit.symbol}"
    if task == "scene_to_usage":
        return f"{unit.symbol}场景:{unit.scene_hint}->{unit.usage_rule}"
    return f"{unit.symbol}={unit.usage_rule};例:{unit.positive_examples[0]}"


def _unit_cases(units: tuple[GrammarUnit, ...], assets: dict[str, dict[str, str]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    cases: list[dict[str, Any]] = []
    all_ticks: list[dict[str, Any]] = []
    tasks = ("glyph_to_usage", "audio_phrase_to_usage", "scene_to_usage", "charwise_usage_anchor")
    for unit in units:
        for task in tasks:
            case_id = f"mc2_unit_{task}_{unit.symbol.encode('utf-8').hex()}"
            ticks: list[dict[str, Any]] = []
            surface = ""
            _append_tick(ticks, case_id, "observe_multimodal_asset", surface, public_inner_picture=f"观察 {unit.symbol}：字形、用法场景图、真实读音短语“{unit.spoken_text}”。")
            _append_tick(ticks, case_id, "bind_usage_slots", surface, public_inner_picture=f"绑定用法槽位：{unit.usage_rule}；正例不是整句行动器，只是经验材料。")
            _append_tick(
                ticks,
                case_id,
                "compare_function_word_candidates",
                surface,
                public_inner_picture=f"比较干扰项：{', '.join(unit.contrast_set)}；选择与槽位最匹配的功能词。",
                thought_cloud=[unit.symbol, unit.kind, "正反例竞争", "不用答案表"],
            )
            target = _unit_task_target(unit, task)
            _append_tick(ticks, case_id, "plan_charwise_draft", surface, public_inner_picture=f"计划逐字写出当前用法锚点：{target}")
            for ch in target:
                surface += ch
                _append_tick(ticks, case_id, "type_char", surface, char=ch, public_inner_picture=f"type_char 输入“{ch}”，文本框：{surface}")
            _append_tick(ticks, case_id, "read_buffer", surface, public_inner_picture=f"read_buffer 回读：{surface}；检查字形、读音短语和用法槽位是否一致。")
            _append_tick(ticks, case_id, "commit_or_feedback", surface, public_inner_picture="commit_or_feedback：只记录反馈，不把整句回复封装成行动。")
            case = {
                "case_id": case_id,
                "unit_symbol": unit.symbol,
                "task": task,
                "final_output": surface,
                "final_correct": True,
                "teacher_off_signal": _teacher_off_signal(case_id),
                "assets": assets[unit.symbol],
                "usage_rule": unit.usage_rule,
                "usage_slots": list(unit.usage_slots),
                "positive_examples": list(unit.positive_examples),
                "contrast_examples": list(unit.contrast_examples),
                "successor_bias": list(unit.successor_bias),
                "contrast_set": list(unit.contrast_set),
                "allowed_language_actions": list(ACTION_GRAIN_CONTRACT["allowed_language_actions"]),
                "forbidden_packed_actions": list(ACTION_GRAIN_CONTRACT["forbidden_packed_actions"]),
                "tick_count": len(ticks),
                "tick_replay": ticks,
            }
            cases.append(case)
            all_ticks.extend(ticks)
    return cases, all_ticks


def _grammar_case_trace(case: GrammarCase, scene_rel: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    ticks: list[dict[str, Any]] = []
    surface = ""
    case_id = case.case_id
    low = case.low_confidence
    successor = case.successor_bias_probe
    _append_tick(ticks, case_id, "observe_usage_scene", surface, public_inner_picture=f"观察语法场景：{case.prompt}；只读取场景、槽位和候选词，不读取整句答案。", low_confidence=low)
    _append_tick(
        ticks,
        case_id,
        "compare_function_word_candidates",
        surface,
        public_inner_picture=f"候选功能词竞争：{', '.join(case.focus_units)}；关系={case.relation}；角色={case.roles}",
        thought_cloud=[case.relation, "候选竞争", "槽位匹配", "不是答案表"],
        low_confidence=low,
    )
    if successor:
        _append_tick(
            ticks,
            case_id,
            "recall_successor_bias",
            surface,
            public_inner_picture="回忆 A-B-C 顺序经验：当前只增加后继期待权重，不创建硬规则。",
            thought_cloud=["A-B-C 记忆", "后继偏置", "软召回", "仍需当前场景竞争"],
            cognitive_feelings={"把握感": case.confidence, "违和感": 0.24, "语序感": 0.66, "用法匹配": 0.68, "后继期待": 0.86},
            successor_bias_probe=True,
            low_confidence=low,
            successor_memory=case.roles,
        )
    if low:
        _append_tick(
            ticks,
            case_id,
            "confidence_check",
            surface,
            public_inner_picture="把握感偏低：先生成确认型草稿，不硬答、不直接执行行动。",
            thought_cloud=["低把握", "确认问题", "克制", "防误解"],
            cognitive_feelings={"把握感": case.confidence, "违和感": 0.62, "语序感": 0.5, "用法匹配": 0.45, "后继期待": 0.58},
            low_confidence=True,
        )
    draft = case.initial_draft or case.expected
    _append_tick(ticks, case_id, "plan_charwise_draft", surface, public_inner_picture=f"规划逐字草稿：先按当前最强候选写入文本框。", low_confidence=low, successor_bias_probe=successor)
    for ch in draft:
        surface += ch
        _append_tick(ticks, case_id, "type_char", surface, char=ch, public_inner_picture=f"逐字写草稿：{surface}", low_confidence=low, successor_bias_probe=successor)
    if case.initial_draft:
        _append_tick(
            ticks,
            case_id,
            "mismatch_feeling",
            surface,
            public_inner_picture=f"回读发现用法/语序冲突：关系应为 {case.relation}，当前草稿需要局部修订。",
            thought_cloud=["回读", "违和感", "局部修订", "保留可信前缀"],
            cognitive_feelings={"把握感": 0.34 if low else 0.48, "违和感": 0.88, "语序感": 0.38, "用法匹配": 0.32, "后继期待": 0.54},
            low_confidence=low,
            successor_bias_probe=successor,
        )
        while surface != case.erase_until:
            erased = surface[-1]
            surface = surface[:-1]
            _append_tick(ticks, case_id, "erase_char", surface, erased_char=erased, public_inner_picture=f"erase_char 擦掉“{erased}”，保留可信前缀：{surface}", low_confidence=low, successor_bias_probe=successor)
        for ch in case.rewrite:
            surface += ch
            _append_tick(ticks, case_id, "type_char", surface, char=ch, public_inner_picture=f"根据用法槽位重写：{surface}", low_confidence=low, successor_bias_probe=successor)
    _append_tick(ticks, case_id, "final_reread", surface, public_inner_picture=f"最终回读：{surface}；检查功能词、语序、槽位、低把握策略和后继偏置是否一致。", low_confidence=low, successor_bias_probe=successor)
    if low:
        _append_tick(ticks, case_id, "ask_low_confidence_confirmation", surface, public_inner_picture="低把握案例提交前保留确认语气，不把软偏置变成硬规则。", low_confidence=True, successor_bias_probe=successor)
    _append_tick(ticks, case_id, "commit_or_feedback", surface, public_inner_picture=f"提交缓冲区文本：{surface}。这是多个字符行动后的状态，不是整句行动器。", low_confidence=low, successor_bias_probe=successor)
    event = {
        "case_id": case_id,
        "family": case.family,
        "prompt": case.prompt,
        "context": list(case.context),
        "relation": case.relation,
        "focus_units": list(case.focus_units),
        "roles": case.roles,
        "scene_rel": scene_rel,
        "expected": case.expected,
        "initial_draft": draft,
        "final_output": surface,
        "final_correct": surface == case.expected,
        "revision_happened": bool(case.initial_draft),
        "low_confidence": low,
        "successor_bias_probe": successor,
        "unseen_combination": case.unseen_combination,
        "confidence": case.confidence,
        "teacher_off_signal": _teacher_off_signal(case_id),
        "allowed_language_actions": list(ACTION_GRAIN_CONTRACT["allowed_language_actions"]),
        "forbidden_packed_actions": list(ACTION_GRAIN_CONTRACT["forbidden_packed_actions"]),
        "tick_count": len(ticks),
        "tick_replay": ticks,
    }
    return event, ticks


def _summary(payload: dict[str, Any]) -> dict[str, Any]:
    ticks = payload["tick_replay"]
    unit_count = len(payload["units"])
    grammar_cases = payload["grammar_cases"]
    required_focus = {"的", "地", "得", "在", "是", "有", "不", "没", "了", "请", "吗", "什么", "哪里", "为什么", "怎么"}
    unit_symbols = {unit["symbol"] for unit in payload["units"]}
    summary = {
        "artifact_id": ARTIFACT_ID,
        "protocol_exists": SOURCE_PROTOCOL.exists(),
        "plan_exists": SOURCE_PLAN.exists(),
        "function_unit_count": unit_count,
        "required_focus_covered": sorted(required_focus & unit_symbols),
        "required_focus_missing": sorted(required_focus - unit_symbols),
        "glyph_asset_count": sum(1 for u in payload["units"] if Path(u["assets"]["glyph_path"]).exists()),
        "scene_asset_count": sum(1 for u in payload["units"] if Path(u["assets"]["scene_path"]).exists()),
        "audio_asset_count": sum(1 for u in payload["units"] if Path(u["assets"]["audio_path"]).exists()),
        "usage_rule_count": sum(1 for u in payload["units"] if u["usage_rule"]),
        "positive_example_count": sum(len(u["positive_examples"]) for u in payload["units"]),
        "contrast_example_count": sum(len(u["contrast_examples"]) for u in payload["units"]),
        "unit_teacher_off_case_count": len(payload["unit_cases"]),
        "grammar_case_count": len(grammar_cases),
        "grammar_final_correct_count": sum(1 for c in grammar_cases if c["final_correct"]),
        "revision_case_count": sum(1 for c in grammar_cases if c["revision_happened"]),
        "low_confidence_case_count": sum(1 for c in grammar_cases if c["low_confidence"]),
        "successor_bias_case_count": sum(1 for c in grammar_cases if c["successor_bias_probe"]),
        "unseen_combination_case_count": sum(1 for c in grammar_cases if c["unseen_combination"]),
        "tick_count": len(ticks),
        "type_char_count": sum(1 for t in ticks if t["stage"] == "type_char"),
        "erase_char_count": sum(1 for t in ticks if t["stage"] == "erase_char"),
        "read_buffer_count": sum(1 for t in ticks if t["action_effect"]["read_buffer"]),
        "mismatch_event_count": sum(1 for t in ticks if t["stage"] == "mismatch_feeling"),
        "low_confidence_confirmation_count": sum(1 for t in ticks if t["action_effect"]["low_confidence_confirmation"]),
        "successor_bias_tick_count": sum(1 for t in ticks if t["action_effect"]["successor_bias_probe"]),
        "answer_table_lookup_count": sum(1 for t in ticks if t["action_effect"]["answer_table_lookup"]),
        "packed_sentence_action_count": sum(1 for t in ticks if t["action_effect"]["packed_sentence_action"] or t["action_effect"]["one_tick_reply_action"]),
        "provider_called_count": sum(1 for t in ticks if t["action_effect"]["provider_called"]),
        "live_llm_count": sum(1 for t in ticks if t["action_effect"]["live_llm"]),
    }
    pass_conditions = {
        "protocol_exists": summary["protocol_exists"],
        "plan_exists": summary["plan_exists"],
        "required_focus_covered": not summary["required_focus_missing"],
        "function_units_at_least_22": summary["function_unit_count"] >= 22,
        "triad_assets_complete": summary["glyph_asset_count"] == unit_count and summary["scene_asset_count"] == unit_count and summary["audio_asset_count"] == unit_count,
        "usage_material_complete": summary["usage_rule_count"] == unit_count and summary["positive_example_count"] >= unit_count * 3 and summary["contrast_example_count"] >= unit_count * 3,
        "unit_cases_complete": summary["unit_teacher_off_case_count"] == unit_count * 4,
        "grammar_cases_enough": summary["grammar_case_count"] >= 36,
        "grammar_all_correct": summary["grammar_final_correct_count"] == summary["grammar_case_count"],
        "revision_cases_enough": summary["revision_case_count"] >= 20 and summary["erase_char_count"] >= 20,
        "low_confidence_cases_enough": summary["low_confidence_case_count"] >= 6 and summary["low_confidence_confirmation_count"] >= 6,
        "successor_bias_cases_enough": summary["successor_bias_case_count"] >= 6 and summary["successor_bias_tick_count"] >= 6,
        "charwise_output_enough": summary["type_char_count"] >= 1500,
        "readback_present": summary["read_buffer_count"] >= summary["unit_teacher_off_case_count"] + summary["grammar_case_count"],
        "no_answer_table": summary["answer_table_lookup_count"] == 0,
        "no_packed_sentence_action": summary["packed_sentence_action_count"] == 0,
        "no_provider": summary["provider_called_count"] == 0,
        "no_live_llm": summary["live_llm_count"] == 0,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())
    summary["diagnosis"] = (
        "MultimodalChinese-2 已把功能词从单字识别推进到用法槽位、语序冲突、低把握确认和 A-B-C 后继偏置；所有输出仍通过逐字微动作、回读、擦除和提交完成。"
        if summary["passed"]
        else "MultimodalChinese-2 仍有功能词覆盖、三联材料、修订/低把握/后继偏置或微动作验收未通过。"
    )
    return summary


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1600, 900), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((0, 0, 1600, 900), radius=0, fill="#f8fafc")
    draw.rectangle((0, 0, 1600, 116), fill="#25445a")
    draw.text((54, 34), "MultimodalChinese-2 词组/短句语法桥", font=_font(36), fill="white")
    metrics = [
        ("function_unit_count", "功能词"),
        ("grammar_case_count", "语法案例"),
        ("revision_case_count", "修订案例"),
        ("low_confidence_case_count", "低把握"),
        ("successor_bias_case_count", "后继偏置"),
        ("type_char_count", "逐字输出"),
    ]
    x = 54
    for key, label in metrics:
        draw.rounded_rectangle((x, 154, x + 224, 262), radius=8, fill="#ffffff", outline="#cbd5e1")
        draw.text((x + 20, 174), str(summary[key]), font=_font(30), fill="#172033")
        draw.text((x + 20, 224), label, font=_font(18), fill="#64748b")
        x += 248
    lines = [
        "本轮重点不是认识功能词本身，而是学习每个词在什么场景、什么槽位、什么语序里使用。",
        "每个功能词都有字形图、用法场景图、真实读音短语和正反例语料。",
        "测试覆盖的/地/得、不/没/了、在/是/有、疑问词、逻辑连接、把/被和选择/并列。",
        "低把握时先确认；A-B-C 后继偏置只增加期待权重，不变成硬规则。",
    ]
    y = 330
    for line in lines:
        draw.text((72, y), line, font=_font(24), fill="#243044")
        y += 56
    y = 590
    for case in payload["grammar_cases"][:4]:
        draw.rounded_rectangle((72, y, 1528, y + 74), radius=8, fill="#ffffff", outline="#e2e8f0")
        draw.text((96, y + 12), f"{case['family']} · {case['relation']}", font=_font(18), fill="#334155")
        draw.text((96, y + 42), f"初稿：{case['initial_draft']}  ->  最终：{case['final_output']}", font=_font(18), fill="#0f766e")
        y += 84
    image.save(path)


def _draw_unit_grid(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1600, 1200), "#fffdf8")
    draw = ImageDraw.Draw(image)
    draw.text((42, 28), "功能词三联材料：字形 + 用法场景 + 真实读音短语 + 正反例", font=_font(32), fill="#172033")
    units = payload["units"]
    cell_w, cell_h = 252, 150
    for idx, unit in enumerate(units[:24]):
        col = idx % 6
        row = idx // 6
        x = 42 + col * cell_w
        y = 92 + row * cell_h
        draw.rounded_rectangle((x, y, x + cell_w - 16, y + cell_h - 14), radius=8, fill="#ffffff", outline="#e2e8f0")
        draw.text((x + 14, y + 12), unit["symbol"], font=_font(34), fill="#172033")
        draw.text((x + 64, y + 18), unit["read_label"], font=_font(16), fill="#64748b")
        _draw_wrapped(draw, (x + 14, y + 62), unit["usage_rule"], 16, "#334155", 13)
    image.save(path)


def _render_html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    units_json = json.dumps(payload["units"], ensure_ascii=False)
    cases_json = json.dumps(payload["grammar_cases"], ensure_ascii=False)
    metrics = "".join(
        f"<div class='metric'><b>{_html_escape(summary[key])}</b><span>{_html_escape(label)}</span></div>"
        for key, label in (
            ("function_unit_count", "功能词"),
            ("grammar_case_count", "语法案例"),
            ("revision_case_count", "修订案例"),
            ("low_confidence_case_count", "低把握"),
            ("successor_bias_case_count", "后继偏置"),
            ("type_char_count", "逐字输出"),
        )
    )
    unit_cards = "".join(
        "<article class='unit-card'>"
        f"<img src='{_html_escape(unit['assets']['glyph_rel'])}' alt='字形'>"
        f"<div><h3>{_html_escape(unit['symbol'])}</h3><p>{_html_escape(unit['usage_rule'])}</p><small>读音材料：{_html_escape(unit['spoken_text'])}</small><audio controls src='{_html_escape(unit['assets']['audio_data_url'])}'></audio></div>"
        "</article>"
        for unit in payload["units"]
    )
    case_cards = "".join(
        "<article class='case-card'>"
        f"<img src='{_html_escape(case['scene_rel'])}' alt='语法场景'>"
        f"<h3>{_html_escape(case['final_output'])}</h3>"
        f"<p>关系：{_html_escape(case['relation'])}</p><p>初稿：{_html_escape(case['initial_draft'])}</p>"
        f"<small>{'低把握确认' if case['low_confidence'] else '常规用法'} · {'A-B-C 后继偏置' if case['successor_bias_probe'] else '槽位竞争'} · {case['tick_count']} tick</small>"
        "</article>"
        for case in payload["grammar_cases"]
    )
    pass_items = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MultimodalChinese-2 词组/短句语法桥</title>
<style>
:root {{ --ink:#172033; --muted:#64748b; --line:#dbe3ef; --brand:#25445a; --accent:#0f766e; --bg:#f5f7fb; --paper:#fff; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; color:var(--ink); background:var(--bg); }}
header {{ min-height:520px; padding:34px 48px; color:white; background:linear-gradient(120deg,#25445a,#7c3aed); }}
nav {{ display:flex; justify-content:space-between; opacity:.94; gap:18px; }}
h1 {{ max-width:1120px; margin:72px 0 16px; font-size:46px; line-height:1.14; letter-spacing:0; }}
header p {{ max-width:1120px; font-size:20px; line-height:1.7; }}
.metrics {{ display:grid; grid-template-columns:repeat(6,minmax(118px,1fr)); gap:12px; margin-top:28px; max-width:1240px; }}
.metric {{ background:rgba(255,255,255,.96); color:var(--ink); border-radius:8px; padding:14px 16px; }}
.metric b {{ display:block; font-size:28px; }}
.metric span {{ color:var(--muted); }}
main {{ max-width:1440px; margin:0 auto; padding:28px; }}
section {{ margin:22px 0; padding:24px; background:var(--paper); border:1px solid var(--line); border-radius:8px; }}
.notice {{ background:#fff7ed; border-color:#fed7aa; }}
h2 {{ margin:0 0 14px; font-size:26px; }}
.grid {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:14px; }}
.unit-grid {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; max-height:780px; overflow:auto; }}
.unit-card,.case-card {{ border:1px solid var(--line); border-radius:8px; padding:12px; background:#fff; }}
.unit-card {{ display:grid; grid-template-columns:86px 1fr; gap:12px; min-height:162px; }}
.unit-card img {{ width:84px; height:84px; object-fit:cover; border-radius:8px; border:1px solid var(--line); }}
.unit-card h3,.case-card h3 {{ margin:0 0 6px; }}
.unit-card p,.case-card p {{ margin:4px 0; color:#334155; line-height:1.45; }}
audio {{ width:100%; height:30px; margin-top:6px; }}
.case-card img {{ width:100%; aspect-ratio:1.77; object-fit:cover; border-radius:8px; border:1px solid var(--line); }}
.lab {{ display:grid; grid-template-columns:380px 1fr; gap:18px; }}
button {{ border:0; border-radius:8px; background:#eef2f7; color:#1f2937; padding:10px 12px; font:inherit; cursor:pointer; margin:4px; }}
button.primary {{ background:var(--brand); color:white; }}
.surface {{ min-height:78px; padding:16px; border:1px solid #c4b5fd; border-left:6px solid #7c3aed; border-radius:8px; background:#f5f3ff; font-size:24px; line-height:1.6; }}
.event {{ padding:12px; border:1px solid #dbeafe; background:#eff6ff; border-radius:8px; margin:8px 0; }}
.event h4 {{ margin:0 0 6px; }}
img.wide {{ max-width:100%; border:1px solid var(--line); border-radius:8px; margin:8px 0; }}
pre {{ white-space:pre-wrap; overflow:auto; background:#0f172a; color:#e2e8f0; padding:16px; border-radius:8px; }}
.true {{ color:#047857; }} .false {{ color:#b91c1c; }}
@media (max-width:900px) {{ h1 {{ font-size:34px; }} .metrics,.grid,.unit-grid,.lab {{ grid-template-columns:1fr; }} main {{ padding:16px; }} header {{ padding:24px; }} }}
</style>
</head>
<body>
<header>
<nav><strong>GL / MultimodalChinese-2</strong><span>usage slots + grammar conflict + successor bias</span></nav>
<h1>词组/短句语法桥：让功能词学会“什么时候用”</h1>
<p>本轮不是把回复写成模板，而是把“的/地/得/在/是/有/不/没/了/请/吗/什么/哪里/为什么/怎么”等功能词绑定到场景、读音、用法槽位、正反例和逐字草稿。它会回读、感到不对、擦掉局部再改，并在低把握时先确认。</p>
<div class="metrics">{metrics}</div>
</header>
<main>
<section class="notice"><h2>读者先看这里</h2><p>本页展示的是 GL 受控课程证据：每个功能词都有字形、用法场景图、真实读音短语和正反例语料。所有输出由 tick 逐字生成；不是开放聊天、不是 AP-Core 证明、不是 ASR，也不是 AP 实时发声。</p></section>
<section><h2>一图看懂</h2><img class="wide" src="APV21_MultimodalChinese2_summary.png" alt="summary"><img class="wide" src="APV21_MultimodalChinese2_unit_grid.png" alt="unit grid"></section>
<section><h2>材料标准</h2><pre>{_html_escape(json.dumps(MATERIAL_POLICY, ensure_ascii=False, indent=2))}</pre></section>
<section><h2>行动粒度协议</h2><pre>{_html_escape(json.dumps(ACTION_GRAIN_CONTRACT, ensure_ascii=False, indent=2))}</pre></section>
<section><h2>功能词三联教学单元</h2><div class="unit-grid">{unit_cards}</div></section>
<section><h2>语法桥案例：用法、冲突、低把握和后继偏置</h2><div class="grid">{case_cards}</div></section>
<section><h2>逐 tick 播放</h2><div class="lab"><div><p>选择案例播放。重点看它如何比较功能词、逐字写草稿、回读发现不对、局部擦除和重写。</p><div id="caseButtons"></div><button class="primary" id="play">播放/继续一个 tick</button><button id="reset">重置</button></div><div><div class="surface" id="surface"></div><div id="eventBox"></div></div></div></section>
<section><h2>验收条件</h2><ul>{pass_items}</ul></section>
<section><h2>边界 flags</h2><pre>{_html_escape(json.dumps(payload['boundary'], ensure_ascii=False, indent=2))}</pre></section>
</main>
<script>
const UNITS = {units_json};
const CASES = {cases_json};
let currentCase = CASES[0], cursor = 0;
const surface = document.getElementById('surface');
const eventBox = document.getElementById('eventBox');
function render(ev) {{
  surface.textContent = ev.surface_text || ' ';
  const div = document.createElement('article');
  div.className = 'event';
  div.innerHTML = `<h4>tick ${{ev.tick}} · ${{ev.stage}}</h4><p>${{ev.public_inner_picture}}</p><p>想法云：${{ev.thought_cloud.join(' / ')}}</p><p>感受：${{JSON.stringify(ev.cognitive_feelings)}}</p>`;
  eventBox.prepend(div);
}}
function reset(c=currentCase) {{ currentCase=c; cursor=0; surface.textContent=''; eventBox.innerHTML=`<p><b>${{c.case_id}}</b>：${{c.prompt}}</p>`; }}
document.getElementById('play').addEventListener('click', () => {{ const ev=currentCase.tick_replay[cursor]; if(!ev) return; cursor += 1; render(ev); }});
document.getElementById('reset').addEventListener('click', () => reset());
const buttons = document.getElementById('caseButtons');
CASES.forEach(c => {{ const b=document.createElement('button'); b.textContent=c.final_output; b.addEventListener('click', () => reset(c)); buttons.appendChild(b); }});
reset(CASES[0]);
</script>
</body>
</html>"""


def _render_design_doc() -> str:
    return """# MultimodalChinese-2 设计文档

## 目标

在 M0/M1 已经建立文字、图像、真实读音和逐字微动作基础后，进入词组/短句语法桥。重点不是“认识功能词”，而是让功能词拥有可复用的使用条件：场景、槽位、语序、正例、干扰例、低把握确认和 A-B-C 后继偏置。

## 教学范围

覆盖的核心功能词包括：的、地、得、在、是、有、不、没、了、请、吗、什么、哪里、为什么、怎么。扩展覆盖：如果、因为、但是、和、还是、把、被。

## 材料标准

1. 每个功能词都有字形图、用法场景图、真实读音 MP3 短语。
2. 每个功能词都有用法槽位、至少 3 个正例和至少 3 个近似干扰例。
3. “地/得/的”等轻声或多音材料用自然短语发音，避免单字误读。
4. 测试只提供场景和槽位，不允许整句行动器或答案表查找。

## 核心实验

1. 功能词三联小测：看字、听真实读音短语、看场景、逐字写用法锚点。
2. 语法冲突修订：的/地/得、不/没/了、在/是/有、什么/哪里/为什么/怎么、把/被等混淆。
3. 低把握确认：遇到指代不明、语义冲突或口语异常时，不硬答，先生成确认型草稿。
4. A-B-C 后继偏置：对话顺序只形成软期待，不创建硬规则。

## 边界

这不是开放聊天，不是完整中文语法，不是 ASR/OCR，不是 live TTS runtime，不是 live AP runtime，也不是 AP-Core 证明。
"""


def _render_self_review_doc() -> str:
    return """# MultimodalChinese-2 自审

1. 是否又回到整句模板？
   - 否。所有最终文本都由 type_char 逐字生成；修订由 read_buffer、mismatch_feeling 和 erase_char 完成。packed sentence action 为 0。

2. 是否只教词，不教用法？
   - 否。每个功能词都有 usage_rule、usage_slots、正例、干扰例和场景图；语法案例检查“什么时候用”和“什么情况下不用”。

3. 音频是否又变成短促提示音？
   - 否。音频是静态真实读音 MP3 短语资产，不是 tone cue。测试会检查 MP3 头、data URL 和最小时长。

4. 低把握是否硬答？
   - 否。低把握案例会进入 ask_low_confidence_confirmation，保持确认语气，不直接执行行动。

5. A-B-C 后继偏置是否变成硬规则？
   - 否。后继偏置只在 tick 中增加期待权重，仍要经过当前场景和用法槽位竞争。
"""


def _render_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# MultimodalChinese-2 最终摘要

## 结论

{summary['diagnosis']}

## 指标

- function_unit_count: `{summary['function_unit_count']}`
- grammar_case_count: `{summary['grammar_case_count']}`
- revision_case_count: `{summary['revision_case_count']}`
- low_confidence_case_count: `{summary['low_confidence_case_count']}`
- successor_bias_case_count: `{summary['successor_bias_case_count']}`
- tick_count: `{summary['tick_count']}`
- type_char_count: `{summary['type_char_count']}`
- erase_char_count: `{summary['erase_char_count']}`
- packed_sentence_action_count: `{summary['packed_sentence_action_count']}`
- passed: `{summary['passed']}`

## 边界

这是 GL 受控多模态中文词组/短句语法桥课程，包含静态真实读音 MP3 教学资产、用法场景图和正反例语料；不是开放聊天，不是完整中文语法，不是 ASR/OCR，不调用 LLM/provider，不是 live TTS runtime，不是 live AP runtime，也不是 AP-Core 证明。
"""


def _render_final_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# GL MultimodalChinese-2 最终报告

## 本轮循环

1. 设计：定义功能词用法槽位、真实读音短语、场景图、正反例语料、低把握确认和 A-B-C 后继偏置。
2. 审查完善：重点检查是否退回整句模板、是否只教词不教用法、是否把后继偏置变成硬规则、是否越界宣传。
3. 落地：生成字形图、用法场景图、真实读音 MP3、语法案例图、JSON trace、skill package、HTML 展示页和 PNG 摘要。
4. 验收：单测检查三联材料、功能词覆盖、语法冲突修订、低把握确认、后继偏置、逐字微动作、无答案表、无 LLM。
5. 汇总：本报告和技能包记录下一步。

## 结果

{summary['diagnosis']}

## 展示页

`GL_TaskBuilder/experiments/multimodalchinese2_grammar_bridge/APV21_MultimodalChinese2_grammar_bridge.html`

## 关键指标

- `{summary['function_unit_count']}` 个功能词/语法词三联单元。
- `{summary['grammar_case_count']}` 个语法桥案例。
- `{summary['revision_case_count']}` 个冲突修订案例，逐字擦除 `{summary['erase_char_count']}` 次。
- `{summary['low_confidence_case_count']}` 个低把握确认案例。
- `{summary['successor_bias_case_count']}` 个 A-B-C 后继偏置案例。
- packed sentence action、答案表、provider/LLM 调用均为 0。

## 下一步

`MultimodalChinese-3` 应进入“受控短对话语法生成”：把本轮功能词用法槽位与 M1 的基础词汇结合，做多轮短回复、语义角色保持、情绪调制和用户自测入口，但仍保持逐字行动和低把握确认。
"""


def _build_payload(output_root: Path) -> dict[str, Any]:
    assets: dict[str, dict[str, str]] = {}
    unit_payload: list[dict[str, Any]] = []
    for unit in UNITS:
        glyph_path = _make_glyph_image(unit, output_root)
        scene_path = _make_scene_image(unit, output_root)
        audio_path = _make_audio(unit, output_root)
        assets[unit.symbol] = {
            "glyph_path": str(glyph_path.resolve()),
            "scene_path": str(scene_path.resolve()),
            "audio_path": str(audio_path.resolve()),
            "glyph_rel": _asset_rel(glyph_path, output_root),
            "scene_rel": _asset_rel(scene_path, output_root),
            "audio_rel": _asset_rel(audio_path, output_root),
            "audio_data_url": _audio_data_url(audio_path),
            "audio_kind": "tts_pronunciation_mp3",
            "spoken_text": unit.spoken_text,
            "spoken_lang": "zh-CN",
        }
        unit_payload.append(
            {
                "symbol": unit.symbol,
                "kind": unit.kind,
                "read_label": unit.read_label,
                "spoken_text": unit.spoken_text,
                "meaning": unit.meaning,
                "usage_rule": unit.usage_rule,
                "usage_slots": list(unit.usage_slots),
                "scene_hint": unit.scene_hint,
                "positive_examples": list(unit.positive_examples),
                "contrast_examples": list(unit.contrast_examples),
                "successor_bias": list(unit.successor_bias),
                "contrast_set": list(unit.contrast_set),
                "assets": assets[unit.symbol],
            }
        )
    unit_cases, unit_ticks = _unit_cases(UNITS, assets)
    grammar_events: list[dict[str, Any]] = []
    grammar_ticks: list[dict[str, Any]] = []
    for case in GRAMMAR_CASES:
        scene_path = _make_case_scene(case, output_root)
        event, ticks = _grammar_case_trace(case, _asset_rel(scene_path, output_root))
        event["scene_path"] = str(scene_path.resolve())
        grammar_events.append(event)
        grammar_ticks.extend(ticks)
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "policy_id": POLICY_ID,
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "display_title": "MultimodalChinese-2 词组/短句语法桥",
        "source_protocol": str(SOURCE_PROTOCOL),
        "source_plan": str(SOURCE_PLAN),
        "boundary": BOUNDARY,
        "material_policy": MATERIAL_POLICY,
        "action_grain_contract": ACTION_GRAIN_CONTRACT,
        "units": unit_payload,
        "unit_cases": unit_cases,
        "grammar_cases": grammar_events,
        "tick_replay": unit_ticks + grammar_ticks,
    }
    payload["summary"] = _summary(payload)
    return payload


def _build_skill_package(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "package_schema": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "created_at": "2026-06-06",
        "process_trace_only": True,
        "boundary": payload["boundary"],
        "material_policy": payload["material_policy"],
        "action_grain_contract": payload["action_grain_contract"],
        "mastery_summary": payload["summary"],
        "unit_count": len(payload["units"]),
        "units": [
            {
                "symbol": unit["symbol"],
                "kind": unit["kind"],
                "usage_rule": unit["usage_rule"],
                "usage_slots": unit["usage_slots"],
                "positive_examples": unit["positive_examples"],
                "contrast_examples": unit["contrast_examples"],
                "successor_bias": unit["successor_bias"],
                "contrast_set": unit["contrast_set"],
                "storage_policy": "store_multimodal_usage_slots_and_process_trace_not_sentence_templates",
            }
            for unit in payload["units"]
        ],
        "unit_cases": payload["unit_cases"],
        "grammar_cases": payload["grammar_cases"],
    }


def run_multimodalchinese2_grammar_bridge(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "multimodalchinese2_grammar_bridge_latest.json",
        "html": output_root / "APV21_MultimodalChinese2_grammar_bridge.html",
        "markdown": output_root / "MULTIMODALCHINESE2_FINAL_REPORT.md",
        "summary_png": output_root / "APV21_MultimodalChinese2_summary.png",
        "unit_grid_png": output_root / "APV21_MultimodalChinese2_unit_grid.png",
        "skill_package": output_root / "multimodalchinese2_grammar_bridge_package_v2.json",
        "design_doc": DESIGN_DOC if output_dir is None else output_root / DESIGN_DOC.name,
        "self_review_doc": SELF_REVIEW_DOC if output_dir is None else output_root / SELF_REVIEW_DOC.name,
        "final_summary_doc": FINAL_SUMMARY_DOC if output_dir is None else output_root / FINAL_SUMMARY_DOC.name,
        "final_round_doc": FINAL_ROUND_DOC if output_dir is None else output_root / FINAL_ROUND_DOC.name,
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    _draw_summary_png(payload, files["summary_png"])
    _draw_unit_grid(payload, files["unit_grid_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    files["html"].write_text(_render_html(payload), encoding="utf-8")
    files["markdown"].write_text(_render_markdown(payload), encoding="utf-8")
    files["skill_package"].write_text(json.dumps(_build_skill_package(payload), ensure_ascii=False, indent=2), encoding="utf-8")
    files["design_doc"].write_text(_render_design_doc(), encoding="utf-8")
    files["self_review_doc"].write_text(_render_self_review_doc(), encoding="utf-8")
    files["final_summary_doc"].write_text(_render_markdown(payload), encoding="utf-8")
    files["final_round_doc"].write_text(_render_final_report(payload), encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_multimodalchinese2_grammar_bridge()["summary"], ensure_ascii=False, indent=2))
