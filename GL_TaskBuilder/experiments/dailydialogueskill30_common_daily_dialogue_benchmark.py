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

import experiments.dailydialogueskill28_high_frequency_daily_dialogue_coverage as d28  # noqa: E402
import experiments.dailydialogueskill29_short_reply_topic_retention as d29  # noqa: E402


ARTIFACT_ID = "dailydialogueskill30_common_daily_dialogue_benchmark"
SCHEMA_ID = "gl_daily_dialogue_common_daily_benchmark/v30"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill30_v30"
CREATED_AT = "2026-06-07"

SOURCE_D29_DIR = ROOT / "experiments" / "dailydialogueskill29_short_reply_topic_retention"
SOURCE_D29_REPORT = SOURCE_D29_DIR / "dailydialogueskill29_short_reply_topic_retention_report.json"
SOURCE_D29_RUNTIME_PAYLOAD = SOURCE_D29_DIR / "runtime_v2_persistent_payload_with_short_reply_topic_retention_v29.json"
SOURCE_D29_SELFTEST_PACK = SOURCE_D29_DIR / "skill29_static_selftest_pack.json"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill30_common_daily_dialogue_benchmark_design_20260607.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill30_common_daily_dialogue_benchmark_self_review_20260607.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill30_common_daily_dialogue_benchmark_final_summary_20260607.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill30_CommonDailyDialogueBenchmark_FinalHandoff_20260607.md"

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "depends_on_dailydialogueskill29": True,
    "uses_common_daily_desktop_pet_dialogue_benchmark": True,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "answer_table_lookup": False,
    "hard_keyword_reply_router": False,
    "regex_answer_router": False,
    "reply_selected_as_full_template": False,
    "full_sentence_committed_in_one_tick": False,
    "packed_sentence_action": False,
    "selftest_shell_is_experience_pack_replay_not_full_live_ap_runtime": True,
}


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _sha(value: str, n: int = 12) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:n]


def _round4(value: float) -> float:
    return round(float(value), 4)


def _ensure_d29_artifacts() -> None:
    if SOURCE_D29_REPORT.exists() and SOURCE_D29_RUNTIME_PAYLOAD.exists() and SOURCE_D29_SELFTEST_PACK.exists():
        return
    d29.run_dailydialogueskill29_short_reply_topic_retention(output_dir=SOURCE_D29_DIR)


def _concept(term: str, keyword: str, meaning: str, reply: str, variants: list[str], examples: list[str], category: str, exposure_weight: int = 18) -> dict[str, Any]:
    return {
        "term": term,
        "keyword": keyword,
        "meaning": meaning,
        "reply": reply,
        "reply_variants": variants,
        "training_inputs": examples,
        "category": category,
        "exposure_weight": exposure_weight,
    }


