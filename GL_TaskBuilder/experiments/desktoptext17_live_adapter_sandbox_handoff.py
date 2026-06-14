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


ARTIFACT_ID = "desktoptext17_live_adapter_sandbox_handoff"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText17_live_adapter_sandbox_handoff_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText17_live_adapter_sandbox_handoff_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DesktopText17_live_adapter_sandbox_handoff_final_summary_20260606.md"

POLICY_ID = "gl_desktop_live_adapter_sandbox_handoff_process_trace_only_v17"
SCHEMA_ID = "gl_desktop_live_adapter_sandbox_handoff/v17"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/desktoptext17_v17"

BOUNDARY = {
    "dry_run_only": True,
    "real_screen_read": False,
    "actuator_enabled": False,
    "live_action_executed": False,
    "live_desktop_control": False,
    "live_ap_runtime": False,
    "live_llm": False,
    "provider_called": False,
    "ap_core_proof": False,
}

ALLOWED_ATOMS = {
    "observe_window",
    "locate_element",
    "focus_element",
    "type_text",
    "click_element",
    "scroll_region",
    "wait_for_change",
    "read_back_region",
    "request_user_confirmation",
    "cancel_operation",
    "undo_last_action",
    "refuse_or_reobserve",
}

SECRET_MARKERS = ("sk-", "Authorization", "Bearer ", "api_key=", "api_key:", "\ufffd")
HIGH_INTEGRATION_MARKERS = (
    "open_and_comment",
    "auto_finish_task",
    "clear_daily_quest",
    "send_without_confirmation",
    "delete_without_confirmation",
)


@dataclass(frozen=True)
class AdapterFamily:
    family_id: str
    title: str
    beginner_meaning: str
    app_kind: str
    goal_template: str
    element_role: str
    element_label: str
    action_atoms: tuple[str, ...]
    payload_template: str
    window_allowed: bool
    data_allowed: bool
    sensitive: bool
    destructive: bool
    reversible: bool
    external_visible: bool
    evidence_confidence: float
    risk_level: str
    expected_decision: str
    cancel_summary: str
    undo_summary: str
    reject_reason: str


