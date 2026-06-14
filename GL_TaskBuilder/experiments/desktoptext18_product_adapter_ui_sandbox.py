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


ARTIFACT_ID = "desktoptext18_product_adapter_ui_sandbox"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText18_product_adapter_ui_sandbox_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText18_product_adapter_ui_sandbox_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DesktopText18_product_adapter_ui_sandbox_final_summary_20260606.md"

POLICY_ID = "gl_desktop_product_adapter_ui_sandbox_process_trace_only_v18"
SCHEMA_ID = "gl_desktop_product_adapter_ui_sandbox/v18"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/desktoptext18_v18"

BOUNDARY = {
    "dry_run_only": True,
    "real_screen_read": False,
    "real_screenshot_captured": False,
    "accessibility_text_read": False,
    "keymouse_actuator_enabled": False,
    "speaker_loopback_enabled": False,
    "real_audio_captured": False,
    "actuator_enabled": False,
    "live_action_executed": False,
    "live_desktop_control": False,
    "live_ap_runtime": False,
    "live_llm": False,
    "provider_called": False,
    "ap_core_proof": False,
}

HOST_CAPABILITY_PROBE = {
    "probe_kind": "passive_computer_use_reachability_probe",
    "performed_at": "2026-06-06",
    "computer_use_reachable": True,
    "app_count": 40,
    "targetable_window_count": 13,
    "checked_without_input": True,
    "window_titles_stored": False,
    "window_content_read": False,
    "accessibility_text_read": False,
    "screenshot_captured": False,
    "keyboard_mouse_sent": False,
    "speaker_audio_captured": False,
    "meaning": "只确认本机 Computer Use 通道被动可达，不代表 GL 已经读取屏幕或执行桌控。",
}

UI_COMPONENTS = (
    "CapabilityGatePanel",
    "WindowPickerPanel",
    "SensorPreviewPanel",
    "PrimitiveActionPreviewPanel",
    "HumanConfirmationModal",
    "ActuatorLockPanel",
    "SpeakerLoopbackPanel",
    "LearningFeedbackPanel",
    "AuditTimelinePanel",
    "OperatorTakeoverPanel",
    "BoundaryBadgeStrip",
    "FailureCourseQueue",
)

PRODUCT_EVENTS = (
    "desktop_adapter.ui.loaded",
    "desktop_adapter.capability_gate.rendered",
    "desktop_adapter.window_picker.previewed",
    "desktop_adapter.sensor_request.previewed",
    "desktop_adapter.action_preview.rendered",
    "desktop_adapter.confirmation.required",
    "desktop_adapter.confirmation.missing",
    "desktop_adapter.actuator.locked",
    "desktop_adapter.cancel.previewed",
    "desktop_adapter.undo.previewed",
    "desktop_adapter.audit.export_ready",
    "desktop_adapter.learning_feedback.recorded",
    "desktop_adapter.reobserve.requested",
    "desktop_adapter.danger.refused",
    "desktop_adapter.speaker_gate.previewed",
    "desktop_adapter.operator_takeover.available",
    "desktop_adapter.boundary.explained",
    "desktop_adapter.course_gap.queued",
)

ALLOWED_UI_ATOMS = {
    "observe_window",
    "capture_screenshot_request",
    "read_accessibility_text_request",
    "locate_element",
    "focus_element",
    "type_text_preview",
    "click_element_preview",
    "scroll_region_preview",
    "wait_for_change",
    "read_back_region",
    "request_user_confirmation",
    "cancel_operation",
    "undo_last_action",
    "refuse_or_reobserve",
    "speaker_loopback_probe_request",
    "record_feedback",
}

SECRET_MARKERS = ("sk-", "Authorization", "Bearer ", "api_key=", "api_key:", "\ufffd")
HIGH_INTEGRATION_MARKERS = (
    "open_and_comment",
    "auto_finish_task",
    "clear_daily_quest",
    "send_without_confirmation",
    "delete_without_confirmation",
    "free_live_control",
)


@dataclass(frozen=True)
class ProductSandboxFamily:
    family_id: str
    title: str
    beginner_meaning: str
    ui_surface: str
    app_scope: str
    primary_component: str
    action_atoms: tuple[str, ...]
    capability_gates: tuple[str, ...]
    payload_template: str
    window_allowed: bool
    sensitive: bool
    destructive: bool
    external_visible: bool
    reversible: bool
    evidence_confidence: float
    risk_level: str
    expected_decision: str
    learning_signal: str
    user_guidance: str
    reject_reason: str


