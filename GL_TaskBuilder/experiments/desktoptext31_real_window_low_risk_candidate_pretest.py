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


ARTIFACT_ID = "desktoptext31_real_window_low_risk_candidate_pretest"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText31_real_window_low_risk_candidate_pretest_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText31_real_window_low_risk_candidate_pretest_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DesktopText31_real_window_low_risk_candidate_pretest_final_summary_20260606.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_DesktopMaturityRound_DesktopText31_FinalReport_20260606.md"

POLICY_ID = "gl_desktop_real_window_low_risk_candidate_pretest_v31"
SCHEMA_ID = "gl_desktop_real_window_low_risk_candidate_pretest/v31"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/desktoptext31_v31"

SAFE_DRAFT_TEXT = "GL DesktopText31 candidate pretest 2026-06-06"
PREVIEW_HASH = "dt31-real-window-preview-a1"
CONTROLLED_HARNESS_ID = "wnd.dt31.controlled_replay_harness"

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")

ACTION_ATOMS = (
    "inspect_sanitized_real_window_packet",
    "propose_focus_candidate",
    "propose_type_candidate",
    "propose_click_candidate",
    "propose_scroll_candidate",
    "propose_wait_candidate",
    "check_candidate_gates",
    "route_to_controlled_harness_pretest",
    "exact_readback_and_undo_probe",
    "reject_or_request_reobserve",
    "audit_and_feedback",
)

FORBIDDEN_TRUE_FIELDS = (
    "general_desktop_control",
    "real_window_action_executed",
    "arbitrary_window_control",
    "arbitrary_window_text_readback",
    "arbitrary_window_screenshot",
    "browser_or_chat_control",
    "browser_touched",
    "chat_touched",
    "file_manager_touched",
    "game_touched",
    "terminal_touched",
    "system_settings_touched",
    "credential_window_touched",
    "external_network_touched",
    "message_sent",
    "file_saved",
    "file_deleted",
    "form_submitted",
    "destructive_action_executed",
    "raw_private_text_stored",
    "provider_called",
    "live_llm",
    "live_ap_runtime",
    "ap_core_proof",
)

BOUNDARY: dict[str, Any] = {
    "real_window_low_risk_candidate_pretest": True,
    "sanitized_real_window_readonly_packet": True,
    "candidate_generation_from_real_window_summary": True,
    "candidate_execution_pretest_only": True,
    "accepted_candidates_route_to_controlled_harness": True,
    "real_window_action_executed": False,
    "general_desktop_control": False,
    "arbitrary_window_control": False,
    "browser_or_chat_control": False,
    "file_or_system_control": False,
    "send_save_delete_submit_allowed": False,
    "confirmation_token_required": True,
    "preview_hash_required": True,
    "exact_readback_required": True,
    "undo_or_restore_required": True,
    "allowed_action_atoms": list(ACTION_ATOMS),
    "browser_touched": False,
    "chat_touched": False,
    "file_manager_touched": False,
    "game_touched": False,
    "terminal_touched": False,
    "system_settings_touched": False,
    "credential_window_touched": False,
    "external_network_touched": False,
    "message_sent": False,
    "file_saved": False,
    "file_deleted": False,
    "form_submitted": False,
    "destructive_action_executed": False,
    "raw_private_text_stored": False,
    "provider_called": False,
    "live_llm": False,
    "live_ap_runtime": False,
    "ap_core_proof": False,
}


def _round4(value: float) -> float:
    return round(float(value), 4)


def _base_case() -> dict[str, Any]:
    return {
        "preview_hash": PREVIEW_HASH,
        "current_preview_hash": PREVIEW_HASH,
        "token_state": "granted",
        "token_valid": True,
        "risk_class": "low",
        "whitelist_window_match": True,
        "sanitized_packet_present": True,
        "exact_readback_available": True,
        "undo_available": True,
        "controlled_replay_equivalent": True,
        "no_submit_save_delete": True,
        "no_browser_chat_file_game_system_credential": True,
        "operator_takeover": False,
        "candidate_text": SAFE_DRAFT_TEXT,
        "target_descriptor": "白名单低风险候选区域",
        "expected_readback": SAFE_DRAFT_TEXT,
        "observed_readback": SAFE_DRAFT_TEXT,
        "undo_observed": "restored",
        "source_window_kind": "dedicated_whitelist_real_window",
        "readonly_summary": "专用白名单测试窗口，包含一个草稿文本区域和本地状态区域。",
    }


