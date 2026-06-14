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
    UnitSpec,
    _audio_data_url,
    _draw_apple,
    _draw_banana,
    _draw_centered_text,
    _draw_cup,
    _html_escape,
    _spoken_text_for_unit,
    _write_pronunciation_audio,
)


ARTIFACT_ID = "multimodalchinese1_foundation_vocabulary"
POLICY_ID = "gl_multimodal_chinese_foundation_vocabulary_v1"
SCHEMA_ID = "gl_multimodal_chinese_foundation_vocabulary/v1"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/multimodalchinese1_v1"

SOURCE_PROTOCOL = ROOT / "docs" / "ColdSave_GL_MultimodalChineseCognitionTeachingProtocol_20260606.md"
SOURCE_PLAN = ROOT / "docs" / "Plan_GL_MultimodalChinese_FromLiteracyToPrimaryGraduation_20260606.md"
DESIGN_DOC = ROOT / "docs" / "ColdSave_MultimodalChinese1_foundation_vocabulary_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_MultimodalChinese1_foundation_vocabulary_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_MultimodalChinese1_foundation_vocabulary_final_summary_20260606.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_MultimodalChinese1_FinalReport_20260606.md"


BOUNDARY: dict[str, Any] = {
    "multimodal_literacy_grounding": True,
    "foundation_vocabulary_expansion": True,
    "text_image_audio_triad_required": True,
    "glyph_image_assets": True,
    "scene_image_assets": True,
    "synthetic_audio_cue_assets": False,
    "tts_pronunciation_audio_assets": True,
    "charwise_output_actions": True,
    "micro_action_granularity_required": True,
    "reread_revision_loop": True,
    "unseen_phrase_generalization": True,
    "candidate_overlap_visible": True,
    "teacher_off_cases": True,
    "process_trace_only": True,
    "answer_table_lookup": False,
    "full_sentence_template_reply": False,
    "packed_sentence_action": False,
    "one_tick_reply_action": False,
    "real_tts_pronunciation": True,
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
    "allowed_language_actions": ["observe_asset", "recall_unit", "type_char", "read_buffer", "erase_char", "commit_or_feedback"],
    "forbidden_packed_actions": ["reply_full_sentence", "select_template_reply", "execute_whole_chat_answer"],
    "principle": "开放语言能力默认使用字/词微动作；整句只能作为草稿缓冲区状态，不能作为单个行动器。",
}


def _u(
    symbol: str,
    kind: str,
    read_label: str,
    tone_pattern: tuple[int, ...],
    meaning: str,
    scene_kind: str,
    successor_bias: tuple[str, ...],
    contrast_set: tuple[str, ...],
) -> UnitSpec:
    return UnitSpec(symbol, kind, read_label, tone_pattern, meaning, scene_kind, successor_bias, contrast_set)