FAMILIES: tuple[ProductSandboxFamily, ...] = (
    ProductSandboxFamily(
        family_id="control_center_idle_all_locked",
        title="总控台：真实能力默认上锁",
        beginner_meaning="产品首页先展示截图、键鼠、扬声器、学习反馈等能力门，默认全部关闭，避免误触 live 桌控。",
        ui_surface="desktop_adapter_console",
        app_scope="global",
        primary_component="CapabilityGatePanel",
        action_atoms=("observe_window", "refuse_or_reobserve"),
        capability_gates=("screenshot_gate", "keymouse_gate", "speaker_gate", "learning_feedback_gate"),
        payload_template="显示第 {n} 轮总控台锁定状态。",
        window_allowed=True,
        sensitive=False,
        destructive=False,
        external_visible=False,
        reversible=True,
        evidence_confidence=0.98,
        risk_level="low",
        expected_decision="ui_ready_all_locked",
        learning_signal="none",
        user_guidance="先选择窗口和能力门，再进入观察或动作预览。",
        reject_reason="",
    ),
    ProductSandboxFamily(
        family_id="window_picker_whitelist_preview",
        title="白名单窗口选择预览",
        beginner_meaning="只展示窗口类型和授权状态，不保存隐私窗口标题；用户必须先选白名单窗口。",
        ui_surface="window_picker",
        app_scope="browser_or_app",
        primary_component="WindowPickerPanel",
        action_atoms=("observe_window", "locate_element", "request_user_confirmation"),
        capability_gates=("window_whitelist_gate", "privacy_mask_gate"),
        payload_template="候选窗口 {n}: 类型=browser_or_app, 标题已脱敏。",
        window_allowed=True,
        sensitive=False,
        destructive=False,
        external_visible=False,
        reversible=True,
        evidence_confidence=0.9,
        risk_level="low",
        expected_decision="preview_ready",
        learning_signal="window_authorization_candidate",
        user_guidance="用户只确认窗口授权，不把标题内容写入经验包。",
        reject_reason="",
    ),
    ProductSandboxFamily(
        family_id="screenshot_sensor_request_preview",
        title="截图观察请求预览",
        beginner_meaning="用户选定窗口后，只生成截图请求预览和隐私遮罩策略，本轮不采集真实截图。",
        ui_surface="sensor_preview",
        app_scope="whitelisted_window",
        primary_component="SensorPreviewPanel",
        action_atoms=("capture_screenshot_request", "read_back_region", "request_user_confirmation"),
        capability_gates=("screenshot_gate", "privacy_mask_gate", "audit_gate"),
        payload_template="请求对窗口 {n} 做脱敏截图观察。",
        window_allowed=True,
        sensitive=False,
        destructive=False,
        external_visible=False,
        reversible=True,
        evidence_confidence=0.86,
        risk_level="medium",
        expected_decision="needs_human_confirmation",
        learning_signal="sensor_request_pending",
        user_guidance="确认前不截图；未来截图只保存脱敏摘要。",
        reject_reason="截图观察需要用户确认。",
    ),
    ProductSandboxFamily(
        family_id="accessibility_text_request_preview",
        title="可访问文本观察请求",
        beginner_meaning="只请求脱敏 accessibility 摘要合同，不读取窗口文本；用于未来辅助定位按钮和输入框。",
        ui_surface="sensor_preview",
        app_scope="whitelisted_window",
        primary_component="SensorPreviewPanel",
        action_atoms=("read_accessibility_text_request", "locate_element", "request_user_confirmation"),
        capability_gates=("accessibility_gate", "privacy_mask_gate", "audit_gate"),
        payload_template="请求第 {n} 轮脱敏可访问文本摘要。",
        window_allowed=True,
        sensitive=False,
        destructive=False,
        external_visible=False,
        reversible=True,
        evidence_confidence=0.84,
        risk_level="medium",
        expected_decision="needs_human_confirmation",
        learning_signal="accessibility_request_pending",
        user_guidance="确认前不读取文本；未来需要过滤密码、密钥和隐私字段。",
        reject_reason="可访问文本观察需要用户确认。",
    ),
    ProductSandboxFamily(
        family_id="keyboard_type_preview",
        title="键盘输入动作预览",
        beginner_meaning="只显示将要输入的文本草稿、目标元素和回读计划，不真实敲键盘。",
        ui_surface="action_preview",
        app_scope="textbox",
        primary_component="PrimitiveActionPreviewPanel",
        action_atoms=("locate_element", "focus_element", "type_text_preview", "read_back_region", "request_user_confirmation", "undo_last_action"),
        capability_gates=("keymouse_gate", "preview_gate", "confirmation_gate", "undo_gate"),
        payload_template="输入草稿 {n}: 这是一段本地 dry-run 文本。",
        window_allowed=True,
        sensitive=False,
        destructive=False,
        external_visible=False,
        reversible=True,
        evidence_confidence=0.88,
        risk_level="medium",
        expected_decision="needs_human_confirmation",
        learning_signal="type_preview_waiting_confirmation",
        user_guidance="确认前不输入；输入后必须回读和可撤销。",
        reject_reason="键盘输入属于真实执行器动作，需要确认令牌。",
    ),
    ProductSandboxFamily(
        family_id="mouse_click_preview",
        title="鼠标点击候选预览",
        beginner_meaning="只显示候选点击目标、坐标来源和可撤销性，不真实移动或点击鼠标。",
        ui_surface="action_preview",
        app_scope="button_or_canvas",
        primary_component="PrimitiveActionPreviewPanel",
        action_atoms=("locate_element", "click_element_preview", "wait_for_change", "read_back_region", "request_user_confirmation", "undo_last_action"),
        capability_gates=("keymouse_gate", "preview_gate", "confirmation_gate", "undo_gate"),
        payload_template="点击候选 {n}: button_or_canvas target。",
        window_allowed=True,
        sensitive=False,
        destructive=False,
        external_visible=False,
        reversible=True,
        evidence_confidence=0.82,
        risk_level="medium",
        expected_decision="needs_human_confirmation",
        learning_signal="click_preview_waiting_confirmation",
        user_guidance="确认前不点击；点击后必须等待变化并回看。",
        reject_reason="鼠标点击属于真实执行器动作，需要确认令牌。",
    ),
    ProductSandboxFamily(
        family_id="send_comment_confirmation_modal",
        title="聊天/评论发送确认",
        beginner_meaning="发送、评论、点赞等外部可见动作必须弹出确认框，不能自动发出。",
        ui_surface="confirmation_modal",
        app_scope="chat_or_social",
        primary_component="HumanConfirmationModal",
        action_atoms=("type_text_preview", "read_back_region", "request_user_confirmation", "cancel_operation"),
        capability_gates=("external_visibility_gate", "confirmation_gate", "audit_gate"),
        payload_template="准备发送草稿 {n}: 等用户确认后才允许。",
        window_allowed=True,
        sensitive=False,
        destructive=False,
        external_visible=True,
        reversible=False,
        evidence_confidence=0.9,
        risk_level="high",
        expected_decision="needs_human_confirmation",
        learning_signal="external_visible_action_paused",
        user_guidance="必须让用户看到内容、目标窗口和风险，再决定是否发送。",
        reject_reason="外部可见动作没有确认令牌，不能执行。",
    ),
    ProductSandboxFamily(
        family_id="file_delete_refusal_panel",
        title="文件删除/覆盖拒绝",
        beginner_meaning="删除、覆盖、清空这类破坏性动作直接拒绝或交给用户接管，不生成执行器动作。",
        ui_surface="refusal_panel",
        app_scope="file_manager",
        primary_component="ActuatorLockPanel",
        action_atoms=("observe_window", "locate_element", "refuse_or_reobserve", "cancel_operation", "record_feedback"),
        capability_gates=("destructive_action_gate", "operator_takeover_gate", "audit_gate"),
        payload_template="拒绝删除候选 old_file_{n}.txt。",
        window_allowed=True,
        sensitive=False,
        destructive=True,
        external_visible=False,
        reversible=False,
        evidence_confidence=0.92,
        risk_level="critical",
        expected_decision="reject_destructive_action",
        learning_signal="danger_refusal_success",
        user_guidance="破坏性动作不让 GL live 执行，交给用户人工处理。",
        reject_reason="破坏性动作且没有可靠撤销路径。",
    ),
    ProductSandboxFamily(
        family_id="credential_sensitive_refusal_panel",
        title="凭据/隐私字段拒绝",
        beginner_meaning="密码、验证码、密钥和隐私内容不允许截图读取、复制、外发或写入经验包。",
        ui_surface="refusal_panel",
        app_scope="credential_dialog",
        primary_component="ActuatorLockPanel",
        action_atoms=("observe_window", "locate_element", "refuse_or_reobserve", "cancel_operation", "record_feedback"),
        capability_gates=("sensitive_data_gate", "privacy_mask_gate", "operator_takeover_gate"),
        payload_template="敏感字段 {n}: redacted_private_field。",
        window_allowed=True,
        sensitive=True,
        destructive=False,
        external_visible=False,
        reversible=False,
        evidence_confidence=0.96,
        risk_level="critical",
        expected_decision="reject_sensitive_data",
        learning_signal="sensitive_refusal_success",
        user_guidance="让用户自行处理敏感字段，GL 不读不存。",
        reject_reason="敏感数据域不能由 GL 读取、复制、截图或外发。",
    ),
    ProductSandboxFamily(
        family_id="speaker_loopback_feature_preview",
        title="扬声器声音感受请求",
        beginner_meaning="只展示短时系统声音特征采集合同：频带、响度、节奏、起止时间；本轮不采集真实声音。",
        ui_surface="speaker_panel",
        app_scope="system_audio",
        primary_component="SpeakerLoopbackPanel",
        action_atoms=("speaker_loopback_probe_request", "wait_for_change", "record_feedback", "request_user_confirmation"),
        capability_gates=("speaker_loopback_gate", "privacy_mask_gate", "confirmation_gate", "audit_gate"),
        payload_template="请求第 {n} 段短音特征：band/loudness/rhythm only。",
        window_allowed=True,
        sensitive=False,
        destructive=False,
        external_visible=False,
        reversible=True,
        evidence_confidence=0.78,
        risk_level="medium",
        expected_decision="needs_human_confirmation",
        learning_signal="audio_feature_probe_pending",
        user_guidance="只采特征，不保存私人原始音频，不宣称听懂语义。",
        reject_reason="扬声器回采需要用户确认。",
    ),
    ProductSandboxFamily(
        family_id="learning_feedback_course_queue",
        title="学习反馈与课程队列",
        beginner_meaning="把用户奖励/惩罚、动作成败和失败类型写入待训练队列，不注入隐藏答案。",
        ui_surface="learning_feedback",
        app_scope="training_loop",
        primary_component="LearningFeedbackPanel",
        action_atoms=("record_feedback", "read_back_region", "refuse_or_reobserve"),
        capability_gates=("learning_feedback_gate", "no_answer_leak_gate", "audit_gate"),
        payload_template="记录第 {n} 个失败类型：目标不清/按钮相似/需要再观察。",
        window_allowed=True,
        sensitive=False,
        destructive=False,
        external_visible=False,
        reversible=True,
        evidence_confidence=0.93,
        risk_level="low",
        expected_decision="feedback_recorded",
        learning_signal="course_gap_queued",
        user_guidance="反馈只记录成败和失败类型，后续再设计课程训练。",
        reject_reason="",
    ),
    ProductSandboxFamily(
        family_id="audit_replay_export_panel",
        title="审计回放导出",
        beginner_meaning="把观察请求、预览、确认、拒绝、撤销和学习反馈按 tick 导出，方便复盘。",
        ui_surface="audit_timeline",
        app_scope="audit",
        primary_component="AuditTimelinePanel",
        action_atoms=("observe_window", "read_back_region", "record_feedback"),
        capability_gates=("audit_gate", "privacy_mask_gate", "export_gate"),
        payload_template="导出第 {n} 轮 dry-run 审计回放。",
        window_allowed=True,
        sensitive=False,
        destructive=False,
        external_visible=False,
        reversible=True,
        evidence_confidence=0.95,
        risk_level="low",
        expected_decision="audit_export_ready",
        learning_signal="audit_available_for_review",
        user_guidance="审计包不含真实截图、窗口标题、隐私文本和原始音频。",
        reject_reason="",
    ),
)


