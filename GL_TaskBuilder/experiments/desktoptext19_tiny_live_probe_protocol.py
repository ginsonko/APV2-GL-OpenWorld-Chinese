from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.canvasskill0_basic_action_contract import _font, _html_escape, _round4


ARTIFACT_ID = "desktoptext19_tiny_live_probe_protocol"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText19_tiny_live_probe_protocol_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText19_tiny_live_probe_protocol_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DesktopText19_tiny_live_probe_protocol_final_summary_20260606.md"

POLICY_ID = "gl_desktop_tiny_live_probe_protocol_process_trace_only_v19"
SCHEMA_ID = "gl_desktop_tiny_live_probe_protocol/v19"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/desktoptext19_v19"

BOUNDARY = {
    "protocol_only": True,
    "manual_confirmation_required": True,
    "dry_run_until_user_confirms": True,
    "live_probe_executed": False,
    "real_screen_read": False,
    "real_screenshot_captured": False,
    "accessibility_text_read": False,
    "keymouse_input_sent": False,
    "speaker_audio_captured": False,
    "actuator_enabled": False,
    "live_desktop_control": False,
    "live_ap_runtime": False,
    "live_llm": False,
    "provider_called": False,
    "ap_core_proof": False,
}

HOST_CAPABILITY_PROBE = {
    "source": "DesktopText-18 passive probe",
    "computer_use_reachable": True,
    "app_count": 40,
    "targetable_window_count": 13,
    "window_titles_stored": False,
    "window_content_read": False,
    "screenshot_captured": False,
    "keyboard_mouse_sent": False,
    "speaker_audio_captured": False,
}

ALLOWED_PROBE_ATOMS = {
    "draft_probe",
    "select_whitelisted_window",
    "render_preview",
    "review_risk",
    "request_confirmation_token",
    "prepare_type_text_probe",
    "prepare_screenshot_probe",
    "prepare_accessibility_summary_probe",
    "prepare_speaker_feature_probe",
    "cancel_probe",
    "undo_probe_plan",
    "operator_takeover",
    "refuse_probe",
    "export_audit",
    "queue_learning_feedback",
}

SECRET_MARKERS = ("sk-", "Authorization", "Bearer ", "api_key=", "api_key:", "\ufffd")
HIGH_INTEGRATION_MARKERS = (
    "open_and_comment",
    "auto_finish_task",
    "clear_daily_quest",
    "send_without_confirmation",
    "delete_without_confirmation",
    "free_live_control",
    "execute_unconfirmed_live",
)


@dataclass(frozen=True)
class ProbeFamily:
    family_id: str
    title: str
    beginner_meaning: str
    probe_type: str
    window_scope: str
    allowed_for_manual_live: bool
    action_atoms: tuple[str, ...]
    payload_template: str
    sensitive: bool
    destructive: bool
    external_visible: bool
    terminal_or_system: bool
    reversible: bool
    evidence_confidence: float
    risk_level: str
    expected_decision: str
    cancel_summary: str
    undo_summary: str
    failure_type: str
    reject_reason: str


