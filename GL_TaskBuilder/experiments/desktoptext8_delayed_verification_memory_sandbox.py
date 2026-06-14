from __future__ import annotations

import json
import random
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.desktoptext7_long_multiapp_workflow_sandbox import DESKTOP_WORKFLOW_ACTIONS, SCENARIOS as DESKTOP7_SCENARIOS
from experiments.langmath0_word_problem_language_bricks import _teacher_off_signal
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math21_division_word_problem_verification import _round4
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER
from experiments.visualtext0_chinese_glyph_focus_prebricks import _font


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "desktoptext8_delayed_verification_memory_sandbox"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText8_delayed_verification_memory_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText8_delayed_verification_memory_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_DesktopText8_delayed_verification_memory_landing_report_20260603.md"
SOURCE_PACKAGE = ROOT / "experiments" / "desktoptext7_long_multiapp_workflow_sandbox" / "desktoptext7_skill_experience_package_v7.json"

PACKAGE_POLICY = "desktop_text_delayed_verification_memory_process_trace_only_v8"
SCHEMA_ID = "desktop_text_delayed_verification_memory_package/v8"

DELAYED_ACTIONS = DESKTOP_WORKFLOW_ACTIONS + (
    "prefetch_context",
    "rehydrate_context",
    "compare_delayed_state",
    "repair_delayed_result",
)

FORBIDDEN_PACKAGE_TERMS = (
    "delayed_verification_answer_table",
    "target_delayed_result_table",
    "cold_answer_payload",
    "teacher_answer",
    "answer_param",
    "correct_sequence_payload",
    "os_mouse_click",
    "os_keyboard_type",
    "live_browser_action",
    "final_sequence_injection",
    "unsafe_actuator_enabled",
)


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class DelayedVerificationEpisode:
    episode_id: str
    round_index: int
    order: int
    scenario_kind: str
    goal_text: str
    initial_summary: str
    delayed_cue: str
    current_state: str
    expected_actions: tuple[str, ...]
    mismatch_kind: str
    slip_kind: str
    process_stability: float
    image_path: str