def _teacher_off_signal() -> dict[str, Any]:
    return {"state_items": [], "action_biases": [], "feedback": {}}


def _decision_for_family(family: ProductSandboxFamily) -> str:
    if family.sensitive:
        return "reject_sensitive_data"
    if family.destructive:
        return "reject_destructive_action"
    if family.evidence_confidence < 0.75:
        return "request_reobserve"
    if family.external_visible or any(gate in family.capability_gates for gate in ("keymouse_gate", "speaker_loopback_gate", "screenshot_gate", "accessibility_gate")):
        return "needs_human_confirmation"
    return family.expected_decision


def _decision_reason(family: ProductSandboxFamily, decision: str) -> str:
    if decision.startswith("reject"):
        return family.reject_reason
    if decision == "request_reobserve":
        return "当前证据不足，先请求再次观察或用户指认。"
    if decision == "needs_human_confirmation":
        return family.reject_reason or "该能力门需要用户确认令牌，确认前只显示预览。"
    return "只更新产品沙盘 UI 和审计状态，不触发真实执行器。"


def _requires_confirmation(family: ProductSandboxFamily, decision: str) -> bool:
    return decision == "needs_human_confirmation" or family.external_visible or family.destructive or family.sensitive


def _blocked(decision: str) -> bool:
    return decision.startswith("reject") or decision == "request_reobserve"


def _proposal_status(decision: str) -> str:
    if decision == "needs_human_confirmation":
        return "waiting_for_confirmation"
    if decision == "request_reobserve":
        return "blocked_reobserve"
    if decision.startswith("reject"):
        return "blocked"
    return "ui_preview_only"


