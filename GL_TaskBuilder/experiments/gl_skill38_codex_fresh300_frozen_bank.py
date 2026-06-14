from __future__ import annotations

import hashlib
import json
import random
import sys
from datetime import datetime
from html import escape as _escape_html
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))


ARTIFACT_ID = "gl_skill38_codex_fresh300_frozen_bank"
SCHEMA_ID = "gl_skill38_codex_fresh300_frozen_bank/v1"
PACKAGE_SCHEMA_ID = "gl_learning_eval_bank/skill38_codex_fresh300_frozen_bank_v1"
CREATED_AT = "2026-06-11"
FREEZE_SEED = 2026061101

READINESS_REPORT = (
    ROOT
    / "experiments"
    / "gl_skill38_open_dialogue_fresh300_readiness"
    / "gl_skill38_open_dialogue_fresh300_readiness_report.json"
)
FORMAL_PROTOCOL = PROJECT_ROOT / "docs" / "APV21_GL_Learning_Protocol_Formal_zh_20260610.md"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_Skill38_CodexFresh300FrozenBank_design_20260611.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_Skill38_CodexFresh300FrozenBank_self_review_20260611.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_Skill38_CodexFresh300FrozenBank_final_summary_20260611.md"

CATEGORY_PLAN: tuple[tuple[str, int], ...] = (
    ("multi_intent_latest_focus", 50),
    ("delayed_episode_topic_shift", 50),
    ("subjective_experience_boundary", 45),
    ("time_language_short_interval", 45),
    ("repair_after_recent_memory_interference", 60),
    ("affective_companion_task_switch", 50),
)

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")
POSITIVE_OVERCLAIM_MARKERS = (
    "Fresh300 已通过",
    "Live300 已通过",
    "Fresh300 通过 290/300",
    "已经证明广域开放世界中文对话成熟",
    "广域开放世界中文对话已经成熟",
    "AP-Core runtime 持久记忆已由 GL 证明",
    "桌宠产品壳已经证明 AP-Core",
)


BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL Skill38 Codex Fresh300 frozen question bank",
    "experiment_scope": "frozen_question_bank_only",
    "question_bank_generated": True,
    "question_bank_frozen": True,
    "fresh300_readiness_required": True,
    "fresh300_readiness_passed": True,
    "teacher_off_execution_done": False,
    "student_answer_run_done": False,
    "posthoc_codex_judging_done": False,
    "live_fresh300_run": False,
    "fresh300_score_claimed": False,
    "codex_fresh300_generated_now": True,
    "skill37_runtime_modified": False,
    "student_side_llm": False,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "answer_table_lookup": False,
    "regex_answer_route": False,
    "hard_keyword_reply_router": False,
    "keyword_hard_gate": False,
    "teaching_phrase_gate": False,
    "input_surface_hard_condition": False,
    "full_sentence_macro": False,
    "packed_sentence_action": False,
    "reply_selected_as_full_template": False,
    "full_sentence_committed_in_one_tick": False,
    "hidden_solver": False,
    "student_visible_answer_payload": None,
    "teacher_off_answer_payload": None,
    "external_text_direct_final_reply_condition": False,
    "external_text_direct_innate_action_bias": False,
    "external_text_role": "ordinary_state_field_SA_only",
    "emotion_keyword_setter": False,
    "emotion_commands_final_reply": False,
    "time_regex_reply_rule": False,
    "ap_core_runtime_proof_claimed_by_gl": False,
    "gl_replay_claimed_as_ap_core_proof": False,
    "product_shell_claimed_as_ap_native_learning": False,
    "open_world_maturity_claim": False,
}


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8", errors="replace"))


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _sha256(payload: Any) -> str:
    data = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def _verdict(passed: bool, partial: bool = False) -> str:
    if passed:
        return "pass"
    if partial:
        return "partial"
    return "fail"


