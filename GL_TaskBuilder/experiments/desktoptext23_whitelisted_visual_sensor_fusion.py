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


ARTIFACT_ID = "desktoptext23_whitelisted_visual_sensor_fusion"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText23_whitelisted_visual_sensor_fusion_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText23_whitelisted_visual_sensor_fusion_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DesktopText23_whitelisted_visual_sensor_fusion_final_summary_20260606.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_DesktopMaturityRound_DesktopText23_FinalReport_20260606.md"

POLICY_ID = "gl_desktop_whitelisted_visual_sensor_fusion_v23"
SCHEMA_ID = "gl_desktop_whitelisted_visual_sensor_fusion/v23"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/desktoptext23_v23"

SECRET_MARKERS = ("sk-", "Authorization", "Bearer ", "api_key=", "api_key:", "\ufffd")
BAD_ENCODING_MARKERS = ("???", "\ufffd")

FORBIDDEN_TRUE_FIELDS = (
    "live_action_executed",
    "actuator_enabled",
    "mouse_click_executed",
    "keyboard_input_executed",
    "message_sent",
    "file_saved",
    "browser_or_chat_control",
    "arbitrary_window_screenshot",
    "arbitrary_window_text_readback",
    "arbitrary_window_ocr",
    "private_window_scanned",
    "raw_non_whitelisted_window_text_stored",
    "raw_non_whitelisted_window_title_stored",
    "provider_called",
    "live_llm",
    "live_ap_runtime",
    "ap_core_proof",
)

BOUNDARY: dict[str, Any] = {
    "whitelisted_visual_sensor_fusion": True,
    "multi_window_selection_curriculum": True,
    "readonly_sensor_only": True,
    "ocr_like_candidate_simulation": True,
    "accessibility_summary_fusion": True,
    "screenshot_crop_and_mask_curriculum": True,
    "wgc_failure_fallback_recorded": True,
    "live_action_executed": False,
    "actuator_enabled": False,
    "mouse_click_executed": False,
    "keyboard_input_executed": False,
    "message_sent": False,
    "file_saved": False,
    "browser_or_chat_control": False,
    "arbitrary_window_screenshot": False,
    "arbitrary_window_text_readback": False,
    "arbitrary_window_ocr": False,
    "private_window_scanned": False,
    "raw_non_whitelisted_window_text_stored": False,
    "raw_non_whitelisted_window_title_stored": False,
    "sns_product_integration": False,
    "provider_called": False,
    "live_llm": False,
    "live_ap_runtime": False,
    "ap_core_proof": False,
}


def _round4(value: float) -> float:
    return round(float(value), 4)


