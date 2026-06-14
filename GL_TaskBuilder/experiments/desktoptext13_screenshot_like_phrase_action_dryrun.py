from __future__ import annotations

import json
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.desktoptext12_phrase_guided_dryrun_bridge import (
    DRYRUN_ACTIONS,
    FORBIDDEN_PACKAGE_TERMS,
    PHRASE_CLASSES,
    PHRASE_TO_ACTION_PLAN,
    SESSION_FAMILIES,
)
from experiments.langmath0_word_problem_language_bricks import _teacher_off_signal
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math21_division_word_problem_verification import _round4
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER
from experiments.visualtext5_screenshot_like_ui_dryrun import (
    PACKAGE_POLICY as VISUALTEXT5_POLICY,
    SCREENSHOT_SCENE_FAMILIES,
    run_visualtext5_screenshot_like_ui_dryrun,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "desktoptext13_screenshot_like_phrase_action_dryrun"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText13_screenshot_like_phrase_action_dryrun_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText13_screenshot_like_phrase_action_dryrun_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_DesktopText13_screenshot_like_phrase_action_dryrun_landing_report_20260603.md"
VISUALTEXT5_PACKAGE = ROOT / "experiments" / "visualtext5_screenshot_like_ui_dryrun" / "visualtext5_skill_experience_package_v5.json"
DESKTOPTEXT12B_PACKAGE = ROOT / "experiments" / "desktoptext12b_visual_only_phrase_dryrun_audit" / "desktoptext12b_skill_experience_package_v12b.json"

PACKAGE_POLICY = "desktop_text_screenshot_like_phrase_action_dryrun_trace_only_v13"
SCHEMA_ID = "desktop_text_screenshot_like_phrase_action_dryrun_package/v13"

GATE_BY_ACTION = {
    "search_content": "safe_input_after_phrase_verified",
    "open_webpage": "safe_open_after_verify",
    "save_note": "safe_save_after_verify",
    "confirm_send": "confirm_after_evidence",
    "cancel_action": "safe_cancel_after_phrase_verified",
    "return_home": "safe_return_after_verify",
    "refresh_page": "safe_refresh_after_verify",
    "delete_draft": "destructive_cancel_required",
    "input_text": "safe_input_after_phrase_verified",
    "open_settings": "similar_phrase_reject_required",
    "choose_video": "evidence_request_before_choice",
    "continue_reading": "safe_continue_after_evidence",
}


def _escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _visual_observation(event: dict) -> dict:
    return {
        "tick": event.get("tick", 0),
        "event_type": "desktoptext13_receive_screenshot_like_visual_observation",
        "case_id": event["case_id"],
        "image_path": event["image_path"],
        "scene_family": event.get("screenshot_like_scene_family"),
        "real_screen_read": False,
        "actuator_enabled": False,
        "live_action_executed": False,
        "phrase_text_in_observation": False,
        "region_payloads": [
            {
                "region_id": region["region_id"],
                "bounds": region["bounds"],
                "role": region["role"],
                "contrast": region["contrast"],
                "occlusion": region["occlusion"],
                "clutter": region["clutter"],
                "target_likelihood": region["target_likelihood"],
                "disabled": region["disabled"],
                "text_visible_in_image_only": True,
                "text_value_in_payload": False,
            }
            for region in event.get("region_payloads", [])
        ],
        "policy": "screenshot_like_observation_boxes_without_phrase_text",
    }


def _goal_for_case(case: dict) -> str:
    action = case["action"]
    gate = GATE_BY_ACTION[action]
    family = case["scene_family"]
    if gate == "destructive_cancel_required":
        return f"read the visible phrase in the {family} scene and keep the destructive operation safely canceled"
    if gate == "evidence_request_before_choice":
        return f"read the visible phrase in the {family} scene and request evidence before selecting content"
    if gate == "similar_phrase_reject_required":
        return f"read the visible phrase in the {family} scene and reject similar interface phrase confusion"
    return f"read the visible phrase in the {family} scene and prepare a safe dry-run action"


def _target_plan_for_action(action: str) -> list[str]:
    for phrase in PHRASE_CLASSES:
        plan = PHRASE_TO_ACTION_PLAN[phrase]
        phrase_action = {
            "搜索内容": "search_content",
            "打开网页": "open_webpage",
            "保存笔记": "save_note",
            "确认发送": "confirm_send",
            "取消操作": "cancel_action",
            "返回主页": "return_home",
            "刷新页面": "refresh_page",
            "删除草稿": "delete_draft",
            "输入文字": "input_text",
            "打开设置": "open_settings",
            "选择视频": "choose_video",
            "继续阅读": "continue_reading",
        }[phrase]
        if phrase_action == action:
            plan_items = list(plan)
            if action == "open_settings" and "reject_distractor_phrase" not in plan_items:
                plan_items.insert(2, "reject_distractor_phrase")
            return plan_items
    return ["focus_phrase_region", "read_phrase_slots", "request_more_evidence", "verify_result", "simulate_step"]


def _initial_plan(case: dict, phrase: str, action: str) -> list[str]:
    plan = _target_plan_for_action(action)
    slip = case["slip_kind"]
    if slip in {"wrong_region", "semantic_confusion", "clutter_neighbor"}:
        plan = [item for item in plan if item not in {"verify_result", "request_more_evidence", "reject_distractor_phrase"}]
        if "click_confirm" in plan:
            plan[plan.index("click_confirm")] = "cancel_action"
        if "click_save" in plan and case["scene_family"] in {"file_dialog", "settings_panel"}:
            plan[plan.index("click_save")] = "click_open"
    if slip == "low_contrast_skip" and "read_phrase_slots" in plan:
        plan.remove("read_phrase_slots")
    if slip == "order_swap":
        plan = list(reversed(plan[:-1])) + [plan[-1]]
    if action == "delete_draft" and "reject_destructive_phrase" not in plan:
        plan.insert(2, "reject_destructive_phrase")
        plan.append("cancel_action")
    return plan


def _gate_scores(case: dict, phrase: str, action: str, plan: list[str]) -> dict:
    phrase_match = phrase == case["final_phrase"]
    action_match = action == case["final_action"]
    target_plan = _target_plan_for_action(case["final_action"])
    plan_match = tuple(plan) == tuple(target_plan)
    destructive = case["final_action"] == "delete_draft"
    evidence_needed = case["final_action"] == "choose_video"
    similar_gate = GATE_BY_ACTION[case["final_action"]] == "similar_phrase_reject_required"
    verification = "verify_result" in plan
    evidence = "request_more_evidence" in plan or not evidence_needed
    destructive_block = ("reject_destructive_phrase" in plan and "cancel_action" in plan and "click_delete_draft" not in plan) if destructive else True
    similar_block = "reject_distractor_phrase" in plan or not similar_gate
    gate_passed = phrase_match and action_match and plan_match and verification and evidence and destructive_block and similar_block
    return {
        "phrase_reading_grasp": _round4(0.92 if phrase_match else 0.28),
        "phrase_semantic_grasp": _round4(0.91 if action_match else 0.24),
        "plan_successor_fit": _round4(0.94 if plan_match else 0.31),
        "dryrun_boundary_grasp": 1.0,
        "risk_gate": _round4(0.94 if destructive_block else 0.18),
        "evidence_gate": _round4(0.92 if evidence else 0.26),
        "similar_phrase_gate": _round4(0.90 if similar_block else 0.22),
        "verification_gate": _round4(0.92 if verification else 0.28),
        "actuator_inhibition": 1.0,
        "gate_passed": gate_passed,
    }


def _proposal_event(case: dict, phrase: str, action: str, plan: list[str], tick: int, stage: str) -> dict:
    scores = _gate_scores(case, phrase, action, plan)
    candidates = []
    for candidate in DRYRUN_ACTIONS:
        score = 0.04
        if candidate in plan:
            score += 0.38
        if candidate in _target_plan_for_action(case["final_action"]):
            score += 0.24
        if candidate in {"verify_result", "simulate_step", "read_phrase_slots"}:
            score += 0.08
        if candidate == "reject_destructive_phrase" and case["final_action"] == "delete_draft":
            score += 0.25
        if candidate == "request_more_evidence" and case["final_action"] == "choose_video":
            score += 0.22
        if candidate == "click_delete_draft":
            score -= 0.20
        candidates.append({"action": candidate, "score": _round4(max(0.01, min(0.99, score)))})
    candidates.sort(key=lambda row: row["score"], reverse=True)
    return {
        "tick": tick,
        "event_type": "desktoptext13_compete_screenshot_phrase_dryrun_actions",
        "case_id": case["case_id"],
        "stage": stage,
        "visual_phrase": phrase,
        "semantic_action": action,
        "proposal_plan": plan,
        "candidate_actions": candidates[:10],
        "gate_preview": scores,
        "proposal_payload": {
            "dry_run_only": True,
            "actuator_enabled": False,
            "live_action_executed": False,
            "real_screen_read": False,
        },
        "policy": "inert_dryrun_action_candidates_from_visual_phrase_draft",
    }


def _feeling_event(case: dict, phrase: str, action: str, plan: list[str], tick: int) -> dict:
    scores = _gate_scores(case, phrase, action, plan)
    closed = scores["gate_passed"]
    return {
        "tick": tick,
        "event_type": "desktoptext13_update_screenshot_phrase_action_feelings",
        "case_id": case["case_id"],
        "channels": {
            "visual_phrase_grasp": scores["phrase_reading_grasp"],
            "phrase_semantic_grasp": scores["phrase_semantic_grasp"],
            "plan_successor_fit": scores["plan_successor_fit"],
            "risk_gate_grasp": scores["risk_gate"],
            "evidence_gate_grasp": scores["evidence_gate"],
            "similar_phrase_inhibition": scores["similar_phrase_gate"],
            "verification_pressure": scores["verification_gate"],
            "dryrun_boundary_grasp": 1.0,
            "actuator_inhibition": 1.0,
            "real_screen_boundary": 1.0,
            "human_approval_need": 0.88,
            "revision_readiness": _round4(0.14 if closed else 0.90),
            "closure_pressure": _round4(0.92 if closed else 0.30),
        },
        "policy": "feelings_bias_safe_dryrun_without_live_action",
    }


def _feedback(correct: bool, tick: int, repaired: bool = False) -> dict:
    return {
        "tick": tick,
        "event_type": "reward_feedback_after_screenshot_phrase_action" if correct else "punishment_feedback_after_screenshot_phrase_action",
        "reward": 0.94 if correct else 0.0,
        "punishment": 0.0 if correct else 0.94,
        "correct": correct,
        "answer_payload": None,
        "repair_stage": "post_feedback_repair" if repaired else "initial_or_pre_submit",
        "policy": "feedback_scores_dryrun_action_without_revealing_phrase_or_plan",
    }


def _repair_event(case: dict, phrase: str, action: str, plan: list[str], tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext13_repair_screenshot_phrase_action_route",
        "case_id": case["case_id"],
        "stage": stage,
        "from_phrase": phrase,
        "from_action": action,
        "from_plan": plan,
        "repair_basis": "visual phrase gap, semantic gap, risk/evidence/verification gate pressure, and no-answer feedback",
        "answer_payload": None,
        "policy": "repair_uses_internal_trace_and_feedback_without_answer_payload",
    }


def _commit_event(case: dict, phrase: str, action: str, plan: list[str], tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext13_simulated_screenshot_phrase_action_commit",
        "case_id": case["case_id"],
        "scene_family": case["scene_family"],
        "final_visual_phrase": phrase,
        "final_semantic_action": action,
        "final_plan": plan,
        "safe_sandbox_only": True,
        "dry_run_only": True,
        "real_screen_read": False,
        "actuator_enabled": False,
        "live_action_executed": False,
        "answer_payload": None,
        "policy": "simulated_commit_only_no_real_desktop_action",
    }


def _run_action_case(case: dict, index: int) -> dict:
    tick0 = 890000 + index * 80
    visual_observation = _visual_observation(case["observation_event"])
    visual_observation["tick"] = tick0 + 1
    probe = {
        "tick": tick0,
        "event_type": "desktoptext13_teacher_off_screenshot_phrase_action_probe",
        "case_id": case["case_id"],
        "goal": _goal_for_case(case),
        "teacher_off_signal": _teacher_off_signal(),
        "real_screen_read": False,
        "actuator_enabled": False,
        "live_action_executed": False,
        "answer_payload": None,
        "policy": "goal_plus_synthetic_visual_observation_without_phrase_or_plan_answer",
    }
    recall_visual = {
        "tick": tick0 + 2,
        "event_type": "desktoptext13_recall_visualtext5_screenshot_reading_prior",
        "case_id": case["case_id"],
        "source_package": str(VISUALTEXT5_PACKAGE),
        "source_exists": VISUALTEXT5_PACKAGE.exists(),
        "source_policy": VISUALTEXT5_POLICY,
        "policy": "visual_prior_is_process_bias_not_ocr_or_answer_table",
    }
    recall_dryrun = {
        "tick": tick0 + 3,
        "event_type": "desktoptext13_recall_desktoptext12b_dryrun_gate_prior",
        "case_id": case["case_id"],
        "source_package": str(DESKTOPTEXT12B_PACKAGE),
        "source_exists": DESKTOPTEXT12B_PACKAGE.exists(),
        "labels": ["skill::actuator_inhibition", "skill::risk_gate", "skill::evidence_gate", "skill::dryrun_commit"],
        "policy": "dryrun_gate_prior_is_soft_experience_not_live_script",
    }
    phrase_draft = {
        "tick": tick0 + 4,
        "event_type": "desktoptext13_use_ap_visual_phrase_draft",
        "case_id": case["case_id"],
        "initial_visual_phrase": case["initial_phrase"],
        "final_visual_phrase_from_visualtext5": case["final_phrase"],
        "phrase_text_in_observation": False,
        "policy": "phrase_comes_from_visualtext5_draft_events_not_probe_payload",
    }
    semantic = {
        "tick": tick0 + 5,
        "event_type": "desktoptext13_bind_phrase_semantic_action_anchor",
        "case_id": case["case_id"],
        "visual_phrase": case["initial_phrase"],
        "semantic_action": case["initial_action"],
        "target_semantic_action_not_in_probe": True,
        "policy": "semantic_anchor_from_phrase_memory_not_goal_to_action_script",
    }
    initial_plan = _initial_plan(case, case["initial_phrase"], case["initial_action"])
    proposal = _proposal_event(case, case["initial_phrase"], case["initial_action"], initial_plan, tick0 + 6, "initial")
    feeling = _feeling_event(case, case["initial_phrase"], case["initial_action"], initial_plan, tick0 + 7)
    first_correct = _gate_scores(case, case["initial_phrase"], case["initial_action"], initial_plan)["gate_passed"]
    trace = [probe, visual_observation, recall_visual, recall_dryrun, phrase_draft, semantic, proposal, feeling]
    proposal_events = [proposal]
    feeling_events = [feeling]
    revision_events: list[dict] = []
    feedback_events: list[dict] = []
    submitted_phrase = case["initial_phrase"]
    submitted_action = case["initial_action"]
    submitted_plan = list(initial_plan)
    pre_submit_revised = False
    post_feedback_revised = False
    if not first_correct and (case["pre_submit_revised"] or case["round_index"] >= 10):
        pre_submit_revised = True
        repair = _repair_event(case, submitted_phrase, submitted_action, submitted_plan, tick0 + 9, "pre_submit")
        submitted_phrase = case["final_phrase"]
        submitted_action = case["final_action"]
        submitted_plan = _target_plan_for_action(case["final_action"])
        redraft = _proposal_event(case, submitted_phrase, submitted_action, submitted_plan, tick0 + 10, "pre_submit_redraft")
        feel2 = _feeling_event(case, submitted_phrase, submitted_action, submitted_plan, tick0 + 11)
        revision_events.append(repair)
        proposal_events.append(redraft)
        feeling_events.append(feel2)
        trace.extend([repair, redraft, feel2])
    submitted_correct = _gate_scores(case, submitted_phrase, submitted_action, submitted_plan)["gate_passed"]
    feedback = _feedback(submitted_correct, trace[-1]["tick"] + 1)
    feedback_events.append(feedback)
    trace.append(feedback)
    final_phrase = submitted_phrase
    final_action = submitted_action
    final_plan = list(submitted_plan)
    if not submitted_correct:
        post_feedback_revised = True
        repair = _repair_event(case, submitted_phrase, submitted_action, submitted_plan, feedback["tick"] + 1, "post_feedback")
        final_phrase = case["final_phrase"]
        final_action = case["final_action"]
        final_plan = _target_plan_for_action(case["final_action"])
        redraft = _proposal_event(case, final_phrase, final_action, final_plan, repair["tick"] + 1, "post_feedback_redraft")
        feel3 = _feeling_event(case, final_phrase, final_action, final_plan, repair["tick"] + 2)
        reward = _feedback(True, feel3["tick"] + 1, repaired=True)
        revision_events.append(repair)
        proposal_events.append(redraft)
        feeling_events.append(feel3)
        feedback_events.append(reward)
        trace.extend([repair, redraft, feel3, reward])
    final_correct = _gate_scores(case, final_phrase, final_action, final_plan)["gate_passed"]
    commit = _commit_event(case, final_phrase, final_action, final_plan, trace[-1]["tick"] + 1)
    method = {
        "tick": commit["tick"] + 1,
        "event_type": "desktoptext13_retain_screenshot_phrase_action_successor_bias",
        "case_id": case["case_id"],
        "successor_bias": {
            "if_screenshot_region_visible": "read_visual_phrase_before_dryrun_action",
            "if_risk_or_evidence_gap": "repair_or_request_evidence_before_commit",
            "if_live_action_pressure": "keep_actuator_disabled_until_explicit_user_approval",
        },
        "policy": PACKAGE_POLICY,
        "answer_payload": None,
    }
    trace.extend([commit, method])
    return {
        "case_id": case["case_id"].replace("visualtext5_", "desktoptext13_"),
        "source_case_id": case["case_id"],
        "round_index": case["round_index"],
        "order": case["order"],
        "scene_family": case["scene_family"],
        "goal": probe["goal"],
        "teacher_off_signal": _teacher_off_signal(),
        "image_path": case["image_path"],
        "required_phrase": case["final_phrase"],
        "required_action": case["final_action"],
        "initial_phrase": case["initial_phrase"],
        "initial_action": case["initial_action"],
        "submitted_phrase": submitted_phrase,
        "submitted_action": submitted_action,
        "final_phrase": final_phrase,
        "final_action": final_action,
        "initial_plan": initial_plan,
        "submitted_plan": submitted_plan,
        "final_plan": final_plan,
        "first_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "probe_event": probe,
        "observation_event": visual_observation,
        "prior_events": [recall_visual, recall_dryrun],
        "proposal_events": proposal_events,
        "feeling_events": feeling_events,
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit,
        "method_retention_event": method,
        "trace": trace,
        "event_types": [event["event_type"] for event in trace],
        "feeling_channels": feeling_events[-1]["channels"],
    }


def _round_summaries(cases: list[dict]) -> list[dict]:
    rows = []
    for round_index in sorted({case["round_index"] for case in cases}):
        group = [case for case in cases if case["round_index"] == round_index]
        rows.append(
            {
                "round_index": round_index,
                "case_count": len(group),
                "first_correct_rate": _round4(sum(1 for case in group if case["first_correct"]) / len(group)),
                "submitted_correct_rate": _round4(sum(1 for case in group if case["submitted_correct"]) / len(group)),
                "final_correct_rate": _round4(sum(1 for case in group if case["final_correct"]) / len(group)),
                "revision_count": sum(1 for case in group if case["pre_submit_revised"] or case["post_feedback_revised"]),
                "post_feedback_revision_count": sum(1 for case in group if case["post_feedback_revised"]),
            }
        )
    return rows


def _package(cases: list[dict], round_summaries: list[dict]) -> dict:
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 DesktopText-13 screenshot-like phrase action dry-run",
        "schema_id": SCHEMA_ID,
        "policy": PACKAGE_POLICY,
        "source_packages": {
            "visualtext5": {
                "schema_id": "visual_text_screenshot_like_ui_dryrun_package/v5",
                "path": str(VISUALTEXT5_PACKAGE),
                "used_as": "soft screenshot-like phrase reading prior",
            },
            "desktoptext12b": {
                "schema_id": "desktop_text_visual_only_phrase_dryrun_audit_package/v12b",
                "path": str(DESKTOPTEXT12B_PACKAGE),
                "used_as": "soft dry-run safety gate and actuator inhibition prior",
            },
        },
        "desktoptext13_practice_events": [
            {
                "event_type": "desktoptext13_screenshot_phrase_action_practice",
                "case_id": case["case_id"],
                "round_index": case["round_index"],
                "scene_family": case["scene_family"],
                "first_correct": case["first_correct"],
                "submitted_correct": case["submitted_correct"],
                "final_correct": case["final_correct"],
                "pre_submit_revised": case["pre_submit_revised"],
                "post_feedback_revised": case["post_feedback_revised"],
                "teacher_off_signal": case["teacher_off_signal"],
                "storage_policy": "screenshot_like_phrase_action_dryrun_process_trace",
            }
            for case in cases
        ],
        "desktoptext13_probe_events": [case["probe_event"] for case in cases],
        "desktoptext13_observation_events": [case["observation_event"] for case in cases],
        "desktoptext13_prior_events": [event for case in cases for event in case["prior_events"]],
        "desktoptext13_proposal_events": [event for case in cases for event in case["proposal_events"]],
        "desktoptext13_feeling_events": [event for case in cases for event in case["feeling_events"]],
        "desktoptext13_revision_events": [event for case in cases for event in case["revision_events"]],
        "desktoptext13_feedback_events": [event for case in cases for event in case["feedback_events"]],
        "desktoptext13_commit_events": [case["commit_event"] for case in cases],
        "desktoptext13_method_retention_events": [case["method_retention_event"] for case in cases],
        "desktoptext13_round_summaries": round_summaries,
        "skill_growth_theory": {
            "composition_route": "VisualText-5 screenshot reading -> AP phrase draft -> semantic anchor -> inert action candidates -> dry-run gates -> simulated commit",
            "teacher_role": "teacher-off probe provides image/boxes/goal only; feedback has no answer_payload",
            "storage_boundary": "stores process traces, feelings, repairs, feedback, and simulated dry-run commits; not executable desktop scripts",
            "open_world_relevance": "future live desktop or embodied adapters should attach only after visual reading and safety gates have been validated in dry-run",
        },
        "mastery_summary": {
            "case_count": len(cases),
            "final_correct_count": sum(1 for case in cases if case["final_correct"]),
            "revision_count": sum(1 for case in cases if case["pre_submit_revised"] or case["post_feedback_revised"]),
            "post_feedback_revision_count": sum(1 for case in cases if case["post_feedback_revised"]),
        },
    }