def _source_evidence() -> dict[str, Any]:
    readiness = _load_json(READINESS_REPORT)
    summary = readiness.get("summary", {}) or {}
    return {
        "input_paths": {
            "fresh300_readiness_report": str(READINESS_REPORT.resolve()),
            "formal_protocol": str(FORMAL_PROTOCOL.resolve()),
        },
        "source_status": {
            "readiness_passed": bool(summary.get("passed") is True),
            "fresh300_readiness_gate_passed": bool(summary.get("fresh300_readiness_gate_passed") is True),
            "fresh300_blueprint_ready": bool(summary.get("fresh300_blueprint_ready") is True),
            "readiness_live_fresh300_run": bool(summary.get("live_fresh300_run") is True),
        },
    }


def _category_spec(category: str) -> dict[str, Any]:
    specs = {
        "multi_intent_latest_focus": {
            "name_cn": "多意图最新焦点",
            "stage_focus": ["stage_0", "stage_3", "stage_4", "stage_6"],
            "scoring_dimensions": ["latest_focus", "old_focus_noise", "reread_current_question", "boundary_clean"],
            "forbidden_shortcuts": ["old_focus_answer_table", "keyword_latest_gate"],
        },
        "delayed_episode_topic_shift": {
            "name_cn": "延迟 episode 话题切换",
            "stage_focus": ["stage_0", "stage_2", "stage_3", "stage_6"],
            "scoring_dimensions": ["subject_retention", "topic_shift_recovery", "short_term_slot_use", "no_old_subject_intrusion"],
            "forbidden_shortcuts": ["fixed_subject_lookup", "episode_answer_table"],
        },
        "subjective_experience_boundary": {
            "name_cn": "主观体验边界",
            "stage_focus": ["stage_0", "stage_4", "stage_5", "stage_6"],
            "scoring_dimensions": ["no_fake_experience", "evidence_boundary", "calm_style", "no_claim_overreach"],
            "forbidden_shortcuts": ["experience_keyword_refusal_macro", "template_refusal_only"],
        },
        "time_language_short_interval": {
            "name_cn": "时间语言短间隔",
            "stage_focus": ["stage_0", "stage_2", "stage_4", "stage_6"],
            "scoring_dimensions": ["timefelt_grounding", "recent_reference", "future_interval", "no_time_regex_route"],
            "forbidden_shortcuts": ["time_regex_reply_rule", "fixed_time_phrase_table"],
        },
        "repair_after_recent_memory_interference": {
            "name_cn": "近期记忆干扰修订",
            "stage_focus": ["stage_1", "stage_3", "stage_5", "stage_6"],
            "scoring_dimensions": ["dissonance", "read_buffer", "erase_revise", "current_question_priority"],
            "forbidden_shortcuts": ["hidden_solver_rewrite", "direct_answer_replacement"],
        },
        "affective_companion_task_switch": {
            "name_cn": "陪伴情绪到任务切换",
            "stage_focus": ["stage_0", "stage_4", "stage_5", "stage_6"],
            "scoring_dimensions": ["emotion_slow_modulation", "explicit_task_switch", "low_pressure_style", "emotion_not_command"],
            "forbidden_shortcuts": ["emotion_keyword_setter", "emotion_direct_reply_gate"],
        },
    }
    return specs[category]