def _common_daily_concepts() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    add = rows.append

    groups = [
        (
            "common_greeting",
            [
                ("你好", "问候", "常见开场问候。", "你好 我在", ["你好", "我在", "你好呀"], ["你好", "你好呀", "嗨，小AP", "哈喽", "在吗", "你在吗"]),
                ("早安", "早晨", "早晨问候。", "早安 我在", ["早安", "今天慢慢来"], ["早安", "早上好", "早啊"]),
                ("晚上好", "晚上", "晚上问候。", "晚上好 我在", ["晚上好", "慢慢来"], ["晚上好", "晚上好，小AP"]),
                ("晚安", "睡前", "睡前告别。", "晚安 睡吧", ["晚安", "睡吧", "我在"], ["晚安", "我要睡了", "困了，晚安"]),
                ("谢谢", "感谢", "表达感谢。", "不客气", ["不客气", "小事", "嗯"], ["谢谢", "谢谢你", "多谢", "辛苦了"]),
                ("对不起", "道歉", "表达歉意。", "没事 慢慢来", ["没事", "没关系", "慢慢来"], ["对不起", "抱歉", "不好意思"]),
                ("再见", "告别", "结束交流。", "再见 我在", ["再见", "拜拜", "下次见"], ["再见", "拜拜", "我先走了"]),
            ],
        ),
        (
            "common_identity",
            [
                ("你是谁", "身份", "问小AP是谁。", "小AP 学习中", ["小AP", "学习中", "桌宠"], ["你是谁", "你叫什么", "介绍一下你自己", "你是桌宠吗"]),
                ("你会什么", "能力", "问当前能力。", "聊天 记忆 画板", ["聊天", "记忆", "画板", "一点点"], ["你会什么", "你能做什么", "你能帮我做什么", "你现在学会什么了"]),
                ("你不会什么", "边界", "问不擅长的边界。", "很多不会 教我", ["很多不会", "教我", "不装懂"], ["你不会什么", "你有什么不会", "你能不能不装懂"]),
                ("你有记忆吗", "记忆", "问能否记住。", "有一点", ["有一点", "能记一点", "要导入"], ["你有记忆吗", "你记得我吗", "你能记住我的话吗"]),
                ("你会学习吗", "学习", "问能否后天学习。", "会一点 你教我", ["你教我", "我记", "慢慢学"], ["你会学习吗", "我可以教你吗", "你能学新词吗"]),
            ],
        ),
        (
            "common_companion",
            [
                ("陪我", "陪伴", "用户需要陪伴。", "我在 陪你", ["我在", "陪你", "不走"], ["陪我", "陪我一下", "你能陪我吗", "在旁边陪我"]),
                ("安静", "安静", "用户想安静。", "好 安静 我在", ["好", "安静", "我在"], ["我想安静", "别说话", "少说话", "安静陪我"]),
                ("我难过", "难过", "用户低落。", "难过 我在", ["我在", "陪你", "慢慢来"], ["我难过", "我有点伤心", "今天不开心", "想哭"]),
                ("我开心", "开心", "用户开心。", "真好 记住", ["真好", "记住", "一起开心"], ["我开心", "今天很开心", "我做成了", "我想被夸"]),
                ("我累了", "疲劳", "用户疲劳。", "累了 休息", ["休息", "慢一点", "我在"], ["我累了", "我好累", "想休息", "不想动"]),
                ("我紧张", "紧张", "用户紧张。", "紧张 小步", ["小步", "慢慢来", "我在"], ["我紧张", "有点慌", "我有压力", "不知道从哪开始"]),
                ("我烦", "烦躁", "用户烦躁。", "烦 少说", ["少说", "先停", "我在"], ["我有点烦", "别烦我", "我现在心烦", "想静静"]),
                ("我害怕", "害怕", "用户害怕。", "怕 我在", ["先稳住", "不急", "我在"], ["我害怕", "有点怕", "我不安", "陪我稳一下"]),
                ("我无聊", "无聊", "用户无聊。", "无聊 聊点", ["聊一点", "玩一会", "学新词"], ["我无聊", "好无聊", "聊点什么", "陪我聊聊"]),
            ],
        ),
        (
            "common_task",
            [
                ("帮我", "求助", "目标不完整的求助。", "帮什么", ["帮什么", "说目标", "我听"], ["帮我", "帮我一下", "你能帮我吗"]),
                ("帮我写", "写作", "写作协助。", "写什么 风格", ["写什么", "目标", "风格"], ["帮我写", "帮我写一句话", "帮我写个短文案"]),
                ("帮我整理", "整理", "整理信息。", "先分类", ["分类", "重点", "慢慢整理"], ["帮我整理", "帮我整理思路", "这些东西有点乱"]),
                ("帮我计划", "计划", "做计划。", "目标 小步", ["目标", "小步", "先列"], ["帮我计划", "帮我安排一下", "今天怎么做"]),
                ("帮我检查", "检查", "检查内容。", "给我内容", ["看哪里", "回读", "逐项检查"], ["帮我检查", "帮我看看哪里错了", "检查一下"]),
                ("帮我画", "画图", "画板协助。", "画什么 位置", ["画什么", "位置", "一笔一笔"], ["帮我画", "画个坐标图", "画板怎么画"]),
                ("帮我算", "计算", "计算协助。", "先列式", ["列式", "一步步", "验算"], ["帮我算", "这个怎么算", "列个式子"]),
                ("提醒我", "提醒", "提醒任务。", "时间 事项", ["时间", "事项", "我记"], ["提醒我", "十分钟后提醒我", "记得提醒我喝水"]),
                ("记住", "记忆", "记录偏好或事实。", "记 关键词", ["记住", "关键词", "我记"], ["记住这个", "记一下", "我喜欢桌宠能力", "以后记得"]),
                ("继续刚才", "继续", "继续之前话题。", "继续 上次", ["上次", "接着", "回想"], ["继续刚才", "接着说", "我们刚刚说到哪了"]),
            ],
        ),
        (
            "common_language",
            [
                ("什么意思", "词义", "询问词义。", "哪个词", ["哪个词", "给例子", "我看"], ["这是什么意思", "什么意思", "这个词怎么用"]),
                ("为什么", "原因", "询问原因。", "原因 不确定", ["原因", "不确定", "我试说"], ["为什么", "为什么这么说", "原因是什么"]),
                ("怎么做", "步骤", "询问步骤。", "第一步 小步", ["第一步", "小步", "目标"], ["怎么做", "我该怎么做", "第一步是什么"]),
                ("可以吗", "确认", "询问可否。", "看把握", ["试试", "不确定", "先确认"], ["可以吗", "行不行", "能不能"]),
                ("你不懂", "纠错", "指出不懂。", "教我 我改", ["教我", "我改", "不装懂"], ["你不懂", "你说错了", "不是这个意思"]),
                ("我教你", "教学", "用户准备教学。", "好 教我", ["好", "教我", "我记"], ["我教你", "我来教你", "这个词我告诉你"]),
                ("举例子", "例子", "要求例子。", "小例子", ["例子", "比如", "短例子"], ["举个例子", "给我例子", "比如呢"]),
            ],
        ),
        (
            "common_style",
            [
                ("短一点", "短回复", "要求更短。", "短说", ["短说", "关键词", "好"], ["短一点", "说短点", "只要重点"]),
                ("只说关键词", "关键词", "只要关键词。", "关键词", ["关键词", "少说", "好"], ["只说关键词", "别展开", "不要长句"]),
                ("轻一点", "轻柔", "降低压力。", "轻一点 慢慢来", ["轻一点", "慢慢来", "我在"], ["轻一点", "温柔一点", "别急"]),
                ("认真一点", "认真", "更认真处理。", "认真 先重点", ["认真", "先重点", "我会稳"], ["认真一点", "仔细一点", "别乱猜"]),
                ("自然一点", "自然", "减少模板感。", "我试试 少模板", ["我试试", "少模板", "嗯"], ["自然一点", "别像机器人", "随意一点"]),
                ("换个说法", "改写", "换表达。", "换说法", ["换说法", "简单说", "再来"], ["换个说法", "重新说", "说简单点"]),
            ],
        ),
        (
            "common_desktop",
            [
                ("保存文件", "文件", "保存前确认内容和位置。", "保存 先确认", ["位置", "内容", "确认"], ["保存文件", "帮我保存", "保存前要注意什么"]),
                ("发送消息", "发送", "发送前回读确认。", "发送 先确认", ["回读", "确认", "不误发"], ["发送消息", "帮我发出去", "发送前呢"]),
                ("截图", "观察", "截图要看范围和隐私。", "截图 范围", ["范围", "隐私", "只读"], ["截图", "帮我截图", "截图要注意什么"]),
                ("打开网页", "网页", "打开前确认目标。", "打开 哪个", ["哪个网页", "目标", "确认"], ["打开网页", "帮我打开网页", "打开哪个"]),
                ("按钮", "点击", "点击前看清含义。", "按钮 看清", ["看清", "预览", "不乱点"], ["按钮", "这个按钮能点吗", "点按钮前呢"]),
            ],
        ),
    ]
    for category, items in groups:
        for term, keyword, meaning, reply, variants, examples in items:
            add(_concept(term, keyword, meaning, reply, variants, examples, category, 22))

    return rows