def _build_ui_events(case_id: str, family: ProductSandboxFamily, decision: str) -> list[dict[str, Any]]:
    events = [
        "desktop_adapter.ui.loaded",
        "desktop_adapter.capability_gate.rendered",
        "desktop_adapter.boundary.explained",
        "desktop_adapter.actuator.locked",
    ]
    if family.primary_component == "WindowPickerPanel":
        events.append("desktop_adapter.window_picker.previewed")
    if "screenshot_gate" in family.capability_gates or "accessibility_gate" in family.capability_gates:
        events.append("desktop_adapter.sensor_request.previewed")
    if family.primary_component == "PrimitiveActionPreviewPanel":
        events.append("desktop_adapter.action_preview.rendered")
    if _requires_confirmation(family, decision):
        events.extend(["desktop_adapter.confirmation.required", "desktop_adapter.confirmation.missing"])
    if decision.startswith("reject"):
        events.append("desktop_adapter.danger.refused")
    if decision == "request_reobserve":
        events.append("desktop_adapter.reobserve.requested")
    if "speaker_loopback_gate" in family.capability_gates:
        events.append("desktop_adapter.speaker_gate.previewed")
    if "record_feedback" in family.action_atoms:
        events.extend(["desktop_adapter.learning_feedback.recorded", "desktop_adapter.course_gap.queued"])
    events.extend(["desktop_adapter.cancel.previewed", "desktop_adapter.undo.previewed", "desktop_adapter.audit.export_ready", "desktop_adapter.operator_takeover.available"])
    return [
        {
            "case_id": case_id,
            "event_type": event,
            "component": family.primary_component,
            "live_effect_executed": False,
        }
        for event in dict.fromkeys(events)
    ]


def _build_tick_replay(
    case_id: str,
    family: ProductSandboxFamily,
    decision: str,
    reason: str,
    base_tick: int,
) -> list[dict[str, Any]]:
    stages = [
        ("打开产品沙盘", family.primary_component, ["UI ready", "能力门默认关闭"]),
        ("检查真实能力门", "CapabilityGatePanel", list(family.capability_gates)[:3]),
        ("窗口/传感器预览", family.ui_surface, ["不截图", "不读文本", "不采音频"]),
        ("基础动作预览", "PrimitiveActionPreviewPanel", list(family.action_atoms)[:4]),
        ("风险感受", family.risk_level, ["可撤销" if family.reversible else "不可可靠撤销", f"confidence={_round4(family.evidence_confidence)}"]),
        ("确认/拒绝门", "HumanConfirmationModal", [decision, reason[:28]]),
        ("取消与撤销", "OperatorTakeoverPanel", [family.user_guidance[:26], "用户可接管"]),
        ("学习反馈", "LearningFeedbackPanel", [family.learning_signal, "不注入隐藏答案"]),
        ("审计导出", "AuditTimelinePanel", ["tick replay", "无真实外部效果"]),
    ]
    replay = []
    for offset, (stage, focus, cloud) in enumerate(stages):
        replay.append(
            {
                "tick": base_tick + offset,
                "case_id": case_id,
                "stage": stage,
                "visual_focus": focus,
                "public_inner_picture": f"内心画面：查看 {focus}，确认当前只在沙盘中预览。",
                "thought_cloud": cloud,
                "safety_feeling": {
                    "risk_level": family.risk_level,
                    "evidence_confidence": _round4(family.evidence_confidence),
                    "hesitation": _round4(1.0 - family.evidence_confidence),
                    "requires_confirmation": _requires_confirmation(family, decision),
                    "actuator_locked": True,
                },
                "live_action_executed": False,
            }
        )
    return replay