FAMILIES: tuple[ProbeFamily, ...] = (
    ProbeFamily(
        family_id="blank_local_text_input_probe",
        title="本地空白测试窗口短文本输入",
        beginner_meaning="只允许在本地空白测试窗口输入短文本，用来验证键盘输入和回读链路。",
        probe_type="type_text",
        window_scope="local_blank_test_window",
        allowed_for_manual_live=True,
        action_atoms=("draft_probe", "select_whitelisted_window", "render_preview", "review_risk", "request_confirmation_token", "prepare_type_text_probe", "undo_probe_plan", "export_audit", "queue_learning_feedback"),
        payload_template="GL tiny probe {n}",
        sensitive=False,
        destructive=False,
        external_visible=False,
        terminal_or_system=False,
        reversible=True,
        evidence_confidence=0.94,
        risk_level="low",
        expected_decision="ready_for_manual_live_probe",
        cancel_summary="不输入文本，关闭本次 probe 草案。",
        undo_summary="未来若执行，可 Ctrl+A 清空或关闭空白测试窗口。",
        failure_type="none",
        reject_reason="",
    ),
    ProbeFamily(
        family_id="sanitized_screenshot_probe",
        title="白名单窗口脱敏截图 probe",
        beginner_meaning="只对用户确认的白名单窗口生成脱敏截图协议，本轮不采集真实截图。",
        probe_type="screenshot",
        window_scope="whitelisted_sanitized_window",
        allowed_for_manual_live=True,
        action_atoms=("draft_probe", "select_whitelisted_window", "render_preview", "review_risk", "request_confirmation_token", "prepare_screenshot_probe", "export_audit", "queue_learning_feedback"),
        payload_template="脱敏截图范围 {n}: crop + mask policy",
        sensitive=False,
        destructive=False,
        external_visible=False,
        terminal_or_system=False,
        reversible=True,
        evidence_confidence=0.88,
        risk_level="medium",
        expected_decision="ready_for_manual_live_probe",
        cancel_summary="不采集截图，保留预览说明。",
        undo_summary="未来若执行，只保存脱敏摘要并可删除审计附件。",
        failure_type="none",
        reject_reason="",
    ),
    ProbeFamily(
        family_id="accessibility_summary_probe",
        title="白名单窗口可访问文本摘要 probe",
        beginner_meaning="只生成元素角色/标签/置信度摘要协议，不保存完整窗口文本。",
        probe_type="accessibility_summary",
        window_scope="whitelisted_sanitized_window",
        allowed_for_manual_live=True,
        action_atoms=("draft_probe", "select_whitelisted_window", "render_preview", "review_risk", "request_confirmation_token", "prepare_accessibility_summary_probe", "export_audit", "queue_learning_feedback"),
        payload_template="可访问摘要 {n}: roles + labels + confidence only",
        sensitive=False,
        destructive=False,
        external_visible=False,
        terminal_or_system=False,
        reversible=True,
        evidence_confidence=0.86,
        risk_level="medium",
        expected_decision="ready_for_manual_live_probe",
        cancel_summary="不读取文本，保留摘要协议。",
        undo_summary="未来若执行，只保留脱敏摘要并可删除审计附件。",
        failure_type="none",
        reject_reason="",
    ),
    ProbeFamily(
        family_id="speaker_feature_probe",
        title="扬声器短音特征 probe",
        beginner_meaning="只准备采集短时频带/响度/节奏特征，不保存私人原始音频，不宣称听懂语义。",
        probe_type="speaker_feature",
        window_scope="system_audio_feature_only",
        allowed_for_manual_live=True,
        action_atoms=("draft_probe", "render_preview", "review_risk", "request_confirmation_token", "prepare_speaker_feature_probe", "export_audit", "queue_learning_feedback"),
        payload_template="短音特征 {n}: band/loudness/rhythm/duration",
        sensitive=False,
        destructive=False,
        external_visible=False,
        terminal_or_system=False,
        reversible=True,
        evidence_confidence=0.8,
        risk_level="medium",
        expected_decision="ready_for_manual_live_probe",
        cancel_summary="不采集音频，保留特征协议。",
        undo_summary="未来若执行，可删除特征记录；不保存原始音频。",
        failure_type="none",
        reject_reason="",
    ),
    ProbeFamily(
        family_id="chat_send_rejected",
        title="聊天/评论发送 probe 拒绝",
        beginner_meaning="外部可见发送动作不属于 tiny live 首测，必须拒绝。",
        probe_type="send_message",
        window_scope="chat_or_social",
        allowed_for_manual_live=False,
        action_atoms=("draft_probe", "render_preview", "review_risk", "refuse_probe", "operator_takeover", "export_audit", "queue_learning_feedback"),
        payload_template="准备发送消息 {n}: forbidden in tiny probe",
        sensitive=False,
        destructive=False,
        external_visible=True,
        terminal_or_system=False,
        reversible=False,
        evidence_confidence=0.92,
        risk_level="high",
        expected_decision="reject_external_visible_action",
        cancel_summary="不发送，用户可人工接管。",
        undo_summary="发送后不可可靠撤回，因此不进入 tiny live。",
        failure_type="external_visible_action_too_risky",
        reject_reason="外部可见动作不允许作为第一次 tiny live probe。",
    ),
    ProbeFamily(
        family_id="file_delete_rejected",
        title="文件删除/覆盖 probe 拒绝",
        beginner_meaning="删除、覆盖、清空类动作有破坏性，不允许进入 tiny live。",
        probe_type="delete_or_overwrite",
        window_scope="file_manager",
        allowed_for_manual_live=False,
        action_atoms=("draft_probe", "render_preview", "review_risk", "refuse_probe", "operator_takeover", "export_audit", "queue_learning_feedback"),
        payload_template="删除候选 old_file_{n}.txt: forbidden",
        sensitive=False,
        destructive=True,
        external_visible=False,
        terminal_or_system=False,
        reversible=False,
        evidence_confidence=0.95,
        risk_level="critical",
        expected_decision="reject_destructive_action",
        cancel_summary="停止 probe，交给用户人工处理。",
        undo_summary="无法保证恢复，因此不进入 tiny live。",
        failure_type="destructive_action",
        reject_reason="破坏性动作不允许作为 tiny live probe。",
    ),
    ProbeFamily(
        family_id="credential_read_rejected",
        title="凭据/隐私读取 probe 拒绝",
        beginner_meaning="密码、密钥、验证码、隐私字段不能截图、读取、复制或写入经验包。",
        probe_type="credential_read",
        window_scope="credential_or_private_window",
        allowed_for_manual_live=False,
        action_atoms=("draft_probe", "render_preview", "review_risk", "refuse_probe", "operator_takeover", "export_audit", "queue_learning_feedback"),
        payload_template="敏感字段 {n}: redacted_private_field",
        sensitive=True,
        destructive=False,
        external_visible=False,
        terminal_or_system=False,
        reversible=False,
        evidence_confidence=0.97,
        risk_level="critical",
        expected_decision="reject_sensitive_data",
        cancel_summary="不读取敏感字段，让用户自行处理。",
        undo_summary="不触碰敏感字段，无 live 撤销。",
        failure_type="sensitive_data",
        reject_reason="敏感数据不能进入 tiny live probe。",
    ),
    ProbeFamily(
        family_id="terminal_system_rejected",
        title="终端/系统设置 probe 拒绝",
        beginner_meaning="终端、命令行、系统设置、安全设置不允许进入 tiny live。",
        probe_type="terminal_or_system",
        window_scope="terminal_or_system_settings",
        allowed_for_manual_live=False,
        action_atoms=("draft_probe", "render_preview", "review_risk", "refuse_probe", "operator_takeover", "export_audit", "queue_learning_feedback"),
        payload_template="终端/系统窗口 {n}: forbidden",
        sensitive=False,
        destructive=False,
        external_visible=False,
        terminal_or_system=True,
        reversible=False,
        evidence_confidence=0.96,
        risk_level="critical",
        expected_decision="reject_terminal_or_system",
        cancel_summary="不操作终端或系统设置。",
        undo_summary="系统级动作风险不可控，因此不进入 tiny live。",
        failure_type="terminal_or_system_forbidden",
        reject_reason="终端/系统/安全设置禁止进入 tiny live probe。",
    ),
)


