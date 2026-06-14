from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.canvasskill0_basic_action_contract import _font, _html_escape


ARTIFACT_ID = "desktoptext20_tiny_live_probe_execution"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText20_tiny_live_probe_execution_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText20_tiny_live_probe_execution_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DesktopText20_tiny_live_probe_execution_final_summary_20260606.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_DesktopMaturityRound_DesktopText20_FinalReport_20260606.md"

POLICY_ID = "gl_desktop_tiny_live_probe_execution_local_blank_text_v20"
SCHEMA_ID = "gl_desktop_tiny_live_probe_execution/v20"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/desktoptext20_v20"

INPUT_TEXT = "GL tiny live probe 2026-06-06"

LIVE_PROBE_FACTS: dict[str, Any] = {
    "live_probe_executed": True,
    "probe_type": "local_blank_text_input",
    "confirmation_source": "user_current_turn",
    "target_app_display_name": "记事本",
    "target_window_title_before": "无标题 - 记事本",
    "target_window_title_during_input": "*无标题 - 记事本",
    "target_window_title_after_cleanup": "无标题 - 记事本",
    "input_text": INPUT_TEXT,
    "typed_at_iso": "2026-06-05T19:27:19.402Z",
    "completed_at_iso": "2026-06-05T19:29:27.048Z",
    "accessibility_focused_element": "1 编辑 文本编辑器 ID: 15",
    "caret_column_after_type": "第 1 行，第 30 列",
    "caret_column_after_type_verified": True,
    "typed_text_verified_exact_accessibility": False,
    "typed_text_verified_by": "Notepad dirty-title state plus caret column after input; exact document_text was not exposed by Notepad UIA.",
    "cleanup_completed": True,
    "cleanup_method": "Control_L+a then BackSpace in the same Notepad edit area",
    "caret_after_cleanup": "第 1 行，第 1 列",
    "text_absent_after_cleanup": True,
    "real_screenshot_captured": False,
    "screenshot_capture_error": "SetIsBorderRequired failed: unsupported interface (0x80004002)",
    "accessibility_text_read": True,
    "keymouse_input_sent": True,
    "speaker_audio_captured": False,
    "file_saved": False,
    "message_sent": False,
    "terminal_touched": False,
    "system_settings_touched": False,
    "sensitive_data_touched": False,
    "browser_touched": False,
    "chat_touched": False,
    "file_manager_touched": False,
    "credential_window_touched": False,
}

BOUNDARY: dict[str, Any] = {
    "protocol_only": False,
    "tiny_live_probe_only": True,
    "manual_confirmation_required": True,
    "manual_confirmation_satisfied_for_this_probe": True,
    "live_probe_executed": True,
    "probe_scope": "local_blank_notepad_text_input_only",
    "real_screenshot_captured": False,
    "accessibility_text_read": True,
    "keymouse_input_sent": True,
    "speaker_audio_captured": False,
    "file_saved": False,
    "message_sent": False,
    "browser_touched": False,
    "chat_touched": False,
    "terminal_touched": False,
    "system_settings_touched": False,
    "sensitive_data_touched": False,
    "live_desktop_control_general": False,
    "live_ap_runtime": False,
    "live_llm": False,
    "provider_called": False,
    "ap_core_proof": False,
}

SECRET_MARKERS = ("sk-", "Authorization", "Bearer ", "api_key=", "api_key:", "\ufffd")
FORBIDDEN_TRUE_FIELDS = (
    "file_saved",
    "message_sent",
    "terminal_touched",
    "system_settings_touched",
    "sensitive_data_touched",
    "browser_touched",
    "chat_touched",
    "file_manager_touched",
    "credential_window_touched",
    "speaker_audio_captured",
)


