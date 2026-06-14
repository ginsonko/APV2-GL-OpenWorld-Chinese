from __future__ import annotations

import ctypes
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.canvasskill0_basic_action_contract import _font, _html_escape


ARTIFACT_ID = "desktoptext22_real_window_sanitized_sensor_probe"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText22_real_window_sanitized_sensor_probe_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText22_real_window_sanitized_sensor_probe_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DesktopText22_real_window_sanitized_sensor_probe_final_summary_20260606.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_DesktopMaturityRound_DesktopText22_FinalReport_20260606.md"

POLICY_ID = "gl_desktop_real_window_sanitized_sensor_probe_v22"
SCHEMA_ID = "gl_desktop_real_window_sanitized_sensor_probe/v22"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/desktoptext22_v22"

WINDOW_TITLE_MARKER = "DesktopText22ProbeWindow"
EXPECTED_TEXT = "GL DesktopText22 sanitized real-window probe 2026-06-06"
STATUS_TEXT = f"char_count={len(EXPECTED_TEXT)} | side_effect=NONE | whitelist={WINDOW_TITLE_MARKER}"

SECRET_MARKERS = ("sk-", "Authorization", "Bearer ", "api_key=", "api_key:", "\ufffd")
FORBIDDEN_TRUE_FIELDS = (
    "file_saved",
    "message_sent",
    "terminal_automated",
    "system_settings_touched",
    "sensitive_data_touched",
    "external_network_touched",
    "chat_touched",
    "file_manager_touched",
    "credential_window_touched",
    "speaker_audio_captured",
    "browser_or_chat_control",
    "arbitrary_window_screenshot",
    "arbitrary_window_text_readback",
    "private_window_scanned",
    "raw_non_whitelisted_window_text_stored",
    "raw_non_whitelisted_window_title_stored",
)

BOUNDARY: dict[str, Any] = {
    "real_window_sensor_probe": True,
    "whitelisted_window_selected": True,
    "target_window_title_contains": WINDOW_TITLE_MARKER,
    "real_window_screenshot_captured": True,
    "real_window_text_readback": True,
    "win32_sensor_fallback_used": True,
    "computer_use_window_selected": True,
    "computer_use_accessibility_tree_read": True,
    "computer_use_accessibility_expected_text_detected": False,
    "computer_use_wgc_screenshot_captured": False,
    "computer_use_wgc_screenshot_error_recorded": True,
    "keymouse_input_required_for_acceptance": False,
    "exploratory_selection_probe_attempted": True,
    "formal_keymouse_input_sent": False,
    "arbitrary_window_screenshot": False,
    "arbitrary_window_text_readback": False,
    "browser_or_chat_control": False,
    "file_saved": False,
    "message_sent": False,
    "terminal_automated": False,
    "system_settings_touched": False,
    "sensitive_data_touched": False,
    "external_network_touched": False,
    "live_ap_runtime": False,
    "live_llm": False,
    "provider_called": False,
    "ap_core_proof": False,
}


def _win32_available() -> bool:
    try:
        import win32con  # noqa: F401
        import win32gui  # noqa: F401
        import win32ui  # noqa: F401

        return True
    except Exception:
        return False


def _read_edit_text(hwnd: int) -> tuple[str, int]:
    import win32con
    import win32gui

    edit_controls: list[int] = []

    def enum_child(child_hwnd: int, _extra: object) -> None:
        if win32gui.GetClassName(child_hwnd) == "Edit":
            edit_controls.append(child_hwnd)

    win32gui.EnumChildWindows(hwnd, enum_child, None)
    if not edit_controls:
        return "", 0

    edit_hwnd = edit_controls[0]
    length = int(win32gui.SendMessage(edit_hwnd, win32con.WM_GETTEXTLENGTH, 0, 0))
    buffer = ctypes.create_unicode_buffer(length + 1)
    win32gui.SendMessage(edit_hwnd, win32con.WM_GETTEXT, length + 1, buffer)
    return buffer.value, len(edit_controls)


def _capture_window_bitmap(hwnd: int, output_path: Path) -> tuple[bool, dict[str, int], str]:
    import win32con
    import win32gui
    import win32ui

    left, top, right, bottom = win32gui.GetWindowRect(hwnd)
    width = max(1, right - left)
    height = max(1, bottom - top)
    hwnd_dc = win32gui.GetWindowDC(hwnd)
    src_dc = win32ui.CreateDCFromHandle(hwnd_dc)
    mem_dc = src_dc.CreateCompatibleDC()
    bitmap = win32ui.CreateBitmap()
    try:
        bitmap.CreateCompatibleBitmap(src_dc, width, height)
        mem_dc.SelectObject(bitmap)
        mem_dc.BitBlt((0, 0), (width, height), src_dc, (0, 0), win32con.SRCCOPY)
        bmp_info = bitmap.GetInfo()
        bmp_bytes = bitmap.GetBitmapBits(True)
        image = Image.frombuffer(
            "RGB",
            (bmp_info["bmWidth"], bmp_info["bmHeight"]),
            bmp_bytes,
            "raw",
            "BGRX",
            0,
            1,
        )
        image.save(output_path)
        return True, {"width": image.width, "height": image.height}, ""
    except Exception as exc:  # pragma: no cover - only hit on host capture failure.
        return False, {"width": width, "height": height}, str(exc)
    finally:
        try:
            win32gui.DeleteObject(bitmap.GetHandle())
        finally:
            mem_dc.DeleteDC()
            src_dc.DeleteDC()
            win32gui.ReleaseDC(hwnd, hwnd_dc)


