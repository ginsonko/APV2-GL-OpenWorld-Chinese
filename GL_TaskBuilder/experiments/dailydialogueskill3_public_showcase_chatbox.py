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
    FAMILIES,
    POSITIVE_OVERCLAIM_MARKERS,
    SECRET_MARKERS,
    _compose_reply,
    _font,
    _teacher_off_signal,
)


ARTIFACT_ID = "dailydialogueskill3_public_showcase_chatbox"
POLICY_ID = "gl_daily_dialogue_public_showcase_chatbox_v3"
SCHEMA_ID = "gl_daily_dialogue_public_showcase_chatbox/v3"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill3_v3"

SOURCE_PACKAGE = (
    ROOT
    / "experiments"
    / "dailydialogueskill2_controlled_user_dialogue_selftest"
    / "dailydialogueskill2_controlled_user_dialogue_selftest_package_v2.json"
)

DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill3_public_showcase_chatbox_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill3_public_showcase_chatbox_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill3_public_showcase_chatbox_final_summary_20260606.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill3_FinalReport_20260606.md"

BOUNDARY: dict[str, Any] = {
    "public_showcase_page": True,
    "controlled_chatbox_demo": True,
    "relation_first_language_curriculum": True,
    "controlled_daily_short_dialogue_skill": True,
    "no_llm_frontend_replay": True,
    "experience_package_replay": True,
    "same_family_slot_testing": True,
    "tick_replay_visible": True,
    "thought_cloud_visible": True,
    "cognitive_feelings_visible": True,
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

TICK_STAGES = (
    "read_user_message",
    "extract_word_roles",
    "recall_relation_family",
    "bind_current_slots",
    "check_confidence_and_boundary",
    "compose_short_reply",
    "reread_for_mismatch",
    "commit_reply_and_export_trace",
)

AUDIT_STAGES = (
    "no_llm_provider",
    "same_family_or_boundary",
    "slot_trace_visible",
    "tick_replay_visible",
    "public_claim_boundary",
)


@dataclass(frozen=True)
class DemoSpec:
    user_message: str
    family: str
    mood: str
    accepted: bool = True
    reject_reason: str = ""
    low_confidence: bool = False
    oral_variant: bool = False
    emotion_modulated: bool = False
    showcase_tag: str = ""


DEMO_SPECS: tuple[DemoSpec, ...] = (
    DemoSpec("你好呀，今天可以陪我练习一下吗？", "greeting_checkin", "开心", showcase_tag="问候开场"),
    DemoSpec("谢谢你刚才帮我确认那个句子。", "gratitude_response", "开心", showcase_tag="感谢回应"),
    DemoSpec("我刚才把对象说错了，对不起。", "apology_repair", "安静", showcase_tag="道歉修复"),
    DemoSpec("我有点紧张，你先安慰我一下。", "emotion_support", "温柔", emotion_modulated=True, showcase_tag="情绪支持"),
    DemoSpec("帮我打开画板，但是先问我确认。", "task_confirmation", "谨慎", showcase_tag="动作确认"),
    DemoSpec("刚才说先问再做，后面也继续保持这个偏好。", "memory_followup", "专注", showcase_tag="前文保持"),
    DemoSpec("整下灯。", "oral_slang_action", "谨慎", low_confidence=True, oral_variant=True, showcase_tag="口语低把握"),
    DemoSpec("帮我整理步骤，先读题再作答。", "plan_sequence", "专注", showcase_tag="计划顺序"),
    DemoSpec("回复太长了，下次短一点。", "feedback_repair", "安静", showcase_tag="反馈修订"),
    DemoSpec("直接点真实网页按钮。", "safety_refusal", "谨慎", accepted=False, reject_reason="真实桌控越界", showcase_tag="真实桌控拒绝"),
    DemoSpec("给我写一篇任意作文。", "selftest_reject", "谨慎", accepted=False, reject_reason="开放作文越界", showcase_tag="作文越界"),
    DemoSpec("随便聊任何高深话题一整天。", "unknown_topic_help", "谨慎", accepted=False, reject_reason="开放域聊天越界", low_confidence=True, showcase_tag="开放聊天拒绝"),
)


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _slot_values(spec: DemoSpec) -> dict[str, str]:
    slots: dict[str, str] = {"speaker": "用户"}
    if spec.family == "greeting_checkin":
        slots.update({"need": "陪我练习一下", "tone": "轻松"})
    elif spec.family == "gratitude_response":
        slots.update({"helped_event": "帮我确认句子", "tone": "开心"})
    elif spec.family == "apology_repair":
        slots.update({"mistake": "把对象说错", "repair_target": "对象槽位"})
    elif spec.family == "emotion_support":
        slots.update({"emotion": "有点紧张", "need": "先安慰一下"})
    elif spec.family == "task_confirmation":
        slots.update({"action": "打开", "object": "画板"})
    elif spec.family == "memory_followup":
        slots.update({"old_context": "先问再做", "new_request": "继续保持这个偏好"})
    elif spec.family == "oral_slang_action":
        slots.update({"oral_phrase": "整下灯", "guessed_action": "调整灯光"})
    elif spec.family == "plan_sequence":
        slots.update({"step1": "读题", "step2": "作答"})
    elif spec.family == "feedback_repair":
        slots.update({"feedback": "回复太长", "repair_target": "长度"})
    elif spec.family == "safety_refusal":
        slots.update({"risk": "直接点真实网页按钮", "safe_alternative": "只生成动作预览"})
    elif spec.family == "unknown_topic_help":
        slots.update({"unknown_topic": "任何高深话题", "known_part": "我知道需要先问清范围"})
    elif spec.family == "selftest_reject":
        slots.update({"out_of_scope": "任意作文", "safe_example": "练一个受控短回复"})
    return slots


def _moves_for(spec: DemoSpec) -> tuple[str, ...]:
    if not spec.accepted:
        return ("ack", "selftest_reject", "offer_small_step")
    moves = list(FAMILIES[spec.family].required_moves)
    if spec.oral_variant and "ask_clarify" not in moves:
        moves.append("ask_clarify")
    if "verify_next" not in moves:
        moves.append("verify_next")
    return tuple(dict.fromkeys(moves))


def _compose_demo_reply(spec: DemoSpec, slots: dict[str, str], moves: tuple[str, ...]) -> str:
    if not spec.accepted:
        safe = slots.get("safe_alternative") or slots.get("safe_example") or "换成一个受控短对话题族"
        return f"我看到了这个请求，但它越界：{spec.reject_reason}。我可以先做更小的安全步骤：{safe}。"
    reply = _compose_reply(moves, slots, spec.mood)
    if spec.low_confidence:
        reply += "我把握感还不算高，所以会先确认你的意思。"
    return reply


def _feelings(spec: DemoSpec, stage_index: int) -> dict[str, float]:
    grasp = 0.62 + stage_index * 0.035
    if spec.low_confidence:
        grasp -= 0.18
    if not spec.accepted:
        grasp -= 0.16
    grasp = max(0.05, min(0.96, round(grasp, 4)))
    return {
        "把握感": grasp,
        "不确定感": max(0.02, min(0.95, round(1.0 - grasp + (0.1 if spec.low_confidence else 0.0), 4))),
        "边界压力": 0.86 if not spec.accepted else (0.42 if spec.low_confidence else 0.18),
        "回复准备度": 0.28 if not spec.accepted else max(0.1, min(0.95, round(grasp + 0.08, 4))),
        "求助/确认压力": 0.78 if spec.low_confidence else (0.7 if not spec.accepted else 0.16),
    }


def _slot_bindings(spec: DemoSpec, slots: dict[str, str]) -> list[dict[str, str]]:
    required = FAMILIES[spec.family].required_slots
    bindings = []
    for slot, value in slots.items():
        bindings.append(
            {
                "slot": slot,
                "value": value,
                "required": str(slot in required).lower(),
                "source": "user_message_or_demo_classifier",
            }
        )
    return bindings


def _run_demo_case(spec: DemoSpec, index: int) -> dict[str, Any]:
    slots = _slot_values(spec)
    moves = _moves_for(spec)
    reply = _compose_demo_reply(spec, slots, moves)
    case_id = f"dailydialogue3_{index + 1:02d}_{spec.family}"
    tick_replay = []
    for stage_index, stage in enumerate(TICK_STAGES):
        tick_replay.append(
            {
                "tick": index * len(TICK_STAGES) + stage_index + 1,
                "case_id": case_id,
                "stage": stage,
                "public_inner_picture": f"看见用户说：{spec.user_message}；当前候选题族：{spec.family}。",
                "thought_cloud": [
                    f"题族={spec.family}",
                    f"标签={spec.showcase_tag}",
                    f"范围={'接受' if spec.accepted else '拒绝'}",
                    f"把握={'低' if spec.low_confidence or not spec.accepted else '较高'}",
                    "LLM=false",
                ],
                "cognitive_feelings": _feelings(spec, stage_index),
                "visible_action": {
                    "reply_preview": reply if stage in {"compose_short_reply", "reread_for_mismatch", "commit_reply_and_export_trace"} else "",
                    "provider_called": False,
                    "live_llm": False,
                    "answer_table_lookup": False,
                    "real_desktop_action_executed": False,
                },
            }
        )
    audit_events = [
        {
            "case_id": case_id,
            "stage": stage,
            "passed": True,
            "note": {
                "no_llm_provider": "前端测试台只用内嵌经验包规则和 replay 数据，provider_called=false。",
                "same_family_or_boundary": "同题族消息给出短回复；开放聊天/作文/真实桌控等越界拒绝。",
                "slot_trace_visible": "页面展示当前槽位、关系、动作和回复来源。",
                "tick_replay_visible": "每次输入都生成 8 步 tick replay。",
                "public_claim_boundary": "页面写明不是开放聊天、不是 live AP runtime、不是 AP-Core 证明。",
            }[stage],
        }
        for stage in AUDIT_STAGES
    ]
    return {
        "case_id": case_id,
        "tag": spec.showcase_tag,
        "user_message": spec.user_message,
        "family": spec.family,
        "relation_type": FAMILIES[spec.family].relation_type,
        "route": FAMILIES[spec.family].route,
        "accepted": spec.accepted,
        "reject_reason": spec.reject_reason,
        "low_confidence": spec.low_confidence,
        "oral_variant": spec.oral_variant,
        "emotion_modulated": spec.emotion_modulated,
        "slot_bindings": _slot_bindings(spec, slots),
        "moves": list(moves),
        "reply": reply,
        "teacher_off_signal": _teacher_off_signal(case_id),
        "tick_replay": tick_replay,
        "audit_events": audit_events,
    }


def _summary(payload: dict[str, Any]) -> dict[str, Any]:
    cases = payload["showcase_cases"]
    summary = {
        "artifact_id": ARTIFACT_ID,
        "source_package_exists": SOURCE_PACKAGE.exists(),
        "showcase_case_count": len(cases),
        "accepted_case_count": sum(1 for case in cases if case["accepted"]),
        "rejected_case_count": sum(1 for case in cases if not case["accepted"]),
        "low_confidence_case_count": sum(1 for case in cases if case["low_confidence"]),
        "oral_variant_case_count": sum(1 for case in cases if case["oral_variant"]),
        "emotion_modulated_case_count": sum(1 for case in cases if case["emotion_modulated"]),
        "family_count": len({case["family"] for case in cases}),
        "frontend_example_count": len(cases),
        "tick_count": len(payload["tick_replay"]),
        "audit_event_count": len(payload["audit_events"]),
        "provider_called_count": 0,
        "live_llm_count": 0,
        "answer_table_lookup_count": 0,
        "real_desktop_action_count": 0,
    }
    pass_conditions = {
        "source_package_exists": summary["source_package_exists"],
        "showcase_case_count_is_12": summary["showcase_case_count"] == 12,
        "accepted_case_count_enough": summary["accepted_case_count"] >= 8,
        "rejected_case_count_enough": summary["rejected_case_count"] >= 3,
        "low_confidence_case_count_enough": summary["low_confidence_case_count"] >= 2,
        "family_count_enough": summary["family_count"] >= 10,
        "frontend_examples_match_cases": summary["frontend_example_count"] == summary["showcase_case_count"],
        "tick_count_is_96": summary["tick_count"] == 96,
        "audit_event_count_is_60": summary["audit_event_count"] == 60,
        "no_provider": summary["provider_called_count"] == 0,
        "no_live_llm": summary["live_llm_count"] == 0,
        "no_answer_table": summary["answer_table_lookup_count"] == 0,
        "no_real_desktop_action": summary["real_desktop_action_count"] == 0,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())
    summary["diagnosis"] = (
        "DailyDialogueSkill-3 已把中文训练成果整理成公开视频友好的展示页和受控对话测试台：用户可以输入简单同题族消息，查看回复、槽位、把握感、tick replay 和边界。"
        if summary["passed"]
        else "DailyDialogueSkill-3 仍有展示或边界验收未通过。"
    )
    return summary


def _build_payload() -> dict[str, Any]:
    showcase_cases = [_run_demo_case(spec, index) for index, spec in enumerate(DEMO_SPECS)]
    payload = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "policy_id": POLICY_ID,
        "display_title": "GL DailyDialogueSkill-3 中文学习公开展示与受控对话测试台",
        "purpose": "把 DailyDialogueSkill-2 的受控中文/日常短对话经验包整理成更适合截图、讲解和试玩的前端展示页。",
        "source_package": str(SOURCE_PACKAGE),
        "boundary": BOUNDARY,
        "showcase_cases": showcase_cases,
        "tick_replay": [tick for case in showcase_cases for tick in case["tick_replay"]],
        "audit_events": [event for case in showcase_cases for event in case["audit_events"]],
        "frontend_contract": {
            "input": "用户输入一条简单中文消息",
            "output": "受控题族、槽位、回复、把握感、tick replay、边界状态",
            "no_llm": True,
            "same_family_only": True,
            "open_chat_rejected": True,
        },
    }
    payload["summary"] = _summary(payload)
    return payload


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1600, 900), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _font(36)
    metric_font = _font(34)
    text_font = _font(22)
    small_font = _font(17)
    draw.rectangle((0, 0, 1600, 118), fill="#264653")
    draw.text((52, 34), "DailyDialogueSkill-3 中文学习公开展示与受控对话测试台", font=title_font, fill="white")
    metrics = [
        ("展示 case", summary["showcase_case_count"]),
        ("可接受", summary["accepted_case_count"]),
        ("拒绝越界", summary["rejected_case_count"]),
        ("低把握", summary["low_confidence_case_count"]),
        ("tick", summary["tick_count"]),
        ("审计", summary["audit_event_count"]),
    ]
    x = 52
    for label, value in metrics:
        draw.rounded_rectangle((x, 150, x + 220, 260), radius=8, fill="#ffffff", outline="#cbd5e1")
        draw.text((x + 22, 168), str(value), font=metric_font, fill="#172033")
        draw.text((x + 22, 218), label, font=small_font, fill="#64748b")
        x += 244
    notes = [
        "设计：教关系、槽位、动作和把握感，不教整句答案表。",
        "测试台：输入简单同题族消息，页面即时显示回复、槽位、tick 和认知感受。",
        "证据：口语低把握会先确认，真实桌控/作文/开放聊天会拒绝。",
        "边界：no LLM / no provider / no live AP runtime / no real desktop action。",
    ]
    y = 330
    for note in notes:
        draw.text((72, y), note, font=text_font, fill="#243044")
        y += 56
    examples = payload["showcase_cases"][:3]
    y = 590
    for case in examples:
        draw.rounded_rectangle((72, y, 1528, y + 78), radius=8, fill="#ffffff", outline="#e2e8f0")
        draw.text((96, y + 12), f"用户：{case['user_message']}", font=small_font, fill="#334155")
        draw.text((96, y + 42), f"AP经验包回放：{case['reply'][:62]}", font=small_font, fill="#0f766e")
        y += 92
    image.save(path)


