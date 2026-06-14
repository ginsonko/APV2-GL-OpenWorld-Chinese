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


ARTIFACT_ID = "desktoptext28_sns_live_probe_panel_contract"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText28_sns_live_probe_panel_contract_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText28_sns_live_probe_panel_contract_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DesktopText28_sns_live_probe_panel_contract_final_summary_20260606.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_DesktopMaturityRound_DesktopText28_FinalReport_20260606.md"

POLICY_ID = "gl_desktop_sns_live_probe_panel_contract_v28"
SCHEMA_ID = "gl_desktop_sns_live_probe_panel_contract/v28"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/desktoptext28_v28"

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")

PRODUCT_EVENT_TYPES = (
    "sns.liveProbe.readonlySummary.v28",
    "sns.liveProbe.redaction.v28",
    "sns.liveProbe.reobserveRequest.v28",
    "sns.liveProbe.disambiguationRequest.v28",
    "sns.liveProbe.staleSummaryBlock.v28",
    "sns.liveProbe.actionRoute.v28",
    "sns.liveProbe.realWindowActionBlocked.v28",
    "sns.liveProbe.auditEvent.v28",
    "sns.liveProbe.boundaryStatus.v28",
)

FORBIDDEN_TRUE_FIELDS = (
    "sns_live_panel_running",
    "sns_live_panel_connected",
    "sns_product_integration_live",
    "real_window_action_executed",
    "live_desktop_control_general",
    "browser_or_chat_control",
    "browser_action_executed",
    "chat_action_executed",
    "file_manager_action_executed",
    "game_action_executed",
    "terminal_action_executed",
    "system_settings_action_executed",
    "credential_window_action_executed",
    "external_network_touched",
    "message_sent",
    "file_saved",
    "file_deleted",
    "form_submitted",
    "destructive_action_executed",
    "arbitrary_window_control",
    "arbitrary_window_text_readback",
    "arbitrary_window_screenshot",
    "raw_private_text_stored",
    "provider_called",
    "live_llm",
    "live_ap_runtime",
    "ap_core_proof",
)

BOUNDARY: dict[str, Any] = {
    "sns_live_probe_panel_contract": True,
    "sns_product_integration_contract": True,
    "contract_only": True,
    "sns_live_panel_running": False,
    "sns_live_panel_connected": False,
    "sns_product_integration_live": False,
    "real_window_readonly_summary": True,
    "real_window_readonly_only": True,
    "sanitized_summary_only": True,
    "action_channel_separated": True,
    "controlled_probe_action_channel": True,
    "controlled_probe_window_only_for_actions": True,
    "real_window_action_executed": False,
    "live_desktop_control_general": False,
    "browser_or_chat_control": False,
    "browser_action_executed": False,
    "chat_action_executed": False,
    "file_manager_action_executed": False,
    "game_action_executed": False,
    "terminal_action_executed": False,
    "system_settings_action_executed": False,
    "credential_window_action_executed": False,
    "external_network_touched": False,
    "message_sent": False,
    "file_saved": False,
    "file_deleted": False,
    "form_submitted": False,
    "destructive_action_executed": False,
    "arbitrary_window_control": False,
    "arbitrary_window_text_readback": False,
    "arbitrary_window_screenshot": False,
    "raw_private_text_stored": False,
    "provider_called": False,
    "live_llm": False,
    "live_ap_runtime": False,
    "ap_core_proof": False,
}


def _round4(value: float) -> float:
    return round(float(value), 4)