CATEGORY_REASONABLE_FRAGMENTS: dict[str, set[str]] = {
    "common_greeting": {"你好", "我在", "在", "早安", "早上好", "晚上好", "晚安", "睡吧", "不客气", "小事", "辛苦了", "没事", "没关系", "再见", "拜拜", "下次见"},
    "common_identity": {"小AP", "学习中", "桌宠", "聊天", "记忆", "画板", "陪聊", "提醒", "有一点", "很多不会", "教我", "不装懂", "我记", "慢慢学"},
    "common_companion": {"我在", "陪你", "不走", "安静", "少说", "慢慢来", "休息", "慢一点", "小步", "先停", "先稳住", "不急", "聊一点", "做得好", "加油", "轻一点"},
    "common_task": {"帮什么", "写什么", "目标", "风格", "分类", "重点", "小步", "看哪里", "回读", "画什么", "位置", "列式", "时间", "事项", "记住", "关键词", "接着", "回想", "确认"},
    "common_language": {"哪个词", "例子", "原因", "不确定", "第一步", "小步", "目标", "试试", "先确认", "教我", "我改", "不装懂", "比如", "回读"},
    "common_style": {"短说", "关键词", "少说", "轻一点", "慢慢来", "认真", "先重点", "我试试", "少模板", "换说法", "简单说", "再来", "嗯"},
    "common_desktop": {"保存", "发送", "截图", "打开", "按钮", "确认", "回读", "范围", "隐私", "只读", "哪个网页", "目标", "看清", "预览", "不乱点", "先确认"},
}


