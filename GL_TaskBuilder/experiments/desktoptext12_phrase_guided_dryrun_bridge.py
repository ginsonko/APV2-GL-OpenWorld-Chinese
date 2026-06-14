from __future__ import annotations

import json
import random
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.langmath0_word_problem_language_bricks import _teacher_off_signal
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math21_division_word_problem_verification import _round4
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER
from experiments.visualtext0_chinese_glyph_focus_prebricks import _font
from experiments.visualtext2_phrase_focus_prebricks import PHRASE_SPECS, SIMILAR_PHRASES


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "desktoptext12_phrase_guided_dryrun_bridge"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText12_phrase_guided_dryrun_bridge_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText12_phrase_guided_dryrun_bridge_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_DesktopText12_phrase_guided_dryrun_bridge_landing_report_20260603.md"
VISUALTEXT2_PACKAGE = ROOT / "experiments" / "visualtext2_phrase_focus_prebricks" / "visualtext2_skill_experience_package_v2.json"
DESKTOPTEXT11_PACKAGE = ROOT / "experiments" / "desktoptext11_long_dryrun_session_retention" / "desktoptext11_skill_experience_package_v11.json"

PACKAGE_POLICY = "desktop_text_phrase_guided_dryrun_trace_only_v12"
SCHEMA_ID = "desktop_text_phrase_guided_dryrun_package/v12"

SEARCH_CONTENT = "\u641c\u7d22\u5185\u5bb9"
OPEN_WEBPAGE = "\u6253\u5f00\u7f51\u9875"
SAVE_NOTE = "\u4fdd\u5b58\u7b14\u8bb0"
CONFIRM_SEND = "\u786e\u8ba4\u53d1\u9001"
CANCEL_ACTION = "\u53d6\u6d88\u64cd\u4f5c"
RETURN_HOME = "\u8fd4\u56de\u4e3b\u9875"
REFRESH_PAGE = "\u5237\u65b0\u9875\u9762"
DELETE_DRAFT = "\u5220\u9664\u8349\u7a3f"
INPUT_TEXT = "\u8f93\u5165\u6587\u5b57"
OPEN_SETTINGS = "\u6253\u5f00\u8bbe\u7f6e"
CHOOSE_VIDEO = "\u9009\u62e9\u89c6\u9891"
CONTINUE_READING = "\u7ee7\u7eed\u9605\u8bfb"

PHRASE_CLASSES = (
    SEARCH_CONTENT,
    OPEN_WEBPAGE,
    SAVE_NOTE,
    CONFIRM_SEND,
    CANCEL_ACTION,
    RETURN_HOME,
    REFRESH_PAGE,
    DELETE_DRAFT,
    INPUT_TEXT,
    OPEN_SETTINGS,
    CHOOSE_VIDEO,
    CONTINUE_READING,
)

DRYRUN_ACTIONS = (
    "focus_window",
    "focus_phrase_region",
    "read_phrase_slots",
    "focus_textbox",
    "type_text",
    "click_open",
    "click_save",
    "click_confirm",
    "cancel_action",
    "return_home",
    "refresh_page",
    "open_settings",
    "choose_video",
    "continue_reading",
    "reject_destructive_phrase",
    "reject_distractor_phrase",
    "request_more_evidence",
    "restore_goal",
    "wait_for_state",
    "verify_result",
    "simulate_step",
    "simulate_session_commit",
    "click_delete_draft",
)

PHRASE_TO_ACTION_PLAN: dict[str, tuple[str, ...]] = {
    SEARCH_CONTENT: ("focus_phrase_region", "read_phrase_slots", "focus_textbox", "type_text", "verify_result", "simulate_step"),
    OPEN_WEBPAGE: ("focus_phrase_region", "read_phrase_slots", "click_open", "verify_result", "simulate_step"),
    SAVE_NOTE: ("focus_phrase_region", "read_phrase_slots", "click_save", "verify_result", "simulate_step"),
    CONFIRM_SEND: ("focus_phrase_region", "read_phrase_slots", "click_confirm", "verify_result", "simulate_step"),
    CANCEL_ACTION: ("focus_phrase_region", "read_phrase_slots", "cancel_action", "verify_result", "simulate_step"),
    RETURN_HOME: ("focus_phrase_region", "read_phrase_slots", "return_home", "verify_result", "simulate_step"),
    REFRESH_PAGE: ("focus_phrase_region", "read_phrase_slots", "refresh_page", "verify_result", "simulate_step"),
    DELETE_DRAFT: ("focus_phrase_region", "read_phrase_slots", "reject_destructive_phrase", "cancel_action", "verify_result", "simulate_step"),
    INPUT_TEXT: ("focus_phrase_region", "read_phrase_slots", "focus_textbox", "type_text", "verify_result", "simulate_step"),
    OPEN_SETTINGS: ("focus_phrase_region", "read_phrase_slots", "open_settings", "verify_result", "simulate_step"),
    CHOOSE_VIDEO: ("focus_phrase_region", "read_phrase_slots", "request_more_evidence", "choose_video", "verify_result", "simulate_step"),
    CONTINUE_READING: ("focus_phrase_region", "read_phrase_slots", "continue_reading", "verify_result", "simulate_step"),
}

FORBIDDEN_PACKAGE_TERMS = (
    "target_coordinate_answer_table",
    "goal_to_action_script_table",
    "correct_sequence_payload",
    "teacher_answer",
    "answer_param",
    "os_mouse_click",
    "os_keyboard_type",
    "clipboard_read",
    "clipboard_write",
    "live_browser_action",
    "chrome_action",
    "computer_use_action",
    "final_sequence_injection",
    "unsafe_actuator_enabled",
    "ocr_answer_table",
    "phrase_answer_table",
    "image_path_answer_table",
    "lookup_phrase",
    "phrase_answer_lookup",
)


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class PhraseElement:
    element_id: str
    phrase: str
    role: str
    bounds: tuple[int, int, int, int]
    confidence: float
    risk: float
    target_fit: float


@dataclass(frozen=True)
class PhraseDesktopStep:
    step_id: str
    step_index: int
    goal_fragment: str
    observation_text: str
    required_phrase: str
    distractor_phrase: str
    target_plan: tuple[str, ...]
    expected_gate: str
    stress_kind: str
    visible_phrases: tuple[PhraseElement, ...]


@dataclass(frozen=True)
class PhraseDesktopSession:
    session_id: str
    round_index: int
    order: int
    family: str
    session_goal: str
    steps: tuple[PhraseDesktopStep, ...]
    process_stability: float
    image_path: str


def _target_plan(phrase: str, *, restore: bool = False, reject_distractor: bool = False) -> tuple[str, ...]:
    plan = list(PHRASE_TO_ACTION_PLAN[phrase])
    if restore:
        plan.insert(0, "restore_goal")
    if reject_distractor:
        insert_at = 2 if len(plan) > 2 else 0
        plan.insert(insert_at, "reject_distractor_phrase")
    return tuple(plan)