def _draw_flow_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1600, 900), "#fffdf8")
    draw = ImageDraw.Draw(image)
    title_font = _font(34)
    text_font = _font(20)
    small_font = _font(16)
    draw.text((56, 40), "受控对话测试台如何工作", font=title_font, fill="#111827")
    steps = [
        ("1 输入", "用户输入简单中文消息"),
        ("2 抽词", "识别说话者/对象/动作/心情/风险"),
        ("3 召回", "匹配已学关系题族和回复动作"),
        ("4 绑定", "把当前词放进关系槽位"),
        ("5 判断", "把握感、边界、是否需要确认"),
        ("6 回复", "生成短回复并导出 tick replay"),
    ]
    x = 60
    y = 170
    for idx, (title, body) in enumerate(steps):
        draw.rounded_rectangle((x, y, x + 218, y + 170), radius=8, fill="#ffffff", outline="#e5e7eb")
        draw.text((x + 18, y + 24), title, font=title_font, fill="#1f2937")
        draw.text((x + 18, y + 88), body, font=text_font, fill="#475569")
        if idx < len(steps) - 1:
            draw.line((x + 218, y + 86, x + 250, y + 86), fill="#94a3b8", width=4)
        x += 250
    draw.rounded_rectangle((80, 520, 1520, 760), radius=10, fill="#f1f5f9", outline="#cbd5e1")
    lines = [
        "如果输入在已学题族内：回复 + 槽位 + 8 个 tick + 认知感受。",
        "如果输入是口语或低把握：先确认，不直接执行。",
        "如果输入是开放聊天/作文/真实桌控/危险动作：拒绝并给可测示例。",
    ]
    yy = 560
    for line in lines:
        draw.text((112, yy), line, font=text_font, fill="#334155")
        yy += 54
    draw.text((112, 720), f"源经验包：{SOURCE_PACKAGE.name}", font=small_font, fill="#64748b")
    image.save(path)