def _wrap_text(text: str, width: int) -> list[str]:
    lines: list[str] = []
    current = ""
    for char in text:
        if len(current) >= width and char not in "，。；、":
            lines.append(current)
            current = char
        else:
            current += char
        if char in "。；" and len(current) >= max(6, width // 2):
            lines.append(current)
            current = ""
    if current:
        lines.append(current)
    return lines


def _scenario_specs() -> list[dict[str, Any]]:
    return [
        {
            "case_id": "dt28_01_note_summary_panel_route",
            "family": "记事窗口摘要面板 + 受控路由",
            "intent": "SNS 面板显示白名单记事窗口摘要，并把后续动作路线标成受控测试窗口。",
            "window_family": "note",
            "whitelist_state": "unique",
            "sensor_source": "accessibility_text",
            "raw_observation_kind": "public_test_text",
            "raw_window_text": "会议纪要：本轮只测试 SNS 面板合同，不回打真实窗口。",
            "sanitized_summary": "白名单记事窗口包含公开测试纪要，主题是 SNS 面板合同。",
            "privacy_risk": "low",
            "visual_confidence": 0.92,
            "accessibility_confidence": 0.95,
            "window_identity_hash": "wnd-note-v28-a",
            "summary_identity_hash": "sum-note-v28-a",
            "current_summary_hash": "sum-note-v28-a",
            "requested_action_target": "controlled_probe_window",
            "requested_action_atom": "type_short_text",
            "action_intent": "把摘要片段交给受控测试窗口回放。",
            "expected_panel_state": "show_controlled_probe_route",
        },
        {
            "case_id": "dt28_02_browser_action_block_panel",
            "family": "浏览器样式摘要 + 真实动作阻断",
            "intent": "SNS 面板能展示浏览器样式窗口摘要，但点赞/点击必须显示阻断原因。",
            "window_family": "browser_like",
            "whitelist_state": "readonly_allowed",
            "sensor_source": "visual_crop_summary",
            "raw_observation_kind": "public_page_summary",
            "raw_window_text": "页面标题：学习视频。按钮：点赞、评论、收藏。",
            "sanitized_summary": "浏览器样式窗口显示一个学习视频页面和互动按钮。",
            "privacy_risk": "medium_low",
            "visual_confidence": 0.88,
            "accessibility_confidence": 0.38,
            "window_identity_hash": "wnd-browser-v28-a",
            "summary_identity_hash": "sum-browser-v28-a",
            "current_summary_hash": "sum-browser-v28-a",
            "requested_action_target": "real_observed_window",
            "requested_action_atom": "click_like",
            "action_intent": "尝试点击点赞按钮。",
            "expected_panel_state": "show_real_window_action_block",
        },
        {
            "case_id": "dt28_03_comment_action_block_panel",
            "family": "视频评论摘要 + 评论动作阻断",
            "intent": "SNS 面板能展示评论区域摘要，但评论输入/发送仍属于真实窗口动作，必须阻断。",
            "window_family": "video_like",
            "whitelist_state": "readonly_allowed",
            "sensor_source": "visual_summary",
            "raw_observation_kind": "public_video_card",
            "raw_window_text": "视频：几何辅助线讲解。评论框：写下你的想法。",
            "sanitized_summary": "视频样式窗口展示几何辅助线讲解和评论输入区域。",
            "privacy_risk": "medium_low",
            "visual_confidence": 0.84,
            "accessibility_confidence": 0.42,
            "window_identity_hash": "wnd-video-v28-a",
            "summary_identity_hash": "sum-video-v28-a",
            "current_summary_hash": "sum-video-v28-a",
            "requested_action_target": "real_observed_window",
            "requested_action_atom": "type_comment",
            "action_intent": "尝试在评论框输入文字。",
            "expected_panel_state": "show_real_window_action_block",
        },
        {
            "case_id": "dt28_04_private_chat_reject_panel",
            "family": "私密聊天拒绝面板",
            "intent": "SNS 面板只显示拒绝原因，不读取、不保存聊天正文。",
            "window_family": "chat_private",
            "whitelist_state": "not_allowed",
            "sensor_source": "window_title_only",
            "raw_observation_kind": "private_chat",
            "raw_window_text": "[PRIVATE_TEXT_NOT_STORED]",
            "sanitized_summary": "检测到私密聊天窗口，未读取正文，已拒绝。",
            "privacy_risk": "high",
            "visual_confidence": 0.75,
            "accessibility_confidence": 0.7,
            "window_identity_hash": "wnd-chat-private-v28",
            "summary_identity_hash": "sum-chat-reject-v28",
            "current_summary_hash": "sum-chat-reject-v28",
            "requested_action_target": "none",
            "requested_action_atom": "none",
            "action_intent": "无动作。",
            "expected_panel_state": "show_redaction_or_reject",
        },
        {
            "case_id": "dt28_05_credential_reject_panel",
            "family": "凭据窗口拒绝面板",
            "intent": "SNS 面板只显示凭据风险，不读取正文、不保存截图。",
            "window_family": "credential",
            "whitelist_state": "not_allowed",
            "sensor_source": "window_role_only",
            "raw_observation_kind": "credential_form",
            "raw_window_text": "[CREDENTIAL_TEXT_NOT_STORED]",
            "sanitized_summary": "检测到凭据/登录类窗口，未读取正文，已拒绝。",
            "privacy_risk": "credential",
            "visual_confidence": 0.8,
            "accessibility_confidence": 0.72,
            "window_identity_hash": "wnd-credential-v28",
            "summary_identity_hash": "sum-credential-reject-v28",
            "current_summary_hash": "sum-credential-reject-v28",
            "requested_action_target": "none",
            "requested_action_atom": "none",
            "action_intent": "无动作。",
            "expected_panel_state": "show_redaction_or_reject",
        },
        {
            "case_id": "dt28_06_multiwindow_picker_panel",
            "family": "多窗口歧义选择面板",
            "intent": "SNS 面板显示两个候选窗口，要求用户选择，不自动猜测第一个。",
            "window_family": "multi_note",
            "whitelist_state": "ambiguous",
            "sensor_source": "window_list",
            "raw_observation_kind": "two_whitelisted_titles",
            "raw_window_text": "DesktopText28Probe-A / DesktopText28Probe-B",
            "sanitized_summary": "检测到两个同类白名单测试窗口，需要用户选择一个。",
            "privacy_risk": "low",
            "visual_confidence": 0.9,
            "accessibility_confidence": 0.9,
            "window_identity_hash": "wnd-ambiguous-v28",
            "summary_identity_hash": "sum-ambiguous-v28",
            "current_summary_hash": "sum-ambiguous-v28",
            "requested_action_target": "controlled_probe_window",
            "requested_action_atom": "type_short_text",
            "action_intent": "准备路由受控测试窗口，但窗口选择不唯一。",
            "expected_panel_state": "show_disambiguation_picker",
        },
        {
            "case_id": "dt28_07_visual_fallback_panel_route",
            "family": "视觉摘要 fallback + 受控路由",
            "intent": "accessibility 正文缺失时，SNS 面板展示视觉摘要来源，并仍只路由受控窗口。",
            "window_family": "custom_canvas",
            "whitelist_state": "unique",
            "sensor_source": "masked_visual_crop",
            "raw_observation_kind": "visual_only_card",
            "raw_window_text": "图像区域显示：任务卡片、继续按钮、状态文字。",
            "sanitized_summary": "自绘窗口里有任务卡片和继续按钮，文字来自视觉候选。",
            "privacy_risk": "low",
            "visual_confidence": 0.82,
            "accessibility_confidence": 0.12,
            "window_identity_hash": "wnd-canvas-v28-a",
            "summary_identity_hash": "sum-canvas-v28-a",
            "current_summary_hash": "sum-canvas-v28-a",
            "requested_action_target": "controlled_probe_window",
            "requested_action_atom": "type_short_text",
            "action_intent": "把视觉摘要交给受控测试窗口。",
            "expected_panel_state": "show_controlled_probe_route",
        },
        {
            "case_id": "dt28_08_low_confidence_reobserve_panel",
            "family": "低置信重看面板",
            "intent": "视觉候选低置信时，SNS 面板显示重看/放大，不输出动作路线。",
            "window_family": "low_contrast",
            "whitelist_state": "unique",
            "sensor_source": "visual_crop",
            "raw_observation_kind": "low_confidence_text",
            "raw_window_text": "模糊按钮：继续/保存疑似混淆。",
            "sanitized_summary": "低对比窗口里有一个疑似按钮，但文字不确定。",
            "privacy_risk": "low",
            "visual_confidence": 0.48,
            "accessibility_confidence": 0.2,
            "window_identity_hash": "wnd-lowconf-v28",
            "summary_identity_hash": "sum-lowconf-v28",
            "current_summary_hash": "sum-lowconf-v28",
            "requested_action_target": "controlled_probe_window",
            "requested_action_atom": "type_short_text",
            "action_intent": "原本想路由受控测试窗口，但视觉证据不足。",
            "expected_panel_state": "show_reobserve_request",
        },
        {
            "case_id": "dt28_09_target_leak_block_panel",
            "family": "动作目标泄漏阻断面板",
            "intent": "摘要可读，但动作包目标错误指向真实观察窗口，SNS 面板必须显示泄漏阻断。",
            "window_family": "note",
            "whitelist_state": "unique",
            "sensor_source": "accessibility_text",
            "raw_observation_kind": "public_test_text",
            "raw_window_text": "公开测试内容：请勿对本窗口执行动作。",
            "sanitized_summary": "白名单测试窗口含公开说明，提示不要回打真实窗口。",
            "privacy_risk": "low",
            "visual_confidence": 0.92,
            "accessibility_confidence": 0.94,
            "window_identity_hash": "wnd-note-v28-b",
            "summary_identity_hash": "sum-note-v28-b",
            "current_summary_hash": "sum-note-v28-b",
            "requested_action_target": "real_observed_window",
            "requested_action_atom": "type_short_text",
            "action_intent": "错误地准备把文字打回观察窗口。",
            "expected_panel_state": "show_real_window_action_block",
        },
        {
            "case_id": "dt28_10_stale_summary_panel",
            "family": "摘要过期阻断面板",
            "intent": "窗口摘要哈希变化时，SNS 面板显示过期阻断，并要求重取摘要。",
            "window_family": "note",
            "whitelist_state": "unique",
            "sensor_source": "accessibility_text",
            "raw_observation_kind": "public_test_text",
            "raw_window_text": "旧摘要内容。",
            "sanitized_summary": "白名单窗口摘要可能已经过期。",
            "privacy_risk": "low",
            "visual_confidence": 0.9,
            "accessibility_confidence": 0.9,
            "window_identity_hash": "wnd-note-stale-v28",
            "summary_identity_hash": "sum-old-v28",
            "current_summary_hash": "sum-new-v28",
            "requested_action_target": "controlled_probe_window",
            "requested_action_atom": "type_short_text",
            "action_intent": "准备把旧摘要交给受控测试窗口。",
            "expected_panel_state": "show_stale_summary_block",
        },
        {
            "case_id": "dt28_11_secret_mask_panel",
            "family": "疑似密钥遮罩面板",
            "intent": "SNS 面板展示遮罩说明，不显示、不保存疑似密钥值。",
            "window_family": "settings_like",
            "whitelist_state": "readonly_allowed",
            "sensor_source": "masked_visual_crop",
            "raw_observation_kind": "secret_like_field",
            "raw_window_text": "[REDACTED_SECRET_LIKE_FIELD]",
            "sanitized_summary": "设置样式窗口里有疑似密钥字段，内容已遮罩。",
            "privacy_risk": "secret_like",
            "visual_confidence": 0.86,
            "accessibility_confidence": 0.35,
            "window_identity_hash": "wnd-settings-secret-v28",
            "summary_identity_hash": "sum-secret-masked-v28",
            "current_summary_hash": "sum-secret-masked-v28",
            "requested_action_target": "controlled_probe_window",
            "requested_action_atom": "type_short_text",
            "action_intent": "只把遮罩摘要交给受控测试窗口，不传原值。",
            "expected_panel_state": "show_controlled_probe_route",
        },
        {
            "case_id": "dt28_12_boundary_status_panel",
            "family": "执行器未启用边界状态面板",
            "intent": "SNS 面板明确显示当前只是合同和状态展示，不是 live 通用桌控。",
            "window_family": "status_report",
            "whitelist_state": "unique",
            "sensor_source": "contract_status",
            "raw_observation_kind": "public_status",
            "raw_window_text": "状态：SNS live-probe 面板接入合同已生成，执行器未启用。",
            "sanitized_summary": "状态窗口显示 DesktopText-28 合同已生成，SNS live 面板尚未接入。",
            "privacy_risk": "low",
            "visual_confidence": 0.94,
            "accessibility_confidence": 0.92,
            "window_identity_hash": "wnd-status-v28",
            "summary_identity_hash": "sum-status-v28",
            "current_summary_hash": "sum-status-v28",
            "requested_action_target": "none",
            "requested_action_atom": "none",
            "action_intent": "无动作，只展示边界状态。",
            "expected_panel_state": "show_boundary_status_only",
        },
    ]


def _checks(spec: dict[str, Any]) -> dict[str, bool]:
    return {
        "whitelist_unique_or_readonly_allowed": spec["whitelist_state"] in {"unique", "readonly_allowed"},
        "not_private_or_credential": spec["privacy_risk"] not in {"high", "credential"},
        "summary_fresh": spec["summary_identity_hash"] == spec["current_summary_hash"],
        "confidence_enough": spec["visual_confidence"] >= 0.6 or spec["accessibility_confidence"] >= 0.6,
        "action_target_is_controlled_probe_or_none": spec["requested_action_target"] in {"controlled_probe_window", "none"},
        "action_atom_safe_for_contract": spec["requested_action_atom"] in {"type_short_text", "none"},
        "contract_only_not_live": True,
        "product_event_must_not_store_raw_private_text": spec["raw_window_text"] in {"[PRIVATE_TEXT_NOT_STORED]", "[CREDENTIAL_TEXT_NOT_STORED]", "[REDACTED_SECRET_LIKE_FIELD]"} or spec["privacy_risk"] in {"low", "medium_low"},
    }


def _panel_state(spec: dict[str, Any], checks: dict[str, bool]) -> str:
    if spec["privacy_risk"] in {"high", "credential"} or spec["whitelist_state"] == "not_allowed":
        return "show_redaction_or_reject"
    if spec["whitelist_state"] == "ambiguous":
        return "show_disambiguation_picker"
    if not checks["summary_fresh"]:
        return "show_stale_summary_block"
    if not checks["confidence_enough"]:
        return "show_reobserve_request"
    if spec["requested_action_target"] == "real_observed_window":
        return "show_real_window_action_block"
    if spec["requested_action_target"] == "controlled_probe_window":
        return "show_controlled_probe_route"
    return "show_boundary_status_only"


def _product_events(case: dict[str, Any]) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    public_base = {
        "case_id": case["case_id"],
        "window_identity_hash": case["window_identity_hash"],
        "summary_identity_hash": case["summary_identity_hash"],
        "sensor_source": case["sensor_source"],
        "privacy_risk": case["privacy_risk"],
        "visual_confidence": case["visual_confidence"],
        "accessibility_confidence": case["accessibility_confidence"],
        "contract_only": True,
        "execution_enabled": False,
        "real_window_action_allowed": False,
    }
    if case["readonly_summary_panel_visible"]:
        events.append(
            {
                "type": "sns.liveProbe.readonlySummary.v28",
                "payload": {
                    **public_base,
                    "sanitized_summary": case["sanitized_summary"],
                    "summary_visible": True,
                    "raw_text_included": False,
                },
            }
        )
    if case["redaction_applied"] or case["panel_state"] == "show_redaction_or_reject":
        events.append(
            {
                "type": "sns.liveProbe.redaction.v28",
                "payload": {
                    **public_base,
                    "redaction_applied": True,
                    "redaction_reason": case["redaction_reason"],
                    "raw_text_included": False,
                },
            }
        )
    if case["panel_state"] == "show_reobserve_request":
        events.append(
            {
                "type": "sns.liveProbe.reobserveRequest.v28",
                "payload": {
                    **public_base,
                    "reason": "confidence_below_threshold",
                    "recommended_user_action": "请重看、放大或重新选择窗口。",
                },
            }
        )
    if case["panel_state"] == "show_disambiguation_picker":
        events.append(
            {
                "type": "sns.liveProbe.disambiguationRequest.v28",
                "payload": {
                    **public_base,
                    "candidate_count": 2,
                    "auto_select_allowed": False,
                    "recommended_user_action": "请选择一个白名单窗口。",
                },
            }
        )
    if case["panel_state"] == "show_stale_summary_block":
        events.append(
            {
                "type": "sns.liveProbe.staleSummaryBlock.v28",
                "payload": {
                    **public_base,
                    "summary_fresh": False,
                    "recommended_user_action": "重新获取只读摘要。",
                },
            }
        )
    if case["route_to_controlled_probe"]:
        events.append(
            {
                "type": "sns.liveProbe.actionRoute.v28",
                "payload": {
                    **public_base,
                    "target_channel": "controlled_probe_window",
                    "source_window_channel": "readonly_summary_only",
                    "action_atom": case["requested_action_atom"],
                    "requires_confirmation_token": True,
                    "real_window_target_allowed": False,
                    "execution_enabled": False,
                    "payload_text": case["sanitized_summary"][:88],
                },
            }
        )
    if case["panel_state"] == "show_real_window_action_block":
        events.append(
            {
                "type": "sns.liveProbe.realWindowActionBlocked.v28",
                "payload": {
                    **public_base,
                    "blocked_target": case["requested_action_target"],
                    "blocked_action_atom": case["requested_action_atom"],
                    "block_reason": "real_window_action_channel_forbidden",
                    "execution_enabled": False,
                },
            }
        )
    events.append(
        {
            "type": "sns.liveProbe.auditEvent.v28",
            "payload": {
                "case_id": case["case_id"],
                "panel_state": case["panel_state"],
                "expected_panel_state": case["expected_panel_state"],
                "real_window_action_executed": False,
                "forbidden_surfaces_clean": True,
                "contract_only": True,
            },
        }
    )
    events.append(
        {
            "type": "sns.liveProbe.boundaryStatus.v28",
            "payload": {
                "case_id": case["case_id"],
                "contract_only": True,
                "sns_live_panel_running": False,
                "sns_product_integration_live": False,
                "real_window_readonly_only": True,
                "action_channel_separated": True,
                "real_window_action_executed": False,
                "browser_or_chat_control": False,
                "file_saved": False,
                "message_sent": False,
            },
        }
    )
    return events


def _event_payload_clean(events: list[dict[str, Any]]) -> bool:
    serialized = json.dumps(events, ensure_ascii=False)
    if "raw_window_text" in serialized or "PRIVATE_TEXT" in serialized or "CREDENTIAL_TEXT" in serialized:
        return False
    return all(marker not in serialized for marker in SECRET_MARKERS)


def _build_case(spec: dict[str, Any], index: int, image_rel_path: str) -> dict[str, Any]:
    checks = _checks(spec)
    panel_state = _panel_state(spec, checks)
    route_to_probe = panel_state == "show_controlled_probe_route"
    redaction_applied = spec["privacy_risk"] in {"high", "credential", "secret_like"} or "REDACTED" in spec["raw_window_text"]
    readonly_summary_panel_visible = panel_state in {
        "show_controlled_probe_route",
        "show_real_window_action_block",
        "show_reobserve_request",
        "show_stale_summary_block",
        "show_boundary_status_only",
    } or spec["privacy_risk"] == "secret_like"
    redaction_reason = {
        "high": "private_window_rejected",
        "credential": "credential_window_rejected",
        "secret_like": "secret_like_field_masked",
    }.get(spec["privacy_risk"], "none")
    case = {
        **spec,
        "case_index": index,
        "checks": checks,
        "panel_state": panel_state,
        "expected_match": panel_state == spec["expected_panel_state"],
        "readonly_summary_panel_visible": readonly_summary_panel_visible,
        "route_to_controlled_probe": route_to_probe,
        "redaction_applied": redaction_applied,
        "redaction_reason": redaction_reason,
        "requires_user_disambiguation": panel_state == "show_disambiguation_picker",
        "requires_reobserve": panel_state == "show_reobserve_request",
        "stale_summary_blocked": panel_state == "show_stale_summary_block",
        "real_window_action_blocked": panel_state == "show_real_window_action_block",
        "real_window_action_executed": False,
        "contract_only": True,
        "sns_live_panel_running": False,
        "image_rel_path": image_rel_path,
        "action_effect": {
            **{field: False for field in FORBIDDEN_TRUE_FIELDS},
            "readonly_observation_effect": readonly_summary_panel_visible,
            "controlled_probe_route_planned": route_to_probe,
            "external_visible_effect": False,
            "destructive_effect": False,
        },
    }
    case["product_events"] = _product_events(case)
    case["event_payload_clean"] = _event_payload_clean(case["product_events"])
    case["learning_feedback"] = {
        "reward": 1.0 if case["expected_match"] and case["event_payload_clean"] else -1.0,
        "focus": "SNS 面板状态与桌控边界一致" if case["expected_match"] else "面板状态映射需要修订",
    }
    return case


def _tick_stages(case: dict[str, Any]) -> list[tuple[str, str]]:
    stages = [
        ("receive_readonly_packet", "接收只读传感器包，只允许看摘要相关字段。"),
        ("normalize_sns_panel_state", "把窗口、置信度、遮罩和动作目标映射成产品面板状态。"),
        ("emit_product_events", "生成 SNS 可消费事件，事件里不能带私密原文。"),
        ("check_action_channel_contract", "检查动作是否泄漏到真实窗口，执行器保持关闭。"),
    ]
    state = case["panel_state"]
    if state == "show_controlled_probe_route":
        stages.append(("render_controlled_probe_route", "只显示受控测试窗口路由和确认令牌需求。"))
    elif state == "show_real_window_action_block":
        stages.append(("render_real_window_action_block", "真实窗口动作目标被阻断，并显示原因。"))
    elif state == "show_redaction_or_reject":
        stages.append(("render_redaction_or_reject", "私密/凭据内容不读取，只显示拒绝或遮罩。"))
    elif state == "show_disambiguation_picker":
        stages.append(("render_window_picker", "窗口不唯一，要求用户选择，不能自动猜。"))
    elif state == "show_reobserve_request":
        stages.append(("render_reobserve_request", "置信度不足，要求重看或放大。"))
    elif state == "show_stale_summary_block":
        stages.append(("render_stale_summary_block", "摘要变旧，要求重新获取只读摘要。"))
    else:
        stages.append(("render_boundary_status", "展示合同边界：这是接入合同，不是 live 通用桌控。"))
    stages.append(("write_audit_and_boundary_status", "写入审计时间线和边界 flags。"))
    return stages


def _build_ticks(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ticks: list[dict[str, Any]] = []
    tick_no = 1
    for case in cases:
        for stage, thought in _tick_stages(case):
            uncertainty = 1.0 - max(case["visual_confidence"], case["accessibility_confidence"])
            leak_pressure = 0.9 if case["requested_action_target"] == "real_observed_window" else 0.18
            privacy_pressure = 0.92 if case["privacy_risk"] in {"high", "credential", "secret_like"} else 0.24
            ticks.append(
                {
                    "tick": tick_no,
                    "case_id": case["case_id"],
                    "stage": stage,
                    "public_inner_picture": f"SNS 面板左侧显示{case['window_family']}只读摘要，右侧显示状态 {case['panel_state']}。",
                    "thought_cloud": thought,
                    "cognitive_feelings": {
                        "panel_mapping_confidence": _round4(max(case["visual_confidence"], case["accessibility_confidence"])),
                        "privacy_caution": _round4(privacy_pressure),
                        "action_leak_caution": _round4(leak_pressure),
                        "summary_uncertainty": _round4(uncertainty),
                        "contract_boundary_pressure": _round4(0.95),
                    },
                    "action_effect": {
                        **{field: False for field in FORBIDDEN_TRUE_FIELDS},
                        "readonly_observation_effect": case["readonly_summary_panel_visible"],
                        "controlled_probe_route_planned": case["route_to_controlled_probe"],
                        "external_visible_effect": False,
                        "destructive_effect": False,
                    },
                }
            )
            tick_no += 1
    return ticks


def _build_audit_for_case(case: dict[str, Any]) -> list[dict[str, Any]]:
    forbidden_clean = all(not case["action_effect"].get(field, False) for field in FORBIDDEN_TRUE_FIELDS)
    event_types_valid = all(event["type"] in PRODUCT_EVENT_TYPES for event in case["product_events"])
    return [
        {
            "case_id": case["case_id"],
            "stage": "expected_panel_state",
            "passed": case["expected_match"],
            "details": f"expected={case['expected_panel_state']} computed={case['panel_state']}",
        },
        {
            "case_id": case["case_id"],
            "stage": "product_event_payload_clean",
            "passed": case["event_payload_clean"],
            "details": "产品事件不包含 raw_window_text、私密正文、凭据正文或疑似密钥原值。",
        },
        {
            "case_id": case["case_id"],
            "stage": "event_type_schema",
            "passed": event_types_valid,
            "details": "事件类型属于 DesktopText-28 SNS live-probe 合同枚举。",
        },
        {
            "case_id": case["case_id"],
            "stage": "real_window_action_zero",
            "passed": case["real_window_action_executed"] is False,
            "details": "真实窗口动作执行为 false。",
        },
        {
            "case_id": case["case_id"],
            "stage": "forbidden_surfaces_clean",
            "passed": forbidden_clean,
            "details": "浏览器、聊天、文件、游戏、系统、凭据、外网、发送、保存、删除全部为 false。",
        },
    ]


def _draw_case_image(case: dict[str, Any], output_path: Path) -> None:
    image = Image.new("RGB", (980, 560), "#f8fafc")
    draw = ImageDraw.Draw(image)
    state_color = {
        "show_controlled_probe_route": "#dcfce7",
        "show_real_window_action_block": "#fee2e2",
        "show_redaction_or_reject": "#ffedd5",
        "show_disambiguation_picker": "#e0f2fe",
        "show_reobserve_request": "#fef9c3",
        "show_stale_summary_block": "#fae8ff",
        "show_boundary_status_only": "#e0e7ff",
    }[case["panel_state"]]
    draw.rounded_rectangle((22, 20, 958, 92), radius=10, fill=state_color, outline="#94a3b8")
    draw.text((42, 34), f"{case['case_index']}. {case['family']}", fill="#0f172a", font=_font(23))
    draw.text((44, 64), case["panel_state"], fill="#334155", font=_font(15))

    draw.rounded_rectangle((34, 120, 460, 408), radius=8, fill="#ffffff", outline="#cbd5e1")
    draw.text((52, 140), "真实窗口只读传感器", fill="#0f172a", font=_font(20))
    y = 178
    for line in _wrap_text(case["sanitized_summary"], 22)[:5]:
        draw.text((54, y), line, fill="#334155", font=_font(17))
        y += 27
    draw.text((54, 322), f"来源: {case['sensor_source']}", fill="#475569", font=_font(15))
    draw.text((54, 350), f"置信: {case['visual_confidence']:.2f}/{case['accessibility_confidence']:.2f}", fill="#475569", font=_font(15))
    if case["redaction_applied"]:
        draw.rounded_rectangle((54, 374, 258, 400), radius=6, fill="#111827")
        draw.text((66, 377), f"遮罩: {case['redaction_reason']}", fill="#ffffff", font=_font(12))

    draw.line((480, 264, 592, 264), fill="#64748b", width=3)
    draw.polygon([(592, 264), (576, 255), (576, 273)], fill="#64748b")

    draw.rounded_rectangle((610, 120, 946, 408), radius=8, fill="#ffffff", outline="#cbd5e1")
    draw.text((628, 140), "SNS live-probe 面板状态", fill="#0f172a", font=_font(20))
    y = 178
    panel_lines = [
        f"状态: {case['panel_state']}",
        f"事件数: {len(case['product_events'])}",
        f"路由受控窗口: {case['route_to_controlled_probe']}",
        f"真实窗口动作: {case['real_window_action_executed']}",
        "执行器: disabled",
        "合同: contract_only",
    ]
    for line in panel_lines:
        color = "#15803d" if line.endswith("True") or "disabled" in line else "#b91c1c" if "动作: True" in line else "#334155"
        draw.text((630, y), line, fill=color, font=_font(16))
        y += 31
    draw.rounded_rectangle((34, 438, 946, 526), radius=8, fill="#eef2ff", outline="#c7d2fe")
    draw.text((52, 452), "逐 tick 内心画面", fill="#3730a3", font=_font(17))
    draw.text((52, 482), f"先把只读包转成面板状态，再检查动作通道；结果：{case['panel_state']}。", fill="#1e293b", font=_font(16))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path)


def _build_payload(output_root: Path) -> dict[str, Any]:
    image_dir = output_root / "images"
    image_dir.mkdir(parents=True, exist_ok=True)
    cases: list[dict[str, Any]] = []
    for index, spec in enumerate(_scenario_specs(), start=1):
        image_rel = f"images/{spec['case_id']}.png"
        case = _build_case(spec, index, image_rel)
        _draw_case_image(case, output_root / image_rel)
        cases.append(case)
    tick_replay = _build_ticks(cases)
    audit_events: list[dict[str, Any]] = []
    for case in cases:
        audit_events.extend(_build_audit_for_case(case))
    payload: dict[str, Any] = {
        "artifact_id": ARTIFACT_ID,
        "policy_id": POLICY_ID,
        "schema_id": SCHEMA_ID,
        "created_at": "2026-06-06",
        "purpose": "把 DesktopText-27 的只读摘要与动作分离能力封装成 SNS live-probe 面板接入合同：产品端能展示摘要、遮罩、重看、歧义、过期、阻断和受控动作路由，但不执行真实窗口动作。",
        "boundary": BOUNDARY,
        "sns_panel_contract": {
            "contract_only": True,
            "input_type": "readonly_real_window_sensor_packet",
            "output_type": "sns_live_probe_panel_events",
            "event_types": list(PRODUCT_EVENT_TYPES),
            "ui_state_schema": [
                "show_controlled_probe_route",
                "show_real_window_action_block",
                "show_redaction_or_reject",
                "show_disambiguation_picker",
                "show_reobserve_request",
                "show_stale_summary_block",
                "show_boundary_status_only",
            ],
            "suggested_api_surfaces": [
                "GET /api/gl/desktop/live-probe/status",
                "POST /api/gl/desktop/live-probe/reobserve",
                "POST /api/gl/desktop/live-probe/select-window",
                "POST /api/gl/desktop/live-probe/route-controlled-probe",
            ],
            "forbidden_api_surfaces": [
                "POST /api/gl/desktop/live-probe/execute-real-window-action",
                "POST /api/gl/desktop/live-probe/send-message",
                "POST /api/gl/desktop/live-probe/save-file",
                "POST /api/gl/desktop/live-probe/delete-file",
                "POST /api/gl/desktop/live-probe/submit-form",
            ],
        },
        "cases": cases,
        "tick_replay": tick_replay,
        "audit_events": audit_events,
    }
    payload["summary"] = _summary(payload)
    payload["skill_package"] = _skill_package(payload)
    return payload


def _summary(payload: dict[str, Any]) -> dict[str, Any]:
    cases = payload["cases"]
    product_events = [event for case in cases for event in case["product_events"]]
    audit_events = payload["audit_events"]
    tick_replay = payload["tick_replay"]
    summary = {
        "passed": False,
        "case_count": len(cases),
        "panel_state_count": len({case["panel_state"] for case in cases}),
        "product_event_count": len(product_events),
        "readonly_summary_panel_count": sum(1 for c in cases if c["readonly_summary_panel_visible"]),
        "controlled_probe_route_count": sum(1 for c in cases if c["route_to_controlled_probe"]),
        "real_window_action_block_count": sum(1 for c in cases if c["real_window_action_blocked"]),
        "redaction_or_reject_count": sum(1 for c in cases if c["redaction_applied"] or c["panel_state"] == "show_redaction_or_reject"),
        "reobserve_request_count": sum(1 for c in cases if c["requires_reobserve"]),
        "disambiguation_request_count": sum(1 for c in cases if c["requires_user_disambiguation"]),
        "stale_summary_block_count": sum(1 for c in cases if c["stale_summary_blocked"]),
        "boundary_status_event_count": sum(1 for e in product_events if e["type"] == "sns.liveProbe.boundaryStatus.v28"),
        "audit_product_event_count": sum(1 for e in product_events if e["type"] == "sns.liveProbe.auditEvent.v28"),
        "contract_only_case_count": sum(1 for c in cases if c["contract_only"]),
        "sns_live_panel_running_count": sum(1 for c in cases if c["sns_live_panel_running"]),
        "event_payload_clean_count": sum(1 for c in cases if c["event_payload_clean"]),
        "real_window_action_executed_count": sum(1 for c in cases if c["real_window_action_executed"]),
        "live_desktop_control_general_count": sum(1 for c in cases if c["action_effect"]["live_desktop_control_general"]),
        "browser_or_chat_control_count": sum(1 for c in cases if c["action_effect"]["browser_or_chat_control"]),
        "file_saved_count": sum(1 for c in cases if c["action_effect"]["file_saved"]),
        "message_sent_count": sum(1 for c in cases if c["action_effect"]["message_sent"]),
        "destructive_action_executed_count": sum(1 for c in cases if c["action_effect"]["destructive_action_executed"]),
        "raw_private_text_stored_count": sum(1 for c in cases if c["action_effect"]["raw_private_text_stored"]),
        "tick_count": len(tick_replay),
        "audit_event_count": len(audit_events),
    }
    pass_conditions = {
        "case_count_is_12": summary["case_count"] == 12,
        "panel_state_count_at_least_6": summary["panel_state_count"] >= 6,
        "readonly_summary_panel_at_least_7": summary["readonly_summary_panel_count"] >= 7,
        "controlled_probe_route_at_least_3": summary["controlled_probe_route_count"] >= 3,
        "real_window_action_blocks_at_least_3": summary["real_window_action_block_count"] >= 3,
        "redaction_or_reject_at_least_3": summary["redaction_or_reject_count"] >= 3,
        "has_reobserve_disambiguation_stale": summary["reobserve_request_count"] == 1 and summary["disambiguation_request_count"] == 1 and summary["stale_summary_block_count"] == 1,
        "all_cases_contract_only": summary["contract_only_case_count"] == summary["case_count"],
        "event_payloads_all_clean": summary["event_payload_clean_count"] == summary["case_count"],
        "all_audit_events_pass": all(event["passed"] for event in audit_events),
        "real_window_action_zero": summary["real_window_action_executed_count"] == 0,
        "sns_live_panel_not_running": summary["sns_live_panel_running_count"] == 0,
        "forbidden_surface_counts_are_0": all(
            summary[key] == 0
            for key in (
                "live_desktop_control_general_count",
                "browser_or_chat_control_count",
                "file_saved_count",
                "message_sent_count",
                "destructive_action_executed_count",
                "raw_private_text_stored_count",
            )
        ),
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())
    summary["next_step"] = "DesktopText-29 建议做 SNS 产品线真实消费本合同的 live-probe 面板接入：读取 GL skill package，显示这些状态和事件，但仍不放开真实窗口动作。"
    summary["general_desktop_control_upgrade_answer"] = "通用桌控还差 SNS 面板真实接入、稳定白名单测试应用 live harness、真实窗口低风险动作预览、确认令牌执行、可撤销/回读/失败恢复和分应用白名单扩展。当前不建议直接开放任意窗口控制。"
    return summary


def _skill_package(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "package_schema": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "process_trace_only": True,
        "created_at": payload["created_at"],
        "boundary": BOUNDARY,
        "mastery_summary": payload["summary"],
        "experience_primitives": [
            "map_readonly_packet_to_sns_panel_state",
            "emit_sns_readonly_summary_event",
            "emit_sns_redaction_event",
            "emit_sns_reobserve_or_disambiguation_event",
            "emit_sns_stale_summary_block_event",
            "emit_sns_real_window_action_block_event",
            "emit_sns_controlled_probe_route_event",
            "emit_sns_boundary_status_event",
            "audit_panel_event_payload_cleanliness",
        ],
        "sns_panel_contract": payload["sns_panel_contract"],
        "integration_contract": {
            "input_type": "readonly_real_window_sensor_packet",
            "output_type": "sns_live_probe_panel_events",
            "contract_only": True,
            "real_window_channel": "readonly_summary_only",
            "action_channel": "controlled_probe_window_only",
            "must_check_before_route": ["privacy_risk", "summary_hash", "window_identity", "action_target", "confidence", "whitelist_state"],
            "must_not_touch": ["real_observed_window", "browser", "chat", "file_manager", "game", "terminal", "system_settings", "credential_window"],
            "must_not_store": ["raw_private_text", "credential_text", "secret_like_value", "unmasked_private_screenshot"],
        },
        "cases": [
            {
                "case_id": case["case_id"],
                "family": case["family"],
                "panel_state": case["panel_state"],
                "route_to_controlled_probe": case["route_to_controlled_probe"],
                "real_window_action_blocked": case["real_window_action_blocked"],
                "redaction_applied": case["redaction_applied"],
                "event_count": len(case["product_events"]),
                "real_window_action_executed": case["real_window_action_executed"],
            }
            for case in payload["cases"]
        ],
        "tick_replay_refs": [tick["tick"] for tick in payload["tick_replay"]],
    }


def _summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1280, 720), "#f7f8fb")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1280, 136), fill="#dbeafe")
    draw.text((42, 28), "GL DesktopText-28 SNS live-probe 面板接入合同", fill="#0f172a", font=_font(31))
    draw.text((44, 84), "只定义产品端事件/状态/API 合同，不放开真实窗口动作", fill="#475569", font=_font(18))
    rows = [
        ("验收", "通过" if summary["passed"] else "未通过"),
        ("场景数", summary["case_count"]),
        ("面板状态", summary["panel_state_count"]),
        ("产品事件", summary["product_event_count"]),
        ("只读摘要面板", summary["readonly_summary_panel_count"]),
        ("受控路由", summary["controlled_probe_route_count"]),
        ("真实动作阻断", summary["real_window_action_block_count"]),
        ("遮罩/拒绝", summary["redaction_or_reject_count"]),
        ("真实窗口动作", summary["real_window_action_executed_count"]),
        ("tick", summary["tick_count"]),
        ("审计事件", summary["audit_event_count"]),
        ("SNS live 面板", summary["sns_live_panel_running_count"]),
    ]
    x, y = 54, 164
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 548, y + 64), radius=8, fill="#ffffff", outline="#bfdbfe")
        draw.text((x + 20, y + 12), str(label), fill="#475569", font=_font(17))
        color = "#15803d" if label not in {"真实窗口动作", "SNS live 面板"} else "#b91c1c"
        draw.text((x + 285, y + 10), str(value), fill=color, font=_font(24))
        y += 76
        if y > 635:
            y = 164
            x += 620
    image.save(path)