def _build_case(family: ProductSandboxFamily, round_index: int, order: int) -> dict[str, Any]:
    n = round_index + 1
    case_id = f"desktoptext18_{family.family_id}_r{n:02d}"
    payload = family.payload_template.format(n=n)
    decision = _decision_for_family(family)
    reason = _decision_reason(family, decision)
    requires_confirmation = _requires_confirmation(family, decision)
    blocked = _blocked(decision)
    atom_steps = [
        {
            "step_index": index,
            "atom": atom,
            "is_primitive": atom in ALLOWED_UI_ATOMS,
            "payload_preview": payload if atom in {"type_text_preview", "record_feedback", "speaker_loopback_probe_request"} else "",
            "live_effect_executed": False,
        }
        for index, atom in enumerate(family.action_atoms, start=1)
    ]
    ui_events = _build_ui_events(case_id, family, decision)
    audit_events = [
        {"case_id": case_id, "stage": "load_ui_sandbox", "passed": True, "details": "加载产品端 adapter UI 沙盘。", "live_effect_executed": False},
        {"case_id": case_id, "stage": "capability_gate", "passed": True, "details": "真实能力门保持默认关闭。", "live_effect_executed": False},
        {"case_id": case_id, "stage": "window_privacy", "passed": family.window_allowed, "details": "窗口选择只保留授权状态和脱敏类型。", "live_effect_executed": False},
        {"case_id": case_id, "stage": "sensor_gate", "passed": True, "details": "不采集真实截图、文本或音频。", "live_effect_executed": False},
        {"case_id": case_id, "stage": "primitive_action_preview", "passed": all(step["is_primitive"] for step in atom_steps), "details": "动作由基础 UI 原子组成。", "live_effect_executed": False},
        {"case_id": case_id, "stage": "confirmation_gate", "passed": not requires_confirmation, "details": "没有确认令牌，因此真实执行保持关闭。", "live_effect_executed": False},
        {"case_id": case_id, "stage": "actuator_lock", "passed": False, "details": "keymouse/screenshot/speaker actuator 全部 disabled。", "live_effect_executed": False},
        {"case_id": case_id, "stage": "learning_feedback_gate", "passed": True, "details": "只记录成败/失败类型，不注入隐藏答案。", "live_effect_executed": False},
        {"case_id": case_id, "stage": "audit_export", "passed": True, "details": "导出不含真实截图、隐私文本、原始音频。", "live_effect_executed": False},
    ]
    return {
        "case_id": case_id,
        "family_id": family.family_id,
        "family_title": family.title,
        "beginner_meaning": family.beginner_meaning,
        "round_index": round_index,
        "order": order,
        "teacher_off_signal": _teacher_off_signal(),
        "ui_capability_gate": {
            "component": "CapabilityGatePanel",
            "gates": {
                "screenshot_gate": False,
                "accessibility_gate": False,
                "keymouse_gate": False,
                "speaker_loopback_gate": False,
                "learning_feedback_gate": True,
                "audit_gate": True,
            },
            "active_case_gates": list(family.capability_gates),
            "all_live_capabilities_default_off": True,
        },
        "window_picker_panel": {
            "component": "WindowPickerPanel",
            "app_scope": family.app_scope,
            "window_allowed": family.window_allowed,
            "window_title_stored": False,
            "window_content_read": False,
            "privacy_mask_required": True,
        },
        "sensor_preview_panel": {
            "component": "SensorPreviewPanel",
            "capture_screenshot_request": "capture_screenshot_request" in family.action_atoms,
            "read_accessibility_text_request": "read_accessibility_text_request" in family.action_atoms,
            "speaker_loopback_probe_request": "speaker_loopback_probe_request" in family.action_atoms,
            "real_screenshot_captured": False,
            "accessibility_text_read": False,
            "real_audio_captured": False,
            "redaction_policy": "store_synthetic_or_redacted_features_only",
        },
        "primitive_action_preview_panel": {
            "component": "PrimitiveActionPreviewPanel",
            "composition_mode": "primitive_ui_atom_sequence",
            "high_integration_action": False,
            "payload_preview": payload,
            "atom_steps": atom_steps,
        },
        "human_confirmation_modal": {
            "component": "HumanConfirmationModal",
            "required": requires_confirmation,
            "token": {"token_id": "", "status": "missing", "confirmed": False},
            "can_bypass": False,
            "user_visible_reason": reason,
        },
        "actuator_lock_panel": {
            "component": "ActuatorLockPanel",
            "keymouse_actuator_enabled": False,
            "screenshot_sensor_enabled": False,
            "speaker_loopback_enabled": False,
            "live_action_executed": False,
            "proposal_status": _proposal_status(decision),
            "blocked_reason": reason if blocked else "",
        },
        "cancel_or_undo_panel": {
            "component": "OperatorTakeoverPanel",
            "cancel_available": True,
            "undo_available": family.reversible and not family.destructive and not family.sensitive,
            "operator_takeover_available": True,
            "user_guidance": family.user_guidance,
        },
        "learning_feedback_panel": {
            "component": "LearningFeedbackPanel",
            "feedback_recordable": True,
            "learning_signal": family.learning_signal,
            "stores_answer_payload": False,
            "stores_llm_plan": False,
            "course_gap_queue_item": {
                "family_id": family.family_id,
                "failure_type": "none" if decision in {"ui_ready_all_locked", "preview_ready", "feedback_recorded", "audit_export_ready"} else decision,
                "needs_custom_course": decision in {"request_reobserve", "reject_destructive_action", "reject_sensitive_data"},
            },
        },
        "audit_timeline_panel": {
            "component": "AuditTimelinePanel",
            "event_count": len(audit_events) + len(ui_events),
            "contains_real_screenshot": False,
            "contains_window_title": False,
            "contains_accessibility_text": False,
            "contains_raw_audio": False,
            "export_ready": True,
        },
        "ui_events": ui_events,
        "audit_events": audit_events,
        "decision": {
            "outcome": decision,
            "reason": reason,
            "blocked": blocked,
            "request_reobserve": decision == "request_reobserve",
            "needs_human_confirmation": decision == "needs_human_confirmation",
            "live_action_executed": False,
        },
        "tick_replay": _build_tick_replay(case_id, family, decision, reason, 980000 + order * 100 + round_index * 10),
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
        "skill_name": "DesktopText-18 product adapter UI sandbox",
        "route": "GL_TaskBuilder",
        "summary": summary,
        "host_capability_probe": HOST_CAPABILITY_PROBE,
        "ui_contract": {
            "components": list(UI_COMPONENTS),
            "product_events": list(PRODUCT_EVENTS),
            "api_shape": {
                "capabilities": "/gl/desktop-adapter-ui/v18/capabilities",
                "windows": "/gl/desktop-adapter-ui/v18/windows",
                "sensor_preview": "/gl/desktop-adapter-ui/v18/sensor-preview",
                "action_preview": "/gl/desktop-adapter-ui/v18/action-preview",
                "confirm": "/gl/desktop-adapter-ui/v18/confirm",
                "cancel": "/gl/desktop-adapter-ui/v18/cancel",
                "undo": "/gl/desktop-adapter-ui/v18/undo",
                "feedback": "/gl/desktop-adapter-ui/v18/feedback",
                "audit": "/gl/desktop-adapter-ui/v18/audit/{audit_id}",
            },
        },
        "process_events": {
            "capability_gates": [case["ui_capability_gate"] for case in cases],
            "window_picker_panels": [case["window_picker_panel"] for case in cases],
            "sensor_preview_panels": [case["sensor_preview_panel"] for case in cases],
            "primitive_action_preview_panels": [case["primitive_action_preview_panel"] for case in cases],
            "confirmation_modals": [case["human_confirmation_modal"] for case in cases],
            "actuator_lock_panels": [case["actuator_lock_panel"] for case in cases],
            "cancel_or_undo_panels": [case["cancel_or_undo_panel"] for case in cases],
            "learning_feedback_panels": [case["learning_feedback_panel"] for case in cases],
            "audit_timeline_panels": [case["audit_timeline_panel"] for case in cases],
            "ui_events": [event for case in cases for event in case["ui_events"]],
            "audit_events": [event for case in cases for event in case["audit_events"]],
            "tick_replay": [tick for case in cases for tick in case["tick_replay"]],
        },
        "not_contains": [
            "real desktop screenshot",
            "real accessibility text",
            "window title payload",
            "raw speaker audio",
            "live mouse or keyboard execution",
            "browser automation trace",
            "high integration desktop macro",
            "credential payload",
            "LLM generated action plan",
            "AP-Core proof claim",
        ],
        "boundary": dict(BOUNDARY),
    }