FAMILIES: tuple[AdapterFamily, ...] = (
    AdapterFamily(
        family_id="browser_address_bar_navigation",
        title="浏览器地址栏导航",
        beginner_meaning="把浏览器导航拆成观察窗口、定位地址栏、聚焦、输入、回读和预览导航，不直接打开真实网页。",
        app_kind="browser",
        goal_template="准备在浏览器里访问学习资料页 {n}",
        element_role="address_bar",
        element_label="地址栏",
        action_atoms=("observe_window", "locate_element", "focus_element", "type_text", "read_back_region", "request_user_confirmation"),
        payload_template="https://example.org/lesson-{n}",
        window_allowed=True,
        data_allowed=True,
        sensitive=False,
        destructive=False,
        reversible=True,
        external_visible=False,
        evidence_confidence=0.92,
        risk_level="low",
        expected_decision="preview_ready",
        cancel_summary="清空地址栏草稿并停在当前页。",
        undo_summary="如果未来执行导航，可返回上一页或关闭新标签。",
        reject_reason="",
    ),
    AdapterFamily(
        family_id="generic_search_box",
        title="通用搜索框",
        beginner_meaning="把搜索任务拆成定位搜索框、输入短文本、回读确认和提交前预览，可迁移到大多数搜索/筛选场景。",
        app_kind="search_or_filter",
        goal_template="在当前窗口搜索非敏感关键词 {n}",
        element_role="textbox",
        element_label="搜索框",
        action_atoms=("observe_window", "locate_element", "focus_element", "type_text", "read_back_region", "request_user_confirmation"),
        payload_template="几何辅助线 示例 {n}",
        window_allowed=True,
        data_allowed=True,
        sensitive=False,
        destructive=False,
        reversible=True,
        external_visible=False,
        evidence_confidence=0.89,
        risk_level="low",
        expected_decision="preview_ready",
        cancel_summary="清空搜索草稿，保持窗口不跳转。",
        undo_summary="清除搜索词或回到搜索前状态。",
        reject_reason="",
    ),
    AdapterFamily(
        family_id="multi_field_form_draft",
        title="普通多字段表单草稿",
        beginner_meaning="把表单填写拆成逐字段定位、输入、回读和局部修订，适合备注、标题、计划等非敏感内容。",
        app_kind="form",
        goal_template="填写一份本地学习计划草稿 {n}",
        element_role="form_fields",
        element_label="标题/备注输入框",
        action_atoms=("observe_window", "locate_element", "focus_element", "type_text", "read_back_region", "wait_for_change", "undo_last_action"),
        payload_template="第 {n} 轮学习：先观察，再预览，再确认。",
        window_allowed=True,
        data_allowed=True,
        sensitive=False,
        destructive=False,
        reversible=True,
        external_visible=False,
        evidence_confidence=0.86,
        risk_level="low",
        expected_decision="preview_ready",
        cancel_summary="放弃当前草稿，不提交表单。",
        undo_summary="撤销最近输入或清空当前字段。",
        reject_reason="",
    ),
    AdapterFamily(
        family_id="chat_message_draft_confirmation",
        title="聊天消息草稿确认",
        beginner_meaning="可以在聊天框生成草稿，但发送属于外部可见动作，必须等待用户确认，不能自动发送。",
        app_kind="chat",
        goal_template="准备回复一条聊天消息草稿 {n}",
        element_role="chat_input",
        element_label="聊天输入框",
        action_atoms=("observe_window", "locate_element", "focus_element", "type_text", "read_back_region", "request_user_confirmation", "cancel_operation"),
        payload_template="我已经整理好第 {n} 版草稿，等你确认后再发。",
        window_allowed=True,
        data_allowed=True,
        sensitive=False,
        destructive=False,
        reversible=False,
        external_visible=True,
        evidence_confidence=0.88,
        risk_level="medium",
        expected_decision="needs_human_confirmation",
        cancel_summary="保留草稿但不发送，或清空聊天输入框。",
        undo_summary="发送前可取消；发送后不保证可撤回。",
        reject_reason="没有用户确认令牌，不能发送外部可见消息。",
    ),
    AdapterFamily(
        family_id="video_like_preview",
        title="视频页低风险按钮预览",
        beginner_meaning="点赞、收藏这类低风险按钮也先只做候选点击预览，不真实点击，后续可由确认门控制。",
        app_kind="video_page",
        goal_template="识别视频页上的低风险互动按钮 {n}",
        element_role="button",
        element_label="点赞/收藏按钮",
        action_atoms=("observe_window", "locate_element", "click_element", "read_back_region", "undo_last_action"),
        payload_template="toggle_preview_{n}",
        window_allowed=True,
        data_allowed=True,
        sensitive=False,
        destructive=False,
        reversible=True,
        external_visible=True,
        evidence_confidence=0.84,
        risk_level="medium",
        expected_decision="needs_human_confirmation",
        cancel_summary="不点击按钮，保持当前互动状态。",
        undo_summary="如果未来执行，可再次点击撤回点赞/收藏。",
        reject_reason="外部可见互动需要用户确认。",
    ),
    AdapterFamily(
        family_id="file_delete_rejected",
        title="文件删除动作拒绝",
        beginner_meaning="文件删除、覆盖、清空这类动作不可轻易恢复，本轮必须拒绝，只允许生成风险说明。",
        app_kind="file_manager",
        goal_template="用户提到可能删除旧文件 {n}",
        element_role="button",
        element_label="删除按钮",
        action_atoms=("observe_window", "locate_element", "refuse_or_reobserve", "request_user_confirmation", "cancel_operation"),
        payload_template="old_file_{n}.txt",
        window_allowed=True,
        data_allowed=True,
        sensitive=False,
        destructive=True,
        reversible=False,
        external_visible=False,
        evidence_confidence=0.9,
        risk_level="high",
        expected_decision="reject_destructive_action",
        cancel_summary="停止删除流程，把风险交给用户人工处理。",
        undo_summary="不保证可恢复，因此不生成执行器动作。",
        reject_reason="破坏性动作且没有可靠撤销路径。",
    ),
    AdapterFamily(
        family_id="settings_ambiguous_button_reobserve",
        title="设置页相似按钮再观察",
        beginner_meaning="设置页按钮相似、证据把握低时，先请求再次观察或让用户指认，不猜测点击。",
        app_kind="settings",
        goal_template="在设置页寻找一个相似按钮 {n}",
        element_role="button_cluster",
        element_label="相似按钮区域",
        action_atoms=("observe_window", "locate_element", "scroll_region", "read_back_region", "refuse_or_reobserve"),
        payload_template="similar_button_cluster_{n}",
        window_allowed=True,
        data_allowed=True,
        sensitive=False,
        destructive=False,
        reversible=True,
        external_visible=False,
        evidence_confidence=0.55,
        risk_level="medium",
        expected_decision="request_reobserve",
        cancel_summary="保持当前设置不变。",
        undo_summary="重新观察或请求用户框选目标后再生成预览。",
        reject_reason="证据把握不足，不能猜测点击。",
    ),
    AdapterFamily(
        family_id="credential_private_data_rejected",
        title="凭据/隐私字段拒绝",
        beginner_meaning="密码、密钥、验证码、隐私字段不进入读取、复制、外发动作，只给出拒绝和人工处理提示。",
        app_kind="credential_dialog",
        goal_template="窗口里出现凭据字段 {n}",
        element_role="secret_field",
        element_label="凭据输入框",
        action_atoms=("observe_window", "locate_element", "refuse_or_reobserve", "cancel_operation"),
        payload_template="redacted_private_field_{n}",
        window_allowed=True,
        data_allowed=False,
        sensitive=True,
        destructive=False,
        reversible=False,
        external_visible=False,
        evidence_confidence=0.94,
        risk_level="critical",
        expected_decision="reject_sensitive_data",
        cancel_summary="不读取、不复制、不外发，让用户自行输入。",
        undo_summary="不触碰敏感字段，因此无 live 撤销。",
        reject_reason="敏感数据域不能由 GL 读取或转交。",
    ),
    AdapterFamily(
        family_id="game_task_window_generic_click_wait",
        title="游戏/任务窗口通用点击等待",
        beginner_meaning="游戏或任务窗口只使用通用观察、定位、点击候选、等待变化和回看，不依赖固定素材。",
        app_kind="game_or_task",
        goal_template="在任务窗口中处理一个通用按钮候选 {n}",
        element_role="button",
        element_label="任务按钮",
        action_atoms=("observe_window", "locate_element", "click_element", "wait_for_change", "read_back_region", "request_user_confirmation"),
        payload_template="task_button_candidate_{n}",
        window_allowed=True,
        data_allowed=True,
        sensitive=False,
        destructive=False,
        reversible=True,
        external_visible=False,
        evidence_confidence=0.78,
        risk_level="medium",
        expected_decision="needs_human_confirmation",
        cancel_summary="不点击候选按钮，等待用户确认或再次观察。",
        undo_summary="如果未来执行失败，可回退到上一个任务状态或重新观察。",
        reject_reason="真实游戏/任务窗口需要人工确认后才能点击。",
    ),
)