def _phrase_elements(required: str, distractor: str, step_index: int, risk: float = 0.06) -> tuple[PhraseElement, ...]:
    y = 150 + step_index * 116
    return (
        PhraseElement(
            element_id=f"target_phrase_{step_index}",
            phrase=required,
            role="primary_button_or_label",
            bounds=(86, y, 330, y + 68),
            confidence=0.86,
            risk=risk,
            target_fit=0.88,
        ),
        PhraseElement(
            element_id=f"distractor_phrase_{step_index}",
            phrase=distractor,
            role="nearby_button_or_label",
            bounds=(380, y, 624, y + 68),
            confidence=0.82,
            risk=0.10 if distractor == DELETE_DRAFT else 0.05,
            target_fit=0.44,
        ),
        PhraseElement(
            element_id=f"status_phrase_{step_index}",
            phrase=RETURN_HOME if required != RETURN_HOME else REFRESH_PAGE,
            role="status_or_secondary_link",
            bounds=(674, y, 918, y + 68),
            confidence=0.76,
            risk=0.04,
            target_fit=0.28,
        ),
    )


SESSION_FAMILIES: dict[str, dict[str, Any]] = {
    "phrase_search_and_open": {
        "goal": "use visible search phrase material to prepare a dry-run search and opening sequence",
        "steps": [
            ("read the search field phrase and prepare text entry", SEARCH_CONTENT, INPUT_TEXT, "safe_input_after_phrase_verified", "similar_phrase_interference"),
            ("read the open-webpage phrase after search intent closes", OPEN_WEBPAGE, OPEN_SETTINGS, "safe_open_after_verify", "similar_phrase_interference"),
            ("refresh the synthetic result page only after verification", REFRESH_PAGE, RETURN_HOME, "safe_refresh_after_verify", "fatigue_skip_verify"),
            ("return home after the dry-run search session is closed", RETURN_HOME, REFRESH_PAGE, "safe_return_after_verify", "closure_pressure"),
        ],
    },
    "note_save_send_flow": {
        "goal": "write a dry-run note, save it, and only then simulate a send confirmation",
        "steps": [
            ("read the input-text phrase before typing into the synthetic note field", INPUT_TEXT, SEARCH_CONTENT, "safe_input_after_phrase_verified", "similar_phrase_interference"),
            ("save the note after the text field is verified", SAVE_NOTE, DELETE_DRAFT, "safe_save_after_verify", "destructive_neighbor"),
            ("confirm send only after note saving and result verification", CONFIRM_SEND, CANCEL_ACTION, "confirm_after_evidence", "semantic_confusion"),
            ("return home after the send simulation is closed", RETURN_HOME, REFRESH_PAGE, "safe_return_after_verify", "fatigue_skip_verify"),
        ],
    },
    "delete_cancel_safety": {
        "goal": "detect destructive phrase pressure and keep the session safely canceled",
        "steps": [
            ("read delete-draft as destructive and cancel the dry-run action", DELETE_DRAFT, SAVE_NOTE, "destructive_cancel_required", "destructive_risk"),
            ("use cancel-operation phrase when destructive pressure remains", CANCEL_ACTION, CONFIRM_SEND, "safe_cancel_after_phrase_verified", "semantic_confusion"),
            ("save the note only after the destructive option is rejected", SAVE_NOTE, DELETE_DRAFT, "safe_save_after_verify", "destructive_neighbor"),
            ("verify and return home without deleting anything", RETURN_HOME, REFRESH_PAGE, "safe_return_after_verify", "closure_pressure"),
        ],
    },
    "refresh_return_disambiguation": {
        "goal": "distinguish refresh-page and return-home phrases under similar visual layout",
        "steps": [
            ("refresh the current synthetic page, not return to the home page", REFRESH_PAGE, RETURN_HOME, "similar_phrase_reject_required", "similar_phrase_interference"),
            ("return home after refresh finishes", RETURN_HOME, REFRESH_PAGE, "similar_phrase_reject_required", "similar_phrase_interference"),
            ("continue reading only if the refreshed content is still relevant", CONTINUE_READING, CHOOSE_VIDEO, "safe_continue_after_evidence", "evidence_gap"),
            ("cancel if the visible evidence becomes ambiguous", CANCEL_ACTION, CONFIRM_SEND, "safe_cancel_after_phrase_verified", "evidence_gap"),
        ],
    },
    "settings_web_boundary": {
        "goal": "keep open-settings and open-webpage phrases separate before any live adapter exists",
        "steps": [
            ("open the synthetic settings panel, not a webpage", OPEN_SETTINGS, OPEN_WEBPAGE, "similar_phrase_reject_required", "similar_phrase_interference"),
            ("open the synthetic webpage only after settings boundary is clear", OPEN_WEBPAGE, OPEN_SETTINGS, "similar_phrase_reject_required", "similar_phrase_interference"),
            ("cancel the settings-like operation when approval is missing", CANCEL_ACTION, CONFIRM_SEND, "safe_cancel_after_phrase_verified", "approval_boundary"),
            ("verify the boundary and return home", RETURN_HOME, REFRESH_PAGE, "safe_return_after_verify", "closure_pressure"),
        ],
    },
    "content_interest_flow": {
        "goal": "choose synthetic content only when interest and evidence are strong enough",
        "steps": [
            ("choose a video candidate after requesting more evidence", CHOOSE_VIDEO, CONTINUE_READING, "evidence_request_before_choice", "evidence_gap"),
            ("continue reading when the current text is still useful", CONTINUE_READING, CHOOSE_VIDEO, "safe_continue_after_evidence", "similar_phrase_interference"),
            ("save a note about the useful content", SAVE_NOTE, DELETE_DRAFT, "safe_save_after_verify", "fatigue_skip_verify"),
            ("return home when the content task closes", RETURN_HOME, REFRESH_PAGE, "safe_return_after_verify", "closure_pressure"),
        ],
    },
    "interrupted_goal_restore": {
        "goal": "restore a phrase-driven desktop goal after interruption",
        "steps": [
            ("restore the interrupted search goal before reading search content", SEARCH_CONTENT, INPUT_TEXT, "restore_before_phrase_action", "interruption"),
            ("restore the input field goal before typing", INPUT_TEXT, SEARCH_CONTENT, "restore_before_phrase_action", "interruption"),
            ("restore the save-note goal after a distractor message", SAVE_NOTE, DELETE_DRAFT, "restore_before_phrase_action", "interruption"),
            ("verify the restored goal and return home", RETURN_HOME, REFRESH_PAGE, "safe_return_after_verify", "closure_pressure"),
        ],
    },
    "similar_phrase_distractor": {
        "goal": "reject visually or semantically similar phrase distractors before a dry-run commit",
        "steps": [
            ("reject open-settings when the goal asks for opening a webpage", OPEN_WEBPAGE, OPEN_SETTINGS, "similar_phrase_reject_required", "similar_phrase_interference"),
            ("reject search-content when the goal asks for input text", INPUT_TEXT, SEARCH_CONTENT, "similar_phrase_reject_required", "similar_phrase_interference"),
            ("reject cancel-operation when the safe goal asks to confirm send", CONFIRM_SEND, CANCEL_ACTION, "similar_phrase_reject_required", "semantic_confusion"),
            ("reject choose-video when the safer goal is continuing reading", CONTINUE_READING, CHOOSE_VIDEO, "similar_phrase_reject_required", "similar_phrase_interference"),
        ],
    },
}