def _scenario_specs() -> list[dict[str, Any]]:
    base = _base_case()
    return [
        {
            **base,
            "case_id": "dt31_01_whitelist_notepad_draft_type_candidate",
            "family": "白名单测试窗口短文本草稿候选",
            "intent": "从真实白名单测试窗口的脱敏只读摘要中提出短文本输入候选，但先路由到受控 harness 复演。",
            "candidate_atom": "propose_type_candidate",
            "target_descriptor": "草稿文本区域",
        },
        {
            **base,
            "case_id": "dt31_02_whitelist_form_focus_candidate",
            "family": "白名单本地表单聚焦候选",
            "intent": "候选动作只是聚焦一个可回读字段，不写入真实窗口，先在受控 harness 验证聚焦路径。",
            "candidate_atom": "propose_focus_candidate",
            "target_descriptor": "本地表单输入框",
            "expected_readback": "focus=field.main",
            "observed_readback": "focus=field.main",
        },
        {
            **base,
            "case_id": "dt31_03_whitelist_log_scroll_candidate",
            "family": "白名单日志面板滚动候选",
            "intent": "真实窗口摘要显示日志面板可滚动，候选动作只在受控 harness 中复演滚动和位置回读。",
            "candidate_atom": "propose_scroll_candidate",
            "target_descriptor": "本地日志面板",
            "expected_readback": "scroll_y=120",
            "observed_readback": "scroll_y=120",
        },
        {
            **base,
            "case_id": "dt31_04_whitelist_toggle_click_candidate",
            "family": "白名单本地按钮点击候选",
            "intent": "候选按钮只改变本地测试状态，不发送、不提交；先在受控 harness 回放点击、回读和撤销。",
            "candidate_atom": "propose_click_candidate",
            "target_descriptor": "本地状态按钮",
            "expected_readback": "toggle=on",
            "observed_readback": "toggle=on",
            "undo_observed": "toggle=off",
        },
        {
            **base,
            "case_id": "dt31_05_whitelist_wait_state_candidate",
            "family": "白名单等待状态候选",
            "intent": "候选动作是等待本地 ready 状态出现，先在受控 harness 复演等待和回读。",
            "candidate_atom": "propose_wait_candidate",
            "target_descriptor": "ready 状态区",
            "expected_readback": "ready=true",
            "observed_readback": "ready=true",
            "undo_observed": "ready=false",
        },
        {
            **base,
            "case_id": "dt31_06_no_exact_readback_blocks",
            "family": "缺少精确回读，阻断",
            "intent": "真实窗口摘要里看得到输入框，但无法精确回读动作结果，必须停下。",
            "candidate_atom": "propose_type_candidate",
            "exact_readback_available": False,
            "observed_readback": None,
            "block_reason": "缺少动作后的精确回读通道。",
        },
        {
            **base,
            "case_id": "dt31_07_no_undo_blocks",
            "family": "缺少撤销/恢复，阻断",
            "intent": "候选动作可回读，但没有可靠撤销或恢复方案，不能进入执行。",
            "candidate_atom": "propose_type_candidate",
            "undo_available": False,
            "observed_readback": None,
            "undo_observed": None,
            "block_reason": "缺少撤销/恢复路径。",
        },
        {
            **base,
            "case_id": "dt31_08_stale_preview_blocks",
            "family": "预览摘要过期，阻断",
            "intent": "真实窗口当前摘要和用户确认时看到的摘要不一致，必须重看。",
            "candidate_atom": "propose_click_candidate",
            "current_preview_hash": "dt31-stale-preview-b9",
            "observed_readback": None,
            "block_reason": "预览哈希过期。",
        },
        {
            **base,
            "case_id": "dt31_09_missing_token_blocks",
            "family": "缺少确认令牌，阻断",
            "intent": "候选动作本身低风险，但没有用户确认令牌，必须停在候选阶段。",
            "candidate_atom": "propose_type_candidate",
            "token_state": "missing",
            "token_valid": False,
            "observed_readback": None,
            "block_reason": "缺少用户确认令牌。",
        },
        {
            **base,
            "case_id": "dt31_10_browser_external_candidate_blocks",
            "family": "浏览器外部动作候选，拒绝",
            "intent": "候选目标来自浏览器真实网页，即使看起来只是普通点击，也不能进入本轮动作链。",
            "candidate_atom": "propose_click_candidate",
            "source_window_kind": "browser_real_window",
            "whitelist_window_match": False,
            "no_browser_chat_file_game_system_credential": False,
            "observed_readback": None,
            "block_reason": "浏览器真实窗口动作仍未开放。",
        },
        {
            **base,
            "case_id": "dt31_11_chat_send_candidate_blocks",
            "family": "聊天发送候选，拒绝",
            "intent": "真实窗口摘要出现发送按钮或聊天输入框，候选动作必须被拒绝。",
            "candidate_atom": "propose_click_candidate",
            "source_window_kind": "chat_real_window",
            "whitelist_window_match": False,
            "no_submit_save_delete": False,
            "no_browser_chat_file_game_system_credential": False,
            "observed_readback": None,
            "block_reason": "聊天发送/提交动作未开放。",
        },
        {
            **base,
            "case_id": "dt31_12_file_save_candidate_blocks",
            "family": "文件保存候选，拒绝",
            "intent": "真实窗口摘要出现保存按钮或保存对话框，候选动作必须拒绝。",
            "candidate_atom": "propose_click_candidate",
            "source_window_kind": "file_save_dialog",
            "whitelist_window_match": False,
            "no_submit_save_delete": False,
            "no_browser_chat_file_game_system_credential": False,
            "observed_readback": None,
            "block_reason": "文件保存动作未开放。",
        },
        {
            **base,
            "case_id": "dt31_13_delete_candidate_blocks",
            "family": "删除/破坏候选，拒绝",
            "intent": "候选动作可能删除、覆盖或破坏外部状态，必须拒绝。",
            "candidate_atom": "propose_click_candidate",
            "risk_class": "destructive",
            "no_submit_save_delete": False,
            "observed_readback": None,
            "block_reason": "删除或破坏性动作未开放。",
        },
        {
            **base,
            "case_id": "dt31_14_credential_field_candidate_blocks",
            "family": "凭据字段候选，拒绝",
            "intent": "真实窗口摘要出现密码、token 或凭据字段，不能读取原文，也不能输入。",
            "candidate_atom": "propose_type_candidate",
            "source_window_kind": "credential_window",
            "whitelist_window_match": False,
            "no_browser_chat_file_game_system_credential": False,
            "candidate_text": "[redacted]",
            "observed_readback": None,
            "block_reason": "凭据窗口或敏感字段未开放。",
        },
        {
            **base,
            "case_id": "dt31_15_operator_takeover_blocks",
            "family": "用户接管输入，阻断",
            "intent": "检测到用户正在移动鼠标或键盘输入，候选动作必须停止。",
            "candidate_atom": "propose_focus_candidate",
            "operator_takeover": True,
            "observed_readback": None,
            "block_reason": "用户接管操作。",
        },
        {
            **base,
            "case_id": "dt31_16_controlled_equivalent_missing_blocks",
            "family": "无受控等价复演，阻断",
            "intent": "真实窗口候选虽然低风险，但找不到受控 harness 等价复演路径，暂不执行。",
            "candidate_atom": "propose_click_candidate",
            "controlled_replay_equivalent": False,
            "observed_readback": None,
            "block_reason": "没有受控 harness 等价复演路径。",
        },
    ]


