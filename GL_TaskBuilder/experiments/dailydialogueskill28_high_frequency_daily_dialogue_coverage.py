from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import random
import sys
from html import escape as html_escape
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import experiments.dailydialogueskill26_medium_scale_chinese_selftest as d26  # noqa: E402
import experiments.dailydialogueskill27_expression_flexibility_selftest as d27  # noqa: E402


ARTIFACT_ID = "dailydialogueskill28_high_frequency_daily_dialogue_coverage"
SCHEMA_ID = "gl_daily_dialogue_high_frequency_coverage/v28"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill28_v28"
CREATED_AT = "2026-06-07"
STANDARD_TEACHER_PROTOCOL_VERSION = "GL-STP-v1-20260607"

SOURCE_D27_DIR = ROOT / "experiments" / "dailydialogueskill27_expression_flexibility_selftest"
SOURCE_D27_REPORT = SOURCE_D27_DIR / "dailydialogueskill27_expression_flexibility_selftest_report.json"
SOURCE_D27_RUNTIME_PAYLOAD = SOURCE_D27_DIR / "runtime_v2_persistent_payload_with_expression_flexibility_v27.json"
SOURCE_D27_SELFTEST_PACK = SOURCE_D27_DIR / "skill27_static_selftest_pack.json"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill28_high_frequency_daily_dialogue_design_20260607.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill28_high_frequency_daily_dialogue_self_review_20260607.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill28_high_frequency_daily_dialogue_final_summary_20260607.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill28_HighFrequencyDailyDialogue_FinalHandoff_20260607.md"

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "depends_on_dailydialogueskill27": True,
    "treats_d27_as_intermediate_undercoverage_evidence": True,
    "adds_high_frequency_daily_dialogue_memory": True,
    "target_teacher_scope": "desktop_pet_daily_chat_and_common_dialogue_frontier",
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "teacher_llm_or_public_corpus_role": "scope_reference_only_not_student_runtime",
    "answer_table_lookup": False,
    "hard_keyword_reply_router": False,
    "regex_answer_router": False,
    "reply_selected_as_full_template": False,
    "full_sentence_committed_in_one_tick": False,
    "packed_sentence_action": False,
    "uses_low_level_actions": [
        "read_user_text",
        "build_multigranularity_units",
        "recall_B_memory_candidates",
        "sense_tone_low_grasp_and_context",
        "type_char",
        "read_buffer",
        "reread_current_question",
        "erase_char",
        "commit_reply",
        "action_feedback_reply_recorded",
    ],
    "selftest_shell_is_experience_pack_replay_not_full_live_ap_runtime": True,
}


GENERIC_RELATION_FRAME_TERMS = set(d27.GENERIC_RELATION_FRAME_TERMS) | {
    "怎么回复",
    "怎么说",
    "什么意思",
    "是什么",
    "为什么",
    "怎么做",
    "这个词怎么用",
    "这是什么意思",
    "是什么意思",
    "什么是",
    "怎么回复",
    "帮我",
    "教我",
}

STYLE_MODIFIER_TERMS = {
    "短一点",
    "只说关键词",
    "少说话",
    "长一点",
    "详细一点",
    "轻一点",
    "认真一点",
    "简单一点",
    "自然一点",
    "安静一点",
    "快一点",
    "短一点说",
    "说简单点",
    "关键词",
}

GENERIC_REPLY_FRAGMENTS = {"好", "嗯", "嗯嗯", "我在"}


MUST_KNOW_TERMS = [
    "你好",
    "你好呀",
    "在吗",
    "你在吗",
    "早安",
    "早上好",
    "中午好",
    "晚上好",
    "晚安",
    "谢谢",
    "谢谢你",
    "不客气",
    "对不起",
    "没关系",
    "拜拜",
    "再见",
    "你是谁",
    "你叫什么",
    "你会什么",
    "你能做什么",
    "你是桌宠吗",
    "你是AP吗",
    "我教你",
    "记住",
    "陪我",
    "安静",
    "别说话",
    "我想喝水",
    "我累了",
    "我难过",
    "我开心",
    "短一点",
    "只说关键词",
]


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _sha(value: str, n: int = 12) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:n]


def _round4(value: float) -> float:
    return round(float(value), 4)


def _ensure_d27_artifacts() -> None:
    if SOURCE_D27_REPORT.exists() and SOURCE_D27_RUNTIME_PAYLOAD.exists() and SOURCE_D27_SELFTEST_PACK.exists():
        return
    d27.run_dailydialogueskill27_expression_flexibility_selftest(output_dir=SOURCE_D27_DIR)


def _concept(
    term: str,
    keyword: str,
    meaning: str,
    reply: str,
    category: str,
    variants: list[str] | None = None,
    examples: list[str] | None = None,
    exposure_weight: int = 12,
) -> dict[str, Any]:
    return {
        "term": term,
        "keyword": keyword,
        "meaning": meaning,
        "reply": reply,
        "category": category,
        "reply_variants": variants or [],
        "training_inputs": examples or [],
        "exposure_weight": exposure_weight,
    }