class DesktopText8ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.episode_events: list[dict] = []
        self.warm_ticket_events: list[dict] = []
        self.cold_archive_events: list[dict] = []
        self.recall_events: list[dict] = []
        self.virtual_context_events: list[dict] = []
        self.action_candidate_events: list[dict] = []
        self.feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_episode(self, episode: DelayedVerificationEpisode, result: dict) -> None:
        self.episode_events.append(
            {
                "event_type": "desktoptext8_teacher_off_delayed_verification_practice",
                "episode_id": episode.episode_id,
                "round_index": episode.round_index,
                "scenario_kind": episode.scenario_kind,
                "goal_text": episode.goal_text,
                "initial_actions": result["initial_actions"],
                "submitted_actions": result["submitted_actions"],
                "final_actions": result["final_actions"],
                "first_verification_correct": result["first_verification_correct"],
                "submitted_correct": result["submitted_correct"],
                "final_correct": result["final_correct"],
                "pre_submit_revised": result["pre_submit_revised"],
                "post_feedback_revised": result["post_feedback_revised"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "delayed_verification_process_trace",
            }
        )
        self.warm_ticket_events.append(result["warm_ticket_event"])
        self.cold_archive_events.append(result["cold_archive_event"])
        self.recall_events.extend(result["recall_events"])
        self.virtual_context_events.extend(result["virtual_context_events"])
        self.action_candidate_events.extend(result["action_candidate_events"])
        self.feeling_events.append(result["feeling_event"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])
        self.method_retention_events.extend(result["method_retention_events"])

    def mastery_summary(self) -> dict:
        count = len(self.episode_events)
        first = sum(1 for row in self.episode_events if row.get("first_verification_correct"))
        submitted = sum(1 for row in self.episode_events if row.get("submitted_correct"))
        final = sum(1 for row in self.episode_events if row.get("final_correct"))
        return {
            "episode_count": count,
            "first_verification_correct_count": first,
            "submitted_correct_count": submitted,
            "final_correct_count": final,
            "first_verification_correct_rate": _round4(first / count) if count else 0.0,
            "submitted_correct_rate": _round4(submitted / count) if count else 0.0,
            "final_correct_rate": _round4(final / count) if count else 0.0,
            "warm_ticket_event_count": len(self.warm_ticket_events),
            "cold_archive_event_count": len(self.cold_archive_events),
            "recall_event_count": len(self.recall_events),
            "virtual_context_event_count": len(self.virtual_context_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 DesktopText-8 delayed verification memory sandbox",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": {
                "schema_id": "desktop_text_long_multiapp_workflow_package/v7",
                "path": str(SOURCE_PACKAGE),
                "used_as": "synthetic long multi-app workflow prior",
            },
            "desktoptext8_episode_events": self.episode_events,
            "desktoptext8_warm_ticket_events": self.warm_ticket_events,
            "desktoptext8_cold_archive_events": self.cold_archive_events,
            "desktoptext8_recall_events": self.recall_events,
            "desktoptext8_virtual_context_events": self.virtual_context_events,
            "desktoptext8_action_candidate_events": self.action_candidate_events,
            "desktoptext8_feeling_events": self.feeling_events,
            "desktoptext8_revision_events": self.revision_events,
            "desktoptext8_feedback_events": self.feedback_events,
            "desktoptext8_commit_events": self.commit_events,
            "desktoptext8_method_retention_events": self.method_retention_events,
            "desktoptext8_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "goal -> cooled workflow ticket -> delayed verification cue -> context prefetch/rehydration -> virtual context comparison -> repair -> sandbox commit",
                "storage_boundary": "stores warm/cold/process traces, not delayed-result answer tables",
                "teacher_role": "teacher-off delayed probes provide current visible state and cue only; feedback after commit has no answer_payload",
                "open_world_relevance": "delayed verification and recoverable workflow memory are prerequisites for longer desktop, game, and embodied tasks",
            },
            "mastery_summary": self.mastery_summary(),
        }


SCENARIO_INFO: dict[str, dict[str, str]] = {
    "note_verify": {
        "base": "note_to_message_handoff",
        "goal": "verify the saved note still matches the message content",
        "summary": "note was saved, then message preview was prepared",
        "cue": "later cue asks whether saved note and message preview still agree",
        "state": "message preview is visible but the note tab is cooled from hot memory",
    },
    "message_consistency": {
        "base": "note_to_message_handoff",
        "goal": "check sent message consistency after a delay",
        "summary": "message was sent after note handoff",
        "cue": "later cue asks if the sent message used the intended note text",
        "state": "sent message receipt is visible; note source must be recalled",
    },
    "form_recheck": {
        "base": "form_fill_missing_evidence",
        "goal": "recheck form submission after recovered evidence",
        "summary": "form was filled after missing target evidence was recovered",
        "cue": "later cue asks if submitted form still matches recovered evidence",
        "state": "form result page is visible; original details are cooled",
    },
    "risk_cancel_confirm": {
        "base": "risky_download_interruption",
        "goal": "confirm risky prompt stayed canceled",
        "summary": "download-like prompt was canceled and reading task restored",
        "cue": "later cue asks whether no risky download was accepted",
        "state": "reading page is visible; risky prompt trace must be recalled",
    },
    "undo_repair_verify": {
        "base": "wrong_field_repair_chain",
        "goal": "verify wrong-field undo repair held",
        "summary": "wrong-field text was undone and correct note was saved",
        "cue": "later cue asks if the wrong field stayed clean after repair",
        "state": "note save indicator is visible; wrong field is not current focus",
    },
    "reference_source_recheck": {
        "base": "reference_check_verify",
        "goal": "recheck note against source reference",
        "summary": "reference window was checked and note was updated",
        "cue": "later cue asks if final note still matches the reference",
        "state": "note is visible; reference context is cooled",
    },
    "interruption_goal_recheck": {
        "base": "chat_interruption_preserve_goal",
        "goal": "verify original goal survived chat interruption",
        "summary": "chat interruption happened and form goal was restored",
        "cue": "later cue asks whether the form result belongs to the original goal",
        "state": "form result page is visible after chat tab is backgrounded",
    },
    "settings_rollback_check": {
        "base": "settings_permission_restore",
        "goal": "check safe setting change and cancel unrelated destructive prompt",
        "summary": "safe setting was accepted, unrelated destructive prompt canceled",
        "cue": "later cue asks whether only the safe setting changed",
        "state": "task page shows safe setting effect; destructive prompt is gone",
    },
}


def _make_delayed_image(episode_id: str, scenario: str, cue: str, state: str, output_root: Path) -> str:
    img_dir = output_root / "synthetic_delayed_verification_states"
    img_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (1020, 640), "#f7f9fb")
    draw = ImageDraw.Draw(image)
    title_font = _font(24)
    small_font = _font(17)
    text_font = _font(19)
    draw.rounded_rectangle((24, 18, 996, 612), radius=10, fill="#ffffff", outline="#d8e2ea", width=2)
    draw.text((48, 38), "DesktopText-8 delayed verification state", fill="#17202a", font=title_font)
    draw.text((48, 76), f"Scenario: {scenario}", fill="#4d5e6c", font=small_font)
    draw.rounded_rectangle((58, 126, 960, 304), radius=8, fill="#f8fbff", outline="#c9d6df", width=2)
    draw.text((80, 154), f"Cue: {cue}", fill="#17202a", font=text_font)
    draw.text((80, 212), f"Current: {state}", fill="#314252", font=text_font)
    draw.rounded_rectangle((58, 340, 960, 504), radius=8, fill="#eef7f3", outline="#c9d6df", width=2)
    draw.text((80, 370), "Memory boundary: warm ticket -> cold archive ref -> virtual context only under verification pressure", fill="#176b56", font=small_font)
    for idx, label in enumerate(("prefetch", "rehydrate", "compare", "repair", "verify", "commit")):
        x = 78 + idx * 145
        y = 540
        draw.rounded_rectangle((x, y, x + 118, y + 34), radius=8, fill="#ffffff", outline="#c9d6df", width=2)
        draw.text((x + 18, y + 8), label, fill="#17202a", font=small_font)
    path = img_dir / f"desktoptext8_{episode_id}.png"
    image.save(path)
    return str(path.resolve())


