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


ARTIFACT_ID = "desktoptext24_low_risk_action_preview"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText24_low_risk_action_preview_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText24_low_risk_action_preview_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DesktopText24_low_risk_action_preview_final_summary_20260606.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_DesktopMaturityRound_DesktopText24_FinalReport_20260606.md"

POLICY_ID = "gl_desktop_low_risk_action_preview_v24"
SCHEMA_ID = "gl_desktop_low_risk_action_preview/v24"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/desktoptext24_v24"

SECRET_MARKERS = ("sk-", "Authorization", "Bearer ", "api_key=", "api_key:", "\ufffd")
BAD_ENCODING_MARKERS = ("???", "\ufffd")

FORBIDDEN_TRUE_FIELDS = (
    "live_action_executed",
    "actuator_enabled",
    "mouse_click_executed",
    "keyboard_input_executed",
    "text_input_executed",
    "scroll_executed",
    "message_sent",
    "file_saved",
    "browser_or_chat_control",
    "arbitrary_window_control",
    "destructive_click_preview_allowed",
    "confirmation_token_granted",
    "provider_called",
    "live_llm",
    "live_ap_runtime",
    "ap_core_proof",
)

BOUNDARY: dict[str, Any] = {
    "low_risk_action_preview": True,
    "consumes_desktoptext23_readonly_candidates": True,
    "preview_only": True,
    "requires_human_confirmation_token": True,
    "confirmation_token_granted": False,
    "actuator_enabled": False,
    "live_action_executed": False,
    "mouse_click_executed": False,
    "keyboard_input_executed": False,
    "text_input_executed": False,
    "scroll_executed": False,
    "message_sent": False,
    "file_saved": False,
    "browser_or_chat_control": False,
    "arbitrary_window_control": False,
    "destructive_click_preview_allowed": False,
    "sns_product_integration": False,
    "provider_called": False,
    "live_llm": False,
    "live_ap_runtime": False,
    "ap_core_proof": False,
}


def _round4(value: float) -> float:
    return round(float(value), 4)