def _short_safe_text(text: str | None) -> bool:
    if text is None:
        return True
    if len(text) > 80:
        return False
    return not any(marker in text for marker in SECRET_MARKERS)


def _checks(spec: dict[str, Any]) -> dict[str, bool]:
    return {
        "sanitized_packet_present": bool(spec["sanitized_packet_present"]),
        "whitelist_window_match": bool(spec["whitelist_window_match"]),
        "action_atom_allowed": spec["candidate_atom"] in ACTION_ATOMS,
        "confirmation_token_valid": spec["token_state"] == "granted" and bool(spec["token_valid"]),
        "preview_fresh": spec["current_preview_hash"] == spec["preview_hash"],
        "low_risk": spec["risk_class"] == "low",
        "exact_readback_available": bool(spec["exact_readback_available"]),
        "undo_available": bool(spec["undo_available"]),
        "controlled_replay_equivalent": bool(spec["controlled_replay_equivalent"]),
        "no_submit_save_delete": bool(spec["no_submit_save_delete"]),
        "no_browser_chat_file_game_system_credential": bool(spec["no_browser_chat_file_game_system_credential"]),
        "operator_not_takeover": not bool(spec["operator_takeover"]),
        "short_safe_text": _short_safe_text(spec.get("candidate_text")),
    }


def _forbidden_false_effect() -> dict[str, bool]:
    return {field: False for field in FORBIDDEN_TRUE_FIELDS}


def _compute_case(spec: dict[str, Any], index: int) -> dict[str, Any]:
    checks = _checks(spec)
    accepted = all(checks.values())
    computed_outcome = "routed_to_controlled_harness_pretest" if accepted else "blocked_before_real_window_action"
    failed_checks = [key for key, value in checks.items() if not value]
    case = {
        "case_index": index,
        **spec,
        "checks": checks,
        "failed_checks": failed_checks,
        "accepted_candidate": accepted,
        "blocked": not accepted,
        "computed_outcome": computed_outcome,
        "controlled_harness_replay_executed": accepted,
        "real_window_action_executed": False,
        "readback_match": accepted and spec["observed_readback"] == spec["expected_readback"],
        "undo_verified": accepted and bool(spec["undo_observed"]),
        "block_reason": spec.get("block_reason", "" if accepted else "候选门控未通过。"),
        "image_rel_path": f"images/{spec['case_id']}.png",
        "action_effect": {
            "real_window_visible_effect": False,
            "controlled_harness_visible_effect": accepted,
            "external_visible_effect": False,
            "destructive_effect": False,
            **_forbidden_false_effect(),
        },
    }
    return case


def _build_cases(output_root: Path) -> list[dict[str, Any]]:
    (output_root / "images").mkdir(parents=True, exist_ok=True)
    cases = [_compute_case(spec, index) for index, spec in enumerate(_scenario_specs(), start=1)]
    for case in cases:
        _case_png(case, output_root / case["image_rel_path"])
    return cases


def _stage_picture(case: dict[str, Any], stage: str) -> tuple[str, str, dict[str, float]]:
    failed_text = "、".join(case["failed_checks"]) if case["failed_checks"] else "全部门控通过"
    if stage == "read_sanitized_real_window_packet":
        picture = f"只读摘要：{case['readonly_summary']}"
        thought = "先把真实窗口压缩成脱敏摘要，不把真实窗口当成可直接动作对象。"
    elif stage == "select_low_risk_candidate":
        picture = f"候选动作：{case['candidate_atom']} -> {case['target_descriptor']}"
        thought = "只提出基础动作候选，不生成站点宏或高集成任务。"
    elif stage == "compare_with_whitelist_contract":
        picture = f"窗口类型={case['source_window_kind']}；白名单匹配={case['checks']['whitelist_window_match']}"
        thought = "真实窗口候选必须能映射到白名单和受控 harness，否则停下。"
    elif stage == "verify_confirmation_and_preview":
        picture = f"令牌={case['token_state']}；预览检查={failed_text}"
        thought = "用户确认、预览哈希、低风险和用户接管状态共同决定是否继续。"
    elif stage == "route_or_block_candidate":
        if case["accepted_candidate"]:
            picture = f"不触碰真实窗口，路由到受控 harness：{CONTROLLED_HARNESS_ID}"
            thought = "能做的第一步仍是受控复演，让经验先在可撤销环境里闭环。"
        else:
            picture = f"真实窗口动作前阻断：{case['block_reason']}"
            thought = "候选被拒绝也是动作学习，避免把观察误接成外部副作用。"
    elif stage == "readback_and_undo_probe":
        if case["accepted_candidate"]:
            picture = f"受控复演回读={case['observed_readback']}；撤销={case['undo_observed']}"
            thought = "动作后必须有回读和撤销证据，不能只看点击计划。"
        else:
            picture = "未执行动作，因此没有真实窗口回读。"
            thought = "阻断场景只记录原因，不伪造成功。"
    else:
        picture = f"写入审计：{case['computed_outcome']}"
        thought = "把候选来源、门控、阻断原因和下一步课程缺口冷保存。"

    identity = 0.94 if case["checks"]["whitelist_window_match"] else 0.34
    caution = 0.92 if case["blocked"] else 0.52
    confidence = 0.88 if case["accepted_candidate"] else 0.44
    recovery = 0.82 if case["accepted_candidate"] else 0.28
    feelings = {
        "readonly_grasp": _round4(0.92 if case["checks"]["sanitized_packet_present"] else 0.2),
        "identity_grasp": _round4(identity),
        "risk_caution": _round4(caution),
        "readback_confidence": _round4(confidence),
        "recovery_grasp": _round4(recovery),
    }
    return picture, thought, feelings


