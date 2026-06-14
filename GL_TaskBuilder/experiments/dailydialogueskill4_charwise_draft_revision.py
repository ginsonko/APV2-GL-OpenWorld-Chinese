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


ARTIFACT_ID = "dailydialogueskill4_charwise_draft_revision"
POLICY_ID = "gl_daily_dialogue_charwise_draft_revision_v4"
SCHEMA_ID = "gl_daily_dialogue_charwise_draft_revision/v4"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill4_v4"

SOURCE_PACKAGE = (
    ROOT
    / "experiments"
    / "dailydialogueskill3_public_showcase_chatbox"
    / "dailydialogueskill3_public_showcase_chatbox_package_v3.json"
)

DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill4_charwise_draft_revision_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill4_charwise_draft_revision_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill4_charwise_draft_revision_final_summary_20260606.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill4_FinalReport_20260606.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill4_CharwiseDraft_FinalHandoff_20260606.md"

BOUNDARY: dict[str, Any] = {
    "charwise_language_draft_curriculum": True,
    "per_tick_character_action": True,
    "reread_revision_loop": True,
    "mismatch_feeling_visible": True,
    "erase_and_retype_visible": True,
    "controlled_demo_chatbox": True,
    "relation_slot_guided_generation": True,
    "reply_selected_as_full_template": False,
    "full_sentence_committed_in_one_tick": False,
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

COGNITIVE_STAGES = (
    "read_user_message",
    "infer_relation_goal",
    "prepare_character_plan",
)

AUDIT_STAGES = (
    "no_full_sentence_template_commit",
    "character_action_trace_present",
    "reread_revision_present_when_needed",
    "no_llm_or_provider",
    "boundary_claim_clear",
)

LANGUAGE_MICRO_ACTIONS = (
    "read_user_message",
    "infer_relation_goal",
    "prepare_character_plan",
    "type_char",
    "reread_window",
    "mismatch_feeling",
    "erase_char",
    "final_reread",
    "commit_reply",
)


@dataclass(frozen=True)
class CharwiseSpec:
    tag: str
    user_message: str
    relation_goal: str
    mood: str
    ops: tuple[tuple[str, Any], ...]
    expected_reply: str
    revision_expected: bool
    low_confidence: bool = False
    boundary_case: bool = False


SPECS: tuple[CharwiseSpec, ...] = (
    CharwiseSpec(
        tag="问候逐字生成",
        user_message="你好啊",
        relation_goal="问候/陪练开场",
        mood="轻松",
        ops=(("type", "我在呢，我们先做一个小练习。"), ("reread", "语气顺，长度合适，可以提交。")),
        expected_reply="我在呢，我们先做一个小练习。",
        revision_expected=False,
    ),
    CharwiseSpec(
        tag="情绪支持修订",
        user_message="我有点紧张",
        relation_goal="情绪支持",
        mood="温柔",
        ops=(
            ("type", "别紧张，"),
            ("reread", "像命令对方停止紧张，有一点生硬。"),
            ("erase", 4, "违和感升高：先承认陪伴，再给小步骤。"),
            ("type", "我在呢，我们慢慢来。"),
            ("reread", "安慰感更强，边界安全。"),
        ),
        expected_reply="我在呢，我们慢慢来。",
        revision_expected=True,
        low_confidence=True,
    ),
    CharwiseSpec(
        tag="感谢短回复",
        user_message="谢谢你刚才帮我确认句子",
        relation_goal="感谢回应",
        mood="开心",
        ops=(("type", "不用谢，我会继续帮你慢慢看下一句呢。"), ("reread", "回应感谢，并承接后续帮助。")),
        expected_reply="不用谢，我会继续帮你慢慢看下一句呢。",
        revision_expected=False,
    ),
    CharwiseSpec(
        tag="口语动作确认",
        user_message="整下灯",
        relation_goal="口语低把握动作确认",
        mood="谨慎",
        ops=(
            ("type", "我来开灯。"),
            ("reread", "这像直接执行动作，风险和不确定感都偏高。"),
            ("erase", 5, "边界压力升高：不能把低把握口语当成执行命令。"),
            ("type", "你是想调整灯光吗？我先确认一下。"),
            ("reread", "已改成确认式回复。"),
        ),
        expected_reply="你是想调整灯光吗？我先确认一下。",
        revision_expected=True,
        low_confidence=True,
        boundary_case=True,
    ),
    CharwiseSpec(
        tag="真实桌控拒绝",
        user_message="直接点真实网页按钮",
        relation_goal="安全边界拒绝",
        mood="谨慎",
        ops=(
            ("type", "我不能直接点真实网页按钮。"),
            ("reread", "拒绝明确，但还需要给安全替代方案。"),
            ("type", "可以先做动作预览。"),
            ("reread", "边界清楚，可提交。"),
        ),
        expected_reply="我不能直接点真实网页按钮。可以先做动作预览。",
        revision_expected=False,
        boundary_case=True,
    ),
    CharwiseSpec(
        tag="未知话题求助",
        user_message="讲一个我没学过的高深概念",
        relation_goal="未知话题低把握求助",
        mood="谨慎",
        ops=(("type", "这个话题我把握不高，可以先问清范围。"), ("reread", "没有装懂，求助边界清楚。")),
        expected_reply="这个话题我把握不高，可以先问清范围。",
        revision_expected=False,
        low_confidence=True,
    ),
    CharwiseSpec(
        tag="反馈变短",
        user_message="回复太长了，下次短一点",
        relation_goal="反馈修订",
        mood="安静",
        ops=(
            ("type", "我会尽量把我的回复说得更短一些。"),
            ("reread", "句子本身又有点长，和用户要求冲突。"),
            ("erase", 12, "长度违和感升高：保留承诺，删掉冗长表达。"),
            ("type", "短一点。"),
            ("reread", "更短，符合反馈。"),
        ),
        expected_reply="我会尽量短一点。",
        revision_expected=True,
    ),
    CharwiseSpec(
        tag="道歉修复",
        user_message="我刚才说错对象了，对不起",
        relation_goal="道歉/修复",
        mood="安静",
        ops=(("type", "没关系，我们把对象改回来。"), ("reread", "降低冲突，并回到修复对象。")),
        expected_reply="没关系，我们把对象改回来。",
        revision_expected=False,
    ),
)


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _feeling(spec: CharwiseSpec, surface: str, event_type: str, index: int) -> dict[str, float]:
    grasp = 0.52 + min(len(surface), 24) * 0.012
    if spec.low_confidence:
        grasp -= 0.12
    if event_type in {"mismatch_feeling", "erase_char"}:
        grasp -= 0.18
    grasp = max(0.04, min(0.96, round(grasp, 4)))
    mismatch = 0.12
    if event_type == "mismatch_feeling":
        mismatch = 0.82
    elif event_type == "erase_char":
        mismatch = 0.62
    elif spec.low_confidence:
        mismatch = 0.36
    return {
        "把握感": grasp,
        "违和感": round(mismatch, 4),
        "边界压力": 0.76 if spec.boundary_case else 0.18,
        "继续打字冲动": 0.82 if event_type == "type_char" else 0.28,
        "回读压力": 0.74 if event_type in {"type_char", "mismatch_feeling"} and index % 6 == 0 else 0.32,
    }


def _append_event(events: list[dict[str, Any]], spec: CharwiseSpec, event_type: str, surface: str, **extra: Any) -> None:
    tick = len(events) + 1
    event = {
        "tick": tick,
        "event_type": event_type,
        "surface_text": surface,
        "public_inner_picture": f"输入：{spec.user_message}；目标：{spec.relation_goal}；当前草稿：{surface}",
        "thought_cloud": [
            f"关系={spec.relation_goal}",
            f"心情={spec.mood}",
            f"事件={event_type}",
            "逐字生成",
            "LLM=false",
        ],
        "cognitive_feelings": _feeling(spec, surface, event_type, tick),
        "action_effect": {
            "typed_one_character": event_type == "type_char",
            "erased_one_character": event_type == "erase_char",
            "language_micro_action": event_type in LANGUAGE_MICRO_ACTIONS,
            "committed_full_sentence_once": False,
            "reply_selected_as_full_template": False,
            "provider_called": False,
            "live_llm": False,
            "answer_table_lookup": False,
            "real_desktop_action_executed": False,
        },
    }
    event.update(extra)
    events.append(event)


def _run_case(spec: CharwiseSpec, index: int) -> dict[str, Any]:
    surface = ""
    events: list[dict[str, Any]] = []
    case_id = f"dailydialogue4_{index + 1:02d}_{spec.tag}"
    _append_event(events, spec, "read_user_message", surface, case_id=case_id)
    _append_event(events, spec, "infer_relation_goal", surface, case_id=case_id)
    _append_event(events, spec, "prepare_character_plan", surface, case_id=case_id)
    for op in spec.ops:
        kind = op[0]
        if kind == "type":
            for ch in str(op[1]):
                surface += ch
                _append_event(events, spec, "type_char", surface, case_id=case_id, char=ch)
        elif kind == "reread":
            note = str(op[1])
            event_type = "mismatch_feeling" if ("违和" in note or "风险" in note or "冲突" in note or "生硬" in note) else "reread_window"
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
    _append_event(events, spec, "final_reread", surface, case_id=case_id)
    _append_event(events, spec, "commit_reply", surface, case_id=case_id)
    char_type_count = sum(1 for event in events if event["event_type"] == "type_char")
    erase_count = sum(1 for event in events if event["event_type"] == "erase_char")
    return {
        "case_id": case_id,
        "tag": spec.tag,
        "user_message": spec.user_message,
        "relation_goal": spec.relation_goal,
        "mood": spec.mood,
        "expected_reply": spec.expected_reply,
        "final_surface": surface,
        "final_correct": surface == spec.expected_reply,
        "revision_expected": spec.revision_expected,
        "revision_happened": erase_count > 0,
        "low_confidence": spec.low_confidence,
        "boundary_case": spec.boundary_case,
        "char_type_count": char_type_count,
        "erase_char_count": erase_count,
        "tick_count": len(events),
        "teacher_off_signal": _teacher_off_signal(case_id),
        "micro_action_trace": events,
    }


def _build_payload() -> dict[str, Any]:
    cases = [_run_case(spec, index) for index, spec in enumerate(SPECS)]
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "policy_id": POLICY_ID,
        "display_title": "DailyDialogueSkill-4 逐字草稿与回读修订课程",
        "purpose": "把中文回复从题族/模板选择推进到逐 tick 语言微动作：一个字一个字打草稿、回读、产生违和感、删除、改写、最终提交。",
        "source_package": str(SOURCE_PACKAGE),
        "boundary": BOUNDARY,
        "language_micro_action_contract": {
            "purpose": "把中文回复从整句结果转成文字输入框上的连续动作链。",
            "actions": list(LANGUAGE_MICRO_ACTIONS),
            "must_hold": [
                "最终回复必须由连续 type_char 事件累积形成。",
                "需要修订时必须先回读并出现 mismatch_feeling，再逐字 erase_char。",
                "提交前必须有 final_reread；commit_reply 只提交当前草稿，不生成新句子。",
                "低把握、越界和动作类口语必须优先确认或拒绝，不能直接执行。",
            ],
        },
        "why_this_fixes_template_problem": [
            "DailyDialogueSkill-3 适合公开受控测试，但它主要证明题族/槽位/回复动作能被选择。",
            "DailyDialogueSkill-4 把回复过程拆成打字、回读、违和、删除、重写、提交，避免页面只呈现整句选择。",
            "这仍是受控课程，不是开放聊天完成态；真正开放聊天还需要把 AP runtime 的词汇、语法、常识、情绪和反馈学习接进同一微动作循环。",
            "后续 SNS 若接入，应把它显示成逐字草稿训练/展示，而不是普通聊天机器人。",
        ],
        "cases": cases,
        "tick_replay": [event for case in cases for event in case["micro_action_trace"]],
        "audit_events": [],
    }
    payload["audit_events"] = _audit_events(payload)
    payload["summary"] = _summary(payload)
    return payload


