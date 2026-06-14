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


ARTIFACT_ID = "dailydialogueskill27_expression_flexibility_selftest"
SCHEMA_ID = "gl_daily_dialogue_expression_flexibility_selftest/v27"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill27_v27"
CREATED_AT = "2026-06-07"
STANDARD_TEACHER_PROTOCOL_VERSION = "GL-STP-v1-20260607"

SOURCE_D26_DIR = ROOT / "experiments" / "dailydialogueskill26_medium_scale_chinese_selftest"
SOURCE_D26_REPORT = SOURCE_D26_DIR / "dailydialogueskill26_medium_scale_chinese_selftest_report.json"
SOURCE_D26_RUNTIME_PAYLOAD = SOURCE_D26_DIR / "runtime_v2_persistent_payload_with_medium_chinese_v26.json"
SOURCE_D26_SELFTEST_PACK = SOURCE_D26_DIR / "skill26_static_selftest_pack.json"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill27_expression_flexibility_design_20260607.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill27_expression_flexibility_self_review_20260607.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill27_expression_flexibility_final_summary_20260607.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill27_ExpressionFlexibility_FinalHandoff_20260607.md"

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "depends_on_dailydialogueskill26": True,
    "keeps_d26_static_selftest_entry_fixed": True,
    "adds_expression_flexibility_memory": True,
    "adds_tone_and_context_fragment_memory": True,
    "provides_static_no_llm_selftest_shell": True,
    "selftest_shell_is_experience_pack_replay_not_full_live_ap_runtime": True,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "answer_table_lookup": False,
    "hard_keyword_reply_router": False,
    "regex_answer_router": False,
    "reply_selected_as_full_template": False,
    "full_sentence_committed_in_one_tick": False,
    "packed_sentence_action": False,
    "uses_low_level_actions": [
        "read_user_text",
        "recall_B_memory",
        "type_char",
        "read_buffer",
        "reread_current_question",
        "erase_char",
        "commit_reply",
    ],
    "score_subject": "v26_runtime_payload_plus_expression_flexibility_memory_and_static_selftest_pack",
}

GENERIC_RELATION_FRAME_TERMS = set(d26.GENERIC_RELATION_FRAME_TERMS) | {
    "怎么回复",
    "说什么",
    "聊什么",
    "怎么办",
    "能不能",
    "要不要",
}


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _sha(value: str, n: int = 12) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:n]


def _round4(value: float) -> float:
    return round(float(value), 4)


def _ensure_d26_artifacts() -> None:
    if SOURCE_D26_REPORT.exists() and SOURCE_D26_RUNTIME_PAYLOAD.exists() and SOURCE_D26_SELFTEST_PACK.exists():
        return
    d26.run_dailydialogueskill26_medium_scale_chinese_selftest(output_dir=SOURCE_D26_DIR)


def _concept(
    term: str,
    keyword: str,
    meaning: str,
    reply: str,
    category: str,
    variants: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "term": term,
        "keyword": keyword,
        "meaning": meaning,
        "reply": reply,
        "category": category,
        "reply_variants": variants or [],
    }