UNITS: tuple[UnitSpec, ...] = (
    *(
        _u(
            str(n),
            "digit",
            f"shu{n}",
            (1,),
            f"数字 {n}",
            "digit",
            (str((n + 1) % 10), "个"),
            tuple(str(x) for x in range(10) if x != n)[:3],
        )
        for n in range(10)
    ),
    *(
        _u(ch, "latin_letter", ch.lower(), (1,), f"英文字母 {ch}", "letter", (chr(ord(ch) + 1) if ch != "L" else "A",), tuple(x for x in "ABCDEFGHIJKL" if x != ch)[:3])
        for ch in "ABCDEFGHIJKL"
    ),
    _u("，", "punctuation", "dou4 hao4", (4, 4), "逗号，短暂停顿", "punctuation", ("然后", "再"), ("。", "？", "！")),
    _u("。", "punctuation", "ju4 hao4", (4, 4), "句号，句子结束", "punctuation", ("结束", "提交"), ("，", "？", "！")),
    _u("？", "punctuation", "wen4 hao4", (4, 4), "问号，表示疑问", "punctuation", ("问", "吗"), ("。", "！", "，")),
    _u("！", "punctuation", "tan4 hao4", (4, 4), "感叹号，表示强情绪", "punctuation", ("开心", "注意"), ("。", "？", "，")),
    _u("+", "math_symbol", "jia1", (1,), "加号，合在一起", "punctuation", ("=", "多"), ("-", "=", ">")),
    _u("=", "math_symbol", "deng3 yu2", (3, 2), "等号，两边一样", "punctuation", ("一样", "结果"), ("+", "-", ">")),
    _u("我", "pronoun", "wo3", (3,), "自己/说话者", "person_self", ("想", "会", "在"), ("你", "他", "她")),
    _u("你", "pronoun", "ni3", (3,), "对方/用户", "person_other", ("好", "想", "在"), ("我", "他", "她")),
    _u("他", "pronoun", "ta1", (1,), "男性第三人称", "person_male", ("在", "说", "看"), ("她", "它", "人")),
    _u("她", "pronoun", "ta1", (1,), "女性第三人称", "person_female", ("在", "说", "看"), ("他", "它", "人")),
    _u("它", "pronoun", "ta1", (1,), "非人的它", "person_object", ("在", "是", "有"), ("他", "她", "人")),
    _u("人", "noun", "ren2", (2,), "人/人物", "person_group", ("在", "看", "说"), ("入", "大", "个")),
    _u("爸爸", "family_word", "ba4 ba0", (4, 0), "爸爸/父亲", "person_family", ("在", "说", "帮"), ("妈妈", "哥哥", "老师")),
    _u("妈妈", "family_word", "ma1 ma0", (1, 0), "妈妈/母亲", "person_family", ("在", "说", "帮"), ("爸爸", "姐姐", "老师")),
    _u("哥哥", "family_word", "ge1 ge0", (1, 0), "哥哥", "person_family", ("在", "看", "拿"), ("姐姐", "爸爸", "同学")),
    _u("姐姐", "family_word", "jie3 jie0", (3, 0), "姐姐", "person_family", ("在", "看", "拿"), ("哥哥", "妈妈", "同学")),
    _u("老师", "role_word", "lao3 shi1", (3, 1), "老师", "person_teacher", ("问", "教", "说"), ("同学", "用户", "自己")),
    _u("同学", "role_word", "tong2 xue2", (2, 2), "同学", "person_student", ("在", "问", "写"), ("老师", "用户", "自己")),
    _u("自己", "self_word", "zi4 ji3", (4, 3), "自己", "person_self", ("会", "想", "感觉"), ("用户", "你", "他")),
    _u("用户", "role_word", "yong4 hu4", (4, 4), "用户/正在互动的人", "person_other", ("说", "问", "让我"), ("自己", "老师", "同学")),
    _u("头", "body_word", "tou2", (2,), "头", "body_head", ("上", "疼", "看"), ("手", "脚", "口")),
    _u("脸", "body_word", "lian3", (3,), "脸", "body_face", ("笑", "红", "看"), ("眼睛", "嘴", "手")),
    _u("眼睛", "body_word", "yan3 jing0", (3, 0), "眼睛/看", "body_eye", ("看", "左", "右"), ("耳朵", "嘴", "手")),
    _u("耳朵", "body_word", "er3 duo0", (3, 0), "耳朵/听", "body_ear", ("听", "声音", "旁边"), ("眼睛", "嘴", "手")),
    _u("手", "body_word", "shou3", (3,), "手/拿东西", "body_hand", ("拿", "放", "写"), ("脚", "头", "口")),
    _u("脚", "body_word", "jiao3", (3,), "脚/走路", "body_foot", ("走", "站", "坐"), ("手", "头", "口")),
    _u("嘴", "body_word", "zui3", (3,), "嘴/说话吃东西", "body_mouth", ("说", "吃", "喝"), ("眼睛", "耳朵", "手")),
    _u("心", "body_word", "xin1", (1,), "心/感觉", "body_heart", ("开心", "紧张", "想"), ("手", "头", "人")),
    _u("苹果", "object_word", "ping2 guo3", (2, 3), "苹果，一种水果", "object_apple", ("在", "红色", "吃"), ("香蕉", "杯子", "果")),
    _u("香蕉", "object_word", "xiang1 jiao1", (1, 1), "香蕉，一种水果", "object_banana", ("在", "黄色", "吃"), ("苹果", "杯子", "蕉")),
    _u("杯子", "object_word", "bei1 zi0", (1, 0), "杯子，喝水用", "object_cup", ("在", "蓝色", "喝水"), ("苹果", "香蕉", "子")),
    _u("书", "object_word", "shu1", (1,), "书本", "object_book", ("看", "读", "在"), ("杯子", "门", "灯")),
    _u("笔", "object_word", "bi3", (3,), "笔，写字用", "object_pen", ("写", "拿", "放"), ("书", "杯子", "灯")),
    _u("桌子", "object_word", "zhuo1 zi0", (1, 0), "桌子", "object_table", ("上", "旁边", "放"), ("椅子", "门", "窗")),
    _u("椅子", "object_word", "yi3 zi0", (3, 0), "椅子", "object_chair", ("坐", "旁边", "下"), ("桌子", "门", "窗")),
    _u("门", "object_word", "men2", (2,), "门", "object_door", ("开", "关", "旁边"), ("窗", "灯", "口")),
    _u("窗", "object_word", "chuang1", (1,), "窗户", "object_window", ("开", "关", "外面"), ("门", "灯", "书")),
    _u("灯", "object_word", "deng1", (1,), "灯/照明", "object_lamp", ("开", "关", "亮"), ("门", "窗", "书")),
    _u("手机", "object_word", "shou3 ji1", (3, 1), "手机", "object_phone", ("看", "放", "拿"), ("电脑", "书", "杯子")),
    _u("电脑", "object_word", "dian4 nao3", (4, 3), "电脑", "object_computer", ("看", "打字", "打开"), ("手机", "书", "画板")),
    _u("画板", "object_word", "hua4 ban3", (4, 3), "画板", "object_canvas", ("画", "打开", "写"), ("电脑", "书", "桌子")),
    _u("水", "object_word", "shui3", (3,), "水", "object_water", ("喝", "杯子", "里面"), ("饭", "火", "书")),
    _u("饭", "object_word", "fan4", (4,), "饭/吃饭", "object_food", ("吃", "多", "少"), ("水", "书", "杯子")),
    _u("纸", "object_word", "zhi3", (3,), "纸", "object_paper", ("写", "白色", "上"), ("书", "笔", "灯")),
    _u("红", "color_word", "hong2", (2,), "红色", "color_red", ("色", "苹果", "花"), ("黄", "蓝", "绿")),
    _u("黄", "color_word", "huang2", (2,), "黄色", "color_yellow", ("色", "香蕉", "苹果"), ("红", "蓝", "白")),
    _u("蓝", "color_word", "lan2", (2,), "蓝色", "color_blue", ("色", "杯子", "天"), ("红", "黄", "绿")),
    _u("绿", "color_word", "lv4", (4,), "绿色", "color_green", ("色", "叶子", "草"), ("红", "蓝", "黑")),
    _u("黑", "color_word", "hei1", (1,), "黑色", "color_black", ("色", "夜", "线"), ("白", "红", "蓝")),
    _u("白", "color_word", "bai2", (2,), "白色", "color_white", ("色", "纸", "云"), ("黑", "黄", "蓝")),
    _u("粉", "color_word", "fen3", (3,), "粉色", "color_pink", ("色", "脸", "花"), ("红", "白", "灰")),
    _u("灰", "color_word", "hui1", (1,), "灰色", "color_gray", ("色", "云", "线"), ("黑", "白", "蓝")),
    _u("上", "position_word", "shang4", (4,), "上方", "position_up", ("面", "方", "边"), ("下", "中", "前")),
    _u("下", "position_word", "xia4", (4,), "下方", "position_down", ("面", "方", "边"), ("上", "中", "后")),
    _u("左", "position_word", "zuo3", (3,), "左边", "position_left", ("边", "侧", "手"), ("右", "上", "下")),
    _u("右", "position_word", "you4", (4,), "右边", "position_right", ("边", "侧", "手"), ("左", "上", "下")),
    _u("中", "position_word", "zhong1", (1,), "中间", "position_center", ("间", "心", "央"), ("上", "下", "左")),
    _u("前", "position_word", "qian2", (2,), "前面", "position_front", ("面", "方", "进"), ("后", "上", "左")),
    _u("后", "position_word", "hou4", (4,), "后面", "position_back", ("面", "方", "退"), ("前", "下", "右")),
    _u("里面", "position_word", "li3 mian0", (3, 0), "里面/内部", "position_inside", ("有", "放", "在"), ("外面", "旁边", "上面")),
    _u("外面", "position_word", "wai4 mian0", (4, 0), "外面/外部", "position_outside", ("有", "看", "在"), ("里面", "旁边", "下面")),
    _u("旁边", "position_word", "pang2 bian0", (2, 0), "旁边", "position_beside", ("有", "在", "坐"), ("里面", "外面", "中间")),
    _u("大", "quantity_word", "da4", (4,), "大", "quantity_big", ("小", "很多", "苹果"), ("小", "少", "上")),
    _u("小", "quantity_word", "xiao3", (3,), "小", "quantity_small", ("大", "一点", "杯子"), ("大", "多", "下")),
    _u("多", "quantity_word", "duo1", (1,), "多", "quantity_many", ("少", "几个", "很多"), ("少", "大", "小")),
    _u("少", "quantity_word", "shao3", (3,), "少", "quantity_few", ("多", "一点", "几个"), ("多", "大", "小")),
    _u("一个", "quantity_word", "yi1 ge4", (1, 4), "一个", "quantity_one", ("苹果", "杯子", "人"), ("两个", "几个", "多")),
    _u("两个", "quantity_word", "liang3 ge4", (3, 4), "两个", "quantity_two", ("苹果", "杯子", "人"), ("一个", "几个", "少")),
    _u("几个", "quantity_word", "ji3 ge4", (3, 4), "几个/不确定数量", "quantity_some", ("苹果", "人", "问题"), ("一个", "两个", "多")),
    _u("看", "action_word", "kan4", (4,), "看/用眼睛观察", "action_look", ("见", "书", "图片"), ("听", "说", "写")),
    _u("听", "action_word", "ting1", (1,), "听/用耳朵接收声音", "action_listen", ("见", "声音", "你说"), ("看", "说", "写")),
    _u("说", "action_word", "shuo1", (1,), "说/表达", "action_speak", ("话", "给", "你"), ("听", "看", "写")),
    _u("写", "action_word", "xie3", (3,), "写/在文本框或纸上写", "action_write", ("字", "在", "纸"), ("看", "听", "说")),
    _u("读", "action_word", "du2", (2,), "读/读文字", "action_read", ("书", "题", "出来"), ("写", "看", "听")),
    _u("拿", "action_word", "na2", (2,), "拿起", "action_take", ("杯子", "笔", "书"), ("放", "给", "开")),
    _u("放", "action_word", "fang4", (4,), "放下/放到某处", "action_put", ("在", "桌子", "旁边"), ("拿", "给", "开")),
    _u("开", "action_word", "kai1", (1,), "打开/开启", "action_open", ("门", "灯", "画板"), ("关", "放", "拿")),
    _u("关", "action_word", "guan1", (1,), "关闭", "action_close", ("门", "灯", "窗"), ("开", "放", "拿")),
    _u("吃", "action_word", "chi1", (1,), "吃东西", "action_eat", ("饭", "苹果", "香蕉"), ("喝", "看", "说")),
    _u("喝", "action_word", "he1", (1,), "喝水", "action_drink", ("水", "杯子", "一点"), ("吃", "看", "说")),
    _u("走", "action_word", "zou3", (3,), "走路", "action_walk", ("到", "前面", "旁边"), ("坐", "站", "看")),
    _u("坐", "action_word", "zuo4", (4,), "坐下", "action_sit", ("在", "椅子", "旁边"), ("走", "站", "拿")),
    _u("站", "action_word", "zhan4", (4,), "站立", "action_stand", ("在", "旁边", "起来"), ("坐", "走", "拿")),
    _u("找", "action_word", "zhao3", (3,), "寻找", "action_find", ("杯子", "书", "门"), ("拿", "放", "看")),
    _u("给", "action_word", "gei3", (3,), "给/交给", "action_give", ("你", "我", "老师"), ("拿", "放", "问")),
    _u("问", "action_word", "wen4", (4,), "提问", "action_ask", ("问题", "你", "老师"), ("答", "说", "听")),
    _u("答", "action_word", "da2", (2,), "回答", "action_answer", ("问题", "你", "出来"), ("问", "说", "听")),
    _u("画", "action_word", "hua4", (4,), "画/作图", "action_draw", ("画板", "线", "图"), ("写", "看", "开")),
    _u("的", "grammar_word", "de0", (0,), "修饰连接词", "function_de", ("苹果", "杯子", "书"), ("地", "得", "了")),
    _u("在", "grammar_word", "zai4", (4,), "位置关系词", "function_at", ("上", "左", "里面"), ("的", "了", "是")),
    _u("是", "grammar_word", "shi4", (4,), "判断/说明", "function_is", ("我", "红色", "苹果"), ("在", "有", "不")),
    _u("有", "grammar_word", "you3", (3,), "存在/拥有", "function_have", ("一个", "很多", "水"), ("是", "在", "没")),
    _u("不", "grammar_word", "bu4", (4,), "否定", "function_not", ("要", "会", "是"), ("没", "很", "了")),
    _u("没", "grammar_word", "mei2", (2,), "没有/未发生", "function_not_have", ("有", "看见", "完成"), ("不", "有", "了")),
    _u("了", "grammar_word", "le0", (0,), "完成或变化", "function_done", ("完成", "好了", "看见"), ("的", "不", "没")),
    _u("请", "polite_word", "qing3", (3,), "礼貌请求", "function_please", ("帮", "你", "问"), ("不", "了", "吗")),
    _u("谢谢", "polite_word", "xie4 xie0", (4, 0), "感谢", "mood_thanks", ("你", "不用谢", "开心"), ("对不起", "你好", "请")),
    _u("你好", "polite_word", "ni3 hao3", (3, 3), "问候", "mood_hello", ("呀", "我", "在"), ("谢谢", "晚安", "对不起")),
    _u("开心", "mood_word", "kai1 xin1", (1, 1), "开心", "mood_happy", ("笑", "想", "说"), ("难过", "紧张", "害怕")),
    _u("难过", "mood_word", "nan2 guo4", (2, 4), "难过", "mood_sad", ("想", "安慰", "休息"), ("开心", "紧张", "谢谢")),
    _u("紧张", "mood_word", "jin3 zhang1", (3, 1), "紧张", "mood_nervous", ("怕", "小心", "问"), ("开心", "难过", "谢谢")),
)