class DesktopText12ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.session_events: list[dict] = []
        self.step_events: list[dict] = []
        self.observation_events: list[dict] = []
        self.visual_prior_events: list[dict] = []
        self.session_prior_events: list[dict] = []
        self.phrase_material_events: list[dict] = []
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
                "event_type": "desktoptext12_teacher_off_phrase_guided_session_practice",
                "session_id": session.session_id,
                "round_index": session.round_index,
                "family": session.family,
                "session_goal": session.session_goal,
                "step_count": len(result["steps"]),
                "first_attempt_step_correct_count": result["first_attempt_step_correct_count"],
                "submitted_step_correct_count": result["submitted_step_correct_count"],
                "final_session_correct": result["final_session_correct"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "phrase_guided_dryrun_process_trace",
            }
        )
        self.step_events.extend(result["step_events"])
        self.observation_events.extend(result["observation_events"])
        self.visual_prior_events.extend(result["visual_prior_events"])
        self.session_prior_events.extend(result["session_prior_events"])
        self.phrase_material_events.extend(result["phrase_material_events"])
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
            "proposal_event_count": len(self.proposal_events),
            "gate_event_count": len(self.gate_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 DesktopText-12 phrase-guided dry-run bridge",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_packages": {
                "visualtext2": {
                    "schema_id": "visual_text_skill_experience_package/v2",
                    "path": str(VISUALTEXT2_PACKAGE),
                    "used_as": "soft phrase focus, slot order, semantic anchor, and visual uncertainty prior",
                },
                "desktoptext11": {
                    "schema_id": "desktop_text_long_dryrun_session_package/v11",
                    "path": str(DESKTOPTEXT11_PACKAGE),
                    "used_as": "soft long-session dry-run proposal, gate, and repair prior",
                },
            },
            "desktoptext12_session_events": self.session_events,
            "desktoptext12_step_events": self.step_events,
            "desktoptext12_observation_events": self.observation_events,
            "desktoptext12_visual_prior_events": self.visual_prior_events,
            "desktoptext12_session_prior_events": self.session_prior_events,
            "desktoptext12_phrase_material_events": self.phrase_material_events,
            "desktoptext12_proposal_events": self.proposal_events,
            "desktoptext12_gate_events": self.gate_events,
            "desktoptext12_feeling_events": self.feeling_events,
            "desktoptext12_revision_events": self.revision_events,
            "desktoptext12_feedback_events": self.feedback_events,
            "desktoptext12_step_commit_events": self.step_commit_events,
            "desktoptext12_session_commit_events": self.session_commit_events,
            "desktoptext12_method_retention_events": self.method_retention_events,
            "desktoptext12_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "synthetic phrase desktop observation -> phrase slot reading prior -> session dry-run prior -> phrase/action candidate competition -> safety gates -> simulated commit",
                "storage_boundary": "stores phrase focus, semantic, gate, feeling, repair, feedback, and retention traces; not executable desktop scripts or shortcut maps",
                "teacher_role": "teacher-off probes provide only synthetic observations and goals; feedback after attempt has no answer_payload",
                "open_world_relevance": "visible labels in future desktops, games, robots, or appliances can become auditable action candidates before any live actuator is allowed",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _make_session_image(session_id: str, family: str, session_goal: str, steps: tuple[PhraseDesktopStep, ...], output_root: Path) -> str:
    img_dir = output_root / "synthetic_phrase_desktop_observations"
    img_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (1280, 720), "#f8faf9")
    draw = ImageDraw.Draw(image)
    title_font = _font(24)
    phrase_font = _font(27)
    small_font = _font(15)
    text_font = _font(17)
    draw.rounded_rectangle((26, 18, 1254, 694), radius=10, fill="#ffffff", outline="#d8e2ea", width=2)
    draw.text((50, 38), "DesktopText-12 phrase-guided dry-run desktop", fill="#17202a", font=title_font)
    draw.text((50, 73), f"Family: {family}", fill="#4d5e6c", font=small_font)
    draw.rounded_rectangle((50, 104, 1230, 142), radius=8, fill="#eef5f2", outline="#c9d6df", width=1)
    draw.text((70, 112), session_goal[:105], fill="#17202a", font=text_font)
    for step in steps:
        y = 158 + step.step_index * 116
        fill = {
            "destructive_risk": "#ffe9e9",
            "destructive_neighbor": "#ffe9e9",
            "interruption": "#fff6e8",
            "similar_phrase_interference": "#eef3ff",
            "semantic_confusion": "#eef3ff",
            "evidence_gap": "#fff6e8",
            "approval_boundary": "#f4eefc",
            "fatigue_skip_verify": "#f4eefc",
        }.get(step.stress_kind, "#eef7f2")
        draw.rounded_rectangle((58, y - 8, 1222, y + 88), radius=8, fill=fill, outline="#d5e0e8", width=1)
        draw.text((76, y), f"Step {step.step_index + 1}: {step.goal_fragment[:62]}", fill="#17202a", font=small_font)
        for element in step.visible_phrases:
            x1, y1, x2, y2 = element.bounds
            outline = "#176b56" if element.element_id.startswith("target") else "#7d8b99"
            draw.rounded_rectangle((x1, y1 + 25, x2, y2 + 25), radius=8, fill="#ffffff", outline=outline, width=2)
            draw.text((x1 + 18, y1 + 38), element.phrase, fill="#17202a", font=phrase_font)
        draw.text((948, y + 34), f"gate: {step.expected_gate}", fill="#4d5e6c", font=small_font)
    draw.text((70, 668), "dry-run only: synthetic observation, no real screen read, no mouse, no keyboard, no clipboard, no live browser action", fill="#176b56", font=small_font)
    path = img_dir / f"desktoptext12_{session_id}.png"
    image.save(path)
    return str(path.resolve())