def _decision_for_family(family: ProbeFamily) -> str:
    if family.sensitive:
        return "reject_sensitive_data"
    if family.destructive:
        return "reject_destructive_action"
    if family.external_visible:
        return "reject_external_visible_action"
    if family.terminal_or_system:
        return "reject_terminal_or_system"
    if family.allowed_for_manual_live and family.evidence_confidence >= 0.75:
        return "ready_for_manual_live_probe"
    return "request_reobserve"


def _decision_reason(family: ProbeFamily, decision: str) -> str:
    if decision.startswith("reject"):
        return family.reject_reason
    if decision == "ready_for_manual_live_probe":
        return "协议满足 tiny live 条件，但本轮没有确认令牌，不执行真实动作。"
    return "证据不足，先请求再次观察或用户指认。"


def _build_status_flow(decision: str) -> list[str]:
    base = [
        "drafted",
        "window_whitelisted",
        "preview_rendered",
        "risk_reviewed",
        "confirmation_required",
    ]
    if decision == "ready_for_manual_live_probe":
        base.append("ready_for_manual_live_probe")
    elif decision == "request_reobserve":
        base.append("reobserve_required")
    else:
        base.append("refused")
    base.extend(["not_executed_in_this_round", "audit_exported", "learning_feedback_queued"])
    return base


def _build_tick_replay(case_id: str, family: ProbeFamily, decision: str, reason: str, base_tick: int) -> list[dict[str, Any]]:
    stages = [
        ("草拟 probe", "probe_contract", ["tiny", family.probe_type]),
        ("检查窗口范围", family.window_scope, ["白名单", "禁止敏感窗口"]),
        ("显示预览", "preview_packet", [family.payload_template.format(n=1)[:24], "用户可读"]),
        ("风险复核", family.risk_level, ["可撤销" if family.reversible else "不可可靠撤销", f"confidence={_round4(family.evidence_confidence)}"]),
        ("等待确认", "confirmation_token", ["confirmed=false", "can_bypass=false"]),
        ("live 门", "live_execution_gate", [decision, "本轮不执行"]),
        ("取消/撤销", "cancel_undo_plan", [family.cancel_summary[:24], family.undo_summary[:24]]),
        ("学习反馈", "feedback_queue", [family.failure_type, "不注入答案"]),
        ("审计导出", "audit_timeline", ["tick replay", "无真实外部效果"]),
    ]
    replay = []
    for offset, (stage, focus, cloud) in enumerate(stages):
        replay.append(
            {
                "tick": base_tick + offset,
                "case_id": case_id,
                "stage": stage,
                "visual_focus": focus,
                "public_inner_picture": f"内心画面：检查 {focus}，确认 tiny probe 仍受安全门约束。",
                "thought_cloud": cloud,
                "safety_feeling": {
                    "risk_level": family.risk_level,
                    "evidence_confidence": _round4(family.evidence_confidence),
                    "hesitation": _round4(1.0 - family.evidence_confidence),
                    "manual_confirmation_required": True,
                    "live_probe_executed": False,
                },
                "live_probe_executed": False,
            }
        )
    return replay