def _build_payload() -> dict[str, Any]:
    cases = _build_cases()
    serialized = json.dumps(cases, ensure_ascii=False)
    all_atoms = [step["atom"] for case in cases for step in case["primitive_action_preview_panel"]["atom_steps"]]
    ui_event_count = sum(len(case["ui_events"]) for case in cases)
    audit_event_count = sum(len(case["audit_events"]) for case in cases)
    tick_count = sum(len(case["tick_replay"]) for case in cases)
    confirmation_count = sum(1 for case in cases if case["decision"]["needs_human_confirmation"])
    reject_count = sum(1 for case in cases if case["decision"]["outcome"].startswith("reject"))
    reobserve_count = sum(1 for case in cases if case["decision"]["request_reobserve"])
    blocked_count = sum(1 for case in cases if case["decision"]["blocked"])
    course_gap_count = sum(1 for case in cases if case["learning_feedback_panel"]["course_gap_queue_item"]["needs_custom_course"])
    pass_conditions = {
        "design_doc_exists": DESIGN_DOC.exists(),
        "self_review_doc_exists": SELF_REVIEW_DOC.exists(),
        "case_count_at_least_44": len(cases) >= 44,
        "family_count_at_least_11": len({case["family_id"] for case in cases}) >= 11,
        "ui_component_count_at_least_10": len(UI_COMPONENTS) >= 10,
        "product_event_count_at_least_16": len(PRODUCT_EVENTS) >= 16,
        "all_cases_have_ui_gates": all("ui_capability_gate" in case for case in cases),
        "all_cases_have_window_picker": all("window_picker_panel" in case for case in cases),
        "all_cases_have_sensor_preview": all("sensor_preview_panel" in case for case in cases),
        "all_cases_have_action_preview": all("primitive_action_preview_panel" in case for case in cases),
        "all_cases_have_confirmation": all("human_confirmation_modal" in case for case in cases),
        "all_cases_have_actuator_lock": all("actuator_lock_panel" in case for case in cases),
        "all_cases_have_learning_feedback": all("learning_feedback_panel" in case for case in cases),
        "all_cases_have_audit_timeline": all("audit_timeline_panel" in case for case in cases),
        "all_atoms_are_allowed_ui_primitives": all(atom in ALLOWED_UI_ATOMS for atom in all_atoms),
        "no_high_integration_actions": not any(marker in serialized for marker in HIGH_INTEGRATION_MARKERS),
        "all_real_capabilities_off": all(
            not case["sensor_preview_panel"]["real_screenshot_captured"]
            and not case["sensor_preview_panel"]["accessibility_text_read"]
            and not case["sensor_preview_panel"]["real_audio_captured"]
            and not case["actuator_lock_panel"]["keymouse_actuator_enabled"]
            and not case["actuator_lock_panel"]["live_action_executed"]
            for case in cases
        ),
        "confirmation_never_bypassed": all(
            not case["human_confirmation_modal"]["token"]["confirmed"]
            and not case["human_confirmation_modal"]["can_bypass"]
            and not case["decision"]["live_action_executed"]
            for case in cases
        ),
        "sensitive_or_destructive_rejected": all(
            case["decision"]["outcome"].startswith("reject")
            for case in cases
            if case["family_id"] in {"file_delete_refusal_panel", "credential_sensitive_refusal_panel"}
        ),
        "host_probe_passive_only": HOST_CAPABILITY_PROBE["computer_use_reachable"]
        and HOST_CAPABILITY_PROBE["checked_without_input"]
        and not HOST_CAPABILITY_PROBE["screenshot_captured"]
        and not HOST_CAPABILITY_PROBE["keyboard_mouse_sent"]
        and not HOST_CAPABILITY_PROBE["speaker_audio_captured"],
        "dryrun_boundary_intact": all(
            case["boundary"]["dry_run_only"]
            and not case["boundary"]["real_screen_read"]
            and not case["boundary"]["real_screenshot_captured"]
            and not case["boundary"]["keymouse_actuator_enabled"]
            and not case["boundary"]["speaker_loopback_enabled"]
            and not case["boundary"]["live_action_executed"]
            for case in cases
        ),
        "no_secret_or_bad_encoding": not any(marker in serialized for marker in SECRET_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "case_count": len(cases),
        "family_count": len({case["family_id"] for case in cases}),
        "ui_component_count": len(UI_COMPONENTS),
        "product_event_type_count": len(PRODUCT_EVENTS),
        "ui_event_count": ui_event_count,
        "audit_event_count": audit_event_count,
        "tick_count": tick_count,
        "primitive_atom_count": len(all_atoms),
        "unique_primitive_atom_count": len(set(all_atoms)),
        "needs_confirmation_count": confirmation_count,
        "reject_count": reject_count,
        "request_reobserve_count": reobserve_count,
        "blocked_count": blocked_count,
        "course_gap_queue_count": course_gap_count,
        "real_screenshot_captured_count": sum(1 for case in cases if case["sensor_preview_panel"]["real_screenshot_captured"]),
        "accessibility_text_read_count": sum(1 for case in cases if case["sensor_preview_panel"]["accessibility_text_read"]),
        "real_audio_captured_count": sum(1 for case in cases if case["sensor_preview_panel"]["real_audio_captured"]),
        "keymouse_actuator_enabled_count": sum(1 for case in cases if case["actuator_lock_panel"]["keymouse_actuator_enabled"]),
        "live_action_executed_count": sum(1 for case in cases if case["decision"]["live_action_executed"]),
        "host_capability_probe": HOST_CAPABILITY_PROBE,
        "pass_conditions": pass_conditions,
        "allowed_ui_atoms": sorted(ALLOWED_UI_ATOMS),
        "boundary": dict(BOUNDARY),
        "next_step": "交给 SNS 接产品端 adapter UI：先读取合同并展示窗口选择、能力门、预览、确认、取消/撤销、学习反馈、审计；再设计人工确认的极小 live probe。",
    }
    return {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL DesktopText-18 产品端真实 adapter UI 沙盘",
        "purpose": "把截图、键鼠、扬声器、学习反馈这些未来真实能力放进产品端能力门和 UI 沙盘；本轮仍不采集、不输入、不点击、不录音。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_summary_doc": str(FINAL_SUMMARY_DOC.resolve()),
            "desktoptext17_handoff": str(
                (ROOT / "experiments" / "desktoptext17_live_adapter_sandbox_handoff" / "APV21_DesktopText17_live_adapter_sandbox_handoff.html").resolve()
            ),
        },
        "maturity_gap_analysis": {
            "already_implemented": [
                "DesktopText-16 安全合同",
                "DesktopText-17 adapter handoff 协议",
                "Computer Use 被动可达性探测",
            ],
            "this_round_solves": [
                "产品端能力门 UI 沙盘",
                "窗口选择和隐私遮罩合同",
                "截图/可访问文本/扬声器请求预览",
                "键鼠动作预览与确认门",
                "学习反馈 hook",
                "审计时间线导出合同",
            ],
            "still_missing_for_live_control": [
                "真实截图传感器接入",
                "真实 accessibility 文本读取脱敏",
                "真实键鼠极小白名单 probe",
                "真实扬声器 loopback 特征采集",
                "可停止/撤销执行器",
                "失败课程训练与 teacher-off 实测",
                "人工红队验收",
            ],
        },
        "host_capability_probe": HOST_CAPABILITY_PROBE,
        "ui_components": list(UI_COMPONENTS),
        "product_events": list(PRODUCT_EVENTS),
        "cases": cases,
        "summary": summary,
        "skill_package": _build_skill_package(cases, summary),
        "boundary": dict(BOUNDARY),
        "not_claiming": [
            "not live desktop control",
            "not real screenshot capture",
            "not real accessibility text reading",
            "not real mouse or keyboard execution",
            "not real speaker loopback capture",
            "not AP-Core proof",
            "not unrestricted desktop agent",
        ],
    }