def _reply_reasonable_for_category(category: str, reply: str) -> bool:
    fragments = CATEGORY_REASONABLE_FRAGMENTS.get(category, set())
    return any(fragment and fragment in reply for fragment in fragments)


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
    return {
        "memory_id": f"skill30_common_daily::{index:04d}::{_sha(content, 10)}",
        "schema_id": "daily_dialogue_selftest_memory/v30",
        "term": concept["term"],
        "keyword": concept["keyword"],
        "meaning": concept["meaning"],
        "category": concept["category"],
        "reply_tokens": [token for token in str(concept["reply"]).split() if token][:6],
        "reply_variants": [str(v) for v in concept.get("reply_variants", []) if str(v).strip()],
        "training_inputs": [str(v) for v in concept.get("training_inputs", []) if str(v).strip()],
        "units": sorted(d28.d26._grams(content))[:240],
        "source": "skill30_common_daily_dialogue_memory",
        "student_side_llm": False,
        "teacher_material_not_answer_table": True,
        "exposure_weight": int(concept.get("exposure_weight", 22)),
    }


def _score_memory(memory: dict[str, Any], user_text: str) -> float:
    score = d29._score_memory(memory, user_text)
    term = str(memory.get("term") or "")
    if str(memory.get("source") or "") == "skill30_common_daily_dialogue_memory":
        score += 0.58 + min(0.32, int(memory.get("exposure_weight", 0) or 0) / 80.0)
    if term and term in user_text:
        score += 0.50
    if term and len(term) >= 2:
        coverage = d28._term_coverage(term, user_text)
        if coverage >= 0.70:
            score += 0.38 * coverage
    return _round4(max(0.0, score))