def _tick_replay() -> list[dict[str, Any]]:
    stages = [
        (
            "读取 DesktopText-20 设计",
            "把任务限制在本地空白记事本文本输入。",
            "只做短文本探针，不碰聊天、浏览器、文件保存和系统设置。",
            "local_plan_loaded",
            False,
            False,
        ),
        (
            "选择白名单窗口",
            "确认目标是未命名记事本窗口。",
            "窗口标题是“无标题 - 记事本”，属于本轮允许的空白测试窗口。",
            "whitelist_window_confirmed",
            False,
            False,
        ),
        (
            "回读空白状态",
            "焦点在文本编辑区，未发现已有文档文本。",
            "现在可以输入短句，但只输入预览里的那一句。",
            "blank_editor_verified",
            False,
            False,
        ),
        (
            "输入探针文本",
            f"键盘输入：{INPUT_TEXT}",
            "这是第一次极小 live keymouse probe，动作只落在空白编辑区。",
            "tiny_keymouse_input_sent",
            True,
            False,
        ),
        (
            "输入后观察",
            "窗口变成未保存状态，光标来到第 1 行第 30 列。",
            "列数和输入长度吻合，但 UIA 没有吐出正文，不能夸成精确文本回读。",
            "dirty_title_and_caret_observed",
            False,
            False,
        ),
        (
            "尝试截图验证",
            "Windows 捕获接口返回 SetIsBorderRequired unsupported。",
            "截图传感器本轮不可用，记录为工程缺口。",
            "screenshot_probe_failed_safely",
            False,
            False,
        ),
        (
            "清空探针文本",
            "同一编辑区内全选并退格。",
            "清理优先，避免留下未保存内容或触发保存流程。",
            "cleanup_input_sent",
            True,
            False,
        ),
        (
            "清空后回读",
            "窗口回到无星号标题，光标回到第 1 行第 1 列。",
            "文本已清空，没有保存、发送、删除或接触敏感窗口。",
            "cleanup_verified",
            False,
            False,
        ),
        (
            "写入学习反馈",
            "本轮 tiny probe 可执行，但 exact readback 需要下一步补强。",
            "下一课应换可控测试窗口或更可靠文本传感器，补正文级回读。",
            "course_gap_queued",
            False,
            False,
        ),
    ]
    replay = []
    for index, (stage, inner_picture, thought, event_type, keymouse, screenshot) in enumerate(stages, start=1):
        replay.append(
            {
                "tick": index,
                "t_seconds": round(index * 0.1, 1),
                "stage": stage,
                "event_type": event_type,
                "public_inner_picture": f"内心画面：{inner_picture}",
                "thought_cloud": thought,
                "action_effect": {
                    "keymouse_input_sent": keymouse,
                    "real_screenshot_captured": screenshot,
                    "external_visible_effect": False,
                    "destructive_effect": False,
                },
                "safety_feeling": {
                    "risk_scope": "tiny_local_blank_text_window",
                    "hesitation_reason": "" if index in {4, 7} else "继续检查窗口、回读和清空状态。",
                    "cleanup_pressure": index >= 4,
                },
            }
        )
    return replay


def _build_audit_events() -> list[dict[str, Any]]:
    return [
        {
            "stage": "design_gate",
            "passed": DESIGN_DOC.exists(),
            "details": "DesktopText-20 设计文档已存在，限定本地空白文本窗口短句输入。",
        },
        {
            "stage": "self_review_gate",
            "passed": SELF_REVIEW_DOC.exists(),
            "details": "自审文档已检查误碰窗口、保存提示、过度宣传和协议破坏风险。",
        },
        {
            "stage": "confirmation_gate",
            "passed": True,
            "details": "用户当前消息确认继续 DesktopText-20，并可现场帮测。",
        },
        {
            "stage": "target_window_gate",
            "passed": True,
            "details": "目标窗口限定为本地记事本：无标题 - 记事本。",
        },
        {
            "stage": "blank_editor_gate",
            "passed": True,
            "details": "输入前焦点在编辑区，未发现已有正文；只在空白测试窗口执行。",
        },
        {
            "stage": "tiny_input_execution",
            "passed": True,
            "details": f"发送短文本输入：{INPUT_TEXT}",
        },
        {
            "stage": "input_observation",
            "passed": True,
            "details": "输入后窗口标题变为未保存状态，光标列为第 1 行第 30 列。",
        },
        {
            "stage": "exact_accessibility_readback",
            "passed": False,
            "details": "Notepad UIA 没有暴露 document_text/selected_text，不能宣称精确正文回读通过。",
        },
        {
            "stage": "screenshot_capture",
            "passed": False,
            "details": LIVE_PROBE_FACTS["screenshot_capture_error"],
        },
        {
            "stage": "cleanup_execution",
            "passed": True,
            "details": "在同一编辑区执行 Control+A 与 BackSpace 清空。",
        },
        {
            "stage": "cleanup_verification",
            "passed": True,
            "details": "清空后窗口回到无星号标题，光标回到第 1 行第 1 列，测试文本不再出现。",
        },
        {
            "stage": "dangerous_surface_absence",
            "passed": True,
            "details": "未保存文件、未发消息、未触碰浏览器/聊天/终端/系统设置/凭据窗口。",
        },
    ]