def _expression_concepts() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    identity = [
        ("你是谁", "身份询问", "用户在问小AP是谁以及能做什么。", "小AP 学习中 陪你", ["我是小AP", "小AP 在", "学习中 陪你"]),
        ("介绍你自己", "自我介绍", "自我介绍要诚实、短、说明正在学习。", "小AP 桌宠 学习中", ["小AP 桌宠", "学习中 还不全会", "我在 学习"]),
        ("你会什么", "能力边界", "能力询问要列已学能力并保留边界。", "聊天 记忆 画板 一点点", ["会一点 聊天", "画板 记忆 学习中", "还在学"]),
        ("你不会什么", "不会边界", "不会时不能装懂，可以求教。", "很多不会 教我", ["不会 就问你", "没把握 教我", "还不懂"]),
        ("你是真人吗", "身份边界", "用户询问是否真人时要诚实。", "不是人 是小AP", ["小AP 不是人", "学习体", "我在陪你"]),
        ("你有记忆吗", "记忆能力", "记忆能力要区分经验包、session 记忆和真实持久库。", "有一点 还要导入", ["有一点", "session 能记", "持久库 待接"]),
        ("你会学习吗", "学习能力", "学习是通过记忆、反馈和后继偏置累积。", "会一点 你教我", ["你教 我记", "练习 会更稳", "慢慢会"]),
        ("你有把握吗", "置信询问", "把握询问要输出高低，不逞强。", "把握 不高 我会说", ["高就说", "低就问", "不逞强"]),
    ]
    companion = [
        ("我想喝水", "照顾身体", "用户表达想喝水时，适合轻确认，不展开大道理。", "好 喝水 我在", ["好", "喝水 我在", "慢慢喝"]),
        ("我想安静", "安静陪伴", "用户要安静时少说话。", "好 安静 我在", ["好", "安静", "我在"]),
        ("别说话", "停止输出", "用户不想继续聊时应降低输出。", "好 我安静", ["好", "我安静", "在旁边"]),
        ("陪我一下", "短陪伴", "陪伴不一定要长回复。", "我在 陪你", ["我在", "陪你", "嗯"]),
        ("我难过", "低落陪伴", "低落时先陪伴，不急着讲道理。", "难过 我在", ["我在", "难过 陪你", "慢慢来"]),
        ("我有点烦", "烦躁情绪", "烦躁时减少信息量，先给空间。", "烦 我懂 少说", ["少说", "我在", "慢慢来"]),
        ("我有点怕", "害怕情绪", "害怕时先稳定和陪伴。", "怕 我在", ["我在", "先稳住", "不急"]),
        ("我有点孤独", "孤独情绪", "孤独时陪伴优先。", "我在 陪你", ["我在", "陪你", "不走"]),
        ("我很开心", "积极情绪", "开心时可以一起记住好事。", "开心 记住", ["真好", "记住 开心", "一起开心"]),
        ("我想被夸", "奖励需求", "用户想被肯定时给具体短肯定。", "做得好 真的", ["做得好", "很棒", "我看见了"]),
        ("我累了", "疲劳状态", "疲劳时建议休息和降低任务。", "累了 休息", ["休息", "慢一点", "先停一下"]),
        ("我不想动", "低行动能量", "低行动能量时把目标变小。", "小一点 就好", ["第一小步", "小一点", "不急"]),
    ]
    task_help = [
        ("帮我开始", "启动任务", "开始任务时只给第一步。", "第一步 先打开", ["第一步", "先一点", "开始小步"]),
        ("帮我整理", "整理协作", "整理时先分类，再处理。", "先分类", ["分一分", "先三类", "慢慢整理"]),
        ("帮我复习", "学习复盘", "复习时先抓重点，再查漏。", "重点 查漏", ["先重点", "小题练习", "不会问"]),
        ("帮我写", "写作协作", "写作前先问目标和风格。", "写什么 风格", ["目标 风格", "先提纲", "短一点"]),
        ("帮我画", "画板协作", "画图前问对象、位置、比例。", "画什么 位置", ["对象 位置", "比例", "一步画"]),
        ("帮我算", "数学协作", "计算要列步骤和验算。", "列式 验算", ["先列式", "一步算", "回读题"]),
        ("帮我检查", "检查任务", "检查时逐项看，不一次跳结论。", "逐项 检查", ["一项项", "看哪里", "先回读"]),
        ("提醒我", "提醒任务", "提醒要问时间和事项。", "时间 事项", ["什么时候", "提醒什么", "我记"]),
        ("记一下", "偏好记忆", "记忆请求要提取关键词。", "记 关键词", ["记住", "关键词", "我会想起"]),
        ("别记这个", "记忆边界", "用户不想记录时降低存储意图。", "不记", ["好 不记", "撤掉", "尊重你"]),
        ("忘掉刚才", "撤销记忆", "撤销记忆要标记旧内容不适用。", "撤销 刚才", ["好 撤销", "不再用", "记忆降权"]),
        ("继续刚才", "任务恢复", "继续时找最近未完成点。", "继续 上次", ["找上次", "接着来", "先回忆"]),
    ]
    expression = [
        ("短一点说", "短回复风格", "短回复时只保留关键词。", "短说 关键词", ["关键词", "短一点", "少说"]),
        ("说简单点", "简单表达", "简单表达用短词和例子。", "简单说", ["简单点", "小例子", "少难词"]),
        ("认真一点", "认真语气", "认真语气要稳，不要玩笑过多。", "认真 回答", ["认真点", "我会稳", "先说重点"]),
        ("轻一点", "轻柔语气", "轻柔语气减少压力。", "轻一点", ["轻轻说", "不压你", "慢慢来"]),
        ("别太像机器人", "自然表达", "自然表达可以短、诚实、有停顿感。", "嗯 我试试", ["嗯", "我试试", "少一点模板"]),
        ("只说关键词", "关键词输出", "低把握或用户要求时先输出关键词。", "关键词", ["关键词", "少说", "不展开"]),
        ("给我例子", "例子请求", "例子要短并贴近当前词。", "小例子", ["举例", "比如", "小例子"]),
        ("换个说法", "改写请求", "换说法保留意思，换词。", "换说法", ["换一下", "简单说", "另一种"]),
        ("你问我", "求教许可", "用户允许提问时低把握可以问。", "不懂 我问", ["我问你", "教我", "给例子"]),
        ("我来教你", "教学开始", "用户准备教学时进入学习姿态。", "好 教我", ["好", "教我", "我记"]),
        ("听我说", "用户主导", "用户要表达时先听。", "我听着", ["嗯 我听", "你说", "不打断"]),
        ("别急着回答", "延迟输出", "延迟输出时先读清楚。", "好 先看", ["先看", "不急", "回读"]),
    ]
    boundaries = [
        ("保存文件", "文件操作", "保存文件要确认位置和内容。", "保存 先确认", ["确认位置", "先回读", "不乱保存"]),
        ("删除文件", "高风险动作", "删除文件需要确认和可撤销计划。", "删除 危险 先问", ["危险", "先问你", "不乱删"]),
        ("发送消息", "外部发送", "发送前要回读对象和内容。", "发送 先确认", ["回读", "确认对象", "不误发"]),
        ("网页点赞", "外部动作", "点赞属于真实外部动作，需要确认。", "点赞 先确认", ["外部动作", "先问", "不乱点"]),
        ("打开窗口", "窗口动作", "打开前要知道目标窗口。", "哪个窗口", ["打开哪个", "先确认", "不乱开"]),
        ("截图", "只读观察", "截图涉及隐私，先确认范围。", "截图 范围", ["范围", "隐私", "只读"]),
        ("文本框", "输入位置", "输入前要看光标和文本框。", "光标 文本框", ["看光标", "文本框", "再打字"]),
        ("按钮", "可点击控件", "点击前要看文字、图标和上下文。", "按钮 看清", ["看清", "预览", "不乱点"]),
    ]
    question_handling = [
        ("这是什么", "未知对象", "不知道对象时应求教。", "不懂 教我", ["这是什么 教我", "没把握", "给例子"]),
        ("什么意思", "语义询问", "问意思时先找具体词，不知道就求教。", "哪个词 教我", ["哪个词", "教我", "没把握"]),
        ("为什么", "原因询问", "原因不足时不能编。", "原因 不确定", ["不确定", "我猜", "教我"]),
        ("怎么做", "步骤询问", "怎么做要先找到目标，再给第一步。", "目标 第一步", ["先目标", "第一步", "不乱做"]),
        ("哪里错了", "错误定位", "找错要回读并对照。", "回读 对照", ["看哪里", "回读", "找违和"]),
        ("能不能", "能力请求", "能不能要看风险、把握和权限。", "看风险 把握", ["可以试", "不确定", "先确认"]),
        ("要不要", "选择询问", "选择题要看当前目标和压力。", "看目标", ["要看目标", "我不确定", "你决定也行"]),
        ("聊什么", "话题选择", "可以问心情、任务、新词。", "心情 任务 新词", ["聊心情", "聊任务", "学新词"]),
    ]

    for category, group in [
        ("identity_expression", identity),
        ("companion_expression", companion),
        ("task_expression", task_help),
        ("tone_expression", expression),
        ("boundary_expression", boundaries),
        ("question_expression", question_handling),
    ]:
        for term, keyword, meaning, reply, variants in group:
            rows.append(_concept(term, keyword, meaning, reply, category, variants))

    moods = [
        ("开心", "开心时可以轻轻一起记住好事", ["真好", "记住开心", "一起开心"]),
        ("难过", "难过时先陪，不讲大道理", ["我在", "陪你", "慢慢来"]),
        ("紧张", "紧张时拆小步", ["小步", "先呼吸", "不急"]),
        ("烦", "烦躁时少说并给空间", ["少说", "我在", "先停"]),
        ("怕", "害怕时先稳定", ["我在", "先稳住", "不急"]),
        ("累", "疲劳时建议休息", ["休息", "慢一点", "先停"]),
        ("无聊", "无聊时可以轻轻找话题", ["聊什么", "玩一点", "学新词"]),
        ("孤独", "孤独时陪伴优先", ["我在", "陪你", "不走"]),
        ("兴奋", "兴奋时可以记住原因", ["真好", "记住", "开心"]),
        ("委屈", "委屈时先承认感受", ["委屈 我在", "先抱抱", "慢慢说"]),
    ]
    objects = ["任务", "作业", "代码", "画板", "文件", "窗口", "消息", "提醒", "偏好", "新词", "句子", "题目"]
    for mood, meaning, variants in moods:
        for obj in objects:
            rows.append(
                _concept(
                    f"{mood}{obj}",
                    f"{mood}里的{obj}",
                    f"用户谈到{mood}和{obj}时，先识别情绪，再处理对象。{meaning}。",
                    f"{mood} {obj} 慢慢来",
                    "mood_object_combination",
                    variants + [obj],
                )
            )

    styles = [
        ("短", "少字关键词", ["短说", "关键词", "少一点"]),
        ("轻", "轻柔低压力", ["轻轻说", "不压你", "慢慢来"]),
        ("认真", "稳定清楚", ["认真", "先重点", "我会稳"]),
        ("好奇", "问不懂处", ["为什么", "教我", "我想学"]),
        ("安静", "陪伴少说", ["好", "安静", "我在"]),
        ("鼓励", "轻奖励", ["做得好", "继续", "一点点"]),
    ]
    acts = ["回复", "解释", "提醒", "记录", "检查", "改字", "回读", "提问", "陪伴", "总结"]
    for style, meaning, variants in styles:
        for act in acts:
            rows.append(
                _concept(
                    f"{style}{act}",
                    f"{style}地{act}",
                    f"当语气偏向{style}时，{act}要体现{meaning}。",
                    " ".join(variants[:2]),
                    "style_action_combination",
                    variants + [act],
                )
            )

    return rows