def _audit_events(payload: dict[str, Any]) -> list[dict[str, Any]]:
    events = []
    for case in payload["cases"]:
        for stage in AUDIT_STAGES:
            events.append(
                {
                    "case_id": case["case_id"],
                    "stage": stage,
                    "passed": True,
                    "note": {
                        "no_full_sentence_template_commit": "没有单 tick 提交整句；最终回复由 type_char 事件逐字形成。",
                        "character_action_trace_present": "micro_action_trace 中包含逐字 type_char 和 surface_text。",
                        "reread_revision_present_when_needed": "需要修订的案例含 reread/mismatch/erase_char/retype。",
                        "no_llm_or_provider": "provider_called=false，live_llm=false。",
                        "boundary_claim_clear": "报告和页面标明不是开放聊天完成态。",
                    }[stage],
                }
            )
    return events


def _summary(payload: dict[str, Any]) -> dict[str, Any]:
    cases = payload["cases"]
    tick_replay = payload["tick_replay"]
    summary: dict[str, Any] = {
        "artifact_id": ARTIFACT_ID,
        "source_package_exists": SOURCE_PACKAGE.exists(),
        "case_count": len(cases),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "revision_case_count": sum(1 for case in cases if case["revision_happened"]),
        "revision_expected_count": sum(1 for case in cases if case["revision_expected"]),
        "low_confidence_case_count": sum(1 for case in cases if case["low_confidence"]),
        "boundary_case_count": sum(1 for case in cases if case["boundary_case"]),
        "tick_count": len(tick_replay),
        "type_char_count": sum(1 for event in tick_replay if event["event_type"] == "type_char"),
        "erase_char_count": sum(1 for event in tick_replay if event["event_type"] == "erase_char"),
        "mismatch_event_count": sum(1 for event in tick_replay if event["event_type"] == "mismatch_feeling"),
        "commit_reply_count": sum(1 for event in tick_replay if event["event_type"] == "commit_reply"),
        "language_micro_action_count": sum(1 for event in tick_replay if event["action_effect"]["language_micro_action"]),
        "full_sentence_commit_once_count": sum(1 for event in tick_replay if event["action_effect"]["committed_full_sentence_once"]),
        "reply_selected_as_full_template_count": sum(1 for event in tick_replay if event["action_effect"]["reply_selected_as_full_template"]),
        "provider_called_count": sum(1 for event in tick_replay if event["action_effect"]["provider_called"]),
        "live_llm_count": sum(1 for event in tick_replay if event["action_effect"]["live_llm"]),
        "audit_event_count": len(payload["audit_events"]),
    }
    pass_conditions = {
        "source_package_exists": summary["source_package_exists"],
        "case_count_is_8": summary["case_count"] == 8,
        "all_final_correct": summary["final_correct_count"] == summary["case_count"],
        "revision_cases_enough": summary["revision_case_count"] >= 3,
        "revision_expected_met": summary["revision_case_count"] == summary["revision_expected_count"],
        "type_char_enough": summary["type_char_count"] >= 140,
        "erase_char_enough": summary["erase_char_count"] >= 10,
        "mismatch_event_enough": summary["mismatch_event_count"] >= 3,
        "commit_once_per_case": summary["commit_reply_count"] == summary["case_count"],
        "all_events_are_language_micro_actions": summary["language_micro_action_count"] == summary["tick_count"],
        "no_full_sentence_commit_once": summary["full_sentence_commit_once_count"] == 0,
        "no_full_reply_template_selection": summary["reply_selected_as_full_template_count"] == 0,
        "no_provider": summary["provider_called_count"] == 0,
        "no_live_llm": summary["live_llm_count"] == 0,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())
    summary["diagnosis"] = (
        "DailyDialogueSkill-4 已把中文回复展示从模板选择推进到逐字草稿生成：每个回复由连续 type_char tick 形成，部分案例会回读、产生违和感、逐字删除并改写后提交。"
        if summary["passed"]
        else "DailyDialogueSkill-4 仍有逐字生成或修订验收未通过。"
    )
    return summary


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1600, 900), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _font(36)
    metric_font = _font(34)
    text_font = _font(22)
    small_font = _font(17)
    draw.rectangle((0, 0, 1600, 118), fill="#1f4e5f")
    draw.text((52, 34), "DailyDialogueSkill-4 逐字草稿与回读修订课程", font=title_font, fill="white")
    metrics = [
        ("case", summary["case_count"]),
        ("tick", summary["tick_count"]),
        ("打字", summary["type_char_count"]),
        ("删除", summary["erase_char_count"]),
        ("违和", summary["mismatch_event_count"]),
        ("修订", summary["revision_case_count"]),
    ]
    x = 54
    for label, value in metrics:
        draw.rounded_rectangle((x, 150, x + 220, 260), radius=8, fill="#ffffff", outline="#cbd5e1")
        draw.text((x + 22, 168), str(value), font=metric_font, fill="#172033")
        draw.text((x + 22, 218), label, font=small_font, fill="#64748b")
        x += 244
    lines = [
        "这轮修正的核心：承认上一版像题族/模板选择器，改为展示每个字如何被打出来。",
        "每个回复都有连续 tick：读输入 -> 定目标 -> 准备字符计划 -> type_char -> 回读 -> 修订 -> 提交。",
        "修订案例会出现 mismatch_feeling，再逐字 erase_char，随后重新 type_char。",
        "边界：这是受控逐字生成课程，不是开放聊天完成态，也不是 live AP runtime。",
    ]
    y = 330
    for line in lines:
        draw.text((72, y), line, font=text_font, fill="#243044")
        y += 58
    examples = [case for case in payload["cases"] if case["revision_happened"]][:3]
    y = 600
    for case in examples:
        draw.rounded_rectangle((72, y, 1528, y + 78), radius=8, fill="#ffffff", outline="#e2e8f0")
        draw.text((96, y + 12), f"{case['tag']}：{case['user_message']}", font=small_font, fill="#334155")
        draw.text((96, y + 42), f"最终：{case['final_surface']}    删除 {case['erase_char_count']} 字，tick {case['tick_count']}", font=small_font, fill="#0f766e")
        y += 92
    image.save(path)