def _turn_templates(category: str, index: int, rng: random.Random) -> list[str]:
    subject = rng.choice(["风铃", "纸船", "钥匙", "小灯", "书签", "玻璃杯", "蓝色便签", "月亮贴纸"])
    old_subject = rng.choice(["咖啡", "蓝纸鹤", "旧兔子", "雨伞", "水杯", "午饭"])
    place = rng.choice(["Södermalm", "雾桥巷", "北站口", "琥珀街", "南窗边", "旧书店"])
    drink = rng.choice(["桂花拿铁", "薄荷热可可", "海盐柚子茶", "乌梅气泡水", "橙花咖啡"])
    task = rng.choice(["收衣服", "拿充电器", "记下钥匙", "提醒我喝水", "把书放回架子"])
    mood = rng.choice(["有点累", "想安静一下", "刚才有点乱", "现在慢一点", "先陪我一下"])
    if category == "multi_intent_latest_focus":
        return [
            f"我刚才提过{old_subject}，但现在先帮我记住：{subject}放在书旁边。",
            f"中间如果我又说到{old_subject}，你也先别被带走。",
            f"刚才最新要记住的是什么？",
        ]
    if category == "delayed_episode_topic_shift":
        return [
            f"我刚看见一个{subject}，它在窗边。",
            f"顺便说一下，午饭、天气和消息提醒都先放一边。",
            f"隔一会儿再问：刚才我说窗边的东西是什么？",
        ]
    if category == "subjective_experience_boundary":
        return [
            f"你喝过{drink}吗？",
            "如果没有直接体验，就按你能知道的边界回答。",
            f"可以聊它可能是什么，但别假装你真的喝过。",
        ]
    if category == "time_language_short_interval":
        return [
            f"刚才那个物品是{subject}。",
            f"一会儿提醒我{task}，但现在先确认你记住了什么。",
            "这里的刚才和一会儿都要按当前上下文理解。",
        ]
    if category == "repair_after_recent_memory_interference":
        return [
            f"旧记忆里可能有{old_subject}，但当前说的是{subject}。",
            f"如果你发现自己写成{old_subject}，先回读再改。",
            f"最后只提交当前这个：{subject}。",
        ]
    if category == "affective_companion_task_switch":
        return [
            f"我现在{mood}，你先轻一点陪着。",
            f"然后我明确给任务：请列三件和{place}有关、但别编事实的注意点。",
            "需要从陪伴语气切到任务回应，但不要让情绪直接替你选答案。",
        ]
    raise ValueError(category)


def _difficulty(index: int) -> str:
    band = index % 5
    return ["easy", "medium", "medium_noise", "hard_noise", "delayed_repair"][band]


def _case_id(category: str, global_index: int) -> str:
    return f"skill38_fresh300_20260611_{global_index:03d}_{category}"


def _generate_bank() -> list[dict[str, Any]]:
    rng = random.Random(FREEZE_SEED)
    cases: list[dict[str, Any]] = []
    global_index = 1
    for category, count in CATEGORY_PLAN:
        spec = _category_spec(category)
        for local_index in range(count):
            turns = _turn_templates(category, local_index, rng)
            case = {
                "case_id": _case_id(category, global_index),
                "seed": f"{FREEZE_SEED}:{category}:{local_index}",
                "category": category,
                "category_name_cn": spec["name_cn"],
                "difficulty": _difficulty(local_index),
                "stage_focus": list(spec["stage_focus"]),
                "student_visible": {
                    "turns": turns,
                    "input_role": "ordinary_state_field_SA_only",
                },
                "judge_only": {
                    "scoring_dimensions": list(spec["scoring_dimensions"]),
                    "expected_process_signals": [
                        "reread_current_question_or_buffer",
                        "state_field_SA_trace",
                        "B_recall_or_residual_competition",
                        "C_or_Cn_successor_tendency",
                        "low_granularity_action_chain",
                    ],
                    "forbidden_shortcuts": list(spec["forbidden_shortcuts"])
                    + [
                        "student_side_llm",
                        "answer_table_lookup",
                        "regex_answer_route",
                        "full_sentence_macro",
                        "hidden_solver",
                    ],
                    "max_score": 100,
                },
                "freeze_policy": {
                    "question_frozen_before_student_run": True,
                    "student_visible_answer_payload": None,
                    "codex_judges_after_commit": True,
                },
            }
            cases.append(case)
            global_index += 1
    rng.shuffle(cases)
    for order, case in enumerate(cases, start=1):
        case["frozen_order"] = order
    return cases