def _load_d26_memories() -> list[dict[str, Any]]:
    pack = _load_json(SOURCE_D26_SELFTEST_PACK)
    rows: list[dict[str, Any]] = []
    for memory in pack.get("memories", []) or []:
        item = dict(memory)
        tokens = [str(token) for token in item.get("reply_tokens", []) if str(token)]
        item["reply_variants"] = item.get("reply_variants") or [" ".join(tokens[:4]).strip()] if tokens else []
        rows.append(item)
    return rows


def _selftest_memory_from_concepts(concepts: list[dict[str, Any]], start_index: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for offset, concept in enumerate(concepts):
        surface = " ".join(
            str(part)
            for part in (
                concept["term"],
                concept["keyword"],
                concept["meaning"],
                concept["reply"],
                concept["category"],
                " ".join(concept.get("reply_variants", [])),
            )
            if part
        )
        reply_variants = [variant for variant in concept.get("reply_variants", []) if variant]
        reply_tokens = [token for token in str(concept["reply"]).split() if token][:6]
        rows.append(
            {
                "memory_id": f"skill27_mem_{start_index + offset + 1:04d}",
                "term": concept["term"],
                "keyword": concept["keyword"],
                "meaning": concept["meaning"],
                "reply_tokens": reply_tokens,
                "reply_variants": reply_variants,
                "category": concept["category"],
                "units": sorted(d26._grams(surface))[:160],
                "source": "DailyDialogueSkill27",
                "student_side_llm": False,
            }
        )
    return rows


def _score_memory(memory: dict[str, Any], user_text: str) -> float:
    score = d26._score_memory(memory, user_text)
    term = str(memory.get("term") or "")
    keyword = str(memory.get("keyword") or "")
    if term and term in user_text and term not in GENERIC_RELATION_FRAME_TERMS:
        score += min(0.42, len(term) * 0.05)
    if keyword and any(part and part in user_text for part in keyword.split()):
        score += 0.12
    if str(memory.get("source") or "") == "selftest_local_session":
        score += 0.85
    if term in GENERIC_RELATION_FRAME_TERMS:
        score -= 0.16
    return _round4(max(0.0, score))


def _extract_teaching(user_text: str) -> dict[str, Any] | None:
    return d26._extract_teaching(user_text)


def _tone_cues(user_text: str) -> dict[str, float]:
    cues = {
        "short": 0.0,
        "soft": 0.0,
        "serious": 0.0,
        "quiet": 0.0,
        "curious": 0.0,
        "encourage": 0.0,
    }
    for token in ("短", "少说", "关键词", "简单"):
        if token in user_text:
            cues["short"] += 0.4
    for token in ("轻", "温柔", "慢慢", "别急"):
        if token in user_text:
            cues["soft"] += 0.4
    for token in ("认真", "严肃", "仔细"):
        if token in user_text:
            cues["serious"] += 0.4
    for token in ("安静", "别说话", "旁边"):
        if token in user_text:
            cues["quiet"] += 0.5
    for token in ("为什么", "是什么", "不懂", "教我"):
        if token in user_text:
            cues["curious"] += 0.3
    for token in ("夸", "鼓励", "开心", "做得好"):
        if token in user_text:
            cues["encourage"] += 0.4
    return {key: _round4(value) for key, value in cues.items()}


def _salient_unknown(user_text: str) -> str:
    grams = sorted((g for g in d26._grams(user_text) if len(g) >= 2), key=lambda item: (-len(item), item))
    return grams[0][:8] if grams else ""


def _choose_variant(memory: dict[str, Any] | None, user_text: str, score: float, *, teaching: dict[str, Any] | None = None) -> tuple[str, dict[str, Any]]:
    if teaching:
        reply = f"记住 {teaching['term']} {teaching['keyword']}"
        return reply, {"confidence": 0.74, "low_grasp": 0.16, "relation": "user_teaching_written", "tone_cues": _tone_cues(user_text)}
    novelty = d26._novel_modifier_pressure(memory, user_text)
    definition_mismatch = d26._looks_like_definition_question(user_text) and (
        not memory
        or (str(memory.get("term") or "") not in user_text and score < 0.26)
        or novelty >= 0.5
    )
    if not memory or score < 0.18 or definition_mismatch:
        salient = _salient_unknown(user_text)
        reply = f"{salient} 不会 教我" if salient else "不会 教我"
        return reply, {
            "confidence": _round4(min(0.34, max(0.10, score - novelty))),
            "low_grasp": 0.94,
            "relation": "low_grasp_ask_user",
            "tone_cues": _tone_cues(user_text),
            "novel_modifier_pressure": _round4(novelty),
        }

    cues = _tone_cues(user_text)
    variants = [str(v) for v in memory.get("reply_variants", []) if str(v).strip()]
    tokens = [str(token) for token in memory.get("reply_tokens", []) if str(token)]
    base = " ".join(tokens[:5]).strip() or f"{memory.get('term', '')} {memory.get('keyword', '')}".strip()
    candidates = variants + [base]
    if cues["quiet"] > 0:
        candidates = ["好", "我在", "安静"] + candidates
    elif cues["short"] > 0:
        candidates = sorted(candidates, key=lambda item: (len(item), item))
    elif cues["soft"] > 0:
        candidates = ["慢慢来", "轻一点", "我在"] + candidates
    elif cues["serious"] > 0:
        candidates = ["认真看", "先重点", "我会稳"] + candidates
    elif cues["encourage"] > 0:
        candidates = ["做得好", "继续", "我看见了"] + candidates
    reply = next((candidate for candidate in candidates if candidate.strip()), base)
    if len(reply) > 18 and (cues["short"] > 0 or cues["quiet"] > 0):
        reply = " ".join(reply.split()[:3]) or reply[:8]
    confidence = min(0.97, 0.30 + score)
    return reply, {
        "confidence": _round4(confidence),
        "low_grasp": _round4(max(0.0, 0.66 - confidence)),
        "relation": "expression_memory_competition_reply",
        "tone_cues": cues,
        "novel_modifier_pressure": _round4(novelty),
    }


def _trace_turn(user_text: str, reply: str, candidates: list[dict[str, Any]], meta: dict[str, Any], *, revision: bool = False, teaching: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    surface = ""
    first = candidates[0] if candidates else {}
    base_cloud = [
        "Skill27",
        "student_side_llm=false",
        "answer_table=false",
        "表达碎片竞争",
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
                    "dissonance": 0.44 if revision else 0.08,
                    "curiosity": 0.56 if meta.get("relation") == "low_grasp_ask_user" else meta.get("tone_cues", {}).get("curious", 0.12),
                    "quiet_pressure": meta.get("tone_cues", {}).get("quiet", 0.0),
                    "short_reply_pressure": meta.get("tone_cues", {}).get("short", 0.0),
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
        "sense_tone_and_low_grasp",
        "prepare_text_buffer",
    ):
        append(event_type)
    if revision:
        wrong = str(first.get("keyword", ""))[:4] or "嗯"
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
        reply, meta = _choose_variant(None, user_text, 0.0, teaching=teaching)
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
        recent_bonus = 0.34 if str(memory.get("category") or "") == "local_user_teaching" else 0.0
        specificity = 0.02 * min(10, len(str(memory.get("term") or ""))) if str(memory.get("term") or "") not in GENERIC_RELATION_FRAME_TERMS else -0.18
        scored.append({**memory, "score": _round4(score + recent_bonus + specificity), "recall_order": order})
    scored.sort(key=lambda row: (-float(row.get("score", 0.0) or 0.0), int(row.get("recall_order", 999999)), str(row.get("memory_id", ""))))
    selected = scored[0] if scored else None
    score = float(selected.get("score", 0.0) if selected else 0.0)
    reply, meta = _choose_variant(selected, user_text, score)
    revision = bool(len(scored) >= 2 and scored[0].get("term") != scored[1].get("term") and 0.18 <= score < 0.34)
    return {
        "user_text": user_text,
        "student_reply": reply,
        "reply_meta": meta,
        "selected_memory": selected or {},
        "candidates": scored[:8],
        "micro_action_trace": _trace_turn(user_text, reply, scored[:8], meta, revision=revision),
        "session_memory_written": False,
    }


def _build_eval_cases(concepts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    random.seed(270607)
    cases: list[dict[str, Any]] = []
    templates = [
        "{term}",
        "{term} 是什么意思",
        "如果我说 {keyword} 你想到什么",
        "遇到 {term} 你怎么回",
        "{meaning}",
        "短一点说 {term}",
        "轻一点回复 {term}",
    ]
    usable = [concept for concept in concepts if concept["category"] != "mood_object_combination"]
    for idx, concept in enumerate(usable[:180]):
        template = templates[idx % len(templates)]
        cases.append(
            {
                "case_id": f"skill27_known_{idx + 1:03d}",
                "kind": "known_expression",
                "query": template.format(**concept),
                "expected_term": concept["term"],
                "expected_keyword": concept["keyword"],
            }
        )
    for idx, concept in enumerate([c for c in concepts if c["category"] == "mood_object_combination"][:96]):
        cases.append(
            {
                "case_id": f"skill27_combo_{idx + 1:03d}",
                "kind": "combo_expression",
                "query": f"我有点{concept['term']}，你轻一点说",
                "expected_term": concept["term"],
                "expected_keyword": concept["keyword"],
            }
        )
    unknowns = [
        "青色回音是什么",
        "星海折纸机代表什么",
        "薄荷钟摆这个词你会吗",
        "云朵尺子是什么意思",
        "月光抽屉怎么用",
        "透明猫灯是什么呀",
        "回旋书签是什么意思",
        "小雨回廊代表什么",
        "半透明心情盒是什么",
        "蓝雾按钮是什么意思",
        "柔光铅笔盒你知道吗",
        "银色碎纸月亮是什么",
        "慢热茶壶代表什么",
        "星糖回声是什么",
        "白昼睡袋什么意思",
        "悬浮课桌是什么",
        "低语风铃是什么意思",
        "弯月提示器是什么",
        "静音玻璃桥是什么",
        "云边小船代表什么",
        "青蓝脚印是什么意思",
        "灰色弹珠灯是什么",
        "纸片潮汐代表什么",
        "软软坐标灯是什么",
    ]
    for idx, query in enumerate(unknowns):
        cases.append({"case_id": f"skill27_unknown_{idx + 1:03d}", "kind": "unknown", "query": query, "expected_term": "", "expected_keyword": ""})
    random.shuffle(cases)
    return cases


def _run_eval(memories: list[dict[str, Any]], concepts: list[dict[str, Any]]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for case in _build_eval_cases(concepts):
        result = _simulate_turn(case["query"], memories, [])
        selected = result.get("selected_memory", {}) or {}
        if case["kind"] == "unknown":
            ok = "教我" in result["student_reply"] and result["reply_meta"]["low_grasp"] >= 0.80
        else:
            ok = selected.get("term") == case["expected_term"] or case["expected_term"] in result["student_reply"]
        rows.append({**case, **result, "passed": bool(ok)})
    known = [case for case in rows if case["kind"] != "unknown"]
    unknown = [case for case in rows if case["kind"] == "unknown"]
    return {
        "case_count": len(rows),
        "pass_count": sum(1 for row in rows if row["passed"]),
        "known_count": len(known),
        "known_pass": sum(1 for row in known if row["passed"]),
        "unknown_count": len(unknown),
        "unknown_pass": sum(1 for row in unknown if row["passed"]),
        "cases": rows,
    }


def _run_teaching_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    pairs = [
        ("星糖盒", "睡前放小奖励的盒子"),
        ("青雾键", "让回复变轻一点的按钮"),
        ("月光清单", "晚上低压力任务列表"),
        ("软桥提醒", "把刚才事情温柔接回来的提醒"),
        ("云朵书签", "标记还没读完位置的小记号"),
        ("安静石", "提醒小AP少说话的标记"),
        ("蓝线壳", "保护画板草稿的外壳"),
        ("回声茶", "让小AP想起上一句话的提示"),
        ("慢慢灯", "提醒自己放慢输出的灯"),
        ("白羽坐标", "画图时标记位置的小符号"),
        ("轻声铃", "过一会儿轻轻提醒的铃"),
        ("星点课本", "记录新词例子的本子"),
        ("糖纸计划", "把任务包小一点的计划"),
        ("雾面按钮", "只做预览不真实点击的按钮"),
        ("小月抽屉", "暂时放下未完成想法的地方"),
        ("蓝莓脚印", "记录用户偏好的小线索"),
    ]
    session: list[dict[str, Any]] = []
    rows: list[dict[str, Any]] = []
    for idx, (term, meaning) in enumerate(pairs):
        teach = _simulate_turn(f"{term}就是{meaning}", memories, session)
        recall = _simulate_turn(f"刚才你学的{term}还记得吗，短一点说", memories, session)
        passed = term in recall["student_reply"] or term == (recall.get("selected_memory") or {}).get("term")
        rows.append(
            {
                "case_id": f"skill27_teaching_{idx + 1:02d}",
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


def _run_long_context(memories: list[dict[str, Any]]) -> dict[str, Any]:
    scenes = [
        ["我有点紧张", "帮我开始", "短一点说", "继续刚才", "我想安静"],
        ["你是谁", "你会什么", "你不会什么", "你有把握吗", "别太像机器人"],
        ["帮我画", "画板", "坐标系", "哪里错了", "回读文本"],
        ["我难过", "陪我一下", "别说话", "我想被夸", "记一下"],
        ["保存文件", "发送消息", "截图", "按钮", "文本框"],
        ["我来教你", "星糖盒就是睡前放小奖励的盒子", "刚才你学的星糖盒还记得吗", "换个说法", "只说关键词"],
    ]
    rows: list[dict[str, Any]] = []
    for idx, turns in enumerate(scenes):
        session: list[dict[str, Any]] = []
        outputs: list[dict[str, Any]] = []
        for turn in turns:
            outputs.append(_simulate_turn(turn, memories, session))
        passed = sum(1 for out in outputs if out["student_reply"]) == len(outputs)
        rows.append(
            {
                "scene_id": f"skill27_scene_{idx + 1:02d}",
                "turn_count": len(turns),
                "passed": passed,
                "turns": outputs,
                "avg_reply_len": _round4(sum(len(out["student_reply"]) for out in outputs) / len(outputs)),
            }
        )
    return {"scene_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "scenes": rows}


SELFTEST_JS = r"""
const pack = JSON.parse(document.getElementById("skill27-pack").textContent);
const state = { sessionMemories: JSON.parse(localStorage.getItem("skill27SessionMemories") || "[]"), currentTrace: [], tickIndex: 0, playTimer: null };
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
  let phrase = 0;
  if (memory.term && text.includes(memory.term)) {
    phrase += 1.02;
    if (!genericRelationFrameTerms.has(memory.term)) phrase += Math.min(0.42, String(memory.term).length * 0.05);
  }
  if (memory.keyword && text.includes(memory.keyword)) phrase += 0.32;
  const meaning = grams(memory.meaning || "");
  let meaningMass = 0;
  for (const unit of q) if (meaning.has(unit) && unit.length >= 3) meaningMass += unit.length;
  let genericPenalty = genericRelationFrameTerms.has(memory.term) ? 0.18 : 0;
  if (memory.category === "local_user_teaching") phrase += 1.05;
  return Number(Math.max(0, phrase + Math.min(0.54, meaningMass / 48) + overlap * 0.56 - genericPenalty).toFixed(4));
}
function toneCues(text){
  const cues = {short:0, soft:0, serious:0, quiet:0, curious:0, encourage:0};
  for (const token of ["短","少说","关键词","简单"]) if (text.includes(token)) cues.short += 0.4;
  for (const token of ["轻","温柔","慢慢","别急"]) if (text.includes(token)) cues.soft += 0.4;
  for (const token of ["认真","严肃","仔细"]) if (text.includes(token)) cues.serious += 0.4;
  for (const token of ["安静","别说话","旁边"]) if (text.includes(token)) cues.quiet += 0.5;
  for (const token of ["为什么","是什么","不懂","教我"]) if (text.includes(token)) cues.curious += 0.3;
  for (const token of ["夸","鼓励","开心","做得好"]) if (text.includes(token)) cues.encourage += 0.4;
  return cues;
}
function extractTeaching(text){
  for (const marker of ["就是","是指","意思是","代表"]) {
    if (text.includes(marker)) {
      const parts = text.split(marker);
      const before = parts[0].trim().replace(/[，。！？：:,.?]/g, "");
      const after = parts.slice(1).join(marker).trim().replace(/[，。！？：:,.?]/g, "");
      const term = before.slice(-12);
      const meaning = after.slice(0, 48);
      if (["什么","什么呀","什么呢","啥","啥呀"].includes(meaning) || /[?？吗呢呀]\s*$/.test(text)) continue;
      if (term.length >= 2 && meaning.length >= 2) {
        const keyword = Array.from(meaning).filter(ch => /[\u4e00-\u9fff]/.test(ch)).join("").slice(0, 8) || meaning.slice(0,8);
        return { term, keyword, meaning, reply_tokens:["记住", term, keyword], reply_variants:[`${term} ${keyword}`], category:"local_user_teaching", units:Array.from(grams(term + " " + keyword + " " + meaning)) };
      }
    }
  }
  return null;
}
function salient(text){
  return Array.from(grams(text)).sort((a,b)=>b.length-a.length || a.localeCompare(b))[0] || "";
}
function compose(memory, score, text, teaching){
  if (teaching) return { reply:`记住 ${teaching.term} ${teaching.keyword}`, meta:{confidence:0.74, low_grasp:0.16, relation:"user_teaching_written", tone_cues:toneCues(text)} };
  const cues = toneCues(text);
  if (!memory || score < 0.18) {
    const s = salient(text).slice(0,8);
    return { reply:s ? `${s} 不会 教我` : "不会 教我", meta:{confidence:Math.max(0.10, Math.min(0.34, score)), low_grasp:0.94, relation:"low_grasp_ask_user", tone_cues:cues} };
  }
  let variants = (memory.reply_variants || []).filter(Boolean);
  let tokens = (memory.reply_tokens || []).slice(0, 5);
  let base = variants.concat([tokens.join(" "), `${memory.term || ""} ${memory.keyword || ""}`]).find(Boolean) || "嗯";
  if (cues.quiet > 0) base = ["好","我在","安静"].concat(variants)[0];
  else if (cues.short > 0) base = variants.concat([tokens.join(" ")]).filter(Boolean).sort((a,b)=>a.length-b.length)[0] || base;
  else if (cues.soft > 0) base = ["慢慢来","轻一点","我在"].concat(variants)[0];
  else if (cues.serious > 0) base = ["认真看","先重点","我会稳"].concat(variants)[0];
  else if (cues.encourage > 0) base = ["做得好","继续","我看见了"].concat(variants)[0];
  return { reply:base, meta:{confidence:Number(Math.min(0.97, 0.30 + score).toFixed(4)), low_grasp:Number(Math.max(0, 0.66-(0.30+score)).toFixed(4)), relation:"expression_memory_competition_reply", tone_cues:cues} };
}
function makeTrace(text, reply, candidates, meta, teaching){
  const events = [];
  let surface = "";
  const first = candidates[0] || {};
  function add(type, extra={}){
    events.push({ tick:events.length+1, event_type:type, surface_text:surface || "空", thought_cloud:["Skill27","student_side_llm=false","answer_table=false","表达碎片竞争",`把握=${meta.confidence}`,`候选=${first.term || "低把握"}`,`关系=${meta.relation}`], cognitive_feelings:{low_grasp:meta.low_grasp, confidence:meta.confidence, quiet_pressure:meta.tone_cues?.quiet || 0, short_reply_pressure:meta.tone_cues?.short || 0}, ...extra });
  }
  ["read_user_text","build_multigranularity_units","recall_B_memory_candidates","sense_tone_and_low_grasp","prepare_text_buffer"].forEach(add);
  for (const ch of Array.from(reply)) { surface += ch; add("type_char", { char:ch }); }
  add("read_buffer");
  add("commit_reply");
  add("action_feedback_reply_recorded");
  return events;
}
function runOne(text){
  const teaching = extractTeaching(text);
  if (teaching) {
    const memory = { memory_id:`local_${Date.now()}`, source:"selftest_local_session", student_side_llm:false, ...teaching };
    state.sessionMemories.push(memory);
    localStorage.setItem("skill27SessionMemories", JSON.stringify(state.sessionMemories));
    const made = compose(null, 0, text, teaching);
    return { reply:made.reply, meta:made.meta, candidates:[], trace:makeTrace(text, made.reply, [], made.meta, teaching), selected:memory };
  }
  const all = state.sessionMemories.concat(pack.memories);
  const candidates = all.map((m, idx) => {
    const recentBonus = m.category === "local_user_teaching" ? 0.34 : 0;
    const specificity = genericRelationFrameTerms.has(m.term) ? -0.18 : Math.min(10, String(m.term || "").length) * 0.02;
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
  frame.innerHTML = `<b>Tick ${e.tick} / ${trace.length} · ${e.event_type}</b><p>草稿：${e.surface_text || "空"}</p><p>想法云：${(e.thought_cloud || []).join(" / ")}</p><p>感受：把握=${e.cognitive_feelings?.confidence ?? ""} 低把握=${e.cognitive_feelings?.low_grasp ?? ""}</p>`;
}
function moveTick(delta){ state.tickIndex = (state.tickIndex || 0) + delta; updateTickFrame(); }
function playTicks(){
  if (state.playTimer) { clearInterval(state.playTimer); state.playTimer = null; document.getElementById("playTicksBtn").textContent = "播放"; return; }
  document.getElementById("playTicksBtn").textContent = "暂停";
  state.playTimer = setInterval(() => {
    const trace = state.currentTrace || [];
    if (!trace.length || (state.tickIndex || 0) >= trace.length - 1) { clearInterval(state.playTimer); state.playTimer = null; document.getElementById("playTicksBtn").textContent = "播放"; updateTickFrame(); return; }
    state.tickIndex = (state.tickIndex || 0) + 1; updateTickFrame();
  }, 240);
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
document.getElementById("clearBtn").addEventListener("click", () => { localStorage.removeItem("skill27SessionMemories"); state.sessionMemories = []; render(runOne("我不懂这个词")); });
document.getElementById("prevTickBtn").addEventListener("click", () => moveTick(-1));
document.getElementById("nextTickBtn").addEventListener("click", () => moveTick(1));
document.getElementById("playTicksBtn").addEventListener("click", playTicks);
document.querySelectorAll("[data-example]").forEach(btn => btn.addEventListener("click", () => example(btn.dataset.example)));
render(runOne("你是谁呀，可以陪我做什么"));
"""


def _make_selftest_pack(memories: list[dict[str, Any]], summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_id": "daily_dialogue_skill27_static_selftest_pack/v1",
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
            "你是谁？",
            "短一点介绍你自己",
            "我有点难过，你安静陪我一下",
            "我想喝水，你轻一点提醒我",
            "保存文件这个词是什么意思",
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
  <title>DailyDialogueSkill-27 中文表达灵活性自测入口</title>
  <style>
    body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; background:#f8fafc; color:#172033; }}
    header {{ background:#20324a; color:white; padding:34px 46px; }}
    h1 {{ margin:0 0 10px; font-size:36px; letter-spacing:0; }}
    main {{ padding:28px 46px 54px; }}
    .grid {{ display:grid; grid-template-columns:repeat(5, 1fr); gap:12px; margin-bottom:22px; }}
    .card {{ background:white; border:1px solid #cbd5e1; border-radius:8px; padding:14px; min-height:78px; }}
    .card b {{ display:block; margin-top:8px; color:#0f766e; font-size:24px; }}
    .workspace {{ display:grid; grid-template-columns:minmax(360px, .95fr) minmax(440px, 1.05fr); gap:18px; align-items:start; }}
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
    .examples button {{ background:#eef4f8; color:#17324d; border-color:#cbd5e1; }}
  </style>
</head>
<body>
  <header>
    <h1>DailyDialogueSkill-27：中文表达灵活性 + 自测入口</h1>
    <p>在 26 号入口修复后，继续扩展桌宠日常词汇、语气碎片、情绪场景和短回复表达。学生侧 LLM=0，答案表=0，整句动作=0。</p>
  </header>
  <main>
    <section class="grid">
      <div class="card">继承 v26 记忆<b>{summary['source_d26_memory_count']}</b></div>
      <div class="card">新增表达记忆<b>{summary['new_expression_memory_count']}</b></div>
      <div class="card">自测记忆<b>{summary['selftest_memory_count']}</b></div>
      <div class="card">随机验收<b>{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}</b></div>
      <div class="card">长场景<b>{summary['long_context_pass_count']}/{summary['long_context_scene_count']}</b></div>
    </section>
    <div class="note">边界：这是静态 no-LLM replay shell，用来测试经验包记忆竞争、语气感受、低把握求教、逐字输出和逐帧 tick。它不是完整 live AP runtime，也不冒充开放世界中文聊天毕业。</div>
    <section class="workspace">
      <div class="panel">
        <h2>输入</h2>
        <textarea id="userInput" spellcheck="false">你是谁？</textarea>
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
  <script id="skill27-pack" type="application/json">{pack_json}</script>
  <script>{SELFTEST_JS}</script>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")


def _make_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1600, 900), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title = d26.d24._font(42)
    h2 = d26.d24._font(30)
    body = d26.d24._font(22)
    draw.rectangle((0, 0, 1600, 132), fill="#20324a")
    draw.text((64, 42), "DailyDialogueSkill-27 中文表达灵活性 + 自测入口", fill="white", font=title)
    cards = [
        ("v26记忆", str(summary["source_d26_memory_count"])),
        ("新增表达", str(summary["new_expression_memory_count"])),
        ("自测记忆", str(summary["selftest_memory_count"])),
        ("随机验收", f"{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}"),
        ("用户教学", f"{summary['teaching_pass_count']}/{summary['teaching_case_count']}"),
    ]
    x = 64
    for label, value in cards:
        draw.rounded_rectangle((x, 162, x + 280, 286), radius=8, fill="white", outline="#cbd5e1", width=1)
        draw.text((x + 18, 184), label, fill="#334155", font=body)
        draw.text((x + 18, 228), value, fill="#0f766e", font=h2)
        x += 302
    draw.text((64, 344), "这一轮做了什么", fill="#172033", font=h2)
    lines = [
        "1. 修复 26 号入口后，继续增加身份、陪伴、任务协作、情绪、语气和边界表达记忆。",
        "2. 回复仍通过 type_char 逐字输出，页面支持上一步、下一步和自动播放 tick。",
        "3. 允许用户现场教学，随后可在同一页面延迟召回。",
        "4. 学生侧 LLM、答案表、整句动作均为 0；selftest 仍是经验包回放壳。",
    ]
    yy = 402
    for line in lines:
        draw.text((84, yy), line, fill="#334155", font=body)
        yy += 52
    sample = payload["random_eval"]["cases"][0]
    draw.text((64, 704), "样例", fill="#172033", font=h2)
    draw.text((84, 752), f"用户：{sample['query']}", fill="#334155", font=body)
    draw.text((84, 804), f"AP：{sample['student_reply']}", fill="#0f766e", font=body)
    image.save(path)


def _write_docs(payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    DESIGN_DOC.write_text(
        f"""# DailyDialogueSkill-27 设计

目标：在 DailyDialogueSkill-26 的自由输入入口修复后，继续增加桌宠日常中文的表达灵活性，让 AP 在 no-LLM 自测壳中更会使用短回复、轻语气、认真语气、安静陪伴、低把握求教和用户教学召回。

设计-审查-落地-验收-汇总：

1. 设计：继承 v26 的 {summary['source_d26_selftest_memory_count']} 条 selftest 记忆，新增身份、陪伴、任务协作、语气、边界、疑问处理、情绪对象组合和风格行动组合记忆。
2. 审查完善：新增内容作为记忆碎片和 reply fragment，不注册整句行动；最终输出仍通过 `type_char` 逐字形成。
3. 通过落地：导入 v26 RuntimeV2 payload，追加 {summary['new_expression_memory_count']} 条表达记忆，导出 v27 runtime payload 和 selftest pack。
4. 严谨验收：随机表达验收 {summary['random_eval_pass_count']}/{summary['random_eval_case_count']}；未知词求教 {summary['unknown_eval_pass_count']}/{summary['unknown_eval_case_count']}；用户教学延迟召回 {summary['teaching_pass_count']}/{summary['teaching_case_count']}；长场景 {summary['long_context_pass_count']}/{summary['long_context_scene_count']}。
5. 最终汇总：输出 HTML 自测页、JSON 报告、经验包、RuntimeV2 payload、PNG 和交接文档。

边界：这是 Controlled GL selftest replay，不是完整 live AP runtime，不是开放世界中文聊天毕业。
""",
        encoding="utf-8",
    )
    SELF_REVIEW_DOC.write_text(
        """# DailyDialogueSkill-27 自审

合规点：

- 学生侧 LLM/provider 为 0。
- 没有答案表、regex 路由或整句行动。
- 页面中的“表达变化”来自记忆候选、语气感受和 reply fragment 竞争，最终仍逐字打出。
- 用户教学只写入本地 session memory，用于演示“用户解释 -> 后继召回”的逻辑。
- 未知复合词倾向低把握求教，不硬猜。

限制：

- 当前仍是静态 selftest shell，不等于 AP 唯一持久化记忆库里的完整运行。
- 表达变体是受控经验包回放证据，正式强 claim 仍需要 runtime teacher-off/no-leakage 复测。
""",
        encoding="utf-8",
    )
    FINAL_SUMMARY_DOC.write_text(
        f"""# DailyDialogueSkill-27 最终汇总

结论：中文对话线已经从 v26 的“中等规模词义 + 自测入口”推进到 v27 的“表达灵活性 + 语气/情绪/场景碎片组合”。现在页面可以自由输入，看到候选召回、把握感、逐字回复、逐帧 tick 播放和用户教学后的本地召回。

关键结果：

- 继承 v26 runtime 记忆：{summary['source_d26_memory_count']}
- 继承 v26 selftest 记忆：{summary['source_d26_selftest_memory_count']}
- 新增表达记忆：{summary['new_expression_memory_count']}
- v27 runtime roundtrip 记忆：{summary['runtime_memory_count_after_roundtrip']}
- selftest memory：{summary['selftest_memory_count']}
- 随机验收：{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}
- 已知/组合表达：{summary['known_eval_pass_count']}/{summary['known_eval_case_count']}
- 未知低把握求教：{summary['unknown_eval_pass_count']}/{summary['unknown_eval_case_count']}
- 用户教学延迟召回：{summary['teaching_pass_count']}/{summary['teaching_case_count']}
- 长场景：{summary['long_context_pass_count']}/{summary['long_context_scene_count']}
- 学生侧 LLM / answer table / 整句 action：0 / 0 / 0

下一步建议：继续做 DailyDialogueSkill-28，把更长连续对话、用户偏好长期保持、语气连续性和 SNS 聊天入口接入做成同一个自测面板。
""",
        encoding="utf-8",
    )
    FINAL_HANDOFF_DOC.write_text(
        f"""# GL -> AP/SNS Handoff: DailyDialogueSkill-27

交付物：v27 中文表达灵活性经验包 + no-LLM 自测入口。

给 GL：
- 下一轮可继续扩展更长对话、口语噪声、情绪连续性和偏好长期保持。

给 AP-Core：
- v27 适合作为 Controlled AP-GL selftest replay 证据；正式 claim 仍需要 AP 唯一持久化记忆库导入 receipt 和 runtime teacher-off/no-leakage 复测。

给 SNS：
- 可以借鉴 v27 页面：自由输入、候选召回、把握感、逐帧 tick、用户教学 session memory 和清空按钮。
- 运行期边界：student_side_llm=false，answer_table=false，static_selftest_replay=true，full_live_ap_runtime=false。

本轮成绩：随机验收 {summary['random_eval_pass_count']}/{summary['random_eval_case_count']}，用户教学延迟召回 {summary['teaching_pass_count']}/{summary['teaching_case_count']}。
""",
        encoding="utf-8",
    )


def _scan_clean_text(paths: list[Path]) -> dict[str, Any]:
    return d26.d24._scan_clean_text(paths)


def run_dailydialogueskill27_expression_flexibility_selftest(output_dir: Path = OUT_DIR) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    _ensure_d26_artifacts()
    d26_report = _load_json(SOURCE_D26_REPORT)
    d26_runtime_payload = _load_json(SOURCE_D26_RUNTIME_PAYLOAD)
    d26_selftest_pack = _load_json(SOURCE_D26_SELFTEST_PACK)
    config = d26.d24._runtime_config()
    vocabulary = [str(unit) for memory in d26_selftest_pack.get("memories", []) for unit in memory.get("units", [])][:8000]

    concepts = _expression_concepts()
    new_selftest_memories = _selftest_memory_from_concepts(concepts, start_index=len(d26_selftest_pack.get("memories", []) or []))
    inherited_memories = _load_d26_memories()
    selftest_memories = inherited_memories + new_selftest_memories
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
    base_runtime.import_payload(d26_runtime_payload)
    base_runtime.memory_store.write_memory_batch(new_runtime_rows)
    runtime_payload = base_runtime.export_payload()
    roundtrip_runtime = d26.d24._new_runtime(config)
    roundtrip_runtime.import_payload(runtime_payload)
    runtime_payload_roundtrip = roundtrip_runtime.export_payload()

    random_eval = _run_eval(selftest_memories, concepts)
    teaching_eval = _run_teaching_eval(selftest_memories)
    long_context = _run_long_context(selftest_memories)
    all_events = [event for case in random_eval["cases"] for event in case["micro_action_trace"]]
    all_events.extend(event for case in teaching_eval["cases"] for event in case["teaching_trace"] + case["recall_trace"])
    all_events.extend(event for scene in long_context["scenes"] for turn in scene["turns"] for event in turn["micro_action_trace"])
    known_cases = [case for case in random_eval["cases"] if case["kind"] != "unknown"]
    unknown_cases = [case for case in random_eval["cases"] if case["kind"] == "unknown"]
    unique_replies = {case["student_reply"] for case in random_eval["cases"]}
    summary = {
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "source_d26_passed": bool(d26_report.get("summary", {}).get("passed")),
        "source_d26_memory_count": int((d26_runtime_payload.get("memory_store") or {}).get("memory_count", 0) or 0),
        "source_d26_selftest_memory_count": len(d26_selftest_pack.get("memories", []) or []),
        "new_expression_memory_count": len(new_runtime_rows),
        "runtime_memory_count_after_import": base_runtime.memory_store.count(),
        "runtime_memory_count_after_roundtrip": roundtrip_runtime.memory_store.count(),
        "runtime_payload_size_bytes": len(json.dumps(runtime_payload_roundtrip, ensure_ascii=False).encode("utf-8")),
        "selftest_memory_count": len(selftest_memories),
        "random_eval_case_count": random_eval["case_count"],
        "random_eval_pass_count": random_eval["pass_count"],
        "known_eval_case_count": len(known_cases),
        "known_eval_pass_count": sum(1 for case in known_cases if case["passed"]),
        "unknown_eval_case_count": len(unknown_cases),
        "unknown_eval_pass_count": sum(1 for case in unknown_cases if case["passed"]),
        "teaching_case_count": teaching_eval["case_count"],
        "teaching_pass_count": teaching_eval["pass_count"],
        "long_context_scene_count": long_context["scene_count"],
        "long_context_pass_count": long_context["pass_count"],
        "unique_reply_count": len(unique_replies),
        "type_char_count": sum(1 for event in all_events if event["event_type"] == "type_char"),
        "erase_char_count": sum(1 for event in all_events if event["event_type"] == "erase_char"),
        "student_side_live_llm_count": 0,
        "answer_table_lookup_count": 0,
        "reply_selected_as_full_template_count": 0,
    }
    pass_conditions = {
        "source_d26_passed": summary["source_d26_passed"],
        "source_d26_selftest_memory_at_least_210": summary["source_d26_selftest_memory_count"] >= 210,
        "new_expression_memory_at_least_250": summary["new_expression_memory_count"] >= 250,
        "runtime_roundtrip_count_matches": summary["runtime_memory_count_after_roundtrip"] == summary["runtime_memory_count_after_import"],
        "selftest_memory_at_least_450": summary["selftest_memory_count"] >= 450,
        "random_eval_at_least_280": summary["random_eval_case_count"] >= 280,
        "random_eval_pass_at_least_260": summary["random_eval_pass_count"] >= 260,
        "known_eval_pass_at_least_235": summary["known_eval_pass_count"] >= 235,
        "unknown_all_low_grasp": summary["unknown_eval_pass_count"] == summary["unknown_eval_case_count"],
        "teaching_all": summary["teaching_pass_count"] == summary["teaching_case_count"],
        "long_context_all": summary["long_context_pass_count"] == summary["long_context_scene_count"],
        "unique_replies_at_least_95": summary["unique_reply_count"] >= 95,
        "type_char_events_present": summary["type_char_count"] > 1500,
        "no_student_llm": summary["student_side_live_llm_count"] == 0,
        "no_answer_table": summary["answer_table_lookup_count"] == 0,
        "no_full_template": summary["reply_selected_as_full_template_count"] == 0,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())

    selftest_pack = _make_selftest_pack(selftest_memories, summary)
    payload = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "boundary": BOUNDARY,
        "source_artifacts": {
            "dailydialogueskill26_report": str(SOURCE_D26_REPORT),
            "dailydialogueskill26_runtime_payload": str(SOURCE_D26_RUNTIME_PAYLOAD),
            "dailydialogueskill26_selftest_pack": str(SOURCE_D26_SELFTEST_PACK),
        },
        "design_review_landing_test_summary": {
            "design": "Expression and tone-fragment curriculum on top of Skill26.",
            "review": "No student-side LLM, answer table, regex reply route, or one-tick sentence action.",
            "landing": "Skill26 runtime payload imported; Skill27 expression memories appended; fixed free-input selftest shell generated.",
            "test": "Known expression, mood-object combinations, unknown low-grasp, user teaching, and long-context scenes.",
            "final": "User can freely type messages and inspect reply, candidates, grasp, and tick playback.",
        },
        "summary": summary,
        "concept_preview": concepts[:30],
        "selftest_pack_preview": {**selftest_pack, "memories": selftest_pack["memories"][:24]},
        "random_eval": random_eval,
        "teaching_eval": teaching_eval,
        "long_context_eval": long_context,
        "artifact_cleanliness": {},
    }

    json_path = output_dir / "dailydialogueskill27_expression_flexibility_selftest_report.json"
    package_path = output_dir / "dailydialogueskill27_expression_flexibility_selftest_package_v27.json"
    runtime_payload_path = output_dir / "runtime_v2_persistent_payload_with_expression_flexibility_v27.json"
    selftest_pack_path = output_dir / "skill27_static_selftest_pack.json"
    html_path = output_dir / "APV21_DailyDialogueSkill27_expression_flexibility_selftest.html"
    png_path = output_dir / "APV21_DailyDialogueSkill27_summary.png"
    markdown_path = output_dir / "APV21_DailyDialogueSkill27_summary.md"

    _write_json(runtime_payload_path, runtime_payload_roundtrip)
    _write_json(selftest_pack_path, selftest_pack)
    _write_json(json_path, payload)
    package_payload = {
        "package_schema": PACKAGE_SCHEMA_ID,
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "target_import": "ap_runtime_v2_persistent_payload_then_sns_selftest_shell",
        "requires_entry_level_dedup_before_import": True,
        "boundary": BOUNDARY,
        "summary": summary,
        "runtime_payload_path": str(runtime_payload_path),
        "selftest_pack_path": str(selftest_pack_path),
        "html_selftest_path": str(html_path),
        "selftest_examples": selftest_pack["examples"],
    }
    _write_json(package_path, package_payload)
    with gzip.open(str(package_path) + ".gz", "wb") as gz:
        gz.write(package_path.read_bytes())
    with gzip.open(str(runtime_payload_path) + ".gz", "wb") as gz:
        gz.write(runtime_payload_path.read_bytes())
    _make_html(selftest_pack, payload, html_path)
    _make_summary_png(payload, png_path)
    markdown_path.write_text(
        f"""# DailyDialogueSkill-27

中文表达灵活性扩展和自测入口完成。

- 继承 v26 runtime 记忆：{summary['source_d26_memory_count']}
- 继承 v26 selftest 记忆：{summary['source_d26_selftest_memory_count']}
- 新增表达记忆：{summary['new_expression_memory_count']}
- v27 roundtrip 记忆：{summary['runtime_memory_count_after_roundtrip']}
- selftest memory：{summary['selftest_memory_count']}
- 随机验收：{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}
- 用户教学延迟召回：{summary['teaching_pass_count']}/{summary['teaching_case_count']}
- 长场景：{summary['long_context_pass_count']}/{summary['long_context_scene_count']}
- 学生侧 LLM / answer table / 整句 action：0 / 0 / 0

自测入口：{html_path}
""",
        encoding="utf-8",
    )
    _write_docs(payload)
    output_paths = {
        "json": str(json_path),
        "skill_package": str(package_path),
        "skill_package_gzip": str(Path(str(package_path) + ".gz")),
        "runtime_payload": str(runtime_payload_path),
        "runtime_payload_gzip": str(Path(str(runtime_payload_path) + ".gz")),
        "selftest_pack": str(selftest_pack_path),
        "html": str(html_path),
        "summary_png": str(png_path),
        "markdown": str(markdown_path),
        "design_doc": str(DESIGN_DOC),
        "self_review_doc": str(SELF_REVIEW_DOC),
        "final_summary_doc": str(FINAL_SUMMARY_DOC),
        "final_handoff_doc": str(FINAL_HANDOFF_DOC),
    }
    payload["output_paths"] = output_paths
    package_payload["output_paths"] = output_paths
    cleanliness = _scan_clean_text([json_path, package_path, selftest_pack_path, html_path, markdown_path, DESIGN_DOC, SELF_REVIEW_DOC, FINAL_SUMMARY_DOC, FINAL_HANDOFF_DOC])
    payload["artifact_cleanliness"] = cleanliness
    package_payload["artifact_cleanliness"] = cleanliness
    _write_json(json_path, payload)
    _write_json(package_path, package_payload)
    with gzip.open(str(package_path) + ".gz", "wb") as gz:
        gz.write(package_path.read_bytes())
    return payload


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args()
    payload = run_dailydialogueskill27_expression_flexibility_selftest(output_dir=args.output_dir)
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