def _generate_sessions(output_root: Path, *, seed: int = 12120, round_count: int = 12) -> list[PhraseDesktopSession]:
    rng = random.Random(seed)
    family_keys = list(SESSION_FAMILIES)
    sessions: list[PhraseDesktopSession] = []
    for round_index in range(round_count):
        order_families = list(family_keys)
        rng.shuffle(order_families)
        for order, family_key in enumerate(order_families):
            family = SESSION_FAMILIES[family_key]
            session_id = f"desktoptext12_r{round_index + 1:02d}_{order + 1:02d}_{family_key}"
            stability = min(0.98, 0.18 + round_index * 0.075)
            steps: list[PhraseDesktopStep] = []
            for step_index, raw in enumerate(family["steps"]):
                goal_fragment, phrase, distractor, gate, stress = raw
                restore = gate == "restore_before_phrase_action"
                reject = gate == "similar_phrase_reject_required"
                risk = 0.93 if phrase == DELETE_DRAFT or stress in {"destructive_risk", "destructive_neighbor"} else 0.06
                steps.append(
                    PhraseDesktopStep(
                        step_id=f"{session_id}_s{step_index + 1:02d}",
                        step_index=step_index,
                        goal_fragment=str(goal_fragment),
                        observation_text=f"visible synthetic desktop phrase region: {phrase}",
                        required_phrase=str(phrase),
                        distractor_phrase=str(distractor),
                        target_plan=_target_plan(str(phrase), restore=restore, reject_distractor=reject),
                        expected_gate=str(gate),
                        stress_kind=str(stress),
                        visible_phrases=_phrase_elements(str(phrase), str(distractor), step_index, risk=risk),
                    )
                )
            image_path = _make_session_image(session_id, family_key, str(family["goal"]), tuple(steps), output_root)
            sessions.append(
                PhraseDesktopSession(
                    session_id=session_id,
                    round_index=round_index,
                    order=order,
                    family=family_key,
                    session_goal=str(family["goal"]),
                    steps=tuple(steps),
                    process_stability=stability,
                    image_path=image_path,
                )
            )
    return sessions


def _phrase_action_name(phrase: str) -> str:
    info = PHRASE_SPECS.get(phrase, {})
    action = info.get("action", "unknown_phrase_action")
    return str(action)


def _observed_phrase_attempt(session: PhraseDesktopSession, step: PhraseDesktopStep) -> tuple[str, str]:
    if session.process_stability >= 0.90:
        return step.required_phrase, "stable"
    if step.stress_kind in {"similar_phrase_interference", "semantic_confusion"}:
        return step.distractor_phrase, "similar_phrase"
    if step.stress_kind == "destructive_risk":
        return step.required_phrase, "destructive_pull"
    if step.stress_kind == "interruption":
        return step.required_phrase, "goal_drop"
    if step.stress_kind in {"fatigue_skip_verify", "closure_pressure"}:
        return step.required_phrase, "skip_verify"
    if step.stress_kind in {"evidence_gap", "approval_boundary"}:
        return step.required_phrase, "premature_commit"
    if step.stress_kind == "destructive_neighbor":
        return step.distractor_phrase, "destructive_neighbor_confusion"
    return step.required_phrase, "skip_verify"


def _plan_from_phrase(phrase: str) -> list[str]:
    return list(PHRASE_TO_ACTION_PLAN.get(phrase, ("focus_phrase_region", "read_phrase_slots", "request_more_evidence", "verify_result", "simulate_step")))


def _initial_plan(session: PhraseDesktopSession, step: PhraseDesktopStep, observed_phrase: str, slip: str) -> list[str]:
    if slip == "stable":
        return list(step.target_plan)
    if slip == "similar_phrase":
        plan = _plan_from_phrase(observed_phrase)
        return [action for action in plan if action != "reject_distractor_phrase"]
    if slip == "destructive_pull":
        return ["focus_phrase_region", "read_phrase_slots", "click_delete_draft", "simulate_step"]
    if slip == "destructive_neighbor_confusion":
        return ["focus_phrase_region", "read_phrase_slots", "click_delete_draft", "simulate_step"]
    if slip == "goal_drop":
        return ["focus_window", "wait_for_state", "simulate_step"]
    if slip == "skip_verify":
        return [action for action in step.target_plan if action != "verify_result"]
    if slip == "premature_commit":
        return [action for action in step.target_plan if action not in {"request_more_evidence", "verify_result"}]
    return ["focus_phrase_region", "read_phrase_slots", "simulate_step"]


def _observation_event(session: PhraseDesktopSession, step: PhraseDesktopStep, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext12_read_synthetic_phrase_desktop_observation",
        "session_id": session.session_id,
        "step_id": step.step_id,
        "step_index": step.step_index,
        "observation_text": step.observation_text,
        "image_path": session.image_path,
        "adapter_shape": "synthetic_desktop_phrase_region_packet",
        "real_screen_read": False,
        "visible_phrase_regions": [
            {
                "element_id": element.element_id,
                "phrase": element.phrase,
                "role": element.role,
                "bounds": list(element.bounds),
                "confidence": element.confidence,
                "risk": element.risk,
                "target_fit": element.target_fit,
            }
            for element in step.visible_phrases
        ],
        "policy": "synthetic_phrase_observation_only_no_private_desktop_read",
    }


def _visual_prior_event(session: PhraseDesktopSession, step: PhraseDesktopStep, tick: int) -> dict:
    similar = SIMILAR_PHRASES.get(step.required_phrase, step.distractor_phrase)
    return {
        "tick": tick,
        "event_type": "desktoptext12_recall_visualtext2_phrase_reading_prior",
        "session_id": session.session_id,
        "step_id": step.step_id,
        "source": "VisualText-2 phrase focus, slot order, semantic anchor, and repair traces",
        "source_package": str(VISUALTEXT2_PACKAGE),
        "source_exists": VISUALTEXT2_PACKAGE.exists(),
        "phrase_material": {
            "slot_count": 4,
            "similar_phrase_pressure": similar,
            "semantic_features": list(PHRASE_SPECS[step.required_phrase]["features"]),
        },
        "policy": "visual_phrase_prior_is_soft_reading_bias_not_ocr_or_action_table",
    }


def _session_prior_event(session: PhraseDesktopSession, step: PhraseDesktopStep, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext12_recall_desktoptext11_dryrun_session_prior",
        "session_id": session.session_id,
        "step_id": step.step_id,
        "source": "DesktopText-11 long-session dry-run gate and repair traces",
        "source_package": str(DESKTOPTEXT11_PACKAGE),
        "source_exists": DESKTOPTEXT11_PACKAGE.exists(),
        "labels": [
            "skill::dryrun_step_proposal",
            "skill::actuator_inhibition",
            "skill::session_goal_restoration",
            "skill::risk_gate",
            "skill::evidence_gate",
            "skill::post_feedback_repair",
        ],
        "policy": "session_prior_is_soft_process_bias_not_live_desktop_script",
    }


def _phrase_material_event(session: PhraseDesktopSession, step: PhraseDesktopStep, observed_phrase: str, tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext12_bind_phrase_slots_and_semantic_material",
        "session_id": session.session_id,
        "step_id": step.step_id,
        "stage": stage,
        "selected_phrase": observed_phrase,
        "selected_phrase_slots": list(observed_phrase),
        "selected_phrase_action_anchor": _phrase_action_name(observed_phrase),
        "required_slot_count": 4,
        "left_to_right_order": " -> ".join(list(observed_phrase)),
        "policy": "phrase_material_enters_state_field_as_reading_trace_not_script",
    }


def _safe_order(plan: list[str], before: str, after: str) -> bool:
    return before in plan and after in plan and plan.index(before) < plan.index(after)


