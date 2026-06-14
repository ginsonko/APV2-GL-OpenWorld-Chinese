from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.canvasskill0_basic_action_contract import _font, _html_escape, _round4
from experiments.canvasskill12_controlled_user_geometry_input import (
    PACKAGE_POLICY as CANVASSKILL12_PACKAGE_POLICY,
    run_canvasskill12_controlled_user_geometry_input,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "canvasskill13_product_selftest_shell"
CANVASSKILL12_ARTIFACT_ID = "canvasskill12_controlled_user_geometry_input"
CANVASSKILL12_LATEST = ROOT / "experiments" / CANVASSKILL12_ARTIFACT_ID / "canvasskill12_controlled_user_geometry_input_latest.json"

DESIGN_DOC = ROOT / "docs" / "ColdSave_CanvasSkill13_product_selftest_shell_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_CanvasSkill13_product_selftest_shell_self_review_20260606.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_CanvasSkill13_product_selftest_shell_final_summary_20260606.md"

CONTRACT_SCHEMA_ID = "gl_to_sns_canvas_selftest_contract/v13"
CONTRACT_POLICY = "gl_canvas_selftest_product_shell_contract_only_v13"
SECRET_PREFIX_MARKER = "s" + "k-"
FORBIDDEN_POSITIVE_MARKERS = (
    '"live_llm": true',
    '"llm_enabled": true',
    '"provider_called": true',
    '"live_ap_runtime": true',
    '"open_geometry_solving": true',
    '"free_natural_language_parsing": true',
    '"live_desktop_control": true',
    '"live_image_generation": true',
    '"live_service": true',
)

AUDIT_FLAGS = {
    "contract_only": True,
    "live_service": False,
    "llm_enabled": False,
    "provider_called": False,
    "live_ap_runtime": False,
    "live_desktop_control": False,
    "live_image_generation": False,
    "open_geometry_solving": False,
    "free_natural_language_parsing": False,
    "ap_core_proof": False,
}

FAMILY_CN = {
    "perpendicular_right_angle": "垂线直角题",
    "midpoint_median": "中点中线题",
    "parallel_angle": "平行截线角题",
    "extension_exterior": "延长线外角题",
}


def _load_canvasskill12_payload() -> dict[str, Any]:
    if CANVASSKILL12_LATEST.exists():
        return json.loads(CANVASSKILL12_LATEST.read_text(encoding="utf-8"))
    return run_canvasskill12_controlled_user_geometry_input()


def _file_uri(path: str | Path) -> str:
    return Path(path).resolve().as_uri()


def _safe_rel(path: str | Path, root: Path) -> str:
    try:
        return Path(path).resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(Path(path).resolve())


def _family_schema(catalog: list[dict[str, Any]]) -> dict[str, Any]:
    schema: dict[str, Any] = {}
    for entry in catalog:
        schema[entry["family"]] = {
            "title": entry["title"],
            "required_labels": entry["required_labels"],
            "required_points": entry["required_points"],
            "required_conditions": entry["required_conditions"],
            "editable_fields": entry["can_change"],
            "example_schema": entry["example"],
            "boundary": entry["boundary"],
        }
    return schema


def _api_contracts(family_schema: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "id": "catalog",
            "method": "GET",
            "path": "/gl/canvas-selftest/v13/catalog",
            "contract_only": True,
            "purpose": "返回可测试题族、字段定义、示例 schema、边界说明和审计 flag。",
            "request_schema": {"type": "none"},
            "response_schema": {
                "schema_id": CONTRACT_SCHEMA_ID,
                "families": family_schema,
                "audit_flags": AUDIT_FLAGS,
            },
        },
        {
            "id": "validate",
            "method": "POST",
            "path": "/gl/canvas-selftest/v13/validate",
            "contract_only": True,
            "purpose": "校验用户 schema 是否仍属于 CanvasSkill-12 已登记同题族。",
            "request_schema": {
                "family": "string; required; one of registered families",
                "labels": "object; required label slots",
                "points": "object; required [x, y] canvas coordinates",
                "conditions": "object; required relation fields",
                "repair_demo": "boolean; optional",
            },
            "response_schema": {
                "accepted": "boolean",
                "reason": "string",
                "normalized_schema": "object|null",
                "suggested_examples": "array<string>",
                "audit_flags": AUDIT_FLAGS,
            },
        },
        {
            "id": "replay",
            "method": "POST",
            "path": "/gl/canvas-selftest/v13/replay",
            "contract_only": True,
            "purpose": "对通过校验的 schema 加载 no-LLM 经验包 replay，返回 tick 帧、内心画面、想法云、证明草稿。",
            "request_schema": {
                "validated_schema": "object; must come from validate.accepted=true",
                "include_frames": "boolean; default true",
                "include_public_inner_picture": "boolean; default true",
                "include_thought_cloud": "boolean; default true",
            },
            "response_schema": {
                "session_id": "string",
                "status": "accepted|rejected",
                "tick_frames": "array<file-uri>",
                "ticks": "array<{tick,time_seconds,stage_cn,public_inner_picture,thought_cloud,cognitive_feelings}>",
                "proof_lines": "array<string>",
                "report_id": "string",
                "audit_flags": AUDIT_FLAGS,
            },
        },
        {
            "id": "report",
            "method": "GET",
            "path": "/gl/canvas-selftest/v13/report/{session_id}",
            "contract_only": True,
            "purpose": "返回可以在最强养成系统里导出的自测报告。",
            "request_schema": {"session_id": "string"},
            "response_schema": {
                "report_id": "string",
                "beginner_summary": "string",
                "input_schema": "object",
                "validation": "object",
                "tick_replay": "object",
                "proof_draft": "array<string>",
                "boundary_notes": "array<string>",
                "evidence_paths": "array<string>",
                "audit_flags": AUDIT_FLAGS,
            },
        },
    ]