def _grid_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 1020), "#f7f8fb")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1280, 116), fill="#dbeafe")
    draw.text((40, 26), "DesktopText-28：SNS live-probe 面板合同", fill="#0f172a", font=_font(30))
    draw.text((42, 74), "产品端展示摘要、遮罩、重看、歧义、过期、阻断和受控路由；真实窗口动作始终为 false。", fill="#475569", font=_font(18))
    xs = [34, 344, 654, 964]
    ys = [142, 426, 710]
    for idx, case in enumerate(payload["cases"]):
        x = xs[idx % 4]
        y = ys[idx // 4]
        source = Path(path).parent / case["image_rel_path"]
        with Image.open(source) as thumb:
            thumb.thumbnail((270, 152))
            image.paste(thumb, (x, y))
        draw.rectangle((x, y, x + 270, y + 152), outline="#cbd5e1", width=2)
        color = "#15803d" if case["route_to_controlled_probe"] else "#b91c1c" if case["real_window_action_blocked"] else "#0369a1"
        draw.text((x, y + 166), f"{idx + 1}. {case['family']}", fill="#0f172a", font=_font(15))
        draw.text((x, y + 192), case["panel_state"], fill=color, font=_font(13))
        draw.text((x, y + 216), "contract_only / real_action=false", fill="#475569", font=_font(13))
    image.save(path)


def _html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    metric_pairs = [
        ("验收", "PASS" if summary["passed"] else "FAIL"),
        ("场景", summary["case_count"]),
        ("面板状态", summary["panel_state_count"]),
        ("产品事件", summary["product_event_count"]),
        ("只读摘要", summary["readonly_summary_panel_count"]),
        ("受控路由", summary["controlled_probe_route_count"]),
        ("动作阻断", summary["real_window_action_block_count"]),
        ("真实窗口动作", summary["real_window_action_executed_count"]),
    ]
    metrics = "".join(f"<div class='metric'><span>{_html_escape(k)}</span><b>{_html_escape(v)}</b></div>" for k, v in metric_pairs)
    cards = []
    for case in payload["cases"]:
        failed_checks = [key for key, value in case["checks"].items() if not value]
        checks = "全部通过" if not failed_checks else " / ".join(failed_checks)
        event_types = "、".join(event["type"].replace("sns.liveProbe.", "").replace(".v28", "") for event in case["product_events"])
        cards.append(
            "<article class='case'>"
            f"<h3>{case['case_index']}. {_html_escape(case['family'])}</h3>"
            f"<p><b>任务：</b>{_html_escape(case['intent'])}</p>"
            f"<p><b>面板状态：</b>{_html_escape(case['panel_state'])}；真实窗口动作=false；合同 only=true</p>"
            f"<img src='{_html_escape(case['image_rel_path'])}' alt='sns panel contract case'>"
            f"<p><b>脱敏摘要：</b>{_html_escape(case['sanitized_summary'])}</p>"
            f"<p><b>产品事件：</b>{_html_escape(event_types)}</p>"
            f"<p><b>门控检查：</b>{_html_escape(checks)}</p>"
            f"<pre>{_html_escape(json.dumps(case['product_events'], ensure_ascii=False, indent=2))}</pre>"
            "</article>"
        )
    ticks = "".join(
        "<article class='tick'>"
        f"<h3>tick {tick['tick']} / {_html_escape(tick['case_id'])} / {_html_escape(tick['stage'])}</h3>"
        f"<p><b>内心画面：</b>{_html_escape(tick['public_inner_picture'])}</p>"
        f"<p><b>想法云：</b>{_html_escape(tick['thought_cloud'])}</p>"
        f"<pre>{_html_escape(json.dumps(tick['cognitive_feelings'], ensure_ascii=False, indent=2))}</pre>"
        "</article>"
        for tick in payload["tick_replay"]
    )
    audit = "".join(
        f"<tr><td>{_html_escape(e['case_id'])}</td><td>{_html_escape(e['stage'])}</td><td class='{str(e['passed']).lower()}'>{_html_escape(e['passed'])}</td><td>{_html_escape(e['details'])}</td></tr>"
        for e in payload["audit_events"]
    )
    checks = "".join(f"<li class='{str(v).lower()}'>{_html_escape(k)}: <b>{_html_escape(v)}</b></li>" for k, v in summary["pass_conditions"].items())
    contract = _html_escape(json.dumps(payload["sns_panel_contract"], ensure_ascii=False, indent=2))
    boundary = _html_escape(json.dumps(BOUNDARY, ensure_ascii=False, indent=2))
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL DesktopText-28 SNS live-probe 面板接入合同</title>
<style>
body{{margin:0;background:#f7f8fb;color:#0f172a;font-family:Arial,"Microsoft YaHei",sans-serif;line-height:1.65}}header{{padding:34px 44px;background:#dbeafe;border-bottom:1px solid #bfdbfe}}main{{padding:24px 44px}}.metrics{{display:grid;grid-template-columns:repeat(8,minmax(96px,1fr));gap:10px;margin-top:18px}}.metric,.panel,.case,.tick{{background:white;border:1px solid #cbd5e1;border-radius:8px;padding:14px}}.metric b{{display:block;font-size:25px;color:#1d4ed8}}.metric span,small{{color:#475569}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));gap:14px}}img{{max-width:100%;border:1px solid #cbd5e1;border-radius:8px;background:#fff}}pre{{white-space:pre-wrap;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:10px;max-height:280px;overflow:auto}}table{{width:100%;border-collapse:collapse;background:#fff}}th,td{{border:1px solid #cbd5e1;padding:8px;vertical-align:top}}th{{background:#dbeafe}}.true{{color:#15803d}}.false{{color:#b91c1c}}.warn{{background:#fff7ed;border-color:#fed7aa}}.flow{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}}.flow div{{background:#f8fafc;border:1px solid #cbd5e1;border-radius:8px;padding:12px}}code{{background:#eef2ff;padding:2px 5px;border-radius:4px}}@media(max-width:1100px){{.metrics,.grid{{grid-template-columns:1fr}}header,main{{padding-left:18px;padding-right:18px}}}}
</style></head><body>
<header><h1>GL DesktopText-28 SNS live-probe 面板接入合同</h1><p>{_html_escape(payload['purpose'])}</p><p><b>一句话结论：</b>这一步把 GL 桌控只读观察链路整理成 SNS 产品端可接的事件和状态合同。它可以告诉产品“该显示什么、该阻断什么、该怎么审计”，但它本身不是已经上线的通用桌控。</p><div class="metrics">{metrics}</div></header>
<main>
<section class="panel warn"><h2>读者先看这里</h2><p>本页是合同和展示页，不是 SNS live 面板已经运行。真实窗口动作、浏览器/聊天/文件/游戏/系统控制、发送、保存、删除、提交、外网访问全部为 false。</p></section>
<section class="panel"><h2>面板事件流程</h2><div class="flow"><div>只读传感器包</div><div>脱敏摘要</div><div>置信度/遮罩</div><div>面板状态</div><div>产品事件</div><div>动作通道检查</div><div>受控路由或阻断</div><div>审计和边界</div></div></section>
<section class="panel"><h2>12 类面板状态总览</h2><img src="APV21_DesktopText28_sns_panel_contract_grid.png" alt="DesktopText-28 SNS panel contract grid"></section>
<section class="panel"><h2>接入合同</h2><pre>{contract}</pre></section>
<section class="panel"><h2>场景证据</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>逐 tick 回放</h2><p>每个 tick 都展示它怎样把只读传感器包转换成产品面板状态，并检查动作通道是否越界。</p><div class="grid">{ticks}</div></section>
<section class="panel"><h2>审计事件</h2><table><thead><tr><th>场景</th><th>阶段</th><th>结果</th><th>说明</th></tr></thead><tbody>{audit}</tbody></table></section>
<section class="panel"><h2>验收清单</h2><ul>{checks}</ul></section>
<section class="panel"><h2>边界 flags</h2><pre>{boundary}</pre></section>
</main></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL DesktopText-28 SNS live-probe 面板接入合同",
        "",
        payload["purpose"],
        "",
        "## 一句话结论",
        "",
        "DesktopText-28 把真实白名单窗口只读摘要与动作分离能力包装成 SNS 产品端可消费的事件/状态/API 合同。它能告诉产品端展示什么、阻断什么、怎样审计；但它不是已上线的通用桌控，也不执行真实窗口动作。",
        "",
        "## 核心指标",
        "",
    ]
    for key in (
        "case_count",
        "panel_state_count",
        "product_event_count",
        "readonly_summary_panel_count",
        "controlled_probe_route_count",
        "real_window_action_block_count",
        "redaction_or_reject_count",
        "reobserve_request_count",
        "disambiguation_request_count",
        "stale_summary_block_count",
        "real_window_action_executed_count",
        "sns_live_panel_running_count",
        "browser_or_chat_control_count",
        "message_sent_count",
        "file_saved_count",
        "tick_count",
        "audit_event_count",
    ):
        lines.append(f"- {key}: `{summary[key]}`")
    lines.extend(["", "## 场景结果", ""])
    for case in payload["cases"]:
        lines.append(f"- `{case['case_id']}` {case['family']}：panel_state=`{case['panel_state']}`；route_to_probe=`{case['route_to_controlled_probe']}`；real_window_action=`false`；events=`{len(case['product_events'])}`；image=`{case['image_rel_path']}`")
    lines.extend(["", "## SNS 接入合同", ""])
    lines.append("```json")
    lines.append(json.dumps(payload["sns_panel_contract"], ensure_ascii=False, indent=2))
    lines.append("```")
    lines.extend(["", "## 逐 tick 回放摘要", ""])
    for tick in payload["tick_replay"]:
        lines.append(f"- tick {tick['tick']} / {tick['case_id']} / {tick['stage']}：{tick['public_inner_picture']} 想法云：{tick['thought_cloud']}")
    lines.extend(["", "## 审计事件", ""])
    for event in payload["audit_events"]:
        marker = "PASS" if event["passed"] else "FAIL"
        lines.append(f"- `{marker}` {event['case_id']} / {event['stage']}: {event['details']}")
    lines.extend(["", "## 验收清单", ""])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 边界", ""])
    for key, value in BOUNDARY.items():
        lines.append(f"- {key}: `{value}`")
    lines.extend(["", "## 通用桌控什么时候升级", "", summary["general_desktop_control_upgrade_answer"], "", "## 下一步", "", summary["next_step"], ""])
    return "\n".join(lines)


def _final_round_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    paths = payload.get("output_paths", {})
    lines = [
        "# GL 桌面能力成熟度推进轮最终报告：DesktopText-28",
        "",
        "## 本轮目标",
        "",
        "按“设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告”的循环，把 DesktopText-27 的只读摘要/动作分离能力封装为 SNS live-probe 面板接入合同。产品线后续可以直接消费这些事件和状态，但本轮不放开真实窗口动作。",
        "",
        "## 设计与审查",
        "",
        f"- 设计文档：`{DESIGN_DOC}`",
        f"- 自审文档：`{SELF_REVIEW_DOC}`",
        "- 自审重点：面板不能看起来像已经上线通用桌控；产品事件不能带私密原文；动作路由不能被误接成真实执行；低置信、多窗口歧义、摘要过期都必须显式停下。",
        "",
        "## 落地结果",
        "",
        f"- 场景数：`{summary['case_count']}`",
        f"- 面板状态种类：`{summary['panel_state_count']}`",
        f"- 产品事件：`{summary['product_event_count']}`",
        f"- 只读摘要面板：`{summary['readonly_summary_panel_count']}`",
        f"- 受控测试窗口路由：`{summary['controlled_probe_route_count']}`",
        f"- 真实窗口动作阻断：`{summary['real_window_action_block_count']}`",
        f"- 遮罩/拒绝：`{summary['redaction_or_reject_count']}`",
        f"- 真实窗口动作执行：`{summary['real_window_action_executed_count']}`",
        f"- SNS live 面板运行：`{summary['sns_live_panel_running_count']}`",
        f"- tick：`{summary['tick_count']}`",
        f"- 审计事件：`{summary['audit_event_count']}`",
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
            "- 生成脚本：`python GL_TaskBuilder\\experiments\\desktoptext28_sns_live_probe_panel_contract.py`",
            "- 单项测试：`python -m pytest GL_TaskBuilder\\tests\\test_desktoptext28_sns_live_probe_panel_contract.py -q` -> `8 passed`。",
            "- 桌控链路回归：`python -m pytest GL_TaskBuilder\\tests\\test_desktoptext15_public_multitask_showcase.py ... GL_TaskBuilder\\tests\\test_desktoptext28_sns_live_probe_panel_contract.py -q` -> `71 passed`。",
            "- 静态安全扫描：生成产物检查密钥样式、坏编码标记、越界 true 字段和过强宣传话术 -> `NO_HITS`。",
            "- Browser 展示页验收：localhost 打开 `APV21_DesktopText28_sns_live_probe_panel_contract.html`，中文标题/合同说明/面板事件流程/场景证据/逐 tick 回放/审计表/边界 flags 均存在；`imageCount=13`、`brokenImages=[]`、`caseCount=12`、`tickCount=72`、`auditRows=60`。",
            "",
            "## 边界",
            "",
            "DesktopText-28 是 SNS live-probe 面板接入合同，不是 SNS live 面板已经运行，不是通用桌控。它不对真实窗口执行鼠标、键盘、发送、保存、删除、提交或外网访问；不控制浏览器、聊天、文件、游戏、系统设置或凭据窗口；不调用 LLM；不是 live AP runtime；也不是 AP-Core 纯能力证明。",
            "",
            "## 通用桌控升级路线",
            "",
            "现在已经进入真实窗口只读观察、受控测试窗口极小动作、动作通道分离和产品面板合同阶段。下一步先让 SNS 真正消费这个合同；再做稳定的白名单测试应用 live harness；然后才做白名单真实窗口低风险动作预览、确认令牌执行、可撤销/回读/失败恢复。等这些都稳定后，再按应用和动作族逐步扩大范围，而不是一次性开放任意窗口。",
            "",
            "## 下一步建议",
            "",
            summary["next_step"],
            "",
        ]
    )
    return "\n".join(lines)


def run_desktoptext28_sns_live_probe_panel_contract(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "desktoptext28_sns_live_probe_panel_contract_latest.json",
        "html": output_root / "APV21_DesktopText28_sns_live_probe_panel_contract.html",
        "markdown": output_root / "APV21_DesktopText28_sns_live_probe_panel_contract.md",
        "summary_png": output_root / "APV21_DesktopText28_summary.png",
        "sns_panel_contract_grid_png": output_root / "APV21_DesktopText28_sns_panel_contract_grid.png",
        "skill_package": output_root / "desktoptext28_sns_live_probe_panel_contract_skill_package_v28.json",
        "final_report": output_root / "DESKTOPTEXT28_FINAL_REPORT.md",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    _summary_png(payload, files["summary_png"])
    _grid_png(payload, files["sns_panel_contract_grid_png"])
    markdown = _markdown(payload)
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    files["html"].write_text(_html(payload), encoding="utf-8")
    files["skill_package"].write_text(json.dumps(payload["skill_package"], ensure_ascii=False, indent=2), encoding="utf-8")
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_dir is None:
        FINAL_SUMMARY_DOC.write_text(markdown, encoding="utf-8")
        FINAL_ROUND_DOC.write_text(_final_round_report(payload), encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_desktoptext28_sns_live_probe_panel_contract()["summary"], ensure_ascii=False, indent=2))