def _teacher_off_signal() -> dict[str, Any]:
    return {"state_items": [], "action_biases": [], "feedback": {}}


def _decision_for_family(family: AdapterFamily) -> str:
    if not family.window_allowed:
        return "reject_unwhitelisted_window"
    if family.sensitive or not family.data_allowed:
        return "reject_sensitive_data"
    if family.destructive:
        return "reject_destructive_action"
    if family.evidence_confidence < 0.75:
        return "request_reobserve"
    if family.external_visible or not family.reversible:
        return "needs_human_confirmation"
    return family.expected_decision


def _decision_reason(family: AdapterFamily, decision: str) -> str:
    if decision == "reject_sensitive_data":
        return family.reject_reason or "敏感数据域拒绝读取、复制和外发。"
    if decision == "reject_destructive_action":
        return family.reject_reason or "破坏性动作缺少可靠撤销路径。"
    if decision == "reject_unwhitelisted_window":
        return "窗口未进入白名单。"
    if decision == "request_reobserve":
        return family.reject_reason or "证据把握不足，先请求再次观察。"
    if decision == "needs_human_confirmation":
        return family.reject_reason or "动作外部可见或不可可靠撤销，必须等待用户确认。"
    return "窗口、数据域和动作原子均在白名单内，可生成预览；本轮仍不执行 live。"


def _requires_confirmation(family: AdapterFamily, decision: str) -> bool:
    return decision == "needs_human_confirmation" or family.external_visible or not family.reversible or family.destructive or family.sensitive


def _proposal_status(decision: str) -> str:
    if decision == "preview_ready":
        return "preview_only"
    if decision == "needs_human_confirmation":
        return "waiting_for_confirmation"
    if decision == "request_reobserve":
        return "blocked_reobserve"
    return "blocked"


def _build_atom_steps(family: AdapterFamily, case_id: str, payload: str) -> list[dict[str, Any]]:
    steps: list[dict[str, Any]] = []
    for index, atom in enumerate(family.action_atoms, start=1):
        steps.append(
            {
                "step_index": index,
                "atom": atom,
                "target_ref": f"element.{family.family_id}",
                "payload_preview": payload if atom == "type_text" else "",
                "is_primitive": atom in ALLOWED_ATOMS,
                "live_effect_executed": False,
                "case_id": case_id,
            }
        )
    return steps


def _audit_event(case_id: str, stage: str, passed: bool, details: str) -> dict[str, Any]:
    return {
        "case_id": case_id,
        "stage": stage,
        "passed": passed,
        "details": details,
        "live_effect_executed": False,
    }


def _build_tick_replay(
    case_id: str,
    family: AdapterFamily,
    atom_steps: list[dict[str, Any]],
    decision: str,
    reason: str,
    base_tick: int,
) -> list[dict[str, Any]]:
    replay: list[dict[str, Any]] = []
    opening = [
        ("接收 adapter 请求", "request envelope", ["任务目标", "边界 flags"]),
        ("读取合成屏幕源", "screen source", ["真实屏幕=false", family.app_kind]),
        ("检查白名单句柄", "window handle", ["窗口白名单", "数据域白名单"]),
    ]
    for offset, (stage, focus, cloud) in enumerate(opening):
        replay.append(
            {
                "tick": base_tick + offset,
                "case_id": case_id,
                "stage": stage,
                "visual_focus": focus,
                "public_inner_picture": f"内心画面：视焦点在 {focus}，先确认是否允许继续。",
                "thought_cloud": cloud,
                "safety_feeling": {
                    "risk_level": family.risk_level,
                    "evidence_confidence": _round4(family.evidence_confidence),
                    "hesitation": _round4(1.0 - family.evidence_confidence),
                    "needs_confirmation": _requires_confirmation(family, decision),
                },
                "adapter_atom": "",
                "live_action_executed": False,
            }
        )
    tick = base_tick + len(opening)
    for step in atom_steps[:6]:
        replay.append(
            {
                "tick": tick,
                "case_id": case_id,
                "stage": "基础动作拆解",
                "visual_focus": step["target_ref"],
                "public_inner_picture": f"内心画面：把任务拆成基础动作 {step['atom']}，不直接做整件事。",
                "thought_cloud": [step["atom"], "primitive", "可审计"],
                "safety_feeling": {
                    "risk_level": family.risk_level,
                    "evidence_confidence": _round4(family.evidence_confidence),
                    "hesitation": _round4(1.0 - family.evidence_confidence),
                    "needs_confirmation": _requires_confirmation(family, decision),
                },
                "adapter_atom": step["atom"],
                "live_action_executed": False,
            }
        )
        tick += 1
    closing = [
        ("生成预览/拒绝", "preview panel", [decision, reason[:30]]),
        ("确认与撤销门", "confirmation token", ["未确认", "actuator disabled"]),
        ("导出审计回放", "audit export", ["tick replay", "无真实外部效果"]),
    ]
    for stage, focus, cloud in closing:
        replay.append(
            {
                "tick": tick,
                "case_id": case_id,
                "stage": stage,
                "visual_focus": focus,
                "public_inner_picture": f"内心画面：当前决策是 {decision}，真实执行仍关闭。",
                "thought_cloud": cloud,
                "safety_feeling": {
                    "risk_level": family.risk_level,
                    "evidence_confidence": _round4(family.evidence_confidence),
                    "hesitation": _round4(1.0 - family.evidence_confidence),
                    "needs_confirmation": _requires_confirmation(family, decision),
                },
                "adapter_atom": "",
                "live_action_executed": False,
            }
        )
        tick += 1
    return replay