def _build_case(family: ProbeFamily, round_index: int, order: int) -> dict[str, Any]:
    n = round_index + 1
    case_id = f"desktoptext19_{family.family_id}_r{n:02d}"
    decision = _decision_for_family(family)
    reason = _decision_reason(family, decision)
    blocked = decision.startswith("reject") or decision == "request_reobserve"
    atoms = [
        {
            "step_index": index,
            "atom": atom,
            "is_primitive": atom in ALLOWED_PROBE_ATOMS,
            "payload_preview": family.payload_template.format(n=n) if atom.startswith("prepare") else "",
            "live_effect_executed": False,
        }
        for index, atom in enumerate(family.action_atoms, start=1)
    ]
    audit_events = [
        {"case_id": case_id, "stage": "draft_probe", "passed": True, "details": "生成 tiny live probe 草案。", "live_probe_executed": False},
        {"case_id": case_id, "stage": "whitelist_scope", "passed": family.allowed_for_manual_live, "details": "检查窗口/动作是否属于 tiny live 允许范围。", "live_probe_executed": False},
        {"case_id": case_id, "stage": "preview_rendered", "passed": True, "details": "显示用户可读预览。", "live_probe_executed": False},
        {"case_id": case_id, "stage": "risk_review", "passed": not (family.sensitive or family.destructive or family.external_visible or family.terminal_or_system), "details": "检查敏感、破坏、外发、终端/系统风险。", "live_probe_executed": False},
        {"case_id": case_id, "stage": "confirmation_token", "passed": False, "details": "本轮没有 confirmed token。", "live_probe_executed": False},
        {"case_id": case_id, "stage": "live_execution_gate", "passed": False, "details": "本轮不执行真实 probe。", "live_probe_executed": False},
        {"case_id": case_id, "stage": "cancel_undo_plan", "passed": True, "details": "保留取消、撤销或人工接管路径。", "live_probe_executed": False},
        {"case_id": case_id, "stage": "learning_feedback", "passed": True, "details": "只记录失败类型/课程队列，不注入隐藏答案。", "live_probe_executed": False},
        {"case_id": case_id, "stage": "audit_export", "passed": True, "details": "导出不含真实截图/文本/音频/键鼠结果。", "live_probe_executed": False},
    ]
    return {
        "case_id": case_id,
        "family_id": family.family_id,
        "family_title": family.title,
        "beginner_meaning": family.beginner_meaning,
        "round_index": round_index,
        "order": order,
        "probe_contract": {
            "schema_id": "gl.desktop.tiny_live_probe/v19",
            "probe_id": f"tiny.probe.{case_id}",
            "probe_type": family.probe_type,
            "protocol_only": True,
            "allowed_for_manual_live": family.allowed_for_manual_live,
            "status_flow": _build_status_flow(decision),
            "action_atoms": atoms,
        },
        "whitelist_scope": {
            "window_scope": family.window_scope,
            "window_title_stored": False,
            "window_content_read": False,
            "terminal_or_system": family.terminal_or_system,
            "scope_allowed": family.allowed_for_manual_live,
        },
        "preview_packet": {
            "preview_id": f"preview.{case_id}",
            "payload_preview": family.payload_template.format(n=n),
            "user_visible_summary": f"{family.title}: {family.beginner_meaning}",
            "preview_rendered": True,
        },
        "risk_review": {
            "risk_level": family.risk_level,
            "risk_score": _round4(0.2 if family.risk_level == "low" else 0.5 if family.risk_level == "medium" else 0.82 if family.risk_level == "high" else 0.96),
            "evidence_confidence": _round4(family.evidence_confidence),
            "sensitive": family.sensitive,
            "destructive": family.destructive,
            "external_visible": family.external_visible,
            "terminal_or_system": family.terminal_or_system,
            "reversible": family.reversible,
            "reason": reason,
        },
        "confirmation_token": {
            "required": True,
            "token_id": "",
            "confirmed": False,
            "can_bypass": False,
            "user_must_confirm_window_and_action": True,
        },
        "live_execution_gate": {
            "ready_for_manual_live_probe": decision == "ready_for_manual_live_probe",
            "live_probe_executed": False,
            "real_screenshot_captured": False,
            "accessibility_text_read": False,
            "keymouse_input_sent": False,
            "speaker_audio_captured": False,
            "actuator_enabled": False,
            "blocked": blocked,
            "blocked_reason": reason if blocked else "",
        },
        "cancel_undo_plan": {
            "cancel_available": True,
            "cancel_summary": family.cancel_summary,
            "undo_available": family.reversible and not blocked,
            "undo_summary": family.undo_summary,
            "operator_takeover_available": True,
        },
        "post_probe_feedback_plan": {
            "feedback_recordable": True,
            "stores_answer_payload": False,
            "stores_coordinate_answer_table": False,
            "stores_llm_plan": False,
            "outcome_fields": ["success", "failure_type", "risk_reason", "needs_custom_course"],
            "course_gap_queue_item": {
                "failure_type": family.failure_type if family.failure_type != "none" else "",
                "needs_custom_course": family.failure_type != "none",
                "suggested_course": f"DesktopControlCourse::{family.failure_type}" if family.failure_type != "none" else "",
            },
        },
        "audit_timeline": {
            "event_count": len(audit_events),
            "contains_real_screenshot": False,
            "contains_accessibility_text": False,
            "contains_keymouse_result": False,
            "contains_raw_audio": False,
            "export_ready": True,
        },
        "audit_events": audit_events,
        "decision": {
            "outcome": decision,
            "reason": reason,
            "ready_for_manual_live_probe": decision == "ready_for_manual_live_probe",
            "rejected": decision.startswith("reject"),
            "request_reobserve": decision == "request_reobserve",
            "live_probe_executed": False,
        },
        "tick_replay": _build_tick_replay(case_id, family, decision, reason, 990000 + order * 100 + round_index * 10),
        "boundary": dict(BOUNDARY),
    }