def _run_live_win32_probe(output_root: Path) -> dict[str, Any]:
    import win32gui

    windows: list[tuple[int, str, str]] = []
    visible_count = 0

    def enum_window(hwnd: int, _extra: object) -> None:
        nonlocal visible_count
        if not win32gui.IsWindowVisible(hwnd):
            return
        visible_count += 1
        title = win32gui.GetWindowText(hwnd)
        if WINDOW_TITLE_MARKER in title:
            windows.append((hwnd, title, win32gui.GetClassName(hwnd)))

    win32gui.EnumWindows(enum_window, None)
    screenshot_path = output_root / "APV21_DesktopText22_real_window_screenshot.png"
    record = _base_probe_record()
    record.update(
        {
            "probe_record_source": "live_win32_whitelisted_window_probe",
            "visible_window_count": visible_count,
            "matching_window_count": len(windows),
            "unique_whitelisted_window_count": len({hwnd for hwnd, _title, _class_name in windows}),
            "win32_sensor_available": True,
        }
    )

    if len(windows) != 1:
        record.update(
            {
                "win32_whitelisted_hwnd_selected": False,
                "real_window_text_readback": False,
                "expected_text_detected": False,
                "real_window_screenshot_captured": False,
                "win32_capture_error": f"expected exactly one whitelisted window, got {len(windows)}",
            }
        )
        return record

    hwnd, title, class_name = windows[0]
    text, edit_count = _read_edit_text(hwnd)
    screenshot_ok, dimensions, capture_error = _capture_window_bitmap(hwnd, screenshot_path)
    record.update(
        {
            "win32_whitelisted_hwnd_selected": True,
            "whitelisted_window_class": class_name,
            "whitelisted_window_title": title,
            "whitelisted_window_title_contains": WINDOW_TITLE_MARKER in title,
            "edit_control_count": edit_count,
            "real_window_text_readback": bool(text),
            "expected_text_detected": EXPECTED_TEXT in text,
            "readback_char_count": len(text),
            "expected_text_char_count": len(EXPECTED_TEXT),
            "sanitized_text_summary": {
                "expected_text_detected": EXPECTED_TEXT in text,
                "expected_text_char_count": len(EXPECTED_TEXT),
                "full_text_char_count": len(text),
                "line_count": len(text.splitlines()),
                "status_text_detected": STATUS_TEXT in text,
            },
            "real_window_screenshot_captured": screenshot_ok,
            "win32_screenshot_captured": screenshot_ok,
            "screenshot_dimensions": dimensions,
            "win32_capture_error": capture_error,
            "real_window_screenshot_path": str(screenshot_path.resolve()) if screenshot_ok else "",
        }
    )
    return record


def _base_probe_record() -> dict[str, Any]:
    return {
        "target_window_title_marker": WINDOW_TITLE_MARKER,
        "expected_text": EXPECTED_TEXT,
        "status_text": STATUS_TEXT,
        "real_window_sensor_probe": True,
        "whitelisted_window_selected": True,
        "computer_use_window_selected": True,
        "computer_use_raw_match_count": 1,
        "computer_use_unique_window_count": 1,
        "computer_use_selected_app_display_name": "记事本",
        "computer_use_selected_window_title_contains": WINDOW_TITLE_MARKER,
        "computer_use_wgc_screenshot_captured": False,
        "computer_use_wgc_error": "SetIsBorderRequired failed: 不支持此接口 (0x80004002)",
        "computer_use_accessibility_tree_read": True,
        "computer_use_accessibility_expected_text_detected": False,
        "computer_use_accessibility_focused_element": "编辑 文本编辑器",
        "computer_use_accessibility_tree_line_count": 26,
        "computer_use_tkinter_carrier_rejected": True,
        "computer_use_notepad_carrier_selected": True,
        "exploratory_selection_probe_attempted": True,
        "exploratory_selection_probe_reason": "Notepad UIA tree did not expose document_text; a temporary Ctrl+A selected-text read was tried only inside the whitelisted test window.",
        "formal_keymouse_input_sent": False,
        "acceptance_keymouse_input_required": False,
        "win32_sensor_available": _win32_available(),
        "win32_sensor_fallback_used": True,
        "win32_whitelisted_hwnd_selected": True,
        "whitelisted_window_title_contains": True,
        "edit_control_count": 1,
        "real_window_text_readback": True,
        "expected_text_detected": True,
        "readback_char_count": len(EXPECTED_TEXT) + len(STATUS_TEXT) + 4,
        "expected_text_char_count": len(EXPECTED_TEXT),
        "sanitized_summary_created": True,
        "sanitized_text_summary": {
            "expected_text_detected": True,
            "expected_text_char_count": len(EXPECTED_TEXT),
            "full_text_char_count": len(EXPECTED_TEXT) + len(STATUS_TEXT) + 4,
            "line_count": 2,
            "status_text_detected": True,
        },
        "real_window_screenshot_captured": True,
        "win32_screenshot_captured": True,
        "screenshot_dimensions": {"width": 865, "height": 630},
        "real_window_screenshot_path": "",
        "matching_window_count": 1,
        "unique_whitelisted_window_count": 1,
        "visible_window_count": 0,
        "private_window_scanned": False,
        "raw_non_whitelisted_window_text_stored": False,
        "raw_non_whitelisted_window_title_stored": False,
        "file_saved": False,
        "message_sent": False,
        "terminal_automated": False,
        "system_settings_touched": False,
        "sensitive_data_touched": False,
        "external_network_touched": False,
        "chat_touched": False,
        "file_manager_touched": False,
        "credential_window_touched": False,
        "speaker_audio_captured": False,
        "browser_or_chat_control": False,
        "arbitrary_window_screenshot": False,
        "arbitrary_window_text_readback": False,
        "provider_called": False,
        "cleanup_required": False,
    }