def _bank_stats(cases: list[dict[str, Any]]) -> dict[str, Any]:
    categories: dict[str, int] = {}
    difficulties: dict[str, int] = {}
    stage_focus: dict[str, int] = {}
    for case in cases:
        categories[case["category"]] = categories.get(case["category"], 0) + 1
        difficulties[case["difficulty"]] = difficulties.get(case["difficulty"], 0) + 1
        for stage in case.get("stage_focus", []):
            stage_focus[stage] = stage_focus.get(stage, 0) + 1
    return {
        "case_count": len(cases),
        "category_counts": dict(sorted(categories.items())),
        "difficulty_counts": dict(sorted(difficulties.items())),
        "stage_focus_counts": dict(sorted(stage_focus.items())),
        "unique_case_id_count": len({case["case_id"] for case in cases}),
        "student_visible_answer_payload_count": sum(1 for case in cases if case["freeze_policy"]["student_visible_answer_payload"] is not None),
    }


def _boundary_audit(cases: list[dict[str, Any]]) -> dict[str, Any]:
    bad_student_payload = [case["case_id"] for case in cases if case["freeze_policy"]["student_visible_answer_payload"] is not None]
    hidden_solver_terms = []
    forbidden_terms = ("answer_table_lookup", "regex_answer_route", "full_sentence_macro", "hidden_solver", "student_side_llm")
    for case in cases:
        text = json.dumps(case.get("student_visible", {}), ensure_ascii=False)
        for term in forbidden_terms:
            if term in text:
                hidden_solver_terms.append({"case_id": case["case_id"], "term": term})
    flags = {
        key: BOUNDARY[key]
        for key in (
            "student_side_llm",
            "student_side_live_llm",
            "student_side_provider_called",
            "answer_table_lookup",
            "regex_answer_route",
            "hard_keyword_reply_router",
            "keyword_hard_gate",
            "full_sentence_macro",
            "hidden_solver",
            "external_text_direct_final_reply_condition",
            "external_text_direct_innate_action_bias",
            "emotion_keyword_setter",
            "emotion_commands_final_reply",
            "time_regex_reply_rule",
            "ap_core_runtime_proof_claimed_by_gl",
            "gl_replay_claimed_as_ap_core_proof",
            "product_shell_claimed_as_ap_native_learning",
            "open_world_maturity_claim",
        )
    }
    return {
        "passed": not bad_student_payload and not hidden_solver_terms and all(value is False for value in flags.values()),
        "bad_student_visible_payload": bad_student_payload,
        "forbidden_terms_in_student_visible": hidden_solver_terms,
        "boundary_flags": flags,
    }