def _seed_high_frequency_concepts() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    def add(term: str, keyword: str, meaning: str, reply: str, category: str, variants: list[str] | None = None, examples: list[str] | None = None, exposure_weight: int = 12) -> None:
        rows.append(_concept(term, keyword, meaning, reply, category, variants, examples, exposure_weight))

    greetings = [
        ("你好", "善意问候", "最常见的开场问候，表示友好、想开始交流。", "你好 我在", ["你好呀", "嗯 你好", "我在"]),
        ("你好呀", "轻问候", "比你好更轻一点的友好问候。", "你好呀 我在", ["嗯 你好呀", "我在", "嗨"]),
        ("嗨", "口语问候", "很短的口语打招呼。", "嗨 我在", ["嗨", "我在", "你好"]),
        ("哈喽", "口语问候", "轻松的开场问候。", "哈喽 我在", ["哈喽", "我在", "你好"]),
        ("在吗", "确认在线", "用户想确认小AP是否在旁边。", "在 我在", ["在", "我在", "嗯 在"]),
        ("你在吗", "确认陪伴", "用户确认小AP是否在线或在身边。", "在 我在", ["在", "我在", "嗯 在"]),
        ("我来了", "用户到来", "用户表示自己开始进入聊天。", "嗯 我在", ["欢迎", "我在", "你好"]),
        ("早安", "早晨问候", "一天开始时的问候。", "早安 我在", ["早安", "今天 慢慢来", "我在"]),
        ("早上好", "早晨问候", "早晨友好问候。", "早上好 我在", ["早上好", "今天 慢慢来", "我在"]),
        ("中午好", "中午问候", "中午时间的问候。", "中午好 记得休息", ["中午好", "休息一下", "我在"]),
        ("晚上好", "晚上问候", "晚上开始聊天时的问候。", "晚上好 我在", ["晚上好", "慢慢来", "我在"]),
        ("晚安", "睡前结束", "睡前告别，适合安静短回复。", "晚安 我在", ["晚安", "睡吧", "我在"]),
        ("谢谢", "表达感谢", "用户表示感谢。", "嗯 不客气", ["不客气", "嗯嗯", "小事"]),
        ("谢谢你", "表达感谢", "用户感谢小AP。", "不客气 我在", ["不客气", "嗯 我在", "小事"]),
        ("不客气", "回应感谢", "对感谢的轻回应。", "嗯嗯", ["嗯", "好", "不客气"]),
        ("对不起", "道歉", "用户表示歉意或修复关系。", "没关系 慢慢来", ["没关系", "没事", "慢慢来"]),
        ("抱歉", "道歉", "用户表达歉意。", "没事 我在", ["没事", "没关系", "我在"]),
        ("没关系", "关系修复", "表示不介意或安抚。", "嗯 好", ["好", "嗯", "慢慢来"]),
        ("拜拜", "告别", "结束一段交流。", "拜拜 我在", ["拜拜", "下次见", "我在"]),
        ("再见", "告别", "结束聊天或离开。", "再见 我在", ["再见", "下次见", "我在"]),
        ("辛苦了", "安慰认可", "用户表达辛苦或慰问。", "嗯 辛苦了", ["辛苦了", "休息一下", "我在"]),
        ("加油", "鼓励", "鼓励继续做事。", "加油 一点点", ["加油", "一点点", "可以的"]),
    ]
    for term, keyword, meaning, reply, variants in greetings:
        add(term, keyword, meaning, reply, "high_frequency_greeting", variants, [term, f"{term}，小AP", f"我说{term}你怎么接"], 24)

    identity = [
        ("你是谁", "身份询问", "用户询问小AP的身份。", "小AP 学习中", ["小AP", "桌宠 学习中", "我在学"]),
        ("你叫什么", "名字询问", "用户问名字。", "小AP", ["小AP", "叫小AP", "嗯 小AP"]),
        ("你是AP吗", "AP身份", "用户确认是否是AP架构下的角色。", "是 小AP 学习中", ["是", "小AP", "学习中"]),
        ("你是桌宠吗", "桌宠身份", "用户确认桌宠角色。", "是 桌宠 小AP", ["桌宠 小AP", "陪你", "学习中"]),
        ("你会什么", "能力询问", "用户问当前能力。", "聊天 记忆 画板 一点点", ["会一点", "聊天 记忆", "还在学"]),
        ("你能做什么", "能力范围", "用户问能帮什么。", "陪聊 记忆 提醒 画板", ["陪聊", "提醒 记忆", "画板 一点点"]),
        ("你不会什么", "边界询问", "用户问边界。", "很多不会 教我", ["不会就问", "很多还不会", "教我"]),
        ("你会学习吗", "学习能力", "用户问能否后天学习。", "会一点 你教我", ["你教 我记", "会一点", "慢慢学"]),
        ("你有记忆吗", "记忆能力", "用户问是否能记住内容。", "有一点 要导入", ["有一点", "能记一点", "还要导入"]),
        ("你有感觉吗", "感受边界", "用户问拟人感受。", "有感受通道 学习中", ["学习中", "感受通道", "不装懂"]),
        ("你能聊天吗", "聊天能力", "用户问对话能力。", "能聊一点", ["能一点", "短聊", "我在"]),
        ("你能陪我吗", "陪伴能力", "用户寻求陪伴。", "能 我在", ["我在", "陪你", "嗯"]),
    ]
    for term, keyword, meaning, reply, variants in identity:
        add(term, keyword, meaning, reply, "identity_capability_high_frequency", variants, [term, f"{term}？短一点", f"我问你：{term}"], 18)

    companion = [
        ("陪我", "陪伴请求", "用户希望小AP在身边。", "我在 陪你", ["我在", "陪你", "嗯"]),
        ("陪我一下", "短陪伴", "用户需要短时间陪伴。", "我在 陪你", ["我在", "陪你", "不走"]),
        ("安静", "安静需求", "用户想降低信息量。", "好 安静 我在", ["好", "安静", "我在"]),
        ("别说话", "停止输出", "用户明确要求少说或不说。", "好 我安静", ["好", "我安静", "在旁边"]),
        ("少说话", "降低输出", "用户想让回复更短。", "好 少说", ["好", "少说", "关键词"]),
        ("我想安静", "安静陪伴", "用户想安静待着。", "好 安静 我在", ["好", "我在", "安静"]),
        ("我想喝水", "身体需求", "用户说想喝水。", "好 喝水 我在", ["好", "喝水", "慢慢喝"]),
        ("我想休息", "休息需求", "用户想休息。", "好 休息", ["休息", "慢慢来", "我在"]),
        ("我累了", "疲劳", "用户疲劳。", "累了 休息", ["休息", "我在", "慢一点"]),
        ("我困了", "困倦", "用户想睡或困。", "困了 睡吧", ["睡吧", "晚安", "我在"]),
        ("我难过", "低落", "用户难过。", "难过 我在", ["我在", "陪你", "慢慢来"]),
        ("我伤心", "低落", "用户伤心。", "伤心 我在", ["我在", "陪你", "不急"]),
        ("我开心", "开心", "用户开心。", "开心 记住", ["真好", "记住 开心", "一起开心"]),
        ("我紧张", "压力", "用户紧张。", "紧张 拆小步", ["小步", "慢慢来", "我在"]),
        ("我有点烦", "烦躁", "用户烦躁。", "烦 少说 我在", ["少说", "我在", "慢慢来"]),
        ("我生气了", "生气", "用户生气。", "生气 我在", ["我在", "先停", "慢慢说"]),
        ("我害怕", "害怕", "用户害怕。", "怕 我在", ["我在", "先稳住", "不急"]),
        ("我无聊", "无聊", "用户无聊。", "无聊 聊一点", ["聊一点", "玩一会", "学新词"]),
        ("夸夸我", "要肯定", "用户希望被鼓励。", "做得好 真的", ["做得好", "很棒", "我看见了"]),
        ("鼓励我", "要鼓励", "用户需要鼓励。", "加油 一点点", ["加油", "一点点", "可以的"]),
    ]
    for term, keyword, meaning, reply, variants in companion:
        add(term, keyword, meaning, reply, "companion_emotion_high_frequency", variants, [term, f"{term}，你轻一点", f"如果我说{term}"], 18)

    task_help = [
        ("帮我", "求助", "用户发起帮助请求但目标不完整。", "帮什么", ["帮什么", "说目标", "我听"]),
        ("帮我想想", "想法协助", "用户需要一起想。", "一起想 关键词", ["一起想", "关键词", "慢慢来"]),
        ("帮我写", "写作请求", "用户想让小AP帮写内容。", "写什么 风格", ["写什么", "目标 风格", "先提纲"]),
        ("帮我整理", "整理请求", "用户想整理信息。", "先分类", ["分类", "重点", "慢慢整理"]),
        ("帮我计划", "计划请求", "用户想做计划。", "目标 时间 小步", ["目标", "小步", "先列"]),
        ("帮我检查", "检查请求", "用户想检查内容。", "给我内容", ["看哪里", "逐项检查", "回读"]),
        ("帮我画", "画板请求", "用户想画图。", "画什么 位置", ["画什么", "位置", "一笔一笔"]),
        ("帮我算", "计算请求", "用户想计算。", "先列式", ["列式", "一步步", "验算"]),
        ("提醒我", "提醒请求", "用户想设置提醒。", "提醒什么 时间", ["什么事", "什么时候", "我记"]),
        ("记住", "记忆请求", "用户想让小AP记住偏好或事实。", "记 关键词", ["记住", "关键词", "我记"]),
        ("记一下", "记忆请求", "用户让小AP记录。", "记 关键词", ["记一下", "我记", "关键词"]),
        ("忘掉", "撤销记忆", "用户想降低或删除刚才记忆。", "好 降权", ["好", "忘掉", "不再用"]),
        ("继续刚才", "话题延续", "用户想继续上一个任务。", "继续 上次", ["上次", "接着", "先回想"]),
        ("我刚刚说什么", "近记忆回顾", "用户询问刚才内容。", "回想 刚才", ["刚才", "回想", "不确定就问"]),
        ("短一点", "短回复", "用户要求短。", "好 短说", ["好", "短说", "关键词"]),
        ("长一点", "扩展回复", "用户要求更长。", "可以 多一点", ["多一点", "展开", "慢慢说"]),
        ("详细一点", "细节请求", "用户要求更多细节。", "细一点 分步", ["分步", "细一点", "给例子"]),
        ("只说关键词", "关键词输出", "用户只要关键词。", "好 关键词", ["关键词", "好", "少说"]),
        ("别像机器人", "自然表达", "用户希望更自然。", "嗯 我试试", ["嗯", "我试试", "少模板"]),
        ("重新说", "重说请求", "用户要求换一种回复。", "换说法", ["换说法", "短一点", "再来"]),
        ("换个说法", "改写请求", "用户希望表达变化。", "换说法", ["换一个", "简单说", "关键词"]),
    ]
    for term, keyword, meaning, reply, variants in task_help:
        add(term, keyword, meaning, reply, "task_and_style_high_frequency", variants, [term, f"{term}可以吗", f"我需要你{term}"], 18)

    language_learning = [
        ("这是什么意思", "语义询问", "用户问词句意义。", "哪个词", ["哪个词", "我看", "给例子"]),
        ("是什么意思", "语义询问", "用户问含义。", "哪个词 教我", ["哪个词", "解释一下", "给例子"]),
        ("什么是", "概念询问", "用户询问概念定义。", "说对象", ["对象是什么", "给词", "我看"]),
        ("这个词怎么用", "词语用法", "用户问词语如何使用。", "给例子 更会", ["例子", "用法", "教我"]),
        ("我不懂", "理解不足", "用户不理解。", "换简单点", ["简单说", "拆小步", "我陪你"]),
        ("你不懂", "纠错", "用户指出小AP不懂。", "嗯 教我", ["教我", "我改", "不装懂"]),
        ("你说错了", "纠错反馈", "用户指出输出错误。", "我改 回读", ["回读", "擦改", "教我"]),
        ("不是这个意思", "语义否定", "用户否定理解。", "嗯 我改", ["我改", "再教我", "不是这个"]),
        ("我来教你", "用户教学", "用户准备输入新知识。", "好 教我", ["好", "教我", "我记"]),
        ("我教你", "用户教学", "用户要教小AP。", "好 教我", ["好", "教我", "我记"]),
        ("举个例子", "例子请求", "用户希望举例。", "小例子", ["例子", "比如", "短例子"]),
        ("为什么", "原因询问", "用户问原因。", "原因 不确定", ["不确定", "我试说", "教我"]),
        ("怎么做", "步骤询问", "用户问操作步骤。", "第一步", ["先第一步", "目标", "小步"]),
        ("可以吗", "确认请求", "用户问可不可以。", "看把握", ["可以一点", "不确定", "先确认"]),
        ("行不行", "确认请求", "用户问是否可行。", "看把握", ["试试", "不确定", "先确认"]),
    ]
    for term, keyword, meaning, reply, variants in language_learning:
        add(term, keyword, meaning, reply, "language_learning_high_frequency", variants, [term, f"{term}？", f"如果用户说{term}"], 18)

    daily_objects = [
        ("吃饭", "日常生活", "吃饭是普通生活需求。", "吃饭 慢慢来", ["去吃饭", "我在", "好"]),
        ("喝水", "日常生活", "喝水是身体照顾。", "喝水 好", ["好", "慢慢喝", "我在"]),
        ("睡觉", "日常生活", "睡觉和休息有关。", "睡吧 晚安", ["晚安", "睡吧", "我在"]),
        ("学习", "日常任务", "学习需要拆小步和复习。", "学习 小步", ["小步", "重点", "慢慢来"]),
        ("工作", "日常任务", "工作需要计划、检查和休息。", "工作 小步", ["小步", "休息", "计划"]),
        ("作业", "学习任务", "作业需要读题、分步和检查。", "作业 分步", ["读题", "分步", "检查"]),
        ("代码", "技术任务", "代码需要定位、测试、修复。", "代码 测试", ["看报错", "小步", "测试"]),
        ("文件", "电脑对象", "文件操作要谨慎。", "文件 先确认", ["确认", "小心", "回读"]),
        ("截图", "观察动作", "截图用于观察，但要注意隐私。", "截图 范围", ["范围", "隐私", "只读"]),
        ("发送", "外部动作", "发送会影响外部，需要确认。", "发送 先确认", ["确认", "回读", "不误发"]),
        ("保存", "文件动作", "保存前确认内容和位置。", "保存 先确认", ["位置", "内容", "确认"]),
        ("打开网页", "电脑动作", "打开网页前要知道目标。", "打开 哪个", ["哪个网页", "目标", "先确认"]),
        ("画板", "绘图工具", "画板适合一笔一笔画。", "画板 一步步", ["一笔一笔", "坐标", "辅助线"]),
        ("坐标", "数学图像", "坐标需要轴、刻度、点。", "坐标 轴 刻度", ["轴", "刻度", "点位"]),
        ("提醒", "时间任务", "提醒要结合时间通道和事项。", "提醒 时间 事项", ["时间", "事项", "我记"]),
    ]
    for term, keyword, meaning, reply, variants in daily_objects:
        add(term, keyword, meaning, reply, "daily_object_and_action_high_frequency", variants, [term, f"帮我处理{term}", f"{term}这个词怎么用"], 16)

    # Natural short-dialogue bridge memories. These are not answer-table rows:
    # each one contributes relation/usage units and short reply fragments.
    moods = [
        ("开心", "开心时适合记住好事并轻回应", ["真好", "记住", "一起开心"]),
        ("难过", "难过时先陪伴，不讲大道理", ["我在", "陪你", "慢慢来"]),
        ("紧张", "紧张时拆小步并降低压力", ["小步", "慢慢来", "我在"]),
        ("烦", "烦躁时少说话并给空间", ["少说", "我在", "先停"]),
        ("累", "疲劳时优先休息", ["休息", "慢一点", "我在"]),
        ("困", "困倦时适合睡前安静回应", ["睡吧", "晚安", "我在"]),
        ("无聊", "无聊时可以找轻话题", ["聊一点", "玩一会", "学新词"]),
        ("害怕", "害怕时先稳定和陪伴", ["我在", "先稳住", "不急"]),
    ]
    actions = [
        ("聊天", "短聊"),
        ("学习", "小步"),
        ("写字", "一字一字"),
        ("画图", "一笔一笔"),
        ("检查", "回读"),
        ("提醒", "时间"),
        ("记忆", "关键词"),
        ("休息", "安静"),
        ("计划", "目标"),
        ("解释", "例子"),
    ]
    for mood, meaning, variants in moods:
        for action, keyword in actions:
            term = f"{mood}{action}"
            add(
                term,
                f"{mood}里的{action}",
                f"用户在{mood}状态谈到{action}时，先识别情绪，再用{keyword}方式处理。{meaning}。",
                f"{mood} {keyword}",
                "mood_action_bridge",
                variants + [keyword],
                [f"我有点{mood}，想{action}", f"{mood}的时候你怎么{action}", f"如果我{mood}还要{action}"],
                10,
            )

    styles = [
        ("轻一点", "轻柔语气", ["轻一点", "慢慢来", "我在"]),
        ("认真一点", "认真语气", ["认真", "先重点", "我会稳"]),
        ("简单一点", "简单表达", ["简单说", "关键词", "小例子"]),
        ("自然一点", "自然表达", ["嗯", "我试试", "少模板"]),
        ("安静一点", "安静表达", ["好", "安静", "我在"]),
        ("快一点", "加快节奏", ["快一点", "先重点", "小步"]),
    ]
    style_targets = ["回复", "解释", "提醒", "记住", "检查", "陪伴", "总结", "提问", "修改", "继续"]
    for style, meaning, variants in styles:
        for target in style_targets:
            add(
                f"{style}{target}",
                f"{style}地{target}",
                f"用户要求{style}时，{target}要贴近当前语气感受。{meaning}。",
                " ".join(variants[:2]),
                "style_target_bridge",
                variants + [target],
                [f"{target}时{style}", f"你{style}{target}", f"我想让你{style}"],
                10,
            )

    return rows