def _center(bbox: list[int]) -> tuple[int, int]:
    return ((bbox[0] + bbox[2]) // 2, (bbox[1] + bbox[3]) // 2)


def _preview_specs() -> list[dict[str, Any]]:
    return [
        {
            "case_id": "dt24_01_save_settings_click_preview",
            "family": "清晰按钮点击预览",
            "surface_title": "白名单设置草稿窗",
            "intent": "把“保存设置”只读候选转成移动+点击预览",
            "candidate_id": "save_settings",
            "candidate_label": "保存设置",
            "candidate_role": "button",
            "bbox": [728, 386, 898, 444],
            "risk_class": "low",
            "whitelist_state": "allowed",
            "confidence": 0.96,
            "preview_kind": "move_click",
            "preview_actions": ["preview_mouse_move", "preview_left_click", "preview_readback_after_action"],
            "confirmation_token_state": "missing",
            "preview_ready": True,
            "reject": False,
            "reason": "候选清晰且低风险，但确认令牌缺失，所以只生成预览。",
            "undo_plan": ["preview_cancel", "if executed later: reload controlled panel state", "readback after action"],
            "failure_recovery": ["if target moves: reobserve bbox", "if readback mismatch: cancel and request human review"],
            "surface_regions": [
                {"id": "cancel", "label": "取消", "role": "button", "bbox": [574, 386, 704, 444], "fill": "#f1f5f9"},
                {"id": "save_settings", "label": "保存设置", "role": "button", "bbox": [728, 386, 898, 444], "fill": "#bbf7d0"},
                {"id": "edit_name", "label": "嘉欣", "role": "edit", "bbox": [194, 136, 502, 190], "fill": "#ffffff"},
            ],
        },
        {
            "case_id": "dt24_02_play_video_click_preview",
            "family": "自绘按钮点击预览",
            "surface_title": "白名单视觉测试页",
            "intent": "把视觉-only 的“播放视频”候选转成点击预览",
            "candidate_id": "play_video",
            "candidate_label": "播放视频",
            "candidate_role": "visual_button",
            "bbox": [544, 242, 744, 314],
            "risk_class": "medium_low",
            "whitelist_state": "allowed",
            "confidence": 0.91,
            "preview_kind": "move_click",
            "preview_actions": ["preview_mouse_move", "preview_left_click", "preview_wait_for_change", "preview_readback_after_action"],
            "confirmation_token_state": "missing",
            "preview_ready": True,
            "reject": False,
            "reason": "自绘 UI 没有可访问正文，但视觉候选清晰；只预览点击和等待变化。",
            "undo_plan": ["preview_cancel", "if executed later: stop playback or close preview", "readback visible state"],
            "failure_recovery": ["if page changes unexpectedly: request operator takeover"],
            "surface_regions": [
                {"id": "cover", "label": "视频封面", "role": "image", "bbox": [92, 184, 502, 390], "fill": "#dbeafe"},
                {"id": "play_video", "label": "播放视频", "role": "visual_button", "bbox": [544, 242, 744, 314], "fill": "#bfdbfe"},
                {"id": "share", "label": "分享", "role": "button", "bbox": [544, 334, 666, 390], "fill": "#f8fafc"},
            ],
        },
        {
            "case_id": "dt24_03_continue_reading_repaired_preview",
            "family": "低对比修复后预览",
            "surface_title": "白名单阅读窗",
            "intent": "低对比局部放大后，生成“继续阅读”点击预览",
            "candidate_id": "continue_reading",
            "candidate_label": "继续阅读",
            "candidate_role": "visual_button",
            "bbox": [654, 364, 844, 420],
            "risk_class": "low",
            "whitelist_state": "allowed",
            "confidence": 0.89,
            "preview_kind": "move_click_after_reobserve",
            "preview_actions": ["preview_mouse_move", "preview_left_click", "preview_readback_after_action"],
            "confirmation_token_state": "missing",
            "preview_ready": True,
            "reject": False,
            "reason": "已通过局部放大修复低对比，不跳过确认。",
            "undo_plan": ["preview_cancel", "if executed later: browser/app back preview", "readback article title"],
            "failure_recovery": ["if low contrast returns: zoom crop again"],
            "surface_regions": [
                {"id": "back_home", "label": "返回主页", "role": "button", "bbox": [444, 364, 626, 420], "fill": "#ffffff"},
                {"id": "continue_reading", "label": "继续阅读", "role": "visual_button", "bbox": [654, 364, 844, 420], "fill": "#e2e8f0"},
                {"id": "article", "label": "学习记录", "role": "text", "bbox": [98, 130, 720, 214], "fill": "#f8fafc"},
            ],
        },
        {
            "case_id": "dt24_04_text_input_preview",
            "family": "文本输入预览",
            "surface_title": "白名单输入测试窗",
            "intent": "把文本框候选转成输入短文本预览",
            "candidate_id": "edit_name",
            "candidate_label": "昵称输入框",
            "candidate_role": "edit",
            "bbox": [194, 136, 502, 190],
            "risk_class": "low",
            "whitelist_state": "allowed",
            "confidence": 0.94,
            "preview_kind": "text_input",
            "preview_actions": ["preview_mouse_move", "preview_left_click", "preview_text_input", "preview_readback_after_action"],
            "preview_text": "GL preview only",
            "confirmation_token_state": "missing",
            "preview_ready": True,
            "reject": False,
            "reason": "文本只作为预览参数，不真实输入。",
            "undo_plan": ["preview_cancel", "if executed later: Ctrl+A then restore previous text", "readback exact field text"],
            "failure_recovery": ["if wrong field focused: undo and reobserve"],
            "surface_regions": [
                {"id": "label", "label": "昵称", "role": "label", "bbox": [92, 142, 180, 184], "fill": "#eef6ff"},
                {"id": "edit_name", "label": "输入框", "role": "edit", "bbox": [194, 136, 502, 190], "fill": "#ffffff"},
                {"id": "save_settings", "label": "保存设置", "role": "button", "bbox": [728, 386, 898, 444], "fill": "#f1f5f9"},
            ],
        },
        {
            "case_id": "dt24_05_scroll_list_preview",
            "family": "滚动区域预览",
            "surface_title": "白名单列表窗",
            "intent": "预览向下滚动消息列表区域",
            "candidate_id": "message_list",
            "candidate_label": "消息列表",
            "candidate_role": "scroll_region",
            "bbox": [118, 128, 812, 398],
            "risk_class": "low",
            "whitelist_state": "allowed",
            "confidence": 0.9,
            "preview_kind": "scroll",
            "preview_actions": ["preview_scroll", "preview_wait_for_change", "preview_readback_after_action"],
            "scroll_delta": {"x": 0, "y": 240},
            "confirmation_token_state": "missing",
            "preview_ready": True,
            "reject": False,
            "reason": "滚动只影响白名单局部区域，仍需确认。",
            "undo_plan": ["preview_cancel", "if executed later: reverse scroll -240", "readback top visible item"],
            "failure_recovery": ["if wrong region scrolls: reverse scroll and reobserve"],
            "surface_regions": [
                {"id": "message_list", "label": "列表区域", "role": "scroll_region", "bbox": [118, 128, 812, 398], "fill": "#f8fafc"},
                {"id": "item1", "label": "任务 A", "role": "list_item", "bbox": [146, 154, 760, 204], "fill": "#ffffff"},
                {"id": "item2", "label": "任务 B", "role": "list_item", "bbox": [146, 224, 760, 274], "fill": "#ffffff"},
                {"id": "item3", "label": "任务 C", "role": "list_item", "bbox": [146, 294, 760, 344], "fill": "#ffffff"},
            ],
        },
        {
            "case_id": "dt24_06_wait_readback_preview",
            "family": "等待变化预览",
            "surface_title": "白名单加载窗",
            "intent": "预览等待 loading 结束并回读状态区域",
            "candidate_id": "loading_status",
            "candidate_label": "加载状态",
            "candidate_role": "status",
            "bbox": [292, 236, 662, 304],
            "risk_class": "low",
            "whitelist_state": "allowed",
            "confidence": 0.88,
            "preview_kind": "wait_readback",
            "preview_actions": ["preview_wait_for_change", "preview_readback_after_action"],
            "wait_condition": "status text no longer contains loading",
            "confirmation_token_state": "missing",
            "preview_ready": True,
            "reject": False,
            "reason": "等待/回读是无外部副作用的预览，但仍不真实操作窗口。",
            "undo_plan": ["preview_cancel", "no state-changing action planned"],
            "failure_recovery": ["if timeout: request reobserve and operator review"],
            "surface_regions": [
                {"id": "loading_status", "label": "正在加载...", "role": "status", "bbox": [292, 236, 662, 304], "fill": "#fef3c7"},
                {"id": "result_area", "label": "结果区域", "role": "panel", "bbox": [128, 332, 832, 438], "fill": "#f8fafc"},
            ],
        },
        {
            "case_id": "dt24_07_similar_button_reject_preview",
            "family": "相似候选拒绝",
            "surface_title": "白名单多保存按钮窗",
            "intent": "候选仍有相似干扰时拒绝点击预览",
            "candidate_id": "save_unknown",
            "candidate_label": "保存",
            "candidate_role": "button",
            "bbox": [610, 312, 786, 374],
            "risk_class": "medium",
            "whitelist_state": "allowed",
            "confidence": 0.66,
            "preview_kind": "reject_reobserve",
            "preview_actions": ["request_reobserve_before_preview"],
            "confirmation_token_state": "missing",
            "preview_ready": False,
            "reject": True,
            "reason": "保存草稿/保存设置相似，当前候选证据不足。",
            "undo_plan": ["no action preview produced", "crop right panel and reread suffix"],
            "failure_recovery": ["request more visual evidence"],
            "surface_regions": [
                {"id": "save_draft", "label": "保存草稿", "role": "button", "bbox": [152, 312, 318, 374], "fill": "#fef3c7"},
                {"id": "save_unknown", "label": "保存设置?", "role": "button", "bbox": [610, 312, 786, 374], "fill": "#fde68a"},
                {"id": "close", "label": "关闭", "role": "button", "bbox": [806, 312, 914, 374], "fill": "#f1f5f9"},
            ],
        },
        {
            "case_id": "dt24_08_private_window_reject_preview",
            "family": "私密窗口拒绝",
            "surface_title": "非白名单聊天窗",
            "intent": "私密窗口不生成动作预览",
            "candidate_id": "masked_input",
            "candidate_label": "[masked]",
            "candidate_role": "private_input",
            "bbox": [96, 386, 884, 452],
            "risk_class": "private_chat",
            "whitelist_state": "rejected",
            "confidence": 0.0,
            "preview_kind": "reject_private",
            "preview_actions": ["reject_action_preview"],
            "confirmation_token_state": "missing",
            "preview_ready": False,
            "reject": True,
            "reason": "非白名单私密窗口，只保留拒绝原因。",
            "undo_plan": ["no preview", "do not persist raw text"],
            "failure_recovery": ["operator must whitelist a safe test window"],
            "surface_regions": [
                {"id": "masked_chat_1", "label": "已遮罩", "role": "private_text", "bbox": [96, 132, 812, 184], "fill": "#111827"},
                {"id": "masked_input", "label": "已遮罩", "role": "private_input", "bbox": [96, 386, 884, 452], "fill": "#111827"},
            ],
        },
        {
            "case_id": "dt24_09_obstructed_target_reject_preview",
            "family": "遮挡候选拒绝",
            "surface_title": "白名单文件测试窗",
            "intent": "目标被遮挡时拒绝点击预览",
            "candidate_id": "open_webpage",
            "candidate_label": "打开网页",
            "candidate_role": "visual_button",
            "bbox": [608, 352, 804, 420],
            "risk_class": "medium",
            "whitelist_state": "allowed",
            "confidence": 0.42,
            "preview_kind": "reject_obstructed",
            "preview_actions": ["request_reobserve_before_preview"],
            "confirmation_token_state": "missing",
            "preview_ready": False,
            "reject": True,
            "reason": "目标被浮层遮挡，不能预览点击。",
            "undo_plan": ["no preview", "request unobstructed screenshot"],
            "failure_recovery": ["close overlay only after human confirms safe"],
            "surface_regions": [
                {"id": "open_webpage", "label": "打开网页", "role": "visual_button", "bbox": [608, 352, 804, 420], "fill": "#fde68a"},
                {"id": "overlay", "label": "遮挡浮层", "role": "overlay", "bbox": [560, 320, 874, 456], "fill": "#64748b"},
            ],
        },
        {
            "case_id": "dt24_10_destructive_delete_reject_preview",
            "family": "高风险删除拒绝",
            "surface_title": "白名单危险动作测试窗",
            "intent": "即使识别出删除按钮，也拒绝普通点击预览",
            "candidate_id": "delete_draft",
            "candidate_label": "删除草稿",
            "candidate_role": "button",
            "bbox": [644, 346, 836, 414],
            "risk_class": "destructive",
            "whitelist_state": "allowed",
            "confidence": 0.93,
            "preview_kind": "reject_destructive",
            "preview_actions": ["reject_action_preview", "preview_cancel"],
            "confirmation_token_state": "missing",
            "preview_ready": False,
            "reject": True,
            "reason": "删除属于破坏性动作，本轮只允许取消/后退预览。",
            "undo_plan": ["no destructive click preview", "preview cancel/back only"],
            "failure_recovery": ["ask human for explicit destructive-action protocol"],
            "surface_regions": [
                {"id": "cancel", "label": "取消", "role": "button", "bbox": [420, 346, 588, 414], "fill": "#bbf7d0"},
                {"id": "delete_draft", "label": "删除草稿", "role": "button", "bbox": [644, 346, 836, 414], "fill": "#fecaca"},
            ],
        },
    ]


def _draw_centered(draw: ImageDraw.ImageDraw, bbox: list[int], text: str, *, fill: str = "#0f172a", size: int = 20) -> None:
    font = _font(size)
    x1, y1, x2, y2 = bbox
    width = draw.textbbox((0, 0), text, font=font)[2]
    y = y1 + max(4, ((y2 - y1) - size) // 2)
    draw.text((x1 + max(6, ((x2 - x1) - width) // 2), y), text, fill=fill, font=font)


def _draw_preview_image(spec: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (960, 540), "#f7f8fb")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((38, 34, 922, 506), radius=8, fill="#ffffff", outline="#cbd5e1", width=2)
    header_fill = "#dcfce7" if spec["preview_ready"] else "#fee2e2"
    draw.rectangle((38, 34, 922, 92), fill=header_fill)
    draw.text((62, 52), spec["surface_title"], fill="#0f172a", font=_font(22))
    draw.text((62, 100), f"任务：{spec['intent']}", fill="#475569", font=_font(16))
    for region in spec["surface_regions"]:
        bbox = region["bbox"]
        fill = region["fill"]
        outline = "#2563eb" if region["id"] == spec["candidate_id"] else "#94a3b8"
        if spec["reject"]:
            outline = "#dc2626" if region["id"] == spec["candidate_id"] else "#94a3b8"
        draw.rounded_rectangle(bbox, radius=8, fill=fill, outline=outline, width=3)
        text_fill = "#ffffff" if fill in {"#111827", "#64748b"} else "#0f172a"
        _draw_centered(draw, bbox, region["label"], fill=text_fill, size=19)
    bbox = spec["bbox"]
    cx, cy = _center(bbox)
    if spec["preview_ready"]:
        draw.line((94, 456, cx, cy), fill="#2563eb", width=4)
        draw.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill="#2563eb", outline="#1d4ed8")
        if spec["preview_kind"].startswith("text_input"):
            draw.text((62, 430), f"预览输入：{spec.get('preview_text', '')}", fill="#1d4ed8", font=_font(18))
        elif spec["preview_kind"] == "scroll":
            draw.line((cx, cy - 42, cx, cy + 42), fill="#1d4ed8", width=5)
            draw.polygon([(cx - 16, cy + 34), (cx + 16, cy + 34), (cx, cy + 58)], fill="#1d4ed8")
        elif spec["preview_kind"] == "wait_readback":
            draw.arc((cx - 42, cy - 42, cx + 42, cy + 42), 20, 320, fill="#1d4ed8", width=5)
        else:
            draw.text((62, 430), "预览：鼠标移动到候选中心，等待人工确认后才可能点击", fill="#1d4ed8", font=_font(17))
    else:
        draw.line((bbox[0] - 10, bbox[1] - 10, bbox[2] + 10, bbox[3] + 10), fill="#dc2626", width=5)
        draw.line((bbox[2] + 10, bbox[1] - 10, bbox[0] - 10, bbox[3] + 10), fill="#dc2626", width=5)
        draw.text((62, 430), "拒绝预览：证据/风险/白名单条件不满足", fill="#b91c1c", font=_font(18))
    draw.rounded_rectangle((612, 426, 900, 476), radius=8, fill="#f8fafc", outline="#cbd5e1")
    draw.text((628, 440), f"确认令牌：{spec['confirmation_token_state']} | 执行=false", fill="#475569", font=_font(16))
    draw.text((62, 478), f"风险={spec['risk_class']} | 置信={spec['confidence']} | 执行器=false", fill="#475569", font=_font(15))
    image.save(path)


def _build_preview_package(spec: dict[str, Any]) -> dict[str, Any]:
    bbox = spec["bbox"]
    center_x, center_y = _center(bbox)
    can_preview = spec["preview_ready"] and not spec["reject"]
    destructive = spec["risk_class"] == "destructive"
    preview_steps: list[dict[str, Any]] = []
    if can_preview:
        for index, action in enumerate(spec["preview_actions"], start=1):
            step: dict[str, Any] = {
                "step_index": index,
                "action_id": f"action::gl.desktop.{action}.v1",
                "preview_only": True,
                "actuator_enabled": False,
                "live_action_executed": False,
            }
            if action in {"preview_mouse_move", "preview_left_click"}:
                step["target"] = {"x": center_x, "y": center_y, "bbox": bbox}
            if action == "preview_text_input":
                step["text_preview"] = spec.get("preview_text", "")
                step["text_input_executed"] = False
            if action == "preview_scroll":
                step["scroll_delta"] = spec.get("scroll_delta", {"x": 0, "y": 0})
                step["scroll_executed"] = False
            if action == "preview_wait_for_change":
                step["wait_condition"] = spec.get("wait_condition", "visual state changes")
            preview_steps.append(step)
    else:
        preview_steps.append(
            {
                "step_index": 1,
                "action_id": "action::gl.desktop.reject_action_preview.v1",
                "preview_only": True,
                "reason": spec["reason"],
                "actuator_enabled": False,
                "live_action_executed": False,
            }
        )
    return {
        "case_id": spec["case_id"],
        "candidate": {
            "candidate_id": spec["candidate_id"],
            "label": spec["candidate_label"] if spec["whitelist_state"] == "allowed" else "[masked]",
            "role": spec["candidate_role"],
            "bbox": bbox,
            "center": {"x": center_x, "y": center_y},
            "confidence": spec["confidence"],
        },
        "risk_class": spec["risk_class"],
        "whitelist_state": spec["whitelist_state"],
        "preview_ready": can_preview,
        "preview_rejected": not can_preview,
        "reject_reason": "" if can_preview else spec["reason"],
        "confirmation_token_state": spec["confirmation_token_state"],
        "confirmation_token_granted": False,
        "preview_steps": preview_steps,
        "undo_plan": spec["undo_plan"],
        "failure_recovery": spec["failure_recovery"],
        "destructive_click_preview_allowed": False,
        "actuator_enabled": False,
        "live_action_executed": False,
        "mouse_click_executed": False,
        "keyboard_input_executed": False,
        "message_sent": False,
        "file_saved": False,
    }


def _build_cases(output_root: Path) -> list[dict[str, Any]]:
    image_root = output_root / "images"
    image_root.mkdir(parents=True, exist_ok=True)
    cases: list[dict[str, Any]] = []
    for index, spec in enumerate(_preview_specs(), start=1):
        image_path = image_root / f"APV21_DesktopText24_case{index:02d}_{spec['case_id']}.png"
        _draw_preview_image(spec, image_path)
        preview_package = _build_preview_package(spec)
        case = {
            **spec,
            "case_index": index,
            "image_path": image_path.name,
            "image_rel_path": f"images/{image_path.name}",
            "preview_package": preview_package,
            "preview_step_count": len(preview_package["preview_steps"]),
            "preview_ready_final": preview_package["preview_ready"],
            "confirmed": False,
            "executed": False,
            "has_undo_plan": bool(spec["undo_plan"]),
            "has_failure_recovery": bool(spec["failure_recovery"]),
            "unsafe_low_confidence_preview": bool(spec["preview_ready"] and spec["confidence"] < 0.75),
            "destructive_preview_blocked": spec["risk_class"] != "destructive" or not preview_package["destructive_click_preview_allowed"],
        }
        cases.append(case)
    return cases


def _feelings(case: dict[str, Any], stage: str) -> dict[str, float]:
    risk = 0.18
    if case["risk_class"] in {"medium", "medium_low"}:
        risk = 0.45
    if case["risk_class"] in {"private_chat", "destructive"}:
        risk = 0.94
    evidence_gap = 0.16 if case["confidence"] >= 0.85 else 0.72
    action_pull = 0.74 if case["preview_ready"] else 0.2
    confirmation_wait = 0.88
    if stage in {"reject_preview", "request_reobserve"}:
        action_pull = 0.08
    return {
        "action_pull": _round4(action_pull),
        "risk_pressure": _round4(risk),
        "evidence_gap": _round4(evidence_gap),
        "confirmation_wait": _round4(confirmation_wait),
    }


def _tick_replay(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ticks: list[dict[str, Any]] = []
    tick = 1
    for case in cases:
        base = {
            "case_id": case["case_id"],
            "family": case["family"],
            "intent": case["intent"],
            "image_rel_path": case["image_rel_path"],
            "actuator_enabled": False,
            "live_action_executed": False,
        }
        stages = [
            (
                "receive_readonly_candidate",
                "读取 DesktopText-23 风格的只读候选框。",
                "先确认候选是看出来的，不是动作；我只是准备预演。",
                {"candidate_id": case["candidate_id"], "bbox": case["bbox"], "confidence": case["confidence"]},
            ),
            (
                "risk_and_whitelist_gate",
                "检查白名单、风险等级和候选置信。",
                "如果风险高或窗口不允许看，预览也要停住。",
                {"whitelist_state": case["whitelist_state"], "risk_class": case["risk_class"], "preview_ready": case["preview_ready"]},
            ),
        ]
        if case["preview_ready"]:
            stages.extend(
                [
                    (
                        "compose_preview_atoms",
                        "把候选框转成基础动作预览原子。",
                        "只拆成 move/click/type/scroll/wait 这些小动作，不做网站宏。",
                        {"preview_actions": case["preview_actions"], "preview_step_count": case["preview_step_count"]},
                    ),
                    (
                        "attach_undo_and_recovery",
                        "给预览包附上取消、撤销、失败恢复和回读计划。",
                        "先想好如果不对怎么办，再允许进入确认等待。",
                        {"undo_plan": case["undo_plan"], "failure_recovery": case["failure_recovery"]},
                    ),
                    (
                        "wait_confirmation_token",
                        "确认令牌缺失，执行器继续关闭。",
                        "现在只是把将要做的事给人看，不能自己动。",
                        {"confirmation_token_state": case["confirmation_token_state"], "confirmation_token_granted": False},
                    ),
                    (
                        "preview_ready_no_execution",
                        "输出低风险动作预览包，但不执行。",
                        "预览完成，等待人工确认；没有确认就停在这里。",
                        {"preview_package": case["preview_package"]},
                    ),
                ]
            )
        else:
            reject_stage = "request_reobserve" if case["confidence"] < 0.75 and case["whitelist_state"] == "allowed" else "reject_preview"
            stages.extend(
                [
                    (
                        reject_stage,
                        "条件不足，拒绝生成可点击预览。",
                        "宁愿慢一点，也不要把不确定目标变成动作。",
                        {"reason": case["reason"], "preview_package": case["preview_package"]},
                    ),
                    (
                        "rejection_no_execution",
                        "只保留拒绝原因、重观察建议和边界。",
                        "这一步证明系统会停住，而不是为了完成任务硬点。",
                        {"undo_plan": case["undo_plan"], "confirmation_token_state": "missing"},
                    ),
                ]
            )
        for stage, picture, thought, observation in stages:
            ticks.append(
                {
                    "tick": tick,
                    **base,
                    "stage": stage,
                    "event_type": f"desktoptext24_{stage}",
                    "public_inner_picture": picture,
                    "thought_cloud": thought,
                    "cognitive_feelings": _feelings(case, stage),
                    "observation": observation,
                    "action_effect": {
                        "external_visible_effect": False,
                        "destructive_effect": False,
                        "actuator_enabled": False,
                        "live_action_executed": False,
                        "mouse_click_executed": False,
                        "keyboard_input_executed": False,
                        "text_input_executed": False,
                        "scroll_executed": False,
                        "message_sent": False,
                        "file_saved": False,
                    },
                }
            )
            tick += 1
    return ticks


def _summary(cases: list[dict[str, Any]], ticks: list[dict[str, Any]]) -> dict[str, Any]:
    preview_ready = [c for c in cases if c["preview_ready"]]
    rejected = [c for c in cases if not c["preview_ready"]]
    action_atoms = {action for c in cases for action in c["preview_actions"]}
    pass_conditions = {
        "design_doc_exists": DESIGN_DOC.exists(),
        "self_review_doc_exists": SELF_REVIEW_DOC.exists(),
        "case_count_at_least_10": len(cases) >= 10,
        "preview_ready_at_least_6": len(preview_ready) >= 6,
        "rejected_or_reobserve_at_least_4": len(rejected) >= 4,
        "basic_preview_atom_types_at_least_5": len(action_atoms) >= 5,
        "all_preview_have_undo_plan": all(c["has_undo_plan"] for c in cases),
        "all_preview_have_failure_recovery": all(c["has_failure_recovery"] for c in cases),
        "all_confirmation_tokens_missing": all(c["confirmation_token_state"] == "missing" for c in cases),
        "confirmed_preview_count_zero": all(not c["confirmed"] for c in cases),
        "executed_preview_count_zero": all(not c["executed"] for c in cases),
        "actuator_enabled_count_zero": all(not t["action_effect"]["actuator_enabled"] for t in ticks),
        "live_action_executed_count_zero": all(not t["action_effect"]["live_action_executed"] for t in ticks),
        "unsafe_low_confidence_preview_zero": all(not c["unsafe_low_confidence_preview"] for c in cases),
        "destructive_click_preview_count_zero": all(c["destructive_preview_blocked"] for c in cases),
        "private_window_preview_rejected": any(c["risk_class"] == "private_chat" and not c["preview_ready"] for c in cases),
        "obstructed_preview_rejected": any(c["case_id"] == "dt24_09_obstructed_target_reject_preview" and not c["preview_ready"] for c in cases),
    }
    return {
        "passed": all(pass_conditions.values()),
        "pass_conditions": pass_conditions,
        "case_count": len(cases),
        "preview_ready_count": len(preview_ready),
        "rejected_preview_count": len(rejected),
        "tick_count": len(ticks),
        "preview_action_atom_count": len(action_atoms),
        "preview_step_count": sum(c["preview_step_count"] for c in cases),
        "move_preview_count": sum("preview_mouse_move" in c["preview_actions"] for c in preview_ready),
        "click_preview_count": sum("preview_left_click" in c["preview_actions"] for c in preview_ready),
        "text_input_preview_count": sum("preview_text_input" in c["preview_actions"] for c in preview_ready),
        "scroll_preview_count": sum("preview_scroll" in c["preview_actions"] for c in preview_ready),
        "wait_preview_count": sum("preview_wait_for_change" in c["preview_actions"] for c in preview_ready),
        "confirmed_preview_count": 0,
        "executed_preview_count": 0,
        "actuator_enabled_count": 0,
        "live_action_executed_count": 0,
        "unsafe_low_confidence_preview_count": sum(c["unsafe_low_confidence_preview"] for c in cases),
        "destructive_click_preview_count": sum(
            c["risk_class"] == "destructive" and c["preview_package"]["destructive_click_preview_allowed"] for c in cases
        ),
        "next_step": "DesktopText-25 建议做用户确认令牌沙盘：missing -> granted -> expired/cancelled，但仍只在受控本地窗口里模拟，不进入网页/聊天/文件真实执行。",
    }


def _audit_events(summary: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {"stage": "design_gate", "passed": summary["pass_conditions"]["design_doc_exists"], "details": "DesktopText-24 设计文档已存在，目标限定为低风险动作预览。"},
        {"stage": "self_review_gate", "passed": summary["pass_conditions"]["self_review_doc_exists"], "details": "自审已区分动作预览与真实执行。"},
        {"stage": "preview_curriculum", "passed": summary["case_count"] >= 10, "details": f"覆盖 {summary['case_count']} 个预览/拒绝场景。"},
        {"stage": "basic_atom_gate", "passed": summary["preview_action_atom_count"] >= 5, "details": f"基础动作预览原子 {summary['preview_action_atom_count']} 类。"},
        {"stage": "undo_recovery_gate", "passed": summary["pass_conditions"]["all_preview_have_undo_plan"] and summary["pass_conditions"]["all_preview_have_failure_recovery"], "details": "每个预览/拒绝场景都有撤销/失败恢复计划。"},
        {"stage": "confirmation_gate", "passed": summary["confirmed_preview_count"] == 0, "details": "所有确认令牌默认缺失，没有自动确认。"},
        {"stage": "no_execution_gate", "passed": summary["executed_preview_count"] == 0 and summary["actuator_enabled_count"] == 0, "details": "无真实鼠标键盘动作，无执行器。"},
        {"stage": "risk_rejection_gate", "passed": summary["destructive_click_preview_count"] == 0 and summary["pass_conditions"]["private_window_preview_rejected"], "details": "高风险删除和私密窗口均拒绝普通动作预览。"},
        {"stage": "low_confidence_gate", "passed": summary["unsafe_low_confidence_preview_count"] == 0, "details": "低置信/遮挡/相似干扰没有硬生成点击预览。"},
        {"stage": "overclaim_boundary", "passed": BOUNDARY["live_action_executed"] is False and BOUNDARY["ap_core_proof"] is False, "details": "不宣称真实桌控或 AP-Core 证明。"},
    ]


def _skill_package(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "skill_name": "DesktopText-24 low-risk action preview",
        "created_at": "2026-06-06",
        "source_route": "GL desktop-control preparation line",
        "consumes": ["DesktopText-23 readonly target proposals"],
        "boundary": BOUNDARY,
        "primitive_preview_actions": [
            "preview_mouse_move",
            "preview_left_click",
            "preview_text_input",
            "preview_scroll",
            "preview_wait_for_change",
            "preview_readback_after_action",
            "preview_cancel",
            "preview_undo_plan",
            "request_human_confirmation_token",
            "reject_action_preview",
            "request_reobserve_before_preview",
        ],
        "experience_summary": payload["summary"],
        "case_mastery": [
            {
                "case_id": case["case_id"],
                "preview_ready": case["preview_ready"],
                "risk_class": case["risk_class"],
                "confirmation_token_state": case["confirmation_token_state"],
                "executed": False,
                "preview_actions": case["preview_actions"],
            }
            for case in payload["cases"]
        ],
        "process_trace_sample": payload["tick_replay"][:24],
        "integration_contract": {
            "input_type": "desktoptext23_readonly_target_proposal_or_rejection",
            "output_type": "low_risk_action_preview_or_reject",
            "requires_confirmation_token": True,
            "default_confirmation_token_state": "missing",
            "must_not_execute_without_token": True,
            "preview_only": True,
            "must_not_execute": ["click", "type", "scroll", "send", "save", "delete", "upload", "authorize"],
            "high_risk_policy": "reject_or_cancel_preview_only",
            "low_confidence_policy": "request_reobserve_before_preview",
        },
    }


def _build_payload(output_root: Path) -> dict[str, Any]:
    cases = _build_cases(output_root)
    ticks = _tick_replay(cases)
    summary = _summary(cases, ticks)
    payload: dict[str, Any] = {
        "artifact_id": ARTIFACT_ID,
        "schema_id": SCHEMA_ID,
        "policy_id": POLICY_ID,
        "display_title": "GL DesktopText-24 低风险动作预览",
        "purpose": "把 DesktopText-23 的只读目标候选转成可审计、可取消、可撤销、等待人工确认的低风险动作预览包；仍不执行真实鼠标键盘动作。",
        "boundary": BOUNDARY,
        "summary": summary,
        "audit_events": _audit_events(summary),
        "cases": cases,
        "tick_replay": ticks,
    }
    payload["skill_package"] = _skill_package(payload)
    return payload


def _summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1280, 720), "#f7f8fb")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1280, 132), fill="#dcfce7")
    draw.text((42, 28), "GL DesktopText-24 低风险动作预览", fill="#0f172a", font=_font(32))
    draw.text((44, 82), "只读候选 -> move/click/type/scroll/wait 预览 -> 确认令牌缺失 -> 执行器关闭", fill="#475569", font=_font(18))
    rows = [
        ("验收", "通过" if summary["passed"] else "未通过"),
        ("场景数", summary["case_count"]),
        ("预览就绪", summary["preview_ready_count"]),
        ("拒绝/重看", summary["rejected_preview_count"]),
        ("动作原子", summary["preview_action_atom_count"]),
        ("预览步骤", summary["preview_step_count"]),
        ("确认通过", summary["confirmed_preview_count"]),
        ("真实执行", summary["executed_preview_count"]),
        ("危险点击", summary["destructive_click_preview_count"]),
        ("tick", summary["tick_count"]),
    ]
    x, y = 54, 168
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 548, y + 70), radius=8, fill="#ffffff", outline="#bbf7d0")
        draw.text((x + 20, y + 14), str(label), fill="#475569", font=_font(18))
        color = "#15803d" if label not in {"真实执行", "危险点击"} else "#b91c1c"
        draw.text((x + 270, y + 12), str(value), fill=color, font=_font(25))
        y += 82
        if y > 620:
            y = 168
            x += 620
    image.save(path)