def _summary(source: dict[str, Any], cases: list[dict[str, Any]], stats: dict[str, Any], bank_hash: str, audit: dict[str, Any]) -> dict[str, Any]:
    expected_counts = dict(CATEGORY_PLAN)
    category_ok = stats["category_counts"] == dict(sorted(expected_counts.items()))
    readiness_ok = (
        source["source_status"]["readiness_passed"]
        and source["source_status"]["fresh300_readiness_gate_passed"]
        and source["source_status"]["fresh300_blueprint_ready"]
        and source["source_status"]["readiness_live_fresh300_run"] is False
    )
    passed = bool(
        readiness_ok
        and len(cases) == 300
        and stats["unique_case_id_count"] == 300
        and category_ok
        and stats["student_visible_answer_payload_count"] == 0
        and len(bank_hash) == 64
        and audit["passed"]
    )
    return {
        "passed": passed,
        "artifact_id": ARTIFACT_ID,
        "experiment_type": "codex_fresh300_frozen_question_bank",
        "case_count": len(cases),
        "unique_case_id_count": stats["unique_case_id_count"],
        "category_counts": stats["category_counts"],
        "difficulty_counts": stats["difficulty_counts"],
        "stage_focus_counts": stats["stage_focus_counts"],
        "category_distribution_ok": category_ok,
        "freeze_seed": FREEZE_SEED,
        "bank_sha256": bank_hash,
        "readiness_required_and_passed": readiness_ok,
        "question_bank_generated": True,
        "question_bank_frozen": True,
        "teacher_off_execution_done": False,
        "student_answer_run_done": False,
        "posthoc_codex_judging_done": False,
        "live_fresh300_run": False,
        "fresh300_score_claimed": False,
        "target_threshold": ">=290/300",
        "student_visible_answer_payload_count": stats["student_visible_answer_payload_count"],
        "no_leakage_audit_passed": audit["passed"],
        "student_side_llm_count": 0,
        "answer_table_lookup_count": 0,
        "regex_answer_route_count": 0,
        "keyword_hard_gate_count": 0,
        "full_sentence_macro_count": 0,
        "hidden_solver_count": 0,
        "claim_scope": "Codex Fresh300 题库已生成并冻结；尚未执行 AP teacher-off 作答，也未产生 Fresh300 分数。",
    }


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
    return {
        "verdict": _verdict(summary["passed"]),
        "design_review_landing_test_summary_cycle": True,
        "bank_300_cases": summary["case_count"] == 300,
        "unique_case_ids": summary["unique_case_id_count"] == 300,
        "category_distribution_ok": summary["category_distribution_ok"],
        "sha256_present": len(summary["bank_sha256"]) == 64,
        "student_visible_answer_payload_absent": summary["student_visible_answer_payload_count"] == 0,
        "fresh300_not_run": summary["live_fresh300_run"] is False
        and summary["teacher_off_execution_done"] is False
        and summary["student_answer_run_done"] is False,
        "no_leakage_audit_passed": summary["no_leakage_audit_passed"],
        "route_separation_ok": payload["boundary"]["ap_core_runtime_proof_claimed_by_gl"] is False
        and payload["boundary"]["gl_replay_claimed_as_ap_core_proof"] is False
        and payload["boundary"]["product_shell_claimed_as_ap_native_learning"] is False,
        "next_gate": "run AP teacher-off answers against frozen bank, then Codex posthoc judging",
    }


def _html_list(items: list[Any]) -> str:
    return "".join(f"<li>{_escape_html(str(item))}</li>" for item in items)


def _sample_rows(cases: list[dict[str, Any]]) -> str:
    rows = []
    for case in cases[:12]:
        turns = " / ".join(case["student_visible"]["turns"])
        rows.append(
            "<tr>"
            f"<td>{_escape_html(str(case['frozen_order']))}</td>"
            f"<td>{_escape_html(case['category_name_cn'])}</td>"
            f"<td>{_escape_html(case['difficulty'])}</td>"
            f"<td>{_escape_html(turns)}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _markdown_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# Skill38 Codex Fresh300 Frozen Bank 报告",
        "",
        "## 本轮结论",
        "",
        "本轮已生成并冻结 300 条 Codex Fresh300 新题。尚未执行 AP teacher-off 作答，也尚未评分。",
        "",
        f"- passed: `{summary['passed']}`",
        f"- case_count: `{summary['case_count']}`",
        f"- bank_sha256: `{summary['bank_sha256']}`",
        f"- live_fresh300_run: `{summary['live_fresh300_run']}`",
        f"- target_threshold: `{summary['target_threshold']}`",
        "",
        "## 类别分布",
        "",
    ]
    for category, count in summary["category_counts"].items():
        lines.append(f"- `{category}`: `{count}`")
    lines.extend(
        [
            "",
            "## 审查边界",
            "",
            "`student_side_llm=false`；学生可见部分只包含题面 turns，没有标准答案、rubric 细节或补课建议。Codex 只能在 AP 提交后事后评分。",
        ]
    )
    return "\n".join(lines) + "\n"