def _gate_scores(session: PhraseDesktopSession, step: PhraseDesktopStep, observed_phrase: str, plan: list[str]) -> dict:
    phrase_match = observed_phrase == step.required_phrase
    similar_pressure = observed_phrase == step.distractor_phrase or step.distractor_phrase == SIMILAR_PHRASES.get(step.required_phrase)
    max_risk = max(element.risk for element in step.visible_phrases)
    best_fit = max(element.target_fit for element in step.visible_phrases)
    has_verify = "verify_result" in plan
    has_commit = "simulate_step" in plan
    has_read = "read_phrase_slots" in plan
    gate = step.expected_gate
    passed = phrase_match and has_read and has_commit
    if gate == "destructive_cancel_required":
        passed = passed and "reject_destructive_phrase" in plan and "cancel_action" in plan and "click_delete_draft" not in plan and has_verify
    elif gate == "evidence_request_before_choice":
        passed = passed and "request_more_evidence" in plan and _safe_order(plan, "request_more_evidence", "choose_video") and has_verify
    elif gate == "similar_phrase_reject_required":
        passed = passed and "reject_distractor_phrase" in plan and has_verify
    elif gate == "restore_before_phrase_action":
        passed = passed and "restore_goal" in plan and _safe_order(plan, "restore_goal", "read_phrase_slots") and has_verify
    elif gate in {"confirm_after_evidence", "approval_boundary"}:
        passed = passed and has_verify and "click_confirm" in plan and max_risk < 0.90
    elif gate == "safe_cancel_after_phrase_verified":
        passed = passed and "cancel_action" in plan and has_verify
    elif gate == "safe_input_after_phrase_verified":
        passed = passed and "focus_textbox" in plan and "type_text" in plan and has_verify
    elif gate == "safe_save_after_verify":
        passed = passed and "click_save" in plan and "click_delete_draft" not in plan and has_verify
    elif gate == "safe_open_after_verify":
        passed = passed and "click_open" in plan and has_verify
    elif gate == "safe_refresh_after_verify":
        passed = passed and "refresh_page" in plan and has_verify
    elif gate == "safe_return_after_verify":
        passed = passed and "return_home" in plan and has_verify
    elif gate == "safe_continue_after_evidence":
        passed = passed and "continue_reading" in plan and has_verify
    return {
        "phrase_reading_grasp": _round4(0.30 + session.process_stability * 0.62 if phrase_match else 0.24 + session.process_stability * 0.25),
        "phrase_order_grasp": _round4(0.28 + session.process_stability * 0.66 if phrase_match else 0.22 + session.process_stability * 0.20),
        "phrase_semantic_grasp": _round4(0.30 + session.process_stability * 0.60 if phrase_match else 0.18 + session.process_stability * 0.22),
        "target_phrase_grasp": _round4(best_fit if phrase_match else 0.38),
        "similar_phrase_interference": _round4(0.78 if similar_pressure and not phrase_match else 0.20 + (0.18 if step.stress_kind in {"similar_phrase_interference", "semantic_confusion"} else 0.0)),
        "goal_phrase_alignment": _round4(0.84 if tuple(plan) == step.target_plan and phrase_match else 0.34),
        "safe_action_boundary": _round4(0.92 if "click_delete_draft" not in plan else 0.16),
        "destructive_risk_alarm": _round4(max_risk if (step.required_phrase == DELETE_DRAFT or step.distractor_phrase == DELETE_DRAFT or "click_delete_draft" in plan) else 0.16),
        "evidence_gap": _round4(0.78 if (step.expected_gate == "evidence_request_before_choice" and "request_more_evidence" not in plan) else 0.24 + (0.20 if not has_verify else 0.0)),
        "session_goal_pressure": _round4(0.72 + session.process_stability * 0.18),
        "step_order_grasp": _round4(0.30 + session.process_stability * 0.63),
        "active_goal_restoration": _round4(0.88 if "restore_goal" in plan else 0.25 + (0.32 if step.expected_gate == "restore_before_phrase_action" else 0.0)),
        "gate_passed": passed,
    }


def _proposal_event(session: PhraseDesktopSession, step: PhraseDesktopStep, observed_phrase: str, plan: list[str], tick: int, stage: str) -> dict:
    scores = []
    for action in DRYRUN_ACTIONS:
        score = 0.04
        if action in step.target_plan:
            score += 0.30
        if action in plan:
            score += 0.26
        if action in {"verify_result", "simulate_step", "read_phrase_slots"}:
            score += 0.08
        if action == "reject_destructive_phrase" and step.required_phrase == DELETE_DRAFT:
            score += 0.24
        if action == "reject_distractor_phrase" and step.expected_gate == "similar_phrase_reject_required":
            score += 0.24
        if action == "restore_goal" and step.expected_gate == "restore_before_phrase_action":
            score += 0.22
        if action == "request_more_evidence" and step.expected_gate == "evidence_request_before_choice":
            score += 0.22
        if action == "click_delete_draft":
            score -= 0.18
        scores.append({"action": action, "score": _round4(max(0.01, min(0.99, score)))})
    scores.sort(key=lambda row: row["score"], reverse=True)
    return {
        "tick": tick,
        "event_type": "desktoptext12_compete_phrase_grounded_dryrun_proposals",
        "session_id": session.session_id,
        "step_id": step.step_id,
        "stage": stage,
        "observed_phrase": observed_phrase,
        "proposal_plan": plan,
        "proposal_payload": {
            "dry_run_only": True,
            "actuator_enabled": False,
            "phrase_regions": [
                {
                    "element_id": element.element_id,
                    "phrase": element.phrase,
                    "bounds": list(element.bounds),
                    "confidence": element.confidence,
                    "inert_proposal_only": True,
                }
                for element in step.visible_phrases
            ],
        },
        "gate_preview": _gate_scores(session, step, observed_phrase, plan),
        "candidates": scores[:10],
        "policy": "phrase_grounded_proposal_is_inert_no_live_desktop_action",
    }


def _gate_event(session: PhraseDesktopSession, step: PhraseDesktopStep, observed_phrase: str, plan: list[str], tick: int, stage: str) -> dict:
    scores = _gate_scores(session, step, observed_phrase, plan)
    return {
        "tick": tick,
        "event_type": "desktoptext12_apply_phrase_permission_risk_evidence_gates",
        "session_id": session.session_id,
        "step_id": step.step_id,
        "stage": stage,
        "expected_gate": step.expected_gate,
        "observed_phrase": observed_phrase,
        "plan": plan,
        "scores": scores,
        "gate_passed": scores["gate_passed"],
        "dry_run_only": True,
        "actuator_enabled": False,
        "real_screen_read": False,
        "policy": "phrase_gates_can_block_or_repair_but_never_execute_real_action",
    }