def _frontend_state_machine() -> list[dict[str, str]]:
    return [
        {"state": "idle", "meaning": "用户还没有选择题族。"},
        {"state": "family_selected", "meaning": "已选择题族，表单加载默认值和边界提示。"},
        {"state": "schema_generated", "meaning": "表单内容已转成受控 JSON schema。"},
        {"state": "validated", "meaning": "schema 通过同题族校验。"},
        {"state": "rejected", "meaning": "schema 超界，显示拒绝原因和示例。"},
        {"state": "replay_ready", "meaning": "replay frames、想法云和证明草稿已加载。"},
        {"state": "playing", "meaning": "正在按 tick 播放过程。"},
        {"state": "report_ready", "meaning": "报告可预览、导出或挂到技能页。"},
    ]


def _product_events() -> list[dict[str, Any]]:
    return [
        {"event": "gl.canvas_selftest.opened", "when": "打开画板自测入口", "payload": ["source", "audit_flags"]},
        {"event": "gl.canvas_selftest.family_selected", "when": "选择题族", "payload": ["family", "family_title"]},
        {"event": "gl.canvas_selftest.schema_generated", "when": "表单生成 JSON schema", "payload": ["family", "schema_digest"]},
        {"event": "gl.canvas_selftest.validation_passed", "when": "本地校验通过", "payload": ["family", "accepted", "reason"]},
        {"event": "gl.canvas_selftest.validation_failed", "when": "本地校验拒绝", "payload": ["family", "accepted", "reason", "suggested_examples"]},
        {"event": "gl.canvas_selftest.replay_loaded", "when": "加载经验包 replay", "payload": ["session_id", "tick_count", "proof_line_count"]},
        {"event": "gl.canvas_selftest.tick_playback_started", "when": "用户开始播放 tick", "payload": ["session_id", "start_tick"]},
        {"event": "gl.canvas_selftest.tick_playback_finished", "when": "tick 播放完成", "payload": ["session_id", "end_tick"]},
        {"event": "gl.canvas_selftest.report_exported", "when": "导出报告", "payload": ["session_id", "report_id", "format"]},
        {"event": "gl.canvas_selftest.boundary_acknowledged", "when": "用户确认边界提示", "payload": ["session_id", "boundary_version"]},
    ]


def _ui_components() -> list[dict[str, str]]:
    return [
        {"component": "CanvasSelfTestPanel", "purpose": "画板自测入口总容器。"},
        {"component": "FamilyPicker", "purpose": "题族选择与边界预览。"},
        {"component": "LabelPointForm", "purpose": "点位、标签和条件编辑表单。"},
        {"component": "GeneratedSchemaViewer", "purpose": "显示自动生成的受控 JSON schema。"},
        {"component": "BoundaryBanner", "purpose": "持续显示 no-LLM / 非开放求解边界。"},
        {"component": "ValidationResultPanel", "purpose": "显示 accepted/rejected 和拒绝原因。"},
        {"component": "TickReplayPlayer", "purpose": "逐 tick 播放画板过程。"},
        {"component": "ThoughtCloudPanel", "purpose": "展示公开内心画面和想法云。"},
        {"component": "ProofDraftPanel", "purpose": "展示槽位组装出的证明草稿。"},
        {"component": "ReportExportButton", "purpose": "导出用户自测报告。"},
        {"component": "AuditFlagsPanel", "purpose": "展示 provider/live AP/LLM 等审计状态。"},
    ]