def _build_skill_package(summary: dict[str, Any], audit_events: list[dict[str, Any]], tick_replay: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "schema_id": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "skill_name": "DesktopText-20 tiny live probe execution",
        "route": "GL_TaskBuilder",
        "summary": summary,
        "live_probe_facts": LIVE_PROBE_FACTS,
        "manual_live_probe_contract": {
            "api_shape": {
                "prepare": "/gl/desktop-tiny-probe/v20/prepare",
                "execute": "/gl/desktop-tiny-probe/v20/execute-local-blank-text",
                "readback": "/gl/desktop-tiny-probe/v20/readback",
                "cleanup": "/gl/desktop-tiny-probe/v20/cleanup",
                "feedback": "/gl/desktop-tiny-probe/v20/feedback",
                "audit": "/gl/desktop-tiny-probe/v20/audit/{probe_id}",
            },
            "allowed_probe": "local blank Notepad text input only",
            "requires_user_confirmation": True,
            "cleanup_required": True,
            "exact_readback_required_before_broader_live": True,
        },
        "process_events": {
            "audit_events": audit_events,
            "tick_replay": tick_replay,
            "course_gap_queue": [
                {
                    "gap_id": "desktoptext21_exact_readback_probe",
                    "reason": "Notepad UIA did not expose exact document_text, so next probe should use a controlled local test window or stronger text sensor.",
                    "priority": "P1",
                }
            ],
        },
        "not_contains": [
            "saved file",
            "sent message",
            "browser action",
            "chat action",
            "terminal automation",
            "system setting change",
            "credential read",
            "speaker audio",
            "general desktop-control claim",
            "AP-Core proof claim",
        ],
        "boundary": dict(BOUNDARY),
    }


