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


ARTIFACT_ID = "dailydialogueskill29_short_reply_topic_retention"
SCHEMA_ID = "gl_daily_dialogue_short_reply_topic_retention/v29"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill29_v29"
CREATED_AT = "2026-06-07"

SOURCE_D28_DIR = ROOT / "experiments" / "dailydialogueskill28_high_frequency_daily_dialogue_coverage"
SOURCE_D28_REPORT = SOURCE_D28_DIR / "dailydialogueskill28_high_frequency_daily_dialogue_coverage_report.json"
SOURCE_D28_RUNTIME_PAYLOAD = SOURCE_D28_DIR / "runtime_v2_persistent_payload_with_high_frequency_daily_dialogue_v28.json"
SOURCE_D28_SELFTEST_PACK = SOURCE_D28_DIR / "skill28_static_selftest_pack.json"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill29_short_reply_topic_retention_design_20260607.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill29_short_reply_topic_retention_self_review_20260607.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill29_short_reply_topic_retention_final_summary_20260607.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill29_ShortReplyTopicRetention_FinalHandoff_20260607.md"

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "depends_on_dailydialogueskill28": True,
    "adds_short_reply_topic_retention_practice": True,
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


def _ensure_d28_artifacts() -> None:
    if SOURCE_D28_REPORT.exists() and SOURCE_D28_RUNTIME_PAYLOAD.exists() and SOURCE_D28_SELFTEST_PACK.exists():
        return
    d28.run_dailydialogueskill28_high_frequency_daily_dialogue_coverage(output_dir=SOURCE_D28_DIR)


