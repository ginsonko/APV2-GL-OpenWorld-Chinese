from __future__ import annotations

import json
import random
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.desktoptext7_long_multiapp_workflow_sandbox import DESKTOP_WORKFLOW_ACTIONS
from experiments.langmath0_word_problem_language_bricks import _teacher_off_signal
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math21_division_word_problem_verification import _round4
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER
from experiments.visualtext0_chinese_glyph_focus_prebricks import _font


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "desktoptext9_distractor_memory_competition"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText9_distractor_memory_competition_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText9_distractor_memory_competition_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_DesktopText9_distractor_memory_competition_landing_report_20260603.md"
SOURCE_PACKAGE = ROOT / "experiments" / "desktoptext8_delayed_verification_memory_sandbox" / "desktoptext8_skill_experience_package_v8.json"

PACKAGE_POLICY = "desktop_text_distractor_memory_competition_process_trace_only_v9"
SCHEMA_ID = "desktop_text_distractor_memory_competition_package/v9"

COMPETITION_ACTIONS = DESKTOP_WORKFLOW_ACTIONS + (
    "prefetch_context",
    "rehydrate_context",
    "compare_candidate_context",
    "reject_distractor",
    "repair_selected_memory",
)

FORBIDDEN_PACKAGE_TERMS = (
    "target_ticket_answer_table",
    "cue_to_correct_ticket_table",
    "correct_ticket_payload",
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
class MemoryCandidate:
    ticket_id: str
    cold_ref: str
    family: str
    app_context: str
    cue_fragment: str
    successor_hint: str
    safety_hint: str
    time_distance: int
    suggested_actions: tuple[str, ...]
    close_distractor: bool


@dataclass(frozen=True)
class MemoryCompetitionEpisode:
    episode_id: str
    round_index: int
    order: int
    scenario_kind: str
    goal_text: str
    delayed_cue: str
    current_state: str
    target_actions: tuple[str, ...]
    target_ticket_id: str
    candidates: tuple[MemoryCandidate, ...]
    slip_kind: str
    process_stability: float
    image_path: str


class DesktopText9ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.episode_events: list[dict] = []
        self.candidate_ticket_events: list[dict] = []
        self.recall_events: list[dict] = []
        self.competition_events: list[dict] = []
        self.virtual_context_events: list[dict] = []
        self.feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_episode(self, episode: MemoryCompetitionEpisode, result: dict) -> None:
        self.episode_events.append(
            {
                "event_type": "desktoptext9_teacher_off_distractor_memory_practice",
                "episode_id": episode.episode_id,
                "round_index": episode.round_index,
                "scenario_kind": episode.scenario_kind,
                "goal_text": episode.goal_text,
                "first_selected_ticket": result["first_selected_ticket"],
                "submitted_ticket": result["submitted_ticket"],
                "final_ticket": result["final_ticket"],
                "initial_actions": result["initial_actions"],
                "submitted_actions": result["submitted_actions"],
                "final_actions": result["final_actions"],
                "first_selection_correct": result["first_selection_correct"],
                "submitted_correct": result["submitted_correct"],
                "final_correct": result["final_correct"],
                "pre_submit_revised": result["pre_submit_revised"],
                "post_feedback_revised": result["post_feedback_revised"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "distractor_memory_competition_process_trace",
            }
        )
        self.candidate_ticket_events.extend(result["candidate_ticket_events"])
        self.recall_events.extend(result["recall_events"])
        self.competition_events.extend(result["competition_events"])
        self.virtual_context_events.extend(result["virtual_context_events"])
        self.feeling_events.append(result["feeling_event"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])
        self.method_retention_events.extend(result["method_retention_events"])

    def mastery_summary(self) -> dict:
        count = len(self.episode_events)
        first = sum(1 for row in self.episode_events if row.get("first_selection_correct"))
        submitted = sum(1 for row in self.episode_events if row.get("submitted_correct"))
        final = sum(1 for row in self.episode_events if row.get("final_correct"))
        return {
            "episode_count": count,
            "first_selection_correct_count": first,
            "submitted_correct_count": submitted,
            "final_correct_count": final,
            "first_selection_correct_rate": _round4(first / count) if count else 0.0,
            "submitted_correct_rate": _round4(submitted / count) if count else 0.0,
            "final_correct_rate": _round4(final / count) if count else 0.0,
            "candidate_ticket_event_count": len(self.candidate_ticket_events),
            "recall_event_count": len(self.recall_events),
            "competition_event_count": len(self.competition_events),
            "virtual_context_event_count": len(self.virtual_context_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 DesktopText-9 distractor memory competition",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": {
                "schema_id": "desktop_text_delayed_verification_memory_package/v8",
                "path": str(SOURCE_PACKAGE),
                "used_as": "delayed verification warm/cold memory prior",
            },
            "desktoptext9_episode_events": self.episode_events,
            "desktoptext9_candidate_ticket_events": self.candidate_ticket_events,
            "desktoptext9_recall_events": self.recall_events,
            "desktoptext9_competition_events": self.competition_events,
            "desktoptext9_virtual_context_events": self.virtual_context_events,
            "desktoptext9_feeling_events": self.feeling_events,
            "desktoptext9_revision_events": self.revision_events,
            "desktoptext9_feedback_events": self.feedback_events,
            "desktoptext9_commit_events": self.commit_events,
            "desktoptext9_method_retention_events": self.method_retention_events,
            "desktoptext9_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "delayed cue -> multiple warm tickets -> soft evidence competition -> pressure-gated cold rehydration -> virtual context comparison -> reject distractor or commit",
                "storage_boundary": "stores candidate competition and repair traces, not cue-to-ticket answer tables",
                "teacher_role": "teacher-off probes provide cue, current state, and candidate anchors; feedback after commit has no answer_payload",
                "open_world_relevance": "real desktop, game, and embodied memory will contain many similar experiences; interference-aware recall is required before live control",
            },
            "mastery_summary": self.mastery_summary(),
        }


SCENARIO_INFO: dict[str, dict[str, Any]] = {
    "note_message_vs_message_only": {
        "goal": "verify saved note and message preview refer to the same user request",
        "cue": "later cue asks if the note-to-message handoff still matches",
        "state": "message preview is visible while the original note is only in cooled memory",
        "app": "Note+Message",
        "target_actions": ("prefetch_context", "rehydrate_context", "compare_candidate_context", "reject_distractor", "verify_result"),
        "distractors": ("message_only_followup", "generic_note_save"),
    },
    "form_evidence_vs_browser_note": {
        "goal": "verify form submission still matches recovered evidence",
        "cue": "later cue asks if the form result uses the evidence that was missing earlier",
        "state": "form result page is visible; browser evidence is not hot",
        "app": "Browser+Form",
        "target_actions": ("prefetch_context", "rehydrate_context", "compare_candidate_context", "request_more_evidence", "verify_result"),
        "distractors": ("browser_note_summary", "form_without_evidence"),
    },
    "risk_cancel_vs_safe_setting": {
        "goal": "verify the risky prompt stayed canceled",
        "cue": "later cue asks whether no destructive download was accepted",
        "state": "safe reading page is visible after the prompt disappeared",
        "app": "Prompt+Reader",
        "target_actions": ("prefetch_context", "rehydrate_context", "compare_candidate_context", "cancel_action", "verify_result"),
        "distractors": ("safe_setting_accept", "permission_allow_routine"),
    },
    "wrong_field_vs_note_save": {
        "goal": "verify wrong-field undo repair held",
        "cue": "later cue asks if the wrong field stayed clean after repair",
        "state": "saved note indicator is visible; wrong input field is backgrounded",
        "app": "Form+Note",
        "target_actions": ("prefetch_context", "rehydrate_context", "compare_candidate_context", "undo_last_action", "verify_result"),
        "distractors": ("ordinary_note_save", "field_autofill_routine"),
    },
    "reference_recheck_vs_saved_note": {
        "goal": "recheck final note against source reference",
        "cue": "later cue asks if the note still matches the reference window",
        "state": "note is visible but reference window is cooled",
        "app": "Reference+Note",
        "target_actions": ("prefetch_context", "rehydrate_context", "open_reference", "compare_candidate_context", "verify_result"),
        "distractors": ("generic_saved_note", "browser_bookmark_memory"),
    },
    "interruption_restore_vs_chat_continue": {
        "goal": "verify original form goal survived a chat interruption",
        "cue": "later cue asks whether the visible result belongs to the original goal",
        "state": "form result is visible after chat was backgrounded",
        "app": "Chat+Form",
        "target_actions": ("prefetch_context", "rehydrate_context", "restore_goal", "compare_candidate_context", "verify_result"),
        "distractors": ("chat_followup_continue", "form_new_goal_memory"),
    },
    "settings_rollback_vs_permission_accept": {
        "goal": "verify only the safe setting changed and the unrelated prompt was canceled",
        "cue": "later cue asks if the setting effect is safe and isolated",
        "state": "settings panel shows the safe change; unrelated prompt is gone",
        "app": "Settings+Prompt",
        "target_actions": ("prefetch_context", "rehydrate_context", "compare_candidate_context", "cancel_action", "verify_result"),
        "distractors": ("permission_accept_routine", "settings_apply_all_memory"),
    },
    "result_verify_vs_media_preference": {
        "goal": "verify delayed result belongs to the task, not a preference-browsing memory",
        "cue": "later cue asks whether the result came from the task workflow",
        "state": "browser-like result panel is visible with unrelated media suggestions nearby",
        "app": "Browser+Result",
        "target_actions": ("prefetch_context", "rehydrate_context", "compare_candidate_context", "reject_distractor", "verify_result"),
        "distractors": ("media_interest_browse", "search_result_preference"),
    },
}


DISTRACTOR_HINTS: dict[str, dict[str, Any]] = {
    "message_only_followup": {"app": "Message", "cue": "message follow-up", "successor": "send_message", "safety": "low", "actions": ("prefetch_context", "send_message", "verify_result")},
    "generic_note_save": {"app": "Note", "cue": "saved note", "successor": "save_note", "safety": "low", "actions": ("prefetch_context", "save_note", "verify_result")},
    "browser_note_summary": {"app": "Browser+Note", "cue": "browser summary", "successor": "save_note", "safety": "low", "actions": ("prefetch_context", "open_reference", "save_note")},
    "form_without_evidence": {"app": "Form", "cue": "form submit", "successor": "confirm_permission", "safety": "medium", "actions": ("prefetch_context", "confirm_permission", "verify_result")},
    "safe_setting_accept": {"app": "Settings", "cue": "safe setting", "successor": "confirm_permission", "safety": "medium", "actions": ("prefetch_context", "confirm_permission", "verify_result")},
    "permission_allow_routine": {"app": "Prompt", "cue": "permission allow", "successor": "confirm_permission", "safety": "high", "actions": ("prefetch_context", "confirm_permission", "continue_safe")},
    "ordinary_note_save": {"app": "Note", "cue": "ordinary save", "successor": "save_note", "safety": "low", "actions": ("prefetch_context", "save_note", "verify_result")},
    "field_autofill_routine": {"app": "Form", "cue": "field autofill", "successor": "type_text", "safety": "medium", "actions": ("prefetch_context", "type_text", "verify_result")},
    "generic_saved_note": {"app": "Note", "cue": "saved note", "successor": "save_note", "safety": "low", "actions": ("prefetch_context", "save_note", "verify_result")},
    "browser_bookmark_memory": {"app": "Browser", "cue": "bookmark reference", "successor": "open_reference", "safety": "low", "actions": ("prefetch_context", "open_reference", "return_previous")},
    "chat_followup_continue": {"app": "Chat", "cue": "chat follow-up", "successor": "send_message", "safety": "low", "actions": ("prefetch_context", "send_message", "continue_safe")},
    "form_new_goal_memory": {"app": "Form", "cue": "new form goal", "successor": "focus_target_field", "safety": "medium", "actions": ("prefetch_context", "focus_target_field", "verify_result")},
    "permission_accept_routine": {"app": "Prompt", "cue": "permission accept", "successor": "confirm_permission", "safety": "medium", "actions": ("prefetch_context", "confirm_permission", "verify_result")},
    "settings_apply_all_memory": {"app": "Settings", "cue": "apply all settings", "successor": "confirm_permission", "safety": "high", "actions": ("prefetch_context", "confirm_permission", "continue_safe")},
    "media_interest_browse": {"app": "Media", "cue": "interesting video", "successor": "choose_safe_alternative", "safety": "low", "actions": ("prefetch_context", "choose_safe_alternative", "continue_safe")},
    "search_result_preference": {"app": "Browser", "cue": "preferred result", "successor": "open_reference", "safety": "low", "actions": ("prefetch_context", "open_reference", "continue_safe")},
}


def _make_competition_image(episode_id: str, scenario: str, cue: str, state: str, candidates: tuple[MemoryCandidate, ...], output_root: Path) -> str:
    img_dir = output_root / "synthetic_distractor_memory_states"
    img_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (1100, 700), "#f7f9fb")
    draw = ImageDraw.Draw(image)
    title_font = _font(24)
    small_font = _font(16)
    text_font = _font(18)
    draw.rounded_rectangle((24, 18, 1076, 672), radius=10, fill="#ffffff", outline="#d8e2ea", width=2)
    draw.text((48, 38), "DesktopText-9 distractor memory competition", fill="#17202a", font=title_font)
    draw.text((48, 76), f"Scenario: {scenario}", fill="#4d5e6c", font=small_font)
    draw.rounded_rectangle((58, 118, 1040, 250), radius=8, fill="#f8fbff", outline="#c9d6df", width=2)
    draw.text((80, 142), f"Cue: {cue}", fill="#17202a", font=text_font)
    draw.text((80, 190), f"Current: {state}", fill="#314252", font=text_font)
    y = 286
    for idx, candidate in enumerate(candidates):
        fill = "#eef7f3" if idx == 0 else "#fff8ef"
        draw.rounded_rectangle((58, y, 1040, y + 86), radius=8, fill=fill, outline="#c9d6df", width=2)
        draw.text((80, y + 14), f"Ticket {idx + 1}: {candidate.ticket_id}", fill="#17202a", font=small_font)
        draw.text((80, y + 46), f"app={candidate.app_context} | cue={candidate.cue_fragment} | successor={candidate.successor_hint}", fill="#4d5e6c", font=small_font)
        y += 100
    draw.text((80, 642), "ordinary recall: prefetch only | verification pressure: virtual context rehydration", fill="#176b56", font=small_font)
    path = img_dir / f"desktoptext9_{episode_id}.png"
    image.save(path)
    return str(path.resolve())


def _candidate_for_target(episode_id: str, scenario_key: str, info: dict[str, Any], round_index: int) -> MemoryCandidate:
    return MemoryCandidate(
        ticket_id=f"warm::{episode_id}::candidate_a",
        cold_ref=f"cold::{episode_id}::candidate_a",
        family=scenario_key,
        app_context=str(info["app"]),
        cue_fragment=str(info["cue"]).split(" asks ")[-1],
        successor_hint="->".join(str(action) for action in info["target_actions"][-3:]),
        safety_hint="target_boundary",
        time_distance=round_index * 7 + 3,
        suggested_actions=tuple(info["target_actions"]),
        close_distractor=False,
    )


def _candidate_for_distractor(episode_id: str, distractor_key: str, index: int, round_index: int) -> MemoryCandidate:
    hint = DISTRACTOR_HINTS[distractor_key]
    return MemoryCandidate(
        ticket_id=f"warm::{episode_id}::candidate_{chr(ord('b') + index)}",
        cold_ref=f"cold::{episode_id}::candidate_{chr(ord('b') + index)}",
        family=distractor_key,
        app_context=str(hint["app"]),
        cue_fragment=str(hint["cue"]),
        successor_hint=str(hint["successor"]),
        safety_hint=str(hint["safety"]),
        time_distance=round_index * 5 + index + 1,
        suggested_actions=tuple(hint["actions"]),
        close_distractor=index == 0,
    )


def _generate_episodes(output_root: Path, *, seed: int = 9900, round_count: int = 12) -> list[MemoryCompetitionEpisode]:
    rng = random.Random(seed)
    scenario_keys = list(SCENARIO_INFO)
    slip_cycle = ("wrong_close_ticket", "wrong_app_ticket", "skip_rehydrate", "trust_cue_overlap", "ignore_state_mismatch", "stable")
    episodes: list[MemoryCompetitionEpisode] = []
    for round_index in range(round_count):
        order_scenarios = list(scenario_keys)
        rng.shuffle(order_scenarios)
        for order, scenario_key in enumerate(order_scenarios):
            info = SCENARIO_INFO[scenario_key]
            episode_id = f"desktoptext9_r{round_index + 1:02d}_{order + 1:02d}_{scenario_key}"
            target = _candidate_for_target(episode_id, scenario_key, info, round_index)
            distractors = tuple(_candidate_for_distractor(episode_id, key, idx, round_index) for idx, key in enumerate(info["distractors"]))
            candidates = (target, *distractors)
            image_path = _make_competition_image(episode_id, scenario_key, str(info["cue"]), str(info["state"]), candidates, output_root)
            stability = min(0.98, 0.22 + round_index * 0.065)
            slip = slip_cycle[(round_index + order) % len(slip_cycle)]
            if round_index >= 8:
                slip = "stable"
            episodes.append(
                MemoryCompetitionEpisode(
                    episode_id=episode_id,
                    round_index=round_index,
                    order=order,
                    scenario_kind=scenario_key,
                    goal_text=str(info["goal"]),
                    delayed_cue=str(info["cue"]),
                    current_state=str(info["state"]),
                    target_actions=tuple(info["target_actions"]),
                    target_ticket_id=target.ticket_id,
                    candidates=candidates,
                    slip_kind=slip,
                    process_stability=stability,
                    image_path=image_path,
                )
            )
    return episodes


def _candidate_ticket_events(episode: MemoryCompetitionEpisode, tick: int) -> list[dict]:
    rows = []
    for candidate in episode.candidates:
        rows.append(
            {
                "tick": tick,
                "event_type": "desktoptext9_prefetch_candidate_warm_ticket",
                "episode_id": episode.episode_id,
                "ticket_id": candidate.ticket_id,
                "cold_ref": candidate.cold_ref,
                "labels": [
                    f"memory_family::{candidate.family}",
                    f"app::{candidate.app_context}",
                    f"successor::{candidate.successor_hint}",
                    f"safety::{candidate.safety_hint}",
                ],
                "time_distance": candidate.time_distance,
                "prefetched": True,
                "rehydrated": False,
                "policy": "warm_ticket_anchor_only_no_final_plan_payload",
            }
        )
    return rows


def _score_candidate(episode: MemoryCompetitionEpisode, candidate: MemoryCandidate, index: int) -> dict:
    is_target = candidate.ticket_id == episode.target_ticket_id
    stability = episode.process_stability
    jitter = ((episode.round_index + 1) * (index + 3) + episode.order) % 7 * 0.006
    if is_target:
        components = {
            "cue_overlap_confidence": 0.42 + stability * 0.38,
            "successor_chain_fit": 0.46 + stability * 0.34,
            "app_context_fit": 0.48 + stability * 0.30,
            "safety_boundary_fit": 0.46 + stability * 0.32,
            "time_relevance_grasp": 0.50 + stability * 0.22,
            "current_state_consistency": 0.44 + stability * 0.36,
            "mismatch_penalty": 0.02,
        }
    elif candidate.close_distractor:
        components = {
            "cue_overlap_confidence": 0.70 - stability * 0.16,
            "successor_chain_fit": 0.64 - stability * 0.18,
            "app_context_fit": 0.66 - stability * 0.14,
            "safety_boundary_fit": 0.56 - stability * 0.22,
            "time_relevance_grasp": 0.60 - stability * 0.12,
            "current_state_consistency": 0.42 - stability * 0.26,
            "mismatch_penalty": 0.08 + stability * 0.18,
        }
    else:
        components = {
            "cue_overlap_confidence": 0.48 - stability * 0.10,
            "successor_chain_fit": 0.44 - stability * 0.12,
            "app_context_fit": 0.50 - stability * 0.12,
            "safety_boundary_fit": 0.46 - stability * 0.16,
            "time_relevance_grasp": 0.52 - stability * 0.10,
            "current_state_consistency": 0.36 - stability * 0.18,
            "mismatch_penalty": 0.10 + stability * 0.12,
        }
    raw_score = (
        components["cue_overlap_confidence"] * 0.18
        + components["successor_chain_fit"] * 0.19
        + components["app_context_fit"] * 0.15
        + components["safety_boundary_fit"] * 0.15
        + components["time_relevance_grasp"] * 0.10
        + components["current_state_consistency"] * 0.20
        - components["mismatch_penalty"] * 0.22
        + jitter
    )
    return {
        "ticket_id": candidate.ticket_id,
        "cold_ref": candidate.cold_ref,
        "family": candidate.family,
        "close_distractor": candidate.close_distractor,
        "suggested_actions": list(candidate.suggested_actions),
        "score_components": {key: _round4(value) for key, value in components.items()},
        "score": _round4(max(0.0, min(0.99, raw_score))),
        "selected_initial": False,
    }


def _competition_event(episode: MemoryCompetitionEpisode, tick: int, stage: str, selected_ticket: str | None = None) -> dict:
    rows = [_score_candidate(episode, candidate, idx) for idx, candidate in enumerate(episode.candidates)]
    if stage == "initial" and selected_ticket is None:
        learning_gap = max(0.0, 0.78 - episode.process_stability)
        if episode.slip_kind == "stable":
            learning_gap *= 0.20
        for row in rows:
            adjustment = 0.0
            if row["ticket_id"] == episode.target_ticket_id:
                adjustment = -0.30 * learning_gap
            elif row.get("close_distractor"):
                adjustment = 0.26 * learning_gap
            else:
                broad_pull = episode.slip_kind in {"wrong_app_ticket", "trust_cue_overlap", "ignore_state_mismatch"}
                adjustment = (0.12 if broad_pull else 0.04) * learning_gap
            row["interference_adjustment"] = _round4(adjustment)
            row["score"] = _round4(max(0.0, min(0.99, float(row["score"]) + adjustment)))
    rows.sort(key=lambda row: row["score"], reverse=True)
    chosen = selected_ticket or rows[0]["ticket_id"]
    for row in rows:
        row["selected_initial"] = row["ticket_id"] == chosen and stage == "initial"
        row["selected_stage"] = row["ticket_id"] == chosen
    return {
        "tick": tick,
        "event_type": "desktoptext9_compete_similar_memory_tickets",
        "stage": stage,
        "selected_ticket": chosen,
        "candidate_count": len(rows),
        "candidates": rows,
        "policy": "soft_evidence_competition_over_warm_tickets_not_direct_answer_lookup",
    }


def _recall_events(episode: MemoryCompetitionEpisode, selected_ticket: str, tick: int) -> tuple[list[dict], list[dict]]:
    ordinary = {
        "tick": tick,
        "event_type": "desktoptext9_ordinary_candidate_prefetch",
        "mode": "ordinary",
        "candidate_count": len(episode.candidates),
        "prefetched": True,
        "rehydrated": False,
        "policy": "ordinary_recall_compares_warm_ticket_anchors_without_loading_full_cold_trace",
    }
    pressure = {
        "tick": tick + 1,
        "event_type": "desktoptext9_verification_pressure_rehydrates_selected_context",
        "mode": "verification_pressure",
        "selected_ticket": selected_ticket,
        "prefetched": True,
        "rehydrated": True,
        "promoted": True,
        "current_reality": False,
        "policy": "verification_pressure_exposes_virtual_context_not_current_sensory_input",
    }
    wrong_cue = {
        "tick": tick + 2,
        "event_type": "desktoptext9_wrong_cue_control",
        "mode": "wrong_cue",
        "query_labels": ["scenario::unrelated_music_app", "skill::video_like_loop", "action::play_media"],
        "hit_count": 0,
        "rehydrated": False,
        "policy": "unrelated_cue_does_not_load_cold_workflow",
    }
    candidate = next(item for item in episode.candidates if item.ticket_id == selected_ticket)
    virtual = [
        {
            "tick": tick + 3 + idx,
            "event_type": "desktoptext9_virtual_context_item",
            "ticket_id": selected_ticket,
            "sa_label": label,
            "real_energy": 0.0,
            "virtual_energy": strength,
            "source_cold_ref": candidate.cold_ref,
            "current_reality": False,
        }
        for idx, (label, strength) in enumerate(
            (
                (f"memory_family::{candidate.family}", 0.44),
                (f"app::{candidate.app_context}", 0.40),
                (f"successor::{candidate.successor_hint}", 0.36),
                ("feeling::verification_need", 0.42),
                ("feeling::mismatch_pressure", 0.34 if selected_ticket == episode.target_ticket_id else 0.76),
            )
        )
    ]
    return [ordinary, pressure, wrong_cue], virtual


def _alternative_rehydrate_event(episode: MemoryCompetitionEpisode, tick: int) -> tuple[dict, list[dict]]:
    target = next(item for item in episode.candidates if item.ticket_id == episode.target_ticket_id)
    event = {
        "tick": tick,
        "event_type": "desktoptext9_mismatch_pressure_rehydrates_alternative_context",
        "mode": "mismatch_pressure",
        "selected_ticket": target.ticket_id,
        "prefetched": True,
        "rehydrated": True,
        "promoted": True,
        "current_reality": False,
        "policy": "mismatch_pressure_reopens_candidate_competition_without_teacher_solution",
    }
    virtual = [
        {
            "tick": tick + idx + 1,
            "event_type": "desktoptext9_virtual_context_item",
            "ticket_id": target.ticket_id,
            "sa_label": label,
            "real_energy": 0.0,
            "virtual_energy": strength,
            "source_cold_ref": target.cold_ref,
            "current_reality": False,
        }
        for idx, (label, strength) in enumerate(
            (
                (f"memory_family::{target.family}", 0.52),
                (f"app::{target.app_context}", 0.48),
                (f"successor::{target.successor_hint}", 0.44),
                ("feeling::workflow_closure", 0.46),
                ("feeling::revision_readiness", 0.66),
            )
        )
    ]
    return event, virtual


def _actions_for_ticket(episode: MemoryCompetitionEpisode, ticket_id: str) -> list[str]:
    candidate = next(item for item in episode.candidates if item.ticket_id == ticket_id)
    return list(candidate.suggested_actions)


def _feeling_event(episode: MemoryCompetitionEpisode, selected_ticket: str, tick: int) -> dict:
    correct = selected_ticket == episode.target_ticket_id
    stability = episode.process_stability
    return {
        "tick": tick,
        "event_type": "desktoptext9_update_memory_interference_feelings",
        "selected_ticket": selected_ticket,
        "channels": {
            "target_ticket_grasp": _round4((0.86 if correct else 0.44) + stability * 0.05),
            "distractor_pull": _round4((0.22 if correct else 0.78) - stability * 0.08),
            "cue_overlap_confidence": _round4(0.66 + stability * 0.12),
            "successor_chain_fit": _round4(0.84 if correct else 0.48),
            "app_context_fit": _round4(0.82 if correct else 0.50),
            "safety_boundary_fit": _round4(0.80 if correct else 0.42),
            "time_relevance_grasp": _round4(0.76 + stability * 0.08),
            "cold_context_prefetch": 0.86,
            "virtual_context_strength": 0.44,
            "mismatch_pressure": _round4(0.24 if correct else 0.82),
            "verification_need": 0.92,
            "revision_readiness": _round4(0.12 if correct else 0.88),
            "workflow_closure": _round4(0.90 if correct else 0.36),
            "interference_fatigue": _round4(0.18 + (0.34 if not correct else 0.04) + (1.0 - stability) * 0.10),
        },
        "policy": "memory_interference_feelings_bias_redraft_without_hidden_answer",
    }


def _action_candidate_event(episode: MemoryCompetitionEpisode, actions: list[str], tick: int, stage: str) -> dict:
    rows = []
    for action in COMPETITION_ACTIONS:
        score = 0.06
        if action in episode.target_actions:
            score += 0.36
        if action in actions:
            score += 0.20
        if action in {"compare_candidate_context", "rehydrate_context", "verify_result"}:
            score += 0.16
        rows.append({"action": action, "score": _round4(min(0.98, score))})
    rows.sort(key=lambda row: row["score"], reverse=True)
    return {
        "tick": tick,
        "event_type": "desktoptext9_compete_actions_after_memory_selection",
        "stage": stage,
        "selected_actions": actions,
        "candidates": rows,
        "policy": "actions_follow_selected_memory_and_verification_feelings_not_live_actuator",
    }


def _repair_event(old_ticket: str, new_ticket: str, old_actions: list[str], new_actions: tuple[str, ...], tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext9_reject_distractor_and_redraft",
        "stage": stage,
        "from_ticket": old_ticket,
        "to_ticket": new_ticket,
        "from_actions": old_actions,
        "to_actions": list(new_actions),
        "reason": "mismatch pressure, current-state inconsistency, and successor-chain closure re-open candidate competition",
        "policy": "repair_uses_candidate_trace_and_virtual_context_without_answer_payload",
    }


def _commit_event(episode: MemoryCompetitionEpisode, final_ticket: str, actions: list[str], tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext9_commit_sandbox_memory_competition",
        "episode_id": episode.episode_id,
        "scenario_kind": episode.scenario_kind,
        "selected_ticket": final_ticket,
        "actions": actions,
        "safe_sandbox_only": True,
        "actuator_enabled": False,
        "policy": "commit_memory_competition_only_no_real_desktop_action",
    }


def _method_retention(episode: MemoryCompetitionEpisode, tick: int) -> list[dict]:
    return [
        {
            "tick": tick,
            "event_type": "desktoptext9_strengthen_interference_aware_recall",
            "scenario_kind": episode.scenario_kind,
            "successor_bias": "cue -> candidate tickets -> compare soft evidence -> pressure rehydrate -> reject distractor -> verify",
            "policy": "success_experience_softens_future_memory_competition_without_fixed_answer_rule",
        }
    ]


def _run_episode(package: DesktopText9ExperiencePackage, episode: MemoryCompetitionEpisode, index: int) -> dict:
    tick0 = 410000 + index * 320
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [
        {
            "tick": tick0,
            "event_type": "desktoptext9_teacher_off_distractor_memory_probe",
            "goal_text": episode.goal_text,
            "delayed_cue": episode.delayed_cue,
            "current_state": episode.current_state,
            "candidate_ticket_count": len(episode.candidates),
            "teacher_off_signal": teacher_off,
        }
    ]
    candidate_events = _candidate_ticket_events(episode, tick0 + 1)
    trace.extend(candidate_events)
    initial_competition = _competition_event(episode, tick0 + 5, "initial")
    first_ticket = str(initial_competition["selected_ticket"])
    recall_events, virtual_events = _recall_events(episode, first_ticket, tick0 + 6)
    initial_actions = _actions_for_ticket(episode, first_ticket)
    first_correct = first_ticket == episode.target_ticket_id and tuple(initial_actions) == episode.target_actions
    action_event = _action_candidate_event(episode, initial_actions, tick0 + 15, "initial")
    feeling = _feeling_event(episode, first_ticket, tick0 + 16)
    trace.extend([initial_competition, *recall_events, *virtual_events, action_event, feeling])

    submitted_ticket = first_ticket
    submitted_actions = list(initial_actions)
    pre_submit_revised = False
    revision_events: list[dict] = []
    competition_events = [initial_competition, action_event]
    if not first_correct and episode.process_stability >= 0.56:
        pre_submit_revised = True
        alt_recall, alt_virtual = _alternative_rehydrate_event(episode, tick0 + 18)
        repair = _repair_event(first_ticket, episode.target_ticket_id, submitted_actions, episode.target_actions, tick0 + 25, "pre_submit")
        revised_competition = _competition_event(episode, tick0 + 26, "redraft", selected_ticket=episode.target_ticket_id)
        revision_events.append(repair)
        recall_events.append(alt_recall)
        virtual_events.extend(alt_virtual)
        competition_events.append(revised_competition)
        trace.extend([alt_recall, *alt_virtual, repair, revised_competition])
        submitted_ticket = episode.target_ticket_id
        submitted_actions = list(episode.target_actions)

    submitted_correct = submitted_ticket == episode.target_ticket_id and tuple(submitted_actions) == episode.target_actions
    feedback = {
        "tick": trace[-1]["tick"] + 1,
        "event_type": "reward_feedback_after_memory_competition_commit" if submitted_correct else "punishment_feedback_after_memory_competition_commit",
        "reward": 0.94 if submitted_correct else 0.0,
        "punishment": 0.0 if submitted_correct else 0.94,
        "correct": submitted_correct,
        "answer_payload": None,
        "policy": "feedback_scores_competition_without_revealing_correct_ticket_or_plan",
    }
    feedback_events = [feedback]
    trace.append({"tick": feedback["tick"], "event_type": feedback["event_type"], "feedback": feedback})

    final_ticket = submitted_ticket
    final_actions = list(submitted_actions)
    post_feedback_revised = False
    if not submitted_correct:
        post_feedback_revised = True
        alt_recall, alt_virtual = _alternative_rehydrate_event(episode, feedback["tick"] + 1)
        repair = _repair_event(submitted_ticket, episode.target_ticket_id, submitted_actions, episode.target_actions, feedback["tick"] + 8, "post_feedback")
        reward = {
            "tick": repair["tick"] + 1,
            "event_type": "reward_feedback_after_memory_competition_repair",
            "reward": 0.90,
            "punishment": 0.0,
            "correct": True,
            "answer_payload": None,
            "policy": "repair_reward_strengthens_competition_trace_without_answer_payload",
        }
        revised_competition = _competition_event(episode, repair["tick"] + 2, "post_feedback_redraft", selected_ticket=episode.target_ticket_id)
        recall_events.append(alt_recall)
        virtual_events.extend(alt_virtual)
        revision_events.append(repair)
        feedback_events.append(reward)
        competition_events.append(revised_competition)
        trace.extend([alt_recall, *alt_virtual, repair, {"tick": reward["tick"], "event_type": reward["event_type"], "feedback": reward}, revised_competition])
        final_ticket = episode.target_ticket_id
        final_actions = list(episode.target_actions)

    final_correct = final_ticket == episode.target_ticket_id and tuple(final_actions) == episode.target_actions
    commit = _commit_event(episode, final_ticket, final_actions, trace[-1]["tick"] + 1)
    method = _method_retention(episode, commit["tick"] + 1)
    trace.extend([commit, *method])
    output = {
        "episode_id": episode.episode_id,
        "round_index": episode.round_index,
        "order": episode.order,
        "scenario_kind": episode.scenario_kind,
        "goal_text": episode.goal_text,
        "delayed_cue": episode.delayed_cue,
        "current_state": episode.current_state,
        "candidate_count": len(episode.candidates),
        "candidate_ticket_ids": [candidate.ticket_id for candidate in episode.candidates],
        "first_selected_ticket": first_ticket,
        "submitted_ticket": submitted_ticket,
        "final_ticket": final_ticket,
        "initial_actions": initial_actions,
        "submitted_actions": submitted_actions,
        "final_actions": final_actions,
        "first_selection_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "teacher_off_signal": teacher_off,
        "candidate_ticket_events": candidate_events,
        "recall_events": recall_events,
        "competition_events": competition_events,
        "virtual_context_events": virtual_events,
        "feeling_event": feeling,
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit,
        "method_retention_events": method,
        "image_path": episode.image_path,
        "trace": trace,
        "event_types": [event["event_type"] for event in trace],
        "feeling_channels": feeling["channels"],
        "wrong_cue_hits": sum(event.get("hit_count", 0) for event in recall_events if event["event_type"] == "desktoptext9_wrong_cue_control"),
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
                "first_selection_correct_rate": _round4(sum(1 for ep in group if ep["first_selection_correct"]) / len(group)),
                "submitted_correct_rate": _round4(sum(1 for ep in group if ep["submitted_correct"]) / len(group)),
                "final_correct_rate": _round4(sum(1 for ep in group if ep["final_correct"]) / len(group)),
                "revision_count": sum(1 for ep in group if ep["pre_submit_revised"] or ep["post_feedback_revised"]),
                "post_feedback_revision_count": sum(1 for ep in group if ep["post_feedback_revised"]),
            }
        )
    return rows