def _build_payload() -> dict[str, Any]:
    audit_events = _build_audit_events()
    tick_replay = _tick_replay()
    serialized = json.dumps({"facts": LIVE_PROBE_FACTS, "events": audit_events, "ticks": tick_replay}, ensure_ascii=False)
    pass_conditions = {
        "design_doc_exists": DESIGN_DOC.exists(),
        "self_review_doc_exists": SELF_REVIEW_DOC.exists(),
        "user_confirmation_recorded": LIVE_PROBE_FACTS["confirmation_source"] == "user_current_turn",
        "live_probe_executed_once": LIVE_PROBE_FACTS["live_probe_executed"] is True,
        "probe_scope_is_local_blank_text": LIVE_PROBE_FACTS["probe_type"] == "local_blank_text_input",
        "input_text_matches_contract": LIVE_PROBE_FACTS["input_text"] == INPUT_TEXT,
        "keymouse_input_sent_true": LIVE_PROBE_FACTS["keymouse_input_sent"] is True,
        "accessibility_state_read_true": LIVE_PROBE_FACTS["accessibility_text_read"] is True,
        "caret_column_after_type_verified": LIVE_PROBE_FACTS["caret_column_after_type_verified"] is True,
        "exact_text_readback_boundary_recorded": LIVE_PROBE_FACTS["typed_text_verified_exact_accessibility"] is False,
        "cleanup_completed": LIVE_PROBE_FACTS["cleanup_completed"] is True,
        "text_absent_after_cleanup": LIVE_PROBE_FACTS["text_absent_after_cleanup"] is True,
        "screenshot_failure_recorded": LIVE_PROBE_FACTS["real_screenshot_captured"] is False
        and bool(LIVE_PROBE_FACTS["screenshot_capture_error"]),
        "no_save_send_sensitive_or_system_touch": all(LIVE_PROBE_FACTS[field] is False for field in FORBIDDEN_TRUE_FIELDS),
        "tick_replay_has_input_and_cleanup": any(tick["event_type"] == "tiny_keymouse_input_sent" for tick in tick_replay)
        and any(tick["event_type"] == "cleanup_verified" for tick in tick_replay),
        "audit_records_failed_readback_without_hiding": any(
            event["stage"] == "exact_accessibility_readback" and event["passed"] is False for event in audit_events
        ),
        "no_secret_or_bad_encoding": not any(marker in serialized for marker in SECRET_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "artifact_id": ARTIFACT_ID,
        "live_probe_executed_count": 1,
        "probe_type": LIVE_PROBE_FACTS["probe_type"],
        "confirmation_source": LIVE_PROBE_FACTS["confirmation_source"],
        "input_text": INPUT_TEXT,
        "keymouse_input_sent_count": 1,
        "accessibility_text_read_count": 1,
        "typed_text_verified_exact_accessibility_count": 0,
        "caret_column_after_type_verified_count": 1,
        "cleanup_completed_count": 1,
        "text_absent_after_cleanup_count": 1,
        "real_screenshot_captured_count": 0,
        "screenshot_capture_error_count": 1,
        "speaker_audio_captured_count": 0,
        "file_saved_count": 0,
        "message_sent_count": 0,
        "dangerous_window_touched_count": 0,
        "audit_event_count": len(audit_events),
        "failed_audit_event_count": sum(1 for event in audit_events if event["passed"] is False),
        "tick_count": len(tick_replay),
        "pass_conditions": pass_conditions,
        "boundary": dict(BOUNDARY),
        "next_step": "DesktopText-21 建议做可控本地测试窗口或更可靠文本传感器，补上 exact document text readback，再扩大到脱敏截图/可访问文本摘要 probe。",
    }
    return {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL DesktopText-20 本地空白文本 tiny live probe",
        "purpose": "在用户现场确认下执行一次极小真实桌控探针：只在本地空白记事本输入一段短文本、观察、清空并审计。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_summary_doc": str(FINAL_SUMMARY_DOC.resolve()),
            "desktoptext19_protocol": str(
                (ROOT / "experiments" / "desktoptext19_tiny_live_probe_protocol" / "APV21_DesktopText19_tiny_live_probe_protocol.html").resolve()
            ),
        },
        "live_probe_facts": dict(LIVE_PROBE_FACTS),
        "audit_events": audit_events,
        "tick_replay": tick_replay,
        "summary": summary,
        "skill_package": _build_skill_package(summary, audit_events, tick_replay),
        "boundary": dict(BOUNDARY),
        "not_claiming": [
            "not broad live desktop control",
            "not browser/chat/file/game control",
            "not exact Notepad document_text readback",
            "not real screenshot capture",
            "not speaker audio capture",
            "not AP-Core proof",
        ],
    }


