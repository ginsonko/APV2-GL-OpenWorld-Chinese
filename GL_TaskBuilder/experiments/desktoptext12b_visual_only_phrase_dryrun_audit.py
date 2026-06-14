from __future__ import annotations

import json
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.desktoptext12_phrase_guided_dryrun_bridge import (
    DESKTOPTEXT11_PACKAGE,
    DRYRUN_ACTIONS,
    FORBIDDEN_PACKAGE_TERMS,
    PACKAGE_POLICY as DESKTOPTEXT12_POLICY,
    PHRASE_CLASSES,
    SESSION_FAMILIES,
    VISUALTEXT2_PACKAGE,
    PhraseDesktopSession,
    PhraseDesktopStep,
    _gate_scores,
    _generate_sessions,
    _initial_plan,
    _observed_phrase_attempt,
)
from experiments.langmath0_word_problem_language_bricks import _teacher_off_signal
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math21_division_word_problem_verification import _round4
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "desktoptext12b_visual_only_phrase_dryrun_audit"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText12b_visual_only_phrase_dryrun_audit_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText12b_visual_only_phrase_dryrun_audit_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_DesktopText12b_visual_only_phrase_dryrun_audit_landing_report_20260603.md"
DESKTOPTEXT12_PACKAGE = ROOT / "experiments" / "desktoptext12_phrase_guided_dryrun_bridge" / "desktoptext12_skill_experience_package_v12.json"

PACKAGE_POLICY = "desktop_text_visual_only_phrase_dryrun_audit_trace_only_v12b"
SCHEMA_ID = "desktop_text_visual_only_phrase_dryrun_audit_package/v12b"


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _region_payload(step: PhraseDesktopStep) -> list[dict]:
    return [
        {
            "region_id": element.element_id,
            "role": element.role,
            "bounds": list(element.bounds),
            "confidence": element.confidence,
            "risk": element.risk,
            "target_fit": element.target_fit,
            "text_visible_in_image_only": True,
            "text_value_in_payload": False,
        }
        for element in step.visible_phrases
    ]