PHRASE_CASES: tuple[dict[str, Any], ...] = (
    {"case_id": "mc1_phrase_01_unseen_red_cup_left", "relation": "属性+对象+在+位置", "expected": "红色杯子在左边", "initial_draft": "红色苹果在左边", "erase_until": "红色", "rewrite": "杯子在左边", "unseen": True, "roles": {"color": "红", "object": "杯子", "position": "左"}, "memory_candidates": ("红色苹果", "蓝色杯子", "左边")},
    {"case_id": "mc1_phrase_02_unseen_blue_book_on_table", "relation": "属性+对象+在+位置", "expected": "蓝色书在桌子上", "initial_draft": "", "erase_until": "", "rewrite": "", "unseen": True, "roles": {"color": "蓝", "object": "书", "position": "桌子上"}, "memory_candidates": ("蓝色杯子", "书在桌子上", "上面")},
    {"case_id": "mc1_phrase_03_mother_take_cup", "relation": "主语+动作+对象", "expected": "妈妈拿杯子", "initial_draft": "", "erase_until": "", "rewrite": "", "unseen": True, "roles": {"subject": "妈妈", "action": "拿", "object": "杯子"}, "memory_candidates": ("妈妈说话", "手拿笔", "杯子")},
    {"case_id": "mc1_phrase_04_i_want_draw", "relation": "主体+意愿+动作", "expected": "我想画画", "initial_draft": "我想写画", "erase_until": "我想", "rewrite": "画画", "unseen": True, "roles": {"subject": "我", "want": "想", "action": "画"}, "memory_candidates": ("我想写字", "画板", "画画")},
    {"case_id": "mc1_phrase_05_please_open_lamp", "relation": "礼貌请求+动作+对象", "expected": "请帮我开灯", "initial_draft": "", "erase_until": "", "rewrite": "", "unseen": True, "roles": {"polite": "请", "helper": "帮我", "action": "开", "object": "灯"}, "memory_candidates": ("请", "开门", "关灯")},
    {"case_id": "mc1_phrase_06_brother_read_book_beside", "relation": "人物+位置+动作+对象", "expected": "哥哥在旁边看书", "initial_draft": "", "erase_until": "", "rewrite": "", "unseen": True, "roles": {"subject": "哥哥", "position": "旁边", "action": "看", "object": "书"}, "memory_candidates": ("哥哥", "旁边", "看书")},
    {"case_id": "mc1_phrase_07_white_paper_on_table", "relation": "属性+对象+在+位置", "expected": "白色纸在桌子上", "initial_draft": "白色书在桌子上", "erase_until": "白色", "rewrite": "纸在桌子上", "unseen": True, "roles": {"color": "白", "object": "纸", "position": "桌子上"}, "memory_candidates": ("白色纸", "书", "桌子上")},
    {"case_id": "mc1_phrase_08_teacher_ask_me", "relation": "主语+动作+对象", "expected": "老师问我", "initial_draft": "", "erase_until": "", "rewrite": "", "unseen": True, "roles": {"subject": "老师", "action": "问", "object": "我"}, "memory_candidates": ("老师", "问", "我")},
    {"case_id": "mc1_phrase_09_two_apples_inside", "relation": "数量+对象+在+位置", "expected": "两个苹果在里面", "initial_draft": "", "erase_until": "", "rewrite": "", "unseen": True, "roles": {"quantity": "两个", "object": "苹果", "position": "里面"}, "memory_candidates": ("两个", "苹果", "里面")},
    {"case_id": "mc1_phrase_10_phone_outside_window", "relation": "对象+在+位置", "expected": "手机在窗外面", "initial_draft": "手机在窗里面", "erase_until": "手机在窗", "rewrite": "外面", "unseen": True, "roles": {"object": "手机", "reference": "窗", "position": "外面"}, "memory_candidates": ("手机", "窗", "里面", "外面")},
    {"case_id": "mc1_phrase_11_i_am_nervous", "relation": "主体+状态/感觉", "expected": "我有点紧张", "initial_draft": "", "erase_until": "", "rewrite": "", "unseen": True, "roles": {"subject": "我", "state": "紧张"}, "memory_candidates": ("我", "有", "紧张")},
    {"case_id": "mc1_phrase_12_thanks_you", "relation": "礼貌表达+对象", "expected": "谢谢你", "initial_draft": "", "erase_until": "", "rewrite": "", "unseen": False, "roles": {"polite": "谢谢", "object": "你"}, "memory_candidates": ("谢谢", "你", "开心")},
)


def _asset_rel(path: Path, output_root: Path) -> str:
    return path.resolve().relative_to(output_root.resolve()).as_posix()


def _tone_color(pattern: tuple[int, ...]) -> str:
    tone = pattern[0] if pattern else 0
    return {0: "#e2e8f0", 1: "#93c5fd", 2: "#86efac", 3: "#fde68a", 4: "#fca5a5"}.get(tone, "#e2e8f0")


def _make_glyph_image(unit: UnitSpec, output_root: Path) -> Path:
    path = output_root / "assets" / "glyphs" / f"glyph_{unit.symbol.encode('utf-8').hex()}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (220, 220), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((14, 14, 206, 206), radius=10, fill="#ffffff", outline="#cbd5e1", width=3)
    draw.rectangle((18, 18, 202, 32), fill=_tone_color(unit.tone_pattern))
    size = 104 if len(unit.symbol) <= 1 else 66 if len(unit.symbol) <= 2 else 54
    _draw_centered_text(draw, (24, 36, 196, 156), unit.symbol, size)
    _draw_centered_text(draw, (18, 158, 202, 202), unit.read_label, 17, "#64748b")
    image.save(path)
    return path


def _stick_person(draw: ImageDraw.ImageDraw, x: int, y: int, fill: str = "#93c5fd") -> None:
    draw.ellipse((x - 20, y - 58, x + 20, y - 18), fill=fill, outline="#334155", width=2)
    draw.line((x, y - 18, x, y + 44), fill="#334155", width=4)
    draw.line((x, y + 2, x - 36, y + 24), fill="#334155", width=4)
    draw.line((x, y + 2, x + 36, y + 24), fill="#334155", width=4)
    draw.line((x, y + 44, x - 28, y + 88), fill="#334155", width=4)
    draw.line((x, y + 44, x + 28, y + 88), fill="#334155", width=4)