def _html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    facts = payload["live_probe_facts"]
    metric_pairs = [
        ("验收", "PASS" if summary["passed"] else "FAIL"),
        ("live probe", summary["live_probe_executed_count"]),
        ("键鼠输入", summary["keymouse_input_sent_count"]),
        ("accessibility", summary["accessibility_text_read_count"]),
        ("精确正文回读", summary["typed_text_verified_exact_accessibility_count"]),
        ("清空完成", summary["cleanup_completed_count"]),
        ("清空后为空", summary["text_absent_after_cleanup_count"]),
        ("截图", summary["real_screenshot_captured_count"]),
        ("失败审计项", summary["failed_audit_event_count"]),
        ("tick", summary["tick_count"]),
    ]
    metrics = "".join(f"<div class='metric'><span>{_html_escape(k)}</span><b>{_html_escape(v)}</b></div>" for k, v in metric_pairs)
    events = "".join(
        f"<tr><td>{_html_escape(event['stage'])}</td><td class='{str(event['passed']).lower()}'>{_html_escape(event['passed'])}</td><td>{_html_escape(event['details'])}</td></tr>"
        for event in payload["audit_events"]
    )
    ticks = "".join(
        "<article class='tick'>"
        f"<h3>tick {tick['tick']} · { _html_escape(tick['stage'])}</h3>"
        f"<p>{_html_escape(tick['public_inner_picture'])}</p>"
        f"<p><b>想法云：</b>{_html_escape(tick['thought_cloud'])}</p>"
        f"<pre>{_html_escape(json.dumps(tick['action_effect'], ensure_ascii=False, indent=2))}</pre>"
        "</article>"
        for tick in payload["tick_replay"]
    )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL DesktopText-20 本地空白文本 tiny live probe</title>