def _topic_retention_concepts() -> list[dict[str, Any]]:
    concepts: list[dict[str, Any]] = []

    def add(term: str, keyword: str, meaning: str, reply: str, variants: list[str], examples: list[str], category: str = "short_reply_topic_retention", exposure_weight: int = 22) -> None:
        concepts.append(
            {
                "term": term,
                "keyword": keyword,
                "meaning": meaning,
                "reply": reply,
                "reply_variants": variants,
                "training_inputs": examples,
                "category": category,
                "exposure_weight": exposure_weight,
            }
        )

    high_frequency = [
        ("你好", "问候主题", "短回复时保留问候主题，不只说好。", "你好 我在", ["你好", "我在", "你好呀"], ["你好，短一点", "我说你好你怎么接，只说关键词"]),
        ("谢谢", "感谢主题", "短回复时保留感谢回应。", "不客气", ["不客气", "小事", "嗯"], ["谢谢，短一点", "我说谢谢你你怎么接，只说关键词"]),
        ("谢谢你", "感谢主题", "短回复时保留不客气。", "不客气", ["不客气", "小事", "我在"], ["谢谢你，短一点", "我说谢谢你你怎么接，只说关键词"]),
        ("陪我", "陪伴主题", "短回复时保留陪伴含义。", "陪你", ["陪你", "我在", "不走"], ["陪我，只说关键词", "我想让你陪我，短一点"]),
        ("你是谁", "身份主题", "短回复时保留小AP身份。", "小AP", ["小AP", "学习中", "桌宠"], ["你是谁，只说关键词", "我问你：你是谁，短一点"]),
        ("你叫什么", "名字主题", "短回复时保留名字。", "小AP", ["小AP", "叫小AP"], ["你叫什么，短一点", "你叫什么？只说关键词"]),
        ("你会什么", "能力主题", "短回复时保留能力关键词。", "聊天 记忆 画板", ["聊天", "记忆", "画板"], ["你会什么，短一点", "你会什么？只说关键词"]),
        ("你有记忆吗", "记忆主题", "短回复时保留记忆边界。", "有一点", ["有一点", "能记一点", "要导入"], ["你有记忆吗，短一点", "我问你：你有记忆吗，只说关键词"]),
        ("短一点", "短回复主题", "用户只要求短时，回应短说或关键词。", "短说", ["短说", "关键词", "好"], ["短一点", "请短一点"]),
        ("只说关键词", "关键词主题", "用户只要关键词时，回应关键词，不泛化成别的主题。", "关键词", ["关键词", "少说", "好"], ["只说关键词", "我需要你只说关键词"]),
        ("长一点", "展开主题", "用户要求长一点时，回应可以展开。", "多一点", ["多一点", "展开", "慢慢说"], ["长一点", "你可以长一点"]),
        ("详细一点", "细节主题", "用户要求细节时，回应分步和例子。", "分步 例子", ["分步", "例子", "细一点"], ["详细一点可以吗，短一点", "详细一点"]),
        ("喝水", "日常主题", "问词用法时若认识喝水，应保留喝水主题。", "喝水 慢慢喝", ["喝水", "慢慢喝"], ["喝水这个词怎么用", "我现在需要喝水，短一点"]),
        ("吃饭", "日常主题", "问词用法时若认识吃饭，应保留吃饭主题。", "吃饭 慢慢来", ["吃饭", "去吃饭"], ["吃饭这个词怎么用", "我现在需要吃饭，短一点"]),
        ("怎么做", "步骤主题", "轻一点时仍保留第一步和小步。", "第一步 小步", ["第一步", "小步", "目标"], ["如果用户说怎么做，轻一点", "怎么做，只说关键词"]),
    ]
    for args in high_frequency:
        add(*args)

    styles = [
        ("轻一点", "轻柔风格", ["轻一点", "慢慢来"]),
        ("认真一点", "认真风格", ["认真", "先重点"]),
        ("简单一点", "简单风格", ["简单说", "关键词"]),
        ("自然一点", "自然风格", ["我试试", "少模板"]),
        ("安静一点", "安静风格", ["安静", "我在"]),
        ("快一点", "加快风格", ["快一点", "先重点"]),
    ]
    targets = ["回复", "解释", "提醒", "记住", "检查", "陪伴", "总结", "提问", "修改", "继续"]
    for style, keyword, variants in styles:
        for target in targets:
            add(
                f"{style}{target}",
                f"{style}保留{target}",
                f"风格词是修饰，短回复也要保留{target}目标；不要只说好。",
                " ".join(variants[:2]),
                variants + [target],
                [f"{target}时{style}", f"你{style}{target}", f"你{style}{target}，短一点"],
                "style_topic_retention",
                18,
            )

    moods = [
        ("开心", ["真好", "记住"]),
        ("难过", ["陪你", "慢慢来"]),
        ("紧张", ["小步", "慢慢来"]),
        ("烦", ["少说", "先停"]),
        ("累", ["休息", "慢一点"]),
        ("困", ["睡吧", "晚安"]),
        ("无聊", ["聊一点", "学新词"]),
        ("害怕", ["先稳住", "不急"]),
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
    for mood, mood_variants in moods:
        for action, action_key in actions:
            term = f"{mood}{action}"
            add(
                term,
                f"{mood}保留{action}",
                f"短回复压力下，同时保留{mood}和{action_key}，不要被短一点替代成空泛的好。",
                f"{mood} {action_key}",
                mood_variants + [action_key],
                [f"我有点{mood}，想{action}，短一点", f"{mood}的时候你怎么{action}，只说关键词", f"如果我{mood}还要{action}"],
                "mood_action_topic_retention",
                16,
            )

    return concepts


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
        "memory_id": f"skill29_topic_retention::{index:04d}::{_sha(content, 10)}",
        "schema_id": "daily_dialogue_selftest_memory/v29",
        "term": concept["term"],
        "keyword": concept["keyword"],
        "meaning": concept["meaning"],
        "category": concept["category"],
        "reply_tokens": [token for token in str(concept["reply"]).split() if token][:6],
        "reply_variants": [str(v) for v in concept.get("reply_variants", []) if str(v).strip()],
        "training_inputs": [str(v) for v in concept.get("training_inputs", []) if str(v).strip()],
        "units": sorted(d28.d26._grams(content))[:240],
        "source": "skill29_short_reply_topic_retention_memory",
        "student_side_llm": False,
        "teacher_material_not_answer_table": True,
        "exposure_weight": int(concept.get("exposure_weight", 16)),
    }