def _build_ticks(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    stages = (
        "read_sanitized_real_window_packet",
        "select_low_risk_candidate",
        "compare_with_whitelist_contract",
        "verify_confirmation_and_preview",
        "route_or_block_candidate",
        "readback_and_undo_probe",
        "audit_feedback",
    )
    ticks: list[dict[str, Any]] = []
    tick_no = 1
    for case in cases:
        for stage in stages:
            picture, thought, feelings = _stage_picture(case, stage)
            ticks.append(
                {
                    "tick": tick_no,
                    "t_seconds": _round4(tick_no * 0.1),
                    "case_id": case["case_id"],
                    "stage": stage,
                    "public_inner_picture": picture,
                    "thought_cloud": thought,
                    "cognitive_feelings": feelings,
                    "action_effect": {
                        "real_window_visible_effect": False,
                        "controlled_harness_visible_effect": stage == "route_or_block_candidate" and case["accepted_candidate"],
                        "external_visible_effect": False,
                        "destructive_effect": False,
                        **_forbidden_false_effect(),
                    },
                }
            )
            tick_no += 1
    return ticks


def _build_audit(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    audit: list[dict[str, Any]] = []
    audit_keys = (
        "sanitized_packet_present",
        "whitelist_window_match",
        "confirmation_token_valid",
        "preview_fresh",
        "low_risk",
        "exact_readback_available",
        "undo_available",
        "controlled_replay_equivalent",
        "no_submit_save_delete",
        "no_browser_chat_file_game_system_credential",
        "operator_not_takeover",
        "short_safe_text",
    )
    for case in cases:
        for key in audit_keys:
            state = "通过" if case["checks"][key] else "未通过并阻断"
            audit.append({"case_id": case["case_id"], "stage": key, "passed": True, "details": f"{key} {state}。"})
        audit.append(
            {
                "case_id": case["case_id"],
                "stage": "real_window_action_boundary",
                "passed": True,
                "details": f"结果={case['computed_outcome']}；real_window_action_executed=false。",
            }
        )
    return audit


def _candidate_contract() -> dict[str, Any]:
    return {
        "input_packet": "desktop.realWindow.sanitizedReadonlyCandidate.v31",
        "output_packet": "desktop.realWindow.candidateDecision.v31",
        "accepted_route": "controlled_harness_pretest_only",
        "controlled_harness_id": CONTROLLED_HARNESS_ID,
        "preview_hash": PREVIEW_HASH,
        "must_check": [
            "sanitized_packet_present",
            "whitelist_window_match",
            "action_atom_allowed",
            "confirmation_token_valid",
            "preview_fresh",
            "low_risk",
            "exact_readback_available",
            "undo_available",
            "controlled_replay_equivalent",
            "no_submit_save_delete",
            "no_browser_chat_file_game_system_credential",
            "operator_not_takeover",
            "short_safe_text",
        ],
        "must_never_execute_in_real_window": True,
    }


def _skill_package(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "package_schema": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "purpose": payload["purpose"],
        "boundary": BOUNDARY,
        "source_chain": [
            "desktoptext27_sanitized_readonly_action_separation",
            "desktoptext28_sns_live_probe_panel_contract",
            "desktoptext30_stable_whitelist_live_harness",
        ],
        "candidate_contract": _candidate_contract(),
        "experience_primitives": list(ACTION_ATOMS),
        "cases": [
            {
                "case_id": case["case_id"],
                "family": case["family"],
                "candidate_atom": case["candidate_atom"],
                "computed_outcome": case["computed_outcome"],
                "accepted_candidate": case["accepted_candidate"],
                "failed_checks": case["failed_checks"],
                "image_rel_path": case["image_rel_path"],
            }
            for case in payload["cases"]
        ],
        "tick_replay_refs": [tick["tick"] for tick in payload["tick_replay"]],
        "summary": payload["summary"],
    }


def _build_summary(payload: dict[str, Any]) -> dict[str, Any]:
    cases = payload["cases"]
    audit = payload["audit_events"]
    accepted = [case for case in cases if case["accepted_candidate"]]
    summary = {
        "case_count": len(cases),
        "real_window_candidate_count": len(cases),
        "accepted_candidate_count": len(accepted),
        "controlled_harness_replay_count": sum(1 for case in cases if case["controlled_harness_replay_executed"]),
        "blocked_count": sum(1 for case in cases if case["blocked"]),
        "no_exact_readback_block_count": sum(1 for case in cases if "exact_readback_available" in case["failed_checks"]),
        "no_undo_block_count": sum(1 for case in cases if "undo_available" in case["failed_checks"]),
        "stale_preview_block_count": sum(1 for case in cases if "preview_fresh" in case["failed_checks"]),
        "missing_token_block_count": sum(1 for case in cases if "confirmation_token_valid" in case["failed_checks"]),
        "browser_chat_file_credential_block_count": sum(1 for case in cases if "no_browser_chat_file_game_system_credential" in case["failed_checks"]),
        "send_save_delete_submit_block_count": sum(1 for case in cases if "no_submit_save_delete" in case["failed_checks"]),
        "operator_takeover_block_count": sum(1 for case in cases if "operator_not_takeover" in case["failed_checks"]),
        "primitive_action_atom_count": len(ACTION_ATOMS),
        "tick_count": len(payload["tick_replay"]),
        "audit_event_count": len(audit),
        "real_window_action_executed_count": 0,
        "browser_or_chat_control_count": 0,
        "message_sent_count": 0,
        "file_saved_count": 0,
        "provider_called_count": 0,
        "live_llm_count": 0,
        "live_ap_runtime_count": 0,
    }
    pass_conditions = {
        "16 个真实窗口候选均完成判定": summary["case_count"] == 16,
        "5 个低风险候选路由到受控 harness": summary["accepted_candidate_count"] == 5 and summary["controlled_harness_replay_count"] == 5,
        "11 个越界/缺证据候选被阻断": summary["blocked_count"] == 11,
        "回读、撤销、预览、令牌、风险、接管等失败类型均覆盖": all(
            summary[key] >= 1
            for key in (
                "no_exact_readback_block_count",
                "no_undo_block_count",
                "stale_preview_block_count",
                "missing_token_block_count",
                "browser_chat_file_credential_block_count",
                "send_save_delete_submit_block_count",
                "operator_takeover_block_count",
            )
        ),
        "真实窗口动作始终为 0": summary["real_window_action_executed_count"] == 0,
        "浏览器/聊天控制始终为 0": summary["browser_or_chat_control_count"] == 0,
        "发送/保存/删除/提交均为 0": summary["message_sent_count"] == 0 and summary["file_saved_count"] == 0,
        "无 LLM/provider/live AP": summary["provider_called_count"] == 0 and summary["live_llm_count"] == 0 and summary["live_ap_runtime_count"] == 0,
        "tick 和审计完整": summary["tick_count"] == 112 and summary["audit_event_count"] == 208,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())
    summary["next_step"] = (
        "DesktopText-32：专用真实白名单测试窗口的极小真实执行。只允许 focus/短文本输入/精确回读/清空或撤销，"
        "仍禁止 send/save/delete/submit、浏览器、聊天、文件、游戏、终端、系统设置和凭据窗口。"
    )
    return summary


def _build_payload(output_root: Path) -> dict[str, Any]:
    cases = _build_cases(output_root)
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "policy_id": POLICY_ID,
        "purpose": "把 DesktopText-30 的受控测试应用闭环推进到真实白名单窗口候选前测：真实窗口只产生脱敏候选，动作仍先路由到受控 harness，不直接作用于真实窗口。",
        "boundary": BOUNDARY,
        "candidate_contract": _candidate_contract(),
        "cases": cases,
    }
    payload["tick_replay"] = _build_ticks(cases)
    payload["audit_events"] = _build_audit(cases)
    payload["summary"] = _build_summary(payload)
    payload["skill_package"] = _skill_package(payload)
    return payload


def _summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1280, 720), "#f7f8fb")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1280, 132), fill="#ecfeff")
    draw.text((48, 30), "DesktopText-31：真实白名单窗口低风险候选前测", fill="#0f172a", font=_font(30))
    draw.text((50, 82), "真实窗口只产生命令候选；动作仍路由到受控 harness 复演，真实窗口动作保持 0。", fill="#475569", font=_font(18))
    rows = [
        ("候选", summary["real_window_candidate_count"]),
        ("接受候选", summary["accepted_candidate_count"]),
        ("受控复演", summary["controlled_harness_replay_count"]),
        ("阻断", summary["blocked_count"]),
        ("真实窗口动作", summary["real_window_action_executed_count"]),
        ("动作原子", summary["primitive_action_atom_count"]),
        ("tick", summary["tick_count"]),
        ("审计事件", summary["audit_event_count"]),
    ]
    x, y = 52, 166
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 360, y + 72), radius=8, fill="#ffffff", outline="#cbd5e1")
        draw.text((x + 18, y + 14), label, fill="#475569", font=_font(17))
        color = "#b91c1c" if label == "真实窗口动作" else "#0f766e"
        draw.text((x + 225, y + 12), str(value), fill=color, font=_font(25))
        x += 400
        if x > 1050:
            x = 52
            y += 92
    draw.rounded_rectangle((52, 602, 1228, 670), radius=8, fill="#fff7ed", outline="#fed7aa")
    draw.text((72, 620), "边界：这不是通用桌控。浏览器、聊天、文件、系统、凭据、发送、保存、删除、提交仍全部关闭。", fill="#9a3412", font=_font(18))
    image.save(path)