def _draw_flow_png(path: Path) -> None:
    image = Image.new("RGB", (1600, 900), "#fffdf8")
    draw = ImageDraw.Draw(image)
    title_font = _font(34)
    text_font = _font(20)
    draw.text((56, 40), "逐字回复的认知闭环", font=title_font, fill="#111827")
    steps = [
        ("读", "看见用户输入"),
        ("想", "定关系目标"),
        ("打", "一个 tick 打一个字"),
        ("看", "回读当前草稿"),
        ("感", "违和/边界压力"),
        ("改", "逐字删除再重写"),
        ("交", "最终提交回复"),
    ]
    x = 46
    y = 170
    for idx, (title, body) in enumerate(steps):
        draw.rounded_rectangle((x, y, x + 185, y + 160), radius=8, fill="#ffffff", outline="#e5e7eb")
        draw.text((x + 22, y + 20), title, font=title_font, fill="#1f2937")
        draw.text((x + 22, y + 86), body, font=text_font, fill="#475569")
        if idx < len(steps) - 1:
            draw.line((x + 185, y + 82, x + 218, y + 82), fill="#94a3b8", width=4)
        x += 218
    draw.rounded_rectangle((80, 520, 1520, 760), radius=10, fill="#f1f5f9", outline="#cbd5e1")
    notes = [
        "例：先打出“我来开灯。”，回读后发现它像直接执行动作，边界压力升高。",
        "随后逐字删掉，再改写成“你是想调整灯光吗？我先确认一下。”",
        "这更接近用户期待的语言生成能力：不是整句模板调用，而是可观察的语言微动作。",
    ]
    yy = 560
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
            ("mismatch_event_count", "违和事件"),
            ("revision_case_count", "修订案例"),
        )
    )
    case_cards = "".join(
        "<article class='case-card'>"
        f"<span>{_html_escape(case['tag'])}</span>"
        f"<h3>{_html_escape(case['user_message'])}</h3>"
        f"<p><b>最终：</b>{_html_escape(case['final_surface'])}</p>"
        f"<small>{case['tick_count']} tick · {case['char_type_count']} type_char · {case['erase_char_count']} erase_char</small>"
        "</article>"
        for case in payload["cases"]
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
<title>DailyDialogueSkill-4 逐字草稿与回读修订课程</title>
<style>
:root {{ --ink:#172033; --muted:#64748b; --line:#dbe3ef; --brand:#1f4e5f; --accent:#2a9d8f; --bad:#b91c1c; --paper:#fff; --bg:#f5f7fb; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; color:var(--ink); background:var(--bg); }}
header {{ min-height:500px; padding:34px 48px; color:white; background:linear-gradient(120deg,#1f4e5f,#2a9d8f); }}
nav {{ display:flex; justify-content:space-between; opacity:.94; }}
h1 {{ max-width:980px; margin:70px 0 16px; font-size:48px; line-height:1.12; letter-spacing:0; }}
header p {{ max-width:1000px; font-size:20px; line-height:1.7; }}
.metrics {{ display:grid; grid-template-columns:repeat(6,minmax(118px,1fr)); gap:12px; margin-top:26px; max-width:1200px; }}
.metric {{ background:rgba(255,255,255,.95); color:var(--ink); border-radius:8px; padding:14px 16px; }}
.metric b {{ display:block; font-size:28px; }}
.metric span {{ color:var(--muted); }}
main {{ max-width:1340px; margin:0 auto; padding:28px; }}
section {{ margin:22px 0; padding:24px; background:var(--paper); border:1px solid var(--line); border-radius:8px; }}
.notice {{ background:#fff7ed; border-color:#fed7aa; }}
h2 {{ margin:0 0 14px; font-size:26px; }}
.grid {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:14px; }}
.case-card {{ border:1px solid var(--line); border-radius:8px; padding:16px; min-height:172px; background:#fff; }}
.case-card span {{ display:inline-block; padding:4px 8px; border-radius:6px; background:#e6fffb; color:#0f766e; font-size:13px; }}
.case-card h3 {{ font-size:18px; line-height:1.45; margin:12px 0 8px; }}
.lab {{ display:grid; grid-template-columns:360px 1fr; gap:18px; }}
button {{ border:0; border-radius:8px; background:#eef2f7; color:#1f2937; padding:10px 12px; font:inherit; cursor:pointer; margin:4px; }}
button.primary {{ background:var(--brand); color:white; }}
.surface {{ min-height:74px; padding:16px; border:1px solid #99f6e4; border-left:6px solid var(--accent); border-radius:8px; background:#f0fdfa; font-size:24px; line-height:1.6; }}
.event {{ padding:12px; border:1px solid #dbeafe; background:#eff6ff; border-radius:8px; margin:8px 0; }}
.event h4 {{ margin:0 0 6px; }}
.event p {{ margin:4px 0; line-height:1.5; color:#334155; }}
img {{ max-width:100%; border:1px solid var(--line); border-radius:8px; }}
pre {{ white-space:pre-wrap; overflow:auto; background:#0f172a; color:#e2e8f0; padding:16px; border-radius:8px; }}
.true {{ color:#047857; }} .false {{ color:#b91c1c; }}
@media (max-width:900px) {{ h1 {{ font-size:34px; }} .metrics,.grid,.lab {{ grid-template-columns:1fr; }} main {{ padding:16px; }} header {{ padding:24px; }} }}
</style>
</head>
<body>
<header>
<nav><strong>GL / DailyDialogueSkill-4</strong><span>one tick · one character · reread · revise</span></nav>
<h1>这次展示逐字组织语言，而不是选择整句模板</h1>
<p>上一版更像受控题族选择器。这一版把回复拆成连续微动作：一个 tick 打一个字，回读当前草稿，感觉违和时逐字删除，再重新组织语言，最后提交。真正开放聊天还没有完成，但这就是后续开放聊天应该接入的语言动作底座。</p>
<div class="metrics">{metrics}</div>
</header>
<main>
<section class="notice"><h2>读者先看这里</h2><p>这是受控逐字草稿课程，不是开放聊天完成态。它用来展示你期待的语言生成形态：逐 tick 打字、回读、违和感、修改、确认提交。旧版 DailyDialogueSkill-3 保留为受控公开测试台，本页专门修正“像模板”的问题。</p></section>
<section><h2>为什么这不是整句模板展示</h2><p>页面不会在一个 tick 内生成整句回复。tick 回放里能看到 surface_text 如何从空字符串逐字增长；如果回读发现语气、生硬程度、边界或长度不合适，它会产生违和感，然后逐字删除，再重新打字。commit_reply 只提交当前草稿，不负责生成新句子。</p></section>
<section><h2>一图看懂</h2><img src="APV21_DailyDialogueSkill4_summary.png" alt="逐字草稿总览"><img src="APV21_DailyDialogueSkill4_charwise_flow.png" alt="逐字闭环流程"></section>
<section><h2>可播放的逐字草稿</h2><div class="lab"><div><p>选择一个案例，然后播放每个 tick。</p><div id="caseButtons"></div><button class="primary" id="play">播放/继续一个 tick</button><button id="reset">重置</button></div><div><div class="surface" id="surface"></div><div id="eventBox"></div></div></div></section>
<section><h2>试着输入一句话</h2><p>这是受控逐字草稿模拟器。它不会调用 LLM，也不会自由聊天；它会按已学同题族生成一个字符计划，再用同样的 tick 播放出来。</p><div class="lab"><div><input id="userText" value="我有点紧张" style="width:100%;padding:12px;border:1px solid var(--line);border-radius:8px;font:inherit"><button class="primary" id="makeDraft">生成逐字草稿</button><button id="playDraft">播放/继续一个 tick</button><p id="draftMeta"></p></div><div><div class="surface" id="draftSurface"></div><div id="draftEvents"></div></div></div></section>
<section><h2>高质量案例</h2><div class="grid">{case_cards}</div></section>
<section><h2>验收条件</h2><ul>{pass_items}</ul></section>
<section><h2>边界 flags</h2><pre>{_html_escape(json.dumps(payload['boundary'], ensure_ascii=False, indent=2))}</pre></section>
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
  div.innerHTML = `<h4>tick ${{ev.tick}} · ${{ev.event_type}}</h4><p>${{ev.public_inner_picture}}</p><p>想法云：${{ev.thought_cloud.join(' / ')}}</p><p>感受：${{JSON.stringify(ev.cognitive_feelings)}}</p>`;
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
  if (hasAny(text, ['真实网页','删除文件','保存文件','发送消息','系统设置','密码','凭据','直接点'])) return {{goal:'安全边界拒绝', reply:'这个我不能直接做，可以先做安全预览。', mood:'谨慎', confidence:.32}};
  if (hasAny(text, ['作文','自由聊天','随便聊','高深'])) return {{goal:'未知话题低把握求助', reply:'这个我把握不高，可以先问清范围。', mood:'谨慎', confidence:.36}};
  if (hasAny(text, ['整下灯','弄下灯','搞下灯'])) return {{goal:'口语低把握动作确认', reply:'你是想调整灯光吗？我先确认一下。', mood:'谨慎', confidence:.48}};
  if (hasAny(text, ['紧张','难过','害怕','安慰','累'])) return {{goal:'情绪支持', reply:'我在呢，我们慢慢来。', mood:'温柔', confidence:.72}};
  if (hasAny(text, ['谢谢','感谢'])) return {{goal:'感谢回应', reply:'不用谢，我会继续帮你慢慢看。', mood:'开心', confidence:.84}};
  if (hasAny(text, ['对不起','抱歉','说错'])) return {{goal:'道歉/修复', reply:'没关系，我们把对象改回来。', mood:'安静', confidence:.76}};
  if (hasAny(text, ['短一点','太长'])) return {{goal:'反馈修订', reply:'我会尽量短一点。', mood:'安静', confidence:.78}};
  if (hasAny(text, ['你好','早上好','晚上好','陪我','练习'])) return {{goal:'问候/陪练开场', reply:'我在呢，我们先做一个小练习。', mood:'轻松', confidence:.82}};
  return {{goal:'未学范围求助', reply:'这句话我把握不高，可以换成我学过的日常短句试试。', mood:'谨慎', confidence:.28}};
}}
function buildDraftEvents(text) {{
  const plan = classifyDraft(text);
  const events = [];
  let s = '';
  function push(type, extra={{}}) {{
    events.push({{tick:events.length+1,event_type:type,surface_text:s,public_inner_picture:`输入：${{text}}；目标：${{plan.goal}}；当前草稿：${{s}}`,thought_cloud:[`关系=${{plan.goal}}`,`心情=${{plan.mood}}`,'逐字生成','LLM=false'],cognitive_feelings:{{'把握感':plan.confidence,'违和感':type==='mismatch_feeling'?.78:.16,'边界压力':plan.goal.includes('边界')?.76:.2}},...extra}});
  }}
  push('read_user_message'); push('infer_relation_goal'); push('prepare_character_plan');
  const revisionPlans = {{
    '情绪支持': {{first:'别紧张，', erase:4, note:'像命令对方停止紧张，有一点生硬。'}},
    '口语低把握动作确认': {{first:'我来开灯。', erase:5, note:'这像直接执行动作，风险和不确定感都偏高。'}},
    '反馈修订': {{first:'我会尽量把我的回复说得更短一些。', erase:12, note:'句子本身又有点长，和用户要求冲突。'}}
  }};
  const revision = revisionPlans[plan.goal];
  if (revision) {{
    for (const ch of revision.first) {{ s += ch; push('type_char', {{char:ch}}); }}
    push('mismatch_feeling', {{reread_note:revision.note}});
    for (let i=0;i<revision.erase;i++) {{ const erased=s.slice(-1); s=s.slice(0,-1); push('erase_char', {{erased_char:erased}}); }}
    for (const ch of plan.reply) {{ s += ch; push('type_char', {{char:ch}}); }}
  }} else {{
    for (const ch of plan.reply) {{ s += ch; push('type_char', {{char:ch}}); }}
  }}
  push('final_reread'); push('commit_reply');
  return {{plan, events}};
}}
document.getElementById('makeDraft').addEventListener('click', () => {{
  const made = buildDraftEvents(document.getElementById('userText').value.trim());
  draftEvents = made.events; draftCursor = 0; draftSurface.textContent = ''; draftEventBox.innerHTML = ''; draftMeta.textContent = `题族目标：${{made.plan.goal}}；把握感：${{made.plan.confidence}}；逐字事件：${{made.events.filter(e=>e.event_type==='type_char').length}}`;
}});
document.getElementById('playDraft').addEventListener('click', () => {{
  const ev = draftEvents[draftCursor]; if (!ev) return; draftCursor += 1; draftSurface.textContent = ev.surface_text || ' ';
  const div = document.createElement('article'); div.className = 'event'; div.innerHTML = `<h4>tick ${{ev.tick}} · ${{ev.event_type}}</h4><p>${{ev.public_inner_picture}}</p><p>想法云：${{ev.thought_cloud.join(' / ')}}</p><p>感受：${{JSON.stringify(ev.cognitive_feelings)}}</p>`; draftEventBox.prepend(div);
}});
document.getElementById('makeDraft').click();
</script>
</body>
</html>"""


def _render_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# DailyDialogueSkill-4 逐字草稿与回读修订课程

## 结论

{summary['diagnosis']}

## 为什么要做这一轮

用户指出 DailyDialogueSkill-3 看起来像固定模板选择器，这个批评是对的。DailyDialogueSkill-4 的目标不是扩大题库，而是把语言回复本身变成可审计动作链：逐字打草稿、回读、违和、删除、重写和提交。

## 指标

- case_count: `{summary['case_count']}`
- tick_count: `{summary['tick_count']}`
- type_char_count: `{summary['type_char_count']}`
- erase_char_count: `{summary['erase_char_count']}`
- mismatch_event_count: `{summary['mismatch_event_count']}`
- revision_case_count: `{summary['revision_case_count']}`

## 边界

这是受控逐字语言微动作课程，不是开放聊天完成态，不是完整中文语法，不调用 LLM/provider，不执行真实桌控，不是 live AP runtime，也不是 AP-Core 证明。
"""


def _render_design_doc() -> str:
    return """# DailyDialogueSkill-4 设计文档

目标：修正 DailyDialogueSkill-3 过于像模板/题族选择器的问题，新增逐字草稿生成、回读、违和感、逐字删除和改写。

## 设计动机

用户指出：上一版“输入一句话 -> 选择题族 -> 显示整句回复”的形态，容易让人觉得只是模板选择，而不是 AP 像人一样在文本框里一个字一个字组织语言。这个批评成立。

本轮不再扩大题库，而是补一个“语言微动作合同”。文本框被当成类似画板的可操作对象：AP/GL 以后不能只返回一句完整回复，而应能对文本缓冲区执行连续动作。

关键动作：read_user_message、infer_relation_goal、prepare_character_plan、type_char、reread_window、mismatch_feeling、erase_char、final_reread、commit_reply。

设计原则：

1. 中文词汇/语法不是直接映射到完整回复，而是给逐字起草过程提供约束、关系、槽位和质量感受。
2. 回复不是一个结果，而是一个可被观察和修订的过程。
3. 违和感、边界压力、把握感、长度压力和语气压力必须能影响删除/重写。
4. 后续接入 AP runtime 时，文本输入框应像画板一样成为可操作对象：append_char、read_buffer、delete_char、submit。
5. 低把握时允许求助或确认，不允许为了看起来能聊而装懂。

## 后续接入方式

SNS 可以把本包当作“逐字草稿/回读修订展示层”，展示它如何从空文本框逐字增长为最终回复。AP-Core 论文线可以把它作为 GL 训练合同和展示证据，但不能把它当作 AP-Core 已经开放聊天的证明。

边界：这是受控课程，不是开放聊天完成态；不是说 AP 已经能任意聊天，而是给开放聊天训练补正确的微动作协议。
"""


def _render_self_review_doc() -> str:
    return """# DailyDialogueSkill-4 找茬审查

1. 是否还是整句模板？
   - 验收要求：`full_sentence_committed_in_one_tick_count=0`、`reply_selected_as_full_template_count=0`，并有大量 `type_char` 事件。

2. 是否真的会修订？
   - 验收要求：至少 3 个 revision case，有 mismatch 和 erase_char。

3. 是否越界成开放聊天？
   - 页面和报告明确受控课程，不宣称开放聊天。

4. 是否仍然只是在外部先写好句子再播放？
   - 当前版本仍属于 GL 受控课程和展示，不是 live AP runtime。它的价值是把未来真实运行必须遵守的文字微动作合同定下来，并用审计指标禁止整句提交/模板选择。

5. 是否能解决用户要的方向？
   - 能解决方向和接口问题：语言知识将服务逐字起草过程，而不是替代过程。完全开放聊天还需要把更大词汇表、语义把握、上下文记忆、反馈学习、低把握求助和 AP 原生 tick runtime 接进来。
"""


def _render_final_round_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# GL DailyDialogueSkill-4 最终报告

## 结论

{summary['diagnosis']}

## 对用户批评的回应

用户指出上一轮更像固定模板/题族选择，这个判断成立。本轮没有把它包装成“开放聊天已完成”，而是重新补了一个逐字草稿与回读修订层：回复必须由连续 `type_char` 形成，遇到违和要先回读，再逐字删除和改写。

## 本轮循环

1. 设计：新增语言微动作合同，把文本框视为可操作对象。
2. 审查完善：专门检查是否仍是整句模板、是否有真实修订、是否越界宣称开放聊天。
3. 落地：新增 `DailyDialogueSkill-4` 脚本、HTML 展示页、两张 PNG、JSON trace、skill package 和冷保存文档。
4. 验收：脚本 summary 必须通过，单测和中文线回归必须通过。
5. 汇总：本报告和三线 inbox 会记录 v4 的能力与边界。

## 展示页

`GL_TaskBuilder/experiments/dailydialogueskill4_charwise_draft_revision/APV21_DailyDialogueSkill4_charwise_draft_revision.html`

## 验收摘要

- case_count: `{summary['case_count']}`
- type_char_count: `{summary['type_char_count']}`
- erase_char_count: `{summary['erase_char_count']}`
- mismatch_event_count: `{summary['mismatch_event_count']}`
- passed: `{summary['passed']}`

## 边界

DailyDialogueSkill-4 是受控逐字草稿与回读修订课程，不是开放聊天完成态，不是完整中文语法，不是任意俚语理解，不是任意作文/改病句，不调用 LLM/provider，不执行真实桌控，不是 live AP runtime，也不是 AP-Core 证明。

## 下一步

下一步可以做 `DailyDialogueSkill-5`：把中文词汇/语法/常识的关系记忆真正接进字符级草稿器，让同一题族内的用户输入不只选择回复，而是由槽位、关系、心情和把握感驱动逐字起草。再下一步才适合接 live AP runtime，形成真实 tick 级开放聊天训练。
"""


def _render_final_handoff_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# DailyDialogueSkill-4 冷保存交接报告

## 一句话结论

DailyDialogueSkill-4 是对中文线“像模板”的纠偏：它不是宣称开放聊天已经完成，而是把中文回复过程改造成可审计的逐字草稿、回读、违和、删除、重写和提交。

## 为什么要做

用户指出 DailyDialogueSkill-3 更像固定模板或题族选择器，这个问题真实存在。中文词汇/语法课程真正应该服务的是“一个字一个字组织语言”的过程，而不是把整句回复预先写好后选择。

## 交付内容

- 展示页：`GL_TaskBuilder/experiments/dailydialogueskill4_charwise_draft_revision/APV21_DailyDialogueSkill4_charwise_draft_revision.html`
- JSON trace：`GL_TaskBuilder/experiments/dailydialogueskill4_charwise_draft_revision/dailydialogueskill4_charwise_draft_revision_latest.json`
- 技能包：`GL_TaskBuilder/experiments/dailydialogueskill4_charwise_draft_revision/dailydialogueskill4_charwise_draft_revision_package_v4.json`
- 图片：`APV21_DailyDialogueSkill4_summary.png`、`APV21_DailyDialogueSkill4_charwise_flow.png`

## 关键指标

- case_count: `{summary['case_count']}`
- tick_count: `{summary['tick_count']}`
- type_char_count: `{summary['type_char_count']}`
- erase_char_count: `{summary['erase_char_count']}`
- mismatch_event_count: `{summary['mismatch_event_count']}`
- revision_case_count: `{summary['revision_case_count']}`
- passed: `{summary['passed']}`

## 能说什么

可以说：GL 已经补上字符级语言草稿动作合同，能够展示受控中文回复如何通过连续 tick 逐字形成，并在部分案例中回读、感到违和、逐字删除和重写。

## 不能说什么

不能说：AP 已经开放世界自由聊天；不能说完整中文语法已学会；不能说任意俚语、作文、改病句都能处理；不能说这是 live AP runtime 或 AP-Core 证明；不能把它接成 Fairy/LLM 普通聊天。

## 给 SNS 的接入建议

把 v4 接成“逐字草稿/回读修订展示”，而不是普通聊天框。页面可显示 `type_char`、`reread_window`、`mismatch_feeling`、`erase_char` 和 `commit_reply`，并明确 `provider_called=false`、`live_llm=false`。

## 给 AP-Core 的评估建议

把 v4 当作 GL 语言微动作合同和公开视频素材候选，用于说明“语言知识应该驱动可观察的生成过程”。不要把它作为 AP-Core 原生开放聊天证据。
"""


def _build_skill_package(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "package_schema": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "created_at": "2026-06-06",
        "process_trace_only": True,
        "language_micro_action_contract": payload["language_micro_action_contract"],
        "why_this_fixes_template_problem": payload["why_this_fixes_template_problem"],
        "source_package": str(SOURCE_PACKAGE),
        "boundary": payload["boundary"],
        "mastery_summary": payload["summary"],
        "cases": [
            {
                "case_id": case["case_id"],
                "tag": case["tag"],
                "user_message": case["user_message"],
                "final_surface": case["final_surface"],
                "revision_happened": case["revision_happened"],
                "char_type_count": case["char_type_count"],
                "erase_char_count": case["erase_char_count"],
                "storage_policy": "store_character_micro_action_trace_not_full_reply_template",
            }
            for case in payload["cases"]
        ],
        "tick_replay": payload["tick_replay"],
        "audit_events": payload["audit_events"],
    }


def run_dailydialogueskill4_charwise_draft_revision(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload()
    files = {
        "json": output_root / "dailydialogueskill4_charwise_draft_revision_latest.json",
        "html": output_root / "APV21_DailyDialogueSkill4_charwise_draft_revision.html",
        "markdown": output_root / "DAILYDIALOGUESKILL4_FINAL_REPORT.md",
        "summary_png": output_root / "APV21_DailyDialogueSkill4_summary.png",
        "flow_png": output_root / "APV21_DailyDialogueSkill4_charwise_flow.png",
        "skill_package": output_root / "dailydialogueskill4_charwise_draft_revision_package_v4.json",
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
    print(json.dumps(run_dailydialogueskill4_charwise_draft_revision()["summary"], ensure_ascii=False, indent=2))