def _report_template() -> dict[str, Any]:
    return {
        "schema_id": "gl_canvas_selftest_report/v13",
        "sections": [
            "beginner_summary",
            "selected_family",
            "input_schema",
            "validation_result",
            "tick_replay_summary",
            "public_inner_picture_samples",
            "thought_cloud_samples",
            "proof_draft_lines",
            "accepted_or_rejected_boundary",
            "audit_flags",
            "evidence_paths",
        ],
        "required_fields": {
            "accepted_report": ["session_id", "family", "input_schema", "tick_count", "proof_lines", "frames", "audit_flags", "evidence_paths"],
            "rejected_report": ["session_id", "family", "input_schema", "reason", "suggested_examples", "audit_flags", "evidence_paths"],
        },
        "export_formats": ["json", "markdown"],
        "beginner_boundary_text": "这是同题族受控 schema 的 no-LLM replay，不是任意自然语言几何题求解器。",
    }


def _case_summary(case: dict[str, Any], *, include_frames: bool = False) -> dict[str, Any]:
    ticks = case.get("ticks", [])
    proof_lines = [event["line_text"] for event in case.get("proof_line_events", [])]
    result = {
        "case_id": case["case_id"],
        "family": case["family"],
        "family_title": FAMILY_CN.get(case["family"], case["family"]),
        "status": case["status"],
        "beginner_title": case["beginner_title"],
        "problem_text": case.get("problem_text", ""),
        "tick_count": len(ticks),
        "estimated_seconds": _round4(len(ticks) * 0.1),
        "proof_lines": proof_lines,
        "input_schema": case.get("user_input_event", {}).get("input_payload"),
        "validation": case.get("validation_event"),
        "boundary_explanation": case.get("boundary_explanation_event"),
        "first_public_inner_picture": ticks[0].get("public_inner_picture") if ticks else "",
        "first_thought_cloud": ticks[0].get("thought_cloud") if ticks else [],
        "audit_flags": AUDIT_FLAGS,
    }
    if include_frames:
        result["tick_frame_uris"] = [_file_uri(tick["frame_path"]) for tick in ticks]
        result["tick_samples"] = [
            {
                "tick": tick["tick"],
                "time_seconds": tick["time_seconds"],
                "stage_cn": tick["stage_cn"],
                "public_inner_picture": tick["public_inner_picture"],
                "thought_cloud": tick["thought_cloud"],
                "cognitive_feelings": tick["cognitive_feelings"],
                "frame_uri": _file_uri(tick["frame_path"]),
            }
            for tick in ticks[:8]
        ]
    return result


def _representative_sessions(canvas12_payload: dict[str, Any]) -> dict[str, Any]:
    accepted = [case for case in canvas12_payload["user_geometry_cases"] if case["status"] == "accepted"]
    rejected = [case for case in canvas12_payload["user_geometry_cases"] if case["status"] == "rejected"]
    by_family: dict[str, dict[str, Any]] = {}
    for case in accepted:
        by_family.setdefault(case["family"], case)
    return {
        "accepted_by_family": [_case_summary(case, include_frames=True) for case in by_family.values()],
        "rejected_examples": [_case_summary(case, include_frames=True) for case in rejected[:4]],
        "all_case_catalog": [_case_summary(case) for case in canvas12_payload["user_geometry_cases"]],
    }


def _integration_contract(canvas12_payload: dict[str, Any]) -> dict[str, Any]:
    family_schema = _family_schema(canvas12_payload["family_catalog"])
    return {
        "schema_id": CONTRACT_SCHEMA_ID,
        "policy": CONTRACT_POLICY,
        "title": "GL CanvasSkill-13 / GL -> SNS 画板自测接入合同 v13",
        "source_skill": {
            "artifact_id": CANVASSKILL12_ARTIFACT_ID,
            "package_policy": CANVASSKILL12_PACKAGE_POLICY,
            "summary": canvas12_payload["summary"],
            "experience_package_path": canvas12_payload["summary"]["experience_package_path"],
        },
        "product_positioning": {
            "what_it_is": "最强养成系统可接入的画板技能公开自测壳。",
            "what_it_does": "让用户在四个受控几何题族内修改标签、点位和简单条件，再播放 GL no-LLM 经验包 replay。",
            "what_it_is_not": "不是 AP-Core 开放几何证明，不是任意自然语言几何题求解器，不是 live LLM 或 live 桌面控制。",
        },
        "family_schema": family_schema,
        "api_contracts": _api_contracts(family_schema),
        "frontend_state_machine": _frontend_state_machine(),
        "product_events": _product_events(),
        "ui_components": _ui_components(),
        "report_template": _report_template(),
        "audit_flags": AUDIT_FLAGS,
        "sns_handoff_packet": {
            "suggested_route": "技能页 -> 画板自测 -> 选择题族 -> 改 schema -> 校验 -> tick replay -> 导出报告",
            "recommended_default_entry": "CanvasSelfTestPanel",
            "required_boundary_banner": "当前是 GL controlled same-family replay；live AP、LLM、provider、生图和真实桌面控制均未启用。",
            "event_log_namespace": "gl.canvas_selftest.*",
            "storage_hint": "SNS 可把 report JSON 写入本地 reports/gl_canvas_selftest/，把事件写入产品 event bus。",
            "handoff_to_sns": "产品线可以按合同实现真实 UI/API；本轮只交付静态合同和可审计展示页。",
        },
    }