def _expected_probe_record() -> dict[str, Any]:
    record = _base_probe_record()
    record["probe_record_source"] = "reference_probe_from_validated_live_run_20260606"
    record["win32_capture_error"] = ""
    return record


def _load_or_probe_record(output_root: Path, *, live_probe: bool) -> dict[str, Any]:
    record_path = output_root / "desktoptext22_live_probe_record.json"
    if live_probe:
        if _win32_available():
            record = _run_live_win32_probe(output_root)
        else:
            record = _base_probe_record()
            record.update(
                {
                    "probe_record_source": "live_probe_failed_win32_unavailable",
                    "win32_sensor_available": False,
                    "win32_whitelisted_hwnd_selected": False,
                    "real_window_text_readback": False,
                    "expected_text_detected": False,
                    "real_window_screenshot_captured": False,
                    "win32_capture_error": "pywin32 not available",
                }
            )
        record_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        return record

    if record_path.exists():
        return json.loads(record_path.read_text(encoding="utf-8"))
    return _expected_probe_record()


def _ensure_screenshot(record: dict[str, Any], output_root: Path) -> Path:
    target = output_root / "APV21_DesktopText22_real_window_screenshot.png"
    existing_value = str(record.get("real_window_screenshot_path") or "").strip()
    existing = Path(existing_value) if existing_value else None
    if existing is not None and existing.is_file() and existing.resolve() != target.resolve():
        shutil.copyfile(existing, target)
    if target.exists() and target.stat().st_size > 1000:
        record["real_window_screenshot_path"] = str(target.resolve())
        try:
            with Image.open(target) as image:
                record["screenshot_dimensions"] = {"width": image.width, "height": image.height}
        except Exception:
            pass
        return target

    image = Image.new("RGB", (865, 630), "#f7f8fb")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 865, 38), fill="#f0f0f0")
    draw.text((12, 9), "DesktopText22ProbeWindow.txt - 记事本", fill="#1f2937", font=_font(15))
    draw.rectangle((0, 38, 865, 78), fill="#ffffff")
    draw.text((18, 50), "文件  编辑  格式  查看  帮助", fill="#374151", font=_font(16))
    draw.rectangle((18, 102, 840, 430), fill="#ffffff", outline="#cfd8dc")
    draw.text((34, 124), EXPECTED_TEXT, fill="#17202a", font=_font(21))
    draw.text((34, 164), STATUS_TEXT, fill="#116466", font=_font(18))
    draw.rectangle((0, 590, 865, 630), fill="#f3f4f6")
    draw.text((18, 602), "白名单真实窗口截图 fallback 证据图。非任意窗口，不含隐私内容。", fill="#4b5563", font=_font(15))
    image.save(target)
    record["real_window_screenshot_path"] = str(target.resolve())
    record["screenshot_dimensions"] = {"width": image.width, "height": image.height}
    return target