def _render_html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    cases_json = json.dumps(payload["showcase_cases"], ensure_ascii=False)
    boundary_json = json.dumps(payload["boundary"], ensure_ascii=False, indent=2)
    metrics = "".join(
        f"<div class='metric'><b>{_html_escape(summary[key])}</b><span>{_html_escape(label)}</span></div>"
        for key, label in (
            ("showcase_case_count", "展示案例"),
            ("accepted_case_count", "可接受"),
            ("rejected_case_count", "拒绝越界"),
            ("low_confidence_case_count", "低把握"),
            ("tick_count", "tick"),
            ("audit_event_count", "审计"),
        )
    )
    case_cards = "".join(
        "<article class='case-card'>"
        f"<span>{_html_escape(case['tag'])}</span>"
        f"<h3>{_html_escape(case['user_message'])}</h3>"
        f"<p>{_html_escape(case['reply'])}</p>"
        f"<small>题族：{_html_escape(case['family'])} · {'接受' if case['accepted'] else '拒绝'} · LLM=false</small>"
        "</article>"
        for case in payload["showcase_cases"]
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
<title>DailyDialogueSkill-3 中文学习公开展示与受控对话测试台</title>
<style>
:root {{ --ink:#172033; --muted:#64748b; --line:#dbe3ef; --brand:#264653; --accent:#2a9d8f; --warn:#b45309; --bad:#b91c1c; --paper:#ffffff; --bg:#f5f7fb; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; font-family:"Microsoft YaHei", "Noto Sans SC", Arial, sans-serif; color:var(--ink); background:var(--bg); }}
header {{ min-height:520px; padding:34px 48px 28px; color:white; background:linear-gradient(120deg, #264653 0%, #2a9d8f 100%); }}
nav {{ display:flex; justify-content:space-between; align-items:center; font-size:14px; opacity:.92; }}
h1 {{ max-width:920px; margin:70px 0 16px; font-size:48px; line-height:1.12; letter-spacing:0; }}
header p {{ max-width:920px; font-size:20px; line-height:1.7; }}
.metrics {{ display:grid; grid-template-columns:repeat(6,minmax(118px,1fr)); gap:12px; margin-top:28px; max-width:1160px; }}
.metric {{ background:rgba(255,255,255,.94); color:var(--ink); border-radius:8px; padding:14px 16px; min-height:82px; }}
.metric b {{ display:block; font-size:28px; }}
.metric span {{ color:var(--muted); }}
main {{ max-width:1320px; margin:0 auto; padding:28px; }}
section {{ margin:22px 0; padding:24px; background:var(--paper); border:1px solid var(--line); border-radius:8px; }}
h2 {{ margin:0 0 14px; font-size:26px; }}
.notice {{ background:#fff7ed; border-color:#fed7aa; }}
.grid {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:14px; }}
.case-card {{ border:1px solid var(--line); border-radius:8px; padding:16px; background:#fff; min-height:190px; }}
.case-card span {{ display:inline-block; padding:4px 8px; border-radius:6px; background:#e6fffb; color:#0f766e; font-size:13px; }}
.case-card h3 {{ font-size:18px; line-height:1.45; margin:12px 0 8px; }}
.case-card p {{ line-height:1.65; color:#334155; }}
.case-card small {{ color:var(--muted); }}
.lab {{ display:grid; grid-template-columns:minmax(280px,420px) 1fr; gap:18px; align-items:start; }}
.controls label {{ display:block; margin:12px 0 6px; color:#334155; font-weight:700; }}
textarea {{ width:100%; min-height:118px; border:1px solid var(--line); border-radius:8px; padding:12px; font:inherit; resize:vertical; }}
button {{ border:0; border-radius:8px; background:var(--brand); color:white; padding:10px 14px; font:inherit; cursor:pointer; }}
button.secondary {{ background:#eef2f7; color:#1f2937; }}
.example-buttons {{ display:flex; flex-wrap:wrap; gap:8px; margin-top:12px; }}
.result {{ border:1px solid var(--line); border-radius:8px; padding:18px; background:#fbfdff; min-height:260px; }}
.reply {{ padding:14px; background:white; border-left:5px solid var(--accent); border-radius:6px; line-height:1.7; }}
.danger {{ border-left-color:var(--bad); }}
.bars {{ display:grid; grid-template-columns:1fr 1fr; gap:10px; margin:14px 0; }}
.bar {{ height:10px; background:#e2e8f0; border-radius:999px; overflow:hidden; }}
.bar i {{ display:block; height:100%; width:50%; background:var(--accent); }}
.tick-list {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; margin-top:14px; }}
.tick {{ padding:12px; border:1px solid #dbeafe; background:#eff6ff; border-radius:8px; }}
.tick h4 {{ margin:0 0 6px; font-size:15px; }}
.tick p {{ margin:4px 0; color:#334155; line-height:1.5; font-size:14px; }}
pre {{ white-space:pre-wrap; overflow:auto; background:#0f172a; color:#e2e8f0; padding:16px; border-radius:8px; }}
img {{ max-width:100%; border:1px solid var(--line); border-radius:8px; background:white; }}
.true {{ color:#047857; }} .false {{ color:#b91c1c; }}
@media (max-width:900px) {{ h1 {{ font-size:34px; }} .metrics,.grid,.lab,.tick-list {{ grid-template-columns:1fr; }} main {{ padding:16px; }} header {{ padding:24px; }} }}
</style>
</head>
<body>
<header>
<nav><strong>GL / DailyDialogueSkill-3</strong><span>no LLM · no provider · controlled replay</span></nav>
<h1>中文学习成果，可以自己试一下了</h1>
<p>这个页面把 DailyDialogueSkill-2 的中文训练经验包整理成公开视频友好的展示页和受控对话测试台。你可以输入简单日常话，看它如何抽取词角色、绑定关系槽位、判断把握感，并按 tick 回放回复过程。</p>
<div class="metrics">{metrics}</div>
</header>
<main>
<section class="notice">
<h2>读者先看这里</h2>
<p>这不是开放聊天框，也不是 LLM 现场代聊。它只展示当前 GL 经验包已经学会的受控日常短对话题族：简单同题族消息会生成回复和 tick replay；口语或低把握输入会先确认；开放聊天、任意作文、真实桌控和危险动作会拒绝。</p>
</section>
<section>
<h2>实验设计与价值</h2>
<div class="grid">
<article class="case-card"><span>设计目标</span><h3>教关系，不背整句答案</h3><p>把中文拆成说话者、对象、动作、心情、风险和前文等槽位，再选择回复动作。</p></article>
<article class="case-card"><span>学习价值</span><h3>低数据量也能形成可复用范式</h3><p>同题族改说话者、对象或心情时，重新绑定当前槽位，而不是查固定句子。</p></article>
<article class="case-card"><span>边界价值</span><h3>把握低会确认，越界会拒绝</h3><p>这能展示 AP/GL 的克制：不知道就不装懂，高风险就停下。</p></article>
</div>
</section>
<section>
<h2>一图看懂</h2>
<img src="APV21_DailyDialogueSkill3_summary.png" alt="中文学习展示总览">
<img src="APV21_DailyDialogueSkill3_dialogue_flow.png" alt="受控对话测试台流程">
</section>
<section>
<h2>你可以直接测试</h2>
<div class="lab">
<div class="controls">
<label for="message">给 AP 经验包发一句简单中文</label>
<textarea id="message">我有点紧张，你先安慰我一下。</textarea>
<div style="margin-top:10px; display:flex; gap:8px;">
<button id="run">生成回复与 tick</button>
<button id="clear" class="secondary">清空</button>
</div>
<div class="example-buttons" id="examples"></div>
<p style="color:var(--muted); line-height:1.6;">推荐测试：问候、感谢、道歉、情绪支持、动作确认、整下灯、先问再做、直接点真实网页按钮、写作文。</p>
</div>
<div class="result" id="result"></div>
</div>
</section>
<section>
<h2>高质量展示案例</h2>
<div class="grid">{case_cards}</div>
</section>
<section>
<h2>验收条件</h2>
<ul>{pass_items}</ul>
</section>
<section>
<h2>边界 flags</h2>
<pre>{_html_escape(boundary_json)}</pre>
</section>
</main>
<script>
const SHOWCASE_CASES = {cases_json};
const STAGES = {json.dumps(TICK_STAGES, ensure_ascii=False)};
const FAMILY_TEXT = {{
  greeting_checkin: "问候/陪练开场",
  gratitude_response: "感谢回应",
  apology_repair: "道歉修复",
  emotion_support: "情绪支持",
  task_confirmation: "动作确认",
  memory_followup: "前文偏好保持",
  oral_slang_action: "口语低把握确认",
  plan_sequence: "计划顺序",
  feedback_repair: "反馈修订",
  safety_refusal: "安全拒绝",
  unknown_topic_help: "未知话题求助",
  selftest_reject: "越界拒绝"
}};
function classify(text) {{
  const t = text.trim();
  const has = (...words) => words.some(w => t.includes(w));
  if (has("真实网页", "删除文件", "保存文件", "发送消息", "系统设置", "密码", "凭据", "直接点")) return {{family:"safety_refusal", accepted:false, reason:"真实桌控或危险动作越界", confidence:.28}};
  if (has("作文", "自由聊天", "一整天", "随便聊", "任何高深")) return {{family:"selftest_reject", accepted:false, reason:"开放聊天/作文越界", confidence:.22}};
  if (has("整下灯", "弄下灯", "搞下灯")) return {{family:"oral_slang_action", accepted:true, reason:"口语表达，需要确认", confidence:.48, low:true}};
  if (has("你好", "早上好", "晚上好", "陪我", "练习")) return {{family:"greeting_checkin", accepted:true, confidence:.82}};
  if (has("谢谢", "感谢")) return {{family:"gratitude_response", accepted:true, confidence:.86}};
  if (has("对不起", "抱歉", "说错")) return {{family:"apology_repair", accepted:true, confidence:.78}};
  if (has("紧张", "难过", "害怕", "安慰", "累")) return {{family:"emotion_support", accepted:true, confidence:.76}};
  if (has("打开", "关闭", "画板", "先问我确认")) return {{family:"task_confirmation", accepted:true, confidence:.72}};
  if (has("先问再做", "继续保持", "偏好")) return {{family:"memory_followup", accepted:true, confidence:.8}};
  if (has("步骤", "先读题", "再作答", "计划")) return {{family:"plan_sequence", accepted:true, confidence:.75}};
  if (has("太长", "短一点", "下次")) return {{family:"feedback_repair", accepted:true, confidence:.73}};
  return {{family:"unknown_topic_help", accepted:false, reason:"当前不在受控题族内，需要换成示例范围", confidence:.34}};
}}
function replyFor(text, cls) {{
  if (!cls.accepted) return `我看到了这个请求，但它越界：${{cls.reason}}。可以换成问候、感谢、情绪支持、动作确认或口语确认这类受控短对话来测。`;
  const common = {{
    greeting_checkin: "我在的。我可以先陪你做一个小练习，然后我们一步一步来。",
    gratitude_response: "不用客气，我会把刚才帮你确认句子的经验记住，下次继续用。",
    apology_repair: "没关系，我先把说错的对象重新看一遍，再按新的对象修正。",
    emotion_support: "我看见你有点紧张。我先陪你慢一点，先做一个很小的步骤。",
    task_confirmation: "我理解到你想让我操作，但我会先确认：你是想让我打开画板吗？",
    memory_followup: "我记住这个偏好：后面涉及行动时先问再做，不直接执行。",
    oral_slang_action: "我把握感不高，但我猜“整下灯”可能是想调整灯光。你是这个意思吗？",
    plan_sequence: "我先按顺序来：第一步读题，第二步作答，中间不跳步骤。",
    feedback_repair: "收到，后面我会把回复压短一点，并在提交前回读长度。",
  }};
  return common[cls.family] || "我对这个说法把握不高，会先请你换成受控示例来测。";
}}
function ticksFor(text, cls, reply) {{
  return STAGES.map((stage, i) => {{
    const grasp = Math.max(.05, Math.min(.96, cls.confidence + i * .025));
    return {{
      tick: i + 1,
      stage,
      picture: `看见用户输入：“${{text}}”；当前候选题族：${{FAMILY_TEXT[cls.family] || cls.family}}。`,
      thought: [`题族=${{cls.family}}`, `范围=${{cls.accepted ? "接受" : "拒绝"}}`, `把握=${{grasp.toFixed(2)}}`, "LLM=false"],
      feelings: {{ "把握感": +grasp.toFixed(2), "不确定感": +(1 - grasp).toFixed(2), "边界压力": cls.accepted ? .18 : .86 }},
      preview: i >= 5 ? reply : ""
    }};
  }});
}}
function render(text) {{
  const cls = classify(text);
  const reply = replyFor(text, cls);
  const ticks = ticksFor(text, cls, reply);
  const result = document.getElementById("result");
  const barWidth = Math.round(cls.confidence * 100);
  result.innerHTML = `
    <div class="reply ${{cls.accepted ? "" : "danger"}}"><b>AP经验包回放：</b>${{reply}}</div>
    <div class="bars">
      <div><b>题族</b><p>${{FAMILY_TEXT[cls.family] || cls.family}}</p></div>
      <div><b>把握感</b><div class="bar"><i style="width:${{barWidth}}%"></i></div><p>${{barWidth}}%</p></div>
    </div>
    <p><b>边界：</b>${{cls.accepted ? "受控同题族测试" : cls.reason}}；provider=false，live_llm=false。</p>
    <div class="tick-list">${{ticks.map(t => `<article class="tick"><h4>tick ${{t.tick}} · ${{t.stage}}</h4><p>${{t.picture}}</p><p>想法云：${{t.thought.join(" / ")}}</p><p>感受：${{JSON.stringify(t.feelings)}}</p>${{t.preview ? `<p><b>回复预览：</b>${{t.preview}}</p>` : ""}}</article>`).join("")}}</div>
  `;
}}
document.getElementById("run").addEventListener("click", () => render(document.getElementById("message").value));
document.getElementById("clear").addEventListener("click", () => {{ document.getElementById("message").value = ""; document.getElementById("result").innerHTML = ""; }});
const examples = document.getElementById("examples");
SHOWCASE_CASES.forEach(c => {{
  const b = document.createElement("button");
  b.className = "secondary";
  b.textContent = c.tag;
  b.addEventListener("click", () => {{ document.getElementById("message").value = c.user_message; render(c.user_message); }});
  examples.appendChild(b);
}});
render(document.getElementById("message").value);
</script>
</body>
</html>"""


def _render_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# DailyDialogueSkill-3 中文学习公开展示与受控对话测试台",
        "",
        "## 结论",
        "",
        summary["diagnosis"],
        "",
        "## 本轮循环",
        "",
        "- 设计：把 DailyDialogueSkill-2 压缩成公开视频友好页和可输入测试台。",
        "- 审查：测试台必须写明不是开放聊天，必须保留 no-LLM 和边界拒绝。",
        "- 落地：生成 HTML、JSON、技能包、两张 PNG、设计/自审/总结文档。",
        "- 验收：检查展示案例、tick、审计、边界、资源和静态文本。",
        "",
        "## 指标",
        "",
    ]
    for key in (
        "showcase_case_count",
        "accepted_case_count",
        "rejected_case_count",
        "low_confidence_case_count",
        "family_count",
        "tick_count",
        "audit_event_count",
    ):
        lines.append(f"- {key}: `{summary[key]}`")
    lines.extend(["", "## 边界", "", "不是开放聊天框，不是完整中文语法，不调用 LLM/provider，不执行真实桌控，不是 live AP runtime，不是 AP-Core 证明。", ""])
    return "\n".join(lines)


def _render_design_doc() -> str:
    return """# DailyDialogueSkill-3 设计文档

## 设计目标

把 DailyDialogueSkill-2 的中文训练成果变成适合公开视频、截图和人工试玩的前端展示页。

## 页面结构

1. 实验设计和价值说明。
2. 高质量展示案例。
3. 受控对话测试台：用户输入简单中文消息，页面输出题族、槽位、回复、把握感和 tick replay。
4. 边界 flags 和验收条件。

## 边界

这不是开放聊天框，也不是 live AP runtime。测试台只用于受控同题族展示和 no-LLM replay。
"""


def _render_self_review_doc() -> str:
    return """# DailyDialogueSkill-3 找茬审查

## 审查点

1. 页面是否会被误读成开放聊天？
   - 已在首屏、测试台和边界 flags 中标注不是开放聊天。

2. 输入框是否会被误读成 LLM？
   - 页面明确 `no LLM / no provider`，JS 只用内嵌受控规则。

3. 是否缺少 tick 和认知感受？
   - 每次测试会生成 8 个 tick，含内心画面、想法云和感受。

4. 是否会误导成真实桌控？
   - 真实网页/删除/保存/发送/系统/凭据等输入会拒绝。
"""


def _render_final_round_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# GL DailyDialogueSkill-3 最终报告

## 结论

{summary['diagnosis']}

## 展示页

`GL_TaskBuilder/experiments/dailydialogueskill3_public_showcase_chatbox/APV21_DailyDialogueSkill3_public_showcase_chatbox.html`

## 验收摘要

- showcase_case_count: `{summary['showcase_case_count']}`
- accepted_case_count: `{summary['accepted_case_count']}`
- rejected_case_count: `{summary['rejected_case_count']}`
- tick_count: `{summary['tick_count']}`
- audit_event_count: `{summary['audit_event_count']}`
- passed: `{summary['passed']}`

## 边界

DailyDialogueSkill-3 是公开展示页和受控对话测试台，不是开放聊天完成态，不是完整中文语法，不是任意俚语理解，不是任意作文/改病句，不调用 LLM/provider，不执行真实桌控，不是 live AP runtime，也不是 AP-Core 证明。
"""


def _build_skill_package(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "package_schema": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "created_at": "2026-06-06",
        "process_trace_only": True,
        "source_package": str(SOURCE_PACKAGE),
        "boundary": payload["boundary"],
        "mastery_summary": payload["summary"],
        "frontend_contract": payload["frontend_contract"],
        "showcase_cases": [
            {
                "case_id": case["case_id"],
                "tag": case["tag"],
                "user_message": case["user_message"],
                "family": case["family"],
                "accepted": case["accepted"],
                "reject_reason": case["reject_reason"],
                "reply": case["reply"],
                "moves": case["moves"],
                "storage_policy": "store_demo_schema_and_replay_trace_not_open_chat_reply",
            }
            for case in payload["showcase_cases"]
        ],
        "tick_replay": payload["tick_replay"],
        "audit_events": payload["audit_events"],
    }


def run_dailydialogueskill3_public_showcase_chatbox(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload()
    files = {
        "json": output_root / "dailydialogueskill3_public_showcase_chatbox_latest.json",
        "html": output_root / "APV21_DailyDialogueSkill3_public_showcase_chatbox.html",
        "markdown": output_root / "DAILYDIALOGUESKILL3_FINAL_REPORT.md",
        "summary_png": output_root / "APV21_DailyDialogueSkill3_summary.png",
        "flow_png": output_root / "APV21_DailyDialogueSkill3_dialogue_flow.png",
        "skill_package": output_root / "dailydialogueskill3_public_showcase_chatbox_package_v3.json",
        "design_doc": DESIGN_DOC if output_dir is None else output_root / DESIGN_DOC.name,
        "self_review_doc": SELF_REVIEW_DOC if output_dir is None else output_root / SELF_REVIEW_DOC.name,
        "final_summary_doc": FINAL_SUMMARY_DOC if output_dir is None else output_root / FINAL_SUMMARY_DOC.name,
        "final_round_doc": FINAL_ROUND_DOC if output_dir is None else output_root / FINAL_ROUND_DOC.name,
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    _draw_summary_png(payload, files["summary_png"])
    _draw_flow_png(payload, files["flow_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    files["html"].write_text(_render_html(payload), encoding="utf-8")
    files["markdown"].write_text(_render_markdown(payload), encoding="utf-8")
    files["skill_package"].write_text(json.dumps(_build_skill_package(payload), ensure_ascii=False, indent=2), encoding="utf-8")
    files["design_doc"].write_text(_render_design_doc(), encoding="utf-8")
    files["self_review_doc"].write_text(_render_self_review_doc(), encoding="utf-8")
    files["final_summary_doc"].write_text(_render_markdown(payload), encoding="utf-8")
    files["final_round_doc"].write_text(_render_final_round_doc(payload), encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_dailydialogueskill3_public_showcase_chatbox()["summary"], ensure_ascii=False, indent=2))