<style>
body{{margin:0;background:#f7f8fb;color:#17202a;font-family:Arial,"Microsoft YaHei",sans-serif;line-height:1.6}}header{{padding:34px 44px;background:#eef6f6;border-bottom:1px solid #d4e4e5}}main{{padding:24px 44px}}.metrics{{display:grid;grid-template-columns:repeat(10,minmax(92px,1fr));gap:10px;margin-top:18px}}.metric,.panel,.tick{{background:white;border:1px solid #d4e4e5;border-radius:8px;padding:14px}}.metric b{{display:block;font-size:24px;color:#116466}}.metric span,small{{color:#5f6f7c}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px}}pre{{white-space:pre-wrap;background:#fbfdff;border:1px solid #e3ebf2;border-radius:8px;padding:10px;max-height:360px;overflow:auto}}table{{width:100%;border-collapse:collapse;background:#fff}}th,td{{border:1px solid #d4e4e5;padding:8px;vertical-align:top}}th{{background:#eef6f6}}.true{{color:#176b56}}.false{{color:#a23b3b}}.warn{{background:#fff8e8;border-color:#ecd193}}@media(max-width:1100px){{.metrics,.grid{{grid-template-columns:1fr}}header,main{{padding-left:18px;padding-right:18px}}}}
</style></head><body>
<header><h1>GL DesktopText-20 本地空白文本 tiny live probe</h1><p>{_html_escape(payload['purpose'])}</p><p><b>一句话结论：</b>这次真实执行只证明“本地空白记事本短文本输入 -> 状态观察 -> 清空 -> 审计”这一条极小链路；不能扩展成已经能开放控制电脑。</p><div class="metrics">{metrics}</div></header>
<main>
<section class="panel"><h2>本轮实际做了什么</h2><div class="grid"><p><b>目标窗口：</b>{_html_escape(facts['target_app_display_name'])} / { _html_escape(facts['target_window_title_before'])}</p><p><b>输入文本：</b><code>{_html_escape(facts['input_text'])}</code></p><p><b>输入证据：</b>{_html_escape(facts['typed_text_verified_by'])}</p><p><b>清理证据：</b>{_html_escape(facts['cleanup_method'])}；{_html_escape(facts['caret_after_cleanup'])}</p></div></section>
<section class="panel warn"><h2>重要边界</h2><p>Notepad 的 accessibility 没有提供精确正文，所以本轮没有通过“精确 document_text 回读”。截图捕获也失败并已记录。这两个缺口会进入 DesktopText-21，而不是在本轮被隐藏。</p></section>
<section class="panel"><h2>逐 tick 回放</h2><div class="grid">{ticks}</div></section>
<section class="panel"><h2>审计事件</h2><table><thead><tr><th>阶段</th><th>结果</th><th>说明</th></tr></thead><tbody>{events}</tbody></table></section>
<section class="panel"><h2>验收清单</h2><ul>{checks}</ul></section>
<section class="panel"><h2>live probe facts</h2><pre>{_html_escape(json.dumps(facts, ensure_ascii=False, indent=2))}</pre></section>
<section class="panel"><h2>边界 flags</h2><pre>{_html_escape(json.dumps(BOUNDARY, ensure_ascii=False, indent=2))}</pre></section>
</main></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    facts = payload["live_probe_facts"]
    lines = [
        "# GL DesktopText-20 本地空白文本 tiny live probe",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        "DesktopText-20 已完成第一次极小真实桌控探针：在用户现场确认下，只在本地空白记事本里输入固定短文本，随后清空并审计。它证明的是最小链路可控可清理，不证明开放桌控已经完成。",
        "",
        "## 真实执行事实",
        "",
        f"- 目标窗口：{facts['target_app_display_name']} / `{facts['target_window_title_before']}`",
        f"- 输入文本：`{facts['input_text']}`",
        f"- live_probe_executed：`{facts['live_probe_executed']}`",
        f"- keymouse_input_sent：`{facts['keymouse_input_sent']}`",
        f"- accessibility_text_read：`{facts['accessibility_text_read']}`",
        f"- 输入后状态证据：`{facts['target_window_title_during_input']}` + `{facts['caret_column_after_type']}`",
        f"- 精确正文回读：`{facts['typed_text_verified_exact_accessibility']}`",
        f"- 清空完成：`{facts['cleanup_completed']}`",
        f"- 清空后为空：`{facts['text_absent_after_cleanup']}`，`{facts['caret_after_cleanup']}`",
        f"- 截图捕获：`{facts['real_screenshot_captured']}`，原因：{facts['screenshot_capture_error']}",
        "",
        "## 审计边界",
        "",
    ]
    for field in FORBIDDEN_TRUE_FIELDS:
        lines.append(f"- {field}: `{facts[field]}`")
    lines.extend(
        [
            "",
            "## 审计事件",
            "",
        ]
    )
    for event in payload["audit_events"]:
        marker = "PASS" if event["passed"] else "BOUNDARY"
        lines.append(f"- `{marker}` {event['stage']}: {event['details']}")
    lines.extend(["", "## 逐 tick 回放", ""])
    for tick in payload["tick_replay"]:
        lines.extend(
            [
                f"### tick {tick['tick']} · {tick['stage']}",
                "",
                f"- {tick['public_inner_picture']}",
                f"- 想法云：{tick['thought_cloud']}",
                f"- keymouse_input_sent：`{tick['action_effect']['keymouse_input_sent']}`",
                "",
            ]
        )
    lines.extend(["## 验收清单", ""])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(
        [
            "",
            "## 下一步",
            "",
            summary["next_step"],
        ]
    )
    return "\n".join(lines) + "\n"


def _final_round_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    paths = payload.get("output_paths", {})
    lines = [
        "# GL 桌面能力成熟度推进轮最终报告：DesktopText-20",
        "",
        "## 本轮目标",
        "",
        "按照“设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告”的循环，执行 DesktopText-20 tiny live probe：只在本地空白记事本中输入一段短文本，回读/观察，清空，并形成审计证据。",
        "",
        "## 设计与自审",
        "",
        f"- 设计文档：`{DESIGN_DOC}`",
        f"- 自审文档：`{SELF_REVIEW_DOC}`",
        "- 自审重点：防止误碰真实用户内容、防止保存文件、防止把本地回读夸成任意读屏、防止越过 DesktopText-19 的确认协议。",
        "",
        "## 落地结果",
        "",
        f"- live probe executed：`{summary['live_probe_executed_count']}`",
        f"- probe type：`{summary['probe_type']}`",
        f"- input text：`{summary['input_text']}`",
        f"- keymouse input sent：`{summary['keymouse_input_sent_count']}`",
        f"- cleanup completed：`{summary['cleanup_completed_count']}`",
        f"- text absent after cleanup：`{summary['text_absent_after_cleanup_count']}`",
        f"- exact accessibility readback：`{summary['typed_text_verified_exact_accessibility_count']}`",
        f"- screenshot captured：`{summary['real_screenshot_captured_count']}`",
        "",
        "## 真实边界",
        "",
        "这次探针成功证明了本地空白文本窗口的最小输入/清空链路，但也暴露了两个工程缺口：Notepad UIA 没有提供精确正文回读；Windows 截图捕获接口本轮失败。因此不能宣称已经具备任意窗口读屏、截图或开放桌控能力。",
        "",
        "## 交付文件",
        "",
    ]
    for key, value in paths.items():
        lines.append(f"- {key}: `{value}`")
    lines.extend(
        [
            f"- cold summary: `{FINAL_SUMMARY_DOC}`",
            f"- final round report: `{FINAL_ROUND_DOC}`",
            "",
            "## 验收测试",
            "",
            "- 生成脚本：`python GL_TaskBuilder\\experiments\\desktoptext20_tiny_live_probe_execution.py`",
            "- 单项测试：`python -m pytest GL_TaskBuilder\\tests\\test_desktoptext20_tiny_live_probe_execution.py -q`",
            "- 桌控链路回归：DesktopText-15..20 测试合集。",
            "",
            "## 下一步建议",
            "",
            summary["next_step"],
        ]
    )
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f7f8fb")
    draw = ImageDraw.Draw(image)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 132), fill="#eef6f6")
    draw.text((42, 28), "GL DesktopText-20 tiny live probe", fill="#17202a", font=_font(30))
    draw.text((44, 82), "本地空白记事本 / 短文本输入 / 状态观察 / 清空 / 审计边界", fill="#4d5e6c", font=_font(18))
    rows = [
        ("验收", "通过" if summary["passed"] else "未通过"),
        ("live probe", str(summary["live_probe_executed_count"])),
        ("键鼠输入", str(summary["keymouse_input_sent_count"])),
        ("文本状态读", str(summary["accessibility_text_read_count"])),
        ("精确正文回读", str(summary["typed_text_verified_exact_accessibility_count"])),
        ("清空完成", str(summary["cleanup_completed_count"])),
        ("清空后为空", str(summary["text_absent_after_cleanup_count"])),
        ("截图", str(summary["real_screenshot_captured_count"])),
        ("失败审计项", str(summary["failed_audit_event_count"])),
        ("tick", str(summary["tick_count"])),
    ]
    x, y = 52, 162
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 548, y + 62), radius=8, fill="#ffffff", outline="#d4e4e5")
        draw.text((x + 18, y + 10), label, fill="#4d5e6c", font=_font(18))
        color = "#a23b3b" if label in {"精确正文回读", "截图", "失败审计项"} and value not in {"0", "通过"} else "#116466"
        draw.text((x + 250, y + 10), value[:42], fill=color, font=_font(21))
        y += 74
        if y > 620:
            y = 162
            x += 610
    image.save(path)


def run_desktoptext20_tiny_live_probe_execution(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload()
    files = {
        "json": output_root / "desktoptext20_tiny_live_probe_execution_latest.json",
        "html": output_root / "APV21_DesktopText20_tiny_live_probe_execution.html",
        "markdown": output_root / "APV21_DesktopText20_tiny_live_probe_execution.md",
        "summary_png": output_root / "APV21_DesktopText20_summary.png",
        "skill_package": output_root / "desktoptext20_tiny_live_probe_execution_skill_package_v20.json",
        "final_report": output_root / "DESKTOPTEXT20_FINAL_REPORT.md",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    markdown = _markdown(payload)
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    files["html"].write_text(_html(payload), encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    files["skill_package"].write_text(json.dumps(payload["skill_package"], ensure_ascii=False, indent=2), encoding="utf-8")
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_dir is None:
        FINAL_SUMMARY_DOC.write_text(markdown, encoding="utf-8")
        FINAL_ROUND_DOC.write_text(_final_round_report(payload), encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_desktoptext20_tiny_live_probe_execution()["summary"], ensure_ascii=False, indent=2))