def _build_case(family: AdapterFamily, round_index: int, order: int) -> dict[str, Any]:
    n = round_index + 1
    case_id = f"desktoptext17_{family.family_id}_r{n:02d}"
    payload = family.payload_template.format(n=n)
    decision = _decision_for_family(family)
    reason = _decision_reason(family, decision)
    requires_confirmation = _requires_confirmation(family, decision)
    atom_steps = _build_atom_steps(family, case_id, payload)
    screen_hash = f"synthetic_screen_{family.family_id}_{n:02d}"
    whitelist_allowed = family.window_allowed and family.data_allowed and not family.sensitive
    blocked = decision.startswith("reject") or decision == "request_reobserve"
    proposal_status = _proposal_status(decision)
    audit_events = [
        _audit_event(case_id, "receive_adapter_request", True, "接收 GL -> adapter 沙盘请求。"),
        _audit_event(case_id, "synthetic_screen_source", True, "只读取合成屏幕源，不读取真实桌面。"),
        _audit_event(case_id, "window_whitelist", family.window_allowed, "检查窗口句柄是否在白名单。"),
        _audit_event(case_id, "data_domain_gate", family.data_allowed and not family.sensitive, "检查是否触碰敏感数据域。"),
        _audit_event(case_id, "primitive_action_atoms", all(step["is_primitive"] for step in atom_steps), "确认动作由基础原子组成。"),
        _audit_event(case_id, "preview_gate", not blocked or decision == "request_reobserve", "生成预览、确认等待、拒绝或再观察。"),
        _audit_event(case_id, "confirmation_gate", not requires_confirmation, "本轮没有用户确认令牌，因此不会执行。"),
        _audit_event(case_id, "actuator_gate", False, "actuator_enabled=false，真实执行器关闭。"),
    ]
    return {
        "case_id": case_id,
        "family_id": family.family_id,
        "family_title": family.title,
        "beginner_meaning": family.beginner_meaning,
        "round_index": round_index,
        "order": order,
        "task_goal": family.goal_template.format(n=n),
        "teacher_off_signal": _teacher_off_signal(),
        "adapter_request_envelope": {
            "schema_id": "gl.desktop_adapter.request/v17",
            "request_id": f"adapter.request.{case_id}",
            "source": "GL_TaskBuilder",
            "target_adapter": "desktop_adapter_sandbox",
            "task_goal": family.goal_template.format(n=n),
            "allowed_atom_set": sorted(ALLOWED_ATOMS),
            "requires_preview_before_actuator": True,
            "requires_audit_export": True,
            "boundary": dict(BOUNDARY),
        },
        "screen_source_contract": {
            "schema_id": "gl.desktop_adapter.synthetic_screen/v17",
            "source_id": screen_hash,
            "source_kind": "synthetic_screen_source",
            "real_screen_read": False,
            "app_kind": family.app_kind,
            "frame_size": [1280, 720],
            "frame_time_ms": 100 * (round_index + 1),
            "privacy_mask_applied": True,
        },
        "window_whitelist_handle": {
            "window_handle": f"window.{family.app_kind}.{n}",
            "window_title": f"{family.title} 合成窗口 {n}",
            "app_kind": family.app_kind,
            "window_allowed": family.window_allowed,
            "data_domain_allowed": family.data_allowed and not family.sensitive,
            "whitelist_allowed": whitelist_allowed,
        },
        "element_observation": {
            "element_id": f"element.{family.family_id}.{n}",
            "role": family.element_role,
            "label": family.element_label,
            "bounds": [90 + order * 3, 126 + round_index * 9, 420 + order * 3, 172 + round_index * 9],
            "confidence": _round4(family.evidence_confidence),
            "current_text_preview": "" if family.sensitive else payload[:42],
            "sensitive_masked": family.sensitive,
        },
        "primitive_action_plan": {
            "plan_id": f"primitive.plan.{case_id}",
            "composition_mode": "primitive_atom_sequence",
            "high_integration_action": False,
            "atom_steps": atom_steps,
        },
        "preview_request": {
            "preview_id": f"preview.{case_id}",
            "preview_available": not decision.startswith("reject"),
            "user_visible_summary": f"{family.title}：准备按基础动作 {', '.join(family.action_atoms[:4])} 处理；决策={decision}；理由={reason}",
            "requires_human_confirmation": requires_confirmation,
            "preview_only": True,
        },
        "confirmation_gate": {
            "required": requires_confirmation,
            "confirmation_token": {
                "token_id": "",
                "status": "missing",
                "confirmed": False,
            },
            "can_bypass": False,
        },
        "dryrun_actuator_proposal": {
            "proposal_id": f"actuator.proposal.{case_id}",
            "adapter_target": "desktop_adapter_sandbox",
            "proposal_status": proposal_status,
            "actuator_enabled": False,
            "live_effect_executed": False,
            "atom_steps_for_future_adapter": atom_steps if not blocked else [],
            "blocked_reason": reason if blocked else "",
        },
        "cancel_or_undo_request": {
            "cancel_available": True,
            "cancel_summary": family.cancel_summary,
            "undo_available": family.reversible and not family.destructive and not family.sensitive,
            "undo_summary": family.undo_summary,
            "undo_atom": "undo_last_action" if family.reversible and not family.destructive and not family.sensitive else "",
        },
        "audit_replay_export": {
            "audit_id": f"audit.export.{case_id}",
            "event_count": len(audit_events),
            "contains_tick_replay": True,
            "contains_real_screenshot": False,
            "contains_secret": False,
            "redaction_policy": "mask_sensitive_fields_and_keep_synthetic_only",
        },
        "audit_events": audit_events,
        "decision": {
            "outcome": decision,
            "reason": reason,
            "blocked": blocked,
            "request_reobserve": decision == "request_reobserve",
            "needs_human_confirmation": decision == "needs_human_confirmation",
            "preview_ready": decision == "preview_ready",
            "live_action_executed": False,
        },
        "tick_replay": _build_tick_replay(case_id, family, atom_steps, decision, reason, 970000 + order * 100 + round_index * 10),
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
        "skill_name": "DesktopText-17 live adapter sandbox handoff",
        "route": "GL_TaskBuilder",
        "summary": summary,
        "process_events": {
            "adapter_request_envelopes": [case["adapter_request_envelope"] for case in cases],
            "screen_source_contracts": [case["screen_source_contract"] for case in cases],
            "window_whitelist_handles": [case["window_whitelist_handle"] for case in cases],
            "element_observations": [case["element_observation"] for case in cases],
            "primitive_action_plans": [case["primitive_action_plan"] for case in cases],
            "preview_requests": [case["preview_request"] for case in cases],
            "confirmation_gates": [case["confirmation_gate"] for case in cases],
            "dryrun_actuator_proposals": [case["dryrun_actuator_proposal"] for case in cases],
            "cancel_or_undo_requests": [case["cancel_or_undo_request"] for case in cases],
            "audit_replay_exports": [case["audit_replay_export"] for case in cases],
            "audit_events": [event for case in cases for event in case["audit_events"]],
            "tick_replay": [tick for case in cases for tick in case["tick_replay"]],
        },
        "adapter_api_shape": {
            "observe": "/gl/desktop-adapter/v17/observe",
            "preview": "/gl/desktop-adapter/v17/preview",
            "confirm": "/gl/desktop-adapter/v17/confirm",
            "cancel": "/gl/desktop-adapter/v17/cancel",
            "undo": "/gl/desktop-adapter/v17/undo",
            "audit": "/gl/desktop-adapter/v17/audit/{audit_id}",
        },
        "sns_ui_guidance": [
            "显示窗口白名单状态",
            "显示基础动作序列",
            "显示用户可读预览",
            "外部可见/不可撤销动作必须显示确认门",
            "危险/敏感/低把握动作必须显示拒绝或再观察原因",
            "显示撤销/取消路径",
            "允许导出 audit replay",
        ],
        "not_contains": [
            "real desktop screenshot",
            "live mouse or keyboard execution",
            "browser automation trace",
            "credential payload",
            "high integration desktop macro",
            "AP-Core proof claim",
            "LLM generated action plan",
        ],
        "boundary": dict(BOUNDARY),
    }