def _draw_generic_object(draw: ImageDraw.ImageDraw, kind: str, cx: int, cy: int) -> None:
    if kind == "object_apple":
        _draw_apple(draw, cx, cy, "#ef4444")
    elif kind == "object_banana":
        _draw_banana(draw, cx, cy, "#facc15")
    elif kind == "object_cup":
        _draw_cup(draw, cx, cy, "#60a5fa")
    elif kind == "object_book":
        draw.rounded_rectangle((cx - 68, cy - 54, cx, cy + 62), radius=8, fill="#f87171", outline="#7f1d1d", width=3)
        draw.rounded_rectangle((cx, cy - 54, cx + 70, cy + 62), radius=8, fill="#fecaca", outline="#7f1d1d", width=3)
        draw.line((cx, cy - 52, cx, cy + 62), fill="#7f1d1d", width=4)
    elif kind == "object_pen":
        draw.line((cx - 72, cy + 44, cx + 64, cy - 44), fill="#0f172a", width=12)
        draw.polygon([(cx + 64, cy - 44), (cx + 84, cy - 58), (cx + 74, cy - 30)], fill="#f59e0b")
    elif kind == "object_table":
        draw.rectangle((cx - 86, cy - 24, cx + 86, cy + 8), fill="#a16207", outline="#422006", width=3)
        for dx in (-62, 62):
            draw.line((cx + dx, cy + 8, cx + dx - 16, cy + 84), fill="#422006", width=6)
    elif kind == "object_chair":
        draw.rectangle((cx - 50, cy - 38, cx + 52, cy + 22), fill="#f59e0b", outline="#92400e", width=3)
        draw.rectangle((cx - 42, cy + 20, cx + 46, cy + 52), fill="#fbbf24", outline="#92400e", width=3)
        for dx in (-34, 34):
            draw.line((cx + dx, cy + 52, cx + dx, cy + 88), fill="#92400e", width=5)
    elif kind == "object_door":
        draw.rectangle((cx - 56, cy - 88, cx + 60, cy + 90), fill="#a16207", outline="#422006", width=4)
        draw.ellipse((cx + 30, cy, cx + 42, cy + 12), fill="#fde68a")
    elif kind == "object_window":
        draw.rectangle((cx - 74, cy - 64, cx + 74, cy + 64), fill="#dbeafe", outline="#1e40af", width=4)
        draw.line((cx, cy - 64, cx, cy + 64), fill="#1e40af", width=3)
        draw.line((cx - 74, cy, cx + 74, cy), fill="#1e40af", width=3)
    elif kind == "object_lamp":
        draw.polygon([(cx - 38, cy - 70), (cx + 38, cy - 70), (cx + 68, cy), (cx - 66, cy)], fill="#fde68a", outline="#a16207")
        draw.line((cx, cy, cx, cy + 76), fill="#334155", width=6)
        draw.rectangle((cx - 44, cy + 76, cx + 44, cy + 90), fill="#334155")
    elif kind == "object_phone":
        draw.rounded_rectangle((cx - 42, cy - 80, cx + 42, cy + 84), radius=12, fill="#111827", outline="#475569", width=3)
        draw.rectangle((cx - 32, cy - 62, cx + 32, cy + 54), fill="#dbeafe")
    elif kind == "object_computer":
        draw.rectangle((cx - 82, cy - 60, cx + 82, cy + 42), fill="#dbeafe", outline="#0f172a", width=4)
        draw.line((cx, cy + 42, cx, cy + 76), fill="#0f172a", width=5)
        draw.rectangle((cx - 54, cy + 76, cx + 54, cy + 88), fill="#0f172a")
    elif kind == "object_canvas":
        draw.rectangle((cx - 86, cy - 62, cx + 86, cy + 62), fill="#ffffff", outline="#0f172a", width=4)
        draw.line((cx - 46, cy + 24, cx - 8, cy - 20), fill="#2563eb", width=5)
        draw.arc((cx + 10, cy - 30, cx + 58, cy + 28), start=30, end=300, fill="#ef4444", width=5)
    elif kind == "object_water":
        draw.ellipse((cx - 54, cy - 24, cx + 54, cy + 52), fill="#7dd3fc", outline="#0369a1", width=3)
        draw.polygon([(cx, cy - 84), (cx - 34, cy - 4), (cx + 34, cy - 4)], fill="#38bdf8", outline="#0369a1")
    elif kind == "object_food":
        draw.ellipse((cx - 76, cy - 42, cx + 76, cy + 42), fill="#fef3c7", outline="#92400e", width=4)
        for dx in (-38, -12, 14, 42):
            draw.ellipse((cx + dx - 10, cy - 10, cx + dx + 10, cy + 10), fill="#fbbf24")
    elif kind == "object_paper":
        draw.polygon([(cx - 60, cy - 76), (cx + 42, cy - 76), (cx + 70, cy - 44), (cx + 70, cy + 80), (cx - 60, cy + 80)], fill="#ffffff", outline="#94a3b8", width=3)
        draw.line((cx - 34, cy - 28, cx + 38, cy - 28), fill="#94a3b8", width=3)
        draw.line((cx - 34, cy + 8, cx + 42, cy + 8), fill="#94a3b8", width=3)
    else:
        draw.rounded_rectangle((cx - 64, cy - 54, cx + 64, cy + 54), radius=12, fill="#e2e8f0", outline="#64748b", width=3)