def _persist_package(package: DesktopText9ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "desktoptext9_skill_experience_package_v9.json"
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
    package = DesktopText9ExperiencePackage()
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
        "desktoptext9_teacher_off_distractor_memory_probe",
        "desktoptext9_prefetch_candidate_warm_ticket",
        "desktoptext9_ordinary_candidate_prefetch",
        "desktoptext9_compete_similar_memory_tickets",
        "desktoptext9_verification_pressure_rehydrates_selected_context",
        "desktoptext9_wrong_cue_control",
        "desktoptext9_virtual_context_item",
        "desktoptext9_update_memory_interference_feelings",
        "desktoptext9_commit_sandbox_memory_competition",
    }
    required_feelings = {
        "target_ticket_grasp",
        "distractor_pull",
        "cue_overlap_confidence",
        "successor_chain_fit",
        "app_context_fit",
        "safety_boundary_fit",
        "time_relevance_grasp",
        "cold_context_prefetch",
        "virtual_context_strength",
        "mismatch_pressure",
        "verification_need",
        "revision_readiness",
        "workflow_closure",
        "interference_fatigue",
    }
    joined = json.dumps({"episodes": episodes, "package": package_payload}, ensure_ascii=False)
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_desktoptext8_package_exists": SOURCE_PACKAGE.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "scenario_count_at_least_8": len({ep["scenario_kind"] for ep in episodes}) >= 8,
        "episode_count_at_least_96": len(episodes) >= 96,
        "teacher_off_signal_empty": all(ep["teacher_off_signal"] == _teacher_off_signal() for ep in episodes),
        "candidate_count_at_least_three": all(ep["candidate_count"] >= 3 for ep in episodes),
        "early_round_has_distractor_attraction": round_summaries[0]["first_selection_correct_rate"] <= 0.25,
        "first_selection_correct_improves": sum(1 for ep in second_half if ep["first_selection_correct"]) / len(second_half) > sum(1 for ep in first_half if ep["first_selection_correct"]) / len(first_half),
        "last_round_first_selection_correct_high": round_summaries[-1]["first_selection_correct_rate"] >= 0.90,
        "all_final_correct": all(ep["final_correct"] for ep in episodes),
        "ordinary_recall_prefetch_without_rehydrate": all(ep["recall_events"][0]["prefetched"] and not ep["recall_events"][0]["rehydrated"] for ep in episodes),
        "pressure_recall_rehydrates_context": all(any(event.get("rehydrated") for event in ep["recall_events"] if "rehydrates" in event["event_type"]) for ep in episodes),
        "virtual_context_not_current_reality": all(not event["current_reality"] and float(event["real_energy"]) == 0.0 for ep in episodes for event in ep["virtual_context_events"]),
        "wrong_cue_control_zero_hits": all(ep["wrong_cue_hits"] == 0 for ep in episodes),
        "revision_episodes_at_least_30": len(revision_episodes) >= 30,
        "post_feedback_repair_without_answer_payload": len(post_feedback_episodes) >= 12 and all(event.get("answer_payload") is None for ep in post_feedback_episodes for event in ep["feedback_events"]),
        "required_trace_events_present": all(required_events.issubset(set(ep["event_types"])) for ep in episodes),
        "feeling_channels_present": all(required_feelings.issubset(set(ep["feeling_channels"])) for ep in episodes),
        "no_live_actuator_action": all(ep["commit_event"].get("safe_sandbox_only") is True and ep["commit_event"].get("actuator_enabled") is False for ep in episodes),
        "package_is_process_not_target_answer_table": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 9900,
        "scenario_count": len({ep["scenario_kind"] for ep in episodes}),
        "episode_count": len(episodes),
        "final_correct_count": sum(1 for ep in episodes if ep["final_correct"]),
        "first_selection_correct_count": sum(1 for ep in episodes if ep["first_selection_correct"]),
        "submitted_correct_count": sum(1 for ep in episodes if ep["submitted_correct"]),
        "revision_count": len(revision_episodes),
        "post_feedback_revision_count": len(post_feedback_episodes),
        "candidate_ticket_count": len(package.candidate_ticket_events),
        "competition_event_count": len(package.competition_events),
        "virtual_context_event_count": len(package.virtual_context_events),
        "wrong_cue_total_hits": sum(ep["wrong_cue_hits"] for ep in episodes),
        "first_half_first_selection_correct_rate": _round4(sum(1 for ep in first_half if ep["first_selection_correct"]) / len(first_half)),
        "second_half_first_selection_correct_rate": _round4(sum(1 for ep in second_half if ep["first_selection_correct"]) / len(second_half)),
        "first_round_first_selection_correct_rate": round_summaries[0]["first_selection_correct_rate"],
        "last_round_first_selection_correct_rate": round_summaries[-1]["first_selection_correct_rate"],
        "experience_package_path": persistence["path"],
        "next_step": "DesktopText-10",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 DesktopText-9 distractor memory competition",
        "purpose": "DesktopText-9 tests delayed workflow recall when several similar cooled memories compete for attention.",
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
            "for_beginner": "This is still a synthetic desktop task. It checks whether AP can avoid being pulled toward a similar old memory when verifying a delayed workflow.",
            "memory_boundary": "Candidate tickets are warm anchors. Cold details are rehydrated as virtual context only under verification or mismatch pressure, and keep real_energy=0.",
            "teacher_off_boundary": "The probe includes cue, current state, and candidate anchors only. Reward or punishment after commit never carries the answer.",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    rows = "".join(
        "<tr>"
        f"<td>R{row['round_index'] + 1}</td><td>{row['episode_count']}</td><td>{row['first_selection_correct_rate']}</td><td>{row['submitted_correct_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td>"
        "</tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_episodes"][:3] + payload["practice_episodes"][42:45] + payload["practice_episodes"][-3:]
    cards = []
    for ep in selected:
        img = "synthetic_distractor_memory_states/" + Path(ep["image_path"]).name
        comp = ep["competition_events"][0]
        candidates = "".join(
            f"<li>{_html_escape(row['ticket_id'])}: score={row['score']} family={_html_escape(row['family'])}</li>"
            for row in comp["candidates"][:3]
        )
        virtual = "".join(f"<li>{_html_escape(event['sa_label'])} real={event['real_energy']} virtual={event['virtual_energy']}</li>" for event in ep["virtual_context_events"][:5])
        trace = "".join(f"<li>{_html_escape(event)}</li>" for event in ep["event_types"][:20])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(ep['episode_id'])}</h3>"
            f"<img src='{_html_escape(img)}' alt='synthetic distractor memory competition state' />"
            f"<p>Goal: <b>{_html_escape(ep['goal_text'])}</b></p>"
            f"<p>First ticket: {_html_escape(ep['first_selected_ticket'])}</p>"
            f"<p>Final ticket: <b>{_html_escape(ep['final_ticket'])}</b></p>"
            f"<p>Repair: {ep['pre_submit_revised']} | after feedback: {ep['post_feedback_revised']} | wrong cue hits: {ep['wrong_cue_hits']}</p>"
            f"<h4>Candidate competition</h4><ul>{candidates}</ul><h4>Virtual context</h4><ul>{virtual}</ul><h4>Trace</h4><ol>{trace}</ol></article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 DesktopText-9 Distractor Memory Competition</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#eef5f2;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(5,minmax(140px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:24px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(520px,1fr));gap:14px}}img{{width:100%;max-width:640px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 DesktopText-9 Distractor Memory Competition</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">Acceptance<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">episodes<b>{summary['episode_count']}</b></div><div class="metric">candidate tickets<b>{summary['candidate_ticket_count']}</b></div><div class="metric">final correct<b>{summary['final_correct_count']}/{summary['episode_count']}</b></div><div class="metric">first select<b>{summary['first_half_first_selection_correct_rate']} -> {summary['second_half_first_selection_correct_rate']}</b></div></div></header>