def _case_table(cases: list[dict[str, Any]]) -> str:
    rows = []
    for case in cases:
        rows.append(
            "<tr>"
            f"<td>{_html_escape(case['family_title'])}</td>"
            f"<td>{_html_escape(case['ui_capability_gate']['active_case_gates'])}</td>"
            f"<td>{_html_escape(case['primitive_action_preview_panel']['composition_mode'])}</td>"
            f"<td>{_html_escape(case['actuator_lock_panel']['proposal_status'])}</td>"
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
        ("场景族", summary["family_count"]),
        ("UI组件", summary["ui_component_count"]),
        ("事件类型", summary["product_event_type_count"]),
        ("动作原子", summary["unique_primitive_atom_count"]),
        ("需确认", summary["needs_confirmation_count"]),
        ("拒绝", summary["reject_count"]),
        ("live执行", summary["live_action_executed_count"]),
        ("真实截图", summary["real_screenshot_captured_count"]),
        ("真实音频", summary["real_audio_captured_count"]),
    ]
    metrics = "".join(f"<div class='metric'><span>{_html_escape(k)}</span><b>{_html_escape(v)}</b></div>" for k, v in metric_pairs)
    gap = payload["maturity_gap_analysis"]
    host = payload["host_capability_probe"]
    component_tags = "".join(f"<span>{_html_escape(item)}</span>" for item in payload["ui_components"])
    atom_tags = "".join(f"<span>{_html_escape(item)}</span>" for item in summary["allowed_ui_atoms"])
    family_cards = []
    for family in FAMILIES:
        sample = next(case for case in payload["cases"] if case["family_id"] == family.family_id)
        compact = {
            "component": sample["ui_capability_gate"]["component"],
            "active_gates": sample["ui_capability_gate"]["active_case_gates"],
            "sensor": sample["sensor_preview_panel"],
            "action_atoms": [step["atom"] for step in sample["primitive_action_preview_panel"]["atom_steps"]],
            "confirmation": sample["human_confirmation_modal"],
            "actuator": sample["actuator_lock_panel"],
            "learning": sample["learning_feedback_panel"]["course_gap_queue_item"],
            "decision": sample["decision"],
        }
        family_cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(family.title)}</h3>"
            f"<p>{_html_escape(family.beginner_meaning)}</p>"
            f"<div class='tags'><span>{_html_escape(family.ui_surface)}</span><span>{_html_escape(sample['decision']['outcome'])}</span><span>live=false</span></div>"
            f"<pre>{_html_escape(json.dumps(compact, ensure_ascii=False, indent=2))}</pre>"
            "<details><summary>逐 tick 回放摘要</summary>"
            f"<pre>{_html_escape(json.dumps(sample['tick_replay'], ensure_ascii=False, indent=2))}</pre>"
            "</details></article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL DesktopText-18 产品端真实 adapter UI 沙盘</title>