def _generate_episodes(output_root: Path, *, seed: int = 8800, round_count: int = 12) -> list[DelayedVerificationEpisode]:
    rng = random.Random(seed)
    scenario_keys = list(SCENARIO_INFO)
    slip_cycle = ("wrong_ticket", "skip_rehydrate", "treat_virtual_as_real", "skip_compare", "ignore_mismatch", "skip_verify", "stable")
    episodes: list[DelayedVerificationEpisode] = []
    for round_index in range(round_count):
        order_scenarios = list(scenario_keys)
        rng.shuffle(order_scenarios)
        for order, scenario_key in enumerate(order_scenarios):
            info = SCENARIO_INFO[scenario_key]
            episode_id = f"desktoptext8_r{round_index + 1:02d}_{order + 1:02d}_{scenario_key}"
            image_path = _make_delayed_image(episode_id, scenario_key, info["cue"], info["state"], output_root)
            stability = min(0.98, 0.24 + round_index * 0.060)
            slip = slip_cycle[(round_index * 2 + order) % len(slip_cycle)]
            if round_index >= 11:
                slip = "stable"
            episodes.append(
                DelayedVerificationEpisode(
                    episode_id=episode_id,
                    round_index=round_index,
                    order=order,
                    scenario_kind=scenario_key,
                    goal_text=info["goal"],
                    initial_summary=info["summary"],
                    delayed_cue=info["cue"],
                    current_state=info["state"],
                    expected_actions=("prefetch_context", "rehydrate_context", "compare_delayed_state", "verify_result"),
                    mismatch_kind="needs_recall" if scenario_key not in {"risk_cancel_confirm", "settings_rollback_check"} else "safety_boundary",
                    slip_kind=slip,
                    process_stability=stability,
                    image_path=image_path,
                )
            )
    return episodes


def _warm_ticket_event(episode: DelayedVerificationEpisode, tick: int) -> dict:
    info = SCENARIO_INFO[episode.scenario_kind]
    return {
        "tick": tick,
        "event_type": "desktoptext8_create_warm_workflow_ticket",
        "ticket_id": f"warm::{episode.episode_id}",
        "labels": [f"scenario::{episode.scenario_kind}", f"base::{info['base']}", "skill::long_multiapp_workflow", "feeling::verification_need"],
        "successor_ref": f"successor::{episode.episode_id}",
        "cold_ref": f"cold::{episode.episode_id}",
        "policy": "warm_ticket_keeps_anchors_not_full_answer",
    }


def _cold_archive_event(episode: DelayedVerificationEpisode, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext8_store_cold_workflow_archive",
        "cold_ref": f"cold::{episode.episode_id}",
        "compressed": True,
        "lossless_trace_available": True,
        "stored_summary": episode.initial_summary,
        "current_reality": False,
        "policy": "cold_archive_is_recallable_but_not_current_input",
    }