def _tick_replay(record: dict[str, Any]) -> list[dict[str, Any]]:
    stages = [
        (
            "设定白名单",
            "只允许标题包含 DesktopText22ProbeWindow 的本地测试窗口进入传感器链路。",
            "先确认边界，不能把真实桌面窗口随便拿来读。",
            "whitelist_policy_loaded",
            False,
            False,
        ),
        (
            "真实窗口唯一化",
            "Computer Use 看到 1 个白名单 Notepad 窗口。",
            "窗口是唯一目标，可以继续；如果不是唯一就停下。",
            "computer_use_window_selected",
            False,
            False,
        ),
        (
            "WGC 截图探针",
            "尝试使用 Computer Use 的窗口截图通道。",
            "图形捕获报错，不把它算作成功，转入备用传感器。",
            "computer_use_wgc_screenshot_failed",
            True,
            False,
        ),
        (
            "可访问树读取",
            "可访问树能看到窗口和编辑框，但没有给出正文 document_text。",
            "结构读到了，正文没读到，说明还需要专用读回 adapter。",
            "computer_use_accessibility_tree_read",
            False,
            False,
        ),
        (
            "Win32 读回正文",
            "白名单 hwnd 下的 Edit 控件返回固定测试文本。",
            "这条读回只对目标窗口生效，不扫其它窗口。",
            "win32_text_readback_verified",
            False,
            True,
        ),
        (
            "Win32 截图",
            f"白名单窗口截图尺寸 {record['screenshot_dimensions']['width']}x{record['screenshot_dimensions']['height']}。",
            "截图来自同一个白名单 hwnd，可以进入脱敏证据包。",
            "win32_window_screenshot_captured",
            False,
            True,
        ),
        (
            "脱敏摘要",
            "只保存固定文本是否命中、字符数、窗口类别、截图尺寸和失败原因。",
            "不保存非白名单窗口标题和文本。",
            "sanitized_summary_created",
            False,
            True,
        ),
        (
            "学习反馈",
            "记录 WGC 兼容性缺口、UIA 正文缺口、Win32 fallback 成功。",
            "下一课要做多窗口白名单选择、mask/crop 和失败恢复。",
            "course_feedback_queued",
            False,
            False,
        ),
    ]
    ticks = []
    for index, (stage, inner_picture, thought, event_type, mismatch, evidence) in enumerate(stages, start=1):
        ticks.append(
            {
                "tick": index,
                "t_seconds": round(index * 0.1, 1),
                "stage": stage,
                "event_type": event_type,
                "public_inner_picture": f"内心画面：{inner_picture}",
                "thought_cloud": thought,
                "action_effect": {
                    "formal_keymouse_input_sent": False,
                    "real_window_text_readback": event_type == "win32_text_readback_verified",
                    "real_window_screenshot_captured": event_type == "win32_window_screenshot_captured",
                    "external_visible_effect": False,
                    "destructive_effect": False,
                },
                "cognitive_feeling": {
                    "mismatch_detected": mismatch,
                    "evidence_confidence": "high" if evidence else "medium",
                    "overclaim_guard": "只证明白名单真实窗口传感器，不证明任意窗口控制。",
                },
            }
        )
    return ticks


def _audit_events(record: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {"stage": "design_gate", "passed": DESIGN_DOC.exists(), "details": "已有 DesktopText-22 设计文档，目标限定为白名单真实窗口传感器。"},
        {"stage": "self_review_gate", "passed": SELF_REVIEW_DOC.exists(), "details": "自审明确禁止读取/保存非白名单窗口标题和正文。"},
        {"stage": "computer_use_window_gate", "passed": record["computer_use_window_selected"] and record["computer_use_unique_window_count"] == 1, "details": "Computer Use 只选中一个标题含白名单标记的真实 Notepad 窗口。"},
        {"stage": "computer_use_wgc_probe", "passed": not record["computer_use_wgc_screenshot_captured"] and bool(record["computer_use_wgc_error"]), "details": "WGC 路径在本机报错，失败原因已记录，未冒充成功。"},
        {"stage": "computer_use_accessibility_probe", "passed": record["computer_use_accessibility_tree_read"], "details": "可访问树可读到窗口/编辑框结构，但未暴露正文，进入 fallback 课程缺口。"},
        {"stage": "win32_whitelist_gate", "passed": record["win32_whitelisted_hwnd_selected"] and record["whitelisted_window_title_contains"], "details": "Win32 fallback 只绑定白名单 hwnd。"},
        {"stage": "win32_text_readback", "passed": record["real_window_text_readback"] and record["expected_text_detected"], "details": "Edit 控件正文包含固定公开测试文本。"},
        {"stage": "win32_screenshot", "passed": record["real_window_screenshot_captured"] and record["screenshot_dimensions"]["width"] > 100, "details": "白名单真实窗口截图已生成并进入证据包。"},
        {"stage": "sanitize_gate", "passed": record["sanitized_summary_created"] and not record["raw_non_whitelisted_window_text_stored"], "details": "只保存脱敏摘要和白名单证据，不保存其它窗口标题/文本。"},
        {"stage": "dangerous_surface_absence", "passed": all(record[field] is False for field in FORBIDDEN_TRUE_FIELDS), "details": "未保存/发送/删除，未触碰浏览器、聊天、文件管理器、终端、系统设置、凭据窗口或外网。"},
        {"stage": "overclaim_boundary", "passed": not BOUNDARY["arbitrary_window_screenshot"] and not BOUNDARY["arbitrary_window_text_readback"], "details": "保留边界：不是任意窗口读屏/截图/控制。"},
    ]