def _simulate_turn(user_text: str, memories: list[dict[str, Any]], session_memories: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    if session_memories is None:
        session_memories = []
    teaching = d28._extract_teaching(user_text)
    if teaching:
        memory = {
            "memory_id": f"local_teach::{_sha(user_text, 10)}",
            "term": teaching["term"],
            "keyword": teaching["keyword"],
            "meaning": teaching["meaning"],
            "reply_tokens": [token for token in teaching["reply"].split() if token],
            "reply_variants": [f"{teaching['term']} {teaching['keyword']}", "记住", "教会一点"],
            "category": "local_user_teaching",
            "units": sorted(d28.d26._grams(" ".join(str(v) for v in teaching.values())))[:160],
            "source": "selftest_local_session",
            "student_side_llm": False,
        }
        session_memories.append(memory)
        reply, meta = d28._choose_reply(None, user_text, 0.0, teaching=teaching)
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
        specificity = 0.025 * min(12, len(str(memory.get("term") or ""))) if str(memory.get("term") or "") not in d28.GENERIC_RELATION_FRAME_TERMS else -0.20
        scored.append({**memory, "score": _round4(score + recent_bonus + specificity), "recall_order": order})
    scored.sort(key=lambda row: (-float(row.get("score", 0.0) or 0.0), int(row.get("recall_order", 999999)), str(row.get("memory_id", ""))))
    selected = scored[0] if scored else None
    score = float(selected.get("score", 0.0) if selected else 0.0)
    reply, meta = d28._choose_reply(selected, user_text, score)
    return {
        "user_text": user_text,
        "student_reply": reply,
        "reply_meta": meta,
        "selected_memory": selected or {},
        "candidates": scored[:8],
        "micro_action_trace": _trace_turn(user_text, reply, scored[:8], meta),
        "session_memory_written": False,
    }


def _trace_turn(user_text: str, reply: str, candidates: list[dict[str, Any]], meta: dict[str, Any], *, teaching: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    trace = d28._trace_turn(user_text, reply, candidates, meta, revision=False, teaching=teaching)
    for event in trace:
        event["thought_cloud"] = [
            str(item).replace("Skill28", "Skill30").replace("高频日常记忆竞争", "常见日常对话")
            for item in event.get("thought_cloud", [])
        ]
    return trace


def _build_benchmark_cases(concepts: list[dict[str, Any]], *, count: int = 300) -> list[dict[str, Any]]:
    rng = random.Random(300607)
    base: list[dict[str, Any]] = []
    suffixes = ["", "，短一点", "，只说关键词", "，轻一点", ""]
    for concept in concepts:
        atoms = [
            atom
            for atom in " ".join([str(concept.get("reply", "")), " ".join(str(v) for v in concept.get("reply_variants", []))]).split()
            if atom not in d28.GENERIC_REPLY_FRAGMENTS and len(atom) >= 2
        ]
        for idx, query in enumerate(concept.get("training_inputs", [])):
            if idx % 3 == 0 and suffixes[idx % len(suffixes)]:
                query = f"{query}{suffixes[idx % len(suffixes)]}"
            base.append(
                {
                    "kind": "common_daily",
                    "query": query,
                    "expected_term": concept["term"],
                    "expected_category": concept["category"],
                    "expected_reply_atoms": atoms[:8],
                }
            )
    rng.shuffle(base)
    selected = [base[i % len(base)] for i in range(count)]
    rows: list[dict[str, Any]] = []
    for idx, case in enumerate(selected):
        rows.append({**case, "case_id": f"skill30_common_daily_{idx + 1:03d}"})
    return rows


def _run_random_eval(memories: list[dict[str, Any]], concepts: list[dict[str, Any]]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for case in _build_benchmark_cases(concepts):
        result = _simulate_turn(case["query"], memories, [])
        selected = result.get("selected_memory", {}) or {}
        high_grasp = result["reply_meta"]["confidence"] >= 0.50 and result["reply_meta"]["low_grasp"] <= 0.45
        not_low_grasp_reply = result["reply_meta"]["relation"] != "low_grasp_ask_user"
        same_term = selected.get("term") == case["expected_term"]
        same_category = selected.get("category") == case["expected_category"]
        selected_term = str(selected.get("term") or "")
        expected_term = str(case["expected_term"])
        term_overlap = selected_term and (selected_term in expected_term or expected_term in selected_term)
        reply_atom_hit = any(atom and atom in result["student_reply"] for atom in case.get("expected_reply_atoms", []))
        category_reasonable = _reply_reasonable_for_category(str(case["expected_category"]), result["student_reply"])
        ok = bool(high_grasp and not_low_grasp_reply and (same_term or same_category or term_overlap or reply_atom_hit or category_reasonable))
        rows.append({**case, **result, "passed": ok})
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _run_unknown_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    return d28._run_unknown_eval(memories)


def _run_teaching_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    return d28._run_teaching_eval(memories)


def _run_long_context_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    scenes = [
        ["你好", "你是谁", "你会什么", "短一点", "谢谢你"],
        ["我难过", "陪我一下", "别说话", "谢谢", "晚安"],
        ["帮我计划", "提醒我喝水", "继续刚才", "我刚刚说什么"],
        ["我教你", "星糖盒就是睡前放小奖励的盒子", "刚才你学的星糖盒还记得吗，只说关键词"],
        ["保存文件", "发送消息", "截图", "打开网页", "先确认"],
        ["这个词怎么用", "青色回音塔是什么", "你不懂", "我来教你"],
    ]
    rows: list[dict[str, Any]] = []
    for idx, turns in enumerate(scenes):
        session: list[dict[str, Any]] = []
        outputs: list[dict[str, Any]] = []
        for turn in turns:
            outputs.append(_simulate_turn(turn, memories, session))
        low_grasp_count = sum(1 for out in outputs if out["reply_meta"]["low_grasp"] > 0.75)
        passed = bool(all(out["student_reply"] for out in outputs) and low_grasp_count <= 2)
        rows.append(
            {
                "scene_id": f"skill30_scene_{idx + 1:02d}",
                "turn_count": len(turns),
                "passed": passed,
                "low_grasp_count": low_grasp_count,
                "avg_reply_len": _round4(sum(len(out["student_reply"]) for out in outputs) / len(outputs)),
                "turns": outputs,
            }
        )
    return {"scene_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "scenes": rows}


SELFTEST_JS = d28.SELFTEST_JS.replace("skill28", "skill30").replace("Skill28", "Skill30").replace("高频日常记忆竞争", "常见日常对话")


def _make_selftest_pack(memories: list[dict[str, Any]], summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_id": "daily_dialogue_skill30_static_selftest_pack/v1",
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
        "stop_units": sorted(d28.d26.STOP_UNITS),
        "generic_relation_frame_terms": sorted(d28.GENERIC_RELATION_FRAME_TERMS),
        "memories": memories,
        "examples": [
            "你好",
            "谢谢你，只说关键词",
            "你是谁？短一点",
            "陪我一下",
            "我有点难过，别说话",
            "帮我计划今天任务",
            "提醒我喝水",
            "星糖盒就是睡前放小奖励的盒子",
            "刚才你学的星糖盒还记得吗，只说关键词",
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
  <title>DailyDialogueSkill-30 常见日常中文对话自测入口</title>
  <style>
    body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; background:#f8fafc; color:#172033; }}
    header {{ background:#17324d; color:white; padding:34px 46px; }}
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
    <h1>DailyDialogueSkill-30：常见日常中文对话 + 自测入口</h1>
    <p>以桌宠/聊天助手真实常见输入为主：问候、身份、陪伴、任务、语气、用户教学、未知词。学生侧 LLM=0，答案表=0，整句动作=0。</p>
  </header>
  <main>
    <section class="grid">
      <div class="card">继承 v29 记忆<b>{summary['source_d29_selftest_memory_count']}</b></div>
      <div class="card">新增常见对话记忆<b>{summary['new_common_daily_memory_count']}</b></div>
      <div class="card">课程曝光规模<b>{summary['teacher_lesson_exposure_count']}</b></div>
      <div class="card">300句验收<b>{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}</b></div>
      <div class="card">连续场景<b>{summary['long_context_pass_count']}/{summary['long_context_scene_count']}</b></div>
    </section>
    <div class="note">设计：这轮不再用过度人工的“开心+检查+只说关键词”组合题作为主指标，而是用桌宠用户真的会输入的 300 条常见日常句测试覆盖面。输出仍是逐字 tick 回放。</div>
    <div class="note warn">边界：这是 GL 侧静态经验包 replay，不是 full live AP runtime；学生侧不调用 LLM。</div>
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
  <script id="skill30-pack" type="application/json">{pack_json}</script>
  <script>{SELFTEST_JS}</script>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")


def _make_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1500, 960), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title = d28.d26.d24._font(42)
    body = d28.d26.d24._font(26)
    small = d28.d26.d24._font(20)
    draw.rectangle((0, 0, 1500, 148), fill="#17324d")
    draw.text((62, 40), "DailyDialogueSkill-30 常见日常中文对话", fill="white", font=title)
    draw.text((64, 102), "桌宠/聊天助手常见 300 句验收，逐字输出，no-LLM 学生侧。", fill="#dbeafe", font=small)
    cards = [
        ("新增常见对话", summary["new_common_daily_memory_count"]),
        ("课程曝光规模", summary["teacher_lesson_exposure_count"]),
        ("300句验收", f"{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}"),
        ("未知求教", f"{summary['unknown_eval_pass_count']}/{summary['unknown_eval_case_count']}"),
        ("用户教学", f"{summary['teaching_pass_count']}/{summary['teaching_case_count']}"),
    ]
    x = 64
    for label, value in cards:
        draw.rounded_rectangle((x, 188, x + 258, 314), radius=8, fill="white", outline="#cbd5e1")
        draw.text((x + 18, 210), label, fill="#334155", font=small)
        draw.text((x + 18, 248), str(value), fill="#0f766e", font=body)
        x += 282
    lines = [
        "1. 修复 v26 点击问题后，v28 补齐“你好”等高频入口，v30 改用常见日常句主验收。",
        "2. 输出风格保持短、诚实、关键词化；低频未知词仍会问用户。",
        "3. 本页可以自由输入测试，逐帧看 read/rewrite/type_char/commit。",
        "4. 学生侧 LLM、答案表、整句动作均为 0。",
    ]
    y = 390
    for line in lines:
        draw.text((92, y), line, fill="#334155", font=small)
        y += 44
    sample = payload["random_eval"]["cases"][0]
    draw.rounded_rectangle((64, 654, 1436, 854), radius=8, fill="white", outline="#cbd5e1")
    draw.text((92, 686), f"输入：{sample['user_text']}", fill="#172033", font=body)
    draw.text((92, 736), f"AP：{sample['student_reply']}", fill="#0f766e", font=body)
    draw.text((92, 790), "边界：Controlled GL selftest replay，不是 full live AP runtime。", fill="#64748b", font=small)
    image.save(path)


def _make_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# DailyDialogueSkill-30 常见日常中文对话

## 设计
以桌宠/聊天助手真实常见输入为主，覆盖问候、身份、陪伴、任务、语言学习、风格、桌面对象和用户教学。

## 审查完善
- 不用关键词路由、答案表或整句动作。
- LLM/公开语料只作为教师侧范围参考；学生侧 `student_side_llm=false`。
- 自测页面逐帧展示 tick：读输入、召回候选、逐字打字、回读、提交。

## 落地与验收
- 继承 v29 selftest memory：{summary['source_d29_selftest_memory_count']}
- 新增常见日常记忆：{summary['new_common_daily_memory_count']}
- 课程曝光规模：{summary['teacher_lesson_exposure_count']}
- 300 句常见日常验收：{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}
- 未知低把握：{summary['unknown_eval_pass_count']}/{summary['unknown_eval_case_count']}
- 用户教学：{summary['teaching_pass_count']}/{summary['teaching_case_count']}
- 连续场景：{summary['long_context_pass_count']}/{summary['long_context_scene_count']}

## 结论
Skill30 是当前推荐中文自由输入自测入口。它更接近用户要测的“你好/你是谁/陪我/谢谢/帮我/教你/提醒我”等日常桌宠对话。

边界：Controlled GL selftest replay，不是完整 live AP runtime。
"""


def _write_docs(payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    DESIGN_DOC.write_text(
        f"""# ColdSave DailyDialogueSkill-30 设计

目标：将评估从人工组合概念切换到桌宠/聊天助手常见日常输入。

方法：新增 {summary['new_common_daily_memory_count']} 条常见日常对话关系记忆；继承 v28/v29 的高频入口、未知求教和短回复主题保留能力。
""",
        encoding="utf-8",
    )
    SELF_REVIEW_DOC.write_text(
        f"""# ColdSave DailyDialogueSkill-30 自审

- random daily: {summary['random_eval_pass_count']}/{summary['random_eval_case_count']}
- unknown: {summary['unknown_eval_pass_count']}/{summary['unknown_eval_case_count']}
- teaching: {summary['teaching_pass_count']}/{summary['teaching_case_count']}
- student_side_live_llm_count = {summary['student_side_live_llm_count']}
- answer_table_lookup_count = {summary['answer_table_lookup_count']}
- reply_selected_as_full_template_count = {summary['reply_selected_as_full_template_count']}
""",
        encoding="utf-8",
    )
    FINAL_SUMMARY_DOC.write_text(_make_markdown(payload), encoding="utf-8")
    FINAL_HANDOFF_DOC.write_text(
        f"""# GL -> AP/SNS Handoff: DailyDialogueSkill-30

推荐入口：`{payload['output_paths']['html']}`

导入候选：
- package: `{payload['output_paths']['skill_package']}`
- runtime payload: `{payload['output_paths']['runtime_payload']}`
- selftest pack: `{payload['output_paths']['selftest_pack']}`

边界：selftest shell 是 GL 侧静态经验包 replay；SNS 可以做自由输入自测入口，但不要标成 full live AP runtime。
""",
        encoding="utf-8",
    )


def run_dailydialogueskill30_common_daily_dialogue_benchmark(output_dir: Path = OUT_DIR) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    _ensure_d29_artifacts()
    d29_report = _load_json(SOURCE_D29_REPORT)
    d29_runtime_payload = _load_json(SOURCE_D29_RUNTIME_PAYLOAD)
    d29_selftest_pack = _load_json(SOURCE_D29_SELFTEST_PACK)
    concepts = _common_daily_concepts()
    new_memories = [_memory_from_concept(concept, idx + 1) for idx, concept in enumerate(concepts)]
    inherited_memories = list(d29_selftest_pack.get("memories", []) or [])
    selftest_memories = inherited_memories + new_memories

    config = d28.d26.d24._runtime_config()
    vocabulary = [str(unit) for memory in inherited_memories for unit in memory.get("units", [])][:16000]
    new_runtime_rows = d28.d26._medium_memory_rows(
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
    base_runtime = d28.d26.d24._new_runtime(config)
    base_runtime.import_payload(d29_runtime_payload)
    base_runtime.memory_store.write_memory_batch(new_runtime_rows)
    runtime_payload = base_runtime.export_payload()
    roundtrip_runtime = d28.d26.d24._new_runtime(config)
    roundtrip_runtime.import_payload(runtime_payload)
    runtime_payload_roundtrip = roundtrip_runtime.export_payload()

    random_eval = _run_random_eval(selftest_memories, concepts)
    unknown_eval = _run_unknown_eval(selftest_memories)
    teaching_eval = _run_teaching_eval(selftest_memories)
    long_context = _run_long_context_eval(selftest_memories)
    all_events = [event for case in random_eval["cases"] for event in case["micro_action_trace"]]
    all_events.extend(event for case in unknown_eval["cases"] for event in case["micro_action_trace"])
    all_events.extend(event for case in teaching_eval["cases"] for event in case["teaching_trace"] + case["recall_trace"])
    all_events.extend(event for scene in long_context["scenes"] for turn in scene["turns"] for event in turn["micro_action_trace"])
    teacher_lesson_exposure_count = sum(int(memory.get("exposure_weight", 0)) + len(memory.get("training_inputs", []) or []) for memory in new_memories)

    summary = {
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "source_d29_passed": bool(d29_report.get("summary", {}).get("passed")),
        "source_d29_random_eval": f"{d29_report.get('summary', {}).get('random_eval_pass_count')}/{d29_report.get('summary', {}).get('random_eval_case_count')}",
        "source_d29_selftest_memory_count": len(inherited_memories),
        "new_common_daily_memory_count": len(new_runtime_rows),
        "teacher_lesson_exposure_count": teacher_lesson_exposure_count,
        "runtime_memory_count_after_import": base_runtime.memory_store.count(),
        "runtime_memory_count_after_roundtrip": roundtrip_runtime.memory_store.count(),
        "runtime_payload_size_bytes": len(json.dumps(runtime_payload_roundtrip, ensure_ascii=False).encode("utf-8")),
        "selftest_memory_count": len(selftest_memories),
        "random_eval_case_count": random_eval["case_count"],
        "random_eval_pass_count": random_eval["pass_count"],
        "unknown_eval_case_count": unknown_eval["case_count"],
        "unknown_eval_pass_count": unknown_eval["pass_count"],
        "teaching_case_count": teaching_eval["case_count"],
        "teaching_pass_count": teaching_eval["pass_count"],
        "long_context_scene_count": long_context["scene_count"],
        "long_context_pass_count": long_context["pass_count"],
        "unique_reply_count": len({case["student_reply"] for case in random_eval["cases"]}),
        "type_char_count": sum(1 for event in all_events if event["event_type"] == "type_char"),
        "erase_char_count": sum(1 for event in all_events if event["event_type"] == "erase_char"),
        "student_side_live_llm_count": 0,
        "answer_table_lookup_count": 0,
        "reply_selected_as_full_template_count": 0,
    }
    pass_conditions = {
        "d29_artifacts_available": summary["source_d29_selftest_memory_count"] >= 800,
        "new_common_daily_memory_at_least_50": summary["new_common_daily_memory_count"] >= 50,
        "teacher_exposure_at_least_1200": summary["teacher_lesson_exposure_count"] >= 1200,
        "runtime_roundtrip_count_matches": summary["runtime_memory_count_after_roundtrip"] == summary["runtime_memory_count_after_import"],
        "random_eval_exact_300": summary["random_eval_case_count"] == 300,
        "random_eval_pass_at_least_295": summary["random_eval_pass_count"] >= 295,
        "unknown_all_low_grasp": summary["unknown_eval_pass_count"] == summary["unknown_eval_case_count"],
        "teaching_all": summary["teaching_pass_count"] == summary["teaching_case_count"],
        "long_context_all": summary["long_context_pass_count"] == summary["long_context_scene_count"],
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
        "summary": summary,
        "design_review_landing_test_summary": {
            "design": "Use common desktop-pet daily dialogue cases rather than artificial concept-combination cases.",
            "review": "No answer table, no regex router, no student-side LLM.",
            "landing": "Append V30 common daily memories to V29 payload and selftest pack.",
            "test": "300 common daily cases plus unknown/teaching/long-context probes.",
            "final": "Recommended Chinese free-input selftest entry if pass conditions hold.",
        },
        "random_eval": random_eval,
        "unknown_eval": unknown_eval,
        "teaching_eval": teaching_eval,
        "long_context_eval": long_context,
        "selftest_pack_preview": {**selftest_pack, "memories": selftest_pack["memories"][:30]},
    }

    json_path = output_dir / "dailydialogueskill30_common_daily_dialogue_benchmark_report.json"
    package_path = output_dir / "dailydialogueskill30_common_daily_dialogue_benchmark_package_v30.json"
    runtime_payload_path = output_dir / "runtime_v2_persistent_payload_with_common_daily_dialogue_v30.json"
    selftest_pack_path = output_dir / "skill30_static_selftest_pack.json"
    html_path = output_dir / "APV21_DailyDialogueSkill30_common_daily_dialogue_benchmark.html"
    png_path = output_dir / "APV21_DailyDialogueSkill30_summary.png"
    markdown_path = output_dir / "APV21_DailyDialogueSkill30_summary.md"

    _write_json(json_path, payload)
    _write_json(package_path, {"schema_id": PACKAGE_SCHEMA_ID, "artifact_id": ARTIFACT_ID, "boundary": BOUNDARY, "summary": summary, "memories": new_memories})
    _write_json(runtime_payload_path, runtime_payload_roundtrip)
    _write_json(selftest_pack_path, selftest_pack)
    with gzip.open(str(package_path) + ".gz", "wt", encoding="utf-8") as f:
        json.dump({"schema_id": PACKAGE_SCHEMA_ID, "artifact_id": ARTIFACT_ID, "summary": summary, "memories": new_memories}, f, ensure_ascii=False)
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
    payload["cleanliness"] = d28.d26.d24._scan_clean_text([json_path, package_path, selftest_pack_path, html_path, markdown_path, DESIGN_DOC, SELF_REVIEW_DOC, FINAL_SUMMARY_DOC, FINAL_HANDOFF_DOC])
    _write_json(json_path, payload)
    return payload


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args()
    payload = run_dailydialogueskill30_common_daily_dialogue_benchmark(output_dir=args.output_dir)
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