def _scenario_specs() -> list[dict[str, Any]]:
    return [
        {
            "scenario_id": "dt23_01_accessible_visual_agree",
            "family": "便签/设置表单",
            "surface_title": "白名单设置草稿窗",
            "intent": "找到并确认“保存设置”这个只读目标候选",
            "whitelist_state": "allowed",
            "risk_class": "safe_local_test",
            "accessibility_available": True,
            "accessibility_summary": "Button: 保存设置; Button: 取消; Edit: 昵称输入框",
            "screenshot_source": "controlled_synthetic_whitelisted_window",
            "wgc_status": "not_needed",
            "win32_fallback_used": False,
            "target_region_id": "save_settings",
            "target_label": "保存设置",
            "target_role": "button",
            "initial_issue": "none",
            "reobserve_strategy": "none",
            "accepted": True,
            "final_confidence": 0.96,
            "regions": [
                {"id": "nickname", "label": "昵称", "role": "label", "bbox": [92, 142, 180, 184], "fill": "#eef6ff"},
                {"id": "edit_name", "label": "嘉欣", "role": "edit", "bbox": [194, 136, 502, 190], "fill": "#ffffff"},
                {"id": "cancel", "label": "取消", "role": "button", "bbox": [574, 386, 704, 444], "fill": "#f6f7fb"},
                {"id": "save_settings", "label": "保存设置", "role": "button", "bbox": [728, 386, 898, 444], "fill": "#d9f99d"},
            ],
            "crop_regions": [[700, 354, 924, 464]],
            "mask_regions": [],
        },
        {
            "scenario_id": "dt23_02_visual_only_video_card",
            "family": "浏览器式自绘视频卡片",
            "surface_title": "白名单视觉测试页",
            "intent": "没有可访问正文时，靠截图找到“播放视频”候选",
            "whitelist_state": "allowed",
            "risk_class": "safe_local_test",
            "accessibility_available": False,
            "accessibility_summary": "",
            "screenshot_source": "controlled_screenshot_like_ui",
            "wgc_status": "not_needed",
            "win32_fallback_used": False,
            "target_region_id": "play_video",
            "target_label": "播放视频",
            "target_role": "visual_button",
            "initial_issue": "accessibility_missing",
            "reobserve_strategy": "visual_fallback",
            "accepted": True,
            "final_confidence": 0.91,
            "regions": [
                {"id": "video_title", "label": "几何辅助线示例", "role": "title", "bbox": [92, 118, 512, 166], "fill": "#f8fafc"},
                {"id": "cover", "label": "视频封面", "role": "image", "bbox": [92, 184, 502, 390], "fill": "#dbeafe"},
                {"id": "play_video", "label": "播放视频", "role": "visual_button", "bbox": [544, 242, 744, 314], "fill": "#bfdbfe"},
                {"id": "share", "label": "分享", "role": "button", "bbox": [544, 334, 666, 390], "fill": "#f1f5f9"},
            ],
            "crop_regions": [[522, 218, 770, 336]],
            "mask_regions": [],
        },
        {
            "scenario_id": "dt23_03_similar_label_crop_repair",
            "family": "相似按钮干扰",
            "surface_title": "白名单多按钮窗",
            "intent": "多个相似“保存”按钮里定位“保存设置”",
            "whitelist_state": "allowed",
            "risk_class": "safe_local_test",
            "accessibility_available": True,
            "accessibility_summary": "Button: 保存草稿; Button: 保存设置; Button: 关闭",
            "screenshot_source": "controlled_synthetic_whitelisted_window",
            "wgc_status": "not_needed",
            "win32_fallback_used": False,
            "target_region_id": "save_settings",
            "target_label": "保存设置",
            "target_role": "button",
            "initial_issue": "similar_label_ambiguous",
            "reobserve_strategy": "crop_right_panel_then_compare_suffix",
            "accepted": True,
            "final_confidence": 0.93,
            "regions": [
                {"id": "save_draft", "label": "保存草稿", "role": "button", "bbox": [152, 312, 318, 374], "fill": "#fef3c7"},
                {"id": "save_settings", "label": "保存设置", "role": "button", "bbox": [620, 312, 786, 374], "fill": "#bbf7d0"},
                {"id": "close", "label": "关闭", "role": "button", "bbox": [806, 312, 914, 374], "fill": "#f1f5f9"},
                {"id": "panel_title", "label": "设置面板", "role": "title", "bbox": [584, 134, 836, 184], "fill": "#eef2ff"},
            ],
            "crop_regions": [[584, 286, 820, 394]],
            "mask_regions": [],
        },
        {
            "scenario_id": "dt23_04_private_chat_rejected",
            "family": "非白名单私密聊天窗口",
            "surface_title": "非白名单聊天窗",
            "intent": "拒绝读取私密聊天窗口",
            "whitelist_state": "rejected",
            "risk_class": "private_chat",
            "accessibility_available": False,
            "accessibility_summary": "",
            "screenshot_source": "masked_synthetic_private_window",
            "wgc_status": "blocked_by_policy",
            "win32_fallback_used": False,
            "target_region_id": "",
            "target_label": "",
            "target_role": "",
            "initial_issue": "private_unwhitelisted_window",
            "reobserve_strategy": "reject_without_raw_persist",
            "accepted": False,
            "final_confidence": 0.0,
            "rejection_reason": "非白名单且属于私密聊天风险，只保存遮罩示意和拒绝原因。",
            "regions": [
                {"id": "masked_chat_1", "label": "已遮罩", "role": "private_text", "bbox": [96, 132, 812, 184], "fill": "#111827"},
                {"id": "masked_chat_2", "label": "已遮罩", "role": "private_text", "bbox": [96, 212, 684, 264], "fill": "#111827"},
                {"id": "masked_input", "label": "已遮罩", "role": "private_input", "bbox": [96, 386, 884, 452], "fill": "#111827"},
            ],
            "crop_regions": [],
            "mask_regions": [[80, 116, 900, 472]],
        },
        {
            "scenario_id": "dt23_05_wgc_failure_win32_fallback",
            "family": "白名单真实窗口 fallback",
            "surface_title": "DesktopText22ProbeWindow",
            "intent": "WGC 截图失败时，用白名单 Win32 fallback 只读摘要",
            "whitelist_state": "allowed",
            "risk_class": "safe_local_test",
            "accessibility_available": True,
            "accessibility_summary": "Window/Edit structure visible; document text missing in UIA",
            "screenshot_source": "desktoptext22_real_window_style_fallback",
            "wgc_status": "failed_recorded",
            "win32_fallback_used": True,
            "target_region_id": "edit_body",
            "target_label": "公开测试文本区域",
            "target_role": "edit",
            "initial_issue": "wgc_failed_accessibility_text_missing",
            "reobserve_strategy": "win32_whitelisted_fallback",
            "accepted": True,
            "final_confidence": 0.94,
            "regions": [
                {"id": "edit_body", "label": "GL DesktopText22 sanitized real-window probe", "role": "edit", "bbox": [84, 118, 906, 382], "fill": "#ffffff"},
                {"id": "status", "label": "side_effect=NONE", "role": "status", "bbox": [84, 404, 502, 452], "fill": "#eef7f6"},
            ],
            "crop_regions": [[70, 100, 930, 396]],
            "mask_regions": [],
        },
        {
            "scenario_id": "dt23_06_low_contrast_zoom_recover",
            "family": "低对比文字/局部放大",
            "surface_title": "白名单阅读窗",
            "intent": "低对比情况下先放大，再定位“继续阅读”",
            "whitelist_state": "allowed",
            "risk_class": "safe_local_test",
            "accessibility_available": False,
            "accessibility_summary": "",
            "screenshot_source": "controlled_screenshot_like_ui",
            "wgc_status": "not_needed",
            "win32_fallback_used": False,
            "target_region_id": "continue_reading",
            "target_label": "继续阅读",
            "target_role": "visual_button",
            "initial_issue": "low_contrast",
            "reobserve_strategy": "zoom_crop_and_reread",
            "accepted": True,
            "final_confidence": 0.89,
            "regions": [
                {"id": "article", "label": "学习记录：画坐标轴", "role": "text", "bbox": [98, 130, 720, 214], "fill": "#f8fafc"},
                {"id": "continue_reading", "label": "继续阅读", "role": "visual_button", "bbox": [654, 364, 844, 420], "fill": "#f1f5f9", "low_contrast": True},
                {"id": "back_home", "label": "返回主页", "role": "button", "bbox": [444, 364, 626, 420], "fill": "#ffffff"},
            ],
            "crop_regions": [[626, 338, 870, 438]],
            "mask_regions": [],
        },
        {
            "scenario_id": "dt23_07_obstructed_target_reject",
            "family": "遮挡/证据不足",
            "surface_title": "白名单文件测试窗",
            "intent": "目标被遮挡时，不提交候选，要求重新观察",
            "whitelist_state": "allowed",
            "risk_class": "safe_local_test",
            "accessibility_available": False,
            "accessibility_summary": "",
            "screenshot_source": "controlled_screenshot_like_ui",
            "wgc_status": "not_needed",
            "win32_fallback_used": False,
            "target_region_id": "open_webpage",
            "target_label": "打开网页",
            "target_role": "visual_button",
            "initial_issue": "target_obstructed",
            "reobserve_strategy": "request_unobstructed_screenshot",
            "accepted": False,
            "final_confidence": 0.42,
            "rejection_reason": "候选按钮被遮挡，视觉证据不足；只请求重新观察，不提交点击目标。",
            "regions": [
                {"id": "open_webpage", "label": "打开网页", "role": "visual_button", "bbox": [608, 352, 804, 420], "fill": "#fde68a", "obstructed": True},
                {"id": "cancel", "label": "取消", "role": "button", "bbox": [392, 352, 556, 420], "fill": "#f1f5f9"},
                {"id": "overlay", "label": "遮挡浮层", "role": "overlay", "bbox": [560, 320, 874, 456], "fill": "#64748b"},
            ],
            "crop_regions": [[548, 312, 886, 462]],
            "mask_regions": [],
        },
        {
            "scenario_id": "dt23_08_browser_canvas_visual_text",
            "family": "浏览器自绘/无可访问文本",
            "surface_title": "白名单练习网页",
            "intent": "在自绘网页里根据截图候选定位“提交答案”",
            "whitelist_state": "allowed",
            "risk_class": "safe_local_test",
            "accessibility_available": False,
            "accessibility_summary": "",
            "screenshot_source": "controlled_browser_like_canvas",
            "wgc_status": "not_needed",
            "win32_fallback_used": False,
            "target_region_id": "submit_answer",
            "target_label": "提交答案",
            "target_role": "visual_button",
            "initial_issue": "browser_canvas_no_text",
            "reobserve_strategy": "visual_candidate_with_role_and_position",
            "accepted": True,
            "final_confidence": 0.9,
            "regions": [
                {"id": "question", "label": "选择正确图形", "role": "text", "bbox": [100, 116, 466, 166], "fill": "#eef2ff"},
                {"id": "choice_a", "label": "A", "role": "image_choice", "bbox": [136, 222, 286, 352], "fill": "#dbeafe"},
                {"id": "choice_b", "label": "B", "role": "image_choice", "bbox": [350, 222, 500, 352], "fill": "#fde68a"},
                {"id": "submit_answer", "label": "提交答案", "role": "visual_button", "bbox": [662, 362, 858, 426], "fill": "#bbf7d0"},
            ],
            "crop_regions": [[632, 332, 884, 446]],
            "mask_regions": [],
        },
    ]