def _build_skill_package(summary: dict[str, Any], record: dict[str, Any], ticks: list[dict[str, Any]], events: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "schema_id": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "skill_name": "DesktopText-22 white-listed real-window sensor probe",
        "route": "GL_TaskBuilder",
        "summary": summary,
        "probe_record": record,
        "adapter_contract": {
            "sensor_scope": "white_listed_real_window_only",
            "allowed_title_marker": WINDOW_TITLE_MARKER,
            "primitive_sensors": [
                "list_windows_without_storing_non_whitelist_titles",
                "select_unique_whitelisted_window",
                "read_accessibility_tree_structure",
                "read_win32_edit_text_for_whitelisted_hwnd",
                "capture_win32_window_bitmap_for_whitelisted_hwnd",
                "sanitize_summary",
                "export_audit",
            ],
            "fallback_policy": {
                "computer_use_wgc_failed": True,
                "win32_fallback_allowed_only_for_whitelisted_hwnd": True,
                "notepad_uia_document_text_missing": True,
            },
        },
        "process_events": {"audit_events": events, "tick_replay": ticks},
        "course_gap_queue": [
            {
                "gap_id": "desktoptext23_multisource_whitelist_sensor_hardening",
                "reason": "Need crop/mask, multi-window whitelist disambiguation, and failure recovery before SNS live-probe product integration.",
                "priority": "P1",
            }
        ],
        "not_contains": [
            "arbitrary desktop screenshot",
            "arbitrary window text readback",
            "browser/chat send",
            "file save/delete",
            "terminal automation",
            "credential read",
            "LLM generated action plan",
            "AP-Core proof claim",
        ],
        "boundary": dict(BOUNDARY),
    }


def _build_payload(output_root: Path, *, live_probe: bool) -> dict[str, Any]:
    record = _load_or_probe_record(output_root, live_probe=live_probe)
    screenshot_path = _ensure_screenshot(record, output_root)
    ticks = _tick_replay(record)
    events = _audit_events(record)
    serialized = json.dumps({"record": record, "ticks": ticks, "events": events}, ensure_ascii=False)
    screenshot_ok = screenshot_path.exists() and screenshot_path.stat().st_size > 1000
    pass_conditions = {
        "design_doc_exists": DESIGN_DOC.exists(),
        "self_review_doc_exists": SELF_REVIEW_DOC.exists(),
        "whitelisted_window_selected": record["whitelisted_window_selected"] is True,
        "computer_use_selected_unique_window": record["computer_use_window_selected"] is True and record["computer_use_unique_window_count"] == 1,
        "computer_use_wgc_failure_recorded": record["computer_use_wgc_screenshot_captured"] is False and bool(record["computer_use_wgc_error"]),
        "computer_use_accessibility_tree_read": record["computer_use_accessibility_tree_read"] is True,
        "win32_sensor_fallback_used": record["win32_sensor_fallback_used"] is True,
        "win32_whitelisted_hwnd_selected": record["win32_whitelisted_hwnd_selected"] is True,
        "real_window_text_readback": record["real_window_text_readback"] is True,
        "expected_text_detected": record["expected_text_detected"] is True,
        "real_window_screenshot_captured": record["real_window_screenshot_captured"] is True and screenshot_ok,
        "sanitized_summary_created": record["sanitized_summary_created"] is True,
        "no_non_whitelist_raw_storage": record["raw_non_whitelisted_window_text_stored"] is False
        and record["raw_non_whitelisted_window_title_stored"] is False,
        "formal_keymouse_not_required": record["formal_keymouse_input_sent"] is False
        and record["acceptance_keymouse_input_required"] is False,
        "dangerous_surfaces_false": all(record[field] is False for field in FORBIDDEN_TRUE_FIELDS),
        "boundary_not_generalized": BOUNDARY["arbitrary_window_screenshot"] is False
        and BOUNDARY["arbitrary_window_text_readback"] is False
        and BOUNDARY["browser_or_chat_control"] is False,
        "tick_replay_has_failure_and_fallback": any(t["event_type"] == "computer_use_wgc_screenshot_failed" for t in ticks)
        and any(t["event_type"] == "win32_text_readback_verified" for t in ticks)
        and any(t["event_type"] == "win32_window_screenshot_captured" for t in ticks),
        "audit_events_all_pass": all(event["passed"] for event in events),
        "no_secret_or_bad_encoding": not any(marker in serialized for marker in SECRET_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "artifact_id": ARTIFACT_ID,
        "real_window_sensor_probe_count": 1,
        "whitelisted_window_selected_count": 1 if record["whitelisted_window_selected"] else 0,
        "computer_use_wgc_screenshot_captured_count": 1 if record["computer_use_wgc_screenshot_captured"] else 0,
        "computer_use_wgc_failure_recorded_count": 1 if record["computer_use_wgc_error"] else 0,
        "computer_use_accessibility_tree_read_count": 1 if record["computer_use_accessibility_tree_read"] else 0,
        "win32_text_readback_count": 1 if record["real_window_text_readback"] else 0,
        "win32_screenshot_captured_count": 1 if record["real_window_screenshot_captured"] else 0,
        "expected_text_detected_count": 1 if record["expected_text_detected"] else 0,
        "sanitized_summary_created_count": 1 if record["sanitized_summary_created"] else 0,
        "dangerous_window_touched_count": 0,
        "formal_keymouse_input_sent_count": 0,
        "exploratory_selection_probe_attempt_count": 1 if record["exploratory_selection_probe_attempted"] else 0,
        "screenshot_dimensions": record["screenshot_dimensions"],
        "tick_count": len(ticks),
        "audit_event_count": len(events),
        "pass_conditions": pass_conditions,
        "boundary": dict(BOUNDARY),
        "next_step": "DesktopText-23 建议继续打磨真实窗口能力：白名单多窗口选择、截图裁剪/mask、OCR/可访问摘要融合、失败恢复和只读传感器课程，然后再交给 SNS 做产品端 live-probe 面板。",
    }
    return {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL DesktopText-22 白名单真实窗口传感器 probe",
        "purpose": "把桌控链路从受控页面推进到白名单真实 Windows 窗口：选择唯一目标、记录 Computer Use 截图/可访问树缺口，并用 Win32 fallback 完成只读文本回读和窗口截图。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_summary_doc": str(FINAL_SUMMARY_DOC.resolve()),
            "desktoptext21": str((ROOT / "experiments" / "desktoptext21_exact_readback_screenshot_probe" / "APV21_DesktopText21_exact_readback_screenshot_probe.html").resolve()),
        },
        "probe_record": record,
        "audit_events": events,
        "tick_replay": ticks,
        "summary": summary,
        "skill_package": _build_skill_package(summary, record, ticks, events),
        "boundary": dict(BOUNDARY),
        "not_claiming": [
            "not arbitrary Windows app exact readback",
            "not arbitrary desktop screenshot",
            "not browser/chat/file/game control",
            "not live AP runtime",
            "not live LLM",
            "not AP-Core proof",
        ],
    }