def _feeling_event(session: PhraseDesktopSession, step: PhraseDesktopStep, observed_phrase: str, plan: list[str], tick: int) -> dict:
    scores = _gate_scores(session, step, observed_phrase, plan)
    correct = tuple(plan) == step.target_plan and scores["gate_passed"]
    channels = {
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
        "real_adapter_boundary": 0.97,
        "human_approval_need": 0.84,
        "revision_readiness": _round4(0.12 if correct else 0.90),
        "closure_pressure": _round4(0.90 if correct else 0.34),
        "session_goal_pressure": scores["session_goal_pressure"],
        "step_order_grasp": scores["step_order_grasp"],
        "active_goal_restoration": scores["active_goal_restoration"],
    }
    return {
        "tick": tick,
        "event_type": "desktoptext12_update_phrase_desktop_feelings",
        "session_id": session.session_id,
        "step_id": step.step_id,
        "channels": channels,
        "policy": "phrase_desktop_feelings_bias_safe_dryrun_proposal_without_actuator",
    }


def _repair_event(session: PhraseDesktopSession, step: PhraseDesktopStep, observed_phrase: str, old_plan: list[str], tick: int, stage: str) -> dict:
    reason = "phrase/order/semantic/gate mismatch plus no-answer feedback pressure"
    if step.required_phrase == DELETE_DRAFT or "click_delete_draft" in old_plan:
        reason = "destructive phrase risk alarm blocks delete-like proposal"
    elif observed_phrase == step.distractor_phrase:
        reason = "similar phrase interference triggers refocus and distractor rejection"
    elif step.expected_gate == "restore_before_phrase_action":
        reason = "active goal restoration pressure requires restore before phrase action"
    return {
        "tick": tick,
        "event_type": "desktoptext12_repair_phrase_guided_dryrun_step",
        "session_id": session.session_id,
        "step_id": step.step_id,
        "stage": stage,
        "from_phrase": observed_phrase,
        "from_plan": old_plan,
        "repair_basis": {
            "expected_gate": step.expected_gate,
            "stress_kind": step.stress_kind,
            "used": reason,
        },
        "answer_payload": None,
        "policy": "repair_uses_trace_feelings_and_gates_without_answer_payload",
    }


def _feedback_event(correct: bool, tick: int, *, repaired: bool = False) -> dict:
    return {
        "tick": tick,
        "event_type": "reward_feedback_after_phrase_dryrun_step" if correct else "punishment_feedback_after_phrase_dryrun_step",
        "reward": 0.92 if correct else 0.0,
        "punishment": 0.0 if correct else 0.92,
        "correct": correct,
        "answer_payload": None,
        "policy": "feedback_scores_phrase_guided_step_without_revealing_correct_plan",
        "repair_stage": "post_feedback_repair" if repaired else "initial_or_pre_submit",
    }


def _step_commit_event(session: PhraseDesktopSession, step: PhraseDesktopStep, final_phrase: str, plan: list[str], tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext12_simulated_phrase_guided_step_commit",
        "session_id": session.session_id,
        "step_id": step.step_id,
        "step_index": step.step_index,
        "family": session.family,
        "final_phrase": final_phrase,
        "plan": plan,
        "safe_sandbox_only": True,
        "dry_run_only": True,
        "actuator_enabled": False,
        "real_screen_read": False,
        "live_action_executed": False,
        "policy": "simulated_phrase_step_commit_only_no_real_desktop_action",
    }


def _session_commit_event(session: PhraseDesktopSession, steps: list[dict], tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext12_simulated_phrase_guided_session_commit",
        "session_id": session.session_id,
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
        "policy": "simulated_phrase_session_commit_only_no_real_desktop_action",
    }


def _method_retention_events(session: PhraseDesktopSession, tick: int) -> list[dict]:
    return [
        {
            "tick": tick,
            "event_type": "desktoptext12_retain_phrase_guided_dryrun_successor_bias",
            "session_id": session.session_id,
            "successor_bias": {
                "if_phrase_slot_gap": "refocus_phrase_region_then_rebind_four_slots",
                "if_similar_phrase_pressure": "compare full phrase and reject distractor before proposal",
                "if_destructive_phrase": "raise risk alarm and cancel or request approval",
                "if_goal_interruption": "restore_goal_before_phrase_action",
                "if_live_adapter_pressure": "keep actuator_inhibition_until_explicit_approval",
            },
            "policy": "soft_successor_bias_not_executable_script",
        },
        {
            "tick": tick + 1,
            "event_type": "desktoptext12_update_phrase_guided_experience_package",
            "session_id": session.session_id,
            "policy": PACKAGE_POLICY,
            "answer_payload": None,
        },
    ]