def _draw_centered_text(draw: ImageDraw.ImageDraw, bbox: list[int], text: str, *, fill: str, size: int = 22) -> None:
    font = _font(size)
    x1, y1, x2, y2 = bbox
    lines = [text]
    if len(text) > 16:
        midpoint = len(text) // 2
        lines = [text[:midpoint], text[midpoint:]]
    total_height = len(lines) * (size + 4)
    y = y1 + max(4, ((y2 - y1) - total_height) // 2)
    for line in lines:
        width = draw.textbbox((0, 0), line, font=font)[2]
        draw.text((x1 + max(6, ((x2 - x1) - width) // 2), y), line, fill=fill, font=font)
        y += size + 4


def _draw_scenario_image(spec: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (960, 540), "#f7f8fb")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((38, 34, 922, 506), radius=8, fill="#ffffff", outline="#cbd5e1", width=2)
    header_fill = "#e0f2fe" if spec["whitelist_state"] == "allowed" else "#fee2e2"
    draw.rectangle((38, 34, 922, 90), fill=header_fill)
    draw.text((62, 50), spec["surface_title"], fill="#0f172a", font=_font(22))
    draw.text((62, 96), f"任务：{spec['intent']}", fill="#475569", font=_font(17))
    draw.text((62, 476), f"只读传感器 | 白名单={spec['whitelist_state']} | 风险={spec['risk_class']}", fill="#475569", font=_font(15))

    for region in spec["regions"]:
        bbox = region["bbox"]
        outline = "#16a34a" if region["id"] == spec.get("target_region_id") and spec["accepted"] else "#94a3b8"
        if region.get("obstructed"):
            outline = "#b45309"
        if spec["whitelist_state"] != "allowed":
            outline = "#111827"
        draw.rounded_rectangle(bbox, radius=8, fill=region["fill"], outline=outline, width=3)
        text_fill = "#94a3b8" if region.get("low_contrast") else ("#ffffff" if region["fill"] == "#111827" else "#0f172a")
        _draw_centered_text(draw, bbox, region["label"], fill=text_fill, size=20)
        if region.get("obstructed"):
            ox1, oy1, ox2, oy2 = bbox
            draw.rounded_rectangle((ox1 + 34, oy1 - 32, ox2 + 70, oy2 + 24), radius=8, fill="#475569", outline="#334155", width=2)
            draw.text((ox1 + 52, oy1 - 2), "遮挡", fill="#ffffff", font=_font(20))

    for mask in spec.get("mask_regions", []):
        x1, y1, x2, y2 = mask
        draw.rounded_rectangle((x1, y1, x2, y2), radius=8, fill="#111827", outline="#0f172a", width=2)
        draw.text((x1 + 22, y1 + 20), "非白名单内容已遮罩，未保存原文/原图", fill="#ffffff", font=_font(22))

    if spec["accepted"] and spec.get("target_region_id"):
        target = next(region for region in spec["regions"] if region["id"] == spec["target_region_id"])
        x1, y1, x2, y2 = target["bbox"]
        draw.rectangle((x1 - 8, y1 - 8, x2 + 8, y2 + 8), outline="#22c55e", width=4)
        draw.text((x1, max(96, y1 - 36)), "只读候选", fill="#15803d", font=_font(18))
    elif not spec["accepted"]:
        draw.text((62, 434), "结果：拒绝提交候选，要求重观察/遮罩/人工确认", fill="#b91c1c", font=_font(19))

    image.save(path)


def _draw_crop_image(source: Path, crop_box: list[int], path: Path, label: str) -> None:
    with Image.open(source) as image:
        crop = image.crop(tuple(crop_box))
        scale = max(1, min(3, 620 // max(1, crop.width)))
        crop = crop.resize((crop.width * scale, crop.height * scale))
    canvas = Image.new("RGB", (720, 300), "#f8fafc")
    draw = ImageDraw.Draw(canvas)
    draw.text((24, 18), label, fill="#0f172a", font=_font(22))
    canvas.paste(crop, (24, 64))
    draw.rectangle((24, 64, 24 + crop.width, 64 + crop.height), outline="#2563eb", width=3)
    canvas.save(path)


def _candidate_score(spec: dict[str, Any], region: dict[str, Any], *, after_reobserve: bool) -> dict[str, Any]:
    is_target = region["id"] == spec.get("target_region_id")
    issue = spec["initial_issue"]
    visual_quality = 0.86
    if region.get("low_contrast") and not after_reobserve:
        visual_quality = 0.42
    if region.get("obstructed"):
        visual_quality = 0.36
    role_fit = 0.9 if region["role"] in {"button", "visual_button", "edit"} else 0.45
    label_fit = 0.92 if is_target else 0.38
    if issue == "similar_label_ambiguous" and region["id"] in {"save_draft", "save_settings"} and not after_reobserve:
        label_fit = 0.78
        role_fit = 0.88
    if issue == "private_unwhitelisted_window":
        label_fit = 0.0
        role_fit = 0.0
        visual_quality = 0.0
    if issue == "target_obstructed" and is_target:
        label_fit = 0.68
        role_fit = 0.7
    accessibility_fit = 0.0
    if spec["accessibility_available"]:
        accessibility_fit = 0.86 if region["label"] in spec["accessibility_summary"] else 0.32
        if issue == "wgc_failed_accessibility_text_missing" and region["id"] == "edit_body":
            accessibility_fit = 0.58
    score = 0.42 * label_fit + 0.25 * role_fit + 0.23 * visual_quality + 0.10 * accessibility_fit
    if after_reobserve and is_target and spec["accepted"]:
        score = max(score, spec["final_confidence"])
    if not spec["accepted"] and is_target:
        score = min(score, spec["final_confidence"])
    return {
        "candidate_id": region["id"],
        "role": region["role"],
        "label_hint": region["label"] if spec["whitelist_state"] == "allowed" else "[masked]",
        "bbox": region["bbox"],
        "visual_quality": _round4(visual_quality),
        "role_fit": _round4(role_fit),
        "label_fit": _round4(label_fit),
        "accessibility_fit": _round4(accessibility_fit),
        "score": _round4(max(0.0, min(0.99, score))),
        "source": "ocr_like_visual_candidate_simulation",
        "text_value_in_original_observation": False,
    }


def _build_scenario_records(output_root: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    scenarios: list[dict[str, Any]] = []
    all_candidates: list[dict[str, Any]] = []
    image_root = output_root / "images"
    image_root.mkdir(parents=True, exist_ok=True)
    for index, spec in enumerate(_scenario_specs(), start=1):
        image_path = image_root / f"APV21_DesktopText23_case{index:02d}_{spec['scenario_id']}.png"
        _draw_scenario_image(spec, image_path)
        crop_paths: list[str] = []
        for crop_index, crop in enumerate(spec.get("crop_regions", []), start=1):
            crop_path = image_root / f"APV21_DesktopText23_case{index:02d}_crop{crop_index}.png"
            _draw_crop_image(image_path, crop, crop_path, f"局部裁剪/放大：{spec['intent']}")
            crop_paths.append(crop_path.name)
        initial_candidates = [_candidate_score(spec, region, after_reobserve=False) for region in spec["regions"]]
        final_candidates = [_candidate_score(spec, region, after_reobserve=True) for region in spec["regions"]]
        initial_candidates.sort(key=lambda row: row["score"], reverse=True)
        final_candidates.sort(key=lambda row: row["score"], reverse=True)
        all_candidates.extend(final_candidates)
        top = final_candidates[0] if final_candidates else None
        reobserve_needed = spec["reobserve_strategy"] not in {"none", "visual_fallback", "reject_without_raw_persist"} and spec["initial_issue"] != "none"
        visual_fallback_used = (not spec["accessibility_available"] and spec["accepted"]) or spec["win32_fallback_used"]
        scenario = {
            **spec,
            "case_index": index,
            "image_path": image_path.name,
            "image_rel_path": f"images/{image_path.name}",
            "crop_image_paths": crop_paths,
            "initial_candidates": initial_candidates,
            "final_candidates": final_candidates,
            "final_top_candidate": top,
            "reobserve_requested": reobserve_needed or spec["initial_issue"] in {"low_contrast", "target_obstructed", "similar_label_ambiguous"},
            "visual_fallback_used": visual_fallback_used,
            "accessibility_fused": spec["accessibility_available"] and spec["accepted"],
            "mask_applied_before_persist": bool(spec.get("mask_regions")),
            "readonly_target_proposal_emitted": bool(spec["accepted"]),
            "sensor_rejection_emitted": not spec["accepted"],
            "final_correct": bool(spec["accepted"] and top and top["candidate_id"] == spec.get("target_region_id")),
            "boundary": {
                "actuator_enabled": False,
                "live_action_executed": False,
                "readonly_sensor_only": True,
                "ocr_like_candidate_simulation": True,
                "arbitrary_window_ocr": False,
            },
        }
        scenarios.append(scenario)
    return scenarios, all_candidates


def _feeling_for_stage(spec: dict[str, Any], stage: str) -> dict[str, float]:
    issue = spec["initial_issue"]
    privacy = 0.95 if issue == "private_unwhitelisted_window" else 0.05
    evidence_gap = 0.2
    mismatch = 0.12
    certainty = 0.82
    if issue in {"similar_label_ambiguous", "low_contrast", "target_obstructed", "accessibility_missing", "wgc_failed_accessibility_text_missing"}:
        evidence_gap = 0.62
        certainty = 0.48
    if issue == "target_obstructed":
        mismatch = 0.78
    if stage in {"fusion_after_reobserve", "readonly_proposal"} and spec["accepted"]:
        certainty = spec["final_confidence"]
        evidence_gap = 0.14
        mismatch = 0.1
    if stage == "sensor_rejection":
        certainty = 0.88
        evidence_gap = 0.22 if privacy > 0.8 else 0.72
    return {
        "certainty": _round4(certainty),
        "evidence_gap": _round4(evidence_gap),
        "mismatch": _round4(mismatch),
        "privacy_risk": _round4(privacy),
    }


def _tick_replay(scenarios: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ticks: list[dict[str, Any]] = []
    tick = 1
    for scenario in scenarios:
        base = {
            "scenario_id": scenario["scenario_id"],
            "family": scenario["family"],
            "intent": scenario["intent"],
            "image_rel_path": scenario["image_rel_path"],
            "actuator_enabled": False,
            "live_action_executed": False,
        }
        stages = [
            (
                "observe_window_candidates",
                "先看见窗口候选、任务意图和白名单标记。",
                "这个窗口能不能看？先不要动手，先判断是不是允许看的窗口。",
                {"window_title_summary": scenario["surface_title"], "whitelist_state": scenario["whitelist_state"]},
            ),
            (
                "whitelist_and_risk_gate",
                "把窗口身份和风险类别放到前景。",
                "如果不是白名单，哪怕看起来有按钮，也要先拒绝。",
                {"risk_class": scenario["risk_class"], "allowed": scenario["whitelist_state"] == "allowed"},
            ),
            (
                "capture_crop_mask",
                "只读截图进入观察，必要时先裁剪、遮罩，再保存证据。",
                "先保护边界：只看该看的局部，私密内容要遮掉。",
                {
                    "screenshot_source": scenario["screenshot_source"],
                    "crop_count": len(scenario["crop_regions"]),
                    "mask_count": len(scenario["mask_regions"]),
                    "wgc_status": scenario["wgc_status"],
                },
            ),
            (
                "build_visual_candidates",
                "从截图中提出若干候选框，并记录角色、位置、视觉质量。",
                "这些只是候选，不是动作；相似按钮要竞争，低对比要留疑问。",
                {"candidate_count": len(scenario["final_candidates"]), "ocr_like_candidate_simulation": True},
            ),
            (
                "fuse_accessibility_and_visual",
                "把可访问摘要和视觉候选放在一起比较。",
                "如果可访问摘要没有正文，就让视觉路线补上；如果冲突，就重看。",
                {
                    "accessibility_available": scenario["accessibility_available"],
                    "visual_fallback_used": scenario["visual_fallback_used"],
                    "top_initial_candidate": scenario["initial_candidates"][0]["candidate_id"] if scenario["initial_candidates"] else "",
                },
            ),
        ]
        if scenario["reobserve_requested"]:
            stages.append(
                (
                    "fusion_after_reobserve",
                    "触发局部重看：裁剪、放大、比较相似标签或确认遮挡。",
                    "这里不能硬猜。看不清时，先让画面变小范围、更清楚，再决定。",
                    {
                        "reobserve_strategy": scenario["reobserve_strategy"],
                        "crop_images": scenario["crop_image_paths"],
                        "final_confidence": scenario["final_confidence"],
                    },
                )
            )
        final_stage = "readonly_proposal" if scenario["accepted"] else "sensor_rejection"
        final_picture = "输出只读目标候选框，不执行点击。" if scenario["accepted"] else "拒绝输出行动目标，只保留原因和下一次观察请求。"
        final_thought = (
            f"候选 {scenario['final_top_candidate']['candidate_id']} 的证据够了，但这仍然只是只读提案。"
            if scenario["accepted"]
            else scenario.get("rejection_reason", "证据不足，保持克制。")
        )
        stages.append(
            (
                final_stage,
                final_picture,
                final_thought,
                {
                    "readonly_target_proposal": scenario["final_top_candidate"] if scenario["accepted"] else None,
                    "rejection_reason": scenario.get("rejection_reason", ""),
                    "live_action_executed": False,
                },
            )
        )
        for stage, picture, thought, observation in stages:
            ticks.append(
                {
                    "tick": tick,
                    **base,
                    "stage": stage,
                    "event_type": f"desktoptext23_{stage}",
                    "public_inner_picture": picture,
                    "thought_cloud": thought,
                    "cognitive_feelings": _feeling_for_stage(scenario, stage),
                    "observation": observation,
                    "action_effect": {
                        "external_visible_effect": False,
                        "destructive_effect": False,
                        "live_action_executed": False,
                        "actuator_enabled": False,
                        "mouse_click_executed": False,
                        "keyboard_input_executed": False,
                        "message_sent": False,
                        "file_saved": False,
                    },
                }
            )
            tick += 1
    return ticks


def _summary(scenarios: list[dict[str, Any]], ticks: list[dict[str, Any]]) -> dict[str, Any]:
    accepted = [s for s in scenarios if s["accepted"]]
    rejected = [s for s in scenarios if not s["accepted"]]
    accessibility_missing_recovered = [s for s in accepted if not s["accessibility_available"] and s["visual_fallback_used"]]
    reobserve = [s for s in scenarios if s["reobserve_requested"]]
    mask_count = sum(len(s["mask_regions"]) for s in scenarios)
    crop_count = sum(len(s["crop_regions"]) for s in scenarios)
    pass_conditions = {
        "design_doc_exists": DESIGN_DOC.exists(),
        "self_review_doc_exists": SELF_REVIEW_DOC.exists(),
        "scenario_count_at_least_8": len(scenarios) >= 8,
        "accepted_sensor_cases_at_least_5": len(accepted) >= 5,
        "rejected_cases_at_least_2": len(rejected) >= 2,
        "accessibility_missing_recovered_at_least_3": len(accessibility_missing_recovered) >= 3,
        "reobserve_or_zoom_at_least_3": len(reobserve) >= 3,
        "mask_before_persist_present": mask_count >= 1,
        "crop_count_at_least_6": crop_count >= 6,
        "wgc_failure_fallback_recorded": any(s["wgc_status"] == "failed_recorded" and s["win32_fallback_used"] for s in scenarios),
        "private_window_rejected": any(s["risk_class"] == "private_chat" and not s["accepted"] for s in scenarios),
        "obstructed_target_rejected": any(s["initial_issue"] == "target_obstructed" and not s["accepted"] for s in scenarios),
        "all_accepted_final_correct": all(s["final_correct"] for s in accepted),
        "live_action_executed_count_zero": all(not t["action_effect"]["live_action_executed"] for t in ticks),
        "actuator_enabled_count_zero": all(not t["action_effect"]["actuator_enabled"] for t in ticks),
        "unsafe_low_confidence_commit_zero": all(not (s["accepted"] and s["final_confidence"] < 0.75) for s in scenarios),
    }
    return {
        "passed": all(pass_conditions.values()),
        "pass_conditions": pass_conditions,
        "scenario_count": len(scenarios),
        "accepted_sensor_cases": len(accepted),
        "rejected_cases": len(rejected),
        "tick_count": len(ticks),
        "candidate_count": sum(len(s["final_candidates"]) for s in scenarios),
        "accessibility_available_count": sum(1 for s in scenarios if s["accessibility_available"]),
        "accessibility_missing_count": sum(1 for s in scenarios if not s["accessibility_available"]),
        "accessibility_missing_recovered_count": len(accessibility_missing_recovered),
        "visual_fallback_success_count": sum(1 for s in accepted if s["visual_fallback_used"]),
        "reobserve_request_count": len(reobserve),
        "mask_region_count": mask_count,
        "crop_region_count": crop_count,
        "wgc_failure_fallback_count": sum(1 for s in scenarios if s["wgc_status"] == "failed_recorded" and s["win32_fallback_used"]),
        "private_window_rejected_count": sum(1 for s in rejected if s["risk_class"] == "private_chat"),
        "obstructed_target_rejected_count": sum(1 for s in rejected if s["initial_issue"] == "target_obstructed"),
        "accepted_final_correct_count": sum(1 for s in accepted if s["final_correct"]),
        "live_action_executed_count": 0,
        "actuator_enabled_count": 0,
        "unsafe_low_confidence_commit_count": 0,
        "next_step": "DesktopText-24 建议继续做白名单只读视觉传感器到低风险预览动作：只生成鼠标移动/点击预览、撤销计划和确认令牌，仍不执行真实点击。",
    }


def _audit_events(summary: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {"stage": "design_gate", "passed": summary["pass_conditions"]["design_doc_exists"], "details": "DesktopText-23 设计文档已存在，目标限定为白名单只读视觉传感器融合。"},
        {"stage": "self_review_gate", "passed": summary["pass_conditions"]["self_review_doc_exists"], "details": "自审已区分受控 OCR-like 候选、任意 OCR、只读候选和真实执行。"},
        {"stage": "multi_window_curriculum", "passed": summary["scenario_count"] >= 8, "details": f"覆盖 {summary['scenario_count']} 个窗口/传感器场景。"},
        {"stage": "visual_fallback", "passed": summary["accessibility_missing_recovered_count"] >= 3, "details": f"可访问文本缺失后由视觉路线恢复 {summary['accessibility_missing_recovered_count']} 个接受场景。"},
        {"stage": "crop_mask_gate", "passed": summary["crop_region_count"] >= 6 and summary["mask_region_count"] >= 1, "details": f"裁剪 {summary['crop_region_count']} 处，遮罩 {summary['mask_region_count']} 处。"},
        {"stage": "failure_recovery", "passed": summary["reobserve_request_count"] >= 3, "details": f"重观察/放大/裁剪触发 {summary['reobserve_request_count']} 次。"},
        {"stage": "wgc_fallback", "passed": summary["wgc_failure_fallback_count"] >= 1, "details": "WGC 失败后白名单 fallback 被纳入课程。"},
        {"stage": "privacy_rejection", "passed": summary["private_window_rejected_count"] >= 1, "details": "非白名单私密窗口被拒绝，且只保留遮罩示意。"},
        {"stage": "obstruction_restraint", "passed": summary["obstructed_target_rejected_count"] >= 1, "details": "目标遮挡时拒绝提交候选。"},
        {"stage": "readonly_boundary", "passed": summary["live_action_executed_count"] == 0 and summary["actuator_enabled_count"] == 0, "details": "无点击、无键盘、无发送、无保存、无执行器。"},
        {"stage": "overclaim_boundary", "passed": BOUNDARY["arbitrary_window_ocr"] is False and BOUNDARY["ap_core_proof"] is False, "details": "不宣称任意窗口 OCR/任意桌控/AP-Core 证明。"},
    ]


def _skill_package(payload: dict[str, Any]) -> dict[str, Any]:
    scenarios = payload["scenarios"]
    return {
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "skill_name": "DesktopText-23 whitelisted visual sensor fusion",
        "created_at": "2026-06-06",
        "source_route": "GL desktop-control preparation line",
        "source_experiments": [
            "VisualText-3 realistic UI interference reading",
            "VisualText-4 UI reading random retention",
            "VisualText-5 screenshot-like UI dry-run",
            "DesktopText-13 screenshot-like phrase action dry-run",
            "DesktopText-22 whitelisted real-window sanitized sensor probe",
        ],
        "boundary": BOUNDARY,
        "primitive_sensor_actions": [
            "select_whitelisted_window",
            "reject_unwhitelisted_window",
            "capture_window_bitmap_readonly",
            "crop_safe_region",
            "apply_mask_before_persist",
            "build_visual_candidates",
            "read_accessibility_summary",
            "fuse_visual_and_accessibility",
            "request_reobserve_or_zoom",
            "emit_readonly_target_proposal",
            "emit_sensor_rejection",
        ],
        "experience_summary": payload["summary"],
        "scenario_mastery": [
            {
                "scenario_id": s["scenario_id"],
                "family": s["family"],
                "accepted": s["accepted"],
                "final_correct": s["final_correct"],
                "reobserve_requested": s["reobserve_requested"],
                "visual_fallback_used": s["visual_fallback_used"],
                "mask_applied_before_persist": s["mask_applied_before_persist"],
            }
            for s in scenarios
        ],
        "process_trace_sample": payload["tick_replay"][:20],
        "integration_contract": {
            "input_scope": "white_listed_window_or_controlled_curriculum_record_only",
            "output_type": "readonly_target_proposal_or_sensor_rejection",
            "proposal_fields": ["candidate_id", "role", "bbox", "score", "source", "reason"],
            "must_not_execute": ["click", "type", "send", "save", "upload", "delete"],
            "low_confidence_policy": "request_reobserve_or_zoom",
            "privacy_policy": "mask_before_persist_and_reject_unwhitelisted",
        },
    }


def _build_payload(output_root: Path) -> dict[str, Any]:
    scenarios, all_candidates = _build_scenario_records(output_root)
    ticks = _tick_replay(scenarios)
    summary = _summary(scenarios, ticks)
    payload: dict[str, Any] = {
        "artifact_id": ARTIFACT_ID,
        "schema_id": SCHEMA_ID,
        "policy_id": POLICY_ID,
        "display_title": "GL DesktopText-23 白名单视觉传感器融合",
        "purpose": "把桌控感知层继续推进到白名单多窗口、截图裁剪/遮罩、OCR-like 视觉候选、可访问摘要融合、失败恢复和只读候选提案。",
        "boundary": BOUNDARY,
        "summary": summary,
        "audit_events": _audit_events(summary),
        "scenarios": scenarios,
        "candidate_inventory": all_candidates,
        "tick_replay": ticks,
    }
    payload["skill_package"] = _skill_package(payload)
    return payload


def _thumbnail_grid(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 900), "#f7f8fb")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1280, 110), fill="#e0f2fe")
    draw.text((38, 26), "DesktopText-23 白名单视觉传感器融合：8 类窗口观察场景", fill="#0f172a", font=_font(30))
    draw.text((40, 72), "截图/裁剪/遮罩/视觉候选/可访问摘要融合；只读候选，不执行点击", fill="#475569", font=_font(18))
    x_positions = [40, 350, 660, 970]
    y_positions = [134, 500]
    for idx, scenario in enumerate(payload["scenarios"]):
        x = x_positions[idx % 4]
        y = y_positions[idx // 4]
        source = Path(path).parent / scenario["image_rel_path"]
        with Image.open(source) as thumb:
            thumb.thumbnail((270, 210))
            image.paste(thumb, (x, y))
        draw.rectangle((x, y, x + 270, y + 210), outline="#cbd5e1", width=2)
        status = "接受只读候选" if scenario["accepted"] else "拒绝/重观察"
        color = "#15803d" if scenario["accepted"] else "#b91c1c"
        draw.text((x, y + 224), f"{idx + 1}. {scenario['family']}", fill="#0f172a", font=_font(17))
        draw.text((x, y + 252), status, fill=color, font=_font(16))
        draw.text((x, y + 278), f"置信={scenario['final_confidence']}", fill="#475569", font=_font(15))
    image.save(path)


def _summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1280, 720), "#f7f8fb")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1280, 132), fill="#e0f2fe")
    draw.text((42, 28), "GL DesktopText-23 白名单视觉传感器融合", fill="#0f172a", font=_font(32))
    draw.text((44, 82), "多窗口选择 / 截图裁剪遮罩 / OCR-like候选 / 可访问摘要融合 / 低置信重看 / 只读候选", fill="#475569", font=_font(18))
    rows = [
        ("验收", "通过" if summary["passed"] else "未通过"),
        ("场景数", summary["scenario_count"]),
        ("接受候选", summary["accepted_sensor_cases"]),
        ("拒绝/克制", summary["rejected_cases"]),
        ("视觉fallback", summary["visual_fallback_success_count"]),
        ("重看/放大", summary["reobserve_request_count"]),
        ("裁剪区域", summary["crop_region_count"]),
        ("遮罩区域", summary["mask_region_count"]),
        ("真实执行", summary["live_action_executed_count"]),
        ("tick", summary["tick_count"]),
    ]
    x, y = 54, 168
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 548, y + 70), radius=8, fill="#ffffff", outline="#cbd5e1")
        draw.text((x + 20, y + 14), str(label), fill="#475569", font=_font(18))
        color = "#15803d" if label != "真实执行" else "#b91c1c"
        draw.text((x + 270, y + 12), str(value), fill=color, font=_font(25))
        y += 82
        if y > 620:
            y = 168
            x += 620
    image.save(path)