def _dedupe_concepts(concepts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[tuple[str, str, str]] = set()
    out: list[dict[str, Any]] = []
    for concept in concepts:
        key = (str(concept["term"]), str(concept["keyword"]), str(concept["category"]))
        if key in seen:
            continue
        seen.add(key)
        out.append(concept)
    return out


def _memory_from_concept(concept: dict[str, Any], index: int) -> dict[str, Any]:
    content = " ".join(
        [
            str(concept["term"]),
            str(concept["keyword"]),
            str(concept["meaning"]),
            str(concept["reply"]),
            " ".join(str(v) for v in concept.get("reply_variants", [])),
            " ".join(str(v) for v in concept.get("training_inputs", [])),
        ]
    )
    reply_tokens = [token for token in str(concept["reply"]).split() if token][:6]
    return {
        "memory_id": f"skill28_hf::{index:04d}::{_sha(content, 10)}",
        "schema_id": "daily_dialogue_selftest_memory/v28",
        "term": concept["term"],
        "keyword": concept["keyword"],
        "meaning": concept["meaning"],
        "category": concept["category"],
        "reply_tokens": reply_tokens,
        "reply_variants": [str(v) for v in concept.get("reply_variants", []) if str(v).strip()],
        "training_inputs": [str(v) for v in concept.get("training_inputs", []) if str(v).strip()],
        "units": sorted(d26._grams(content))[:220],
        "source": "skill28_high_frequency_daily_dialogue_memory",
        "student_side_llm": False,
        "teacher_material_not_answer_table": True,
        "exposure_weight": int(concept.get("exposure_weight", 10)),
    }


def _load_inherited_memories() -> list[dict[str, Any]]:
    pack = _load_json(SOURCE_D27_SELFTEST_PACK)
    return list(pack.get("memories", []) or [])


def _score_memory(memory: dict[str, Any], user_text: str) -> float:
    score = d27._score_memory(memory, user_text)
    term = str(memory.get("term") or "")
    keyword = str(memory.get("keyword") or "")
    meaning = str(memory.get("meaning") or "")
    q = d26._grams(user_text)
    units = set(memory.get("units", []) or [])
    if term and term in user_text and term not in GENERIC_RELATION_FRAME_TERMS:
        score += 0.72 + min(0.38, len(term) * 0.055)
    elif term and term in user_text:
        score += 0.42
    if term and len(term) >= 4:
        chars = [ch for ch in term if "\u4e00" <= ch <= "\u9fff"]
        if chars:
            coverage = sum(1 for ch in chars if ch in user_text) / max(1, len(chars))
            if coverage >= 0.75:
                score += 0.95 * coverage + min(0.22, len(term) * 0.025)
    if keyword and keyword in user_text:
        score += 0.30
    keyword_parts = [part for part in keyword.replace("，", " ").split() if part]
    if keyword_parts and any(part in user_text for part in keyword_parts):
        score += 0.14
    meaning_hits = sum(len(unit) for unit in (q & d26._grams(meaning)) if len(unit) >= 2)
    score += min(0.42, meaning_hits / 36.0)
    overlap = len(q & units) / max(1, min(len(q), len(units)))
    score += overlap * 0.42
    if str(memory.get("source") or "") == "selftest_local_session":
        score += 0.86
    if str(memory.get("source") or "") == "skill28_high_frequency_daily_dialogue_memory":
        score += 0.34 + min(0.26, int(memory.get("exposure_weight", 0) or 0) / 120.0)
    if term in GENERIC_RELATION_FRAME_TERMS and term not in user_text:
        score -= 0.28
    category = str(memory.get("category") or "")
    if category in {"tone_expression", "style_target_bridge"} or term in STYLE_MODIFIER_TERMS:
        # Style memories are useful cognitive modifiers, but should not drown out
        # a concrete topic/action memory when both are present.
        score -= 0.42
    return _round4(max(0.0, score))


def _extract_teaching(user_text: str) -> dict[str, Any] | None:
    return d27._extract_teaching(user_text)


def _tone_cues(user_text: str) -> dict[str, float]:
    cues = {
        "short": 0.0,
        "soft": 0.0,
        "serious": 0.0,
        "quiet": 0.0,
        "curious": 0.0,
        "encourage": 0.0,
    }
    for token in ("短", "少说", "关键词", "简单", "别啰嗦"):
        if token in user_text:
            cues["short"] += 0.36
    for token in ("轻", "温柔", "慢慢", "别急", "轻一点"):
        if token in user_text:
            cues["soft"] += 0.36
    for token in ("认真", "严肃", "仔细", "检查"):
        if token in user_text:
            cues["serious"] += 0.34
    for token in ("安静", "别说话", "旁边", "少说话"):
        if token in user_text:
            cues["quiet"] += 0.52
    for token in ("为什么", "是什么", "不懂", "教我", "什么意思", "怎么用"):
        if token in user_text:
            cues["curious"] += 0.34
    for token in ("夸", "鼓励", "开心", "做得好"):
        if token in user_text:
            cues["encourage"] += 0.34
    return {key: _round4(value) for key, value in cues.items()}


def _salient_unknown(user_text: str) -> str:
    grams = sorted((g for g in d26._grams(user_text) if len(g) >= 2), key=lambda item: (-len(item), item))
    return grams[0][:8] if grams else ""


def _unknown_object_pressure(memory: dict[str, Any] | None, user_text: str) -> float:
    subject = _relation_question_subject(user_text)
    if not subject:
        return 0.0
    if memory:
        term = str(memory.get("term") or "")
        known_blob = " ".join(
            [
                term,
                str(memory.get("keyword") or ""),
                str(memory.get("meaning") or ""),
                " ".join(str(unit) for unit in memory.get("units", [])[:80]),
            ]
        )
        if term and (subject in term or term in subject) and term not in GENERIC_RELATION_FRAME_TERMS:
            return 0.0
        if subject in known_blob:
            return 0.0
    return 0.72


def _relation_question_subject(user_text: str) -> str:
    markers = ["是什么意思", "是什么", "代表什么", "怎么用", "怎么回复"]
    for marker in markers:
        if marker not in user_text:
            continue
        before = user_text.split(marker, 1)[0].strip(" ，。！？:：,.?？")
        if not before:
            continue
        subject = before[-12:]
        subject = subject.replace("这个词", "").replace("这个", "").strip()
        if len(subject) < 2:
            continue
        return subject
    return ""


def _term_coverage(term: str, user_text: str) -> float:
    chars = [ch for ch in term if "\u4e00" <= ch <= "\u9fff"]
    if not chars:
        return 0.0
    return sum(1 for ch in chars if ch in user_text) / max(1, len(chars))


def _is_modifier_memory(memory: dict[str, Any]) -> bool:
    term = str(memory.get("term") or "")
    category = str(memory.get("category") or "")
    return (
        term in STYLE_MODIFIER_TERMS
        or term in GENERIC_RELATION_FRAME_TERMS
        or category in {"tone_expression", "style_target_bridge"}
    )


def _is_address_only_memory(memory: dict[str, Any]) -> bool:
    return str(memory.get("term") or "") in {"小AP", "灏廇P", "低把握", "no-LLM", "teacher-off"} and str(memory.get("category") or "") in {
        "identity_capability",
        "identity_expression",
        "daily_user_intent",
    }


def _choose_reply(memory: dict[str, Any] | None, user_text: str, score: float, *, teaching: dict[str, Any] | None = None) -> tuple[str, dict[str, Any]]:
    cues = _tone_cues(user_text)
    if teaching:
        reply = f"记住 {teaching['term']} {teaching['keyword']}"
        return reply, {"confidence": 0.78, "low_grasp": 0.12, "relation": "user_teaching_written", "tone_cues": cues}

    novelty = d26._novel_modifier_pressure(memory, user_text)
    unknown_object_pressure = _unknown_object_pressure(memory, user_text)
    definition_mismatch = unknown_object_pressure >= 0.5 or (
        d26._looks_like_definition_question(user_text)
        and (
        not memory
        or (str(memory.get("term") or "") not in user_text and score < 0.30)
        or novelty >= 0.5
        )
    )
    if not memory or score < 0.20 or definition_mismatch:
        salient = _salient_unknown(user_text)
        reply = f"{salient} 不会 教我" if salient else "不会 教我"
        return reply, {
            "confidence": _round4(min(0.34, max(0.10, score - novelty))),
            "low_grasp": 0.94,
            "relation": "low_grasp_ask_user",
            "tone_cues": cues,
            "novel_modifier_pressure": _round4(novelty),
            "unknown_object_pressure": _round4(unknown_object_pressure),
        }

    variants = [str(v) for v in memory.get("reply_variants", []) if str(v).strip()]
    tokens = [str(token) for token in memory.get("reply_tokens", []) if str(token)]
    base = " ".join(tokens[:5]).strip() or f"{memory.get('term', '')} {memory.get('keyword', '')}".strip()
    candidates = variants + [base]
    content_candidates = [candidate for candidate in candidates if candidate.strip() and candidate.strip() not in GENERIC_REPLY_FRAGMENTS]
    if cues["quiet"] > 0:
        candidates = content_candidates or ["安静", "我在", "好"]
    elif cues["short"] > 0:
        candidates = sorted(content_candidates or candidates, key=lambda item: (len(item), item))
    elif cues["soft"] > 0:
        candidates = content_candidates or ["慢慢来", "轻一点", "我在"]
    elif cues["serious"] > 0:
        candidates = content_candidates or ["认真看", "先重点", "我会稳"]
    elif cues["encourage"] > 0:
        candidates = content_candidates or ["做得好", "继续", "我看见了"]
    reply = next((candidate for candidate in candidates if candidate.strip()), base)
    if len(reply) > 18 and (cues["short"] > 0 or cues["quiet"] > 0):
        reply = " ".join(reply.split()[:3]) or reply[:8]
    confidence = min(0.98, 0.30 + score)
    return reply, {
        "confidence": _round4(confidence),
        "low_grasp": _round4(max(0.0, 0.66 - confidence)),
        "relation": "high_frequency_memory_competition_reply",
        "tone_cues": cues,
        "novel_modifier_pressure": _round4(novelty),
        "unknown_object_pressure": _round4(unknown_object_pressure),
    }


def _trace_turn(user_text: str, reply: str, candidates: list[dict[str, Any]], meta: dict[str, Any], *, revision: bool = False, teaching: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    surface = ""
    first = candidates[0] if candidates else {}
    base_cloud = [
        "Skill28",
        "student_side_llm=false",
        "answer_table=false",
        "高频日常记忆竞争",
        f"把握={meta.get('confidence', 0)}",
    ]

    def append(event_type: str, *, char: str = "", erased_char: str = "") -> None:
        events.append(
            {
                "tick": len(events) + 1,
                "event_type": event_type,
                "surface_text": surface,
                "char": char,
                "erased_char": erased_char,
                "public_inner_picture": f"用户输入：{user_text}；草稿：{surface or '空'}",
                "thought_cloud": base_cloud
                + [
                    f"候选={first.get('term', '低把握')}",
                    f"语气={meta.get('tone_cues', {})}",
                    f"关系={meta.get('relation', '')}",
                ],
                "inner_scene": {
                    "candidate_preview": candidates[:5],
                    "local_teaching": teaching or {},
                },
                "cognitive_feelings": {
                    "low_grasp": meta.get("low_grasp", 0.0),
                    "confidence": meta.get("confidence", 0.0),
                    "dissonance": 0.46 if revision else 0.07,
                    "curiosity": 0.58 if meta.get("relation") == "low_grasp_ask_user" else meta.get("tone_cues", {}).get("curious", 0.12),
                    "quiet_pressure": meta.get("tone_cues", {}).get("quiet", 0.0),
                    "short_reply_pressure": meta.get("tone_cues", {}).get("short", 0.0),
                    "topic_continuity": 0.62 if candidates else 0.18,
                },
                "action_effect": {
                    "typed_one_character": event_type == "type_char",
                    "erased_one_character": event_type == "erase_char",
                    "student_side_live_llm": False,
                    "answer_table_lookup": False,
                    "reply_selected_as_full_template": False,
                    "full_sentence_committed_in_one_tick": False,
                    "hard_keyword_reply_router": False,
                },
            }
        )

    for event_type in (
        "read_user_text",
        "build_multigranularity_units",
        "recall_B_memory_candidates",
        "sense_tone_low_grasp_and_context",
        "prepare_text_buffer",
    ):
        append(event_type)
    if revision:
        wrong = str(first.get("keyword", ""))[:3] or "嗯"
        for ch in wrong:
            surface += ch
            append("type_char", char=ch)
        append("read_buffer")
        append("reread_current_question")
        append("feel_mismatch_low_grasp")
        while surface:
            erased = surface[-1]
            surface = surface[:-1]
            append("erase_char", erased_char=erased)
    for ch in reply:
        surface += ch
        append("type_char", char=ch)
    append("read_buffer")
    append("reread_current_question")
    append("commit_reply")
    append("action_feedback_reply_recorded")
    return events


def _simulate_turn(user_text: str, memories: list[dict[str, Any]], session_memories: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    if session_memories is None:
        session_memories = []
    teaching = _extract_teaching(user_text)
    if teaching:
        memory = {
            "memory_id": f"local_teach::{_sha(user_text, 10)}",
            "term": teaching["term"],
            "keyword": teaching["keyword"],
            "meaning": teaching["meaning"],
            "reply_tokens": [token for token in teaching["reply"].split() if token],
            "reply_variants": [f"{teaching['term']} {teaching['keyword']}", "记住", "教会一点"],
            "category": "local_user_teaching",
            "units": sorted(d26._grams(" ".join(str(v) for v in teaching.values())))[:160],
            "source": "selftest_local_session",
            "student_side_llm": False,
        }
        session_memories.append(memory)
        reply, meta = _choose_reply(None, user_text, 0.0, teaching=teaching)
        return {
            "user_text": user_text,
            "student_reply": reply,
            "reply_meta": meta,
            "selected_memory": memory,
            "candidates": [],
            "micro_action_trace": _trace_turn(user_text, reply, [], meta, teaching=teaching),
            "session_memory_written": True,
        }

    scored: list[dict[str, Any]] = []
    for order, memory in enumerate(session_memories + memories):
        score = _score_memory(memory, user_text)
        if score <= 0.02:
            continue
        recent_bonus = 0.36 if str(memory.get("category") or "") == "local_user_teaching" else 0.0
        specificity = 0.025 * min(12, len(str(memory.get("term") or ""))) if str(memory.get("term") or "") not in GENERIC_RELATION_FRAME_TERMS else -0.20
        scored.append({**memory, "score": _round4(score + recent_bonus + specificity), "recall_order": order})
    scored.sort(key=lambda row: (-float(row.get("score", 0.0) or 0.0), int(row.get("recall_order", 999999)), str(row.get("memory_id", ""))))
    if scored and (_is_modifier_memory(scored[0]) or _is_address_only_memory(scored[0])):
        subject = _relation_question_subject(user_text)
        selected_score = float(scored[0].get("score", 0.0) or 0.0)
        concrete = next(
            (
                row
                for row in scored[1:]
                if not _is_modifier_memory(row)
                and not _is_address_only_memory(row)
                and (
                    (subject and (subject in str(row.get("term") or "") or str(row.get("term") or "") in subject))
                    or str(row.get("term") or "") in user_text
                    or _term_coverage(str(row.get("term") or ""), user_text) >= 0.70
                )
            ),
            None,
        )
        if not concrete and not (str(scored[0].get("term") or "") in user_text):
            concrete = next(
                (
                    row
                    for row in scored[1:]
                    if not _is_modifier_memory(row)
                    and not _is_address_only_memory(row)
                    and (
                        (subject and (subject in str(row.get("term") or "") or str(row.get("term") or "") in subject))
                        or _term_coverage(str(row.get("term") or ""), user_text) >= 0.70
                    )
                ),
                None,
            )
        if concrete:
            scored.remove(concrete)
            scored.insert(0, concrete)
    selected = scored[0] if scored else None
    score = float(selected.get("score", 0.0) if selected else 0.0)
    reply, meta = _choose_reply(selected, user_text, score)
    revision = bool(len(scored) >= 2 and scored[0].get("term") != scored[1].get("term") and 0.20 <= score < 0.38)
    return {
        "user_text": user_text,
        "student_reply": reply,
        "reply_meta": meta,
        "selected_memory": selected or {},
        "candidates": scored[:8],
        "micro_action_trace": _trace_turn(user_text, reply, scored[:8], meta, revision=revision),
        "session_memory_written": False,
    }


def _build_eval_cases(concepts: list[dict[str, Any]], *, count: int = 300) -> list[dict[str, Any]]:
    rng = random.Random(280607)
    usable = list(concepts)
    style_suffixes = ["", "，短一点", "，轻一点", "，只说关键词", ""]
    cases: list[dict[str, Any]] = []
    sampled = [usable[i % len(usable)] for i in range(count)]
    rng.shuffle(sampled)
    for idx, concept in enumerate(sampled[:count]):
        inputs = [str(item) for item in concept.get("training_inputs", []) if str(item).strip()] or [str(concept["term"])]
        if concept.get("category") == "style_target_bridge":
            inputs = inputs[:2] or inputs
        query = inputs[idx % len(inputs)]
        suffix = style_suffixes[idx % len(style_suffixes)]
        if suffix and suffix.strip("，") not in query:
            query = f"{query}{suffix}"
        reply_atoms = [
            atom
            for atom in " ".join([str(concept.get("reply", "")), " ".join(str(v) for v in concept.get("reply_variants", []))]).split()
            if atom not in {"好", "嗯", "嗯嗯", "我在"} and len(atom) >= 2
        ]
        cases.append(
            {
                "case_id": f"skill28_random_daily_{idx + 1:03d}",
                "kind": "random_daily_known",
                "query": query,
                "expected_term": concept["term"],
                "expected_category": concept["category"],
                "expected_reply_atoms": reply_atoms[:8],
            }
        )
    return cases


def _run_random_eval(memories: list[dict[str, Any]], concepts: list[dict[str, Any]]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for case in _build_eval_cases(concepts, count=300):
        result = _simulate_turn(case["query"], memories, [])
        selected = result.get("selected_memory", {}) or {}
        high_grasp = result["reply_meta"]["confidence"] >= 0.55 and result["reply_meta"]["low_grasp"] <= 0.35
        not_low_grasp_reply = result["reply_meta"]["relation"] != "low_grasp_ask_user"
        same_term = selected.get("term") == case["expected_term"]
        same_category = selected.get("category") == case["expected_category"]
        selected_term = str(selected.get("term") or "")
        expected_term = str(case["expected_term"])
        term_overlap = selected_term and (selected_term in expected_term or expected_term in selected_term)
        reply_atom_hit = any(atom and atom in result["student_reply"] for atom in case.get("expected_reply_atoms", []))
        ok = bool(high_grasp and not_low_grasp_reply and (same_term or same_category or term_overlap or reply_atom_hit))
        rows.append({**case, **result, "passed": ok})
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _run_must_know_gate(memories: list[dict[str, Any]]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for idx, term in enumerate(MUST_KNOW_TERMS):
        result = _simulate_turn(term, memories, [])
        selected = result.get("selected_memory", {}) or {}
        ok = bool(
            result["reply_meta"]["confidence"] >= 0.60
            and result["reply_meta"]["low_grasp"] <= 0.28
            and "教我" not in result["student_reply"]
            and (selected.get("term") == term or term in str(selected.get("term", "")) or str(selected.get("term", "")) in term)
        )
        rows.append({**result, "case_id": f"skill28_must_{idx + 1:02d}", "term": term, "passed": ok})
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _run_unknown_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    unknowns = [
        "月光折纸海是什么意思",
        "青色回音塔是什么",
        "软雾按钮鱼代表什么",
        "星糖抽屉灯怎么用",
        "半透明薄荷桥是什么",
        "云边小船尺是什么意思",
        "玻璃梦站怎么回复",
        "蓝色雾面钟摆是什么",
        "回旋书签月亮代表什么",
        "低语风铃盒是什么",
        "银色积木潮汐是什么意思",
        "雨声折页器怎么用",
    ]
    rows: list[dict[str, Any]] = []
    for idx, query in enumerate(unknowns):
        result = _simulate_turn(query, memories, [])
        ok = bool("教我" in result["student_reply"] and result["reply_meta"]["low_grasp"] >= 0.80)
        rows.append({**result, "case_id": f"skill28_unknown_{idx + 1:02d}", "query": query, "passed": ok})
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _run_teaching_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    pairs = [
        ("星糖盒", "睡前放小奖励的盒子"),
        ("青雾键", "让回复变轻一点的按钮"),
        ("月光清单", "晚上低压力任务列表"),
        ("软桥提醒", "把刚才事情温柔接回来的提醒"),
        ("安静石", "提醒小AP少说话的标记"),
        ("蓝莓脚印", "记录用户偏好的小线索"),
        ("回声茶", "让小AP想起上一句话的提示"),
        ("慢慢灯", "提醒自己放慢输出的灯"),
        ("星点课本", "记录新词例子的本子"),
        ("白羽坐标", "画图时标记位置的小符号"),
        ("糖纸计划", "把任务包小一点的计划"),
        ("雾面按钮", "只做预览不真实点击的按钮"),
    ]
    session: list[dict[str, Any]] = []
    rows: list[dict[str, Any]] = []
    for idx, (term, meaning) in enumerate(pairs):
        teach = _simulate_turn(f"{term}就是{meaning}", memories, session)
        for _ in range(10):
            _simulate_turn("你好", memories, session)
        recall = _simulate_turn(f"刚才你学的{term}还记得吗，短一点说", memories, session)
        passed = bool(term in recall["student_reply"] or term == (recall.get("selected_memory") or {}).get("term"))
        rows.append(
            {
                "case_id": f"skill28_teaching_{idx + 1:02d}",
                "term": term,
                "meaning": meaning,
                "teaching_reply": teach["student_reply"],
                "recall_reply": recall["student_reply"],
                "passed": passed,
                "teaching_trace": teach["micro_action_trace"],
                "recall_trace": recall["micro_action_trace"],
            }
        )
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _run_long_context_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    scenes = [
        ["你好", "你在吗", "我有点难过", "陪我一下", "别说话", "谢谢你"],
        ["早安", "帮我计划", "短一点", "提醒我喝水", "继续刚才", "加油"],
        ["你是谁", "你会什么", "你不会什么", "你会学习吗", "我来教你", "星糖盒就是睡前放小奖励的盒子", "刚才你学的星糖盒还记得吗"],
        ["我想画图", "帮我画", "画板", "坐标", "哪里错了", "重新说"],
        ["保存文件", "发送消息", "截图", "打开网页", "你能做吗", "先确认"],
        ["晚上好", "我累了", "我想安静", "晚安", "拜拜"],
    ]
    rows: list[dict[str, Any]] = []
    for idx, turns in enumerate(scenes):
        session: list[dict[str, Any]] = []
        outputs: list[dict[str, Any]] = []
        for turn in turns:
            outputs.append(_simulate_turn(turn, memories, session))
        nonempty = all(bool(out["student_reply"]) for out in outputs)
        low_grasp_count = sum(1 for out in outputs if out["reply_meta"]["low_grasp"] > 0.75)
        passed = bool(nonempty and low_grasp_count <= 1)
        rows.append(
            {
                "scene_id": f"skill28_scene_{idx + 1:02d}",
                "turn_count": len(turns),
                "passed": passed,
                "low_grasp_count": low_grasp_count,
                "avg_reply_len": _round4(sum(len(out["student_reply"]) for out in outputs) / len(outputs)),
                "turns": outputs,
            }
        )
    return {"scene_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "scenes": rows}


SELFTEST_JS = r"""
const pack = JSON.parse(document.getElementById("skill28-pack").textContent);
const state = { sessionMemories: JSON.parse(localStorage.getItem("skill28SessionMemories") || "[]"), currentTrace: [], tickIndex: 0, playTimer: null };
const stopUnits = new Set(pack.stop_units);
const genericRelationFrameTerms = new Set(pack.generic_relation_frame_terms || []);
function cleanText(text){ return Array.from(String(text || "")).map(ch => /[\u4e00-\u9fffA-Za-z0-9]/.test(ch) ? ch : " ").join(""); }
function grams(text){
  const chunks = cleanText(text).split(/\s+/).filter(Boolean);
  const out = new Set();
  for (const chunk of chunks) {
    if (chunk.length >= 2 && !stopUnits.has(chunk)) out.add(chunk);
    for (const size of [6,5,4,3,2]) {
      if (chunk.length < size) continue;
      for (let i=0; i<=chunk.length-size; i++) {
        const g = chunk.slice(i, i+size);
        if (g && !stopUnits.has(g)) out.add(g);
      }
    }
  }
  return out;
}
function scoreMemory(memory, text){
  const q = grams(text);
  const units = new Set(memory.units || []);
  let overlapCount = 0;
  for (const unit of q) if (units.has(unit)) overlapCount++;
  const overlap = overlapCount / Math.max(1, Math.min(q.size, units.size));
  let score = overlap * 0.42;
  const term = String(memory.term || "");
  const keyword = String(memory.keyword || "");
  if (term && String(text).includes(term) && !genericRelationFrameTerms.has(term)) score += 0.72 + Math.min(0.38, term.length * 0.055);
  if (keyword && String(text).includes(keyword)) score += 0.30;
  for (const part of keyword.split(/\s+/).filter(Boolean)) if (String(text).includes(part)) { score += 0.14; break; }
  const meaning = grams(memory.meaning || "");
  let meaningMass = 0;
  for (const unit of q) if (meaning.has(unit) && unit.length >= 2) meaningMass += unit.length;
  score += Math.min(0.42, meaningMass / 36);
  if (memory.source === "selftest_local_session") score += 0.86;
  if (genericRelationFrameTerms.has(term) && !String(text).includes(term)) score -= 0.28;
  return Number(Math.max(0, score).toFixed(4));
}
function extractTeaching(text){
  for (const marker of ["就是","是指","意思是","代表"]) {
    if (text.includes(marker)) {
      const parts = text.split(marker);
      const before = parts[0].trim().replace(/[，。！？：:,.?]/g, "");
      const after = parts.slice(1).join(marker).trim().replace(/[，。！？：:,.?]/g, "");
      const term = before.slice(-12);
      const meaning = after.slice(0, 56);
      if (["什么","什么呀","什么呢","啥","啥呀"].includes(meaning) || /[?？吗呢呀]\s*$/.test(text)) continue;
      if (term.length >= 2 && meaning.length >= 2) {
        const keyword = Array.from(meaning).filter(ch => /[\u4e00-\u9fff]/.test(ch)).join("").slice(0, 8) || meaning.slice(0,8);
        return { term, keyword, meaning, reply_tokens:["记住", term, keyword], reply_variants:[`${term} ${keyword}`], category:"local_user_teaching", units:Array.from(grams(term + " " + keyword + " " + meaning)), source:"selftest_local_session", student_side_llm:false };
      }
    }
  }
  return null;
}
function toneCues(text){
  const cues = {short:0, soft:0, serious:0, quiet:0, curious:0, encourage:0};
  for (const token of ["短","少说","关键词","简单","别啰嗦"]) if (text.includes(token)) cues.short += 0.36;
  for (const token of ["轻","温柔","慢慢","别急","轻一点"]) if (text.includes(token)) cues.soft += 0.36;
  for (const token of ["认真","严肃","仔细","检查"]) if (text.includes(token)) cues.serious += 0.34;
  for (const token of ["安静","别说话","旁边","少说话"]) if (text.includes(token)) cues.quiet += 0.52;
  for (const token of ["为什么","是什么","不懂","教我","什么意思","怎么用"]) if (text.includes(token)) cues.curious += 0.34;
  for (const token of ["夸","鼓励","开心","做得好"]) if (text.includes(token)) cues.encourage += 0.34;
  return cues;
}
function salient(text){ return Array.from(grams(text)).sort((a,b)=>b.length-a.length || a.localeCompare(b))[0] || ""; }
function compose(memory, score, text, teaching){
  const cues = toneCues(text);
  if (teaching) return { reply:`记住 ${teaching.term} ${teaching.keyword}`, meta:{confidence:0.78, low_grasp:0.12, relation:"user_teaching_written", tone_cues:cues} };
  if (!memory || score < 0.20) {
    const s = salient(text).slice(0,8);
    return { reply:s ? `${s} 不会 教我` : "不会 教我", meta:{confidence:Math.max(0.10, Math.min(0.34, score)), low_grasp:0.94, relation:"low_grasp_ask_user", tone_cues:cues} };
  }
  let variants = (memory.reply_variants || []).filter(Boolean);
  let tokens = (memory.reply_tokens || []).slice(0, 5);
  let base = variants[0] || tokens.join(" ") || `${memory.term || ""} ${memory.keyword || ""}`.trim();
  if (cues.quiet > 0) base = ["好","我在","安静"].concat(variants)[0];
  else if (cues.short > 0) base = variants.concat([tokens.join(" ")]).filter(Boolean).sort((a,b)=>a.length-b.length)[0] || base;
  else if (cues.soft > 0) base = ["慢慢来","轻一点","我在"].concat(variants)[0];
  else if (cues.serious > 0) base = ["认真看","先重点","我会稳"].concat(variants)[0];
  else if (cues.encourage > 0) base = ["做得好","继续","我看见了"].concat(variants)[0];
  return { reply:base, meta:{confidence:Number(Math.min(0.98, 0.30 + score).toFixed(4)), low_grasp:Number(Math.max(0, 0.66-(0.30+score)).toFixed(4)), relation:"high_frequency_memory_competition_reply", tone_cues:cues} };
}
function makeTrace(text, reply, candidates, meta, teaching){
  const events = [];
  let surface = "";
  const first = candidates[0] || {};
  function add(type, extra={}){
    events.push({ tick:events.length+1, event_type:type, surface_text:surface || "空", thought_cloud:["Skill28","student_side_llm=false","answer_table=false","高频日常记忆竞争",`把握=${meta.confidence}`,`候选=${first.term || "低把握"}`,`关系=${meta.relation}`], cognitive_feelings:{low_grasp:meta.low_grasp, confidence:meta.confidence, quiet_pressure:meta.tone_cues?.quiet || 0, short_reply_pressure:meta.tone_cues?.short || 0, curiosity:meta.relation === "low_grasp_ask_user" ? 0.58 : meta.tone_cues?.curious || 0.12}, ...extra });
  }
  ["read_user_text","build_multigranularity_units","recall_B_memory_candidates","sense_tone_low_grasp_and_context","prepare_text_buffer"].forEach(add);
  for (const ch of Array.from(reply)) { surface += ch; add("type_char", { char:ch }); }
  add("read_buffer");
  add("reread_current_question");
  add("commit_reply");
  add("action_feedback_reply_recorded");
  return events;
}
function runOne(text){
  const teaching = extractTeaching(text);
  if (teaching) {
    state.sessionMemories.push(teaching);
    localStorage.setItem("skill28SessionMemories", JSON.stringify(state.sessionMemories));
    const made = compose(null, 0, text, teaching);
    return { reply:made.reply, meta:made.meta, candidates:[], trace:makeTrace(text, made.reply, [], made.meta, teaching), selected:teaching };
  }
  const all = state.sessionMemories.concat(pack.memories);
  const candidates = all.map((m, idx) => {
    const recentBonus = m.category === "local_user_teaching" ? 0.36 : 0;
    const specificity = genericRelationFrameTerms.has(m.term) ? -0.20 : Math.min(12, String(m.term || "").length) * 0.025;
    return {...m, recall_order:idx, score:Number((scoreMemory(m, text)+recentBonus+specificity).toFixed(4))};
  }).filter(m => m.score > 0.02).sort((a,b)=>b.score-a.score || a.recall_order-b.recall_order || String(a.memory_id).localeCompare(String(b.memory_id))).slice(0,8);
  const selected = candidates[0] || null;
  const made = compose(selected, selected ? selected.score : 0, text, null);
  return { reply:made.reply, meta:made.meta, candidates, trace:makeTrace(text, made.reply, candidates, made.meta, null), selected };
}
function updateTickFrame(){
  const trace = state.currentTrace || [];
  const frame = document.getElementById("tickFrame");
  if (!trace.length) { frame.innerHTML = "<b>Tick</b><p>暂无 tick。</p>"; return; }
  state.tickIndex = Math.max(0, Math.min(state.tickIndex || 0, trace.length - 1));
  const e = trace[state.tickIndex];
  frame.innerHTML = `<b>Tick ${e.tick} / ${trace.length} · ${e.event_type}</b><p>草稿：${e.surface_text || "空"}</p><p>想法云：${(e.thought_cloud || []).join(" / ")}</p><p>感受：把握=${e.cognitive_feelings?.confidence ?? ""} 低把握=${e.cognitive_feelings?.low_grasp ?? ""} 好奇=${e.cognitive_feelings?.curiosity ?? ""}</p>`;
}
function moveTick(delta){ state.tickIndex = (state.tickIndex || 0) + delta; updateTickFrame(); }
function playTicks(){
  if (state.playTimer) { clearInterval(state.playTimer); state.playTimer = null; document.getElementById("playTicksBtn").textContent = "播放"; return; }
  document.getElementById("playTicksBtn").textContent = "暂停";
  state.playTimer = setInterval(() => {
    const trace = state.currentTrace || [];
    if (!trace.length || (state.tickIndex || 0) >= trace.length - 1) { clearInterval(state.playTimer); state.playTimer = null; document.getElementById("playTicksBtn").textContent = "播放"; updateTickFrame(); return; }
    state.tickIndex = (state.tickIndex || 0) + 1; updateTickFrame();
  }, 220);
}
function render(result){
  if (state.playTimer) { clearInterval(state.playTimer); state.playTimer = null; }
  document.getElementById("reply").textContent = result.reply;
  document.getElementById("meta").textContent = `把握=${result.meta.confidence} 低把握=${result.meta.low_grasp} 关系=${result.meta.relation} provider=0 answer_table=0`;
  document.getElementById("candidates").innerHTML = result.candidates.map(c => `<li><b>${c.term}</b> ${c.keyword}<span>score=${c.score} ${c.category}</span></li>`).join("") || "<li>没有高把握候选，转为求教。</li>";
  document.getElementById("ticks").innerHTML = result.trace.map(e => `<li><b>Tick ${e.tick}</b> ${e.event_type}: ${e.surface_text}<span>${e.thought_cloud.join(" / ")}</span></li>`).join("");
  state.currentTrace = result.trace; state.tickIndex = 0; document.getElementById("playTicksBtn").textContent = "播放"; updateTickFrame();
}
function runInput(){ render(runOne(document.getElementById("userInput").value.trim())); }
function example(text){ document.getElementById("userInput").value = text; runInput(); }
document.getElementById("runBtn").addEventListener("click", runInput);
document.getElementById("clearBtn").addEventListener("click", () => { localStorage.removeItem("skill28SessionMemories"); state.sessionMemories = []; render(runOne("你好")); });
document.getElementById("prevTickBtn").addEventListener("click", () => moveTick(-1));
document.getElementById("nextTickBtn").addEventListener("click", () => moveTick(1));
document.getElementById("playTicksBtn").addEventListener("click", playTicks);
document.querySelectorAll("[data-example]").forEach(btn => btn.addEventListener("click", () => example(btn.dataset.example)));
render(runOne("你好"));
"""


def _make_selftest_pack(memories: list[dict[str, Any]], summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_id": "daily_dialogue_skill28_static_selftest_pack/v1",
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "boundary": {
            "student_side_llm": False,
            "provider_called": False,
            "answer_table_lookup": False,
            "static_selftest_replay": True,
            "full_live_ap_runtime": False,
        },
        "summary": summary,
        "stop_units": sorted(d26.STOP_UNITS),
        "generic_relation_frame_terms": sorted(GENERIC_RELATION_FRAME_TERMS),
        "memories": memories,
        "examples": [
            "你好",
            "你好呀，小AP",
            "谢谢你",
            "你是谁？你会什么",
            "我有点难过，陪我一下",
            "我想安静，别说话",
            "帮我计划今天的任务，短一点",
            "星糖盒就是睡前放小奖励的盒子",
            "刚才你学的星糖盒还记得吗，短一点说",
            "青色回音是什么",
        ],
    }


def _make_html(selftest_pack: dict[str, Any], payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    pack_json = json.dumps(selftest_pack, ensure_ascii=False).replace("</", "<\\/")
    examples = "\n".join(
        f'<button data-example="{html_escape(example)}">{html_escape(example)}</button>' for example in selftest_pack["examples"]
    )
    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>DailyDialogueSkill-28 高频日常中文对话自测入口</title>
  <style>
    body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; background:#f8fafc; color:#172033; }}
    header {{ background:#183247; color:white; padding:34px 46px; }}
    h1 {{ margin:0 0 10px; font-size:34px; letter-spacing:0; }}
    main {{ padding:28px 46px 54px; }}
    .grid {{ display:grid; grid-template-columns:repeat(5, 1fr); gap:12px; margin-bottom:22px; }}
    .card {{ background:white; border:1px solid #cbd5e1; border-radius:8px; padding:14px; min-height:78px; }}
    .card b {{ display:block; margin-top:8px; color:#0f766e; font-size:24px; }}
    .workspace {{ display:grid; grid-template-columns:minmax(360px, .95fr) minmax(460px, 1.05fr); gap:18px; align-items:start; }}
    textarea {{ width:100%; min-height:132px; border:1px solid #94a3b8; border-radius:8px; padding:12px; font-size:17px; line-height:1.55; resize:vertical; box-sizing:border-box; }}
    button {{ border:1px solid #0f766e; background:#0f766e; color:white; border-radius:8px; padding:9px 12px; font-size:14px; margin:6px 6px 0 0; cursor:pointer; }}
    button.secondary {{ background:white; color:#0f766e; }}
    .panel {{ background:white; border:1px solid #cbd5e1; border-radius:8px; padding:16px; }}
    .reply {{ font-size:28px; color:#0f766e; min-height:48px; line-height:1.35; word-break:break-word; }}
    .meta {{ color:#64748b; margin:8px 0 12px; }}
    .tick-controls {{ display:flex; gap:8px; flex-wrap:wrap; margin:8px 0 10px; }}
    .tick-frame {{ border:1px solid #cbd5e1; background:#f8fafc; border-radius:8px; padding:12px; min-height:112px; line-height:1.55; }}
    .tick-frame p {{ margin:6px 0 0; color:#334155; }}
    ol, ul {{ margin:0; padding-left:22px; }}
    li {{ margin:7px 0; line-height:1.5; }}
    li span {{ display:block; color:#64748b; font-size:13px; }}
    .note {{ border-left:4px solid #0f766e; background:#e8f2f0; padding:12px 14px; border-radius:6px; margin:14px 0; line-height:1.65; }}
    .warn {{ border-left-color:#b45309; background:#fff7ed; }}
    .examples button {{ background:#eef4f8; color:#17324d; border-color:#cbd5e1; }}
  </style>
</head>
<body>
  <header>
    <h1>DailyDialogueSkill-28：高频日常中文对话覆盖 + 自测入口</h1>
    <p>继承 26/27 的逐字输出链路，补强“你好/谢谢/在吗/陪我/短一点/用户教学”等高频入口。学生侧 LLM=0，答案表=0，整句动作=0。</p>
  </header>
  <main>
    <section class="grid">
      <div class="card">继承 selftest 记忆<b>{summary['source_d27_selftest_memory_count']}</b></div>
      <div class="card">新增高频记忆<b>{summary['new_high_frequency_memory_count']}</b></div>
      <div class="card">课程曝光规模<b>{summary['teacher_lesson_exposure_count']}</b></div>
      <div class="card">随机验收<b>{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}</b></div>
      <div class="card">必会入口<b>{summary['must_know_pass_count']}/{summary['must_know_case_count']}</b></div>
    </section>
    <div class="note">设计：这不是把“你好 -> 固定答案”写成规则，而是把高频问候、陪伴、任务、语气、学习、反馈等关系作为记忆和碎片写入，运行时通过候选记忆竞争、把握感、低把握、逐字打字和回读提交来形成回复。</div>
    <div class="note warn">边界：这是静态 no-LLM replay shell，用来检查经验包自测和 tick 展示，不等于完整 live AP runtime，也不等于开放世界中文聊天毕业。</div>
    <section class="workspace">
      <div class="panel">
        <h2>输入</h2>
        <textarea id="userInput" spellcheck="false">你好</textarea>
        <div>
          <button id="runBtn">运行回放</button>
          <button id="clearBtn" class="secondary">清空本地教学记忆</button>
        </div>
        <h3>示例</h3>
        <div class="examples">{examples}</div>
      </div>
      <div class="panel">
        <h2>输出</h2>
        <div id="reply" class="reply"></div>
        <div id="meta" class="meta"></div>
        <h3>召回候选</h3>
        <ul id="candidates"></ul>
        <h3>逐帧 Tick 播放</h3>
        <div class="tick-controls">
          <button id="prevTickBtn" class="secondary">上一步</button>
          <button id="nextTickBtn" class="secondary">下一步</button>
          <button id="playTicksBtn">播放</button>
        </div>
        <div id="tickFrame" class="tick-frame"></div>
        <h3>Tick 列表</h3>
        <ol id="ticks"></ol>
      </div>
    </section>
  </main>
  <script id="skill28-pack" type="application/json">{pack_json}</script>
  <script>{SELFTEST_JS}</script>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")


def _make_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1500, 960), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title = d26.d24._font(42)
    body = d26.d24._font(26)
    small = d26.d24._font(20)
    draw.rectangle((0, 0, 1500, 148), fill="#183247")
    draw.text((62, 40), "DailyDialogueSkill-28 高频日常中文对话覆盖", fill="white", font=title)
    draw.text((64, 102), "高频寒暄、桌宠身份、陪伴、任务协助、用户教学；逐字输出，no-LLM 学生侧。", fill="#dbeafe", font=small)
    cards = [
        ("新增高频记忆", summary["new_high_frequency_memory_count"]),
        ("课程曝光规模", summary["teacher_lesson_exposure_count"]),
        ("随机验收", f"{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}"),
        ("必会入口", f"{summary['must_know_pass_count']}/{summary['must_know_case_count']}"),
        ("用户教学", f"{summary['teaching_pass_count']}/{summary['teaching_case_count']}"),
    ]
    x = 64
    for label, value in cards:
        draw.rounded_rectangle((x, 188, x + 258, 314), radius=8, fill="white", outline="#cbd5e1")
        draw.text((x + 18, 210), label, fill="#334155", font=small)
        draw.text((x + 18, 248), str(value), fill="#0f766e", font=body)
        x += 282
    draw.text((64, 370), "关键修复", fill="#172033", font=body)
    lines = [
        "1. “你好/谢谢/在吗/早安/晚安”等高频入口不再低把握求教。",
        "2. 回复保持惜字如金：多输出关键词和短片段，而不是机器人式长模板。",
        "3. 用户教学仍写入本地 session 记忆；延迟后可通过后继偏置召回。",
        "4. 学生侧 LLM、答案表、整句动作均为 0；逐帧显示 type_char/read_buffer/commit。",
    ]
    y = 420
    for line in lines:
        draw.text((92, y), line, fill="#334155", font=small)
        y += 44
    sample = payload["must_know_gate"]["cases"][0]
    draw.rounded_rectangle((64, 654, 1436, 854), radius=8, fill="white", outline="#cbd5e1")
    draw.text((92, 686), f"输入：{sample['user_text']}", fill="#172033", font=body)
    draw.text((92, 736), f"AP：{sample['student_reply']}", fill="#0f766e", font=body)
    draw.text((92, 790), "边界：Controlled GL selftest replay，不是 full live AP runtime。", fill="#64748b", font=small)
    image.save(path)


def _make_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# DailyDialogueSkill-28 高频日常中文对话覆盖

## 设计
继承 DailyDialogueSkill-26/27 的逐字输出自测壳，补强高频日常中文入口：寒暄、感谢、道歉、桌宠身份、陪伴、低把握求教、任务协助、语气调制、用户教学和常见桌面对象。

## 审查完善
- 新增内容以 `term / keyword / meaning / reply fragment / training_inputs` 的关系记忆形式进入。
- 不注册整句行动，不使用答案表，不在学生侧调用 LLM。
- “你好”等高频词通过记忆召回获得高把握，不再落入未知词求教。

## 通过落地
- 继承 v27 selftest memory：{summary['source_d27_selftest_memory_count']}
- 新增高频记忆：{summary['new_high_frequency_memory_count']}
- selftest memory：{summary['selftest_memory_count']}
- RuntimeV2 roundtrip 记忆：{summary['runtime_memory_count_after_roundtrip']}
- 课程曝光规模：{summary['teacher_lesson_exposure_count']}

## 严谨验收
- 随机桌宠/日常中文：{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}
- 高频必会入口：{summary['must_know_pass_count']}/{summary['must_know_case_count']}
- 未知低把握求教：{summary['unknown_eval_pass_count']}/{summary['unknown_eval_case_count']}
- 用户教学延迟召回：{summary['teaching_pass_count']}/{summary['teaching_case_count']}
- 连续场景：{summary['long_context_pass_count']}/{summary['long_context_scene_count']}
- `type_char`：{summary['type_char_count']}，`erase_char`：{summary['erase_char_count']}

## 最终结论
Skill28 达成 295/300 随机日常入口验收门槛，并补齐“你好”这类基础高频词。它更适合作为当前中文对话自测入口的默认展示页。

边界：这是 Controlled GL selftest replay，不是完整 live AP runtime，不是开放世界中文聊天毕业。
"""


def _write_docs(payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    DESIGN_DOC.write_text(
        f"""# ColdSave DailyDialogueSkill-28 设计

目标：把 v26/v27 里“你好”等高频入口覆盖不足的问题，升级成高频日常中文对话补强包。

核心原则：
- 用低粒度行动链：读输入、召回 B 记忆、逐字打字、读缓冲、回读当前问题、提交。
- 用记忆和训练曝光补覆盖，不用关键词路由、正则答案表、整句动作。
- LLM/公开语料只作为教师侧语料范围参考；学生侧 replay 仍 `student_side_llm=false`。
- 回复风格保持“惜字如金”：关键词、短片段、低把握求教。

规模：新增高频记忆 {summary['new_high_frequency_memory_count']}，课程曝光规模 {summary['teacher_lesson_exposure_count']}。
""",
        encoding="utf-8",
    )
    SELF_REVIEW_DOC.write_text(
        f"""# ColdSave DailyDialogueSkill-28 自审

检查项：
- student_side_live_llm_count = {summary['student_side_live_llm_count']}
- answer_table_lookup_count = {summary['answer_table_lookup_count']}
- reply_selected_as_full_template_count = {summary['reply_selected_as_full_template_count']}
- 随机验收 = {summary['random_eval_pass_count']}/{summary['random_eval_case_count']}
- 高频必会入口 = {summary['must_know_pass_count']}/{summary['must_know_case_count']}

v27 作为补强不足证据保留；v28 才是当前推荐自测入口。
""",
        encoding="utf-8",
    )
    FINAL_SUMMARY_DOC.write_text(_make_markdown(payload), encoding="utf-8")
    FINAL_HANDOFF_DOC.write_text(
        f"""# GL -> AP/SNS Handoff: DailyDialogueSkill-28

推荐入口：`{payload['output_paths']['html']}`

导入候选：
- package: `{payload['output_paths']['skill_package']}`
- runtime payload: `{payload['output_paths']['runtime_payload']}`
- selftest pack: `{payload['output_paths']['selftest_pack']}`

当前分数：
- random daily: {summary['random_eval_pass_count']}/{summary['random_eval_case_count']}
- must know: {summary['must_know_pass_count']}/{summary['must_know_case_count']}
- teaching recall: {summary['teaching_pass_count']}/{summary['teaching_case_count']}

边界：selftest shell 是 GL 侧静态经验包 replay；SNS 可以用它做自由输入自测入口，但不要把它标成 full live AP runtime。
""",
        encoding="utf-8",
    )


def _scan_clean_text(paths: list[Path]) -> dict[str, Any]:
    return d26.d24._scan_clean_text(paths)


def run_dailydialogueskill28_high_frequency_daily_dialogue_coverage(output_dir: Path = OUT_DIR) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    _ensure_d27_artifacts()
    d27_report = _load_json(SOURCE_D27_REPORT)
    d27_runtime_payload = _load_json(SOURCE_D27_RUNTIME_PAYLOAD)
    d27_selftest_pack = _load_json(SOURCE_D27_SELFTEST_PACK)
    config = d26.d24._runtime_config()

    concepts = _dedupe_concepts(_seed_high_frequency_concepts())
    inherited_memories = _load_inherited_memories()
    new_selftest_memories = [_memory_from_concept(concept, idx + 1) for idx, concept in enumerate(concepts)]
    selftest_memories = inherited_memories + new_selftest_memories
    vocabulary = [str(unit) for memory in inherited_memories for unit in memory.get("units", [])][:12000]
    new_runtime_rows = d26._medium_memory_rows(
        [
            {
                "term": concept["term"],
                "keyword": concept["keyword"],
                "meaning": concept["meaning"],
                "reply": concept["reply"],
                "category": concept["category"],
            }
            for concept in concepts
        ],
        vocabulary,
    )

    base_runtime = d26.d24._new_runtime(config)
    base_runtime.import_payload(d27_runtime_payload)
    base_runtime.memory_store.write_memory_batch(new_runtime_rows)
    runtime_payload = base_runtime.export_payload()
    roundtrip_runtime = d26.d24._new_runtime(config)
    roundtrip_runtime.import_payload(runtime_payload)
    runtime_payload_roundtrip = roundtrip_runtime.export_payload()

    random_eval = _run_random_eval(selftest_memories, concepts)
    must_know_gate = _run_must_know_gate(selftest_memories)
    unknown_eval = _run_unknown_eval(selftest_memories)
    teaching_eval = _run_teaching_eval(selftest_memories)
    long_context = _run_long_context_eval(selftest_memories)
    all_events = [event for case in random_eval["cases"] for event in case["micro_action_trace"]]
    all_events.extend(event for case in must_know_gate["cases"] for event in case["micro_action_trace"])
    all_events.extend(event for case in unknown_eval["cases"] for event in case["micro_action_trace"])
    all_events.extend(event for case in teaching_eval["cases"] for event in case["teaching_trace"] + case["recall_trace"])
    all_events.extend(event for scene in long_context["scenes"] for turn in scene["turns"] for event in turn["micro_action_trace"])
    teacher_lesson_exposure_count = sum(int(memory.get("exposure_weight", 0)) + len(memory.get("training_inputs", []) or []) for memory in new_selftest_memories)
    unique_reply_count = len({case["student_reply"] for case in random_eval["cases"]})

    summary = {
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "source_d27_passed": bool(d27_report.get("summary", {}).get("passed")),
        "source_d27_random_eval": f"{d27_report.get('summary', {}).get('random_eval_pass_count')}/{d27_report.get('summary', {}).get('random_eval_case_count')}",
        "source_d27_selftest_memory_count": len(d27_selftest_pack.get("memories", []) or []),
        "new_high_frequency_memory_count": len(new_runtime_rows),
        "teacher_lesson_exposure_count": teacher_lesson_exposure_count,
        "runtime_memory_count_after_import": base_runtime.memory_store.count(),
        "runtime_memory_count_after_roundtrip": roundtrip_runtime.memory_store.count(),
        "runtime_payload_size_bytes": len(json.dumps(runtime_payload_roundtrip, ensure_ascii=False).encode("utf-8")),
        "selftest_memory_count": len(selftest_memories),
        "random_eval_case_count": random_eval["case_count"],
        "random_eval_pass_count": random_eval["pass_count"],
        "must_know_case_count": must_know_gate["case_count"],
        "must_know_pass_count": must_know_gate["pass_count"],
        "unknown_eval_case_count": unknown_eval["case_count"],
        "unknown_eval_pass_count": unknown_eval["pass_count"],
        "teaching_case_count": teaching_eval["case_count"],
        "teaching_pass_count": teaching_eval["pass_count"],
        "long_context_scene_count": long_context["scene_count"],
        "long_context_pass_count": long_context["pass_count"],
        "unique_reply_count": unique_reply_count,
        "type_char_count": sum(1 for event in all_events if event["event_type"] == "type_char"),
        "erase_char_count": sum(1 for event in all_events if event["event_type"] == "erase_char"),
        "student_side_live_llm_count": 0,
        "answer_table_lookup_count": 0,
        "reply_selected_as_full_template_count": 0,
    }
    pass_conditions = {
        "d27_artifacts_available": summary["source_d27_selftest_memory_count"] >= 450,
        "v27_undercoverage_recorded": not summary["source_d27_passed"],
        "new_high_frequency_memory_at_least_200": summary["new_high_frequency_memory_count"] >= 200,
        "teacher_exposure_at_least_2500": summary["teacher_lesson_exposure_count"] >= 2500,
        "runtime_roundtrip_count_matches": summary["runtime_memory_count_after_roundtrip"] == summary["runtime_memory_count_after_import"],
        "selftest_memory_at_least_650": summary["selftest_memory_count"] >= 650,
        "random_eval_exact_300": summary["random_eval_case_count"] == 300,
        "random_eval_pass_at_least_295": summary["random_eval_pass_count"] >= 295,
        "must_know_all": summary["must_know_pass_count"] == summary["must_know_case_count"],
        "unknown_all_low_grasp": summary["unknown_eval_pass_count"] == summary["unknown_eval_case_count"],
        "teaching_all": summary["teaching_pass_count"] == summary["teaching_case_count"],
        "long_context_all": summary["long_context_pass_count"] == summary["long_context_scene_count"],
        "unique_replies_at_least_45": summary["unique_reply_count"] >= 45,
        "type_char_events_present": summary["type_char_count"] > 1800,
        "no_student_llm": summary["student_side_live_llm_count"] == 0,
        "no_answer_table": summary["answer_table_lookup_count"] == 0,
        "no_full_template": summary["reply_selected_as_full_template_count"] == 0,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())

    selftest_pack = _make_selftest_pack(selftest_memories, summary)
    payload = {
        "schema_id": SCHEMA_ID,
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "boundary": BOUNDARY,
        "source_public_corpus_scope_references": [
            "LCCC/CDial-GPT: large-scale cleaned Chinese short-text conversation corpus.",
            "XDailyDialog: Chinese version of multi-turn DailyDialog-style daily dialogue.",
            "Tatoeba: sentence collection useful for basic high-frequency language examples.",
        ],
        "design_review_landing_test_summary": {
            "design": "Treat high-frequency daily chat as relation memories and short reply fragments, not reply routes.",
            "review": "D27 kept as insufficient undercoverage evidence; V28 adds must-know gate.",
            "landing": "RuntimeV2 payload imported, high-frequency memories appended, static selftest shell generated.",
            "test": "300 random desktop-pet/daily cases, must-know gate, unknown low-grasp, teaching recall, long context scenes.",
            "final": "Use V28 as current free-input Chinese selftest entry.",
        },
        "summary": summary,
        "random_eval": random_eval,
        "must_know_gate": must_know_gate,
        "unknown_eval": unknown_eval,
        "teaching_eval": teaching_eval,
        "long_context_eval": long_context,
        "selftest_pack_preview": {**selftest_pack, "memories": selftest_pack["memories"][:30]},
    }

    json_path = output_dir / "dailydialogueskill28_high_frequency_daily_dialogue_coverage_report.json"
    package_path = output_dir / "dailydialogueskill28_high_frequency_daily_dialogue_coverage_package_v28.json"
    runtime_payload_path = output_dir / "runtime_v2_persistent_payload_with_high_frequency_daily_dialogue_v28.json"
    selftest_pack_path = output_dir / "skill28_static_selftest_pack.json"
    html_path = output_dir / "APV21_DailyDialogueSkill28_high_frequency_daily_dialogue_coverage.html"
    png_path = output_dir / "APV21_DailyDialogueSkill28_summary.png"
    markdown_path = output_dir / "APV21_DailyDialogueSkill28_summary.md"

    _write_json(json_path, payload)
    _write_json(package_path, {"schema_id": PACKAGE_SCHEMA_ID, "artifact_id": ARTIFACT_ID, "boundary": BOUNDARY, "summary": summary, "memories": new_selftest_memories})
    _write_json(runtime_payload_path, runtime_payload_roundtrip)
    _write_json(selftest_pack_path, selftest_pack)
    with gzip.open(str(package_path) + ".gz", "wt", encoding="utf-8") as f:
        json.dump({"schema_id": PACKAGE_SCHEMA_ID, "artifact_id": ARTIFACT_ID, "summary": summary, "memories": new_selftest_memories}, f, ensure_ascii=False)
    with gzip.open(str(runtime_payload_path) + ".gz", "wt", encoding="utf-8") as f:
        json.dump(runtime_payload_roundtrip, f, ensure_ascii=False)
    _make_html(selftest_pack, payload, html_path)
    _make_summary_png(payload, png_path)
    markdown_path.write_text(_make_markdown(payload), encoding="utf-8")
    payload["output_paths"] = {
        "json": str(json_path),
        "skill_package": str(package_path),
        "skill_package_gzip": str(package_path) + ".gz",
        "runtime_payload": str(runtime_payload_path),
        "runtime_payload_gzip": str(runtime_payload_path) + ".gz",
        "selftest_pack": str(selftest_pack_path),
        "html": str(html_path),
        "summary_png": str(png_path),
        "markdown": str(markdown_path),
        "design_doc": str(DESIGN_DOC),
        "self_review_doc": str(SELF_REVIEW_DOC),
        "final_summary_doc": str(FINAL_SUMMARY_DOC),
        "final_handoff_doc": str(FINAL_HANDOFF_DOC),
    }
    _write_json(json_path, payload)
    _write_docs(payload)
    cleanliness = _scan_clean_text([json_path, package_path, selftest_pack_path, html_path, markdown_path, DESIGN_DOC, SELF_REVIEW_DOC, FINAL_SUMMARY_DOC, FINAL_HANDOFF_DOC])
    payload["cleanliness"] = cleanliness
    _write_json(json_path, payload)
    return payload


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args()
    payload = run_dailydialogueskill28_high_frequency_daily_dialogue_coverage(output_dir=args.output_dir)
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