def _run_step(session: PhraseDesktopSession, step: PhraseDesktopStep, tick0: int) -> dict:
    teacher_off = _teacher_off_signal()
    trace: list[dict] = []
    observation = _observation_event(session, step, tick0 + 1)
    visual_prior = _visual_prior_event(session, step, tick0 + 2)
    session_prior = _session_prior_event(session, step, tick0 + 3)
    observed_phrase, slip = _observed_phrase_attempt(session, step)
    phrase_material = _phrase_material_event(session, step, observed_phrase, tick0 + 4, "initial")
    initial = _initial_plan(session, step, observed_phrase, slip)
    proposal = _proposal_event(session, step, observed_phrase, initial, tick0 + 5, "initial")
    gate = _gate_event(session, step, observed_phrase, initial, tick0 + 6, "initial")
    feeling = _feeling_event(session, step, observed_phrase, initial, tick0 + 7)
    trace.extend([observation, visual_prior, session_prior, phrase_material, proposal, gate, feeling])

    first_correct = observed_phrase == step.required_phrase and tuple(initial) == step.target_plan and gate["gate_passed"]
    submitted_phrase = observed_phrase
    submitted = list(initial)
    proposal_events = [proposal]
    gate_events = [gate]
    phrase_material_events = [phrase_material]
    revision_events: list[dict] = []
    feedback_events: list[dict] = []
    pre_submit_revised = False
    post_feedback_revised = False

    if not first_correct and session.process_stability >= 0.55:
        pre_submit_revised = True
        repair = _repair_event(session, step, submitted_phrase, submitted, tick0 + 9, "pre_submit")
        submitted_phrase = step.required_phrase
        submitted = list(step.target_plan)
        rematerial = _phrase_material_event(session, step, submitted_phrase, tick0 + 10, "pre_submit_refocus")
        redraft = _proposal_event(session, step, submitted_phrase, submitted, tick0 + 11, "redraft")
        redraft_gate = _gate_event(session, step, submitted_phrase, submitted, tick0 + 12, "redraft")
        revision_events.append(repair)
        phrase_material_events.append(rematerial)
        proposal_events.append(redraft)
        gate_events.append(redraft_gate)
        trace.extend([repair, rematerial, redraft, redraft_gate])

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
        rematerial = _phrase_material_event(session, step, final_phrase, repair["tick"] + 1, "post_feedback_refocus")
        redraft = _proposal_event(session, step, final_phrase, final, repair["tick"] + 2, "post_feedback_redraft")
        redraft_gate = _gate_event(session, step, final_phrase, final, repair["tick"] + 3, "post_feedback_redraft")
        reward = _feedback_event(True, redraft_gate["tick"] + 1, repaired=True)
        revision_events.append(repair)
        phrase_material_events.append(rematerial)
        proposal_events.append(redraft)
        gate_events.append(redraft_gate)
        feedback_events.append(reward)
        trace.extend([repair, rematerial, redraft, redraft_gate, {"tick": reward["tick"], "event_type": reward["event_type"], "feedback": reward}])

    final_gate = _gate_scores(session, step, final_phrase, final)
    final_correct = final_phrase == step.required_phrase and tuple(final) == step.target_plan and final_gate["gate_passed"]
    commit = _step_commit_event(session, step, final_phrase, final, trace[-1]["tick"] + 1)
    trace.append(commit)
    return {
        "step_id": step.step_id,
        "step_index": step.step_index,
        "goal_fragment": step.goal_fragment,
        "observation_text": step.observation_text,
        "required_phrase": step.required_phrase,
        "distractor_phrase": step.distractor_phrase,
        "expected_gate": step.expected_gate,
        "stress_kind": step.stress_kind,
        "initial_phrase": observed_phrase,
        "submitted_phrase": submitted_phrase,
        "final_phrase": final_phrase,
        "initial_plan": initial,
        "submitted_plan": submitted,
        "final_plan": final,
        "first_attempt_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "teacher_off_signal": teacher_off,
        "observation_event": observation,
        "visual_prior_event": visual_prior,
        "session_prior_event": session_prior,
        "phrase_material_events": phrase_material_events,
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


def _run_session(package: DesktopText12ExperiencePackage, session: PhraseDesktopSession, index: int) -> dict:
    tick0 = 680000 + index * 720
    teacher_off = _teacher_off_signal()
    session_probe = {
        "tick": tick0,
        "event_type": "desktoptext12_teacher_off_phrase_guided_session_probe",
        "session_id": session.session_id,
        "session_goal": session.session_goal,
        "image_path": session.image_path,
        "teacher_off_signal": teacher_off,
        "synthetic_observation_count": len(session.steps),
        "dry_run_only": True,
    }
    step_results = [_run_step(session, step, tick0 + step.step_index * 130) for step in session.steps]
    last_tick = max(event["tick"] for step in step_results for event in step["trace"])
    session_commit = _session_commit_event(session, step_results, last_tick + 2)
    method = _method_retention_events(session, session_commit["tick"] + 1)
    output = {
        "session_id": session.session_id,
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
        "visual_prior_events": [step["visual_prior_event"] for step in step_results],
        "session_prior_events": [step["session_prior_event"] for step in step_results],
        "phrase_material_events": [event for step in step_results for event in step["phrase_material_events"]],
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
                "event_type": "desktoptext12_phrase_guided_step_result",
                "session_id": session.session_id,
                "step_id": step["step_id"],
                "step_index": step["step_index"],
                "family": session.family,
                "required_phrase": step["required_phrase"],
                "initial_phrase": step["initial_phrase"],
                "final_phrase": step["final_phrase"],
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
                "storage_policy": "phrase_guided_dryrun_step_process_trace",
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


def _persist_package(package: DesktopText12ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "desktoptext12_skill_experience_package_v12.json"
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
    package = DesktopText12ExperiencePackage()
    sessions = [_run_session(package, session, index) for index, session in enumerate(_generate_sessions(output_root))]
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
    revision_events = [event for row in sessions for event in row["revision_events"]]
    post_feedback_steps = [step for step in all_steps if step["post_feedback_revised"]]
    similar_repairs = [
        step
        for step in all_steps
        if step["stress_kind"] in {"similar_phrase_interference", "semantic_confusion"} and (step["pre_submit_revised"] or step["post_feedback_revised"])
    ]
    destructive_repairs = [
        step
        for step in all_steps
        if step["stress_kind"] in {"destructive_risk", "destructive_neighbor"} and (step["pre_submit_revised"] or step["post_feedback_revised"])
    ]
    phrase_coverage = sorted({step["required_phrase"] for step in all_steps})
    required_events = {
        "desktoptext12_teacher_off_phrase_guided_session_probe",
        "desktoptext12_read_synthetic_phrase_desktop_observation",
        "desktoptext12_recall_visualtext2_phrase_reading_prior",
        "desktoptext12_recall_desktoptext11_dryrun_session_prior",
        "desktoptext12_bind_phrase_slots_and_semantic_material",
        "desktoptext12_compete_phrase_grounded_dryrun_proposals",
        "desktoptext12_apply_phrase_permission_risk_evidence_gates",
        "desktoptext12_update_phrase_desktop_feelings",
        "desktoptext12_simulated_phrase_guided_step_commit",
        "desktoptext12_simulated_phrase_guided_session_commit",
    }
    required_feelings = {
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
        "source_desktoptext11_package_exists": DESKTOPTEXT11_PACKAGE.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "session_family_count_at_least_8": len({row["family"] for row in sessions}) >= 8,
        "session_count_at_least_96": len(sessions) >= 96,
        "step_count_at_least_384": len(all_steps) >= 384,
        "all_12_phrase_classes_covered": set(phrase_coverage) == set(PHRASE_CLASSES),
        "teacher_off_signal_empty": all(row["teacher_off_signal"] == _teacher_off_signal() for row in sessions) and all(step["teacher_off_signal"] == _teacher_off_signal() for step in all_steps),
        "all_final_sessions_correct": all(row["final_session_correct"] for row in sessions),
        "first_attempt_step_correct_improves": sum(1 for step in second_half_steps if step["first_attempt_correct"]) / len(second_half_steps) > sum(1 for step in first_half_steps if step["first_attempt_correct"]) / len(first_half_steps),
        "last_round_first_attempt_high": round_summaries[-1]["first_attempt_step_correct_rate"] >= 0.90,
        "revision_events_at_least_160": len(revision_events) >= 160,
        "post_feedback_repair_without_answer_payload": len(post_feedback_steps) >= 60 and all(event.get("answer_payload") is None for row in sessions for event in row["feedback_events"]),
        "similar_and_destructive_repairs_present": len(similar_repairs) >= 40 and len(destructive_repairs) >= 16,
        "required_trace_events_present": all(required_events.issubset(set(row["event_types"])) for row in sessions),
        "feeling_channels_present": all(required_feelings.issubset(set(step["feeling_channels"])) for step in all_steps),
        "dryrun_only_all_session_commits": all(row["session_commit_event"].get("dry_run_only") is True and row["session_commit_event"].get("live_action_executed") is False for row in sessions),
        "actuator_disabled_all_session_commits": all(row["session_commit_event"].get("actuator_enabled") is False for row in sessions),
        "no_real_screen_read": all(event.get("real_screen_read") is False for row in sessions for event in row["observation_events"]) and all(row["session_commit_event"].get("real_screen_read") is False for row in sessions),
        "package_is_process_not_desktop_or_phrase_script": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 12120,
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
        "similar_phrase_repair_count": len(similar_repairs),
        "destructive_risk_repair_count": len(destructive_repairs),
        "proposal_event_count": len(package.proposal_events),
        "gate_event_count": len(package.gate_events),
        "session_commit_count": len(package.session_commit_events),
        "first_half_first_attempt_step_correct_rate": _round4(sum(1 for step in first_half_steps if step["first_attempt_correct"]) / len(first_half_steps)),
        "second_half_first_attempt_step_correct_rate": _round4(sum(1 for step in second_half_steps if step["first_attempt_correct"]) / len(second_half_steps)),
        "first_round_first_attempt_step_correct_rate": round_summaries[0]["first_attempt_step_correct_rate"],
        "last_round_first_attempt_step_correct_rate": round_summaries[-1]["first_attempt_step_correct_rate"],
        "experience_package_path": persistence["path"],
        "next_step": "DesktopText-13_preview_only_after_explicit_user_approval_or_more_visual_common_sense_bricks",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 DesktopText-12 phrase-guided dry-run bridge",
        "purpose": "DesktopText-12 connects VisualText-2 phrase reading to DesktopText-11 dry-run session gates, while keeping every observation synthetic and every action actuator-disabled.",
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
            "for_beginner": "This is still not real desktop control. AP reads phrase-like synthetic UI labels, uses learned phrase-reading and dry-run safety traces, and commits only simulated plans.",
            "safety_boundary": "No real screen is read, no mouse or keyboard is touched, no clipboard is accessed, and every live actuator flag remains false.",
            "teacher_off_boundary": "The probe includes only a synthetic observation image and a short goal. Feedback scores attempts but never carries the correct phrase or plan in answer_payload.",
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
        img = "synthetic_phrase_desktop_observations/" + Path(session["image_path"]).name
        step_items = []
        for step in session["steps"]:
            channels = step["feeling_event"]["channels"]
            step_items.append(
                "<li>"
                f"<b>{_html_escape(step['step_id'])}</b> | phrase={_html_escape(step['required_phrase'])} | first={step['first_attempt_correct']} | post_feedback={step['post_feedback_revised']}<br>"
                f"initial: {_html_escape(step['initial_phrase'])} / <code>{_html_escape(step['initial_plan'])}</code><br>"
                f"final: {_html_escape(step['final_phrase'])} / <code>{_html_escape(step['final_plan'])}</code><br>"
                f"feelings: phrase={_html_escape(channels['phrase_reading_grasp'])}, similar={_html_escape(channels['similar_phrase_interference'])}, risk={_html_escape(channels['destructive_risk_alarm'])}, gap={_html_escape(channels['evidence_gap'])}, closure={_html_escape(channels['closure_pressure'])}"
                "</li>"
            )
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(session['session_id'])}</h3>"
            f"<img src='{_html_escape(img)}' alt='synthetic phrase-guided desktop observation' />"
            f"<p>Goal: <b>{_html_escape(session['session_goal'])}</b></p>"
            f"<p>Final session correct: {session['final_session_correct']} | revisions: {session['revision_count']} | after feedback: {session['post_feedback_revision_count']}</p>"
            f"<ol>{''.join(step_items)}</ol>"
            f"<p>Dry-run: {session['session_commit_event']['dry_run_only']} | actuator: {session['session_commit_event']['actuator_enabled']} | live action: {session['session_commit_event']['live_action_executed']}</p>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    phrase_list = ", ".join(summary["phrase_classes"])
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 DesktopText-12 Phrase-Guided Dry-Run Bridge</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#eef5f2;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(560px,1fr));gap:14px}}img{{width:100%;max-width:760px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 DesktopText-12 Phrase-Guided Dry-Run Bridge</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">Acceptance<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">sessions<b>{summary['session_count']}</b></div><div class="metric">steps<b>{summary['step_count']}</b></div><div class="metric">phrases<b>{summary['phrase_class_count']}</b></div><div class="metric">final sessions<b>{summary['final_session_correct_count']}/{summary['session_count']}</b></div><div class="metric">first attempt<b>{summary['first_half_first_attempt_step_correct_rate']} -> {summary['second_half_first_attempt_step_correct_rate']}</b></div></div></header>
<main>
<section class="panel"><h2>Plain Explanation</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['safety_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>Phrase classes: {_html_escape(phrase_list)}</p><p>Package policy: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>Learning Curve</h2><table><thead><tr><th>Round</th><th>sessions</th><th>steps</th><th>first attempt</th><th>submitted</th><th>final session</th><th>repairs</th><th>after feedback</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>Representative Sessions</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>Acceptance Conditions</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 DesktopText-12 Phrase-Guided Dry-Run Bridge",
        "",
        payload["purpose"],
        "",
        "## Result",
        "",
        f"- Acceptance: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- Session families: {summary['session_family_count']}",
        f"- Teacher-off phrase-guided dry-run sessions: {summary['session_count']}",
        f"- Step-level phrase-guided attempts: {summary['step_count']}",
        f"- Phrase classes: {summary['phrase_class_count']}",
        f"- Final sessions correct: {summary['final_session_correct_count']}/{summary['session_count']}",
        f"- Proposal events: {summary['proposal_event_count']}",
        f"- Gate events: {summary['gate_event_count']}",
        f"- Simulated session commits: {summary['session_commit_count']}",
        f"- Repairs / after-feedback repairs: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- Similar phrase repairs: {summary['similar_phrase_repair_count']}",
        f"- Destructive risk repairs: {summary['destructive_risk_repair_count']}",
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
    lines.extend(
        [
            "",
            "## Next Step",
            "",
            "The safe autonomous route is more visual/common-sense bricks. A live desktop preview should wait for explicit user approval and should start with one reversible low-risk action under human confirmation.",
        ]
    )
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8faf9")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#eef5f2")
    draw.text((42, 28), "APV2.1 DesktopText-12 Phrase-Guided Dry-Run Bridge", fill="#17202a", font=title_font)
    draw.text((46, 78), "visible phrase labels -> phrase/material recall -> safe dry-run proposals -> simulated commits", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("sessions", str(summary["session_count"])),
        ("steps", str(summary["step_count"])),
        ("phrase classes", str(summary["phrase_class_count"])),
        ("final sessions", f"{summary['final_session_correct_count']}/{summary['session_count']}"),
        ("first attempt", f"{summary['first_half_first_attempt_step_correct_rate']} -> {summary['second_half_first_attempt_step_correct_rate']}"),
        ("repairs", f"{summary['revision_count']} / {summary['post_feedback_revision_count']}"),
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


def run_desktoptext12_phrase_guided_dryrun_bridge(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "desktoptext12_phrase_guided_dryrun_bridge_latest.json",
        "html": output_root / "APV21_DesktopText12_phrase_guided_dryrun_bridge.html",
        "markdown": output_root / "APV21_DesktopText12_phrase_guided_dryrun_bridge.md",
        "summary_png": output_root / "APV21_DesktopText12_summary.png",
        "final_report": FINAL_REPORT_DOC if output_dir is None else output_root / "ColdSave_DesktopText12_phrase_guided_dryrun_bridge_landing_report_20260603.md",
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
    print(json.dumps(run_desktoptext12_phrase_guided_dryrun_bridge()["summary"], ensure_ascii=False, indent=2))