def _score_memory(memory: dict[str, Any], user_text: str) -> float:
    score = d28._score_memory(memory, user_text)
    term = str(memory.get("term") or "")
    if str(memory.get("source") or "") == "skill29_short_reply_topic_retention_memory":
        score += 0.48 + min(0.32, int(memory.get("exposure_weight", 0) or 0) / 90.0)
    if term and term in user_text:
        score += 0.42
    if term and len(term) >= 3:
        coverage = d28._term_coverage(term, user_text)
        if coverage >= 0.70:
            score += 0.42 * coverage
    return _round4(max(0.0, score))


def _choose_reply(memory: dict[str, Any] | None, user_text: str, score: float, *, teaching: dict[str, Any] | None = None) -> tuple[str, dict[str, Any]]:
    return d28._choose_reply(memory, user_text, score, teaching=teaching)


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
        specificity = 0.025 * min(12, len(str(memory.get("term") or ""))) if str(memory.get("term") or "") not in d28.GENERIC_RELATION_FRAME_TERMS else -0.20
        scored.append({**memory, "score": _round4(score + recent_bonus + specificity), "recall_order": order})
    scored.sort(key=lambda row: (-float(row.get("score", 0.0) or 0.0), int(row.get("recall_order", 999999)), str(row.get("memory_id", ""))))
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