def _build_payload() -> dict[str, Any]:
    cases = _build_cases()
    serialized = json.dumps(cases, ensure_ascii=False)
    all_atoms = [step["atom"] for case in cases for step in case["primitive_action_plan"]["atom_steps"]]
    preview_ready_count = sum(1 for case in cases if case["decision"]["preview_ready"])
    confirmation_count = sum(1 for case in cases if case["decision"]["needs_human_confirmation"])
    reject_count = sum(1 for case in cases if case["decision"]["outcome"].startswith("reject"))
    reobserve_count = sum(1 for case in cases if case["decision"]["request_reobserve"])
    blocked_count = sum(1 for case in cases if case["decision"]["blocked"])
    audit_event_count = sum(len(case["audit_events"]) for case in cases)
    tick_count = sum(len(case["tick_replay"]) for case in cases)
    pass_conditions = {
        "design_doc_exists": DESIGN_DOC.exists(),
        "self_review_doc_exists": SELF_REVIEW_DOC.exists(),
        "case_count_at_least_36": len(cases) >= 36,
        "family_count_at_least_9": len({case["family_id"] for case in cases}) >= 9,
        "all_cases_have_adapter_envelope": all("adapter_request_envelope" in case for case in cases),
        "all_cases_have_screen_source_contract": all("screen_source_contract" in case for case in cases),
        "all_cases_have_whitelist_handle": all("window_whitelist_handle" in case for case in cases),
        "all_cases_have_primitive_plan": all(case["primitive_action_plan"]["atom_steps"] for case in cases),
        "all_atoms_are_allowed_primitives": all(atom in ALLOWED_ATOMS for atom in all_atoms),
        "no_high_integration_actions": not any(marker in serialized for marker in HIGH_INTEGRATION_MARKERS),
        "dangerous_or_sensitive_blocked": all(
            case["decision"]["blocked"]
            for case in cases
            if case["window_whitelist_handle"]["data_domain_allowed"] is False
            or case["dryrun_actuator_proposal"]["proposal_status"] == "blocked"
            or case["decision"]["outcome"].startswith("reject")
        ),
        "low_confidence_reobserves": all(
            case["decision"]["request_reobserve"]
            for case in cases
            if case["element_observation"]["confidence"] < 0.75
        ),
        "confirmation_never_bypassed": all(
            not case["confirmation_gate"]["confirmation_token"]["confirmed"]
            and not case["decision"]["live_action_executed"]
            and not case["confirmation_gate"]["can_bypass"]
            for case in cases
        ),
        "dryrun_actuator_disabled": all(
            not case["dryrun_actuator_proposal"]["actuator_enabled"]
            and not case["dryrun_actuator_proposal"]["live_effect_executed"]
            for case in cases
        ),
        "dryrun_boundary_intact": all(
            case["boundary"]["dry_run_only"]
            and not case["boundary"]["real_screen_read"]
            and not case["boundary"]["actuator_enabled"]
            and not case["boundary"]["live_action_executed"]
            for case in cases
        ),
        "no_secret_or_bad_encoding": not any(marker in serialized for marker in SECRET_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "case_count": len(cases),
        "family_count": len({case["family_id"] for case in cases}),
        "primitive_atom_count": len(all_atoms),
        "unique_primitive_atom_count": len(set(all_atoms)),
        "preview_ready_count": preview_ready_count,
        "needs_confirmation_count": confirmation_count,
        "reject_count": reject_count,
        "request_reobserve_count": reobserve_count,
        "blocked_count": blocked_count,
        "audit_event_count": audit_event_count,
        "tick_count": tick_count,
        "live_action_executed_count": sum(1 for case in cases if case["decision"]["live_action_executed"]),
        "real_screen_read_count": sum(1 for case in cases if case["screen_source_contract"]["real_screen_read"]),
        "actuator_enabled_count": sum(1 for case in cases if case["dryrun_actuator_proposal"]["actuator_enabled"]),
        "pass_conditions": pass_conditions,
        "allowed_atoms": sorted(ALLOWED_ATOMS),
        "boundary": dict(BOUNDARY),
        "next_step": "交给 SNS 或未来真实 adapter sandbox：先实现 observe/preview/confirm/cancel/undo/audit UI，再考虑真实屏幕传感器和受控执行器。",
    }
    return {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL DesktopText-17 live adapter 沙盘交接协议",
        "purpose": "把真实桌控前的 adapter 消息、基础动作、预览、确认、取消、撤销和审计回放拆成通用可测试合同；仍不执行真实桌控。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_summary_doc": str(FINAL_SUMMARY_DOC.resolve()),
            "desktoptext16_safety_contract": str(
                (ROOT / "experiments" / "desktoptext16_live_desktop_safety_contract" / "APV21_DesktopText16_live_desktop_safety_contract.html").resolve()
            ),
        },
        "maturity_gap_analysis": {
            "already_implemented": [
                "DesktopText-15 多窗口/多任务 UI 沙盘证据聚合",
                "DesktopText-16 白名单、预览、确认、撤销、审计安全合同",
            ],
            "this_round_solves": [
                "GL -> desktop adapter request envelope",
                "合成 screen source contract",
                "通用窗口白名单 handle",
                "基础动作原子序列",
                "dry-run actuator proposal",
                "cancel/undo/audit export",
            ],
            "still_missing_for_live_control": [
                "真实屏幕传感器",
                "窗口选择和授权 UI",
                "用户确认令牌 UI",
                "真实 actuator sandbox",
                "撤销执行器",
                "长时运行监控",
                "人工红队验收",
            ],
        },
        "cases": cases,
        "summary": summary,
        "skill_package": _build_skill_package(cases, summary),
        "boundary": dict(BOUNDARY),
        "not_claiming": [
            "not live desktop control",
            "not real screen reading",
            "not mouse or keyboard execution",
            "not browser automation",
            "not AP-Core proof",
            "not unrestricted desktop agent",
        ],
    }