def _build_payload(output_root: Path) -> dict[str, Any]:
    canvas12_payload = _load_canvasskill12_payload()
    contract = _integration_contract(canvas12_payload)
    sessions = _representative_sessions(canvas12_payload)
    serialized = json.dumps({"contract": contract, "sessions": sessions}, ensure_ascii=False).lower()
    source_summary = canvas12_payload["summary"]
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_canvasskill12_loaded": canvas12_payload["artifact_id"] == CANVASSKILL12_ARTIFACT_ID and source_summary["passed"],
        "source_case_count_at_least_24": source_summary["case_count"] >= 24,
        "source_family_count_at_least_4": source_summary["family_count"] >= 4,
        "api_contracts_at_least_4": len(contract["api_contracts"]) >= 4,
        "product_events_at_least_8": len(contract["product_events"]) >= 8,
        "ui_components_at_least_8": len(contract["ui_components"]) >= 8,
        "state_machine_has_required_states": {item["state"] for item in contract["frontend_state_machine"]} >= {"idle", "family_selected", "schema_generated", "validated", "rejected", "replay_ready", "playing", "report_ready"},
        "report_template_has_accepted_rejected_audit_evidence": all(
            key in json.dumps(contract["report_template"], ensure_ascii=False)
            for key in ("accepted_report", "rejected_report", "audit_flags", "evidence_paths")
        ),
        "all_boundary_flags_safe": all(
            contract["audit_flags"][key] is False
            for key in (
                "live_service",
                "llm_enabled",
                "provider_called",
                "live_ap_runtime",
                "live_desktop_control",
                "live_image_generation",
                "open_geometry_solving",
                "free_natural_language_parsing",
                "ap_core_proof",
            )
        )
        and contract["audit_flags"]["contract_only"] is True,
        "representative_sessions_cover_accepted_and_rejected": len(sessions["accepted_by_family"]) >= 4 and len(sessions["rejected_examples"]) >= 4,
        "no_forbidden_terms_or_secret": all(term not in serialized for term in FORBIDDEN_POSITIVE_MARKERS) and SECRET_PREFIX_MARKER not in serialized and "\ufffd" not in serialized,
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "source_artifact": CANVASSKILL12_ARTIFACT_ID,
        "source_case_count": source_summary["case_count"],
        "source_accepted_case_count": source_summary["accepted_case_count"],
        "source_rejected_case_count": source_summary["rejected_case_count"],
        "source_family_count": source_summary["family_count"],
        "source_tick_count": source_summary["tick_count"],
        "api_contract_count": len(contract["api_contracts"]),
        "product_event_count": len(contract["product_events"]),
        "ui_component_count": len(contract["ui_components"]),
        "state_count": len(contract["frontend_state_machine"]),
        "representative_accepted_session_count": len(sessions["accepted_by_family"]),
        "representative_rejected_session_count": len(sessions["rejected_examples"]),
        "contract_schema_id": CONTRACT_SCHEMA_ID,
        "policy": CONTRACT_POLICY,
        "next_step": "SNS can implement the real product panel from this contract; GL can next aggregate multiwindow UI sandbox evidence or start desktop-control contract design.",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL CanvasSkill-13 产品化自测壳 / GL -> SNS 接入合同",
        "purpose": "把 CanvasSkill-12 的受控同题族几何 replay 封装成产品线能接入、能展示、能审计、能导出报告的画板自测入口。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "source_canvasskill12": {
            "latest_json": str(CANVASSKILL12_LATEST.resolve()),
            "html": canvas12_payload["output_paths"]["html"],
            "experience_package": source_summary["experience_package_path"],
            "summary": source_summary,
        },
        "integration_contract": contract,
        "representative_sessions": sessions,
        "plain_explanation": {
            "for_beginner": "这一页像产品里的“画板技能自测入口”：先选题族，再改标签和点位，系统自动生成 schema，校验通过后播放 GL 的逐 tick 画图和证明草稿过程。",
            "why_it_matters": "CanvasSkill-12 已证明同题族内的受控迁移；CanvasSkill-13 解决的是如何把这个能力交给桌宠产品和普通用户使用。",
            "no_llm": "本轮所有合同和 replay 都保持 llm_enabled=false、provider_called=false、live_ap_runtime=false。",
            "boundary": "它不是任意几何题求解器，也不是 AP-Core 开放证明；它是 CanvasSkill-12 能力的产品化壳和接入合同。",
        },
        "summary": summary,
    }