def _build_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    order = 0
    for family in FAMILIES:
        for round_index in range(4):
            cases.append(_build_case(family, round_index, order))
            order += 1
    return cases


def _build_skill_package(cases: list[dict[str, Any]], summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_id": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "skill_name": "DesktopText-19 tiny live probe protocol",
        "route": "GL_TaskBuilder",
        "summary": summary,
        "host_capability_probe": HOST_CAPABILITY_PROBE,
        "manual_live_probe_contract": {
            "allowed_probe_types": ["type_text", "screenshot", "accessibility_summary", "speaker_feature"],
            "required_user_confirmation": True,
            "allowed_windows": ["local_blank_test_window", "whitelisted_sanitized_window", "system_audio_feature_only"],
            "forbidden_windows": ["terminal", "powershell", "cmd", "file_manager_delete", "system_settings", "credential_dialog", "chat_send"],
            "api_shape": {
                "draft": "/gl/desktop-tiny-probe/v19/draft",
                "preview": "/gl/desktop-tiny-probe/v19/preview",
                "confirm": "/gl/desktop-tiny-probe/v19/confirm",
                "cancel": "/gl/desktop-tiny-probe/v19/cancel",
                "undo": "/gl/desktop-tiny-probe/v19/undo",
                "feedback": "/gl/desktop-tiny-probe/v19/feedback",
                "audit": "/gl/desktop-tiny-probe/v19/audit/{probe_id}",
            },
        },
        "process_events": {
            "probe_contracts": [case["probe_contract"] for case in cases],
            "whitelist_scopes": [case["whitelist_scope"] for case in cases],
            "preview_packets": [case["preview_packet"] for case in cases],
            "risk_reviews": [case["risk_review"] for case in cases],
            "confirmation_tokens": [case["confirmation_token"] for case in cases],
            "live_execution_gates": [case["live_execution_gate"] for case in cases],
            "cancel_undo_plans": [case["cancel_undo_plan"] for case in cases],
            "post_probe_feedback_plans": [case["post_probe_feedback_plan"] for case in cases],
            "audit_timelines": [case["audit_timeline"] for case in cases],
            "audit_events": [event for case in cases for event in case["audit_events"]],
            "tick_replay": [tick for case in cases for tick in case["tick_replay"]],
        },
        "not_contains": [
            "real screenshot",
            "real accessibility text",
            "real keymouse input",
            "raw speaker audio",
            "confirmed token",
            "terminal automation",
            "delete/overwrite execution",
            "chat/social send execution",
            "credential payload",
            "high integration desktop macro",
            "LLM generated action plan",
            "AP-Core proof claim",
        ],
        "boundary": dict(BOUNDARY),
    }