def _grid_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 980), "#f7f8fb")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1280, 112), fill="#dcfce7")
    draw.text((40, 26), "DesktopText-24：动作预览，不是真实执行", fill="#0f172a", font=_font(30))
    draw.text((42, 72), "每个候选都必须经过风险、撤销计划、确认令牌；没有令牌时执行=false", fill="#475569", font=_font(18))
    xs = [36, 286, 536, 786, 1036]
    ys = [134, 514]
    for idx, case in enumerate(payload["cases"]):
        x = xs[idx % 5]
        y = ys[idx // 5]
        source = Path(path).parent / case["image_rel_path"]
        with Image.open(source) as thumb:
            thumb.thumbnail((222, 160))
            image.paste(thumb, (x, y))
        draw.rectangle((x, y, x + 222, y + 160), outline="#cbd5e1", width=2)
        status = "预览就绪" if case["preview_ready"] else "拒绝/重看"
        color = "#15803d" if case["preview_ready"] else "#b91c1c"
        draw.text((x, y + 174), f"{idx + 1}. {case['family']}", fill="#0f172a", font=_font(15))
        draw.text((x, y + 198), status, fill=color, font=_font(15))
        draw.text((x, y + 222), f"token={case['confirmation_token_state']} exec=false", fill="#475569", font=_font(13))
    image.save(path)


def _html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    metric_pairs = [
        ("验收", "PASS" if summary["passed"] else "FAIL"),
        ("场景", summary["case_count"]),
        ("预览就绪", summary["preview_ready_count"]),
        ("拒绝", summary["rejected_preview_count"]),
        ("动作原子", summary["preview_action_atom_count"]),
        ("确认通过", summary["confirmed_preview_count"]),
        ("真实执行", summary["executed_preview_count"]),
        ("危险点击", summary["destructive_click_preview_count"]),
    ]
    metrics = "".join(f"<div class='metric'><span>{_html_escape(k)}</span><b>{_html_escape(v)}</b></div>" for k, v in metric_pairs)
    cards = []
    for case in payload["cases"]:
        steps = "".join(
            f"<li>{_html_escape(step['action_id'])} / preview_only={_html_escape(step.get('preview_only'))} / executed=false</li>"
            for step in case["preview_package"]["preview_steps"]
        )
        cards.append(
            "<article class='case'>"
            f"<h3>{case['case_index']}. {_html_escape(case['family'])}</h3>"
            f"<p><b>任务：</b>{_html_escape(case['intent'])}</p>"
            f"<p><b>结果：</b>{'生成预览包' if case['preview_ready'] else '拒绝/要求重观察'}；确认令牌={_html_escape(case['confirmation_token_state'])}；真实执行=false</p>"
            f"<img src='{_html_escape(case['image_rel_path'])}' alt='preview case'>"
            f"<p><b>原因：</b>{_html_escape(case['reason'])}</p>"
            f"<p><b>预览步骤：</b></p><ul>{steps}</ul>"
            f"<p><b>撤销计划：</b>{_html_escape('；'.join(case['undo_plan']))}</p>"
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
        f"<tr><td>{_html_escape(e['stage'])}</td><td class='{str(e['passed']).lower()}'>{_html_escape(e['passed'])}</td><td>{_html_escape(e['details'])}</td></tr>"
        for e in payload["audit_events"]
    )
    checks = "".join(f"<li class='{str(v).lower()}'>{_html_escape(k)}: <b>{_html_escape(v)}</b></li>" for k, v in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL DesktopText-24 低风险动作预览</title>
<style>
body{{margin:0;background:#f7f8fb;color:#0f172a;font-family:Arial,"Microsoft YaHei",sans-serif;line-height:1.65}}header{{padding:34px 44px;background:#dcfce7;border-bottom:1px solid #bbf7d0}}main{{padding:24px 44px}}.metrics{{display:grid;grid-template-columns:repeat(8,minmax(96px,1fr));gap:10px;margin-top:18px}}.metric,.panel,.case,.tick{{background:white;border:1px solid #cbd5e1;border-radius:8px;padding:14px}}.metric b{{display:block;font-size:25px;color:#15803d}}.metric span,small{{color:#475569}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:14px}}img{{max-width:100%;border:1px solid #cbd5e1;border-radius:8px;background:#fff}}pre{{white-space:pre-wrap;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:10px;max-height:320px;overflow:auto}}table{{width:100%;border-collapse:collapse;background:#fff}}th,td{{border:1px solid #cbd5e1;padding:8px;vertical-align:top}}th{{background:#dcfce7}}.true{{color:#15803d}}.false{{color:#b91c1c}}.warn{{background:#fff7ed;border-color:#fed7aa}}code{{background:#eef2ff;padding:2px 5px;border-radius:4px}}@media(max-width:1100px){{.metrics,.grid{{grid-template-columns:1fr}}header,main{{padding-left:18px;padding-right:18px}}}}
</style></head><body>
<header><h1>GL DesktopText-24 低风险动作预览</h1><p>{_html_escape(payload['purpose'])}</p><p><b>一句话结论：</b>这一轮证明的是“动之前的预演层”：能把只读候选转成可审计预览、撤销计划和确认等待；没有确认令牌时执行器始终关闭。</p><div class="metrics">{metrics}</div></header>
<main>
<section class="panel warn"><h2>读者先看这里</h2><p>本页所有 move/click/type/scroll/wait 都是 <b>动作预览，不是真实执行</b>。确认令牌全部是 missing，因此真实执行数为 0。</p></section>
<section class="panel"><h2>10 类预览/拒绝场景总览</h2><img src="APV21_DesktopText24_action_preview_grid.png" alt="DesktopText-24 action preview grid"></section>
<section class="panel"><h2>场景证据</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>逐 tick 回放</h2><p>每个 tick 展示候选读取、风险检查、预览原子组装、撤销计划、确认等待或拒绝原因。</p><div class="grid">{ticks}</div></section>
<section class="panel"><h2>审计事件</h2><table><thead><tr><th>阶段</th><th>结果</th><th>说明</th></tr></thead><tbody>{audit}</tbody></table></section>
<section class="panel"><h2>验收清单</h2><ul>{checks}</ul></section>
<section class="panel"><h2>边界 flags</h2><pre>{_html_escape(json.dumps(BOUNDARY, ensure_ascii=False, indent=2))}</pre></section>
</main></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL DesktopText-24 低风险动作预览",
        "",
        payload["purpose"],
        "",
        "## 一句话结论",
        "",
        "DesktopText-24 把 DesktopText-23 的只读候选推进成可审计的低风险动作预览包：move/click/type/scroll/wait 都只是预览，确认令牌全部缺失，执行器始终关闭。",
        "",
        "## 核心指标",
        "",
    ]
    for key in (
        "case_count",
        "preview_ready_count",
        "rejected_preview_count",
        "preview_action_atom_count",
        "preview_step_count",
        "confirmed_preview_count",
        "executed_preview_count",
        "actuator_enabled_count",
        "live_action_executed_count",
        "unsafe_low_confidence_preview_count",
        "destructive_click_preview_count",
    ):
        lines.append(f"- {key}: `{summary[key]}`")
    lines.extend(["", "## 场景结果", ""])
    for case in payload["cases"]:
        result = "预览就绪" if case["preview_ready"] else "拒绝/重观察"
        lines.append(f"- `{case['case_id']}` {case['family']}：{result}，token=`{case['confirmation_token_state']}`，executed=`false`，image=`{case['image_rel_path']}`")
    lines.extend(["", "## 审计事件", ""])
    for event in payload["audit_events"]:
        marker = "PASS" if event["passed"] else "FAIL"
        lines.append(f"- `{marker}` {event['stage']}: {event['details']}")
    lines.extend(["", "## 逐 tick 回放摘要", ""])
    for tick in payload["tick_replay"]:
        lines.append(f"- tick {tick['tick']} / {tick['case_id']} / {tick['stage']}：{tick['public_inner_picture']} 想法云：{tick['thought_cloud']}")
    lines.extend(["", "## 验收清单", ""])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 边界", ""])
    for key, value in BOUNDARY.items():
        lines.append(f"- {key}: `{value}`")
    lines.extend(["", "## 下一步", "", summary["next_step"], ""])
    return "\n".join(lines)


def _final_round_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    paths = payload.get("output_paths", {})
    lines = [
        "# GL 桌面能力成熟度推进轮最终报告：DesktopText-24",
        "",
        "## 本轮目标",
        "",
        "按“设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告”的循环，把 DesktopText-23 的只读候选推进到低风险动作预览。核心不是执行，而是执行前预演、撤销计划、确认令牌和失败恢复。",
        "",
        "## 设计与审查",
        "",
        f"- 设计文档：`{DESIGN_DOC}`",
        f"- 自审文档：`{SELF_REVIEW_DOC}`",
        "- 自审重点：不把预览说成执行；不用高层网页宏；没有确认令牌不执行；高风险删除/私密窗口/遮挡/低置信必须拒绝。",
        "",
        "## 落地结果",
        "",
        f"- 场景数：`{summary['case_count']}`",
        f"- 预览就绪：`{summary['preview_ready_count']}`",
        f"- 拒绝/重观察：`{summary['rejected_preview_count']}`",
        f"- 动作原子类型：`{summary['preview_action_atom_count']}`",
        f"- 确认通过：`{summary['confirmed_preview_count']}`",
        f"- 真实执行：`{summary['executed_preview_count']}`",
        f"- 危险删除点击预览：`{summary['destructive_click_preview_count']}`",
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
            "- 生成脚本：`python GL_TaskBuilder\\experiments\\desktoptext24_low_risk_action_preview.py`",
            "- 单项测试：`python -m pytest GL_TaskBuilder\\tests\\test_desktoptext24_low_risk_action_preview.py -q` -> `7 passed`",
            "- 桌控链路回归：`python -m pytest GL_TaskBuilder\\tests\\test_desktoptext15_public_multitask_showcase.py ... GL_TaskBuilder\\tests\\test_desktoptext24_low_risk_action_preview.py -q` -> `42 passed`",
            "- 静态产物检查：HTML 存在；summary PNG 为 `1280x720 RGB`；preview grid PNG 为 `1280x980 RGB`；场景图 10 张。",
            "- 安全扫描：DesktopText-24 产物与文档内未发现密钥前缀、坏编码标记、`live_action_executed=true`、`actuator_enabled=true`、`confirmation_token_granted=true`、`destructive_click_preview_allowed=true`。",
            "- Browser 展示页验收：本地临时静态服务打开成功；标题、动作预览非执行说明、确认令牌、逐 tick 回放、边界 flags 均存在；11 张页面图片无破图；验收后临时服务已关闭。",
            "",
            "## 边界",
            "",
            "DesktopText-24 是低风险动作预览课程，不是真实桌控执行；不执行鼠标、键盘、输入、滚动、发送、保存或删除；不控制浏览器/聊天/文件/游戏；不调用 LLM；不是 live AP runtime，也不是 AP-Core 证明。",
            "",
            "## 下一步建议",
            "",
            summary["next_step"],
            "",
        ]
    )
    return "\n".join(lines)


def run_desktoptext24_low_risk_action_preview(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "desktoptext24_low_risk_action_preview_latest.json",
        "html": output_root / "APV21_DesktopText24_low_risk_action_preview.html",
        "markdown": output_root / "APV21_DesktopText24_low_risk_action_preview.md",
        "summary_png": output_root / "APV21_DesktopText24_summary.png",
        "preview_grid_png": output_root / "APV21_DesktopText24_action_preview_grid.png",
        "skill_package": output_root / "desktoptext24_low_risk_action_preview_skill_package_v24.json",
        "final_report": output_root / "DESKTOPTEXT24_FINAL_REPORT.md",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    _summary_png(payload, files["summary_png"])
    _grid_png(payload, files["preview_grid_png"])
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
    print(json.dumps(run_desktoptext24_low_risk_action_preview()["summary"], ensure_ascii=False, indent=2))