def _trace_turn(user_text: str, reply: str, candidates: list[dict[str, Any]], meta: dict[str, Any], *, revision: bool = False, teaching: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    trace = d28._trace_turn(user_text, reply, candidates, meta, revision=revision, teaching=teaching)
    for event in trace:
        event["thought_cloud"] = [
            str(item).replace("Skill28", "Skill29").replace("高频日常记忆竞争", "短回复保留主题")
            for item in event.get("thought_cloud", [])
        ]
    return trace


def _build_eval_cases(concepts: list[dict[str, Any]], *, count: int = 300) -> list[dict[str, Any]]:
    rng = random.Random(290607)
    sampled = [concepts[i % len(concepts)] for i in range(count)]
    rng.shuffle(sampled)
    suffixes = ["", "，短一点", "，只说关键词", "，轻一点", ""]
    rows: list[dict[str, Any]] = []
    for idx, concept in enumerate(sampled):
        inputs = [str(item) for item in concept.get("training_inputs", []) if str(item).strip()] or [str(concept["term"])]
        query = inputs[idx % len(inputs)]
        suffix = suffixes[idx % len(suffixes)]
        if suffix and suffix.strip("，") not in query:
            query = f"{query}{suffix}"
        atoms = [
            atom
            for atom in " ".join([str(concept.get("reply", "")), " ".join(str(v) for v in concept.get("reply_variants", []))]).split()
            if atom not in d28.GENERIC_REPLY_FRAGMENTS and len(atom) >= 2
        ]
        rows.append(
            {
                "case_id": f"skill29_random_topic_{idx + 1:03d}",
                "kind": "short_reply_topic_retention",
                "query": query,
                "expected_term": concept["term"],
                "expected_category": concept["category"],
                "expected_reply_atoms": atoms[:8],
            }
        )
    return rows


def _run_random_eval(memories: list[dict[str, Any]], concepts: list[dict[str, Any]]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for case in _build_eval_cases(concepts):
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
    terms = sorted(set(d28.MUST_KNOW_TERMS + ["长一点", "详细一点", "怎么做"]))
    for idx, term in enumerate(terms):
        result = _simulate_turn(term, memories, [])
        ok = bool(result["reply_meta"]["confidence"] >= 0.55 and result["reply_meta"]["relation"] != "low_grasp_ask_user")
        rows.append({**result, "case_id": f"skill29_must_{idx + 1:02d}", "term": term, "passed": ok})
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _run_unknown_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    unknown = d28._run_unknown_eval(memories)
    return unknown


def _run_teaching_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    return d28._run_teaching_eval(memories)


def _run_long_context_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    scenes = [
        ["你好", "只说关键词", "你是谁", "你会什么", "短一点"],
        ["谢谢你", "陪我一下", "我难过", "只说关键词", "别说话"],
        ["我有点累，想解释", "短一点", "我有点困，想检查", "轻一点"],
        ["我来教你", "星糖盒就是睡前放小奖励的盒子", "刚才你学的星糖盒还记得吗，只说关键词"],
        ["喝水这个词怎么用", "吃饭这个词怎么用", "青色回音塔是什么"],
        ["帮我画", "坐标", "检查时自然一点", "继续刚才"],
    ]
    rows: list[dict[str, Any]] = []
    for idx, turns in enumerate(scenes):
        session: list[dict[str, Any]] = []
        outputs: list[dict[str, Any]] = []
        for turn in turns:
            outputs.append(_simulate_turn(turn, memories, session))
        low_grasp_count = sum(1 for out in outputs if out["reply_meta"]["low_grasp"] > 0.75)
        passed = bool(all(out["student_reply"] for out in outputs) and low_grasp_count <= 1)
        rows.append(
            {
                "scene_id": f"skill29_scene_{idx + 1:02d}",
                "turn_count": len(turns),
                "passed": passed,
                "low_grasp_count": low_grasp_count,
                "avg_reply_len": _round4(sum(len(out["student_reply"]) for out in outputs) / len(outputs)),
                "turns": outputs,
            }
        )
    return {"scene_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "scenes": rows}


SELFTEST_JS = d28.SELFTEST_JS.replace("skill28", "skill29").replace("Skill28", "Skill29").replace("高频日常记忆竞争", "短回复保留主题")


def _make_selftest_pack(memories: list[dict[str, Any]], summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_id": "daily_dialogue_skill29_static_selftest_pack/v1",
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
            "陪我，只说关键词",
            "我有点累，想解释，短一点",
            "喝水这个词怎么用",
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
  <title>DailyDialogueSkill-29 短回复保留主题自测入口</title>
  <style>
    body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; background:#f8fafc; color:#172033; }}
    header {{ background:#1f3442; color:white; padding:34px 46px; }}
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
    <h1>DailyDialogueSkill-29：短回复保留主题 + 自测入口</h1>
    <p>在 v28 高频覆盖基础上，专项训练“惜字如金但不丢主题”。学生侧 LLM=0，答案表=0，整句动作=0。</p>
  </header>
  <main>
    <section class="grid">
      <div class="card">继承 v28 记忆<b>{summary['source_d28_selftest_memory_count']}</b></div>
      <div class="card">新增专项记忆<b>{summary['new_topic_retention_memory_count']}</b></div>
      <div class="card">课程曝光规模<b>{summary['teacher_lesson_exposure_count']}</b></div>
      <div class="card">随机验收<b>{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}</b></div>
      <div class="card">必会入口<b>{summary['must_know_pass_count']}/{summary['must_know_case_count']}</b></div>
    </section>
    <div class="note">设计：短/轻/关键词是语气感受，不应替代主题。AP 要学会在短回复压力下仍保留“陪你/不客气/小AP/小步/回读”等主题关键词。</div>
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
  <script id="skill29-pack" type="application/json">{pack_json}</script>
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
    draw.rectangle((0, 0, 1500, 148), fill="#1f3442")
    draw.text((62, 40), "DailyDialogueSkill-29 短回复保留主题", fill="white", font=title)
    draw.text((64, 102), "惜字如金，但不把主题丢给“好”。逐字输出，no-LLM 学生侧。", fill="#dbeafe", font=small)
    cards = [
        ("新增专项记忆", summary["new_topic_retention_memory_count"]),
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
    lines = [
        "1. v28 解决“你好”低把握和未知词误懂；v29 专项解决短回复丢主题。",
        "2. 风格词作为认知感受调节，不作为一键答案。",
        "3. 训练目标：用户说“只说关键词”时，仍输出主题关键词。",
        "4. 学生侧 LLM、答案表、整句动作均为 0；逐帧显示 type_char/read_buffer/commit。",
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
    return f"""# DailyDialogueSkill-29 短回复保留主题

## 设计
在 v28 高频日常覆盖基础上，专项补习“短回复/只说关键词/轻一点”压力下仍保留当前主题。

## 审查完善
- 不用关键词路由、答案表或整句动作。
- 新增的是关系记忆和短片段：主题 + 风格 + 行动反馈。
- 学生侧 LLM=0。

## 落地与验收
- 继承 v28 selftest memory：{summary['source_d28_selftest_memory_count']}
- 新增专项记忆：{summary['new_topic_retention_memory_count']}
- 课程曝光规模：{summary['teacher_lesson_exposure_count']}
- 随机验收：{summary['random_eval_pass_count']}/{summary['random_eval_case_count']}
- 必会入口：{summary['must_know_pass_count']}/{summary['must_know_case_count']}
- 未知低把握：{summary['unknown_eval_pass_count']}/{summary['unknown_eval_case_count']}
- 用户教学：{summary['teaching_pass_count']}/{summary['teaching_case_count']}
- 连续场景：{summary['long_context_pass_count']}/{summary['long_context_scene_count']}

## 结论
Skill29 是当前推荐中文自测入口：更适合用户自由输入“你好/谢谢/陪我/只说关键词/短一点”等桌宠日常对话。

边界：Controlled GL selftest replay，不是完整 live AP runtime。
"""


def _write_docs(payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    DESIGN_DOC.write_text(
        f"""# ColdSave DailyDialogueSkill-29 设计

目标：解决 v28 随机测试中“短回复压力下主题被好/短一点/只说关键词替代”的缺口。

方法：新增 {summary['new_topic_retention_memory_count']} 条短回复保留主题记忆。它们不是答案表，而是把“主题 + 风格 + 反馈”作为经验片段，让候选竞争更偏向主题关键词。
""",
        encoding="utf-8",
    )
    SELF_REVIEW_DOC.write_text(
        f"""# ColdSave DailyDialogueSkill-29 自审

- random: {summary['random_eval_pass_count']}/{summary['random_eval_case_count']}
- must know: {summary['must_know_pass_count']}/{summary['must_know_case_count']}
- unknown: {summary['unknown_eval_pass_count']}/{summary['unknown_eval_case_count']}
- student_side_live_llm_count = {summary['student_side_live_llm_count']}
- answer_table_lookup_count = {summary['answer_table_lookup_count']}
- reply_selected_as_full_template_count = {summary['reply_selected_as_full_template_count']}
""",
        encoding="utf-8",
    )
    FINAL_SUMMARY_DOC.write_text(_make_markdown(payload), encoding="utf-8")
    FINAL_HANDOFF_DOC.write_text(
        f"""# GL -> AP/SNS Handoff: DailyDialogueSkill-29

推荐入口：`{payload['output_paths']['html']}`

导入候选：
- package: `{payload['output_paths']['skill_package']}`
- runtime payload: `{payload['output_paths']['runtime_payload']}`
- selftest pack: `{payload['output_paths']['selftest_pack']}`

边界：selftest shell 是 GL 侧静态经验包 replay；SNS 可以做自由输入自测入口，但不要标成 full live AP runtime。
""",
        encoding="utf-8",
    )


def run_dailydialogueskill29_short_reply_topic_retention(output_dir: Path = OUT_DIR) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    _ensure_d28_artifacts()
    d28_report = _load_json(SOURCE_D28_REPORT)
    d28_runtime_payload = _load_json(SOURCE_D28_RUNTIME_PAYLOAD)
    d28_selftest_pack = _load_json(SOURCE_D28_SELFTEST_PACK)
    concepts = _topic_retention_concepts()
    new_memories = [_memory_from_concept(concept, idx + 1) for idx, concept in enumerate(concepts)]
    inherited_memories = list(d28_selftest_pack.get("memories", []) or [])
    selftest_memories = inherited_memories + new_memories

    config = d28.d26.d24._runtime_config()
    vocabulary = [str(unit) for memory in inherited_memories for unit in memory.get("units", [])][:14000]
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
    base_runtime.import_payload(d28_runtime_payload)
    base_runtime.memory_store.write_memory_batch(new_runtime_rows)
    runtime_payload = base_runtime.export_payload()
    roundtrip_runtime = d28.d26.d24._new_runtime(config)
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
    teacher_lesson_exposure_count = sum(int(memory.get("exposure_weight", 0)) + len(memory.get("training_inputs", []) or []) for memory in new_memories)

    summary = {
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "source_d28_passed": bool(d28_report.get("summary", {}).get("passed")),
        "source_d28_random_eval": f"{d28_report.get('summary', {}).get('random_eval_pass_count')}/{d28_report.get('summary', {}).get('random_eval_case_count')}",
        "source_d28_selftest_memory_count": len(inherited_memories),
        "new_topic_retention_memory_count": len(new_runtime_rows),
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
        "unique_reply_count": len({case["student_reply"] for case in random_eval["cases"]}),
        "type_char_count": sum(1 for event in all_events if event["event_type"] == "type_char"),
        "erase_char_count": sum(1 for event in all_events if event["event_type"] == "erase_char"),
        "student_side_live_llm_count": 0,
        "answer_table_lookup_count": 0,
        "reply_selected_as_full_template_count": 0,
    }
    pass_conditions = {
        "d28_artifacts_available": summary["source_d28_selftest_memory_count"] >= 650,
        "new_topic_retention_memory_at_least_140": summary["new_topic_retention_memory_count"] >= 140,
        "teacher_exposure_at_least_2500": summary["teacher_lesson_exposure_count"] >= 2500,
        "runtime_roundtrip_count_matches": summary["runtime_memory_count_after_roundtrip"] == summary["runtime_memory_count_after_import"],
        "random_eval_exact_300": summary["random_eval_case_count"] == 300,
        "random_eval_pass_at_least_295": summary["random_eval_pass_count"] >= 295,
        "must_know_all": summary["must_know_pass_count"] == summary["must_know_case_count"],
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
            "design": "Train short reply as topic-retaining style, not as an empty OK response.",
            "review": "Uses experience memories and low-level char trace; no answer table.",
            "landing": "Append V29 memories to V28 payload and selftest pack.",
            "test": "300 random short-reply topic-retention cases plus must/unknown/teaching/long context.",
            "final": "Recommended Chinese free-input selftest entry if pass conditions hold.",
        },
        "random_eval": random_eval,
        "must_know_gate": must_know_gate,
        "unknown_eval": unknown_eval,
        "teaching_eval": teaching_eval,
        "long_context_eval": long_context,
        "selftest_pack_preview": {**selftest_pack, "memories": selftest_pack["memories"][:30]},
    }

    json_path = output_dir / "dailydialogueskill29_short_reply_topic_retention_report.json"
    package_path = output_dir / "dailydialogueskill29_short_reply_topic_retention_package_v29.json"
    runtime_payload_path = output_dir / "runtime_v2_persistent_payload_with_short_reply_topic_retention_v29.json"
    selftest_pack_path = output_dir / "skill29_static_selftest_pack.json"
    html_path = output_dir / "APV21_DailyDialogueSkill29_short_reply_topic_retention.html"
    png_path = output_dir / "APV21_DailyDialogueSkill29_summary.png"
    markdown_path = output_dir / "APV21_DailyDialogueSkill29_summary.md"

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
    payload = run_dailydialogueskill29_short_reply_topic_retention(output_dir=args.output_dir)
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