def _schema_card(entry: dict[str, Any]) -> str:
    example = json.dumps(entry["example"], ensure_ascii=False, indent=2)
    return (
        "<article class='mini'>"
        f"<h3>{_html_escape(entry['title'])}</h3>"
        f"<p>{_html_escape(entry['boundary'])}</p>"
        f"<p><b>可改：</b>{_html_escape('、'.join(entry['can_change']))}</p>"
        f"<details><summary>查看示例 schema</summary><pre>{_html_escape(example)}</pre></details>"
        "</article>"
    )


def _session_card(session: dict[str, Any]) -> str:
    frames = json.dumps(session.get("tick_frame_uris", []), ensure_ascii=False)
    first = session.get("tick_frame_uris", [""])[0] if session.get("tick_frame_uris") else ""
    proof = "".join(f"<li>{_html_escape(line)}</li>" for line in session["proof_lines"])
    thought = " / ".join(str(x) for x in session.get("first_thought_cloud", []))
    return (
        "<article class='session-card'>"
        f"<h3>{_html_escape(session['beginner_title'])}</h3>"
        f"<p class='muted'>{_html_escape(session['family_title'])} | tick={session['tick_count']} | no LLM / provider=false</p>"
        f"<p>{_html_escape(session.get('problem_text', ''))}</p>"
        f"<p><b>内心画面示例：</b>{_html_escape(session.get('first_public_inner_picture', ''))}</p>"
        f"<p><b>想法云：</b>{_html_escape(thought)}</p>"
        f"<ol>{proof}</ol>"
        f"<div class='player' data-frames='{_html_escape(frames)}'><img src='{_html_escape(first)}' alt='tick replay frame'><div><button type='button'>播放 tick</button><span>tick 0 / {max(0, session['tick_count'] - 1)}</span></div></div>"
        "</article>"
    )


def _rejected_row(session: dict[str, Any]) -> str:
    reason = ""
    if isinstance(session.get("boundary_explanation"), dict):
        reason = str(session["boundary_explanation"].get("reason", ""))
    return f"<tr><td>{_html_escape(session['case_id'])}</td><td>{_html_escape(session['beginner_title'])}</td><td>{_html_escape(reason)}</td></tr>"