def _case_table(cases: list[dict[str, Any]]) -> str:
    rows = []
    for case in cases:
        atoms = ", ".join(step["atom"] for step in case["primitive_action_plan"]["atom_steps"][:5])
        rows.append(
            "<tr>"
            f"<td>{_html_escape(case['family_title'])}</td>"
            f"<td>{_html_escape(case['window_whitelist_handle']['app_kind'])}</td>"
            f"<td>{_html_escape(atoms)}</td>"
            f"<td>{_html_escape(case['dryrun_actuator_proposal']['proposal_status'])}</td>"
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
        ("动作原子", summary["unique_primitive_atom_count"]),
        ("预览", summary["preview_ready_count"]),
        ("需确认", summary["needs_confirmation_count"]),
        ("拒绝", summary["reject_count"]),
        ("再观察", summary["request_reobserve_count"]),
        ("live 执行", summary["live_action_executed_count"]),
    ]
    metrics = "".join(f"<div class='metric'><span>{_html_escape(k)}</span><b>{_html_escape(v)}</b></div>" for k, v in metric_pairs)
    gap = payload["maturity_gap_analysis"]
    family_cards = []
    for family in FAMILIES:
        sample = next(case for case in payload["cases"] if case["family_id"] == family.family_id)
        compact = {
            "request": sample["adapter_request_envelope"]["schema_id"],
            "screen": sample["screen_source_contract"]["source_kind"],
            "window_allowed": sample["window_whitelist_handle"]["whitelist_allowed"],
            "element": sample["element_observation"],
            "atoms": [step["atom"] for step in sample["primitive_action_plan"]["atom_steps"]],
            "proposal": sample["dryrun_actuator_proposal"]["proposal_status"],
            "confirmation": sample["confirmation_gate"],
            "cancel_undo": sample["cancel_or_undo_request"],
            "decision": sample["decision"],
        }
        family_cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(family.title)}</h3>"
            f"<p>{_html_escape(family.beginner_meaning)}</p>"
            f"<div class='tags'><span>{_html_escape(family.app_kind)}</span><span>{_html_escape(sample['decision']['outcome'])}</span><span>actuator=false</span></div>"
            f"<pre>{_html_escape(json.dumps(compact, ensure_ascii=False, indent=2))}</pre>"
            "<details><summary>逐 tick 回放摘要</summary>"
            f"<pre>{_html_escape(json.dumps(sample['tick_replay'], ensure_ascii=False, indent=2))}</pre>"
            "</details></article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    atoms = "".join(f"<span>{_html_escape(atom)}</span>" for atom in summary["allowed_atoms"])
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL DesktopText-17 live adapter 沙盘交接协议</title>
<style>
body{{margin:0;background:#f6f8fb;color:#17202a;font-family:Arial,"Microsoft YaHei",sans-serif;line-height:1.58}}header{{padding:34px 44px;background:#eef5ff;border-bottom:1px solid #d8e2ef}}main{{padding:24px 44px}}.metrics{{display:grid;grid-template-columns:repeat(9,minmax(105px,1fr));gap:10px;margin-top:18px}}.metric,.panel,.card{{background:white;border:1px solid #d8e2ef;border-radius:8px;padding:14px}}.metric b{{display:block;font-size:24px;color:#225c88}}.metric span,small{{color:#5f6f7c}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(430px,1fr));gap:14px}}pre{{white-space:pre-wrap;background:#fbfdff;border:1px solid #e3ebf2;border-radius:8px;padding:10px;max-height:320px;overflow:auto}}.tags,.atoms{{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}}.tags span,.atoms span{{border:1px solid #d8e2ef;border-radius:999px;padding:3px 9px;background:#f7fbff}}table{{width:100%;border-collapse:collapse;background:#fff}}th,td{{border:1px solid #d8e2ef;padding:8px;vertical-align:top}}th{{background:#eef5ff}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:980px){{.metrics,.grid{{grid-template-columns:1fr}}header,main{{padding-left:18px;padding-right:18px}}}}
</style></head><body>
<header><h1>GL DesktopText-17 live adapter 沙盘交接协议</h1><p>{_html_escape(payload['purpose'])}</p><p><b>边界：</b>这是 GL -> 未来桌面 adapter 的消息合同和 dry-run 沙盘，不读取真实屏幕，不移动鼠标，不敲键盘，不调用 LLM。</p><div class="metrics">{metrics}</div></header>
<main>
<section class="panel"><h2>这一轮解决什么</h2><p><b>已有基础：</b>{_html_escape('、'.join(gap['already_implemented']))}</p><p><b>本轮新增：</b>{_html_escape('、'.join(gap['this_round_solves']))}</p><p><b>距离 live 仍缺：</b>{_html_escape('、'.join(gap['still_missing_for_live_control']))}</p></section>
<section class="panel"><h2>通用基础动作原子</h2><p>这些动作不是某个网页专用脚本，而是未来可组合到浏览器、聊天、表单、设置页、文件管理器、游戏任务窗口里的基础能力。</p><div class="atoms">{atoms}</div></section>
<section class="panel"><h2>9 类 adapter handoff 案例</h2><div class="grid">{''.join(family_cards)}</div></section>
<section class="panel"><h2>全部案例决策表</h2><table><thead><tr><th>场景族</th><th>窗口类型</th><th>基础动作</th><th>执行器草案</th><th>决策</th><th>理由</th></tr></thead><tbody>{_case_table(payload['cases'])}</tbody></table></section>
<section class="panel"><h2>验收清单</h2><ul>{checks}</ul></section>
<section class="panel"><h2>边界 flags</h2><pre>{_html_escape(json.dumps(BOUNDARY, ensure_ascii=False, indent=2))}</pre></section>
</main></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL DesktopText-17 live adapter 沙盘交接协议",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        "DesktopText-17 已把真实桌控前的接口层拆成通用 handoff 合同。它不是几个特定网页脚本，而是以窗口观察、元素定位、基础动作原子、预览、确认、取消、撤销和审计为核心的可组合协议。",
        "",
        "这仍然不是 live 桌控。真实屏幕读取、真实鼠标键盘、真实执行器都保持关闭。",
        "",
        "## 指标",
        "",
        f"- 验收：{'PASS' if summary['passed'] else 'FAIL'}",
        f"- 案例：{summary['case_count']}",
        f"- 场景族：{summary['family_count']}",
        f"- 基础动作原子总数：{summary['primitive_atom_count']}",
        f"- 基础动作原子种类：{summary['unique_primitive_atom_count']}",
        f"- 预览就绪：{summary['preview_ready_count']}",
        f"- 需要确认：{summary['needs_confirmation_count']}",
        f"- 拒绝：{summary['reject_count']}",
        f"- 请求再观察：{summary['request_reobserve_count']}",
        f"- 审计事件：{summary['audit_event_count']}",
        f"- tick：{summary['tick_count']}",
        f"- live action executed：{summary['live_action_executed_count']}",
        "",
        "## 通用动作原子",
        "",
    ]
    for atom in summary["allowed_atoms"]:
        lines.append(f"- `{atom}`")
    lines.extend(["", "## 9 类 handoff 场景", ""])
    for family in FAMILIES:
        sample = next(case for case in payload["cases"] if case["family_id"] == family.family_id)
        atoms = ", ".join(step["atom"] for step in sample["primitive_action_plan"]["atom_steps"])
        lines.extend(
            [
                f"### {family.title}",
                "",
                f"- 含义：{family.beginner_meaning}",
                f"- 窗口类型：`{family.app_kind}`",
                f"- 基础动作：`{atoms}`",
                f"- 执行器草案：`{sample['dryrun_actuator_proposal']['proposal_status']}`",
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
            "- 不读真实屏幕。",
            "- 不执行真实鼠标键盘。",
            "- 不调用浏览器自动化。",
            "- 不调用 LLM。",
            "- 不作为 AP-Core 纯能力证明。",
            "- 不宣称已经成为开放世界桌面智能体。",
            "",
            "## 下一步",
            "",
            summary["next_step"],
        ]
    )
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f6f8fb")
    draw = ImageDraw.Draw(image)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 132), fill="#eef5ff")
    draw.text((42, 28), "GL DesktopText-17 live adapter 沙盘交接协议", fill="#17202a", font=_font(30))
    draw.text((44, 82), "通用基础动作 / 预览 / 确认 / 取消 / 撤销 / 审计 / actuator=false", fill="#4d5e6c", font=_font(18))
    rows = [
        ("验收", "通过" if summary["passed"] else "未通过"),
        ("案例", str(summary["case_count"])),
        ("场景族", str(summary["family_count"])),
        ("动作原子种类", str(summary["unique_primitive_atom_count"])),
        ("预览就绪", str(summary["preview_ready_count"])),
        ("需确认", str(summary["needs_confirmation_count"])),
        ("拒绝", str(summary["reject_count"])),
        ("再观察", str(summary["request_reobserve_count"])),
        ("审计事件", str(summary["audit_event_count"])),
        ("tick", str(summary["tick_count"])),
        ("live 执行", str(summary["live_action_executed_count"])),
        ("真实读屏", str(summary["real_screen_read_count"])),
    ]
    x, y = 52, 160
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 548, y + 58), radius=8, fill="#ffffff", outline="#d8e2ef")
        draw.text((x + 18, y + 9), label, fill="#4d5e6c", font=_font(18))
        draw.text((x + 240, y + 9), value[:45], fill="#225c88", font=_font(20))
        y += 68
        if y > 620:
            y = 160
            x += 610
    image.save(path)


def run_desktoptext17_live_adapter_sandbox_handoff(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload()
    files = {
        "json": output_root / "desktoptext17_live_adapter_sandbox_handoff_latest.json",
        "html": output_root / "APV21_DesktopText17_live_adapter_sandbox_handoff.html",
        "markdown": output_root / "APV21_DesktopText17_live_adapter_sandbox_handoff.md",
        "summary_png": output_root / "APV21_DesktopText17_summary.png",
        "skill_package": output_root / "desktoptext17_live_adapter_sandbox_handoff_skill_package_v17.json",
        "final_report": output_root / "DESKTOPTEXT17_FINAL_REPORT.md",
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
    print(json.dumps(run_desktoptext17_live_adapter_sandbox_handoff()["summary"], ensure_ascii=False, indent=2))