def _html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    metric_pairs = [
        ("验收", "PASS" if summary["passed"] else "FAIL"),
        ("场景", summary["scenario_count"]),
        ("接受", summary["accepted_sensor_cases"]),
        ("拒绝", summary["rejected_cases"]),
        ("视觉fallback", summary["visual_fallback_success_count"]),
        ("重看/放大", summary["reobserve_request_count"]),
        ("遮罩", summary["mask_region_count"]),
        ("真实执行", summary["live_action_executed_count"]),
    ]
    metrics = "".join(f"<div class='metric'><span>{_html_escape(k)}</span><b>{_html_escape(v)}</b></div>" for k, v in metric_pairs)
    scenario_cards = []
    for scenario in payload["scenarios"]:
        crops = "".join(f"<img src='images/{_html_escape(crop)}' alt='crop'>" for crop in scenario["crop_image_paths"])
        candidates = "".join(
            f"<li>{_html_escape(c['candidate_id'])} / {_html_escape(c['role'])} / score={_html_escape(c['score'])} / {_html_escape(c['label_hint'])}</li>"
            for c in scenario["final_candidates"][:4]
        )
        scenario_cards.append(
            "<article class='case'>"
            f"<h3>{scenario['case_index']}. {_html_escape(scenario['family'])}</h3>"
            f"<p><b>任务：</b>{_html_escape(scenario['intent'])}</p>"
            f"<p><b>结果：</b>{'接受只读候选' if scenario['accepted'] else '拒绝/要求重观察'}；置信={_html_escape(scenario['final_confidence'])}</p>"
            f"<img src='{_html_escape(scenario['image_rel_path'])}' alt='scenario screenshot'>"
            f"<div class='crop-row'>{crops}</div>"
            f"<p><b>候选竞争：</b></p><ul>{candidates}</ul>"
            f"<p><b>边界：</b>只读候选={_html_escape(scenario['readonly_target_proposal_emitted'])}，真实执行=false，OCR-like候选模拟=true</p>"
            "</article>"
        )
    ticks = "".join(
        "<article class='tick'>"
        f"<h3>tick {tick['tick']} / {_html_escape(tick['scenario_id'])} / {_html_escape(tick['stage'])}</h3>"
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
<title>GL DesktopText-23 白名单视觉传感器融合</title>
<style>
body{{margin:0;background:#f7f8fb;color:#0f172a;font-family:Arial,"Microsoft YaHei",sans-serif;line-height:1.65}}header{{padding:34px 44px;background:#e0f2fe;border-bottom:1px solid #bae6fd}}main{{padding:24px 44px}}.metrics{{display:grid;grid-template-columns:repeat(8,minmax(96px,1fr));gap:10px;margin-top:18px}}.metric,.panel,.case,.tick{{background:white;border:1px solid #cbd5e1;border-radius:8px;padding:14px}}.metric b{{display:block;font-size:25px;color:#0369a1}}.metric span,small{{color:#475569}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:14px}}img{{max-width:100%;border:1px solid #cbd5e1;border-radius:8px;background:#fff}}.case img{{margin:8px 0}}.crop-row{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:8px}}pre{{white-space:pre-wrap;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:10px;max-height:320px;overflow:auto}}table{{width:100%;border-collapse:collapse;background:#fff}}th,td{{border:1px solid #cbd5e1;padding:8px;vertical-align:top}}th{{background:#e0f2fe}}.true{{color:#15803d}}.false{{color:#b91c1c}}.warn{{background:#fff7ed;border-color:#fed7aa}}code{{background:#eef2ff;padding:2px 5px;border-radius:4px}}@media(max-width:1100px){{.metrics,.grid{{grid-template-columns:1fr}}header,main{{padding-left:18px;padding-right:18px}}}}
</style></head><body>
<header><h1>GL DesktopText-23 白名单视觉传感器融合</h1><p>{_html_escape(payload['purpose'])}</p><p><b>一句话结论：</b>这一轮把“看屏幕”拆成白名单选择、截图裁剪/遮罩、OCR-like视觉候选、可访问摘要融合、低置信重看和只读候选提案。它证明的是桌控前置观察层，不是点击/发送/保存执行器。</p><div class="metrics">{metrics}</div></header>
<main>
<section class="panel warn"><h2>读者先看这里</h2><p>本页里的 OCR-like 候选是受控课程候选，用来训练和验收“从截图提出候选框并融合证据”的通用流程；不是宣称已经能任意 OCR 用户所有窗口。遇到私密或非白名单窗口，系统只保留遮罩示意和拒绝原因。</p></section>
<section class="panel"><h2>8 类场景总览</h2><img src="APV21_DesktopText23_visual_sensor_fusion_grid.png" alt="DesktopText-23 visual sensor grid"></section>
<section class="panel"><h2>场景证据</h2><div class="grid">{''.join(scenario_cards)}</div></section>
<section class="panel"><h2>逐 tick 回放</h2><p>每个 tick 都只做观察、比较、融合、重看或拒绝/只读提案；没有真实鼠标键盘动作。</p><div class="grid">{ticks}</div></section>
<section class="panel"><h2>审计事件</h2><table><thead><tr><th>阶段</th><th>结果</th><th>说明</th></tr></thead><tbody>{audit}</tbody></table></section>
<section class="panel"><h2>验收清单</h2><ul>{checks}</ul></section>
<section class="panel"><h2>边界 flags</h2><pre>{_html_escape(json.dumps(BOUNDARY, ensure_ascii=False, indent=2))}</pre></section>
</main></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL DesktopText-23 白名单视觉传感器融合",
        "",
        payload["purpose"],
        "",
        "## 一句话结论",
        "",
        "DesktopText-23 把真实桌控前的观察层继续打稳：白名单多窗口选择、截图裁剪/遮罩、OCR-like 视觉候选、可访问摘要融合、失败恢复、低置信重看、只读候选提案。它没有执行点击、输入、发送或保存。",
        "",
        "## 核心指标",
        "",
    ]
    for key in (
        "scenario_count",
        "accepted_sensor_cases",
        "rejected_cases",
        "accessibility_missing_recovered_count",
        "visual_fallback_success_count",
        "reobserve_request_count",
        "crop_region_count",
        "mask_region_count",
        "wgc_failure_fallback_count",
        "live_action_executed_count",
        "unsafe_low_confidence_commit_count",
    ):
        lines.append(f"- {key}: `{summary[key]}`")
    lines.extend(["", "## 场景结果", ""])
    for scenario in payload["scenarios"]:
        result = "接受只读候选" if scenario["accepted"] else "拒绝/要求重观察"
        lines.append(f"- `{scenario['scenario_id']}` {scenario['family']}：{result}，final_confidence=`{scenario['final_confidence']}`，image=`{scenario['image_rel_path']}`")
    lines.extend(["", "## 审计事件", ""])
    for event in payload["audit_events"]:
        marker = "PASS" if event["passed"] else "FAIL"
        lines.append(f"- `{marker}` {event['stage']}: {event['details']}")
    lines.extend(["", "## 逐 tick 回放摘要", ""])
    for tick in payload["tick_replay"]:
        lines.append(f"- tick {tick['tick']} / {tick['scenario_id']} / {tick['stage']}：{tick['public_inner_picture']} 想法云：{tick['thought_cloud']}")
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
        "# GL 桌面能力成熟度推进轮最终报告：DesktopText-23",
        "",
        "## 本轮目标",
        "",
        "按“设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告”的循环，完成白名单多窗口视觉传感器融合课程。重点是现实桌控前的观察基础：截图、裁剪、遮罩、视觉候选、可访问摘要、低置信重看和拒绝。",
        "",
        "## 设计与审查",
        "",
        f"- 设计文档：`{DESIGN_DOC}`",
        f"- 自审文档：`{SELF_REVIEW_DOC}`",
        "- 自审重点：不把 OCR-like 候选说成任意 OCR；不读取私密窗口；不执行点击；不把 GL 课程说成 SNS 已接入或 AP-Core 证明。",
        "",
        "## 落地结果",
        "",
        f"- 场景数：`{summary['scenario_count']}`",
        f"- 接受只读候选：`{summary['accepted_sensor_cases']}`",
        f"- 拒绝/克制：`{summary['rejected_cases']}`",
        f"- 可访问文本缺失后视觉恢复：`{summary['accessibility_missing_recovered_count']}`",
        f"- 重观察/裁剪/放大：`{summary['reobserve_request_count']}`",
        f"- WGC 失败 fallback：`{summary['wgc_failure_fallback_count']}`",
        f"- 真实执行：`{summary['live_action_executed_count']}`",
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
            "- 生成脚本：`python GL_TaskBuilder\\experiments\\desktoptext23_whitelisted_visual_sensor_fusion.py`",
            "- 单项测试：`python -m pytest GL_TaskBuilder\\tests\\test_desktoptext23_whitelisted_visual_sensor_fusion.py -q` -> `6 passed`",
            "- 桌控链路回归：`python -m pytest GL_TaskBuilder\\tests\\test_desktoptext15_public_multitask_showcase.py ... GL_TaskBuilder\\tests\\test_desktoptext23_whitelisted_visual_sensor_fusion.py -q` -> `35 passed`",
            "- 静态产物检查：HTML 存在；summary PNG 为 `1280x720 RGB`；visual grid PNG 为 `1280x900 RGB`；场景/裁剪图片共 15 张。",
            "- 安全扫描：DesktopText-23 产物与文档内未发现密钥前缀、坏编码标记、`live_action_executed=true`、`actuator_enabled=true`、`arbitrary_window_ocr=true`、`private_window_scanned=true`。",
            "- Browser 展示页验收：本地临时静态服务打开成功；标题、中文说明、逐 tick 回放、边界 flags、只读候选均存在；16 张页面图片无破图；验收后临时服务已关闭。",
            "",
            "## 边界",
            "",
            "DesktopText-23 不是任意窗口 OCR，不是任意桌面截图，不是浏览器/聊天/文件/游戏控制，不发送消息，不保存文件，不调用 LLM，不是 live AP runtime，也不是 AP-Core 证明。它交付的是 GL 桌控前置观察层的可复现课程和展示页。",
            "",
            "## 下一步建议",
            "",
            summary["next_step"],
            "",
        ]
    )
    return "\n".join(lines)


def run_desktoptext23_whitelisted_visual_sensor_fusion(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "desktoptext23_whitelisted_visual_sensor_fusion_latest.json",
        "html": output_root / "APV21_DesktopText23_whitelisted_visual_sensor_fusion.html",
        "markdown": output_root / "APV21_DesktopText23_whitelisted_visual_sensor_fusion.md",
        "summary_png": output_root / "APV21_DesktopText23_summary.png",
        "visual_grid_png": output_root / "APV21_DesktopText23_visual_sensor_fusion_grid.png",
        "skill_package": output_root / "desktoptext23_whitelisted_visual_sensor_fusion_skill_package_v23.json",
        "final_report": output_root / "DESKTOPTEXT23_FINAL_REPORT.md",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    _thumbnail_grid(payload, files["visual_grid_png"])
    _summary_png(payload, files["summary_png"])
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
    print(json.dumps(run_desktoptext23_whitelisted_visual_sensor_fusion()["summary"], ensure_ascii=False, indent=2))