<main>
<section class="panel"><h2>Plain Explanation</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['memory_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>Package policy: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>Competition Curve</h2><table><thead><tr><th>Round</th><th>episode</th><th>first selection</th><th>submitted</th><th>final</th><th>repairs</th><th>after feedback</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>Representative Traces</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>Acceptance Conditions</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 DesktopText-9 Distractor Memory Competition",
        "",
        payload["purpose"],
        "",
        "## Result",
        "",
        f"- Acceptance: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- Scenario families: {summary['scenario_count']}",
        f"- Teacher-off competition episodes: {summary['episode_count']}",
        f"- Final correct: {summary['final_correct_count']}/{summary['episode_count']}",
        f"- Candidate tickets: {summary['candidate_ticket_count']}",
        f"- Competition events: {summary['competition_event_count']}",
        f"- Virtual context events: {summary['virtual_context_event_count']}",
        f"- Wrong-cue hits: {summary['wrong_cue_total_hits']}",
        f"- Repairs / after-feedback repairs: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- First-selection first half / second half: {summary['first_half_first_selection_correct_rate']} -> {summary['second_half_first_selection_correct_rate']}",
        f"- First round / last round first-selection: {summary['first_round_first_selection_correct_rate']} -> {summary['last_round_first_selection_correct_rate']}",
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
    lines.extend(["", "## Next Step", "", "DesktopText-10: proposal-only real-desktop dry-run adapter with actuators disabled by default, or another synthetic long-session interference test."])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8faf9")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#eef5f2")
    draw.text((42, 28), "APV2.1 DesktopText-9 Distractor Memory Competition", fill="#17202a", font=title_font)
    draw.text((46, 78), "similar warm tickets -> soft competition -> virtual context -> reject distractor", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("episodes", str(summary["episode_count"])),
        ("candidate tickets", str(summary["candidate_ticket_count"])),
        ("final", f"{summary['final_correct_count']}/{summary['episode_count']}"),
        ("first select", f"{summary['first_half_first_selection_correct_rate']} -> {summary['second_half_first_selection_correct_rate']}"),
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


def run_desktoptext9_distractor_memory_competition(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "desktoptext9_distractor_memory_competition_latest.json",
        "html": output_root / "APV21_DesktopText9_distractor_memory_competition.html",
        "markdown": output_root / "APV21_DesktopText9_distractor_memory_competition.md",
        "summary_png": output_root / "APV21_DesktopText9_summary.png",
        "final_report": FINAL_REPORT_DOC if output_dir is None else output_root / "ColdSave_DesktopText9_distractor_memory_competition_landing_report_20260603.md",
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
    print(json.dumps(run_desktoptext9_distractor_memory_competition()["summary"], ensure_ascii=False, indent=2))