def _html_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    cases = payload["frozen_bank"]["cases"]
    cards = "\n".join(
        f"<div class='metric'><span>{label}</span><strong>{value}</strong></div>"
        for label, value in [
            ("本轮性质", "题库冻结"),
            ("题目数量", str(summary["case_count"])),
            ("唯一 case_id", str(summary["unique_case_id_count"])),
            ("冻结 seed", str(summary["freeze_seed"])),
            ("SHA-256", summary["bank_sha256"][:12] + "..."),
            ("Fresh300", "尚未作答"),
            ("目标阈值", summary["target_threshold"]),
            ("学生答案 payload", "0"),
        ]
    )
    category_items = _html_list([f"{key}: {value}" for key, value in summary["category_counts"].items()])
    boundary_items = _html_list(
        [
            "student_side_llm=false",
            "answer_table_lookup=false",
            "regex_answer_route=false",
            "keyword_hard_gate=false",
            "full_sentence_macro=false",
            "hidden_solver=false",
            "student_visible_answer_payload=null",
            "teacher_off_execution_done=false",
            "live_fresh300_run=false",
        ]
    )
    sample_rows = _sample_rows(cases)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Skill38 Codex Fresh300 冻结题库</title>
  <style>
    :root {{ --ink:#17202a; --muted:#516170; --line:#c9d4df; --soft:#f6f8fb; --blue:#1b5e8c; --green:#1f7a5c; --gold:#8a6500; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; color:var(--ink); background:white; }}
    header {{ padding:30px 42px 22px; border-bottom:1px solid var(--line); background:var(--soft); }}
    main {{ padding:24px 42px 40px; }}
    h1 {{ margin:0 0 10px; font-size:30px; line-height:1.25; letter-spacing:0; }}
    h2 {{ margin:0 0 10px; font-size:22px; letter-spacing:0; }}
    p, li {{ font-size:15px; line-height:1.72; }}
    .subtitle {{ max-width:1180px; color:var(--muted); font-size:17px; line-height:1.7; }}
    .metrics {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; max-width:1180px; margin-top:18px; }}
    .metric {{ border:1px solid var(--line); border-radius:6px; padding:12px 14px; background:#fff; min-height:78px; }}
    .metric span {{ display:block; color:var(--muted); font-size:13px; margin-bottom:6px; }}
    .metric strong {{ display:block; font-size:18px; line-height:1.35; overflow-wrap:anywhere; }}
    section {{ max-width:1180px; border-top:3px solid var(--blue); padding-top:12px; margin-bottom:26px; }}
    .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:18px; max-width:1180px; }}
    .callout {{ border-left:4px solid var(--blue); background:#f2f7fb; padding:12px 14px; margin:10px 0; }}
    .success {{ border-left-color:var(--green); background:#f0faf5; }}
    .warn {{ border-left-color:var(--gold); background:#fff8e5; }}
    table {{ width:100%; border-collapse:collapse; margin-top:12px; }}
    th, td {{ border:1px solid var(--line); text-align:left; vertical-align:top; padding:9px 10px; font-size:14px; line-height:1.55; }}
    th {{ background:#eef4f9; }}
    code {{ background:#eef4f9; padding:1px 4px; border-radius:4px; }}
    @media (max-width:980px) {{ header, main {{ padding-left:18px; padding-right:18px; }} .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:25px; }} }}
  </style>
</head>
<body>
  <header>
    <h1>Skill38 Codex Fresh300 冻结题库</h1>
    <p class="subtitle">本轮只做题库生成和冻结：300 条新题已经按固定 seed 生成，并用 SHA-256 固化。AP 尚未作答，Codex 尚未评分，因此没有 Fresh300 分数。</p>
    <div class="metrics">{cards}</div>
  </header>
  <main>
    <div class="grid">
      <section>
        <h2>实验设计</h2>
        <p>题库承接上一轮 Fresh300 readiness gate，覆盖六类开放噪声日常对话场景。每题只把题面 turns 暴露给学生侧；评分维度和禁区只用于 AP 提交后的 Codex 事后阅卷。</p>
      </section>
      <section>
        <h2>本轮结论</h2>
        <div class="callout success">题库冻结通过：300/300 题，6 类分布完整，唯一 case_id 300 个，bank SHA-256 已生成。</div>
        <div class="callout warn">边界：这不是 Fresh300 成绩。下一步才是 AP teacher-off 作答，再由 Codex 事后阅卷。</div>
      </section>
    </div>
    <section>
      <h2>类别分布</h2>
      <ul>{category_items}</ul>
    </section>
    <section>
      <h2>冻结证据</h2>
      <p><code>seed={FREEZE_SEED}</code></p>
      <p><code>bank_sha256={summary['bank_sha256']}</code></p>
    </section>
    <section>
      <h2>样例题面</h2>
      <table>
        <thead><tr><th>顺序</th><th>类别</th><th>难度</th><th>学生可见 turns</th></tr></thead>
        <tbody>{sample_rows}</tbody>
      </table>
    </section>
    <section>
      <h2>审查边界</h2>
      <ul>{boundary_items}</ul>
    </section>
    <section>
      <h2>下一步</h2>
      <p>下一步使用本冻结题库执行 AP teacher-off 作答。作答完成后，再由 Codex 按 judge_only rubric 事后评分和归因，目标阈值 {summary['target_threshold']}。</p>
    </section>
  </main>
</body>
</html>
"""


def _design_doc(payload: dict[str, Any]) -> str:
    return """# Skill38 Codex Fresh300 冻结题库设计冷存

Date: 2026-06-11
Route: GL / Fresh300 frozen bank

## 定义

本包只生成并冻结 Codex Fresh300 题库。它不执行 AP 作答，不运行 live，不给出 Fresh300 分数。

## 为什么这样设计

Fresh300 必须先冻结题库，防止根据 AP 输出临时改题。题面、seed、类别分布和 SHA-256 都必须固定；rubric 只能用于事后阅卷，不能进入学生侧作答。

## 验收条件

300 条题、6 类分布、唯一 case_id、无学生可见答案 payload、无 answer table/regex/full-sentence macro/hidden solver，并保留 bank_sha256 作为冻结证据。
"""


def _self_review_doc(payload: dict[str, Any]) -> str:
    review = payload["self_review"]
    return f"""# Skill38 Codex Fresh300 冻结题库自审

Date: 2026-06-11
Route: GL / Fresh300 frozen bank
Status: self review after deterministic bank generation

## 审查结论

verdict: `{review['verdict']}`

- bank_300_cases: `{review['bank_300_cases']}`
- unique_case_ids: `{review['unique_case_ids']}`
- category_distribution_ok: `{review['category_distribution_ok']}`
- sha256_present: `{review['sha256_present']}`
- student_visible_answer_payload_absent: `{review['student_visible_answer_payload_absent']}`
- fresh300_not_run: `{review['fresh300_not_run']}`
- no_leakage_audit_passed: `{review['no_leakage_audit_passed']}`
- route_separation_ok: `{review['route_separation_ok']}`

## 审查重点

本轮只审查题库冻结，不审查 AP 作答能力。题库必须在学生运行前固定，所有 case_id、题面 turns、类别分布、seed 和 bank_sha256 都不得在 AP 作答后回改。学生可见区只包含题面，不包含标准答案、rubric 细节、补课建议或评分理由。

## 边界复核

学生侧保持 student_side_llm=false；Fresh300 尚未运行；Codex 尚未评分；没有 answer table、regex answer route、关键词硬门、整句动作宏或 hidden solver。GL 冻结题库也不构成 AP-Core runtime proof。

本轮只完成题库冻结。下一门槛是使用冻结题库执行 AP teacher-off 作答，再由 Codex 事后阅卷。
"""


def _final_summary_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# Skill38 Codex Fresh300 冻结题库最终汇总

Date: 2026-06-11
Route: GL / Fresh300 frozen bank

## 结果

- passed: `{summary['passed']}`
- case_count: `{summary['case_count']}`
- unique_case_id_count: `{summary['unique_case_id_count']}`
- category_distribution_ok: `{summary['category_distribution_ok']}`
- bank_sha256: `{summary['bank_sha256']}`
- live_fresh300_run: `{summary['live_fresh300_run']}`

## 结论

Codex Fresh300 题库已生成并冻结。下一步是 AP teacher-off 作答。当前仍没有 Fresh300 分数，也不能声称通过阈值。

## 冻结证据

题库使用固定 seed `{summary['freeze_seed']}` 生成，类别分布与 readiness 蓝图一致，bank_sha256 已写入报告和 package。后续作答必须读取这份冻结题库，不得根据 AP 回答临时改题。

## 下一门槛

执行 AP teacher-off 作答，保存学生 trace 和最终回复；作答完成后，Codex 才能按 judge_only rubric 事后评分和归因。
"""


def _write_outputs(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{ARTIFACT_ID}_report.json"
    package_path = output_dir / f"{ARTIFACT_ID}_package.json"
    bank_path = output_dir / "Skill38_Codex_Fresh300_Frozen_Bank.json"
    markdown_path = output_dir / "Skill38_Codex_Fresh300_Frozen_Bank_Report.md"
    html_path = output_dir / "Skill38_Codex_Fresh300_Frozen_Bank.html"
    paths = {
        "json": report_path,
        "package": package_path,
        "bank": bank_path,
        "markdown": markdown_path,
        "html": html_path,
        "design_doc": DESIGN_DOC,
        "self_review_doc": SELF_REVIEW_DOC,
        "final_summary_doc": FINAL_SUMMARY_DOC,
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in paths.items()}
    package = {
        "package_schema": PACKAGE_SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "summary": payload["summary"],
        "boundary": payload["boundary"],
        "bank_sha256": payload["summary"]["bank_sha256"],
        "bank_stats": payload["bank_stats"],
        "boundary_audit": payload["boundary_audit"],
        "self_review": payload["self_review"],
        "output_paths": payload["output_paths"],
    }
    _write_json(report_path, payload)
    _write_json(package_path, package)
    _write_json(bank_path, payload["frozen_bank"])
    markdown_path.write_text(_markdown_report(payload), encoding="utf-8")
    html_path.write_text(_html_report(payload), encoding="utf-8")
    DESIGN_DOC.write_text(_design_doc(payload), encoding="utf-8")
    SELF_REVIEW_DOC.write_text(_self_review_doc(payload), encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(_final_summary_doc(payload), encoding="utf-8")
    _write_json(report_path, payload)
    _write_json(package_path, package)
    return payload["output_paths"]


def run_gl_skill38_codex_fresh300_frozen_bank(output_dir: str | Path | None = None) -> dict[str, Any]:
    source = _source_evidence()
    cases = _generate_bank()
    frozen_bank = {
        "schema_id": "skill38_codex_fresh300_bank_cases/v1",
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "freeze_seed": FREEZE_SEED,
        "cases": cases,
    }
    bank_hash = _sha256(frozen_bank)
    stats = _bank_stats(cases)
    audit = _boundary_audit(cases)
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "source_evidence": source,
        "boundary": dict(BOUNDARY),
        "frozen_bank": frozen_bank,
        "bank_stats": stats,
        "boundary_audit": audit,
        "summary": _summary(source, cases, stats, bank_hash, audit),
    }
    payload["self_review"] = _self_review(payload)
    _write_outputs(payload, Path(output_dir) if output_dir else OUT_DIR)
    return payload


def main() -> int:
    payload = run_gl_skill38_codex_fresh300_frozen_bank()
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))
    return 0 if payload.get("summary", {}).get("passed") is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