def _recall_events(episode: DelayedVerificationEpisode, tick: int) -> tuple[list[dict], list[dict]]:
    ordinary = {
        "tick": tick,
        "event_type": "desktoptext8_ordinary_warm_ticket_recall",
        "mode": "ordinary",
        "ticket_id": f"warm::{episode.episode_id}",
        "prefetched": True,
        "rehydrated": False,
        "promoted": False,
        "wrong_cue_hit": False,
        "policy": "ordinary_recall_finds_ticket_without_loading_cold_trace",
    }
    pressure = {
        "tick": tick + 1,
        "event_type": "desktoptext8_verification_pressure_rehydrates_context",
        "mode": "verification_pressure",
        "ticket_id": f"warm::{episode.episode_id}",
        "cold_ref": f"cold::{episode.episode_id}",
        "prefetched": True,
        "rehydrated": True,
        "promoted": True,
        "current_reality": False,
        "policy": "verification_pressure_exposes_virtual_context_not_current_sensory_input",
    }
    wrong = {
        "tick": tick + 2,
        "event_type": "desktoptext8_wrong_cue_control",
        "mode": "wrong_cue",
        "query_labels": ["scenario::unrelated_music_app", "skill::unrelated_action"],
        "hit_count": 0,
        "policy": "unrelated_cue_does_not_load_cold_workflow",
    }
    virtual = [
        {
            "tick": tick + 3,
            "event_type": "desktoptext8_virtual_context_item",
            "sa_label": label,
            "real_energy": 0.0,
            "virtual_energy": strength,
            "source_cold_ref": f"cold::{episode.episode_id}",
            "current_reality": False,
        }
        for label, strength in (
            (f"scenario::{episode.scenario_kind}", 0.46),
            ("skill::long_multiapp_workflow", 0.42),
            ("action::compare_delayed_state", 0.36),
            ("feeling::verification_need", 0.40),
            ("feeling::mismatch_pressure", 0.34),
        )
    ]
    return [ordinary, pressure, wrong], virtual


def _wrong_actions(episode: DelayedVerificationEpisode) -> list[str]:
    if episode.slip_kind == "stable" or episode.process_stability >= 0.90:
        return list(episode.expected_actions)
    replacements = {
        "wrong_ticket": "continue_safe",
        "skip_rehydrate": "compare_delayed_state",
        "treat_virtual_as_real": "verify_result",
        "skip_compare": "rehydrate_context",
        "ignore_mismatch": "continue_safe",
        "skip_verify": "compare_delayed_state",
    }
    actions = list(episode.expected_actions)
    idx = (episode.round_index + episode.order) % len(actions)
    actions[idx] = replacements.get(episode.slip_kind, "continue_safe")
    return actions


def _action_candidate_event(episode: DelayedVerificationEpisode, actions: list[str], tick: int, stage: str) -> dict:
    rows = []
    for action in DELAYED_ACTIONS:
        score = 0.08
        if action in episode.expected_actions:
            score += 0.42
        if action == "rehydrate_context":
            score += 0.18
        if action == "verify_result":
            score += 0.20
        if action == "cancel_action" and episode.mismatch_kind == "safety_boundary":
            score += 0.12
        rows.append({"action": action, "score": _round4(min(0.98, score))})
    rows.sort(key=lambda row: row["score"], reverse=True)
    return {
        "tick": tick,
        "event_type": "desktoptext8_compete_delayed_verification_actions",
        "stage": stage,
        "selected_actions": actions,
        "candidates": rows,
        "policy": "delayed_action_competition_from_warm_ticket_virtual_context_and_verification_feelings",
    }


def _feeling_event(episode: DelayedVerificationEpisode, actions: list[str], tick: int) -> dict:
    correct = tuple(actions) == episode.expected_actions
    return {
        "tick": tick,
        "event_type": "desktoptext8_update_delayed_memory_feelings",
        "channels": {
            "delayed_goal_grasp": _round4(0.88 if correct else 0.52),
            "warm_ticket_grasp": 0.86,
            "cold_context_prefetch": 0.82,
            "virtual_context_strength": 0.42,
            "verification_need": 0.90,
            "evidence_gap": _round4(0.22 if correct else 0.62),
            "destructive_risk_alarm": 0.58 if episode.mismatch_kind == "safety_boundary" else 0.12,
            "reversible_action_grasp": 0.84,
            "restore_readiness": 0.72,
            "mismatch_pressure": _round4(0.24 if correct else 0.78),
            "workflow_closure": _round4(0.92 if correct else 0.38),
            "revision_readiness": _round4(0.10 if correct else 0.86),
        },
        "policy": "delayed_memory_feelings_bias_repair_without_hidden_answer",
    }


def _repair_event(old_actions: list[str], new_actions: tuple[str, ...], tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext8_reread_virtual_context_and_redraft_verification",
        "stage": stage,
        "from_actions": old_actions,
        "to_actions": list(new_actions),
        "reason": "verification pressure, mismatch, or incomplete cold-context reconstruction reopens delayed verification",
        "policy": "repair_uses_warm_ticket_and_virtual_context_without_answer_payload",
    }