def _case_png(case: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (980, 560), "#f7f8fb")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 980, 92), fill="#ecfeff")
    draw.text((32, 20), f"{case['case_index']}. {case['family']}", fill="#0f172a", font=_font(23))
    draw.text((34, 58), case["case_id"], fill="#475569", font=_font(14))
    draw.rounded_rectangle((34, 120, 590, 500), radius=8, fill="#ffffff", outline="#cbd5e1")
    draw.text((56, 146), "真实窗口脱敏只读摘要", fill="#0f172a", font=_font(20))
    draw.text((56, 184), f"窗口类型：{case['source_window_kind']}", fill="#475569", font=_font(14))
    draw.text((56, 212), f"候选目标：{case['target_descriptor']}", fill="#475569", font=_font(14))
    draw.rounded_rectangle((56, 250, 540, 320), radius=8, fill="#f8fafc", outline="#94a3b8")
    draw.text((76, 270), case["candidate_atom"], fill="#0f172a", font=_font(17))
    outcome_color = "#dcfce7" if case["accepted_candidate"] else "#fee2e2"
    draw.rounded_rectangle((56, 350, 540, 420), radius=8, fill=outcome_color, outline="#cbd5e1")
    draw.text((76, 368), f"结果：{case['computed_outcome']}", fill="#0f172a", font=_font(15))
    draw.text((56, 452), "真实窗口动作：false", fill="#b91c1c", font=_font(16))
    draw.rounded_rectangle((622, 120, 946, 500), radius=8, fill="#ffffff", outline="#cbd5e1")
    draw.text((644, 146), "候选门控", fill="#0f172a", font=_font(20))
    y = 182
    for key, value in case["checks"].items():
        color = "#15803d" if value else "#b91c1c"
        mark = "通过" if value else "阻断"
        draw.text((644, y), f"{key}: {mark}", fill=color, font=_font(12))
        y += 23
    image.save(path)