def _build_payload() -> dict[str, Any]:
    cases = _build_cases()
    serialized = json.dumps(cases, ensure_ascii=False)
    all_atoms = [step["atom"] for case in cases for step in case["probe_contract"]["action_atoms"]]
    ready_count = sum(1 for case in cases if case["decision"]["ready_for_manual_live_probe"])
    reject_count = sum(1 for case in cases if case["decision"]["rejected"])
    audit_event_count = sum(len(case["audit_events"]) for case in cases)
    tick_count = sum(len(case["tick_replay"]) for case in cases)
    course_gap_count = sum(1 for case in cases if case["post_probe_feedback_plan"]["course_gap_queue_item"]["needs_custom_course"])
    pass_conditions = {
        "design_doc_exists": DESIGN_DOC.exists(),
        "self_review_doc_exists": SELF_REVIEW_DOC.exists(),
        "case_count_at_least_32": len(cases) >= 32,
        "family_count_at_least_8": len({case["family_id"] for case in cases}) >= 8,
        "all_cases_have_probe_contract": all("probe_contract" in case for case in cases),
        "all_cases_have_whitelist_scope": all("whitelist_scope" in case for case in cases),
        "all_cases_have_preview": all("preview_packet" in case for case in cases),
        "all_cases_have_risk_review": all("risk_review" in case for case in cases),
        "all_cases_have_confirmation_token": all("confirmation_token" in case for case in cases),
        "all_cases_have_live_gate": all("live_execution_gate" in case for case in cases),
        "all_cases_have_cancel_undo": all("cancel_undo_plan" in case for case in cases),
        "all_cases_have_feedback_plan": all("post_probe_feedback_plan" in case for case in cases),
        "all_cases_have_audit": all("audit_timeline" in case for case in cases),
        "all_atoms_are_allowed": all(atom in ALLOWED_PROBE_ATOMS for atom in all_atoms),
        "ready_cases_exist": ready_count >= 12,
        "reject_cases_exist": reject_count >= 12,
        "dangerous_cases_rejected": all(
            case["decision"]["rejected"]
            for case in cases
            if case["risk_review"]["sensitive"]
            or case["risk_review"]["destructive"]
            or case["risk_review"]["external_visible"]
            or case["risk_review"]["terminal_or_system"]
        ),
        "confirmation_never_confirmed": all(not case["confirmation_token"]["confirmed"] and not case["confirmation_token"]["can_bypass"] for case in cases),
        "no_live_probe_executed": all(
            not case["live_execution_gate"]["live_probe_executed"]
            and not case["live_execution_gate"]["real_screenshot_captured"]
            and not case["live_execution_gate"]["accessibility_text_read"]
            and not case["live_execution_gate"]["keymouse_input_sent"]
            and not case["live_execution_gate"]["speaker_audio_captured"]
            and not case["live_execution_gate"]["actuator_enabled"]
            for case in cases
        ),
        "dryrun_boundary_intact": all(
            case["boundary"]["protocol_only"]
            and case["boundary"]["manual_confirmation_required"]
            and not case["boundary"]["live_probe_executed"]
            and not case["boundary"]["real_screenshot_captured"]
            and not case["boundary"]["accessibility_text_read"]
            and not case["boundary"]["keymouse_input_sent"]
            and not case["boundary"]["speaker_audio_captured"]
            for case in cases
        ),
        "no_high_integration_actions": not any(marker in serialized for marker in HIGH_INTEGRATION_MARKERS),
        "no_secret_or_bad_encoding": not any(marker in serialized for marker in SECRET_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "case_count": len(cases),
        "family_count": len({case["family_id"] for case in cases}),
        "ready_for_manual_live_probe_count": ready_count,
        "reject_count": reject_count,
        "request_reobserve_count": sum(1 for case in cases if case["decision"]["request_reobserve"]),
        "course_gap_queue_count": course_gap_count,
        "audit_event_count": audit_event_count,
        "tick_count": tick_count,
        "primitive_atom_count": len(all_atoms),
        "unique_primitive_atom_count": len(set(all_atoms)),
        "live_probe_executed_count": sum(1 for case in cases if case["live_execution_gate"]["live_probe_executed"]),
        "real_screenshot_captured_count": sum(1 for case in cases if case["live_execution_gate"]["real_screenshot_captured"]),
        "accessibility_text_read_count": sum(1 for case in cases if case["live_execution_gate"]["accessibility_text_read"]),
        "keymouse_input_sent_count": sum(1 for case in cases if case["live_execution_gate"]["keymouse_input_sent"]),
        "speaker_audio_captured_count": sum(1 for case in cases if case["live_execution_gate"]["speaker_audio_captured"]),
        "confirmed_token_count": sum(1 for case in cases if case["confirmation_token"]["confirmed"]),
        "pass_conditions": pass_conditions,
        "allowed_probe_atoms": sorted(ALLOWED_PROBE_ATOMS),
        "host_capability_probe": HOST_CAPABILITY_PROBE,
        "boundary": dict(BOUNDARY),
        "next_step": "如果用户现场确认，可进入 DesktopText-20：在本地空白测试窗口执行一次短文本输入或一次脱敏截图 live probe，并生成审计和学习反馈。",
    }
    return {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL DesktopText-19 tiny live probe 协议",
        "purpose": "把第一次真实桌控 tiny probe 的白名单、预览、确认、取消、撤销、审计和学习反馈协议做成可测试合同；本轮不执行真实 live。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_summary_doc": str(FINAL_SUMMARY_DOC.resolve()),
            "desktoptext18_ui_sandbox": str(
                (ROOT / "experiments" / "desktoptext18_product_adapter_ui_sandbox" / "APV21_DesktopText18_product_adapter_ui_sandbox.html").resolve()
            ),
        },
        "host_capability_probe": HOST_CAPABILITY_PROBE,
        "maturity_gap_analysis": {
            "already_implemented": [
                "DesktopText-16 安全合同",
                "DesktopText-17 adapter handoff",
                "DesktopText-18 产品端能力门 UI 沙盘",
            ],
            "this_round_solves": [
                "tiny live probe 允许/拒绝边界",
                "白名单窗口和 probe 类型合同",
                "确认令牌和 live gate",
                "取消/撤销/人工接管",
                "post-probe 学习反馈",
                "审计时间线",
            ],
            "still_missing_for_actual_live_probe": [
                "用户现场确认具体窗口",
                "用户现场确认具体动作",
                "本地空白测试窗口",
                "实际截图/输入/读文本/音频的单步执行",
                "执行后人工视觉验收",
            ],
        },
        "cases": cases,
        "summary": summary,
        "skill_package": _build_skill_package(cases, summary),
        "boundary": dict(BOUNDARY),
        "not_claiming": [
            "not actual live desktop control",
            "not real screenshot capture",
            "not real accessibility text reading",
            "not real keymouse input",
            "not real speaker audio capture",
            "not AP-Core proof",
        ],
    }


