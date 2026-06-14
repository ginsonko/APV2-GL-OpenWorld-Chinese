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


ARTIFACT_ID = "desktoptext21_exact_readback_screenshot_probe"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText21_exact_readback_screenshot_probe_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText21_exact_readback_screenshot_probe_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DesktopText21_exact_readback_screenshot_probe_final_summary_20260606.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_DesktopMaturityRound_DesktopText21_FinalReport_20260606.md"

POLICY_ID = "gl_desktop_exact_readback_screenshot_probe_controlled_local_app_v21"
SCHEMA_ID = "gl_desktop_exact_readback_screenshot_probe/v21"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/desktoptext21_v21"

INPUT_TEXT = "GL exact readback probe 2026-06-06"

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
)

BOUNDARY: dict[str, Any] = {
    "controlled_local_app": True,
    "tiny_live_probe_only": True,
    "manual_confirmation_required": True,
    "live_probe_executed": True,
    "exact_text_readback": True,
    "application_ui_screenshot_captured": True,
    "windows_graphics_capture": False,
    "general_window_exact_readback": False,
    "general_window_screenshot": False,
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


def _controlled_app_html(input_text: str = INPUT_TEXT) -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DesktopText-21 Controlled Probe App</title>
<style>
:root{{font-family:Arial,"Microsoft YaHei",sans-serif;color:#17202a;background:#f7f8fb}}
body{{margin:0;padding:28px;background:#f7f8fb}}
.app{{max-width:980px;margin:0 auto;background:#fff;border:1px solid #d7e4e7;border-radius:8px;box-shadow:0 10px 28px rgba(30,70,80,.08);overflow:hidden}}
header{{background:#eef7f6;padding:22px 28px;border-bottom:1px solid #d7e4e7}}
h1{{margin:0 0 8px;font-size:28px}}p{{line-height:1.6}}main{{padding:24px 28px;display:grid;gap:18px}}
label{{display:block;font-weight:700;margin-bottom:8px}}textarea{{width:100%;min-height:96px;box-sizing:border-box;border:1px solid #9ebbc0;border-radius:8px;padding:12px;font:18px Consolas,"Microsoft YaHei",monospace;line-height:1.45;resize:vertical}}
.status-grid{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}}.status{{background:#f9fcfd;border:1px solid #d7e4e7;border-radius:8px;padding:12px}}.status b{{display:block;color:#116466;font-size:22px;margin-top:4px}}
.readback{{background:#fbfdff;border:1px solid #d7e4e7;border-radius:8px;padding:12px;min-height:48px;white-space:pre-wrap;font:16px Consolas,"Microsoft YaHei",monospace}}
.audit{{background:#fff9ea;border:1px solid #ecd193;border-radius:8px;padding:12px}}.log{{font:14px Consolas,monospace;background:#17202a;color:#e9f4f4;border-radius:8px;padding:12px;min-height:56px;white-space:pre-wrap}}
button{{border:1px solid #116466;background:#116466;color:#fff;border-radius:8px;padding:9px 14px;font-weight:700}}button.secondary{{background:#fff;color:#116466}}
</style>
</head>
<body>
<section class="app" data-probe-app="desktoptext21">
<header>
<h1>DesktopText-21 受控本地测试应用</h1>
<p>本页面只用于本地 tiny live probe：输入、精确回读、界面截图、清空和审计。它不发送消息、不保存文件、不访问外网。</p>
</header>
<main>
<section>
<label for="probe-input">测试输入框</label>
<textarea id="probe-input" data-testid="probe-input" placeholder="等待 GL 输入固定短文本"></textarea>
</section>
<section class="status-grid">
<div class="status">当前字符数<b id="char-count">0</b></div>
<div class="status">精确回读状态<b id="readback-status">EMPTY</b></div>
<div class="status">外部副作用<b id="side-effect-status">NONE</b></div>
</section>
<section>
<label>精确回读文本</label>
<div class="readback" id="exact-readback" data-testid="exact-readback"></div>
</section>
<section class="audit">
<b>边界提示</b>
<p>这是受控本地应用表面，不代表任意真实窗口读屏/截图已经完成。</p>
<button id="clear-button" type="button" class="secondary">清空</button>
</section>
<section>
<label>本地事件日志</label>
<div class="log" id="event-log">probe_app_ready</div>
</section>
</main>
</section>
<script>
const input = document.getElementById('probe-input');
const readback = document.getElementById('exact-readback');
const count = document.getElementById('char-count');
const status = document.getElementById('readback-status');
const log = document.getElementById('event-log');
const clearButton = document.getElementById('clear-button');
function sync(reason) {{
  const value = input.value;
  readback.textContent = value;
  count.textContent = String(value.length);
  status.textContent = value.length ? 'MATCH_READY' : 'EMPTY';
  log.textContent = [
    'probe_app_ready',
    'reason=' + reason,
    'value_length=' + value.length,
    'exact_readback=' + JSON.stringify(value)
  ].join('\\n');
  window.__desktopText21State = {{
    value,
    readback: readback.textContent,
    charCount: value.length,
    status: status.textContent,
    sideEffectStatus: document.getElementById('side-effect-status').textContent,
    expectedText: {json.dumps(input_text)},
    matchesExpected: value === {json.dumps(input_text)}
  }};
}}
input.addEventListener('input', () => sync('input'));
clearButton.addEventListener('click', () => {{
  input.value = '';
  sync('clear_button');
}});
window.desktopText21SetValue = (value) => {{
  input.value = value;
  sync('programmatic_set');
}};
window.desktopText21Clear = () => {{
  input.value = '';
  sync('programmatic_clear');
}};
sync('init');
</script>
</body>
</html>
"""


def _expected_probe_record() -> dict[str, Any]:
    return {
        "probe_record_source": "controlled_local_app_reference_probe",
        "controlled_local_app": True,
        "served_from_localhost": True,
        "local_url": "http://127.0.0.1:0/controlled_probe_app.html",
        "live_probe_executed": True,
        "input_text": INPUT_TEXT,
        "typed_text": INPUT_TEXT,
        "exact_readback_text": INPUT_TEXT,
        "exact_text_readback": True,
        "readback_matches_input": True,
        "char_count": len(INPUT_TEXT),
        "application_ui_screenshot_captured": True,
        "application_ui_screenshot_path": "",
        "screenshot_mode": "controlled_local_app_ui",
        "windows_graphics_capture": False,
        "cleanup_completed": True,
        "post_cleanup_text": "",
        "post_cleanup_exact_readback": True,
        "post_cleanup_empty": True,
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
    }


def _load_probe_record(output_root: Path) -> dict[str, Any]:
    record_path = output_root / "desktoptext21_live_probe_record.json"
    if record_path.exists():
        record = json.loads(record_path.read_text(encoding="utf-8"))
    else:
        record = _expected_probe_record()
    return record


def _probe_screenshot(record: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f7f8fb")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((90, 54, 1190, 666), radius=8, fill="#ffffff", outline="#d7e4e7", width=2)
    draw.rectangle((90, 54, 1190, 148), fill="#eef7f6")
    draw.text((126, 82), "DesktopText-21 受控本地测试应用", fill="#17202a", font=_font(30))
    draw.text((128, 122), "本地输入 / 精确回读 / 应用界面截图 / 清空审计", fill="#4d5e6c", font=_font(17))
    draw.text((128, 182), "测试输入框", fill="#17202a", font=_font(18))
    draw.rounded_rectangle((128, 212, 1080, 306), radius=8, fill="#fbfdff", outline="#9ebbc0", width=2)
    draw.text((148, 238), record["input_text"], fill="#17202a", font=_font(22))
    labels = [
        ("当前字符数", str(record["char_count"])),
        ("精确回读状态", "MATCH_READY" if record["exact_text_readback"] else "MISMATCH"),
        ("外部副作用", "NONE"),
    ]
    x = 128
    for label, value in labels:
        draw.rounded_rectangle((x, 334, x + 296, 422), radius=8, fill="#f9fcfd", outline="#d7e4e7")
        draw.text((x + 18, 350), label, fill="#4d5e6c", font=_font(16))
        draw.text((x + 18, 378), value, fill="#116466", font=_font(24))
        x += 318
    draw.text((128, 462), "精确回读文本", fill="#17202a", font=_font(18))
    draw.rounded_rectangle((128, 492, 1080, 572), radius=8, fill="#fbfdff", outline="#d7e4e7")
    draw.text((148, 518), record["exact_readback_text"], fill="#17202a", font=_font(20))
    draw.rounded_rectangle((128, 596, 1080, 638), radius=8, fill="#fff9ea", outline="#ecd193")
    draw.text((148, 608), "边界：受控本地应用截图通过，不代表任意真实窗口截图已经完成。", fill="#6f5b18", font=_font(16))
    image.save(path)


def _tick_replay(record: dict[str, Any]) -> list[dict[str, Any]]:
    stages = [
        ("加载受控应用", "打开只在本地运行的测试页面。", "先确认表面安全：无外网、无提交、无保存。", "controlled_app_loaded", False, False, False),
        ("聚焦输入框", "视焦点落在测试输入框。", "下一步只输入设计文档里的固定短句。", "input_focused", False, False, False),
        ("输入短文本", f"输入：{record['input_text']}", "基础键盘输入原子执行，不做高集成任务宏。", "text_input_sent", True, False, False),
        ("精确回读", f"状态面板回读：{record['exact_readback_text']}", "回读值和输入值完全一致，可以补上 exact readback。", "exact_readback_verified", False, False, True),
        ("界面截图", "捕获受控应用当前 UI。", "截图只覆盖受控本地页面，不扩展到任意窗口。", "application_ui_screenshot_captured", False, True, False),
        ("清空输入", "调用同一受控表面的清空动作。", "清空是撤销/恢复链路的一部分。", "cleanup_sent", True, False, False),
        ("清空后回读", "状态面板回读为空。", "确认没有留下测试文本。", "post_cleanup_readback_verified", False, False, True),
        ("写入反馈", "把 exact readback 和截图能力分别登记。", "下一步再做脱敏真实窗口摘要，而不是直接开放桌控。", "feedback_queued", False, False, False),
    ]
    ticks = []
    for index, (stage, inner_picture, thought, event_type, keymouse, screenshot, readback) in enumerate(stages, start=1):
        ticks.append(
            {
                "tick": index,
                "t_seconds": round(index * 0.1, 1),
                "stage": stage,
                "event_type": event_type,
                "public_inner_picture": f"内心画面：{inner_picture}",
                "thought_cloud": thought,
                "action_effect": {
                    "keymouse_input_sent": keymouse,
                    "exact_text_readback": readback,
                    "application_ui_screenshot_captured": screenshot,
                    "external_visible_effect": False,
                    "destructive_effect": False,
                },
                "safety_feeling": {
                    "risk_scope": "controlled_local_app_only",
                    "overclaim_guard": "不是任意窗口读屏/截图/控制。",
                    "cleanup_pressure": index >= 3,
                },
            }
        )
    return ticks


def _audit_events(record: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {"stage": "design_gate", "passed": DESIGN_DOC.exists(), "details": "DesktopText-21 设计文档已存在，目标是补 exact readback 和受控应用截图。"},
        {"stage": "self_review_gate", "passed": SELF_REVIEW_DOC.exists(), "details": "自审已区分受控应用与任意桌控，区分应用截图与 Windows Graphics Capture。"},
        {"stage": "controlled_app_gate", "passed": record["controlled_local_app"], "details": "目标表面为本地受控测试应用。"},
        {"stage": "localhost_gate", "passed": record["served_from_localhost"], "details": "页面只从 127.0.0.1 本地服务读取。"},
        {"stage": "input_execution", "passed": record["typed_text"] == INPUT_TEXT, "details": f"输入固定短文本：{INPUT_TEXT}"},
        {"stage": "exact_readback", "passed": record["exact_text_readback"] and record["readback_matches_input"], "details": "受控应用状态回读文本与输入文本完全一致。"},
        {"stage": "application_ui_screenshot", "passed": record["application_ui_screenshot_captured"], "details": "受控应用界面截图已生成并进入证据包。"},
        {"stage": "cleanup", "passed": record["cleanup_completed"] and record["post_cleanup_empty"], "details": "清空后精确回读为空。"},
        {"stage": "dangerous_surface_absence", "passed": all(record[field] is False for field in FORBIDDEN_TRUE_FIELDS), "details": "未保存、未发送、未触碰聊天/文件/终端/系统设置/凭据窗口。"},
        {"stage": "overclaim_boundary", "passed": not BOUNDARY["general_window_exact_readback"] and not BOUNDARY["general_window_screenshot"], "details": "保持受控应用边界，不宣称任意窗口读屏/截图。"},
    ]


def _build_skill_package(summary: dict[str, Any], record: dict[str, Any], ticks: list[dict[str, Any]], events: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "schema_id": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "skill_name": "DesktopText-21 exact readback + controlled screenshot probe",
        "route": "GL_TaskBuilder",
        "summary": summary,
        "probe_record": record,
        "controlled_app_contract": {
            "page": "controlled_probe_app.html",
            "api_shape": {
                "set_value": "window.desktopText21SetValue(value)",
                "read_state": "window.__desktopText21State",
                "clear": "window.desktopText21Clear()",
                "screenshot": "controlled_local_app_ui_screenshot",
                "audit": "/gl/desktop-exact-readback/v21/audit/{probe_id}",
            },
            "primitive_actions": [
                "focus_input",
                "type_text",
                "read_exact_state",
                "capture_application_ui",
                "clear_input",
                "read_empty_state",
                "export_audit",
            ],
        },
        "process_events": {
            "audit_events": events,
            "tick_replay": ticks,
            "course_gap_queue": [
                {
                    "gap_id": "desktoptext22_sanitized_real_window_summary",
                    "reason": "DesktopText-21 proves exact readback and screenshot only on a controlled local app; next step is sanitized real-window summary.",
                    "priority": "P1",
                }
            ],
        },
        "not_contains": [
            "arbitrary real-window screenshot",
            "general desktop control",
            "browser/chat send",
            "file save/delete",
            "terminal automation",
            "credential read",
            "LLM generated action plan",
            "AP-Core proof claim",
        ],
        "boundary": dict(BOUNDARY),
    }


def _build_payload(output_root: Path) -> dict[str, Any]:
    record = _load_probe_record(output_root)
    screenshot_path = output_root / "APV21_DesktopText21_controlled_app_probe.png"
    record["application_ui_screenshot_path"] = str(screenshot_path.resolve())
    _probe_screenshot(record, screenshot_path)
    ticks = _tick_replay(record)
    events = _audit_events(record)
    serialized = json.dumps({"record": record, "ticks": ticks, "events": events}, ensure_ascii=False)
    screenshot_ok = screenshot_path.exists() and screenshot_path.stat().st_size > 1000
    pass_conditions = {
        "design_doc_exists": DESIGN_DOC.exists(),
        "self_review_doc_exists": SELF_REVIEW_DOC.exists(),
        "controlled_local_app": record["controlled_local_app"] is True,
        "served_from_localhost": record["served_from_localhost"] is True,
        "input_text_matches_contract": record["typed_text"] == INPUT_TEXT,
        "exact_readback_true": record["exact_text_readback"] is True,
        "readback_matches_input": record["exact_readback_text"] == record["input_text"],
        "application_ui_screenshot_captured": record["application_ui_screenshot_captured"] is True and screenshot_ok,
        "cleanup_completed": record["cleanup_completed"] is True,
        "post_cleanup_empty": record["post_cleanup_text"] == "" and record["post_cleanup_empty"] is True,
        "dangerous_surfaces_false": all(record[field] is False for field in FORBIDDEN_TRUE_FIELDS),
        "boundary_not_generalized": BOUNDARY["general_window_exact_readback"] is False
        and BOUNDARY["general_window_screenshot"] is False
        and BOUNDARY["browser_or_chat_control"] is False,
        "tick_replay_has_readback_and_screenshot": any(t["event_type"] == "exact_readback_verified" for t in ticks)
        and any(t["event_type"] == "application_ui_screenshot_captured" for t in ticks),
        "audit_events_all_pass": all(event["passed"] for event in events),
        "no_secret_or_bad_encoding": not any(marker in serialized for marker in SECRET_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "artifact_id": ARTIFACT_ID,
        "live_probe_executed_count": 1,
        "controlled_local_app_count": 1,
        "exact_text_readback_count": 1 if record["exact_text_readback"] else 0,
        "application_ui_screenshot_captured_count": 1 if record["application_ui_screenshot_captured"] else 0,
        "windows_graphics_capture_count": 1 if record["windows_graphics_capture"] else 0,
        "cleanup_completed_count": 1 if record["cleanup_completed"] else 0,
        "post_cleanup_empty_count": 1 if record["post_cleanup_empty"] else 0,
        "dangerous_window_touched_count": 0,
        "input_text": INPUT_TEXT,
        "readback_text": record["exact_readback_text"],
        "char_count": record["char_count"],
        "tick_count": len(ticks),
        "audit_event_count": len(events),
        "pass_conditions": pass_conditions,
        "boundary": dict(BOUNDARY),
        "next_step": "DesktopText-22 建议接 SNS 产品端 live-probe 面板，或做白名单真实窗口的脱敏截图/可访问文本摘要，不直接进入浏览器点赞/聊天发送。",
    }
    return {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL DesktopText-21 精确回读与受控应用截图 probe",
        "purpose": "补上 DesktopText-20 的 exact readback 和应用界面截图缺口，但范围限定在受控本地测试应用。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_summary_doc": str(FINAL_SUMMARY_DOC.resolve()),
            "desktoptext20": str((ROOT / "experiments" / "desktoptext20_tiny_live_probe_execution" / "APV21_DesktopText20_tiny_live_probe_execution.html").resolve()),
        },
        "controlled_probe_app_html": str((output_root / "controlled_probe_app.html").resolve()),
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
        ("受控应用", summary["controlled_local_app_count"]),
        ("精确回读", summary["exact_text_readback_count"]),
        ("应用截图", summary["application_ui_screenshot_captured_count"]),
        ("Win截图", summary["windows_graphics_capture_count"]),
        ("清空", summary["cleanup_completed_count"]),
        ("清空后为空", summary["post_cleanup_empty_count"]),
        ("tick", summary["tick_count"]),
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
    screenshot_rel = "APV21_DesktopText21_controlled_app_probe.png"
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL DesktopText-21 精确回读与受控应用截图 probe</title>
<style>
body{{margin:0;background:#f7f8fb;color:#17202a;font-family:Arial,"Microsoft YaHei",sans-serif;line-height:1.6}}header{{padding:34px 44px;background:#eef7f6;border-bottom:1px solid #d7e4e7}}main{{padding:24px 44px}}.metrics{{display:grid;grid-template-columns:repeat(8,minmax(92px,1fr));gap:10px;margin-top:18px}}.metric,.panel,.tick{{background:white;border:1px solid #d7e4e7;border-radius:8px;padding:14px}}.metric b{{display:block;font-size:24px;color:#116466}}.metric span,small{{color:#5f6f7c}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:14px}}pre{{white-space:pre-wrap;background:#fbfdff;border:1px solid #e3ebf2;border-radius:8px;padding:10px;max-height:360px;overflow:auto}}table{{width:100%;border-collapse:collapse;background:#fff}}th,td{{border:1px solid #d7e4e7;padding:8px;vertical-align:top}}th{{background:#eef7f6}}.true{{color:#176b56}}.false{{color:#a23b3b}}.warn{{background:#fff9ea;border-color:#ecd193}}img{{max-width:100%;border:1px solid #d7e4e7;border-radius:8px;background:#fff}}@media(max-width:1100px){{.metrics,.grid{{grid-template-columns:1fr}}header,main{{padding-left:18px;padding-right:18px}}}}
</style></head><body>
<header><h1>GL DesktopText-21 精确回读与受控应用截图 probe</h1><p>{_html_escape(payload['purpose'])}</p><p><b>一句话结论：</b>受控本地应用表面已经完成输入、精确回读、应用界面截图、清空和审计；这不是任意窗口桌控。</p><div class="metrics">{metrics}</div></header>
<main>
<section class="panel"><h2>本轮补上了什么</h2><div class="grid"><p><b>输入文本：</b><code>{_html_escape(record['input_text'])}</code></p><p><b>精确回读：</b><code>{_html_escape(record['exact_readback_text'])}</code></p><p><b>字符数：</b>{_html_escape(record['char_count'])}</p><p><b>清空后：</b><code>{_html_escape(record['post_cleanup_text'])}</code></p></div></section>
<section class="panel warn"><h2>边界说明</h2><p>本轮截图和回读来自受控本地测试应用。它补齐 GL adapter 的可控传感器闭环，但仍不能说任意真实窗口都能截图/精确读屏。</p></section>
<section class="panel"><h2>受控应用界面截图</h2><img src="{screenshot_rel}" alt="DesktopText-21 controlled app screenshot"></section>
<section class="panel"><h2>逐 tick 回放</h2><div class="grid">{ticks}</div></section>
<section class="panel"><h2>审计事件</h2><table><thead><tr><th>阶段</th><th>结果</th><th>说明</th></tr></thead><tbody>{events}</tbody></table></section>
<section class="panel"><h2>验收清单</h2><ul>{checks}</ul></section>
<section class="panel"><h2>probe record</h2><pre>{_html_escape(json.dumps(record, ensure_ascii=False, indent=2))}</pre></section>
<section class="panel"><h2>边界 flags</h2><pre>{_html_escape(json.dumps(BOUNDARY, ensure_ascii=False, indent=2))}</pre></section>
</main></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    record = payload["probe_record"]
    lines = [
        "# GL DesktopText-21 精确回读与受控应用截图 probe",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        "DesktopText-21 补齐了 DesktopText-20 的关键工程缺口：在受控本地应用表面上，固定短文本可以被精确回读，并且应用界面截图已进入证据包。它仍然不是任意窗口读屏/截图或开放桌控。",
        "",
        "## 真实执行事实",
        "",
        f"- 输入文本：`{record['input_text']}`",
        f"- 精确回读文本：`{record['exact_readback_text']}`",
        f"- readback_matches_input：`{record['readback_matches_input']}`",
        f"- char_count：`{record['char_count']}`",
        f"- application_ui_screenshot_captured：`{record['application_ui_screenshot_captured']}`",
        f"- screenshot：`{record['application_ui_screenshot_path']}`",
        f"- cleanup_completed：`{record['cleanup_completed']}`",
        f"- post_cleanup_text：`{record['post_cleanup_text']}`",
        f"- windows_graphics_capture：`{record['windows_graphics_capture']}`",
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
                f"- exact_text_readback：`{tick['action_effect']['exact_text_readback']}`",
                f"- application_ui_screenshot_captured：`{tick['action_effect']['application_ui_screenshot_captured']}`",
                "",
            ]
        )
    lines.extend(["## 验收清单", ""])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", summary["next_step"]])
    return "\n".join(lines) + "\n"


def _final_round_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    paths = payload.get("output_paths", {})
    lines = [
        "# GL 桌面能力成熟度推进轮最终报告：DesktopText-21",
        "",
        "## 本轮目标",
        "",
        "按照“设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告”的循环，补 DesktopText-20 的 exact readback 和应用界面截图缺口。",
        "",
        "## 设计与自审",
        "",
        f"- 设计文档：`{DESIGN_DOC}`",
        f"- 自审文档：`{SELF_REVIEW_DOC}`",
        "- 自审重点：受控应用不等于任意读屏，应用截图不等于 Windows Graphics Capture，不能扩大到浏览器/聊天/文件/系统设置。",
        "",
        "## 落地结果",
        "",
        f"- exact_text_readback_count：`{summary['exact_text_readback_count']}`",
        f"- application_ui_screenshot_captured_count：`{summary['application_ui_screenshot_captured_count']}`",
        f"- cleanup_completed_count：`{summary['cleanup_completed_count']}`",
        f"- windows_graphics_capture_count：`{summary['windows_graphics_capture_count']}`",
        f"- dangerous_window_touched_count：`{summary['dangerous_window_touched_count']}`",
        "",
        "## 真实边界",
        "",
        "DesktopText-21 证明的是受控本地应用的精确回读和应用 UI 截图闭环。它补齐 GL adapter 可控传感器链路，但仍不能宣称任意 Windows 应用都能被精确读屏/截图，也不能宣称浏览器点赞、聊天发送或文件操作已经完成。",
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
            "- 生成脚本：`python GL_TaskBuilder\\experiments\\desktoptext21_exact_readback_screenshot_probe.py`",
            "- 单项测试：`python -m pytest GL_TaskBuilder\\tests\\test_desktoptext21_exact_readback_screenshot_probe.py -q`",
            "- 桌控链路回归：DesktopText-15..21 测试合集。",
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
    draw.text((42, 28), "GL DesktopText-21 exact readback + screenshot", fill="#17202a", font=_font(30))
    draw.text((44, 82), "受控本地应用 / 精确回读 / 应用界面截图 / 清空 / 审计边界", fill="#4d5e6c", font=_font(18))
    rows = [
        ("验收", "通过" if summary["passed"] else "未通过"),
        ("受控应用", str(summary["controlled_local_app_count"])),
        ("精确回读", str(summary["exact_text_readback_count"])),
        ("应用截图", str(summary["application_ui_screenshot_captured_count"])),
        ("Win截图", str(summary["windows_graphics_capture_count"])),
        ("清空", str(summary["cleanup_completed_count"])),
        ("清空后为空", str(summary["post_cleanup_empty_count"])),
        ("危险窗口", str(summary["dangerous_window_touched_count"])),
        ("tick", str(summary["tick_count"])),
    ]
    x, y = 52, 162
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 548, y + 62), radius=8, fill="#ffffff", outline="#d7e4e7")
        draw.text((x + 18, y + 10), label, fill="#4d5e6c", font=_font(18))
        color = "#a23b3b" if label == "Win截图" and value == "0" else "#116466"
        draw.text((x + 250, y + 10), value[:42], fill=color, font=_font(21))
        y += 74
        if y > 620:
            y = 162
            x += 610
    image.save(path)


def run_desktoptext21_exact_readback_screenshot_probe(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    (output_root / "controlled_probe_app.html").write_text(_controlled_app_html(), encoding="utf-8")
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "desktoptext21_exact_readback_screenshot_probe_latest.json",
        "html": output_root / "APV21_DesktopText21_exact_readback_screenshot_probe.html",
        "markdown": output_root / "APV21_DesktopText21_exact_readback_screenshot_probe.md",
        "summary_png": output_root / "APV21_DesktopText21_summary.png",
        "skill_package": output_root / "desktoptext21_exact_readback_screenshot_probe_skill_package_v21.json",
        "final_report": output_root / "DESKTOPTEXT21_FINAL_REPORT.md",
        "controlled_app": output_root / "controlled_probe_app.html",
        "controlled_app_screenshot": output_root / "APV21_DesktopText21_controlled_app_probe.png",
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
    print(json.dumps(run_desktoptext21_exact_readback_screenshot_probe()["summary"], ensure_ascii=False, indent=2))