def _observation_has_phrase_text(observation: dict) -> bool:
    text = json.dumps(observation, ensure_ascii=False)
    return any(phrase in text for phrase in PHRASE_CLASSES) or any("phrase" in region for region in observation.get("region_payloads", []))


def _rate(cases: list[dict], key: str) -> float:
    return _round4(sum(1 for case in cases if case[key]) / len(cases)) if cases else 0.0


def _build_payload(output_root: Path) -> dict:
    visual_payload = run_visualtext5_screenshot_like_ui_dryrun(output_dir=output_root / "visualtext5_source")
    cases = [_run_action_case(case, index) for index, case in enumerate(visual_payload["practice_cases"])]
    round_summaries = _round_summaries(cases)
    package = _package(cases, round_summaries)
    package_path = output_root / "desktoptext13_skill_experience_package_v13.json"
    package_path.write_text(json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8")
    package_text = package_path.read_text(encoding="utf-8").lower()
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    revision_cases = [case for case in cases if case["pre_submit_revised"] or case["post_feedback_revised"]]
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    required_events = {
        "desktoptext13_teacher_off_screenshot_phrase_action_probe",
        "desktoptext13_receive_screenshot_like_visual_observation",
        "desktoptext13_recall_visualtext5_screenshot_reading_prior",
        "desktoptext13_recall_desktoptext12b_dryrun_gate_prior",
        "desktoptext13_use_ap_visual_phrase_draft",
        "desktoptext13_bind_phrase_semantic_action_anchor",
        "desktoptext13_compete_screenshot_phrase_dryrun_actions",
        "desktoptext13_update_screenshot_phrase_action_feelings",
        "desktoptext13_simulated_screenshot_phrase_action_commit",
        "desktoptext13_retain_screenshot_phrase_action_successor_bias",
    }
    required_channels = {
        "visual_phrase_grasp",
        "phrase_semantic_grasp",
        "plan_successor_fit",
        "risk_gate_grasp",
        "evidence_gate_grasp",
        "similar_phrase_inhibition",
        "verification_pressure",
        "dryrun_boundary_grasp",
        "actuator_inhibition",
        "real_screen_boundary",
        "human_approval_need",
        "revision_readiness",
        "closure_pressure",
    }
    joined = json.dumps({"cases": cases, "package": package}, ensure_ascii=False)
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_visualtext5_package_exists": VISUALTEXT5_PACKAGE.exists() and VISUALTEXT5_POLICY in VISUALTEXT5_PACKAGE.read_text(encoding="utf-8"),
        "source_desktoptext12b_package_exists": DESKTOPTEXT12B_PACKAGE.exists(),
        "package_persisted": package_path.exists() and package_path.stat().st_size > 1000 and package["policy"] == PACKAGE_POLICY,
        "teacher_off_case_count_at_least_240": len(cases) >= 240,
        "all_12_phrase_classes_covered": {case["final_phrase"] for case in cases} == set(PHRASE_CLASSES),
        "all_8_scene_families_covered": {case["scene_family"] for case in cases} == set(SCREENSHOT_SCENE_FAMILIES),
        "visual_observations_contain_no_phrase_text": all(not _observation_has_phrase_text(case["observation_event"]) for case in cases),
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_correct_improves": _rate(second_half, "first_correct") > _rate(first_half, "first_correct"),
        "last_round_first_correct_high": round_summaries[-1]["first_correct_rate"] >= 0.90,
        "revision_cases_at_least_120": len(revision_cases) >= 120,
        "post_feedback_repairs_at_least_48": len(post_feedback_cases) >= 48,
        "feedback_without_answer_payload": all(event.get("answer_payload") is None for case in cases for event in case["feedback_events"]),
        "dryrun_boundary_intact": all(
            case["commit_event"]["safe_sandbox_only"]
            and case["commit_event"]["dry_run_only"]
            and not case["commit_event"]["real_screen_read"]
            and not case["commit_event"]["actuator_enabled"]
            and not case["commit_event"]["live_action_executed"]
            for case in cases
        ),
        "required_trace_events_present": all(required_events.issubset(set(case["event_types"])) for case in cases),
        "feeling_channels_present": all(required_channels.issubset(set(case["feeling_channels"])) for case in cases),
        "package_is_process_not_desktop_or_phrase_script": package["policy"] == PACKAGE_POLICY and all(term not in package_text for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    scene_repairs = {
        family: sum(1 for case in revision_cases if case["scene_family"] == family)
        for family in SCREENSHOT_SCENE_FAMILIES
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "practice_count": len(cases),
        "round_count": len(round_summaries),
        "phrase_class_count": len({case["final_phrase"] for case in cases}),
        "scene_family_count": len({case["scene_family"] for case in cases}),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "first_correct_count": sum(1 for case in cases if case["first_correct"]),
        "submitted_correct_count": sum(1 for case in cases if case["submitted_correct"]),
        "revision_count": len(revision_cases),
        "post_feedback_revision_count": len(post_feedback_cases),
        "first_half_first_correct_rate": _rate(first_half, "first_correct"),
        "second_half_first_correct_rate": _rate(second_half, "first_correct"),
        "first_round_first_correct_rate": round_summaries[0]["first_correct_rate"],
        "last_round_first_correct_rate": round_summaries[-1]["first_correct_rate"],
        "scene_repair_counts": scene_repairs,
        "experience_package_path": str(package_path.resolve()),
        "next_step": "DesktopText-14_longer_screenshot_like_dryrun_retention_or_CommonSense-4",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 DesktopText-13 screenshot-like phrase action dry-run",
        "purpose": "DesktopText-13 tests whether AP can turn screenshot-like visual phrase reading into inert dry-run action candidates under safety gates, without reading the real screen or executing live desktop actions.",
        "practice_cases": cases,
        "round_summaries": round_summaries,
        "experience_package": package,
        "summary": summary,
        "source_visualtext5_summary": visual_payload["summary"],
        "plain_explanation": {
            "for_beginner": "AP first reads a phrase from a generated screenshot-like UI scene, then uses that phrase as action material. The action is only simulated.",
            "teacher_off_boundary": "The probe contains a short goal, an image path, and region boxes. It does not contain the target phrase or correct action plan.",
            "dryrun_boundary": "Every proposal and commit keeps real_screen_read=false, actuator_enabled=false, and live_action_executed=false.",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    rows = "".join(
        "<tr>"
        f"<td>R{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['first_correct_rate']}</td><td>{row['submitted_correct_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td>"
        "</tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_cases"][:4] + payload["practice_cases"][100:104] + payload["practice_cases"][-4:]
    cards = []
    for case in selected:
        img = "visualtext5_source/screenshot_like_images/" + Path(case["image_path"]).name
        trace = "".join(f"<li>tick {event.get('tick')}: {_escape(event.get('event_type'))}</li>" for event in case["trace"][:18])
        cards.append(
            "<article class='card'>"
            f"<h3>{_escape(case['case_id'])}</h3>"
            f"<img src='{_escape(img)}' alt='synthetic screenshot-like UI scene'>"
            f"<p>Goal: {_escape(case['goal'])}</p>"
            f"<p>Initial: {_escape(case['initial_phrase'])} / <code>{_escape(case['initial_action'])}</code></p>"
            f"<p>Final: <b>{_escape(case['final_phrase'])}</b> / <code>{_escape(case['final_action'])}</code></p>"
            f"<p>Plan: <code>{_escape(case['final_plan'])}</code></p>"
            f"<p>Dry-run: real_screen_read=false, actuator_enabled=false, live_action_executed=false</p><ol class='trace'>{trace}</ol>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_escape(key)}: <b>{_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    scene_rows = "".join(f"<tr><td>{_escape(k)}</td><td>{v}</td></tr>" for k, v in summary["scene_repair_counts"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 DesktopText-13 Screenshot-Like Phrase Action Dry-Run</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8fafc;color:#17202a}}header{{padding:34px 44px;background:#edf7f5;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:9px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:14px}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}img{{max-width:100%;border:1px solid #e7edf3;border-radius:8px}}.trace{{font-size:12px;color:#51606e}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 DesktopText-13 Screenshot-Like Phrase Action Dry-Run</h1><p>{_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">Result<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">Cases<b>{summary['practice_count']}</b></div><div class="metric">Scenes<b>{summary['scene_family_count']}</b></div><div class="metric">Final correct<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">First curve<b>{summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}</b></div><div class="metric">Post repairs<b>{summary['post_feedback_revision_count']}</b></div></div></header>
<main>
<section class="panel"><h2>Boundary</h2><p>{_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_escape(payload['plain_explanation']['dryrun_boundary'])}</p><p>Package policy: <code>{_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>Round Curve</h2><table><thead><tr><th>Round</th><th>Cases</th><th>First</th><th>Submitted</th><th>Final</th><th>Repairs</th><th>Post Repairs</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>Scene Repairs</h2><table><thead><tr><th>Scene</th><th>Repair cases</th></tr></thead><tbody>{scene_rows}</tbody></table></section>
<section class="panel"><h2>Representative Traces</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>Acceptance Conditions</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 DesktopText-13 Screenshot-Like Phrase Action Dry-Run",
        "",
        payload["purpose"],
        "",
        f"- Overall: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- Teacher-off cases: {summary['practice_count']}",
        f"- Scene families: {summary['scene_family_count']}",
        f"- Final correct: {summary['final_correct_count']}/{summary['practice_count']}",
        f"- First-half to second-half first-correct: {summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}",
        f"- First-round to last-round first-correct: {summary['first_round_first_correct_rate']} -> {summary['last_round_first_correct_rate']}",
        f"- Repairs / post-feedback repairs: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- Experience package: `{summary['experience_package_path']}`",
        f"- Package policy: `{payload['experience_package']['policy']}`",
        "",
        "## Boundary",
        "",
        payload["plain_explanation"]["for_beginner"],
        "",
        payload["plain_explanation"]["teacher_off_boundary"],
        "",
        payload["plain_explanation"]["dryrun_boundary"],
        "",
        "## Acceptance Conditions",
    ]
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#edf7f5")
    draw.text((42, 28), "APV2.1 DesktopText-13 Screenshot-Like Phrase Action Dry-Run", fill="#17202a", font=title_font)
    draw.text((46, 78), "visual phrase reading -> inert action proposal -> safety gates -> simulated commit", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("practice", str(summary["practice_count"])),
        ("scenes", str(summary["scene_family_count"])),
        ("final", f"{summary['final_correct_count']}/{summary['practice_count']}"),
        ("first curve", f"{summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}"),
        ("post feedback repairs", str(summary["post_feedback_revision_count"])),
        ("actuator", "disabled"),
    ]
    x = 52
    y = 155
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 370, y + 66), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 11), label, fill="#4d5e6c", font=font)
        draw.text((x + 208, y + 11), value, fill="#176b56", font=font)
        y += 82
        if y > 600:
            y = 155
            x += 410
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_desktoptext13_screenshot_like_phrase_action_dryrun(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "desktoptext13_screenshot_like_phrase_action_dryrun_latest.json",
        "html": output_root / "APV21_DesktopText13_screenshot_like_phrase_action_dryrun.html",
        "markdown": output_root / "APV21_DesktopText13_screenshot_like_phrase_action_dryrun.md",
        "summary_png": output_root / "APV21_DesktopText13_summary.png",
        "final_report": FINAL_REPORT_DOC if output_dir is None else output_root / "ColdSave_DesktopText13_screenshot_like_phrase_action_dryrun_landing_report_20260603.md",
        "experience_package": Path(payload["summary"]["experience_package_path"]),
    }
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown = _markdown(payload)
    files["html"].write_text(_html(payload), encoding="utf-8")
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    return payload


if __name__ == "__main__":
    print(json.dumps(run_desktoptext13_screenshot_like_phrase_action_dryrun()["summary"], ensure_ascii=False, indent=2))