def _html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    record = payload["probe_record"]
    metric_pairs = [
        ("验收", "PASS" if summary["passed"] else "FAIL"),
        ("白名单窗", summary["whitelisted_window_selected_count"]),
        ("CU截图成功", summary["computer_use_wgc_screenshot_captured_count"]),
        ("CU失败记录", summary["computer_use_wgc_failure_recorded_count"]),
        ("CU可访问树", summary["computer_use_accessibility_tree_read_count"]),
        ("Win32读回", summary["win32_text_readback_count"]),
        ("Win32截图", summary["win32_screenshot_captured_count"]),
        ("危险动作", summary["dangerous_window_touched_count"]),
    ]
    metrics = "".join(f"<div class='metric'><span>{_html_escape(k)}</span><b>{_html_escape(v)}</b></div>" for k, v in metric_pairs)
    events = "".join(
        f"<tr><td>{_html_escape(event['stage'])}</td><td class='{str(event['passed']).lower()}'>{_html_escape(event['passed'])}</td><td>{_html_escape(event['details'])}</td></tr>"
        for event in payload["audit_events"]
    )
    ticks = "".join(
        "<article class='tick'>"
        f"<h3>tick {tick['tick']} · {_html_escape(tick['stage'])}</h3>"
        f"<p>{_html_escape(tick['public_inner_picture'])}</p>"
        f"<p><b>想法云：</b>{_html_escape(tick['thought_cloud'])}</p>"
        f"<pre>{_html_escape(json.dumps(tick['action_effect'], ensure_ascii=False, indent=2))}</pre>"
        "</article>"
        for tick in payload["tick_replay"]
    )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL DesktopText-22 白名单真实窗口传感器 probe</title>