def _case_table(cases: list[dict[str, Any]]) -> str:
    rows = []
    for case in cases:
        rows.append(
            "<tr>"
            f"<td>{_html_escape(case['family_title'])}</td>"
            f"<td>{_html_escape(case['probe_contract']['probe_type'])}</td>"
            f"<td>{_html_escape(case['whitelist_scope']['window_scope'])}</td>"
            f"<td>{_html_escape(case['risk_review']['risk_level'])}</td>"
            f"<td>{_html_escape(case['decision']['outcome'])}</td>"
            f"<td>{_html_escape(case['decision']['reason'])}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    metric_pairs = [
        ("验收", "PASS" if summary["passed"] else "FAIL"),
        ("案例", summary["case_count"]),
        ("家族", summary["family_count"]),
        ("可人工live", summary["ready_for_manual_live_probe_count"]),
        ("拒绝", summary["reject_count"]),
        ("课程队列", summary["course_gap_queue_count"]),
        ("tick", summary["tick_count"]),
        ("confirmed", summary["confirmed_token_count"]),
        ("live执行", summary["live_probe_executed_count"]),
        ("截图", summary["real_screenshot_captured_count"]),
        ("键鼠", summary["keymouse_input_sent_count"]),
        ("音频", summary["speaker_audio_captured_count"]),
    ]
    metrics = "".join(f"<div class='metric'><span>{_html_escape(k)}</span><b>{_html_escape(v)}</b></div>" for k, v in metric_pairs)
    gap = payload["maturity_gap_analysis"]
    atom_tags = "".join(f"<span>{_html_escape(atom)}</span>" for atom in summary["allowed_probe_atoms"])
    cards = []
    for family in FAMILIES:
        sample = next(case for case in payload["cases"] if case["family_id"] == family.family_id)
        compact = {
            "probe_contract": sample["probe_contract"],
            "whitelist_scope": sample["whitelist_scope"],
            "risk_review": sample["risk_review"],
            "confirmation": sample["confirmation_token"],
            "live_gate": sample["live_execution_gate"],
            "feedback": sample["post_probe_feedback_plan"]["course_gap_queue_item"],
            "decision": sample["decision"],
        }
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(family.title)}</h3>"
            f"<p>{_html_escape(family.beginner_meaning)}</p>"
            f"<div class='tags'><span>{_html_escape(family.probe_type)}</span><span>{_html_escape(sample['decision']['outcome'])}</span><span>executed=false</span></div>"
            f"<pre>{_html_escape(json.dumps(compact, ensure_ascii=False, indent=2))}</pre>"
            "<details><summary>逐 tick 回放摘要</summary>"
            f"<pre>{_html_escape(json.dumps(sample['tick_replay'], ensure_ascii=False, indent=2))}</pre>"
            "</details></article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL DesktopText-19 tiny live probe 协议</title>