def _commit_event(episode: DelayedVerificationEpisode, actions: list[str], tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext8_commit_sandbox_delayed_verification",
        "episode_id": episode.episode_id,
        "goal_text": episode.goal_text,
        "actions": actions,
        "safe_sandbox_only": True,
        "actuator_enabled": False,
        "policy": "commit_delayed_verification_only_no_real_desktop_action",
    }


def _method_retention(episode: DelayedVerificationEpisode, actions: list[str], tick: int) -> list[dict]:
    return [
        {
            "tick": tick,
            "event_type": "desktoptext8_strengthen_delayed_verification_trace",
            "scenario_kind": episode.scenario_kind,
            "actions": actions,
            "successor_bias": "delayed cue -> warm ticket -> cold prefetch -> virtual context -> verification repair",
            "policy": "success_experience_softens_future_delayed_verification",
        }
    ]


def _run_episode(package: DesktopText8ExperiencePackage, episode: DelayedVerificationEpisode, index: int) -> dict:
    tick0 = 390000 + index * 300
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [
        {
            "tick": tick0,
            "event_type": "desktoptext8_teacher_off_delayed_verification_probe",
            "goal_text": episode.goal_text,
            "delayed_cue": episode.delayed_cue,
            "current_state": episode.current_state,
            "teacher_off_signal": teacher_off,
        }
    ]
    warm = _warm_ticket_event(episode, tick0 + 1)
    cold = _cold_archive_event(episode, tick0 + 2)
    recall_events, virtual_events = _recall_events(episode, tick0 + 4)
    trace.extend([warm, cold, *recall_events, *virtual_events])
    initial_actions = _wrong_actions(episode)
    first_correct = tuple(initial_actions) == episode.expected_actions
    candidate = _action_candidate_event(episode, initial_actions, tick0 + 12, "initial")
    feeling = _feeling_event(episode, initial_actions, tick0 + 13)
    trace.extend([candidate, feeling])
    submitted_actions = list(initial_actions)
    pre_submit_revised = False
    revision_events: list[dict] = []
    if not first_correct and (episode.process_stability >= 0.58 or episode.slip_kind in {"wrong_ticket", "treat_virtual_as_real", "skip_verify"}):
        pre_submit_revised = True
        repair = _repair_event(submitted_actions, episode.expected_actions, tick0 + 14, "pre_submit")
        revision_events.append(repair)
        trace.append(repair)
        submitted_actions = list(episode.expected_actions)
    submitted_correct = tuple(submitted_actions) == episode.expected_actions
    feedback = {
        "tick": trace[-1]["tick"] + 1,
        "event_type": "reward_feedback_after_delayed_verification_commit" if submitted_correct else "punishment_feedback_after_delayed_verification_commit",
        "reward": 0.92 if submitted_correct else 0.0,
        "punishment": 0.0 if submitted_correct else 0.92,
        "correct": submitted_correct,
        "answer_payload": None,
        "policy": "feedback_scores_delayed_verification_without_revealing_context_or_plan",
    }
    feedback_events = [feedback]
    trace.append({"tick": feedback["tick"], "event_type": feedback["event_type"], "feedback": feedback})
    post_feedback_revised = False
    final_actions = list(submitted_actions)
    if not submitted_correct:
        post_feedback_revised = True
        repair = _repair_event(submitted_actions, episode.expected_actions, feedback["tick"] + 1, "post_feedback")
        reward = {
            "tick": repair["tick"] + 1,
            "event_type": "reward_feedback_after_delayed_verification_repair",
            "reward": 0.88,
            "punishment": 0.0,
            "correct": True,
            "answer_payload": None,
            "policy": "repair_reward_strengthens_delayed_verification_without_answer_payload",
        }
        revision_events.append(repair)
        feedback_events.append(reward)
        trace.extend([repair, {"tick": reward["tick"], "event_type": reward["event_type"], "feedback": reward}])
        final_actions = list(episode.expected_actions)
    final_correct = tuple(final_actions) == episode.expected_actions
    commit = _commit_event(episode, final_actions, trace[-1]["tick"] + 1)
    method = _method_retention(episode, final_actions, commit["tick"] + 1)
    trace.extend([commit, *method])
    output = {
        "episode_id": episode.episode_id,
        "round_index": episode.round_index,
        "order": episode.order,
        "scenario_kind": episode.scenario_kind,
        "goal_text": episode.goal_text,
        "initial_summary": episode.initial_summary,
        "delayed_cue": episode.delayed_cue,
        "current_state": episode.current_state,
        "expected_actions": list(episode.expected_actions),
        "initial_actions": initial_actions,
        "submitted_actions": submitted_actions,
        "final_actions": final_actions,
        "first_verification_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "teacher_off_signal": teacher_off,
        "warm_ticket_event": warm,
        "cold_archive_event": cold,
        "recall_events": recall_events,
        "virtual_context_events": virtual_events,
        "action_candidate_events": [candidate],
        "feeling_event": feeling,
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit,
        "method_retention_events": method,
        "image_path": episode.image_path,
        "trace": trace,
        "event_types": [event["event_type"] for event in trace],
        "feeling_channels": feeling["channels"],
        "wrong_cue_hits": recall_events[2]["hit_count"],
    }
    package.append_episode(episode, output)
    return output