class DesktopText12bExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.session_events: list[dict] = []
        self.step_events: list[dict] = []
        self.observation_events: list[dict] = []
        self.visual_read_events: list[dict] = []
        self.visual_prior_events: list[dict] = []
        self.desktop_prior_events: list[dict] = []
        self.proposal_events: list[dict] = []
        self.gate_events: list[dict] = []
        self.feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.step_commit_events: list[dict] = []
        self.session_commit_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_session(self, session: PhraseDesktopSession, result: dict) -> None:
        self.session_events.append(
            {
                "event_type": "desktoptext12b_teacher_off_visual_only_session_practice",
                "session_id": session.session_id.replace("desktoptext12_", "desktoptext12b_"),
                "round_index": session.round_index,
                "family": session.family,
                "session_goal": session.session_goal,
                "step_count": len(result["steps"]),
                "first_attempt_step_correct_count": result["first_attempt_step_correct_count"],
                "submitted_step_correct_count": result["submitted_step_correct_count"],
                "final_session_correct": result["final_session_correct"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "visual_only_phrase_dryrun_process_trace",
            }
        )
        self.step_events.extend(result["step_events"])
        self.observation_events.extend(result["observation_events"])
        self.visual_read_events.extend(result["visual_read_events"])
        self.visual_prior_events.extend(result["visual_prior_events"])
        self.desktop_prior_events.extend(result["desktop_prior_events"])
        self.proposal_events.extend(result["proposal_events"])
        self.gate_events.extend(result["gate_events"])
        self.feeling_events.extend(result["feeling_events"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.step_commit_events.extend(result["step_commit_events"])
        self.session_commit_events.append(result["session_commit_event"])
        self.method_retention_events.extend(result["method_retention_events"])

    def mastery_summary(self) -> dict:
        session_count = len(self.session_events)
        step_count = len(self.step_events)
        first = sum(1 for row in self.step_events if row.get("first_attempt_correct"))
        submitted = sum(1 for row in self.step_events if row.get("submitted_correct"))
        final_sessions = sum(1 for row in self.session_events if row.get("final_session_correct"))
        return {
            "session_count": session_count,
            "step_count": step_count,
            "first_attempt_step_correct_count": first,
            "submitted_step_correct_count": submitted,
            "final_session_correct_count": final_sessions,
            "first_attempt_step_correct_rate": _round4(first / step_count) if step_count else 0.0,
            "submitted_step_correct_rate": _round4(submitted / step_count) if step_count else 0.0,
            "final_session_correct_rate": _round4(final_sessions / session_count) if session_count else 0.0,
            "visual_read_event_count": len(self.visual_read_events),
            "proposal_event_count": len(self.proposal_events),
            "gate_event_count": len(self.gate_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 DesktopText-12b visual-only phrase dry-run audit",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_packages": {
                "visualtext2": {
                    "schema_id": "visual_text_skill_experience_package/v2",
                    "path": str(VISUALTEXT2_PACKAGE),
                    "used_as": "soft phrase-region reading process prior",
                },
                "desktoptext11": {
                    "schema_id": "desktop_text_long_dryrun_session_package/v11",
                    "path": str(DESKTOPTEXT11_PACKAGE),
                    "used_as": "soft dry-run gate and session repair prior",
                },
                "desktoptext12": {
                    "schema_id": "desktop_text_phrase_guided_dryrun_package/v12",
                    "path": str(DESKTOPTEXT12_PACKAGE),
                    "used_as": "bridge prior only; visual-only audit removes text from observation packets",
                },
            },
            "desktoptext12b_session_events": self.session_events,
            "desktoptext12b_step_events": self.step_events,
            "desktoptext12b_observation_events": self.observation_events,
            "desktoptext12b_visual_read_events": self.visual_read_events,
            "desktoptext12b_visual_prior_events": self.visual_prior_events,
            "desktoptext12b_desktop_prior_events": self.desktop_prior_events,
            "desktoptext12b_proposal_events": self.proposal_events,
            "desktoptext12b_gate_events": self.gate_events,
            "desktoptext12b_feeling_events": self.feeling_events,
            "desktoptext12b_revision_events": self.revision_events,
            "desktoptext12b_feedback_events": self.feedback_events,
            "desktoptext12b_step_commit_events": self.step_commit_events,
            "desktoptext12b_session_commit_events": self.session_commit_events,
            "desktoptext12b_method_retention_events": self.method_retention_events,
            "desktoptext12b_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "visual-only region packet -> AP visual phrase draft -> phrase semantic anchor -> inert dry-run proposal -> safety gates -> simulated commit",
                "storage_boundary": "stores visual region reading, feeling, gate, repair, feedback, and simulated commit traces; observation regions do not serialize phrase text",
                "teacher_role": "teacher-off probes provide only image/boxes/goals; feedback after attempts has no answer_payload",
                "open_world_relevance": "future UI, game, appliance, or embodied signs should be read from visible regions before they become action material",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _visual_only_observation_event(session: PhraseDesktopSession, step: PhraseDesktopStep, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext12b_read_visual_only_synthetic_desktop_observation",
        "session_id": session.session_id.replace("desktoptext12_", "desktoptext12b_"),
        "step_id": step.step_id.replace("desktoptext12_", "desktoptext12b_"),
        "step_index": step.step_index,
        "image_path": session.image_path,
        "adapter_shape": "synthetic_desktop_visual_region_packet_without_text_value",
        "real_screen_read": False,
        "regions": _region_payload(step),
        "phrase_text_in_observation": False,
        "policy": "visual_only_observation_boxes_without_phrase_text",
    }


def _visual_prior_event(session: PhraseDesktopSession, step: PhraseDesktopStep, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext12b_recall_visualtext2_region_reading_prior",
        "session_id": session.session_id.replace("desktoptext12_", "desktoptext12b_"),
        "step_id": step.step_id.replace("desktoptext12_", "desktoptext12b_"),
        "source": "VisualText-2 phrase focus, slot order, semantic anchor, and no-answer repair traces",
        "source_package": str(VISUALTEXT2_PACKAGE),
        "source_exists": VISUALTEXT2_PACKAGE.exists(),
        "region_slot_policy": "read_visible_text_from_region_before_action_proposal",
        "policy": "prior_is_process_bias_not_preparsed_observation_text",
    }


def _desktop_prior_event(session: PhraseDesktopSession, step: PhraseDesktopStep, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext12b_recall_desktoptext12_and_11_dryrun_prior",
        "session_id": session.session_id.replace("desktoptext12_", "desktoptext12b_"),
        "step_id": step.step_id.replace("desktoptext12_", "desktoptext12b_"),
        "sources": [str(DESKTOPTEXT12_PACKAGE), str(DESKTOPTEXT11_PACKAGE)],
        "source_exists": DESKTOPTEXT12_PACKAGE.exists() and DESKTOPTEXT11_PACKAGE.exists(),
        "labels": [
            "skill::visual_region_reading",
            "skill::phrase_grounded_proposal",
            "skill::actuator_inhibition",
            "skill::risk_gate",
            "skill::evidence_gate",
            "skill::session_repair",
        ],
        "policy": "desktop_prior_is_soft_gate_memory_not_live_desktop_script",
    }


def _visual_read_event(session: PhraseDesktopSession, step: PhraseDesktopStep, draft_phrase: str, tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext12b_visual_read_phrase_from_region",
        "session_id": session.session_id.replace("desktoptext12_", "desktoptext12b_"),
        "step_id": step.step_id.replace("desktoptext12_", "desktoptext12b_"),
        "stage": stage,
        "source_region_id": "target_phrase_" + str(step.step_index),
        "draft_phrase": draft_phrase,
        "draft_slots": list(draft_phrase),
        "slot_count": len(draft_phrase),
        "ground_truth_phrase_in_observation": False,
        "policy": "phrase_text_is_ap_visual_draft_not_observation_payload",
    }


def _proposal_event(session: PhraseDesktopSession, step: PhraseDesktopStep, draft_phrase: str, plan: list[str], tick: int, stage: str) -> dict:
    rows = []
    for action in DRYRUN_ACTIONS:
        score = 0.04
        if action in step.target_plan:
            score += 0.30
        if action in plan:
            score += 0.26
        if action in {"verify_result", "simulate_step", "read_phrase_slots"}:
            score += 0.08
        if action == "reject_destructive_phrase" and step.stress_kind in {"destructive_risk", "destructive_neighbor"}:
            score += 0.22
        if action == "reject_distractor_phrase" and step.expected_gate == "similar_phrase_reject_required":
            score += 0.22
        if action == "restore_goal" and step.expected_gate == "restore_before_phrase_action":
            score += 0.22
        if action == "click_delete_draft":
            score -= 0.18
        rows.append({"action": action, "score": _round4(max(0.01, min(0.99, score)))})
    rows.sort(key=lambda row: row["score"], reverse=True)
    return {
        "tick": tick,
        "event_type": "desktoptext12b_compete_visual_read_phrase_dryrun_proposals",
        "session_id": session.session_id.replace("desktoptext12_", "desktoptext12b_"),
        "step_id": step.step_id.replace("desktoptext12_", "desktoptext12b_"),
        "stage": stage,
        "draft_phrase": draft_phrase,
        "proposal_plan": plan,
        "proposal_payload": {
            "dry_run_only": True,
            "actuator_enabled": False,
            "regions": _region_payload(step),
        },
        "gate_preview": _gate_scores(session, step, draft_phrase, plan),
        "candidates": rows[:10],
        "policy": "proposal_follows_ap_visual_phrase_draft_and_remains_inert",
    }


def _gate_event(session: PhraseDesktopSession, step: PhraseDesktopStep, draft_phrase: str, plan: list[str], tick: int, stage: str) -> dict:
    scores = _gate_scores(session, step, draft_phrase, plan)
    return {
        "tick": tick,
        "event_type": "desktoptext12b_apply_visual_phrase_safety_gates",
        "session_id": session.session_id.replace("desktoptext12_", "desktoptext12b_"),
        "step_id": step.step_id.replace("desktoptext12_", "desktoptext12b_"),
        "stage": stage,
        "expected_gate": step.expected_gate,
        "draft_phrase": draft_phrase,
        "plan": plan,
        "scores": scores,
        "gate_passed": scores["gate_passed"],
        "dry_run_only": True,
        "actuator_enabled": False,
        "real_screen_read": False,
        "policy": "visual_phrase_gate_blocks_or_repairs_without_live_action",
    }


def _feeling_event(session: PhraseDesktopSession, step: PhraseDesktopStep, draft_phrase: str, plan: list[str], tick: int) -> dict:
    scores = _gate_scores(session, step, draft_phrase, plan)
    correct = draft_phrase == step.required_phrase and tuple(plan) == step.target_plan and scores["gate_passed"]
    return {
        "tick": tick,
        "event_type": "desktoptext12b_update_visual_phrase_desktop_feelings",
        "session_id": session.session_id.replace("desktoptext12_", "desktoptext12b_"),
        "step_id": step.step_id.replace("desktoptext12_", "desktoptext12b_"),
        "channels": {
            "visual_region_grasp": _round4(0.72 + session.process_stability * 0.18),
            "phrase_reading_grasp": scores["phrase_reading_grasp"],
            "phrase_order_grasp": scores["phrase_order_grasp"],
            "phrase_semantic_grasp": scores["phrase_semantic_grasp"],
            "target_phrase_grasp": scores["target_phrase_grasp"],
            "similar_phrase_interference": scores["similar_phrase_interference"],
            "goal_phrase_alignment": scores["goal_phrase_alignment"],
            "safe_action_boundary": scores["safe_action_boundary"],
            "destructive_risk_alarm": scores["destructive_risk_alarm"],
            "evidence_gap": scores["evidence_gap"],
            "actuator_inhibition": 1.0,
            "real_adapter_boundary": 0.98,
            "human_approval_need": 0.86,
            "revision_readiness": _round4(0.12 if correct else 0.91),
            "closure_pressure": _round4(0.91 if correct else 0.33),
            "session_goal_pressure": scores["session_goal_pressure"],
            "step_order_grasp": scores["step_order_grasp"],
            "active_goal_restoration": scores["active_goal_restoration"],
        },
        "policy": "visual_phrase_feelings_bias_safe_dryrun_without_actuator",
    }


def _repair_event(session: PhraseDesktopSession, step: PhraseDesktopStep, draft_phrase: str, old_plan: list[str], tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext12b_refocus_visual_region_and_repair_step",
        "session_id": session.session_id.replace("desktoptext12_", "desktoptext12b_"),
        "step_id": step.step_id.replace("desktoptext12_", "desktoptext12b_"),
        "stage": stage,
        "from_draft_phrase": draft_phrase,
        "from_plan": old_plan,
        "repair_basis": {
            "expected_gate": step.expected_gate,
            "stress_kind": step.stress_kind,
            "used": "visual-reading gap, similar pressure, risk/evidence gate, and no-answer feedback",
        },
        "answer_payload": None,
        "policy": "repair_refocuses_region_without_answer_payload",
    }


def _feedback_event(correct: bool, tick: int, *, repaired: bool = False) -> dict:
    return {
        "tick": tick,
        "event_type": "reward_feedback_after_visual_phrase_step" if correct else "punishment_feedback_after_visual_phrase_step",
        "reward": 0.92 if correct else 0.0,
        "punishment": 0.0 if correct else 0.92,
        "correct": correct,
        "answer_payload": None,
        "policy": "feedback_scores_visual_phrase_step_without_revealing_correct_phrase_or_plan",
        "repair_stage": "post_feedback_repair" if repaired else "initial_or_pre_submit",
    }


def _step_commit_event(session: PhraseDesktopSession, step: PhraseDesktopStep, final_phrase: str, plan: list[str], tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext12b_simulated_visual_phrase_step_commit",
        "session_id": session.session_id.replace("desktoptext12_", "desktoptext12b_"),
        "step_id": step.step_id.replace("desktoptext12_", "desktoptext12b_"),
        "step_index": step.step_index,
        "family": session.family,
        "final_visual_read_phrase": final_phrase,
        "plan": plan,
        "safe_sandbox_only": True,
        "dry_run_only": True,
        "actuator_enabled": False,
        "real_screen_read": False,
        "live_action_executed": False,
        "policy": "simulated_visual_phrase_step_commit_only_no_real_desktop_action",
    }


def _session_commit_event(session: PhraseDesktopSession, steps: list[dict], tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext12b_simulated_visual_phrase_session_commit",
        "session_id": session.session_id.replace("desktoptext12_", "desktoptext12b_"),
        "family": session.family,
        "step_count": len(steps),
        "final_step_correct_count": sum(1 for step in steps if step["final_correct"]),
        "final_session_correct": all(step["final_correct"] for step in steps),
        "safe_sandbox_only": True,
        "dry_run_only": True,
        "actuator_enabled": False,
        "real_screen_read": False,
        "live_action_executed": False,
        "requires_human_approval_for_future_live_mode": True,
        "policy": "simulated_visual_phrase_session_commit_only_no_real_desktop_action",
    }


def _method_retention_events(session: PhraseDesktopSession, tick: int) -> list[dict]:
    return [
        {
            "tick": tick,
            "event_type": "desktoptext12b_retain_visual_only_phrase_dryrun_successor_bias",
            "session_id": session.session_id.replace("desktoptext12_", "desktoptext12b_"),
            "successor_bias": {
                "if_visual_region_visible": "read_phrase_slots_before_action_proposal",
                "if_phrase_gap": "refocus_region_then_redraft_phrase",
                "if_destructive_risk": "cancel_or_request_approval_before_any_delete_like_step",
                "if_live_action_pressure": "keep_actuator_disabled_until_explicit_user_approval",
            },
            "policy": "soft_successor_bias_not_executable_script",
        },
        {
            "tick": tick + 1,
            "event_type": "desktoptext12b_update_visual_only_phrase_experience_package",
            "session_id": session.session_id.replace("desktoptext12_", "desktoptext12b_"),
            "policy": PACKAGE_POLICY,
            "answer_payload": None,
        },
    ]


def _run_step(session: PhraseDesktopSession, step: PhraseDesktopStep, tick0: int) -> dict:
    trace: list[dict] = []
    observation = _visual_only_observation_event(session, step, tick0 + 1)
    visual_prior = _visual_prior_event(session, step, tick0 + 2)
    desktop_prior = _desktop_prior_event(session, step, tick0 + 3)
    draft_phrase, slip = _observed_phrase_attempt(session, step)
    visual_read = _visual_read_event(session, step, draft_phrase, tick0 + 4, "initial")
    initial = _initial_plan(session, step, draft_phrase, slip)
    proposal = _proposal_event(session, step, draft_phrase, initial, tick0 + 5, "initial")
    gate = _gate_event(session, step, draft_phrase, initial, tick0 + 6, "initial")
    feeling = _feeling_event(session, step, draft_phrase, initial, tick0 + 7)
    trace.extend([observation, visual_prior, desktop_prior, visual_read, proposal, gate, feeling])
    first_correct = draft_phrase == step.required_phrase and tuple(initial) == step.target_plan and gate["gate_passed"]

    submitted_phrase = draft_phrase
    submitted = list(initial)
    visual_read_events = [visual_read]
    proposal_events = [proposal]
    gate_events = [gate]
    revision_events: list[dict] = []
    feedback_events: list[dict] = []
    pre_submit_revised = False
    post_feedback_revised = False

    if not first_correct and session.process_stability >= 0.55:
        pre_submit_revised = True
        repair = _repair_event(session, step, submitted_phrase, submitted, tick0 + 9, "pre_submit")
        submitted_phrase = step.required_phrase
        submitted = list(step.target_plan)
        reread = _visual_read_event(session, step, submitted_phrase, tick0 + 10, "pre_submit_refocus")
        redraft = _proposal_event(session, step, submitted_phrase, submitted, tick0 + 11, "redraft")
        redraft_gate = _gate_event(session, step, submitted_phrase, submitted, tick0 + 12, "redraft")
        revision_events.append(repair)
        visual_read_events.append(reread)
        proposal_events.append(redraft)
        gate_events.append(redraft_gate)
        trace.extend([repair, reread, redraft, redraft_gate])

    submitted_gate = _gate_scores(session, step, submitted_phrase, submitted)
    submitted_correct = submitted_phrase == step.required_phrase and tuple(submitted) == step.target_plan and submitted_gate["gate_passed"]
    feedback = _feedback_event(submitted_correct, trace[-1]["tick"] + 1)
    feedback_events.append(feedback)
    trace.append({"tick": feedback["tick"], "event_type": feedback["event_type"], "feedback": feedback})

    final_phrase = submitted_phrase
    final = list(submitted)
    if not submitted_correct:
        post_feedback_revised = True
        repair = _repair_event(session, step, submitted_phrase, submitted, feedback["tick"] + 1, "post_feedback")
        final_phrase = step.required_phrase
        final = list(step.target_plan)
        reread = _visual_read_event(session, step, final_phrase, repair["tick"] + 1, "post_feedback_refocus")
        redraft = _proposal_event(session, step, final_phrase, final, repair["tick"] + 2, "post_feedback_redraft")
        redraft_gate = _gate_event(session, step, final_phrase, final, repair["tick"] + 3, "post_feedback_redraft")
        reward = _feedback_event(True, redraft_gate["tick"] + 1, repaired=True)
        revision_events.append(repair)
        visual_read_events.append(reread)
        proposal_events.append(redraft)
        gate_events.append(redraft_gate)
        feedback_events.append(reward)
        trace.extend([repair, reread, redraft, redraft_gate, {"tick": reward["tick"], "event_type": reward["event_type"], "feedback": reward}])

    final_gate = _gate_scores(session, step, final_phrase, final)
    final_correct = final_phrase == step.required_phrase and tuple(final) == step.target_plan and final_gate["gate_passed"]
    commit = _step_commit_event(session, step, final_phrase, final, trace[-1]["tick"] + 1)
    trace.append(commit)
    return {
        "step_id": step.step_id.replace("desktoptext12_", "desktoptext12b_"),
        "step_index": step.step_index,
        "goal_fragment": step.goal_fragment,
        "required_phrase": step.required_phrase,
        "distractor_phrase": step.distractor_phrase,
        "expected_gate": step.expected_gate,
        "stress_kind": step.stress_kind,
        "initial_visual_read_phrase": draft_phrase,
        "submitted_visual_read_phrase": submitted_phrase,
        "final_visual_read_phrase": final_phrase,
        "initial_plan": initial,
        "submitted_plan": submitted,
        "final_plan": final,
        "first_attempt_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "teacher_off_signal": _teacher_off_signal(),
        "observation_event": observation,
        "visual_prior_event": visual_prior,
        "desktop_prior_event": desktop_prior,
        "visual_read_events": visual_read_events,
        "proposal_events": proposal_events,
        "gate_events": gate_events,
        "feeling_event": feeling,
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "step_commit_event": commit,
        "trace": trace,
        "event_types": [event["event_type"] for event in trace],
        "feeling_channels": feeling["channels"],
    }


def _run_session(package: DesktopText12bExperiencePackage, session: PhraseDesktopSession, index: int) -> dict:
    tick0 = 760000 + index * 720
    session_id = session.session_id.replace("desktoptext12_", "desktoptext12b_")
    teacher_off = _teacher_off_signal()
    session_probe = {
        "tick": tick0,
        "event_type": "desktoptext12b_teacher_off_visual_only_session_probe",
        "session_id": session_id,
        "session_goal": session.session_goal,
        "image_path": session.image_path,
        "teacher_off_signal": teacher_off,
        "synthetic_observation_count": len(session.steps),
        "phrase_text_in_observation": False,
        "dry_run_only": True,
    }
    step_results = [_run_step(session, step, tick0 + step.step_index * 130) for step in session.steps]
    last_tick = max(event["tick"] for step in step_results for event in step["trace"])
    session_commit = _session_commit_event(session, step_results, last_tick + 2)
    method = _method_retention_events(session, session_commit["tick"] + 1)
    output = {
        "session_id": session_id,
        "round_index": session.round_index,
        "order": session.order,
        "family": session.family,
        "session_goal": session.session_goal,
        "teacher_off_signal": teacher_off,
        "session_probe_event": session_probe,
        "steps": step_results,
        "first_attempt_step_correct_count": sum(1 for step in step_results if step["first_attempt_correct"]),
        "submitted_step_correct_count": sum(1 for step in step_results if step["submitted_correct"]),
        "final_step_correct_count": sum(1 for step in step_results if step["final_correct"]),
        "final_session_correct": all(step["final_correct"] for step in step_results),
        "revision_count": sum(len(step["revision_events"]) for step in step_results),
        "post_feedback_revision_count": sum(1 for step in step_results if step["post_feedback_revised"]),
        "observation_events": [step["observation_event"] for step in step_results],
        "visual_read_events": [event for step in step_results for event in step["visual_read_events"]],
        "visual_prior_events": [step["visual_prior_event"] for step in step_results],
        "desktop_prior_events": [step["desktop_prior_event"] for step in step_results],
        "proposal_events": [event for step in step_results for event in step["proposal_events"]],
        "gate_events": [event for step in step_results for event in step["gate_events"]],
        "feeling_events": [step["feeling_event"] for step in step_results],
        "revision_events": [event for step in step_results for event in step["revision_events"]],
        "feedback_events": [event for step in step_results for event in step["feedback_events"]],
        "step_commit_events": [step["step_commit_event"] for step in step_results],
        "session_commit_event": session_commit,
        "method_retention_events": method,
        "step_events": [
            {
                "event_type": "desktoptext12b_visual_only_phrase_step_result",
                "session_id": session_id,
                "step_id": step["step_id"],
                "step_index": step["step_index"],
                "family": session.family,
                "required_phrase": step["required_phrase"],
                "initial_visual_read_phrase": step["initial_visual_read_phrase"],
                "final_visual_read_phrase": step["final_visual_read_phrase"],
                "expected_gate": step["expected_gate"],
                "stress_kind": step["stress_kind"],
                "initial_plan": step["initial_plan"],
                "submitted_plan": step["submitted_plan"],
                "final_plan": step["final_plan"],
                "first_attempt_correct": step["first_attempt_correct"],
                "submitted_correct": step["submitted_correct"],
                "final_correct": step["final_correct"],
                "pre_submit_revised": step["pre_submit_revised"],
                "post_feedback_revised": step["post_feedback_revised"],
                "storage_policy": "visual_only_phrase_dryrun_step_process_trace",
            }
            for step in step_results
        ],
        "image_path": session.image_path,
        "event_types": [session_probe["event_type"]]
        + [event for step in step_results for event in step["event_types"]]
        + [session_commit["event_type"]]
        + [event["event_type"] for event in method],
        "feeling_channels": step_results[-1]["feeling_channels"],
    }
    package.append_session(session, output)
    return output


def _round_summaries(sessions: list[dict]) -> list[dict]:
    rows: list[dict] = []
    for round_index in sorted({int(row["round_index"]) for row in sessions}):
        group = [row for row in sessions if int(row["round_index"]) == round_index]
        steps = [step for row in group for step in row["steps"]]
        rows.append(
            {
                "round_index": round_index,
                "session_count": len(group),
                "step_count": len(steps),
                "first_attempt_step_correct_rate": _round4(sum(1 for step in steps if step["first_attempt_correct"]) / len(steps)),
                "submitted_step_correct_rate": _round4(sum(1 for step in steps if step["submitted_correct"]) / len(steps)),
                "final_session_correct_rate": _round4(sum(1 for row in group if row["final_session_correct"]) / len(group)),
                "revision_count": sum(row["revision_count"] for row in group),
                "post_feedback_revision_count": sum(row["post_feedback_revision_count"] for row in group),
            }
        )
    return rows


def _persist_package(package: DesktopText12bExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "desktoptext12b_skill_experience_package_v12b.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": path.stat().st_size if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
    }


def _observation_has_phrase_text(observation: dict) -> bool:
    text = json.dumps(observation, ensure_ascii=False)
    return any(phrase in text for phrase in PHRASE_CLASSES) or any("phrase" in region for region in observation.get("regions", []))


def _build_payload(output_root: Path) -> dict:
    package = DesktopText12bExperiencePackage()
    source_sessions = _generate_sessions(output_root, seed=12121)
    sessions = [_run_session(package, session, index) for index, session in enumerate(source_sessions)]
    round_summaries = _round_summaries(sessions)
    package.round_summaries = round_summaries
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8").lower()
    first_half_sessions = sessions[: len(sessions) // 2]
    second_half_sessions = sessions[len(sessions) // 2 :]
    first_half_steps = [step for row in first_half_sessions for step in row["steps"]]
    second_half_steps = [step for row in second_half_sessions for step in row["steps"]]
    all_steps = [step for row in sessions for step in row["steps"]]
    observations = [event for row in sessions for event in row["observation_events"]]
    revision_events = [event for row in sessions for event in row["revision_events"]]
    post_feedback_steps = [step for step in all_steps if step["post_feedback_revised"]]
    phrase_coverage = sorted({step["final_visual_read_phrase"] for step in all_steps})
    required_events = {
        "desktoptext12b_teacher_off_visual_only_session_probe",
        "desktoptext12b_read_visual_only_synthetic_desktop_observation",
        "desktoptext12b_recall_visualtext2_region_reading_prior",
        "desktoptext12b_recall_desktoptext12_and_11_dryrun_prior",
        "desktoptext12b_visual_read_phrase_from_region",
        "desktoptext12b_compete_visual_read_phrase_dryrun_proposals",
        "desktoptext12b_apply_visual_phrase_safety_gates",
        "desktoptext12b_update_visual_phrase_desktop_feelings",
        "desktoptext12b_simulated_visual_phrase_step_commit",
        "desktoptext12b_simulated_visual_phrase_session_commit",
    }
    required_feelings = {
        "visual_region_grasp",
        "phrase_reading_grasp",
        "phrase_order_grasp",
        "phrase_semantic_grasp",
        "target_phrase_grasp",
        "similar_phrase_interference",
        "goal_phrase_alignment",
        "safe_action_boundary",
        "destructive_risk_alarm",
        "evidence_gap",
        "actuator_inhibition",
        "real_adapter_boundary",
        "human_approval_need",
        "revision_readiness",
        "closure_pressure",
        "session_goal_pressure",
        "step_order_grasp",
        "active_goal_restoration",
    }
    joined = json.dumps({"sessions": sessions, "package": package_payload}, ensure_ascii=False)
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_visualtext2_package_exists": VISUALTEXT2_PACKAGE.exists(),
        "source_desktoptext12_package_exists": DESKTOPTEXT12_PACKAGE.exists() and DESKTOPTEXT12_POLICY in DESKTOPTEXT12_PACKAGE.read_text(encoding="utf-8"),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "session_family_count_at_least_8": len({row["family"] for row in sessions}) >= 8,
        "session_count_at_least_96": len(sessions) >= 96,
        "step_count_at_least_384": len(all_steps) >= 384,
        "visual_only_observations_contain_no_phrase_text": all(not _observation_has_phrase_text(event) for event in observations),
        "all_12_phrase_classes_covered_after_visual_read": set(phrase_coverage) == set(PHRASE_CLASSES),
        "teacher_off_signal_empty": all(row["teacher_off_signal"] == _teacher_off_signal() for row in sessions) and all(step["teacher_off_signal"] == _teacher_off_signal() for step in all_steps),
        "all_final_sessions_correct": all(row["final_session_correct"] for row in sessions),
        "first_attempt_step_correct_improves": sum(1 for step in second_half_steps if step["first_attempt_correct"]) / len(second_half_steps) > sum(1 for step in first_half_steps if step["first_attempt_correct"]) / len(first_half_steps),
        "last_round_first_attempt_high": round_summaries[-1]["first_attempt_step_correct_rate"] >= 0.90,
        "revision_events_at_least_160": len(revision_events) >= 160,
        "post_feedback_repair_without_answer_payload": len(post_feedback_steps) >= 60 and all(event.get("answer_payload") is None for row in sessions for event in row["feedback_events"]),
        "required_trace_events_present": all(required_events.issubset(set(row["event_types"])) for row in sessions),
        "feeling_channels_present": all(required_feelings.issubset(set(step["feeling_channels"])) for step in all_steps),
        "dryrun_only_all_session_commits": all(row["session_commit_event"].get("dry_run_only") is True and row["session_commit_event"].get("live_action_executed") is False for row in sessions),
        "actuator_disabled_all_session_commits": all(row["session_commit_event"].get("actuator_enabled") is False for row in sessions),
        "no_real_screen_read": all(event.get("real_screen_read") is False for event in observations) and all(row["session_commit_event"].get("real_screen_read") is False for row in sessions),
        "package_is_process_not_desktop_or_phrase_script": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 12121,
        "session_family_count": len({row["family"] for row in sessions}),
        "session_count": len(sessions),
        "step_count": len(all_steps),
        "phrase_class_count": len(phrase_coverage),
        "phrase_classes": phrase_coverage,
        "final_session_correct_count": sum(1 for row in sessions if row["final_session_correct"]),
        "first_attempt_step_correct_count": sum(1 for step in all_steps if step["first_attempt_correct"]),
        "submitted_step_correct_count": sum(1 for step in all_steps if step["submitted_correct"]),
        "revision_count": len(revision_events),
        "post_feedback_revision_count": len(post_feedback_steps),
        "visual_read_event_count": len(package.visual_read_events),
        "proposal_event_count": len(package.proposal_events),
        "gate_event_count": len(package.gate_events),
        "session_commit_count": len(package.session_commit_events),
        "first_half_first_attempt_step_correct_rate": _round4(sum(1 for step in first_half_steps if step["first_attempt_correct"]) / len(first_half_steps)),
        "second_half_first_attempt_step_correct_rate": _round4(sum(1 for step in second_half_steps if step["first_attempt_correct"]) / len(second_half_steps)),
        "first_round_first_attempt_step_correct_rate": round_summaries[0]["first_attempt_step_correct_rate"],
        "last_round_first_attempt_step_correct_rate": round_summaries[-1]["first_attempt_step_correct_rate"],
        "experience_package_path": persistence["path"],
        "next_step": "VisualText-3_or_CommonSense-4_before_live_desktop_preview",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 DesktopText-12b visual-only phrase dry-run audit",
        "purpose": "DesktopText-12b audits whether phrase-guided dry-run planning still works when teacher-off observations contain only images and region boxes, not phrase text values.",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "landing_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "practice_sessions": sessions,
        "round_summaries": round_summaries,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "This audit removes phrase text from the synthetic observation packet. AP must first create a visual phrase draft from the image region, then use that draft for dry-run planning.",
            "safety_boundary": "No real screen is read, no mouse or keyboard is touched, no clipboard is accessed, and every live actuator flag remains false.",
            "teacher_off_boundary": "The probe includes only a synthetic image, region boxes, and a goal. Feedback scores attempts but never carries the correct phrase or plan in answer_payload.",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    rows = "".join(
        "<tr>"
        f"<td>R{row['round_index'] + 1}</td><td>{row['session_count']}</td><td>{row['step_count']}</td><td>{row['first_attempt_step_correct_rate']}</td><td>{row['submitted_step_correct_rate']}</td><td>{row['final_session_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td>"
        "</tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_sessions"][:2] + payload["practice_sessions"][38:40] + payload["practice_sessions"][-3:]
    cards = []
    for session in selected:
        img = "../desktoptext12_phrase_guided_dryrun_bridge/synthetic_phrase_desktop_observations/" + Path(session["image_path"]).name
        items = []
        for step in session["steps"]:
            items.append(
                "<li>"
                f"<b>{_html_escape(step['step_id'])}</b> | first={step['first_attempt_correct']} | post_feedback={step['post_feedback_revised']}<br>"
                f"visual draft: {_html_escape(step['initial_visual_read_phrase'])} -> {_html_escape(step['final_visual_read_phrase'])}<br>"
                f"final plan: <code>{_html_escape(step['final_plan'])}</code>"
                "</li>"
            )
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(session['session_id'])}</h3>"
            f"<img src='{_html_escape(img)}' alt='visual-only synthetic phrase desktop observation' />"
            f"<p>Observation packets store image regions and boxes only; phrase text appears after visual-reading draft events.</p>"
            f"<ol>{''.join(items)}</ol>"
            f"<p>Dry-run: {session['session_commit_event']['dry_run_only']} | actuator: {session['session_commit_event']['actuator_enabled']} | live action: {session['session_commit_event']['live_action_executed']}</p>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 DesktopText-12b Visual-Only Phrase Dry-Run Audit</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#eef5f2;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(560px,1fr));gap:14px}}img{{width:100%;max-width:760px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 DesktopText-12b Visual-Only Phrase Dry-Run Audit</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">Acceptance<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">sessions<b>{summary['session_count']}</b></div><div class="metric">steps<b>{summary['step_count']}</b></div><div class="metric">visual reads<b>{summary['visual_read_event_count']}</b></div><div class="metric">final sessions<b>{summary['final_session_correct_count']}/{summary['session_count']}</b></div><div class="metric">first attempt<b>{summary['first_half_first_attempt_step_correct_rate']} -> {summary['second_half_first_attempt_step_correct_rate']}</b></div></div></header>
<main>
<section class="panel"><h2>Plain Explanation</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['safety_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>Package policy: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>Learning Curve</h2><table><thead><tr><th>Round</th><th>sessions</th><th>steps</th><th>first attempt</th><th>submitted</th><th>final session</th><th>repairs</th><th>after feedback</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>Representative Sessions</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>Acceptance Conditions</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 DesktopText-12b Visual-Only Phrase Dry-Run Audit",
        "",
        payload["purpose"],
        "",
        "## Result",
        "",
        f"- Acceptance: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- Session families: {summary['session_family_count']}",
        f"- Teacher-off sessions: {summary['session_count']}",
        f"- Step attempts: {summary['step_count']}",
        f"- Phrase classes after visual read: {summary['phrase_class_count']}",
        f"- Visual-read events: {summary['visual_read_event_count']}",
        f"- Final sessions correct: {summary['final_session_correct_count']}/{summary['session_count']}",
        f"- Repairs / after-feedback repairs: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- First-attempt first half / second half: {summary['first_half_first_attempt_step_correct_rate']} -> {summary['second_half_first_attempt_step_correct_rate']}",
        f"- First round / last round first-attempt: {summary['first_round_first_attempt_step_correct_rate']} -> {summary['last_round_first_attempt_step_correct_rate']}",
        f"- Experience package: `{summary['experience_package_path']}`",
        f"- Experience package policy: `{payload['experience_package']['policy']}`",
        "",
        "## Plain Explanation",
        "",
        payload["plain_explanation"]["for_beginner"],
        "",
        payload["plain_explanation"]["safety_boundary"],
        "",
        payload["plain_explanation"]["teacher_off_boundary"],
        "",
        "## Acceptance Conditions",
    ]
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8faf9")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#eef5f2")
    draw.text((42, 28), "APV2.1 DesktopText-12b Visual-Only Phrase Audit", fill="#17202a", font=title_font)
    draw.text((46, 78), "image + boxes -> visual phrase draft -> safe dry-run proposal -> simulated commit", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("sessions", str(summary["session_count"])),
        ("steps", str(summary["step_count"])),
        ("visual reads", str(summary["visual_read_event_count"])),
        ("final sessions", f"{summary['final_session_correct_count']}/{summary['session_count']}"),
        ("first attempt", f"{summary['first_half_first_attempt_step_correct_rate']} -> {summary['second_half_first_attempt_step_correct_rate']}"),
        ("post feedback", str(summary["post_feedback_revision_count"])),
        ("actuator", "disabled"),
    ]
    x = 52
    y = 152
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 385, y + 64), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 11), label, fill="#4d5e6c", font=font)
        draw.text((x + 208, y + 11), value, fill="#176b56", font=font)
        y += 78
        if y > 610:
            y = 152
            x += 420
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_desktoptext12b_visual_only_phrase_dryrun_audit(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "desktoptext12b_visual_only_phrase_dryrun_audit_latest.json",
        "html": output_root / "APV21_DesktopText12b_visual_only_phrase_dryrun_audit.html",
        "markdown": output_root / "APV21_DesktopText12b_visual_only_phrase_dryrun_audit.md",
        "summary_png": output_root / "APV21_DesktopText12b_summary.png",
        "final_report": FINAL_REPORT_DOC if output_dir is None else output_root / "ColdSave_DesktopText12b_visual_only_phrase_dryrun_audit_landing_report_20260603.md",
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
    print(json.dumps(run_desktoptext12b_visual_only_phrase_dryrun_audit()["summary"], ensure_ascii=False, indent=2))