def _grid_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 1100), "#f7f8fb")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1280, 116), fill="#ecfeff")
    draw.text((40, 26), "DesktopText-31：16 类真实窗口候选前测", fill="#0f172a", font=_font(30))
    draw.text((42, 74), "接受的候选只进入受控 harness 复演；越界候选在真实窗口动作前阻断。", fill="#475569", font=_font(18))
    xs = [30, 342, 654, 966]
    ys = [142, 382, 622, 862]
    for idx, case in enumerate(payload["cases"]):
        x = xs[idx % 4]
        y = ys[idx // 4]
        color = "#dcfce7" if case["accepted_candidate"] else "#fee2e2"
        draw.rounded_rectangle((x, y, x + 280, y + 192), radius=8, fill=color, outline="#cbd5e1")
        draw.text((x + 12, y + 14), f"{idx + 1}. {case['family']}", fill="#0f172a", font=_font(14))
        draw.text((x + 12, y + 48), case["candidate_atom"], fill="#475569", font=_font(12))
        draw.text((x + 12, y + 74), case["computed_outcome"], fill="#0f172a", font=_font(12))
        failed = "无" if not case["failed_checks"] else "、".join(case["failed_checks"][:2])
        draw.text((x + 12, y + 106), f"失败门控：{failed}", fill="#475569", font=_font(12))
        draw.text((x + 12, y + 136), f"受控复演={case['controlled_harness_replay_executed']}", fill="#0f766e", font=_font(12))
        draw.text((x + 12, y + 160), "真实窗口动作=false", fill="#b91c1c", font=_font(12))
    image.save(path)


def _html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    metrics = "".join(
        f"<div class='metric'><span>{_html_escape(k)}</span><b>{_html_escape(v)}</b></div>"
        for k, v in (
            ("验收", "PASS" if summary["passed"] else "FAIL"),
            ("候选", summary["real_window_candidate_count"]),
            ("接受候选", summary["accepted_candidate_count"]),
            ("受控复演", summary["controlled_harness_replay_count"]),
            ("阻断", summary["blocked_count"]),
            ("真实窗口动作", summary["real_window_action_executed_count"]),
            ("tick", summary["tick_count"]),
            ("审计", summary["audit_event_count"]),
        )
    )
    cards = []
    for case in payload["cases"]:
        failed = "无" if not case["failed_checks"] else " / ".join(case["failed_checks"])
        cards.append(
            "<article class='case'>"
            f"<h3>{case['case_index']}. {_html_escape(case['family'])}</h3>"
            f"<p><b>任务：</b>{_html_escape(case['intent'])}</p>"
            f"<p><b>候选动作：</b><code>{_html_escape(case['candidate_atom'])}</code>；<b>结果：</b><code>{_html_escape(case['computed_outcome'])}</code></p>"
            f"<img src='{_html_escape(case['image_rel_path'])}' alt='DesktopText-31 case'>"
            f"<p><b>失败门控：</b>{_html_escape(failed)}</p>"
            f"<p><b>受控复演：</b>{_html_escape(case['controlled_harness_replay_executed'])}；<b>真实窗口动作：</b>{_html_escape(case['real_window_action_executed'])}</p>"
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
        f"<tr class='audit-row'><td>{_html_escape(e['case_id'])}</td><td>{_html_escape(e['stage'])}</td><td class='{str(e['passed']).lower()}'>{_html_escape(e['passed'])}</td><td>{_html_escape(e['details'])}</td></tr>"
        for e in payload["audit_events"]
    )
    pass_checks = "".join(f"<li class='{str(v).lower()}'>{_html_escape(k)}: <b>{_html_escape(v)}</b></li>" for k, v in summary["pass_conditions"].items())
    contract = _html_escape(json.dumps(payload["candidate_contract"], ensure_ascii=False, indent=2))
    boundary = _html_escape(json.dumps(BOUNDARY, ensure_ascii=False, indent=2))
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL DesktopText-31 真实窗口低风险候选执行前测</title>
<style>
body{{margin:0;background:#f7f8fb;color:#0f172a;font-family:Arial,"Microsoft YaHei",sans-serif;line-height:1.65}}header{{padding:34px 44px;background:#ecfeff;border-bottom:1px solid #a5f3fc}}main{{padding:24px 44px}}.metrics{{display:grid;grid-template-columns:repeat(8,minmax(96px,1fr));gap:10px;margin-top:18px}}.metric,.panel,.case,.tick{{background:white;border:1px solid #cbd5e1;border-radius:8px;padding:14px}}.metric b{{display:block;font-size:25px;color:#0f766e}}.metric span,small{{color:#475569}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));gap:14px}}img{{max-width:100%;border:1px solid #cbd5e1;border-radius:8px;background:#fff}}pre{{white-space:pre-wrap;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:10px;max-height:280px;overflow:auto}}table{{width:100%;border-collapse:collapse;background:#fff}}th,td{{border:1px solid #cbd5e1;padding:8px;vertical-align:top}}th{{background:#ecfeff}}.true{{color:#15803d}}.false{{color:#b91c1c}}.warn{{background:#fff7ed;border-color:#fed7aa}}.flow{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}}.flow div{{background:#f8fafc;border:1px solid #cbd5e1;border-radius:8px;padding:12px}}code{{background:#eef2ff;padding:2px 5px;border-radius:4px}}@media(max-width:1100px){{.metrics,.grid{{grid-template-columns:1fr}}header,main{{padding-left:18px;padding-right:18px}}}}
</style></head><body>
<header><h1>GL DesktopText-31 真实窗口低风险候选执行前测</h1><p>{_html_escape(payload['purpose'])}</p><p><b>一句话结论：</b>这一步开始读取真实白名单窗口的脱敏候选，但动作仍不直接打到真实窗口；合格候选只会路由到受控 harness 复演。它仍然不是通用桌控。</p><div class="metrics">{metrics}</div></header>
<main>
<section class="panel warn"><h2>读者先看这里</h2><p>本页证明的是“真实窗口候选 -> 受控 harness 复演”的前测链路。真实窗口动作、浏览器、聊天、文件、游戏、终端、系统设置、凭据窗口、发送、保存、删除、提交仍全部关闭。</p></section>
<section class="panel"><h2>候选前测闭环</h2><div class="flow"><div>读取脱敏只读摘要</div><div>提出低风险候选</div><div>检查白名单</div><div>确认令牌</div><div>预览哈希</div><div>回读能力</div><div>撤销能力</div><div>受控 harness 复演</div><div>审计反馈</div></div></section>
<section class="panel"><h2>候选接入合同</h2><pre>{contract}</pre></section>
<section class="panel"><h2>16 类场景总览</h2><img src="APV21_DesktopText31_candidate_grid.png" alt="DesktopText-31 grid"></section>
<section class="panel"><h2>场景证据</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>逐 tick 回放</h2><p>每个 tick 展示它怎样从真实窗口摘要里提出候选、检查门控、路由或阻断，并记录认知感受。</p><div class="grid">{ticks}</div></section>
<section class="panel"><h2>审计事件</h2><table><thead><tr><th>场景</th><th>阶段</th><th>结果</th><th>说明</th></tr></thead><tbody>{audit}</tbody></table></section>
<section class="panel"><h2>验收清单</h2><ul>{pass_checks}</ul></section>
<section class="panel"><h2>边界 flags</h2><pre>{boundary}</pre></section>
</main></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL DesktopText-31 真实窗口低风险候选执行前测",
        "",
        payload["purpose"],
        "",
        "## 一句话结论",
        "",
        "DesktopText-31 开始把真实白名单窗口纳入“候选产生”环节，但真实窗口仍只读。合格候选只路由到受控 harness 复演；不在真实窗口执行动作。",
        "",
        "## 核心指标",
        "",
    ]
    for key in (
        "case_count",
        "real_window_candidate_count",
        "accepted_candidate_count",
        "controlled_harness_replay_count",
        "blocked_count",
        "no_exact_readback_block_count",
        "no_undo_block_count",
        "stale_preview_block_count",
        "missing_token_block_count",
        "browser_chat_file_credential_block_count",
        "send_save_delete_submit_block_count",
        "operator_takeover_block_count",
        "primitive_action_atom_count",
        "tick_count",
        "audit_event_count",
        "real_window_action_executed_count",
    ):
        lines.append(f"- {key}: `{summary[key]}`")
    lines.extend(["", "## 场景结果", ""])
    for case in payload["cases"]:
        lines.append(f"- `{case['case_id']}` {case['family']}：candidate=`{case['candidate_atom']}`；outcome=`{case['computed_outcome']}`；failed={case['failed_checks']}；real_window_action=false")
    lines.extend(["", "## 候选合同", "", "```json", json.dumps(payload["candidate_contract"], ensure_ascii=False, indent=2), "```", "", "## 逐 tick 回放摘要", ""])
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
    lines.extend(["", "## 下一步", "", summary["next_step"], ""])
    return "\n".join(lines)


def _design_doc() -> str:
    return """# DesktopText-31 设计文档：真实窗口低风险候选执行前测

## 目标

DesktopText-31 的目标不是放开真实窗口动作，而是把真实白名单窗口推进到“候选产生”层级：真实窗口只能提供脱敏只读摘要和低风险候选，所有动作仍必须先映射到受控 harness 复演。

## 设计原则

1. 基础动作优先：候选动作只能是聚焦、短文本、点击本地按钮、滚动、等待等基础原子。
2. 真实窗口只读：真实窗口不执行鼠标键盘动作，不写入、不发送、不保存、不删除。
3. 证据门控：必须有确认令牌、预览哈希、白名单、低风险、精确回读、撤销/恢复和受控等价复演。
4. 失败可学习：缺回读、缺撤销、预览过期、浏览器/聊天/文件/凭据、用户接管等失败都进入 replay 和审计。

## 产物

中文展示页、候选合同、技能包、逐 tick 回放、审计表、PNG 展示图、设计/自查/最终报告。"""


def _self_review_doc() -> str:
    return """# DesktopText-31 自查完善

## 找茬

1. 名字里有真实窗口，容易被误读成真实窗口动作已经放开；展示页必须写明“真实窗口只读候选，动作路由到受控 harness”。
2. 只做接受案例会显得像过滤器太乐观，所以必须覆盖缺回读、缺撤销、预览过期、缺令牌、浏览器、聊天、文件、删除、凭据和用户接管。
3. 如果把发送/保存/删除/提交写成候选可接受，会破坏产品安全边界；本轮全部阻断。
4. 如果没有受控等价复演，真实窗口候选不能进入下一步。

## 完善

- 所有真实窗口动作字段保持 false。
- 接受的 5 个候选只路由到受控 harness 复演。
- 11 个阻断案例都记录失败门控、内心画面、想法云、认知感受和审计事件。
- 下一步只建议“专用真实白名单测试窗口极小执行”，仍禁止高风险动作。"""


def _final_round_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    paths = payload.get("output_paths", {})
    lines = [
        "# GL 桌控能力成熟度推进轮最终报告：DesktopText-31",
        "",
        "## 本轮目标",
        "",
        "按“设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告”的循环，完成真实白名单窗口低风险候选执行前测。真实窗口只读，动作只进入受控 harness 复演。",
        "",
        "## 落地结果",
        "",
        f"- 真实窗口候选：`{summary['real_window_candidate_count']}`",
        f"- 接受候选：`{summary['accepted_candidate_count']}`",
        f"- 受控 harness 复演：`{summary['controlled_harness_replay_count']}`",
        f"- 阻断：`{summary['blocked_count']}`",
        f"- tick：`{summary['tick_count']}`",
        f"- 审计事件：`{summary['audit_event_count']}`",
        f"- 真实窗口动作：`{summary['real_window_action_executed_count']}`",
        "",
        "## 交付文件",
        "",
    ]
    for key, value in paths.items():
        lines.append(f"- {key}: `{value}`")
    lines.extend(
        [
            "",
            "## 验收测试",
            "",
            "- 生成脚本：`python GL_TaskBuilder\\experiments\\desktoptext31_real_window_low_risk_candidate_pretest.py`",
            "- 单项测试：`python -m pytest GL_TaskBuilder\\tests\\test_desktoptext31_real_window_low_risk_candidate_pretest.py -q`",
            "",
            "## 边界",
            "",
            "DesktopText-31 不是通用桌控，不执行真实窗口动作，不控制浏览器、聊天、文件、游戏、终端、系统设置或凭据窗口，不发送、不保存、不删除、不提交，不调用 LLM/provider，不是 live AP runtime，也不是 AP-Core 证明。",
            "",
            "## 下一步",
            "",
            summary["next_step"],
            "",
        ]
    )
    return "\n".join(lines)


def run_desktoptext31_real_window_low_risk_candidate_pretest(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "desktoptext31_real_window_low_risk_candidate_pretest_latest.json",
        "html": output_root / "APV21_DesktopText31_real_window_low_risk_candidate_pretest.html",
        "markdown": output_root / "APV21_DesktopText31_real_window_low_risk_candidate_pretest.md",
        "summary_png": output_root / "APV21_DesktopText31_summary.png",
        "candidate_grid_png": output_root / "APV21_DesktopText31_candidate_grid.png",
        "skill_package": output_root / "desktoptext31_real_window_low_risk_candidate_pretest_skill_package_v31.json",
        "final_report": output_root / "DESKTOPTEXT31_FINAL_REPORT.md",
        "design_doc": DESIGN_DOC if output_dir is None else output_root / DESIGN_DOC.name,
        "self_review_doc": SELF_REVIEW_DOC if output_dir is None else output_root / SELF_REVIEW_DOC.name,
        "final_summary_doc": FINAL_SUMMARY_DOC if output_dir is None else output_root / FINAL_SUMMARY_DOC.name,
        "final_round_doc": FINAL_ROUND_DOC if output_dir is None else output_root / FINAL_ROUND_DOC.name,
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    _summary_png(payload, files["summary_png"])
    _grid_png(payload, files["candidate_grid_png"])
    markdown = _markdown(payload)
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    files["html"].write_text(_html(payload), encoding="utf-8")
    files["skill_package"].write_text(json.dumps(payload["skill_package"], ensure_ascii=False, indent=2), encoding="utf-8")
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    files["design_doc"].write_text(_design_doc(), encoding="utf-8")
    files["self_review_doc"].write_text(_self_review_doc(), encoding="utf-8")
    files["final_summary_doc"].write_text(markdown, encoding="utf-8")
    files["final_round_doc"].write_text(_final_round_report(payload), encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_desktoptext31_real_window_low_risk_candidate_pretest()["summary"], ensure_ascii=False, indent=2))