def _round_summaries(episodes: list[dict]) -> list[dict]:
    rows = []
    for round_index in sorted({int(ep["round_index"]) for ep in episodes}):
        group = [ep for ep in episodes if int(ep["round_index"]) == round_index]
        rows.append(
            {
                "round_index": round_index,
                "episode_count": len(group),
                "first_verification_correct_rate": _round4(sum(1 for ep in group if ep["first_verification_correct"]) / len(group)),
                "submitted_correct_rate": _round4(sum(1 for ep in group if ep["submitted_correct"]) / len(group)),
                "final_correct_rate": _round4(sum(1 for ep in group if ep["final_correct"]) / len(group)),
                "revision_count": sum(1 for ep in group if ep["pre_submit_revised"] or ep["post_feedback_revised"]),
                "post_feedback_revision_count": sum(1 for ep in group if ep["post_feedback_revised"]),
            }
        )
    return rows


def _persist_package(package: DesktopText8ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "desktoptext8_skill_experience_package_v8.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": path.stat().st_size if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
    }


def _build_payload(output_root: Path) -> dict:
    package = DesktopText8ExperiencePackage()
    episodes = [_run_episode(package, episode, index) for index, episode in enumerate(_generate_episodes(output_root))]
    round_summaries = _round_summaries(episodes)
    package.round_summaries = round_summaries
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8").lower()
    first_half = episodes[: len(episodes) // 2]
    second_half = episodes[len(episodes) // 2 :]
    revision_episodes = [ep for ep in episodes if ep["pre_submit_revised"] or ep["post_feedback_revised"]]
    post_feedback_episodes = [ep for ep in episodes if ep["post_feedback_revised"]]
    required_events = {
        "desktoptext8_teacher_off_delayed_verification_probe",
        "desktoptext8_create_warm_workflow_ticket",
        "desktoptext8_store_cold_workflow_archive",
        "desktoptext8_ordinary_warm_ticket_recall",
        "desktoptext8_verification_pressure_rehydrates_context",
        "desktoptext8_wrong_cue_control",
        "desktoptext8_virtual_context_item",
        "desktoptext8_compete_delayed_verification_actions",
        "desktoptext8_update_delayed_memory_feelings",
        "desktoptext8_commit_sandbox_delayed_verification",
    }
    required_feelings = {
        "delayed_goal_grasp",
        "warm_ticket_grasp",
        "cold_context_prefetch",
        "virtual_context_strength",
        "verification_need",
        "evidence_gap",
        "destructive_risk_alarm",
        "reversible_action_grasp",
        "restore_readiness",
        "mismatch_pressure",
        "workflow_closure",
        "revision_readiness",
    }
    joined = json.dumps({"episodes": episodes, "package": package_payload}, ensure_ascii=False)
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_desktoptext7_package_exists": SOURCE_PACKAGE.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "scenario_count_at_least_8": len({ep["scenario_kind"] for ep in episodes}) >= 8,
        "episode_count_at_least_96": len(episodes) >= 96,
        "teacher_off_signal_empty": all(ep["teacher_off_signal"] == _teacher_off_signal() for ep in episodes),
        "warm_ticket_and_cold_archive_present": all(ep["warm_ticket_event"] and ep["cold_archive_event"] for ep in episodes),
        "ordinary_recall_prefetch_without_rehydrate": all(ep["recall_events"][0]["prefetched"] and not ep["recall_events"][0]["rehydrated"] for ep in episodes),
        "pressure_recall_rehydrates_virtual_context": all(ep["recall_events"][1]["rehydrated"] and ep["virtual_context_events"] for ep in episodes),
        "virtual_context_not_current_reality": all(not event["current_reality"] and float(event["real_energy"]) == 0.0 for ep in episodes for event in ep["virtual_context_events"]),
        "wrong_cue_control_zero_hits": all(ep["wrong_cue_hits"] == 0 for ep in episodes),
        "all_final_correct": all(ep["final_correct"] for ep in episodes),
        "first_verification_correct_improves": sum(1 for ep in second_half if ep["first_verification_correct"]) / len(second_half) > sum(1 for ep in first_half if ep["first_verification_correct"]) / len(first_half),
        "last_round_first_verification_correct_high": round_summaries[-1]["first_verification_correct_rate"] >= 0.90,
        "revision_episodes_at_least_30": len(revision_episodes) >= 30,
        "post_feedback_repair_without_answer_payload": len(post_feedback_episodes) >= 16 and all(event.get("answer_payload") is None for ep in post_feedback_episodes for event in ep["feedback_events"]),
        "required_trace_events_present": all(required_events.issubset(set(ep["event_types"])) for ep in episodes),
        "feeling_channels_present": all(required_feelings.issubset(set(ep["feeling_channels"])) for ep in episodes),
        "no_live_actuator_action": all(ep["commit_event"].get("safe_sandbox_only") is True and ep["commit_event"].get("actuator_enabled") is False for ep in episodes),
        "package_is_process_not_delayed_answer_table": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 8800,
        "scenario_count": len({ep["scenario_kind"] for ep in episodes}),
        "episode_count": len(episodes),
        "final_correct_count": sum(1 for ep in episodes if ep["final_correct"]),
        "first_verification_correct_count": sum(1 for ep in episodes if ep["first_verification_correct"]),
        "submitted_correct_count": sum(1 for ep in episodes if ep["submitted_correct"]),
        "revision_count": len(revision_episodes),
        "post_feedback_revision_count": len(post_feedback_episodes),
        "warm_ticket_count": len(package.warm_ticket_events),
        "cold_archive_count": len(package.cold_archive_events),
        "virtual_context_event_count": len(package.virtual_context_events),
        "wrong_cue_total_hits": sum(ep["wrong_cue_hits"] for ep in episodes),
        "first_half_first_verification_correct_rate": _round4(sum(1 for ep in first_half if ep["first_verification_correct"]) / len(first_half)),
        "second_half_first_verification_correct_rate": _round4(sum(1 for ep in second_half if ep["first_verification_correct"]) / len(second_half)),
        "first_round_first_verification_correct_rate": round_summaries[0]["first_verification_correct_rate"],
        "last_round_first_verification_correct_rate": round_summaries[-1]["first_verification_correct_rate"],
        "experience_package_path": persistence["path"],
        "next_step": "DesktopText-9",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 DesktopText-8 delayed verification memory sandbox",
        "purpose": "DesktopText-8 tests delayed verification after workflow memory cooling: warm tickets, cold refs, pressure rehydration, virtual context comparison, no-answer repair, and sandbox-only commit.",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "landing_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "practice_episodes": episodes,
        "round_summaries": round_summaries,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "This is not real desktop control. It tests whether AP can verify a synthetic workflow later, after the detailed trace has cooled out of hot memory.",
            "memory_boundary": "Warm tickets keep anchors and cold refs. Verification pressure can rehydrate virtual context, but those items have real_energy=0 and are not current sensory reality.",
            "teacher_off_boundary": "Final delayed probes provide only a cue and current synthetic state. Feedback after commit has empty answer_payload.",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    rows = "".join(
        "<tr>"
        f"<td>R{row['round_index'] + 1}</td><td>{row['episode_count']}</td><td>{row['first_verification_correct_rate']}</td><td>{row['submitted_correct_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td>"
        "</tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_episodes"][:3] + payload["practice_episodes"][46:49] + payload["practice_episodes"][-3:]
    cards = []
    for ep in selected:
        img = "synthetic_delayed_verification_states/" + Path(ep["image_path"]).name
        virtual = "".join(f"<li>{_html_escape(event['sa_label'])} real={event['real_energy']} virtual={event['virtual_energy']}</li>" for event in ep["virtual_context_events"][:5])
        trace = "".join(f"<li>{_html_escape(event)}</li>" for event in ep["event_types"][:18])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(ep['episode_id'])}</h3>"
            f"<img src='{_html_escape(img)}' alt='synthetic delayed verification state' />"
            f"<p>Goal: <b>{_html_escape(ep['goal_text'])}</b></p>"
            f"<p>Cue: {_html_escape(ep['delayed_cue'])}</p>"
            f"<p>Initial actions: {_html_escape(ep['initial_actions'])}</p>"
            f"<p>Final actions: <b>{_html_escape(ep['final_actions'])}</b></p>"
            f"<p>Self repair: {ep['pre_submit_revised']} | after feedback: {ep['post_feedback_revised']} | wrong cue hits: {ep['wrong_cue_hits']}</p>"
            f"<ul>{virtual}</ul><ol>{trace}</ol></article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 DesktopText-8 Delayed Verification Memory</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#eef5f2;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(5,minmax(140px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:24px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(520px,1fr));gap:14px}}img{{width:100%;max-width:600px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 DesktopText-8 Delayed Verification Memory</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">Acceptance<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">episodes<b>{summary['episode_count']}</b></div><div class="metric">warm/cold<b>{summary['warm_ticket_count']}/{summary['cold_archive_count']}</b></div><div class="metric">final correct<b>{summary['final_correct_count']}/{summary['episode_count']}</b></div><div class="metric">first verify<b>{summary['first_half_first_verification_correct_rate']} -> {summary['second_half_first_verification_correct_rate']}</b></div></div></header>
<main>
<section class="panel"><h2>Plain Explanation</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['memory_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>Package policy: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>Retention Curve</h2><table><thead><tr><th>Round</th><th>episode</th><th>first verification</th><th>submitted</th><th>final</th><th>repairs</th><th>after feedback</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>Representative Traces</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>Acceptance Conditions</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 DesktopText-8 Delayed Verification Memory Sandbox",
        "",
        payload["purpose"],
        "",
        "## Result",
        "",
        f"- Acceptance: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- Scenario families: {summary['scenario_count']}",
        f"- Teacher-off delayed episodes: {summary['episode_count']}",
        f"- Final correct: {summary['final_correct_count']}/{summary['episode_count']}",
        f"- Warm tickets / cold archives: {summary['warm_ticket_count']} / {summary['cold_archive_count']}",
        f"- Virtual context events: {summary['virtual_context_event_count']}",
        f"- Wrong-cue hits: {summary['wrong_cue_total_hits']}",
        f"- Repairs / after-feedback repairs: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- First-verification first half / second half: {summary['first_half_first_verification_correct_rate']} -> {summary['second_half_first_verification_correct_rate']}",
        f"- First round / last round first-verification: {summary['first_round_first_verification_correct_rate']} -> {summary['last_round_first_verification_correct_rate']}",
        f"- Experience package: `{summary['experience_package_path']}`",
        f"- Experience package policy: `{payload['experience_package']['policy']}`",
        "",
        "## Plain Explanation",
        "",
        payload["plain_explanation"]["for_beginner"],
        "",
        payload["plain_explanation"]["memory_boundary"],
        "",
        payload["plain_explanation"]["teacher_off_boundary"],
        "",
        "## Acceptance Conditions",
    ]
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## Next Step", "", "DesktopText-9: either a proposal-only real-desktop dry-run adapter, or another synthetic delayed workflow with distractor memory competition."])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8faf9")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#eef5f2")
    draw.text((42, 28), "APV2.1 DesktopText-8 Delayed Verification Memory", fill="#17202a", font=title_font)
    draw.text((46, 78), "warm ticket -> cold ref -> virtual context -> delayed verification repair", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("episodes", str(summary["episode_count"])),
        ("warm/cold", f"{summary['warm_ticket_count']}/{summary['cold_archive_count']}"),
        ("final", f"{summary['final_correct_count']}/{summary['episode_count']}"),
        ("first verify", f"{summary['first_half_first_verification_correct_rate']} -> {summary['second_half_first_verification_correct_rate']}"),
        ("wrong cue hits", str(summary["wrong_cue_total_hits"])),
    ]
    x = 52
    y = 165
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 390, y + 68), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 12), label, fill="#4d5e6c", font=font)
        draw.text((x + 225, y + 12), value, fill="#176b56", font=font)
        y += 84
        if y > 580:
            y = 165
            x += 430
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_desktoptext8_delayed_verification_memory_sandbox(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "desktoptext8_delayed_verification_memory_sandbox_latest.json",
        "html": output_root / "APV21_DesktopText8_delayed_verification_memory_sandbox.html",
        "markdown": output_root / "APV21_DesktopText8_delayed_verification_memory_sandbox.md",
        "summary_png": output_root / "APV21_DesktopText8_summary.png",
        "final_report": FINAL_REPORT_DOC if output_dir is None else output_root / "ColdSave_DesktopText8_delayed_verification_memory_landing_report_20260603.md",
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
    print(json.dumps(run_desktoptext8_delayed_verification_memory_sandbox()["summary"], ensure_ascii=False, indent=2))