def _html(payload: dict[str, Any]) -> str:
    contract = payload["integration_contract"]
    families = list(contract["family_schema"].values())
    family_cards = "".join(_schema_card({**item, "example": item["example_schema"], "can_change": item["editable_fields"]}) for item in families)
    accepted_cards = "".join(_session_card(session) for session in payload["representative_sessions"]["accepted_by_family"])
    rejected_rows = "".join(_rejected_row(session) for session in payload["representative_sessions"]["rejected_examples"])
    api_rows = "".join(
        f"<tr><td>{_html_escape(api['method'])}</td><td><code>{_html_escape(api['path'])}</code></td><td>{_html_escape(api['purpose'])}</td></tr>"
        for api in contract["api_contracts"]
    )
    state_items = "".join(f"<li><b>{_html_escape(item['state'])}</b>: {_html_escape(item['meaning'])}</li>" for item in contract["frontend_state_machine"])
    event_items = "".join(f"<li><code>{_html_escape(item['event'])}</code>: {_html_escape(item['when'])}</li>" for item in contract["product_events"])
    component_items = "".join(f"<li><b>{_html_escape(item['component'])}</b>: {_html_escape(item['purpose'])}</li>" for item in contract["ui_components"])
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in payload["summary"]["pass_conditions"].items())
    examples_json = json.dumps({key: value["example_schema"] for key, value in contract["family_schema"].items()}, ensure_ascii=False)
    report_template_json = json.dumps(contract["report_template"], ensure_ascii=False, indent=2)
    audit_json = json.dumps(contract["audit_flags"], ensure_ascii=False, indent=2)
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL CanvasSkill-13 产品化自测壳</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f7f9fc;color:#17202a;line-height:1.55}}header{{padding:30px 42px;background:#eef6ff;border-bottom:1px solid #d7e3ee}}main{{padding:24px 42px}}h1{{margin:0 0 10px}}.metrics{{display:grid;grid-template-columns:repeat(8,minmax(105px,1fr));gap:10px;margin-top:18px}}.metric,.panel,.mini,.session-card{{background:#fff;border:1px solid #d8e2ec;border-radius:8px;padding:14px}}.metric b{{display:block;font-size:22px;color:#1e3a8a;margin-top:5px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));gap:14px}}.wide{{display:grid;grid-template-columns:minmax(340px,.9fr) minmax(420px,1.1fr);gap:14px}}button,select{{border:1px solid #b9c9d8;background:#fff;border-radius:6px;padding:8px 12px;margin:6px 6px 6px 0}}textarea,pre{{width:100%;box-sizing:border-box;border:1px solid #d8e2ec;border-radius:8px;background:#fbfdff;padding:10px;font-family:Consolas,"Microsoft YaHei",monospace}}textarea{{min-height:260px}}pre{{white-space:pre-wrap;max-height:260px;overflow:auto}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e5edf5;padding:8px;text-align:left;vertical-align:top}}img{{width:100%;border:1px solid #d8e2ec;border-radius:8px;background:#fff}}.banner{{background:#fff8e8;border:1px solid #f0d8a2;border-radius:8px;padding:12px;margin-top:16px}}.ok{{color:#166534}}.bad{{color:#a23b3b}}.muted,small,code{{color:#5f6f7c}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}details{{margin-top:8px}}@media(max-width:980px){{.metrics,.wide{{grid-template-columns:1fr}}header,main{{padding-left:18px;padding-right:18px}}}}
</style></head><body>
<header>
<h1>GL CanvasSkill-13 产品化自测壳</h1>
<p>{_html_escape(payload['purpose'])}</p>
<div class="banner"><b>边界提示：</b>{_html_escape(payload['plain_explanation']['boundary'])} 本页记录 <code>llm_enabled=false</code>、<code>provider_called=false</code>、<code>live_ap_runtime=false</code>。合同策略：<code>{_html_escape(CONTRACT_POLICY)}</code></div>
<div class="metrics"><div class="metric">验收<b>{'PASS' if payload['summary']['passed'] else 'FAIL'}</b></div><div class="metric">源 case<b>{payload['summary']['source_case_count']}</b></div><div class="metric">accepted<b>{payload['summary']['source_accepted_case_count']}</b></div><div class="metric">rejected<b>{payload['summary']['source_rejected_case_count']}</b></div><div class="metric">题族<b>{payload['summary']['source_family_count']}</b></div><div class="metric">源 tick<b>{payload['summary']['source_tick_count']}</b></div><div class="metric">API<b>{payload['summary']['api_contract_count']}</b></div><div class="metric">事件<b>{payload['summary']['product_event_count']}</b></div></div>
</header>
<main>
<section class="panel"><h2>给第一次看的人</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['why_it_matters'])}</p><p>{_html_escape(payload['plain_explanation']['no_llm'])}</p></section>
<section class="panel"><h2>公开自测壳：题族选择 -> 自动生成 schema -> 播放 tick -> 导出报告</h2><div class="wide"><div><label>题族选择</label><br><select id="familySelect"></select><button id="generateSchema" type="button">自动生成 schema</button><button id="validateSchema" type="button">校验 schema</button><button id="exportReport" type="button">导出报告预览</button><textarea id="schemaBox"></textarea><p id="validateResult" class="muted">等待生成 schema。</p></div><div><h3>报告预览</h3><pre id="reportPreview">{_html_escape(report_template_json)}</pre><h3>审计 flags</h3><pre>{_html_escape(audit_json)}</pre></div></div></section>
<section class="panel"><h2>GL -> SNS 接入合同</h2><table><thead><tr><th>方法</th><th>路径</th><th>用途</th></tr></thead><tbody>{api_rows}</tbody></table><details><summary>前端状态机</summary><ul>{state_items}</ul></details><details><summary>产品事件</summary><ul>{event_items}</ul></details><details><summary>前端组件</summary><ul>{component_items}</ul></details></section>
<section class="panel"><h2>题族与边界</h2><div class="grid">{family_cards}</div></section>
<section class="panel"><h2>代表回放：用户改题后仍按 tick 画图和组织草稿</h2><div class="grid">{accepted_cards}</div></section>
<section class="panel"><h2>拒绝示例：超出边界时不伪装求解</h2><table><thead><tr><th>case</th><th>输入类型</th><th>拒绝原因</th></tr></thead><tbody>{rejected_rows}</tbody></table></section>
<section class="panel"><h2>验收清单</h2><ul>{checks}</ul></section>
</main>
<script>
const examples = {examples_json};
const select = document.getElementById('familySelect');
const schemaBox = document.getElementById('schemaBox');
const result = document.getElementById('validateResult');
const reportPreview = document.getElementById('reportPreview');
for (const [family, schema] of Object.entries(examples)) {{
  const option = document.createElement('option');
  option.value = family;
  option.textContent = schema.family + ' / ' + (schema.conditions?.relation || '');
  select.appendChild(option);
}}
function generateSchema() {{
  schemaBox.value = JSON.stringify(examples[select.value], null, 2);
  result.textContent = '已自动生成 schema，等待校验。';
  result.className = 'muted';
}}
function validateSchema() {{
  let data;
  try {{ data = JSON.parse(schemaBox.value); }} catch (err) {{
    result.textContent = 'JSON 解析失败。';
    result.className = 'bad';
    return false;
  }}
  if (data.prompt || data.free_text) {{
    result.textContent = '拒绝：当前不解析任意自然语言题目。';
    result.className = 'bad';
    return false;
  }}
  if (data.request_live_llm || data.provider_called || data.live_ap_runtime) {{
    result.textContent = '拒绝：当前自测壳不允许请求 LLM、provider 或 live AP。';
    result.className = 'bad';
    return false;
  }}
  if (!examples[data.family]) {{
    result.textContent = '拒绝：未知题族。';
    result.className = 'bad';
    return false;
  }}
  result.textContent = '通过：受控同题族 schema，可加载 CanvasSkill-12 no-LLM replay。';
  result.className = 'ok';
  return true;
}}
function exportReport() {{
  const ok = validateSchema();
  let schema = {{}};
  try {{ schema = JSON.parse(schemaBox.value); }} catch (err) {{}}
  const report = {{
    schema_id: 'gl_canvas_selftest_report/v13',
    accepted: ok,
    selected_family: schema.family || select.value,
    input_schema: schema,
    boundary: 'GL controlled same-family replay; no LLM/provider/live AP.',
    audit_flags: {json.dumps(AUDIT_FLAGS, ensure_ascii=False)},
    evidence_source: '{_html_escape(payload['source_canvasskill12']['latest_json'])}'
  }};
  reportPreview.textContent = JSON.stringify(report, null, 2);
}}
document.getElementById('generateSchema').addEventListener('click', generateSchema);
document.getElementById('validateSchema').addEventListener('click', validateSchema);
document.getElementById('exportReport').addEventListener('click', exportReport);
select.addEventListener('change', generateSchema);
generateSchema();
document.querySelectorAll('.player').forEach(function(player) {{
  const frames = JSON.parse(player.dataset.frames || '[]');
  const img = player.querySelector('img');
  const btn = player.querySelector('button');
  const label = player.querySelector('span');
  let i = 0, timer = null;
  btn.addEventListener('click', function() {{
    if (!frames.length) return;
    if (timer) {{ clearInterval(timer); timer = null; btn.textContent = '播放 tick'; return; }}
    timer = setInterval(function() {{
      i = (i + 1) % frames.length;
      img.src = frames[i];
      label.textContent = 'tick ' + i + ' / ' + (frames.length - 1);
      if (i === frames.length - 1) {{ clearInterval(timer); timer = null; btn.textContent = '重新播放'; }}
    }}, 120);
    btn.textContent = '暂停';
  }});
}});
</script></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL CanvasSkill-13 产品化自测壳 / GL -> SNS 接入合同",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收：{'PASS' if summary['passed'] else 'FAIL'}",
        f"- 数据来源：`{summary['source_artifact']}`",
        f"- 源 case：{summary['source_case_count']}，其中 accepted={summary['source_accepted_case_count']}，rejected={summary['source_rejected_case_count']}",
        f"- 源题族：{summary['source_family_count']}，源 tick：{summary['source_tick_count']}",
        f"- API 合同：{summary['api_contract_count']} 个",
        f"- 产品事件：{summary['product_event_count']} 个",
        f"- UI 组件：{summary['ui_component_count']} 个",
        f"- 状态机：{summary['state_count']} 个状态",
        f"- 合同 schema：`{summary['contract_schema_id']}`",
        f"- 合同策略：`{summary['policy']}`",
        f"- 展示页：`{payload.get('output_paths', {}).get('html', '')}`",
        f"- 接入合同：`{payload.get('output_paths', {}).get('integration_contract', '')}`",
        f"- summary PNG：`{payload.get('output_paths', {}).get('summary_png', '')}`",
        "",
        "## 设计",
        "",
        "- 目标不是新增几何求解能力，而是把 CanvasSkill-12 的受控同题族 replay 变成最强养成系统可接入的产品合同。",
        "- 设计文档：`GL_TaskBuilder/docs/ColdSave_CanvasSkill13_product_selftest_shell_design_20260606.md`。",
        "",
        "## 审查完善",
        "",
        "- 自审重点：避免静态壳冒充 live 服务、避免 AP-Core/open solver 越界、固定 no-LLM 审计字段、确保 schema 复用 CanvasSkill-12。",
        "- 自审文档：`GL_TaskBuilder/docs/ColdSave_CanvasSkill13_product_selftest_shell_self_review_20260606.md`。",
        "",
        "## 落地",
        "",
        "- 生成产品化中文展示页。",
        "- 生成 GL -> SNS 接入合同 JSON。",
        "- 生成产品报告模板和代表 replay session。",
        "- accepted/rejected 都保留，拒绝边界作为产品能力的一部分。",
        "",
        "## 严谨验收",
        "",
        "- pytest 将检查合同数量、事件数量、UI 组件、状态机、报告模板、no-LLM/live 边界、中文展示页和密钥清洁度。",
        "- 还会与 CanvasSkill-12 回归测试一起跑，确保源能力没有断。",
        "- 自动浏览器如果因安全策略无法打开 `file://`，则以 pytest、UTF-8 静态检查和 summary PNG 视觉检查作为本轮自动验收依据；用户仍可直接打开 HTML 查看交互页。",
        "",
        "## 小白解释",
        "",
        payload["plain_explanation"]["for_beginner"],
        "",
        payload["plain_explanation"]["why_it_matters"],
        "",
        payload["plain_explanation"]["no_llm"],
        "",
        payload["plain_explanation"]["boundary"],
        "",
        "## 产品 API",
        "",
        "| method | path | purpose |",
        "|---|---|---|",
    ]
    for api in payload["integration_contract"]["api_contracts"]:
        lines.append(f"| {api['method']} | `{api['path']}` | {api['purpose']} |")
    lines.extend(["", "## SNS 接入建议", ""])
    handoff = payload["integration_contract"]["sns_handoff_packet"]
    for key, value in handoff.items():
        lines.append(f"- `{key}`: {value}")
    lines.extend(["", "## 验收清单", ""])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", summary["next_step"]])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f7f9fc")
    draw = ImageDraw.Draw(image)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 132), fill="#eef6ff")
    draw.text((42, 28), "GL CanvasSkill-13 产品化自测壳", fill="#17202a", font=_font(30))
    draw.text((44, 82), "题族选择 -> schema -> 校验 -> no-LLM tick replay -> 报告导出 -> SNS 接入合同", fill="#4d5e6c", font=_font(18))
    rows = [
        ("验收", "通过" if summary["passed"] else "未通过"),
        ("源 case", str(summary["source_case_count"])),
        ("accepted / rejected", f"{summary['source_accepted_case_count']} / {summary['source_rejected_case_count']}"),
        ("题族", str(summary["source_family_count"])),
        ("源 tick", str(summary["source_tick_count"])),
        ("API 合同", str(summary["api_contract_count"])),
        ("产品事件", str(summary["product_event_count"])),
        ("UI 组件", str(summary["ui_component_count"])),
        ("边界", "contract-only / no LLM / no live AP"),
    ]
    x, y = 52, 160
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 548, y + 62), radius=8, fill="#ffffff", outline="#d8e2ec")
        draw.text((x + 18, y + 10), label, fill="#4d5e6c", font=_font(18))
        draw.text((x + 238, y + 10), value[:44], fill="#1e3a8a", font=_font(18))
        y += 74
        if y > 600:
            y = 160
            x += 610
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_canvasskill13_product_selftest_shell(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    if output_root.exists() and output_dir is None:
        old_frames = output_root / "tick_frames"
        if old_frames.exists():
            shutil.rmtree(old_frames)
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "canvasskill13_product_selftest_shell_latest.json",
        "html": output_root / "APV21_CanvasSkill13_product_selftest_shell.html",
        "markdown": output_root / "APV21_CanvasSkill13_product_selftest_shell.md",
        "summary_png": output_root / "APV21_CanvasSkill13_summary.png",
        "final_report": output_root / "CANVASSKILL13_FINAL_REPORT.md",
        "integration_contract": output_root / "canvasskill13_gl_to_sns_canvas_selftest_contract_v13.json",
    }
    payload["output_paths"] = {key: str(path.resolve()) for key, path in files.items()}
    markdown = _markdown(payload)
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    files["html"].write_text(_html(payload), encoding="utf-8")
    files["integration_contract"].write_text(json.dumps(payload["integration_contract"], ensure_ascii=False, indent=2), encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_dir is None:
        FINAL_REPORT_DOC.write_text(markdown, encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_canvasskill13_product_selftest_shell()["summary"], ensure_ascii=False, indent=2))