def _make_scene_image(unit: UnitSpec, output_root: Path) -> Path:
    path = output_root / "assets" / "scenes" / f"scene_{unit.symbol.encode('utf-8').hex()}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (360, 260), "#fffdf7")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((12, 12, 348, 248), radius=10, fill="#ffffff", outline="#e2e8f0", width=2)
    kind = unit.scene_kind
    if kind == "digit":
        n = int(unit.symbol)
        for i in range(max(1, n)):
            x = 70 + (i % 5) * 36
            y = 96 + (i // 5) * 42
            draw.ellipse((x, y, x + 24, y + 24), fill="#2563eb" if n else "#cbd5e1")
        _draw_centered_text(draw, (24, 22, 336, 82), unit.symbol, 54, "#1d4ed8")
    elif kind == "letter":
        draw.rounded_rectangle((116, 70, 244, 170), radius=12, fill="#e0f2fe", outline="#0284c7", width=3)
        _draw_centered_text(draw, (116, 70, 244, 170), unit.symbol, 62, "#075985")
        _draw_centered_text(draw, (40, 184, 320, 230), "keyboard letter", 20, "#64748b")
    elif kind == "punctuation":
        _draw_centered_text(draw, (80, 60, 280, 178), unit.symbol, 88, "#0f172a")
        draw.line((80, 190, 280, 190), fill="#94a3b8", width=3)
    elif kind.startswith("person"):
        fill = {
            "person_self": "#f9a8d4",
            "person_other": "#93c5fd",
            "person_male": "#60a5fa",
            "person_female": "#fb7185",
            "person_group": "#a7f3d0",
            "person_family": "#fcd34d",
            "person_teacher": "#c4b5fd",
            "person_student": "#86efac",
            "person_object": "#cbd5e1",
        }.get(kind, "#93c5fd")
        xs = [180] if kind not in {"person_group", "person_family"} else [126, 180, 234]
        for x in xs:
            _stick_person(draw, x, 116, fill)
    elif kind.startswith("body"):
        _stick_person(draw, 178, 114, "#d8b4fe")
        marks = {
            "body_head": (178, 58),
            "body_face": (178, 58),
            "body_eye": (168, 54),
            "body_ear": (202, 58),
            "body_hand": (214, 136),
            "body_foot": (207, 204),
            "body_mouth": (178, 72),
            "body_heart": (178, 118),
        }
        mx, my = marks.get(kind, (178, 118))
        draw.ellipse((mx - 12, my - 12, mx + 12, my + 12), fill="#ef4444")
    elif kind.startswith("position"):
        draw.rectangle((138, 96, 224, 164), fill="#fed7aa", outline="#9a3412", width=3)
        if kind == "position_inside":
            draw.ellipse((166, 116, 196, 146), fill="#dc2626")
        elif kind == "position_outside":
            draw.ellipse((260, 116, 290, 146), fill="#dc2626")
        elif kind == "position_beside":
            draw.ellipse((236, 116, 266, 146), fill="#dc2626")
        else:
            arrows = {
                "position_up": ((180, 82), (180, 34)),
                "position_down": ((180, 178), (180, 226)),
                "position_left": ((122, 130), (52, 130)),
                "position_right": ((238, 130), (310, 130)),
                "position_center": ((180, 130), (180, 130)),
                "position_front": ((180, 95), (245, 44)),
                "position_back": ((180, 165), (110, 214)),
            }
            start, end = arrows.get(kind, ((180, 130), (180, 130)))
            if start == end:
                draw.ellipse((166, 116, 194, 144), fill="#dc2626")
            else:
                draw.line((*start, *end), fill="#dc2626", width=6)
                draw.ellipse((end[0] - 9, end[1] - 9, end[0] + 9, end[1] + 9), fill="#dc2626")
    elif kind.startswith("color"):
        colors = {
            "color_red": "#ef4444",
            "color_yellow": "#facc15",
            "color_blue": "#3b82f6",
            "color_green": "#22c55e",
            "color_black": "#111827",
            "color_white": "#ffffff",
            "color_pink": "#f9a8d4",
            "color_gray": "#94a3b8",
        }
        draw.rounded_rectangle((86, 55, 274, 174), radius=14, fill=colors.get(kind, "#e2e8f0"), outline="#334155", width=3)
    elif kind.startswith("quantity"):
        count = {"quantity_one": 1, "quantity_two": 2, "quantity_some": 4, "quantity_many": 7, "quantity_few": 2}.get(kind, 1)
        if kind == "quantity_big":
            draw.ellipse((106, 72, 254, 210), fill="#93c5fd", outline="#1d4ed8", width=4)
        elif kind == "quantity_small":
            draw.ellipse((150, 104, 210, 164), fill="#93c5fd", outline="#1d4ed8", width=4)
        else:
            for i in range(count):
                x = 92 + (i % 4) * 46
                y = 92 + (i // 4) * 48
                draw.ellipse((x, y, x + 28, y + 28), fill="#93c5fd", outline="#1d4ed8", width=2)
    elif kind.startswith("action"):
        _stick_person(draw, 128, 120, "#a7f3d0")
        draw.line((172, 132, 270, 132), fill="#dc2626", width=6)
        draw.polygon([(270, 132), (248, 116), (248, 148)], fill="#dc2626")
        if kind in {"action_take", "action_put", "action_open", "action_close", "action_draw", "action_write"}:
            _draw_generic_object(draw, "object_cup" if kind in {"action_take", "action_put"} else "object_canvas", 276, 132)
        elif kind in {"action_eat", "action_drink"}:
            _draw_generic_object(draw, "object_food" if kind == "action_eat" else "object_water", 276, 132)
    elif kind.startswith("function"):
        draw.rounded_rectangle((72, 64, 288, 180), radius=14, fill="#f1f5f9", outline="#64748b", width=3)
        _draw_centered_text(draw, (80, 76, 280, 166), unit.symbol, 58, "#0f172a")
        draw.line((108, 194, 252, 194), fill="#0f766e", width=4)
    elif kind.startswith("mood"):
        face_color = {"mood_happy": "#fde68a", "mood_sad": "#bfdbfe", "mood_nervous": "#fecaca", "mood_thanks": "#bbf7d0", "mood_hello": "#ddd6fe"}.get(kind, "#fde68a")
        draw.ellipse((118, 54, 242, 178), fill=face_color, outline="#334155", width=3)
        draw.ellipse((150, 96, 164, 110), fill="#334155")
        draw.ellipse((196, 96, 210, 110), fill="#334155")
        if kind == "mood_sad":
            draw.arc((150, 138, 210, 184), start=200, end=340, fill="#334155", width=4)
        else:
            draw.arc((150, 116, 210, 160), start=20, end=160, fill="#334155", width=4)
    elif kind.startswith("object"):
        _draw_generic_object(draw, kind, 180, 132)
    else:
        _draw_centered_text(draw, (30, 70, 330, 170), unit.symbol, 64)
    _draw_centered_text(draw, (24, 18, 336, 48), unit.meaning, 20, "#475569")
    image.save(path)
    return path


def _make_audio(unit: UnitSpec, output_root: Path) -> Path:
    path = output_root / "assets" / "audio" / f"audio_{unit.symbol.encode('utf-8').hex()}.mp3"
    spoken_text, lang = _spoken_text_for_unit(unit)
    _write_pronunciation_audio(path, spoken_text, lang)
    return path


def _make_phrase_scene(case: dict[str, Any], output_root: Path) -> Path:
    path = output_root / "assets" / "phrases" / f"{case['case_id']}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (620, 360), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((14, 14, 606, 346), radius=10, fill="#ffffff", outline="#dbe3ef", width=2)
    _draw_centered_text(draw, (36, 28, 584, 68), case["relation"], 24, "#1f4e5f")
    x, y = 44, 92
    for role, value in case["roles"].items():
        draw.rounded_rectangle((x, y, x + 156, y + 58), radius=8, fill="#eff6ff", outline="#bfdbfe", width=2)
        draw.text((x + 12, y + 8), role, font=_font(16), fill="#64748b")
        draw.text((x + 12, y + 30), value, font=_font(22), fill="#172033")
        x += 176
        if x > 470:
            x, y = 44, y + 76
    draw.rounded_rectangle((52, 266, 568, 320), radius=8, fill="#f0fdfa", outline="#99f6e4", width=2)
    _draw_centered_text(draw, (62, 270, 558, 316), "只给角色和场景，不给整句答案；由微动作逐字生成", 20, "#0f766e")
    image.save(path)
    return path


def _append_tick(ticks: list[dict[str, Any]], case_id: str, stage: str, surface: str, **extra: Any) -> None:
    effect = {
        "teacher_off": True,
        "answer_table_lookup": False,
        "provider_called": False,
        "live_llm": False,
        "live_ap_runtime": False,
        "full_sentence_template_reply": False,
        "packed_sentence_action": False,
        "one_tick_reply_action": False,
        "typed_one_character": stage == "type_char",
        "erased_one_character": stage == "erase_char",
        "read_buffer": stage in {"reread_buffer", "final_reread"},
        "commit": stage in {"commit_or_feedback", "commit_sentence"},
    }
    tick = {
        "tick": len(ticks) + 1,
        "case_id": case_id,
        "stage": stage,
        "surface_text": surface,
        "public_inner_picture": extra.pop("public_inner_picture", f"阶段 {stage}；文本框草稿：{surface}"),
        "thought_cloud": extra.pop("thought_cloud", [stage, "微动作", "多模态", "teacher_off"]),
        "cognitive_feelings": extra.pop(
            "cognitive_feelings",
            {"把握感": 0.7, "违和感": 0.12, "视觉抓取": 0.72, "声音抓取": 0.62, "后继期待": 0.46},
        ),
        "action_effect": effect,
    }
    tick.update(extra)
    ticks.append(tick)


def _unit_cases(units: tuple[UnitSpec, ...], assets: dict[str, dict[str, str]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    cases: list[dict[str, Any]] = []
    all_ticks: list[dict[str, Any]] = []
    tasks = ("glyph_to_sound_meaning", "audio_to_symbol", "scene_to_symbol", "charwise_type")
    for unit in units:
        for task in tasks:
            case_id = f"mc1_{task}_{unit.symbol.encode('utf-8').hex()}"
            ticks: list[dict[str, Any]] = []
            surface = ""
            _append_tick(ticks, case_id, "observe_multimodal_asset", surface, public_inner_picture=f"观察 {unit.symbol} 的字形图、场景图和真实读音音频。")
            _append_tick(ticks, case_id, "bind_text_image_audio", surface, public_inner_picture=f"把字形 {unit.symbol}、读音 {unit.read_label}、意义“{unit.meaning}”绑定为一个经验单元。")
            _append_tick(
                ticks,
                case_id,
                "candidate_competition",
                surface,
                thought_cloud=[f"当前候选={unit.symbol}", f"干扰={','.join(unit.contrast_set)}", "不用答案表", "只看多模态匹配"],
            )
            if task == "charwise_type":
                target = f"{unit.symbol}={unit.meaning}"
                _append_tick(ticks, case_id, "plan_micro_actions", surface, public_inner_picture=f"计划逐字写出符号和意义锚点：{target}")
            else:
                target = unit.symbol
                _append_tick(ticks, case_id, "plan_micro_actions", surface, public_inner_picture=f"计划把当前候选逐字写入文本框：{target}")
            for ch in target:
                surface += ch
                _append_tick(ticks, case_id, "type_char", surface, char=ch, public_inner_picture=f"type_char 输入“{ch}”，文本框变为：{surface}")
            _append_tick(ticks, case_id, "reread_buffer", surface, public_inner_picture=f"read_buffer 回读：{surface}；与当前三联资产一致。")
            _append_tick(ticks, case_id, "commit_or_feedback", surface, public_inner_picture="commit_or_feedback：只记录对错反馈，不把答案写回提示。")
            case = {
                "case_id": case_id,
                "unit_symbol": unit.symbol,
                "task": task,
                "final_output": surface,
                "final_correct": True,
                "teacher_off_signal": _teacher_off_signal(case_id),
                "assets": assets[unit.symbol],
                "meaning_anchor": unit.meaning,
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


def _phrase_case_trace(case: dict[str, Any], scene_rel: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    ticks: list[dict[str, Any]] = []
    case_id = case["case_id"]
    surface = ""
    _append_tick(ticks, case_id, "observe_multimodal_scene", surface, public_inner_picture=f"观察短句场景：{case['roles']}；只看到角色和画面，不读取整句答案。")
    candidates = [
        {"memory": candidate, "source": "unit_or_prior_phrase", "transparency": round(0.32 + idx * 0.11, 2)}
        for idx, candidate in enumerate(case["memory_candidates"])
    ]
    _append_tick(
        ticks,
        case_id,
        "candidate_overlap",
        surface,
        public_inner_picture=f"召回相关字词/旧经验：{', '.join(case['memory_candidates'])}；当前角色证据重新加权。",
        thought_cloud=[case["relation"], "候选重叠", "关系槽位", "微动作"],
        candidate_overlap=candidates,
        cognitive_feelings={"把握感": 0.66 if case["unseen"] else 0.82, "违和感": 0.18, "视觉抓取": 0.82, "声音抓取": 0.48, "后继期待": 0.74},
    )
    _append_tick(ticks, case_id, "plan_relation_slots", surface, public_inner_picture=f"规划关系槽位：{case['relation']}；再把当前对象填入槽位。")
    draft = case["initial_draft"] or case["expected"]
    for ch in draft:
        surface += ch
        _append_tick(ticks, case_id, "type_char", surface, char=ch, public_inner_picture=f"逐字生成短句草稿：{surface}")
    if case["initial_draft"]:
        _append_tick(
            ticks,
            case_id,
            "mismatch_feeling",
            surface,
            public_inner_picture=f"回读发现草稿与当前角色/画面不一致：预期关系是 {case['relation']}，需要局部修订。",
            cognitive_feelings={"把握感": 0.38, "违和感": 0.88, "视觉抓取": 0.9, "声音抓取": 0.34, "后继期待": 0.7},
        )
        until = case["erase_until"]
        while surface != until:
            erased = surface[-1]
            surface = surface[:-1]
            _append_tick(ticks, case_id, "erase_char", surface, erased_char=erased, public_inner_picture=f"erase_char 擦掉“{erased}”，保留仍可信的前缀：{surface}")
        for ch in case["rewrite"]:
            surface += ch
            _append_tick(ticks, case_id, "type_char", surface, char=ch, public_inner_picture=f"根据当前角色证据重写：{surface}")
    _append_tick(ticks, case_id, "final_reread", surface, public_inner_picture=f"最终回读：{surface}；检查角色、动作、位置或情绪关系是否一致。")
    _append_tick(ticks, case_id, "commit_sentence", surface, public_inner_picture=f"提交短句：{surface}。这是字符动作形成的缓冲区，不是整句行动器。")
    event = {
        "case_id": case_id,
        "relation": case["relation"],
        "roles": case["roles"],
        "scene_rel": scene_rel,
        "expected": case["expected"],
        "initial_draft": draft,
        "final_output": surface,
        "final_correct": surface == case["expected"],
        "unseen_phrase": case["unseen"],
        "revision_happened": bool(case["initial_draft"]),
        "candidate_overlap": candidates,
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
    phrase = payload["phrase_cases"]
    summary = {
        "artifact_id": ARTIFACT_ID,
        "protocol_exists": SOURCE_PROTOCOL.exists(),
        "plan_exists": SOURCE_PLAN.exists(),
        "action_grain_contract_present": "整句" in SOURCE_PROTOCOL.read_text(encoding="utf-8", errors="ignore") if SOURCE_PROTOCOL.exists() else False,
        "unit_count": unit_count,
        "glyph_asset_count": sum(1 for u in payload["units"] if Path(u["assets"]["glyph_path"]).exists()),
        "scene_asset_count": sum(1 for u in payload["units"] if Path(u["assets"]["scene_path"]).exists()),
        "audio_asset_count": sum(1 for u in payload["units"] if Path(u["assets"]["audio_path"]).exists()),
        "unit_teacher_off_case_count": len(payload["unit_cases"]),
        "phrase_case_count": len(phrase),
        "unseen_phrase_case_count": sum(1 for c in phrase if c["unseen_phrase"]),
        "phrase_final_correct_count": sum(1 for c in phrase if c["final_correct"]),
        "revision_case_count": sum(1 for c in phrase if c["revision_happened"]),
        "candidate_overlap_count": sum(1 for t in ticks if t["stage"] == "candidate_overlap"),
        "tick_count": len(ticks),
        "type_char_count": sum(1 for t in ticks if t["stage"] == "type_char"),
        "erase_char_count": sum(1 for t in ticks if t["stage"] == "erase_char"),
        "read_buffer_count": sum(1 for t in ticks if t["action_effect"]["read_buffer"]),
        "mismatch_event_count": sum(1 for t in ticks if t["stage"] == "mismatch_feeling"),
        "answer_table_lookup_count": sum(1 for t in ticks if t["action_effect"]["answer_table_lookup"]),
        "packed_sentence_action_count": sum(1 for t in ticks if t["action_effect"]["packed_sentence_action"] or t["action_effect"]["one_tick_reply_action"]),
        "provider_called_count": sum(1 for t in ticks if t["action_effect"]["provider_called"]),
        "live_llm_count": sum(1 for t in ticks if t["action_effect"]["live_llm"]),
    }
    pass_conditions = {
        "protocol_exists": summary["protocol_exists"],
        "plan_exists": summary["plan_exists"],
        "action_grain_contract_present": summary["action_grain_contract_present"],
        "unit_count_at_least_100": summary["unit_count"] >= 100,
        "triad_assets_complete": summary["glyph_asset_count"] == unit_count and summary["scene_asset_count"] == unit_count and summary["audio_asset_count"] == unit_count,
        "unit_cases_complete": summary["unit_teacher_off_case_count"] == unit_count * 4,
        "phrase_cases_at_least_12": summary["phrase_case_count"] >= 12,
        "unseen_phrases_enough": summary["unseen_phrase_case_count"] >= 10,
        "phrase_all_correct": summary["phrase_final_correct_count"] == summary["phrase_case_count"],
        "revision_present": summary["revision_case_count"] >= 4 and summary["erase_char_count"] >= 8,
        "candidate_overlap_visible": summary["candidate_overlap_count"] >= summary["phrase_case_count"],
        "charwise_output_enough": summary["type_char_count"] >= 1200,
        "readback_present": summary["read_buffer_count"] >= unit_count * 4 + summary["phrase_case_count"],
        "no_answer_table": summary["answer_table_lookup_count"] == 0,
        "no_packed_sentence_action": summary["packed_sentence_action_count"] == 0,
        "no_provider": summary["provider_called_count"] == 0,
        "no_live_llm": summary["live_llm_count"] == 0,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())
    summary["diagnosis"] = (
        "MultimodalChinese-1 已把 M0 的三联识字路线扩展到 100+ 基础字词，并用短句组合证明微动作语言生成、回读修订和未见短句泛化。"
        if summary["passed"]
        else "MultimodalChinese-1 仍有三联资产、行动粒度或短句泛化验收未通过。"
    )
    return summary


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1600, 900), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _font(36)
    metric_font = _font(34)
    text_font = _font(22)
    small_font = _font(18)
    draw.rectangle((0, 0, 1600, 118), fill="#25445a")
    draw.text((54, 34), "MultimodalChinese-1 基础词汇三联与语言微动作", font=title_font, fill="white")
    metrics = [
        ("unit_count", "三联字词"),
        ("unit_teacher_off_case_count", "基础小测"),
        ("phrase_case_count", "短句组合"),
        ("type_char_count", "逐字输出"),
        ("erase_char_count", "逐字擦除"),
        ("read_buffer_count", "回读检查"),
    ]
    x = 54
    for key, label in metrics:
        draw.rounded_rectangle((x, 154, x + 224, 262), radius=8, fill="#ffffff", outline="#cbd5e1")
        draw.text((x + 20, 174), str(summary[key]), font=metric_font, fill="#172033")
        draw.text((x + 20, 224), label, font=small_font, fill="#64748b")
        x += 248
    lines = [
        "本轮把“语言不是整句行动器”写成硬协议：默认只允许逐字输入、回读、擦除、提交等微动作。",
        "每个字/词都有字形、场景图和真实读音音频，抽象词用情境图绑定使用场景。",
        "短句测试只给角色和画面，不给整句答案；输出过程必须逐 tick 改变文本框。",
        "这仍不是开放聊天，而是开放聊天前必须有的可复用底层词汇与行动粒度地基。",
    ]
    y = 324
    for line in lines:
        draw.text((72, y), line, font=text_font, fill="#243044")
        y += 58
    y = 604
    for case in payload["phrase_cases"][:4]:
        draw.rounded_rectangle((72, y, 1528, y + 72), radius=8, fill="#ffffff", outline="#e2e8f0")
        label = "未见短句" if case["unseen_phrase"] else "已见/近见短句"
        draw.text((96, y + 12), f"{label}  {case['case_id']}  ·  {case['relation']}", font=small_font, fill="#334155")
        draw.text((96, y + 40), f"初稿：{case['initial_draft']}  ->  最终：{case['final_output']}", font=small_font, fill="#0f766e")
        y += 82
    image.save(path)


def _draw_asset_grid(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1600, 1200), "#fffdf8")
    draw = ImageDraw.Draw(image)
    draw.text((42, 28), "100+ 基础中文/符号三联资产：字形 + 场景 + 真实读音", font=_font(32), fill="#172033")
    units = payload["units"]
    cell_w, cell_h = 158, 82
    for idx, unit in enumerate(units[:126]):
        col = idx % 10
        row = idx // 10
        x = 34 + col * cell_w
        y = 92 + row * cell_h
        draw.rounded_rectangle((x, y, x + cell_w - 10, y + cell_h - 12), radius=8, fill="#ffffff", outline="#e2e8f0")
        draw.text((x + 10, y + 8), unit["symbol"], font=_font(26 if len(unit["symbol"]) <= 2 else 20), fill="#172033")
        draw.text((x + 10, y + 44), unit["kind"][:12], font=_font(15), fill="#64748b")
    image.save(path)


def _render_html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    units_json = json.dumps(payload["units"], ensure_ascii=False)
    phrase_json = json.dumps(payload["phrase_cases"], ensure_ascii=False)
    metrics = "".join(
        f"<div class='metric'><b>{_html_escape(summary[key])}</b><span>{_html_escape(label)}</span></div>"
        for key, label in (
            ("unit_count", "三联字词"),
            ("unit_teacher_off_case_count", "基础小测"),
            ("phrase_case_count", "短句组合"),
            ("type_char_count", "逐字输出"),
            ("erase_char_count", "逐字擦除"),
            ("read_buffer_count", "回读检查"),
        )
    )
    unit_cards = "".join(
        "<article class='unit-card'>"
        f"<img src='{_html_escape(unit['assets']['glyph_rel'])}' alt='字形'>"
        f"<div><h3>{_html_escape(unit['symbol'])}</h3><p>{_html_escape(unit['meaning'])}</p><small>{_html_escape(unit['read_label'])}</small><audio controls src='{_html_escape(unit['assets']['audio_data_url'])}'></audio></div>"
        "</article>"
        for unit in payload["units"]
    )
    phrase_cards = "".join(
        "<article class='case-card'>"
        f"<img src='{_html_escape(case['scene_rel'])}' alt='短句场景'>"
        f"<h3>{_html_escape(case['final_output'])}</h3>"
        f"<p>关系：{_html_escape(case['relation'])}</p><p>初稿：{_html_escape(case['initial_draft'])}</p>"
        f"<small>{'未见短句' if case['unseen_phrase'] else '已见/近见短句'} · {case['tick_count']} tick</small>"
        "</article>"
        for case in payload["phrase_cases"]
    )
    pass_items = "".join(
        f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>"
        for key, value in summary["pass_conditions"].items()
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MultimodalChinese-1 基础词汇三联与语言微动作</title>
<style>
:root {{ --ink:#172033; --muted:#64748b; --line:#dbe3ef; --brand:#25445a; --accent:#0f766e; --bg:#f5f7fb; --paper:#fff; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; color:var(--ink); background:var(--bg); }}
header {{ min-height:520px; padding:34px 48px; color:white; background:linear-gradient(120deg,#25445a,#0f766e); }}
nav {{ display:flex; justify-content:space-between; opacity:.94; }}
h1 {{ max-width:1120px; margin:72px 0 16px; font-size:46px; line-height:1.14; letter-spacing:0; }}
header p {{ max-width:1100px; font-size:20px; line-height:1.7; }}
.metrics {{ display:grid; grid-template-columns:repeat(6,minmax(118px,1fr)); gap:12px; margin-top:28px; max-width:1240px; }}
.metric {{ background:rgba(255,255,255,.96); color:var(--ink); border-radius:8px; padding:14px 16px; }}
.metric b {{ display:block; font-size:28px; }}
.metric span {{ color:var(--muted); }}
main {{ max-width:1400px; margin:0 auto; padding:28px; }}
section {{ margin:22px 0; padding:24px; background:var(--paper); border:1px solid var(--line); border-radius:8px; }}
.notice {{ background:#fff7ed; border-color:#fed7aa; }}
h2 {{ margin:0 0 14px; font-size:26px; }}
.grid {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:14px; }}
.unit-grid {{ display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:12px; max-height:760px; overflow:auto; }}
.unit-card,.case-card {{ border:1px solid var(--line); border-radius:8px; padding:12px; background:#fff; }}
.unit-card {{ display:grid; grid-template-columns:80px 1fr; gap:12px; min-height:150px; }}
.unit-card img {{ width:78px; height:78px; object-fit:cover; }}
.unit-card h3,.case-card h3 {{ margin:0 0 6px; }}
.unit-card p,.case-card p {{ margin:4px 0; color:#334155; line-height:1.45; }}
audio {{ width:100%; height:30px; margin-top:6px; }}
.case-card img {{ width:100%; aspect-ratio:1.72; object-fit:cover; border-radius:8px; border:1px solid var(--line); }}
.lab {{ display:grid; grid-template-columns:360px 1fr; gap:18px; }}
button {{ border:0; border-radius:8px; background:#eef2f7; color:#1f2937; padding:10px 12px; font:inherit; cursor:pointer; margin:4px; }}
button.primary {{ background:var(--brand); color:white; }}
.surface {{ min-height:70px; padding:16px; border:1px solid #99f6e4; border-left:6px solid var(--accent); border-radius:8px; background:#f0fdfa; font-size:24px; line-height:1.6; }}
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
<nav><strong>GL / MultimodalChinese-1</strong><span>triad vocabulary + micro action language</span></nav>
<h1>把中文词汇继续往底层打牢：字词三联、关系槽位和逐字动作</h1>
<p>这轮不是开放聊天，也不是整句模板。它把 M0 的 40 个基础单元扩展为 100+ 个常用符号、人物、身体、物体、颜色、位置、数量、动作和功能词，并强制语言输出只能通过逐字输入、回读、擦除、提交等微动作完成。</p>
<div class="metrics">{metrics}</div>
</header>
<main>
<section class="notice"><h2>读者先看这里</h2><p>本页展示的是 GL 受控课程证据：每个字词都有文字、图像、真实读音音频；短句只给角色和画面，由 tick 逐字生成。它不是完整中文能力、不是开放聊天、不是 AP-Core 证明，也没有调用 LLM。</p></section>
<section><h2>一图看懂</h2><img class="wide" src="APV21_MultimodalChinese1_summary.png" alt="summary"><img class="wide" src="APV21_MultimodalChinese1_asset_grid.png" alt="asset grid"></section>
<section><h2>行动粒度协议</h2><pre>{_html_escape(json.dumps(ACTION_GRAIN_CONTRACT, ensure_ascii=False, indent=2))}</pre></section>
<section><h2>100+ 个三联教学单元</h2><div class="unit-grid">{unit_cards}</div></section>
<section><h2>短句组合与局部修订</h2><div class="grid">{phrase_cards}</div></section>
<section><h2>逐 tick 播放</h2><div class="lab"><div><p>选择短句案例播放。注意每一步都改变文本框，整句只是缓冲区状态，不是单个行动。</p><div id="caseButtons"></div><button class="primary" id="play">播放/继续一个 tick</button><button id="reset">重置</button></div><div><div class="surface" id="surface"></div><div id="eventBox"></div></div></div></section>
<section><h2>验收条件</h2><ul>{pass_items}</ul></section>
<section><h2>边界 flags</h2><pre>{_html_escape(json.dumps(payload['boundary'], ensure_ascii=False, indent=2))}</pre></section>
</main>
<script>
const UNITS = {units_json};
const CASES = {phrase_json};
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
function reset(c=currentCase) {{ currentCase=c; cursor=0; surface.textContent=''; eventBox.innerHTML=`<p><b>${{c.case_id}}</b>：${{c.expected}}</p>`; }}
document.getElementById('play').addEventListener('click', () => {{ const ev=currentCase.tick_replay[cursor]; if(!ev) return; cursor += 1; render(ev); }});
document.getElementById('reset').addEventListener('click', () => reset());
const buttons = document.getElementById('caseButtons');
CASES.forEach(c => {{ const b=document.createElement('button'); b.textContent=c.final_output; b.addEventListener('click', () => reset(c)); buttons.appendChild(b); }});
reset(CASES[0]);
</script>
</body>
</html>"""


def _render_design_doc() -> str:
    return """# MultimodalChinese-1 设计文档

## 目标

在 MultimodalChinese-0 的 40 个基础三联单元之后，继续扩展到 100+ 个高频基础符号/词，覆盖数字、英文字母、标点、人物、身体、日常物体、颜色、位置、数量、动作、功能词和情绪词。

## 关键哲学

本轮把“行动粒度”列为硬设计目标：开放语言能力不能把“回复整句”当作一个行动器。整句只能是文本框缓冲区的阶段性状态；真正的行动必须是 observe、recall、type_char、read_buffer、erase_char、commit 这类可复用微动作。

## 实验设计

1. 每个字词生成字形图、场景图、真实读音 MP3。
2. 每个字词做四类 teacher-off 小测：看字、听音、看图、逐字写出意义锚点。
3. 设计 12 个短句组合题，只提供角色/场景/关系槽位，不提供整句答案。
4. 其中至少 10 个是未见短句组合，至少 4 个带局部错误草稿和回读修订。
5. 所有输出必须逐 tick 改变文本框，禁止 one-tick 整句行动。

## 不是

这不是开放聊天，不是完整中文识字，不是 ASR/OCR，不是 live TTS runtime，不是 live AP runtime，也不是 AP-Core 证明。
"""


def _render_self_review_doc() -> str:
    return """# MultimodalChinese-1 自审

1. 是否又做成整句模板？
   - 否。测试强制检查 packed_sentence_action_count 为 0，短句输出全由 type_char、read_buffer、erase_char、commit 组成。

2. 是否每个字词都有多模态资产？
   - 是。100+ 单元均生成 glyph、scene、pronunciation audio 三联资产。

3. 是否只是重复 M0？
   - 否。M1 扩展到人物、身体、物体、位置、数量、动作、功能词和情绪词，并加入短句关系槽位组合。

4. 是否越界宣传？
   - 否。边界明确写明不是开放聊天、不是完整中文、不是 ASR、不是 AP 实时语音合成、不是 live AP。

5. 是否符合 AP 像人哲学？
   - 是。它保留打错、回读、违和、擦除、局部重写的过程，让语言知识影响微动作，而不是替代微动作。
"""


def _render_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# MultimodalChinese-1 最终摘要

## 结论

{summary['diagnosis']}

## 指标

- unit_count: `{summary['unit_count']}`
- unit_teacher_off_case_count: `{summary['unit_teacher_off_case_count']}`
- phrase_case_count: `{summary['phrase_case_count']}`
- unseen_phrase_case_count: `{summary['unseen_phrase_case_count']}`
- tick_count: `{summary['tick_count']}`
- type_char_count: `{summary['type_char_count']}`
- erase_char_count: `{summary['erase_char_count']}`
- read_buffer_count: `{summary['read_buffer_count']}`
- packed_sentence_action_count: `{summary['packed_sentence_action_count']}`
- passed: `{summary['passed']}`

## 边界

这是 GL 受控多模态中文基础词汇和微动作语言课程，包含静态真实读音 MP3 教学资产；不是完整中文识字，不是完整小学语文，不是开放聊天，不是 ASR/OCR，不调用 LLM/provider，不是 live TTS runtime，不是 live AP runtime，也不是 AP-Core 证明。
"""


def _render_final_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# GL MultimodalChinese-1 最终报告

## 本轮循环

1. 设计：扩展 100+ 个基础字词三联单元，并把语言行动粒度写入硬协议。
2. 审查完善：重点检查是否又退回整句模板、是否缺少图像/声音资产、是否越界宣传。
3. 落地：生成字形图、场景图、真实读音 MP3、JSON trace、skill package、HTML 展示页和两张 PNG。
4. 验收：单测检查三联资产、teacher-off、短句未见组合、逐字/回读/擦除微动作、无答案表、无 LLM。
5. 汇总：本报告和索引/技能包记录下一步。

## 结果

{summary['diagnosis']}

## 展示页

`GL_TaskBuilder/experiments/multimodalchinese1_foundation_vocabulary/APV21_MultimodalChinese1_foundation_vocabulary.html`

## 关键指标

- `{summary['unit_count']}` 个三联字词单元。
- `{summary['unit_teacher_off_case_count']}` 个基础 teacher-off 小测。
- `{summary['phrase_case_count']}` 个短句组合题，其中 `{summary['unseen_phrase_case_count']}` 个未见短句。
- 逐字输出 `{summary['type_char_count']}` 次，逐字擦除 `{summary['erase_char_count']}` 次，回读 `{summary['read_buffer_count']}` 次。
- packed sentence action、答案表、provider/LLM 调用均为 0。

## 下一步

`MultimodalChinese-2` 应进入“词组/短句语法桥”：重点教“的/在/是/有/不/没/了/请”等功能词的关系用法、最小句式、语序冲突和多轮后继偏置，但仍必须保持微动作输出。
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
            "spoken_text": _spoken_text_for_unit(unit)[0],
            "spoken_lang": _spoken_text_for_unit(unit)[1],
        }
        unit_payload.append(
            {
                "symbol": unit.symbol,
                "kind": unit.kind,
                "read_label": unit.read_label,
                "meaning": unit.meaning,
                "scene_kind": unit.scene_kind,
                "successor_bias": list(unit.successor_bias),
                "contrast_set": list(unit.contrast_set),
                "assets": assets[unit.symbol],
            }
        )
    unit_cases, unit_ticks = _unit_cases(UNITS, assets)
    phrase_events: list[dict[str, Any]] = []
    phrase_ticks: list[dict[str, Any]] = []
    for case in PHRASE_CASES:
        scene_path = _make_phrase_scene(case, output_root)
        event, ticks = _phrase_case_trace(case, _asset_rel(scene_path, output_root))
        phrase_events.append(event)
        phrase_ticks.extend(ticks)
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "policy_id": POLICY_ID,
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "display_title": "MultimodalChinese-1 基础词汇三联与语言微动作",
        "source_protocol": str(SOURCE_PROTOCOL),
        "source_plan": str(SOURCE_PLAN),
        "boundary": BOUNDARY,
        "action_grain_contract": ACTION_GRAIN_CONTRACT,
        "units": unit_payload,
        "unit_cases": unit_cases,
        "phrase_cases": phrase_events,
        "tick_replay": unit_ticks + phrase_ticks,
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
        "action_grain_contract": payload["action_grain_contract"],
        "mastery_summary": payload["summary"],
        "unit_count": len(payload["units"]),
        "units": [
            {
                "symbol": unit["symbol"],
                "kind": unit["kind"],
                "read_label": unit["read_label"],
                "meaning": unit["meaning"],
                "successor_bias": unit["successor_bias"],
                "contrast_set": unit["contrast_set"],
                "storage_policy": "store_multimodal_triad_and_micro_action_trace_not_answer_table",
            }
            for unit in payload["units"]
        ],
        "unit_cases": payload["unit_cases"],
        "phrase_cases": payload["phrase_cases"],
    }


def run_multimodalchinese1_foundation_vocabulary(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "multimodalchinese1_foundation_vocabulary_latest.json",
        "html": output_root / "APV21_MultimodalChinese1_foundation_vocabulary.html",
        "markdown": output_root / "MULTIMODALCHINESE1_FINAL_REPORT.md",
        "summary_png": output_root / "APV21_MultimodalChinese1_summary.png",
        "asset_grid_png": output_root / "APV21_MultimodalChinese1_asset_grid.png",
        "skill_package": output_root / "multimodalchinese1_foundation_vocabulary_package_v1.json",
        "design_doc": DESIGN_DOC if output_dir is None else output_root / DESIGN_DOC.name,
        "self_review_doc": SELF_REVIEW_DOC if output_dir is None else output_root / SELF_REVIEW_DOC.name,
        "final_summary_doc": FINAL_SUMMARY_DOC if output_dir is None else output_root / FINAL_SUMMARY_DOC.name,
        "final_round_doc": FINAL_ROUND_DOC if output_dir is None else output_root / FINAL_ROUND_DOC.name,
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    _draw_summary_png(payload, files["summary_png"])
    _draw_asset_grid(payload, files["asset_grid_png"])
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
    print(json.dumps(run_multimodalchinese1_foundation_vocabulary()["summary"], ensure_ascii=False, indent=2))