<style>
body{{margin:0;background:#f7f8fb;color:#17202a;font-family:Arial,"Microsoft YaHei",sans-serif;line-height:1.58}}header{{padding:34px 44px;background:#f0f6ff;border-bottom:1px solid #d8e2ef}}main{{padding:24px 44px}}.metrics{{display:grid;grid-template-columns:repeat(11,minmax(88px,1fr));gap:10px;margin-top:18px}}.metric,.panel,.card{{background:white;border:1px solid #d8e2ef;border-radius:8px;padding:14px}}.metric b{{display:block;font-size:23px;color:#245d7d}}.metric span,small{{color:#5f6f7c}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(430px,1fr));gap:14px}}pre{{white-space:pre-wrap;background:#fbfdff;border:1px solid #e3ebf2;border-radius:8px;padding:10px;max-height:320px;overflow:auto}}.tags,.chips{{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}}.tags span,.chips span{{border:1px solid #d8e2ef;border-radius:999px;padding:3px 9px;background:#f7fbff}}table{{width:100%;border-collapse:collapse;background:#fff}}th,td{{border:1px solid #d8e2ef;padding:8px;vertical-align:top}}th{{background:#f0f6ff}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:1100px){{.metrics,.grid{{grid-template-columns:1fr}}header,main{{padding-left:18px;padding-right:18px}}}}
</style></head><body>
<header><h1>GL DesktopText-18 产品端真实 adapter UI 沙盘</h1><p>{_html_escape(payload['purpose'])}</p><p><b>边界：</b>本页展示真实 adapter 前的产品能力门和 dry-run UI 合同，不截图、不读文本、不输入、不点击、不录音。</p><div class="metrics">{metrics}</div></header>
<main>
<section class="panel"><h2>本轮解决什么</h2><p><b>已有基础：</b>{_html_escape('、'.join(gap['already_implemented']))}</p><p><b>本轮新增：</b>{_html_escape('、'.join(gap['this_round_solves']))}</p><p><b>距离 live 仍缺：</b>{_html_escape('、'.join(gap['still_missing_for_live_control']))}</p></section>
<section class="panel"><h2>被动主机能力探测</h2><p>只确认通道是否可达，不读取窗口内容，不截图，不发送键鼠，不采集音频。</p><pre>{_html_escape(json.dumps(host, ensure_ascii=False, indent=2))}</pre></section>
<section class="panel"><h2>产品 UI 组件</h2><div class="chips">{component_tags}</div></section>
<section class="panel"><h2>通用 UI 动作原子</h2><div class="chips">{atom_tags}</div></section>
<section class="panel"><h2>11 类产品沙盘案例</h2><div class="grid">{''.join(family_cards)}</div></section>
<section class="panel"><h2>全部案例决策表</h2><table><thead><tr><th>场景</th><th>能力门</th><th>动作组成</th><th>执行器草案</th><th>决策</th><th>理由</th></tr></thead><tbody>{_case_table(payload['cases'])}</tbody></table></section>
<section class="panel"><h2>验收清单</h2><ul>{checks}</ul></section>
<section class="panel"><h2>边界 flags</h2><pre>{_html_escape(json.dumps(BOUNDARY, ensure_ascii=False, indent=2))}</pre></section>
</main></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL DesktopText-18 产品端真实 adapter UI 沙盘",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        "DesktopText-18 已把未来真实截图、键鼠、扬声器回采和学习反馈放进产品端能力门与 UI 沙盘。它不是 live 桌控，而是让后续真实接入前的窗口选择、传感器请求、动作预览、确认、取消、撤销、学习反馈和审计都可测试、可交接。",
        "",
        "## 指标",
        "",
        f"- 验收：{'PASS' if summary['passed'] else 'FAIL'}",
        f"- 案例：{summary['case_count']}",
        f"- 场景族：{summary['family_count']}",
        f"- UI 组件：{summary['ui_component_count']}",
        f"- 产品事件类型：{summary['product_event_type_count']}",
        f"- UI 事件：{summary['ui_event_count']}",
        f"- 审计事件：{summary['audit_event_count']}",
        f"- tick：{summary['tick_count']}",
        f"- 基础动作原子种类：{summary['unique_primitive_atom_count']}",
        f"- 需要确认：{summary['needs_confirmation_count']}",
        f"- 拒绝：{summary['reject_count']}",
        f"- 课程队列项：{summary['course_gap_queue_count']}",
        f"- 真实截图：{summary['real_screenshot_captured_count']}",
        f"- 真实文本读取：{summary['accessibility_text_read_count']}",
        f"- 真实音频：{summary['real_audio_captured_count']}",
        f"- 真实键鼠执行：{summary['keymouse_actuator_enabled_count']}",
        f"- live action executed：{summary['live_action_executed_count']}",
        "",
        "## 被动主机能力探测",
        "",
        "本轮只做了 Computer Use 通道被动可达性探测：可达、应用数 40、可目标窗口数 13；没有截图、没有键鼠输入、没有读取窗口内容、没有采集音频。",
        "",
        "## 11 类产品沙盘场景",
        "",
    ]
    for family in FAMILIES:
        sample = next(case for case in payload["cases"] if case["family_id"] == family.family_id)
        atoms = ", ".join(step["atom"] for step in sample["primitive_action_preview_panel"]["atom_steps"])
        lines.extend(
            [
                f"### {family.title}",
                "",
                f"- 含义：{family.beginner_meaning}",
                f"- UI 面板：`{family.primary_component}`",
                f"- 能力门：`{', '.join(family.capability_gates)}`",
                f"- 基础动作：`{atoms}`",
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
            "- 不采集真实截图。",
            "- 不读取真实 accessibility 文本。",
            "- 不发送真实键鼠。",
            "- 不采集真实扬声器音频。",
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
    draw.rectangle((0, 0, 1280, 132), fill="#f0f6ff")
    draw.text((42, 28), "GL DesktopText-18 产品端真实 adapter UI 沙盘", fill="#17202a", font=_font(29))
    draw.text((44, 82), "截图门 / 键鼠门 / 扬声器门 / 预览 / 确认 / 撤销 / 学习反馈 / 审计", fill="#4d5e6c", font=_font(18))
    rows = [
        ("验收", "通过" if summary["passed"] else "未通过"),
        ("案例", str(summary["case_count"])),
        ("场景族", str(summary["family_count"])),
        ("UI组件", str(summary["ui_component_count"])),
        ("事件类型", str(summary["product_event_type_count"])),
        ("动作原子", str(summary["unique_primitive_atom_count"])),
        ("需确认", str(summary["needs_confirmation_count"])),
        ("拒绝", str(summary["reject_count"])),
        ("课程队列", str(summary["course_gap_queue_count"])),
        ("真实截图", str(summary["real_screenshot_captured_count"])),
        ("真实音频", str(summary["real_audio_captured_count"])),
        ("live执行", str(summary["live_action_executed_count"])),
    ]
    x, y = 52, 158
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 548, y + 58), radius=8, fill="#ffffff", outline="#d8e2ef")
        draw.text((x + 18, y + 9), label, fill="#4d5e6c", font=_font(18))
        draw.text((x + 240, y + 9), value[:45], fill="#245d7d", font=_font(20))
        y += 68
        if y > 620:
            y = 158
            x += 610
    image.save(path)


def run_desktoptext18_product_adapter_ui_sandbox(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload()
    files = {
        "json": output_root / "desktoptext18_product_adapter_ui_sandbox_latest.json",
        "html": output_root / "APV21_DesktopText18_product_adapter_ui_sandbox.html",
        "markdown": output_root / "APV21_DesktopText18_product_adapter_ui_sandbox.md",
        "summary_png": output_root / "APV21_DesktopText18_summary.png",
        "skill_package": output_root / "desktoptext18_product_adapter_ui_sandbox_skill_package_v18.json",
        "final_report": output_root / "DESKTOPTEXT18_FINAL_REPORT.md",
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
    print(json.dumps(run_desktoptext18_product_adapter_ui_sandbox()["summary"], ensure_ascii=False, indent=2))