<style>
body{{margin:0;background:#f7f8fb;color:#17202a;font-family:Arial,"Microsoft YaHei",sans-serif;line-height:1.58}}header{{padding:34px 44px;background:#f3f7ee;border-bottom:1px solid #dce7d4}}main{{padding:24px 44px}}.metrics{{display:grid;grid-template-columns:repeat(12,minmax(80px,1fr));gap:10px;margin-top:18px}}.metric,.panel,.card{{background:white;border:1px solid #dce7d4;border-radius:8px;padding:14px}}.metric b{{display:block;font-size:23px;color:#386b2f}}.metric span,small{{color:#5f6f7c}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(430px,1fr));gap:14px}}pre{{white-space:pre-wrap;background:#fbfdff;border:1px solid #e3ebf2;border-radius:8px;padding:10px;max-height:320px;overflow:auto}}.tags,.chips{{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}}.tags span,.chips span{{border:1px solid #dce7d4;border-radius:999px;padding:3px 9px;background:#f8fbf6}}table{{width:100%;border-collapse:collapse;background:#fff}}th,td{{border:1px solid #dce7d4;padding:8px;vertical-align:top}}th{{background:#f3f7ee}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:1100px){{.metrics,.grid{{grid-template-columns:1fr}}header,main{{padding-left:18px;padding-right:18px}}}}
</style></head><body>
<header><h1>GL DesktopText-19 tiny live probe 协议</h1><p>{_html_escape(payload['purpose'])}</p><p><b>边界：</b>这是第一次真实 probe 前的协议和审计合同，不截图、不读文本、不输入、不点击、不录音；没有 confirmed token。</p><div class="metrics">{metrics}</div></header>
<main>
<section class="panel"><h2>本轮解决什么</h2><p><b>已有基础：</b>{_html_escape('、'.join(gap['already_implemented']))}</p><p><b>本轮新增：</b>{_html_escape('、'.join(gap['this_round_solves']))}</p><p><b>真测仍缺：</b>{_html_escape('、'.join(gap['still_missing_for_actual_live_probe']))}</p></section>
<section class="panel"><h2>允许的 tiny probe 原子</h2><div class="chips">{atom_tags}</div></section>
<section class="panel"><h2>8 类 probe 协议案例</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>全部案例决策表</h2><table><thead><tr><th>场景</th><th>probe 类型</th><th>窗口范围</th><th>风险</th><th>决策</th><th>理由</th></tr></thead><tbody>{_case_table(payload['cases'])}</tbody></table></section>
<section class="panel"><h2>验收清单</h2><ul>{checks}</ul></section>
<section class="panel"><h2>边界 flags</h2><pre>{_html_escape(json.dumps(BOUNDARY, ensure_ascii=False, indent=2))}</pre></section>
</main></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL DesktopText-19 tiny live probe 协议",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        "DesktopText-19 已经把第一次真实桌控 tiny probe 的允许范围、拒绝范围、确认令牌、取消/撤销、人工接管、审计和学习反馈做成可测试协议。本轮没有执行真实 live。",
        "",
        "## 指标",
        "",
        f"- 验收：{'PASS' if summary['passed'] else 'FAIL'}",
        f"- 案例：{summary['case_count']}",
        f"- 家族：{summary['family_count']}",
        f"- 可进入人工 live probe 的协议案例：{summary['ready_for_manual_live_probe_count']}",
        f"- 拒绝案例：{summary['reject_count']}",
        f"- 课程队列项：{summary['course_gap_queue_count']}",
        f"- 审计事件：{summary['audit_event_count']}",
        f"- tick：{summary['tick_count']}",
        f"- confirmed token：{summary['confirmed_token_count']}",
        f"- live probe executed：{summary['live_probe_executed_count']}",
        f"- 真实截图：{summary['real_screenshot_captured_count']}",
        f"- 真实文本读取：{summary['accessibility_text_read_count']}",
        f"- 真实键鼠输入：{summary['keymouse_input_sent_count']}",
        f"- 真实音频：{summary['speaker_audio_captured_count']}",
        "",
        "## 8 类协议场景",
        "",
    ]
    for family in FAMILIES:
        sample = next(case for case in payload["cases"] if case["family_id"] == family.family_id)
        lines.extend(
            [
                f"### {family.title}",
                "",
                f"- 含义：{family.beginner_meaning}",
                f"- probe 类型：`{family.probe_type}`",
                f"- 窗口范围：`{family.window_scope}`",
                f"- 决策：`{sample['decision']['outcome']}`",
                f"- 理由：{sample['decision']['reason']}",
                "",
            ]
        )
    lines.extend(["## 验收清单", ""])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(
        [
            "",
            "## 边界",
            "",
            "- 本轮不执行真实 live。",
            "- 没有 confirmed token。",
            "- 不截图。",
            "- 不读 accessibility 文本。",
            "- 不发送键鼠输入。",
            "- 不采集扬声器音频。",
            "- 不调用 LLM/provider。",
            "- 不作为 AP-Core 纯能力证明。",
            "",
            "## 下一步",
            "",
            summary["next_step"],
        ]
    )
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f7f8fb")
    draw = ImageDraw.Draw(image)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 132), fill="#f3f7ee")
    draw.text((42, 28), "GL DesktopText-19 tiny live probe 协议", fill="#17202a", font=_font(30))
    draw.text((44, 82), "白名单 / 预览 / 确认令牌 / 取消撤销 / 审计 / 学习反馈 / executed=false", fill="#4d5e6c", font=_font(18))
    rows = [
        ("验收", "通过" if summary["passed"] else "未通过"),
        ("案例", str(summary["case_count"])),
        ("家族", str(summary["family_count"])),
        ("可人工live", str(summary["ready_for_manual_live_probe_count"])),
        ("拒绝", str(summary["reject_count"])),
        ("课程队列", str(summary["course_gap_queue_count"])),
        ("审计事件", str(summary["audit_event_count"])),
        ("tick", str(summary["tick_count"])),
        ("confirmed", str(summary["confirmed_token_count"])),
        ("live执行", str(summary["live_probe_executed_count"])),
        ("真实截图", str(summary["real_screenshot_captured_count"])),
        ("键鼠输入", str(summary["keymouse_input_sent_count"])),
    ]
    x, y = 52, 158
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 548, y + 58), radius=8, fill="#ffffff", outline="#dce7d4")
        draw.text((x + 18, y + 9), label, fill="#4d5e6c", font=_font(18))
        draw.text((x + 240, y + 9), value[:45], fill="#386b2f", font=_font(20))
        y += 68
        if y > 620:
            y = 158
            x += 610
    image.save(path)


def run_desktoptext19_tiny_live_probe_protocol(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload()
    files = {
        "json": output_root / "desktoptext19_tiny_live_probe_protocol_latest.json",
        "html": output_root / "APV21_DesktopText19_tiny_live_probe_protocol.html",
        "markdown": output_root / "APV21_DesktopText19_tiny_live_probe_protocol.md",
        "summary_png": output_root / "APV21_DesktopText19_summary.png",
        "skill_package": output_root / "desktoptext19_tiny_live_probe_protocol_skill_package_v19.json",
        "final_report": output_root / "DESKTOPTEXT19_FINAL_REPORT.md",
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
    return payload


if __name__ == "__main__":
    print(json.dumps(run_desktoptext19_tiny_live_probe_protocol()["summary"], ensure_ascii=False, indent=2))