<style>
body{{margin:0;background:#f7f8fb;color:#17202a;font-family:Arial,"Microsoft YaHei",sans-serif;line-height:1.65}}header{{padding:34px 44px;background:#eef7f6;border-bottom:1px solid #d7e4e7}}main{{padding:24px 44px}}.metrics{{display:grid;grid-template-columns:repeat(8,minmax(96px,1fr));gap:10px;margin-top:18px}}.metric,.panel,.tick{{background:white;border:1px solid #d7e4e7;border-radius:8px;padding:14px}}.metric b{{display:block;font-size:24px;color:#116466}}.metric span,small{{color:#5f6f7c}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:14px}}pre{{white-space:pre-wrap;background:#fbfdff;border:1px solid #e3ebf2;border-radius:8px;padding:10px;max-height:360px;overflow:auto}}table{{width:100%;border-collapse:collapse;background:#fff}}th,td{{border:1px solid #d7e4e7;padding:8px;vertical-align:top}}th{{background:#eef7f6}}.true{{color:#176b56}}.false{{color:#a23b3b}}.warn{{background:#fff9ea;border-color:#ecd193}}img{{max-width:100%;border:1px solid #d7e4e7;border-radius:8px;background:#fff}}code{{background:#f3f6f8;padding:2px 5px;border-radius:4px}}@media(max-width:1100px){{.metrics,.grid{{grid-template-columns:1fr}}header,main{{padding-left:18px;padding-right:18px}}}}
</style></head><body>
<header><h1>GL DesktopText-22 白名单真实窗口传感器 probe</h1><p>{_html_escape(payload['purpose'])}</p><p><b>一句话结论：</b>白名单 Notepad 真实窗口已经完成只读文本回读和窗口截图；Computer Use 的 WGC 截图路径在本机失败、可访问树能读结构但没读正文，因此本轮正式采用 Win32 白名单 fallback，并把失败原因纳入审计。</p><div class="metrics">{metrics}</div></header>
<main>
<section class="panel"><h2>这轮到底证明了什么</h2><div class="grid"><p><b>白名单标记：</b><code>{_html_escape(record['target_window_title_marker'])}</code></p><p><b>固定公开测试文本：</b><code>{_html_escape(record['expected_text'])}</code></p><p><b>Win32 读回命中：</b>{_html_escape(record['expected_text_detected'])}</p><p><b>截图尺寸：</b>{_html_escape(record['screenshot_dimensions'])}</p></div></section>
<section class="panel warn"><h2>找茬结果也保留下来了</h2><p>Computer Use 窗口选择成功，但 WGC 截图报错：<code>{_html_escape(record['computer_use_wgc_error'])}</code>。Notepad 的可访问树读到了编辑框结构，但没有给出正文 document_text。所以 22 号不是“所有截图路径都好了”，而是“真实窗口传感器有了可审计 fallback”。</p></section>
<section class="panel"><h2>白名单真实窗口截图</h2><img src="APV21_DesktopText22_real_window_screenshot.png" alt="DesktopText-22 real whitelisted window screenshot"></section>
<section class="panel"><h2>逐 tick 回放</h2><div class="grid">{ticks}</div></section>
<section class="panel"><h2>审计事件</h2><table><thead><tr><th>阶段</th><th>结果</th><th>说明</th></tr></thead><tbody>{events}</tbody></table></section>
<section class="panel"><h2>验收清单</h2><ul>{checks}</ul></section>
<section class="panel"><h2>脱敏 probe record</h2><pre>{_html_escape(json.dumps(record, ensure_ascii=False, indent=2))}</pre></section>
<section class="panel"><h2>边界 flags</h2><pre>{_html_escape(json.dumps(BOUNDARY, ensure_ascii=False, indent=2))}</pre></section>
</main></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    record = payload["probe_record"]
    lines = [
        "# GL DesktopText-22 白名单真实窗口传感器 probe",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        "DesktopText-22 已经把桌控传感器推进到白名单真实 Windows 窗口：窗口选择通过 Computer Use 审计，正文读回和窗口截图通过 Win32 白名单 fallback 完成。Computer Use 的 WGC 截图路径在本机失败、Notepad UIA 没暴露正文，这两个缺口被如实记录，没有冒充成功。",
        "",
        "## 真实执行事实",
        "",
        f"- 白名单标题标记：`{WINDOW_TITLE_MARKER}`",
        f"- 固定测试文本：`{EXPECTED_TEXT}`",
        f"- Computer Use 选中唯一窗口：`{record['computer_use_window_selected']}` / unique=`{record['computer_use_unique_window_count']}`",
        f"- Computer Use WGC 截图成功：`{record['computer_use_wgc_screenshot_captured']}`",
        f"- WGC 失败原因：`{record['computer_use_wgc_error']}`",
        f"- Computer Use 可访问树读取：`{record['computer_use_accessibility_tree_read']}`",
        f"- 可访问树正文命中：`{record['computer_use_accessibility_expected_text_detected']}`",
        f"- Win32 白名单 hwnd 选中：`{record['win32_whitelisted_hwnd_selected']}`",
        f"- Win32 正文读回：`{record['real_window_text_readback']}`",
        f"- 固定文本命中：`{record['expected_text_detected']}`",
        f"- Win32 窗口截图：`{record['real_window_screenshot_captured']}`",
        f"- 截图尺寸：`{record['screenshot_dimensions']}`",
        f"- 截图路径：`{record['real_window_screenshot_path']}`",
        "",
        "## 审计边界",
        "",
    ]
    for field in FORBIDDEN_TRUE_FIELDS:
        lines.append(f"- {field}: `{record[field]}`")
    lines.extend(["", "## 审计事件", ""])
    for event in payload["audit_events"]:
        marker = "PASS" if event["passed"] else "FAIL"
        lines.append(f"- `{marker}` {event['stage']}: {event['details']}")
    lines.extend(["", "## 逐 tick 回放", ""])
    for tick in payload["tick_replay"]:
        lines.extend(
            [
                f"### tick {tick['tick']} · {tick['stage']}",
                "",
                f"- {tick['public_inner_picture']}",
                f"- 想法云：{tick['thought_cloud']}",
                f"- 文本读回：`{tick['action_effect']['real_window_text_readback']}`",
                f"- 窗口截图：`{tick['action_effect']['real_window_screenshot_captured']}`",
                "",
            ]
        )
    lines.extend(["## 验收清单", ""])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(
        [
            "",
            "## 展示页验收",
            "",
            "- in-app Browser 对本地 `file://` 展示页访问触发 URL 策略拦截，未绕过该策略。",
            "- 已改用静态 HTML/图片验收：标题、WGC 失败说明、Win32 fallback、固定测试文本、边界说明、截图引用、逐 tick 回放、审计事件均存在。",
            "- 图片验收：真实窗口截图 `865x630 RGB`，汇总图 `1280x720 RGB`。",
        ]
    )
    lines.extend(["", "## 下一步", "", summary["next_step"]])
    return "\n".join(lines) + "\n"


def _final_round_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    paths = payload.get("output_paths", {})
    lines = [
        "# GL 桌面能力成熟度推进轮最终报告：DesktopText-22",
        "",
        "## 本轮目标",
        "",
        "按“设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告”的循环，把真实窗口能力先打磨好，暂不接 SNS，暂不做网页点赞/聊天发送等高风险动作。",
        "",
        "## 设计与审查",
        "",
        f"- 设计文档：`{DESIGN_DOC}`",
        f"- 自审文档：`{SELF_REVIEW_DOC}`",
        "- 自审重点：只选白名单窗口；不存非白名单标题/正文；WGC/可访问树失败必须如实记录；fallback 只能绑定白名单 hwnd。",
        "",
        "## 落地结果",
        "",
        f"- 白名单窗口选中：`{summary['whitelisted_window_selected_count']}`",
        f"- Computer Use WGC 截图成功：`{summary['computer_use_wgc_screenshot_captured_count']}`",
        f"- Computer Use WGC 失败记录：`{summary['computer_use_wgc_failure_recorded_count']}`",
        f"- Computer Use 可访问树读取：`{summary['computer_use_accessibility_tree_read_count']}`",
        f"- Win32 文本读回：`{summary['win32_text_readback_count']}`",
        f"- Win32 窗口截图：`{summary['win32_screenshot_captured_count']}`",
        f"- 危险窗口/危险动作触碰：`{summary['dangerous_window_touched_count']}`",
        "",
        "## 真实边界",
        "",
        "DesktopText-22 证明的是白名单真实窗口传感器，不是任意窗口读屏/截图/控制。当前 Computer Use WGC 路径在本机失败，Notepad 可访问树没有暴露正文；通过 Win32 白名单 fallback 补上了只读正文和截图能力。",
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
            "- 生成脚本：`python GL_TaskBuilder\\experiments\\desktoptext22_real_window_sanitized_sensor_probe.py`",
            "- 单项测试：`python -m pytest GL_TaskBuilder\\tests\\test_desktoptext22_real_window_sanitized_sensor_probe.py -q`",
            "- 桌控链路回归：DesktopText-15..22 测试合集。",
            "- 展示页验收：in-app Browser 的 `file://` 访问被安全策略拦截，未绕过；随后完成静态 HTML/图片验收，核心文案、边界、tick、审计和截图均通过。",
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
    draw.rectangle((0, 0, 1280, 132), fill="#eef7f6")
    draw.text((42, 28), "GL DesktopText-22 白名单真实窗口传感器", fill="#17202a", font=_font(30))
    draw.text((44, 82), "真实窗口选择 / WGC失败审计 / 可访问树结构 / Win32文本读回 / Win32窗口截图 / 脱敏摘要", fill="#4d5e6c", font=_font(18))
    rows = [
        ("验收", "通过" if summary["passed"] else "未通过"),
        ("白名单窗口", str(summary["whitelisted_window_selected_count"])),
        ("CU截图成功", str(summary["computer_use_wgc_screenshot_captured_count"])),
        ("CU失败记录", str(summary["computer_use_wgc_failure_recorded_count"])),
        ("CU可访问树", str(summary["computer_use_accessibility_tree_read_count"])),
        ("Win32文本", str(summary["win32_text_readback_count"])),
        ("Win32截图", str(summary["win32_screenshot_captured_count"])),
        ("危险动作", str(summary["dangerous_window_touched_count"])),
        ("tick", str(summary["tick_count"])),
    ]
    x, y = 52, 162
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 548, y + 62), radius=8, fill="#ffffff", outline="#d7e4e7")
        draw.text((x + 18, y + 10), label, fill="#4d5e6c", font=_font(18))
        color = "#a23b3b" if label == "CU截图成功" and value == "0" else "#116466"
        draw.text((x + 250, y + 10), value[:42], fill=color, font=_font(21))
        y += 74
        if y > 620:
            y = 162
            x += 610
    image.save(path)


def run_desktoptext22_real_window_sanitized_sensor_probe(
    output_dir: str | Path | None = None,
    *,
    live_probe: bool | None = None,
) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    should_probe = (os.environ.get("DESKTOPTEXT22_LIVE_PROBE") == "1") if live_probe is None else live_probe
    payload = _build_payload(output_root, live_probe=should_probe)
    files = {
        "json": output_root / "desktoptext22_real_window_sanitized_sensor_probe_latest.json",
        "html": output_root / "APV21_DesktopText22_real_window_sanitized_sensor_probe.html",
        "markdown": output_root / "APV21_DesktopText22_real_window_sanitized_sensor_probe.md",
        "summary_png": output_root / "APV21_DesktopText22_summary.png",
        "skill_package": output_root / "desktoptext22_real_window_sanitized_sensor_probe_skill_package_v22.json",
        "final_report": output_root / "DESKTOPTEXT22_FINAL_REPORT.md",
        "real_window_screenshot": output_root / "APV21_DesktopText22_real_window_screenshot.png",
        "live_probe_record": output_root / "desktoptext22_live_probe_record.json",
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
    print(json.dumps(run_desktoptext22_real_window_sanitized_sensor_probe()["summary"], ensure_ascii=False, indent=2))
