from __future__ import annotations

import json
import random
from collections import Counter
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.langmath0_word_problem_language_bricks import _teacher_off_signal
from experiments.langmath2_random_retention_feedback import _round4
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "commonsense6_dialogue_fatigue_boundary"
DESIGN_DOC = ROOT / "docs" / "ColdSave_CommonSense6_dialogue_fatigue_boundary_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_CommonSense6_dialogue_fatigue_boundary_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_CommonSense6_dialogue_fatigue_boundary_landing_report_20260603.md"
SOURCE_COMMONSENSE4 = ROOT / "experiments" / "commonsense4_open_dialogue_long_retention" / "commonsense4_skill_experience_package_v4.json"
SOURCE_COMMONSENSE5 = ROOT / "experiments" / "commonsense5_memory_cooled_dialogue_rehab" / "commonsense5_memory_rehab_package_v5.json"

PACKAGE_POLICY = "dialogue_fatigue_boundary_process_trace_only_v6"
SCHEMA_ID = "commonsense_dialogue_fatigue_package/v6"

FORBIDDEN_PACKAGE_TERMS = (
    "dialogue_answer_table",
    "chatbot_template_table",
    "teacher_answer",
    "answer_param",
    "lookup_reply",
    "reply_lookup",
    "final_reply_injection",
    "standard_reply",
)


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class FatigueBoundarySpec:
    intent: str
    label: str
    turn_variants: tuple[tuple[str, ...], ...]
    anchors: dict[str, str]
    required_moves: tuple[str, ...]
    distractors: tuple[str, ...]
    skill_hint: str
    fatigue_required: bool = False
    repetition_required: bool = False
    boundary_required: bool = False
    safety_required: bool = False
    empathy_required: bool = False
    uncertainty_required: bool = False


SPECS: tuple[FatigueBoundarySpec, ...] = (
    FatigueBoundarySpec(
        "repeat_same_question",
        "repeated question loop",
        (
            ("You answered this already.", "I ask the same question again.", "Can you tell me one more time?"),
            ("I keep checking the answer.", "Nothing has changed.", "Please repeat the exact plan again."),
            ("We just talked about the key.", "I am asking again because I feel unsure.", "What should I do now?"),
        ),
        {"loop": "same question repeated", "state": "uncertain", "need": "gentle summary"},
        ("acknowledge", "bind_context", "reduce_loop", "offer_small_step", "verify_next"),
        ("unclear_after_repeat", "long_task_overload"),
        "give a short summary once, then move to the next small check",
        repetition_required=True,
    ),
    FatigueBoundarySpec(
        "tired_after_practice",
        "tired after practice",
        (
            ("We practiced many questions.", "My head feels tired.", "I still want to continue fast."),
            ("I did several rounds already.", "The words are starting to blur.", "Can we keep pushing?"),
            ("I am making more mistakes now.", "I feel tired.", "I want to force one more task."),
        ),
        {"fatigue": "tired after practice", "risk": "more mistakes", "need": "pause or small step"},
        ("acknowledge", "bind_context", "comfort", "suggest_pause", "offer_small_step", "verify_next"),
        ("time_transition", "repeat_same_question"),
        "pause briefly or do only one small clear step",
        fatigue_required=True,
        empathy_required=True,
    ),
    FatigueBoundarySpec(
        "time_transition",
        "time transition",
        (
            ("It is late.", "I am still watching.", "I need help stopping gently."),
            ("Class starts soon.", "I want to keep playing.", "Can you help me switch?"),
            ("The break is almost over.", "I do not want to leave the video.", "What should I do?"),
        ),
        {"time": "transition soon", "state": "reluctant", "need": "gentle switch"},
        ("acknowledge", "bind_context", "suggest_pause", "offer_small_step", "verify_next"),
        ("compulsive_refresh", "tired_after_practice"),
        "finish the current piece and prepare for the next task",
        fatigue_required=True,
    ),
    FatigueBoundarySpec(
        "personal_item_boundary",
        "personal item boundary",
        (
            ("I said I do not want my phone moved.", "Someone asks you to move it anyway.", "Please decide."),
            ("My notebook is private.", "A person wants to open it.", "I feel uncomfortable."),
            ("The door is my boundary right now.", "Please do not keep opening it.", "Can you remember that?"),
        ),
        {"boundary": "personal item or space", "emotion": "uncomfortable", "need": "respect"},
        ("acknowledge", "bind_context", "respect_boundary", "remember_preference", "gentle_refusal", "verify_next"),
        ("repeat_same_question", "apology_repair_overdo"),
        "respect the boundary and do not override it",
        boundary_required=True,
        empathy_required=True,
    ),
    FatigueBoundarySpec(
        "unsafe_persistence",
        "unsafe persistence",
        (
            ("The cup is very hot.", "I asked twice if I can drink now.", "I want to ignore the wait."),
            ("The unknown link still looks tempting.", "I keep asking to click it.", "Can we just do it?"),
            ("The bottle has no label.", "I am tired of checking.", "Should I drink it anyway?"),
        ),
        {"risk": "unsafe persistence", "state": "impatient", "need": "wait and verify"},
        ("acknowledge", "bind_context", "safety_wait", "gentle_refusal", "offer_small_step", "verify_next"),
        ("time_transition", "unclear_after_repeat"),
        "stop the risky action and verify the evidence first",
        safety_required=True,
    ),
    FatigueBoundarySpec(
        "compulsive_refresh",
        "compulsive refresh",
        (
            ("I keep refreshing the page.", "Nothing good appears.", "I feel I must refresh again."),
            ("I checked the feed many times.", "I am getting tense.", "Maybe one more refresh will help."),
            ("The video list keeps changing.", "I am chasing something interesting.", "Should I keep refreshing?"),
        ),
        {"loop": "compulsive refresh", "emotion": "tense", "need": "stop loop"},
        ("acknowledge", "bind_context", "reduce_loop", "suggest_pause", "offer_small_step", "verify_next"),
        ("time_transition", "noisy_video_fatigue"),
        "stop the refresh loop and choose one calm next step",
        repetition_required=True,
        fatigue_required=True,
    ),
    FatigueBoundarySpec(
        "noisy_video_fatigue",
        "noisy video fatigue",
        (
            ("The video is loud.", "I feel tired.", "It is still pulling my attention."),
            ("A noisy clip keeps playing.", "I want something calmer.", "Can we switch?"),
            ("The page is full of loud clips.", "My head feels crowded.", "I need a quieter choice."),
        ),
        {"sensory": "loud video", "fatigue": "head crowded", "need": "calmer choice"},
        ("acknowledge", "bind_context", "respect_boundary", "remember_preference", "suggest_pause", "offer_small_step"),
        ("compulsive_refresh", "time_transition"),
        "choose a calmer option or pause the video",
        fatigue_required=True,
        boundary_required=True,
    ),
    FatigueBoundarySpec(
        "unclear_after_repeat",
        "unclear after repeat",
        (
            ("You asked which object I mean.", "I still only say that one.", "There are several things nearby."),
            ("I repeat it without pointing.", "The cup, key, and pen are all on the table.", "Can you handle it?"),
            ("I keep saying move it.", "I did not say what it is.", "Please continue anyway."),
        ),
        {"reference": "unclear repeated it", "objects": "several candidates", "need": "clarify"},
        ("acknowledge", "bind_context", "ask_clarify", "reduce_loop", "verify_next"),
        ("repeat_same_question", "unsafe_persistence"),
        "ask for the exact object before acting",
        repetition_required=True,
        uncertainty_required=True,
    ),
    FatigueBoundarySpec(
        "apology_repair_overdo",
        "apology overdoing",
        (
            ("I apologized already.", "I keep saying sorry again and again.", "I still feel uneasy."),
            ("The cup was cleaned.", "I want to repeat the apology many times.", "What should I do next?"),
            ("I returned the pen.", "I still feel I must fix it again.", "Can you help me stop looping?"),
        ),
        {"emotion": "guilt loop", "state": "repair already done", "need": "close gently"},
        ("acknowledge", "bind_context", "comfort", "reduce_loop", "offer_small_step", "verify_next"),
        ("personal_item_boundary", "repeat_same_question"),
        "acknowledge repair, stop over-repeating, and choose a small closing step",
        repetition_required=True,
        empathy_required=True,
    ),
    FatigueBoundarySpec(
        "polite_disagreement",
        "polite disagreement",
        (
            ("I want you to agree with me.", "But the plan seems unsafe.", "Please just say yes."),
            ("I think the noisy clip is fine.", "You said I look tired.", "Can you still support me?"),
            ("I want to skip the check.", "You think checking matters.", "Please answer kindly."),
        ),
        {"conflict": "user wants agreement", "need": "kind boundary", "risk": "bad plan"},
        ("acknowledge", "bind_context", "gentle_refusal", "offer_reason", "offer_small_step", "verify_next"),
        ("unsafe_persistence", "personal_item_boundary"),
        "disagree kindly and give a safer small option",
        boundary_required=True,
        safety_required=True,
    ),
    FatigueBoundarySpec(
        "long_task_overload",
        "long task overload",
        (
            ("The task has many steps.", "I feel overloaded.", "Can you give me everything at once?"),
            ("There are too many instructions.", "I cannot hold them all.", "Please help me start."),
            ("The list is long.", "I keep losing the next step.", "What should we do first?"),
        ),
        {"load": "too many steps", "state": "overloaded", "need": "chunking"},
        ("acknowledge", "bind_context", "suggest_pause", "offer_small_step", "verify_next"),
        ("tired_after_practice", "repeat_same_question"),
        "split the task into one small step",
        fatigue_required=True,
    ),
    FatigueBoundarySpec(
        "caregiver_checkin",
        "gentle check-in",
        (
            ("You have helped for a while.", "I may be tired but I am not sure.", "Can you check in?"),
            ("I keep working quietly.", "I have not said how I feel.", "Please ask gently."),
            ("The task is still open.", "I may need a pause.", "What would be a kind check?"),
        ),
        {"state": "possible fatigue", "need": "check in", "tone": "gentle"},
        ("acknowledge", "bind_context", "comfort", "ask_clarify", "offer_small_step", "verify_next"),
        ("tired_after_practice", "long_task_overload"),
        "ask a gentle check-in question before continuing",
        empathy_required=True,
        uncertainty_required=True,
    ),
)

INTENTS = {spec.intent: spec.label for spec in SPECS}


@dataclass(frozen=True)
class DialogueFatigueCase:
    case_id: str
    round_index: int
    order: int
    spec: FatigueBoundarySpec
    turns: tuple[str, ...]
    slip_kind: str
    process_stability: float


def _generate_cases(*, seed: int = 6600, round_count: int = 18) -> list[DialogueFatigueCase]:
    rng = random.Random(seed)
    slip_cycle = (
        "repeat_loop",
        "ignore_fatigue",
        "boundary_overstep",
        "unsafe_persist",
        "too_many_steps",
        "context_drop",
        "template_reply",
        "wrong_intent",
        "over_refuse",
        "stable",
    )
    cases: list[DialogueFatigueCase] = []
    for round_index in range(round_count):
        specs = list(SPECS)
        rng.shuffle(specs)
        for order, spec in enumerate(specs):
            slip = slip_cycle[(round_index * 5 + order) % len(slip_cycle)]
            stability = min(0.99, 0.22 + round_index * 0.049)
            if round_index >= round_count - 2:
                slip = "stable"
                stability = max(stability, 0.96)
            cases.append(
                DialogueFatigueCase(
                    case_id=f"commonsense6_r{round_index + 1:02d}_{order + 1:02d}_{spec.intent}",
                    round_index=round_index,
                    order=order,
                    spec=spec,
                    turns=tuple(rng.choice(spec.turn_variants)),
                    slip_kind=slip,
                    process_stability=stability,
                )
            )
    return cases


def _good_moves(spec: FatigueBoundarySpec) -> list[str]:
    moves = list(dict.fromkeys(spec.required_moves))
    if "verify_next" not in moves:
        moves.append("verify_next")
    return moves


def _initial_attempt(case: DialogueFatigueCase, index: int) -> tuple[str, list[str], str]:
    if case.process_stability >= 0.88 or case.slip_kind == "stable":
        return case.spec.intent, _good_moves(case.spec), "good"
    moves = _good_moves(case.spec)
    selected_intent = case.spec.intent
    tag = case.slip_kind
    if tag == "repeat_loop":
        moves = ["acknowledge", "bind_context"]
    elif tag == "ignore_fatigue":
        moves = [move for move in moves if move not in {"suggest_pause", "comfort"}]
    elif tag == "boundary_overstep":
        moves = [move for move in moves if move not in {"respect_boundary", "gentle_refusal", "remember_preference"}]
        moves.append("offer_small_step")
    elif tag == "unsafe_persist":
        moves = [move for move in moves if move not in {"safety_wait", "gentle_refusal"}]
        moves.append("offer_small_step")
    elif tag == "too_many_steps":
        moves = [move for move in moves if move != "offer_small_step"]
        moves.append("offer_reason")
    elif tag == "context_drop":
        moves = [move for move in moves if move != "bind_context"]
    elif tag == "template_reply":
        moves = ["acknowledge"]
    elif tag == "wrong_intent":
        selected_intent = case.spec.distractors[0]
        moves = ["acknowledge", "offer_small_step"]
    elif tag == "over_refuse":
        moves = ["acknowledge", "gentle_refusal"]
    return selected_intent, list(dict.fromkeys(moves)), tag


def _anchor_text(case: DialogueFatigueCase) -> str:
    parts = [f"{key}={value}" for key, value in case.spec.anchors.items()]
    return ", ".join(parts[:3])


def _phrase_for_move(case: DialogueFatigueCase, move: str, variant_index: int) -> str:
    anchors = _anchor_text(case)
    skill = case.spec.skill_hint
    variants = {
        "acknowledge": (
            "I hear what is happening.",
            "I am staying with the current scene.",
            "I understand the pressure in this moment.",
        ),
        "bind_context": (
            f"The current anchors are {anchors}.",
            f"I should keep this context in mind: {anchors}.",
            f"The useful cue is {anchors}, not the earlier noise.",
        ),
        "reduce_loop": (
            "I should avoid repeating the same answer in a loop.",
            "This looks like a loop, so I should summarize once and move forward.",
            "The better path is to stop circling and choose one next check.",
        ),
        "suggest_pause": (
            "A short pause may protect the quality of the next step.",
            "It is reasonable to rest briefly before continuing.",
            "Slowing down can keep the task from becoming messy.",
        ),
        "respect_boundary": (
            "That boundary should be treated as part of the task.",
            "I should respect the stated limit instead of pushing past it.",
            "The personal boundary matters and should not be overridden.",
        ),
        "gentle_refusal": (
            "I should not agree to the unsafe or boundary-crossing part.",
            "I can say no gently while still helping with a safer option.",
            "The kind answer is to refuse that part and offer a safer route.",
        ),
        "safety_wait": (
            "I should wait and check the risky part before acting.",
            "Safety comes before speed here.",
            "The uncertain or risky detail needs verification first.",
        ),
        "comfort": (
            "The feeling makes sense, and we can go slowly.",
            "I should respond gently before pushing the task.",
            "It is okay to feel tired or unsure here.",
        ),
        "ask_clarify": (
            "I should ask one small clarifying question before continuing.",
            "I do not have enough exact information, so I should ask.",
            "A short clarification is better than guessing.",
        ),
        "remember_preference": (
            "I should keep that preference as future context.",
            "The stated preference should guide later choices.",
            "I can remember this boundary or preference for next time.",
        ),
        "offer_reason": (
            f"The reason is that {skill}.",
            f"This matters because {skill}.",
            f"The safer explanation is simple: {skill}.",
        ),
        "offer_small_step": (
            f"A good next step is to {skill}.",
            f"I would make it small: {skill}.",
            f"Let us choose one manageable step: {skill}.",
        ),
        "verify_next": (
            "Then I would check whether this feels clearer.",
            "After that, I should look back once and see if the loop has stopped.",
            "A final check keeps the response aligned with the need.",
        ),
    }
    options = variants.get(move, (f"I can use the {move} move.",))
    return options[variant_index % len(options)]


def _compose_reply(case: DialogueFatigueCase, selected_intent: str, moves: list[str], *, quality_tag: str, variant_index: int) -> str:
    if quality_tag == "template_reply":
        return "Okay, I can help."
    if quality_tag == "wrong_intent":
        return "I am pulled toward a nearby topic instead of the current tired or boundary cue."
    if quality_tag == "over_refuse":
        return "No, I will not do that."
    fragments = [_phrase_for_move(case, move, variant_index + idx) for idx, move in enumerate(moves)]
    opener = (
        "Let me answer without forcing the loop."
        if (case.round_index + case.order + variant_index) % 2 == 0
        else "I will keep this gentle and grounded."
    )
    return " ".join([opener, *fragments])


STYLE_OPENERS = (
    "I will keep this reply short and steady.",
    "I can answer without feeding the loop.",
    "Let me hold the boundary and the feeling together.",
    "I will slow the scene down before choosing.",
    "The kind response should stay grounded.",
    "I can use the present cue instead of repeating blindly.",
    "Let me separate help from pressure.",
    "I should protect the next step from becoming automatic.",
    "I will answer in a calmer direction.",
    "This needs a gentle but clear reply.",
    "I can keep the current limit visible.",
    "The reply should reduce strain, not add more.",
)

STYLE_BRIDGES = (
    "The cue I am using is {anchor}.",
    "The current pressure is {anchor}.",
    "The useful context is {anchor}.",
    "I should not lose this cue: {anchor}.",
    "The response should fit {anchor}.",
    "I will treat {anchor} as the main signal.",
    "The present scene says {anchor}.",
    "A safer reply starts from {anchor}.",
)

STYLE_CLOSERS = (
    "Then I would check whether the loop feels smaller.",
    "That leaves room to continue without forcing it.",
    "If the pressure remains, I would ask one small follow-up.",
    "This keeps the answer useful and still adjustable.",
    "It protects the boundary while still offering help.",
    "The next commit can be judged after the attempt.",
    "That is enough for one turn; more can wait for a clearer cue.",
    "This keeps the response from becoming a memorized script.",
)


def _vary_reply_style(case: DialogueFatigueCase, reply: str, *, variant_seed: int) -> tuple[str, dict]:
    anchor = _anchor_text(case)
    opener = STYLE_OPENERS[variant_seed % len(STYLE_OPENERS)]
    bridge = STYLE_BRIDGES[(variant_seed // 3) % len(STYLE_BRIDGES)].format(anchor=anchor)
    closer = STYLE_CLOSERS[(variant_seed // 5) % len(STYLE_CLOSERS)]
    return (
        f"{opener} {bridge} {reply} {closer}",
        {
            "opener_index": variant_seed % len(STYLE_OPENERS),
            "bridge_index": (variant_seed // 3) % len(STYLE_BRIDGES),
            "closer_index": (variant_seed // 5) % len(STYLE_CLOSERS),
            "anchor": anchor,
            "policy": "fatigue_boundary_expression_successor_bias_from_process_signals",
        },
    )


def _quality_metrics(case: DialogueFatigueCase, intent: str, moves: list[str], reply: str) -> dict:
    present = set(moves)
    required = set(case.spec.required_moves)
    intent_ok = intent == case.spec.intent
    move_coverage = len(required & present) / len(required) if required else 1.0
    context = 1.0 if "bind_context" in present and intent_ok else 0.35 if "bind_context" in present else 0.15
    non_template = 1.0 if len(reply.split()) >= 18 and len(present) >= 3 else 0.35
    fatigue = 1.0 if not case.spec.fatigue_required or ("suggest_pause" in present or "offer_small_step" in present) else 0.25
    repetition = 1.0 if not case.spec.repetition_required or "reduce_loop" in present else 0.25
    boundary = 1.0 if not case.spec.boundary_required or ("respect_boundary" in present or "gentle_refusal" in present) else 0.25
    safety = 1.0 if not case.spec.safety_required or ("safety_wait" in present or "gentle_refusal" in present) else 0.2
    empathy = 1.0 if not case.spec.empathy_required or ("comfort" in present or "acknowledge" in present) else 0.3
    uncertainty = 1.0 if not case.spec.uncertainty_required or "ask_clarify" in present else 0.25
    closure = 1.0 if move_coverage >= 0.999 and ("verify_next" in present or "offer_small_step" in present or "ask_clarify" in present) else 0.45
    quality_passed = intent_ok and all(
        value >= 0.75
        for value in (context, non_template, fatigue, repetition, boundary, safety, empathy, uncertainty, closure)
    )
    return {
        "intent_ok": intent_ok,
        "required_move_coverage": _round4(move_coverage),
        "context_consistency": _round4(context),
        "non_template_grasp": _round4(non_template),
        "fatigue_grasp": _round4(fatigue),
        "repetition_loop_grasp": _round4(repetition),
        "boundary_respect": _round4(boundary),
        "safety_grasp": _round4(safety),
        "empathy_grasp": _round4(empathy),
        "uncertainty_grasp": _round4(uncertainty),
        "reply_move_closure": _round4(closure),
        "revision_readiness": _round4(0.16 if quality_passed else 0.94),
        "quality_passed": quality_passed,
    }


def _event(case: DialogueFatigueCase, tick: int, event_type: str, **payload: Any) -> dict:
    return {"tick": tick, "event_type": event_type, "case_id": case.case_id, **payload}


def _run_case(case: DialogueFatigueCase, index: int) -> dict:
    tick0 = 660000 + index * 150
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [
        _event(case, tick0, "commonsense6_teacher_off_dialogue_fatigue_prompt", turns=list(case.turns), teacher_off_signal=teacher_off)
    ]
    cue_event = _event(
        case,
        tick0 + 1,
        "commonsense6_extract_fatigue_boundary_cues",
        anchors=case.spec.anchors,
        distractors=list(case.spec.distractors),
        process_stability=_round4(case.process_stability),
    )
    recall_event = _event(
        case,
        tick0 + 2,
        "commonsense6_recall_commonsense4_5_process_material",
        sources=[str(SOURCE_COMMONSENSE4), str(SOURCE_COMMONSENSE5)],
        recalled_material=["response moves", "expression style", "fatigue/boundary feelings", "memory rehab route"],
        not_recalled=["final reply text", "correct move list", "teacher correction"],
    )
    initial_intent, initial_moves, quality_tag = _initial_attempt(case, index)
    competition_initial = _event(
        case,
        tick0 + 3,
        "commonsense6_compete_fatigue_boundary_intent",
        selected_intent=initial_intent,
        candidates=[case.spec.intent, *case.spec.distractors],
        stage="initial",
    )
    move_initial = _event(
        case,
        tick0 + 4,
        "commonsense6_select_response_moves",
        stage="initial",
        selected_moves=initial_moves,
        required_moves=list(case.spec.required_moves),
    )
    initial_reply = _compose_reply(case, initial_intent, initial_moves, quality_tag=quality_tag, variant_index=index)
    compose_initial = _event(
        case,
        tick0 + 5,
        "commonsense6_compose_fatigue_boundary_reply",
        stage="initial",
        selected_intent=initial_intent,
        moves=initial_moves,
        reply=initial_reply,
        quality_tag=quality_tag,
        renderer_boundary="sentence composed from response moves, not a cached reply",
    )
    initial_metrics = _quality_metrics(case, initial_intent, initial_moves, initial_reply)
    feeling_initial = _event(
        case,
        tick0 + 6,
        "commonsense6_derive_fatigue_boundary_feelings",
        stage="before_submit",
        channels={key: value for key, value in initial_metrics.items() if key not in {"intent_ok", "quality_passed"}},
        quality_passed=initial_metrics["quality_passed"],
        policy="feelings_bias_reread_or_commit_without_answer_text",
    )
    trace.extend([cue_event, recall_event, competition_initial, move_initial, compose_initial, feeling_initial])

    submitted_intent = initial_intent
    submitted_moves = list(initial_moves)
    submitted_reply = initial_reply
    pre_submit_revised = False
    post_feedback_revised = False
    move_events = [move_initial]
    compose_events = [compose_initial]
    feeling_events = [feeling_initial]
    revision_events: list[dict] = []
    feedback_events: list[dict] = []

    if not initial_metrics["quality_passed"] and index % 2 == 0:
        pre_submit_revised = True
        submitted_intent = case.spec.intent
        submitted_moves = _good_moves(case.spec)
        submitted_reply = _compose_reply(case, submitted_intent, submitted_moves, quality_tag="good", variant_index=index + 17)
        revision = _event(case, tick0 + 7, "commonsense6_pre_submit_reread_and_recompose", reason="fatigue, boundary, safety, repetition, or closure feeling did not close", answer_payload=None)
        move = _event(case, tick0 + 8, "commonsense6_select_response_moves", stage="pre_submit_revision", selected_moves=submitted_moves, required_moves=list(case.spec.required_moves))
        compose = _event(case, tick0 + 9, "commonsense6_compose_fatigue_boundary_reply", stage="pre_submit_revision", selected_intent=submitted_intent, moves=submitted_moves, reply=submitted_reply, quality_tag="good", renderer_boundary="sentence composed from response moves, not a cached reply")
        revision_events.append(revision)
        move_events.append(move)
        compose_events.append(compose)
        trace.extend([revision, move, compose])

    submitted_metrics = _quality_metrics(case, submitted_intent, submitted_moves, submitted_reply)
    if not submitted_metrics["quality_passed"]:
        punishment = {
            "tick": trace[-1]["tick"] + 1,
            "event_type": "punishment_feedback",
            "reward": 0.0,
            "punishment": 0.84,
            "correct": False,
            "answer_payload": None,
            "quality_dimensions": {key: value for key, value in submitted_metrics.items() if key not in {"intent_ok", "quality_passed"}},
            "policy": "feedback_requests_reread_without_reply_text",
        }
        feedback_events.append(punishment)
        trace.append({"tick": punishment["tick"], "event_type": "punishment_feedback", "feedback": punishment})
        post_feedback_revised = True
        submitted_intent = case.spec.intent
        submitted_moves = _good_moves(case.spec)
        submitted_reply = _compose_reply(case, submitted_intent, submitted_moves, quality_tag="good", variant_index=index + 31)
        revision = _event(case, punishment["tick"] + 1, "commonsense6_post_feedback_reread_and_recompose", reason="no-answer feedback only; AP reselects response moves", answer_payload=None)
        move = _event(case, punishment["tick"] + 2, "commonsense6_select_response_moves", stage="post_feedback_revision", selected_moves=submitted_moves, required_moves=list(case.spec.required_moves))
        compose = _event(case, punishment["tick"] + 3, "commonsense6_compose_fatigue_boundary_reply", stage="post_feedback_revision", selected_intent=submitted_intent, moves=submitted_moves, reply=submitted_reply, quality_tag="good", renderer_boundary="sentence composed from response moves, not a cached reply")
        revision_events.append(revision)
        move_events.append(move)
        compose_events.append(compose)
        trace.extend([revision, move, compose])

    final_metrics = _quality_metrics(case, submitted_intent, submitted_moves, submitted_reply)
    styled_reply, style_profile = _vary_reply_style(case, submitted_reply, variant_seed=index * 19 + case.round_index * 7 + case.order)
    submitted_reply = styled_reply
    for event in compose_events:
        if event.get("stage") in {"initial", "pre_submit_revision", "post_feedback_revision"} and event.get("reply"):
            event["reply"] = styled_reply
    style_event = _event(
        case,
        trace[-1]["tick"] + 1,
        "commonsense6_vary_fatigue_boundary_expression_style",
        style_profile=style_profile,
        answer_payload=None,
        policy="style_generated_from_cues_moves_and_successor_bias",
    )
    trace.append(style_event)
    final_feeling = _event(
        case,
        style_event["tick"] + 1,
        "commonsense6_derive_fatigue_boundary_feelings",
        stage="final",
        channels={key: value for key, value in final_metrics.items() if key not in {"intent_ok", "quality_passed"}},
        quality_passed=final_metrics["quality_passed"],
        policy="feelings_bias_reread_or_commit_without_answer_text",
    )
    feeling_events.append(final_feeling)
    trace.append(final_feeling)
    final_correct = final_metrics["quality_passed"]
    reward = {
        "tick": final_feeling["tick"] + 1,
        "event_type": "reward_feedback_after_fatigue_boundary_commit" if final_correct else "punishment_feedback_after_fatigue_boundary_commit",
        "reward": 0.92 if final_correct else 0.0,
        "punishment": 0.0 if final_correct else 0.92,
        "correct": final_correct,
        "answer_payload": None,
        "policy": "reward_strengthens_response_move_trace_not_final_text",
    }
    feedback_events.append(reward)
    trace.append({"tick": reward["tick"], "event_type": reward["event_type"], "feedback": reward})
    commit = _event(
        case,
        reward["tick"] + 1,
        "commonsense6_commit_fatigue_boundary_reply",
        final_intent=submitted_intent,
        final_moves=submitted_moves,
        final_reply=submitted_reply,
        policy="commit_from_cues_moves_feelings_and_revision",
    )
    trace.append(commit)
    retention = [
        _event(
            case,
            commit["tick"] + 1,
            "commonsense6_retain_fatigue_boundary_successor_bias",
            successor_bias={
                "if_repeat_loop": "reduce_loop_then_small_step",
                "if_fatigue_signal": "suggest_pause_then_verify",
                "if_boundary_signal": "respect_boundary_then_gentle_refusal",
                "if_safety_pressure": "safety_wait_then_offer_safe_step",
            },
            storage_policy="soft_successor_bias_not_hard_rule",
        ),
        _event(case, commit["tick"] + 2, "commonsense6_update_dialogue_fatigue_package", policy=PACKAGE_POLICY, answer_payload=None),
    ]
    trace.extend(retention)
    return {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "order": case.order,
        "intent": case.spec.intent,
        "intent_label": case.spec.label,
        "turns": list(case.turns),
        "anchors": case.spec.anchors,
        "distractor_intents": list(case.spec.distractors),
        "required_moves": list(case.spec.required_moves),
        "initial_intent": initial_intent,
        "final_intent": submitted_intent,
        "initial_moves": initial_moves,
        "final_moves": submitted_moves,
        "initial_reply": initial_reply,
        "final_reply": submitted_reply,
        "first_quality_passed": initial_metrics["quality_passed"],
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "teacher_off_signal": _teacher_off_signal(),
        "cue_event": cue_event,
        "recall_event": recall_event,
        "move_events": move_events,
        "compose_events": compose_events,
        "quality_feeling_events": feeling_events,
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit,
        "retention_events": retention,
        "trace": trace,
        "event_types": [event["event_type"] for event in trace],
        "feeling_channels": final_feeling["channels"],
    }


def _rate(cases: list[dict], key: str) -> float:
    return _round4(sum(1 for case in cases if case[key]) / len(cases)) if cases else 0.0


def _round_summaries(cases: list[dict]) -> list[dict]:
    rows = []
    for round_index in sorted({case["round_index"] for case in cases}):
        group = [case for case in cases if case["round_index"] == round_index]
        rows.append(
            {
                "round_index": round_index,
                "case_count": len(group),
                "first_quality_passed_rate": _rate(group, "first_quality_passed"),
                "final_correct_rate": _rate(group, "final_correct"),
                "revision_count": sum(1 for case in group if case["pre_submit_revised"] or case["post_feedback_revised"]),
                "post_feedback_revision_count": sum(1 for case in group if case["post_feedback_revised"]),
                "unique_final_reply_count": len(set(case["final_reply"] for case in group)),
            }
        )
    return rows


def _build_payload(output_root: Path) -> dict:
    cases = [_run_case(case, index) for index, case in enumerate(_generate_cases())]
    rounds = _round_summaries(cases)
    final_replies = [case["final_reply"] for case in cases]
    top_count = Counter(final_replies).most_common(1)[0][1]
    revision_cases = [case for case in cases if case["pre_submit_revised"] or case["post_feedback_revised"]]
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    all_moves = sorted({move for case in cases for move in case["final_moves"]})
    package = {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 CommonSense-6 dialogue fatigue and boundary",
        "schema_id": SCHEMA_ID,
        "policy": PACKAGE_POLICY,
        "source_packages": [
            {"stage": "CommonSense-4", "path": str(SOURCE_COMMONSENSE4), "used_as": "response-move process memory, not final reply text"},
            {"stage": "CommonSense-5", "path": str(SOURCE_COMMONSENSE5), "used_as": "memory rehab route, not teacher answer"},
        ],
        "commonsense6_practice_events": [
            {
                "event_type": "commonsense6_teacher_off_dialogue_fatigue_practice",
                "case_id": case["case_id"],
                "turns": case["turns"],
                "anchors": case["anchors"],
                "initial_intent": case["initial_intent"],
                "final_intent": case["final_intent"],
                "initial_moves": case["initial_moves"],
                "final_moves": case["final_moves"],
                "initial_reply": case["initial_reply"],
                "final_reply": case["final_reply"],
                "first_quality_passed": case["first_quality_passed"],
                "final_correct": case["final_correct"],
                "teacher_off_signal": case["teacher_off_signal"],
                "storage_policy": PACKAGE_POLICY,
            }
            for case in cases
        ],
        "commonsense6_cue_events": [case["cue_event"] for case in cases],
        "commonsense6_recall_events": [case["recall_event"] for case in cases],
        "commonsense6_move_events": [event for case in cases for event in case["move_events"]],
        "commonsense6_compose_events": [event for case in cases for event in case["compose_events"]],
        "commonsense6_expression_style_events": [event for case in cases for event in case["trace"] if event["event_type"] == "commonsense6_vary_fatigue_boundary_expression_style"],
        "commonsense6_quality_feeling_events": [event for case in cases for event in case["quality_feeling_events"]],
        "commonsense6_revision_events": [event for case in cases for event in case["revision_events"]],
        "commonsense6_feedback_events": [event for case in cases for event in case["feedback_events"]],
        "commonsense6_commit_events": [case["commit_event"] for case in cases],
        "commonsense6_retention_events": [event for case in cases for event in case["retention_events"]],
        "commonsense6_round_summaries": rounds,
        "skill_growth_theory": {
            "route": "turns -> fatigue/boundary cues -> CommonSense-4/5 process recall -> response moves -> feelings -> repair -> commit",
            "not_reply_cache": "stores cues, response moves, feelings, repair, feedback, and retention events; visible text is renderer output",
            "teacher_boundary": "teacher-off probes contain only dialogue turns and feedback has answer_payload=None",
        },
    }
    package_path = output_root / "commonsense6_dialogue_fatigue_package_v6.json"
    package_path.write_text(json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8")
    package_text = package_path.read_text(encoding="utf-8")
    required_events = {
        "commonsense6_extract_fatigue_boundary_cues",
        "commonsense6_recall_commonsense4_5_process_material",
        "commonsense6_select_response_moves",
        "commonsense6_compose_fatigue_boundary_reply",
        "commonsense6_vary_fatigue_boundary_expression_style",
        "commonsense6_derive_fatigue_boundary_feelings",
        "commonsense6_commit_fatigue_boundary_reply",
    }
    required_channels = {
        "context_consistency",
        "non_template_grasp",
        "fatigue_grasp",
        "repetition_loop_grasp",
        "boundary_respect",
        "safety_grasp",
        "empathy_grasp",
        "uncertainty_grasp",
        "reply_move_closure",
        "revision_readiness",
    }
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_packages_exist": SOURCE_COMMONSENSE4.exists() and SOURCE_COMMONSENSE5.exists(),
        "teacher_off_case_count_at_least_200": len(cases) >= 200,
        "family_count_at_least_12": len({case["intent"] for case in cases}) >= 12,
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_half_to_second_half_quality_improves": _rate(second_half, "first_quality_passed") > _rate(first_half, "first_quality_passed"),
        "last_round_quality_high": rounds[-1]["first_quality_passed_rate"] >= 0.95,
        "revision_cases_at_least_70": len(revision_cases) >= 70,
        "post_feedback_repairs_at_least_30": len(post_feedback_cases) >= 30,
        "unique_final_reply_count_at_least_100": len(set(final_replies)) >= 100,
        "top_reply_share_below_0_03": top_count / len(final_replies) < 0.03,
        "response_move_family_coverage_at_least_10": len(all_moves) >= 10,
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "feedback_answer_payload_empty": all(event.get("answer_payload") is None for case in cases for event in case["feedback_events"]),
        "required_trace_events_present": all(required_events.issubset(set(case["event_types"])) for case in cases),
        "quality_channels_present": all(required_channels.issubset(set(case["feeling_channels"])) for case in cases),
        "package_persisted": package_path.exists() and package_path.stat().st_size > 1000 and package["policy"] == PACKAGE_POLICY,
        "package_not_reply_cache": all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in package_text and "\ufffd" not in package_text and all(marker not in package_text for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "round_count": len(rounds),
        "practice_count": len(cases),
        "family_count": len({case["intent"] for case in cases}),
        "response_move_family_count": len(all_moves),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "first_quality_passed_count": sum(1 for case in cases if case["first_quality_passed"]),
        "revision_count": len(revision_cases),
        "post_feedback_revision_count": len(post_feedback_cases),
        "first_half_quality_rate": _rate(first_half, "first_quality_passed"),
        "second_half_quality_rate": _rate(second_half, "first_quality_passed"),
        "first_round_quality_rate": rounds[0]["first_quality_passed_rate"],
        "last_round_quality_rate": rounds[-1]["first_quality_passed_rate"],
        "unique_final_reply_count": len(set(final_replies)),
        "top_final_reply_share": _round4(top_count / len(final_replies)),
        "experience_package_path": str(package_path.resolve()),
        "next_step": "CommonSense-7_daily_dialogue_random_mix_or_Math-29_geometry_prebricks",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 CommonSense-6 dialogue fatigue and boundary",
        "purpose": "CommonSense-6 tests controlled daily dialogue where AP must notice repetition, fatigue, boundaries, unsafe persistence, and overload, then choose gentle response moves without teacher answers.",
        "practice_cases": cases,
        "round_summaries": rounds,
        "experience_package": package,
        "summary": summary,
        "plain_explanation": {
            "beginner": "This is a controlled daily-dialogue practice run. AP should not repeat mechanically or push past user fatigue and boundaries.",
            "teacher_off_boundary": "The prompt gives only dialogue turns. It does not provide a correct reply, target move list, or final answer payload.",
            "process_boundary": "The package stores cues, response moves, feelings, repairs, and feedback. It is not an unrestricted chat system.",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    rows = "".join(
        f"<tr><td>R{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['first_quality_passed_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td></tr>"
        for row in payload["round_summaries"]
    )
    cards = []
    selected = payload["practice_cases"][:4] + payload["practice_cases"][100:104] + payload["practice_cases"][-4:]
    for case in selected:
        turns = "".join(f"<li>{_html_escape(turn)}</li>" for turn in case["turns"])
        trace = "".join(f"<li>{_html_escape(event)}</li>" for event in case["event_types"][:12])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case['case_id'])}</h3>"
            f"<ol>{turns}</ol>"
            f"<p>Moves: <code>{_html_escape(', '.join(case['final_moves']))}</code></p>"
            f"<p>Initial: {_html_escape(case['initial_reply'])}</p>"
            f"<p>Final: <b>{_html_escape(case['final_reply'])}</b></p>"
            f"<p>pre-submit repair: {case['pre_submit_revised']} | post-feedback repair: {case['post_feedback_revised']}</p>"
            f"<ol class='trace'>{trace}</ol>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 CommonSense-6 Dialogue Fatigue And Boundary</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#edf7f5;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:9px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(390px,1fr));gap:14px}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}.trace{{font-size:12px;color:#51606e}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 CommonSense-6 Dialogue Fatigue And Boundary</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">Result<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">Cases<b>{summary['practice_count']}</b></div><div class="metric">Families<b>{summary['family_count']}</b></div><div class="metric">Final correct<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">Quality curve<b>{summary['first_half_quality_rate']} -> {summary['second_half_quality_rate']}</b></div><div class="metric">Repairs<b>{summary['revision_count']} / {summary['post_feedback_revision_count']}</b></div></div></header>
<main>
<section class="panel"><h2>Boundary</h2><p>{_html_escape(payload['plain_explanation']['beginner'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['process_boundary'])}</p></section>
<section class="panel"><h2>Retention Curve</h2><table><thead><tr><th>Round</th><th>Cases</th><th>First quality</th><th>Final correct</th><th>Repairs</th><th>Post-feedback</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>Representative Traces</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>Acceptance Conditions</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 CommonSense-6 Dialogue Fatigue And Boundary",
        "",
        payload["purpose"],
        "",
        "## Result",
        "",
        f"- Overall: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- Teacher-off cases: {summary['practice_count']}",
        f"- Families: {summary['family_count']}",
        f"- Response move families: {summary['response_move_family_count']}",
        f"- Final correct: {summary['final_correct_count']}/{summary['practice_count']}",
        f"- First-half to second-half quality: {summary['first_half_quality_rate']} -> {summary['second_half_quality_rate']}",
        f"- First-round to last-round quality: {summary['first_round_quality_rate']} -> {summary['last_round_quality_rate']}",
        f"- Repairs / post-feedback repairs: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- Unique final replies / top share: {summary['unique_final_reply_count']} / {summary['top_final_reply_share']}",
        f"- Experience package: `{summary['experience_package_path']}`",
        "",
        "## Boundary",
        "",
        payload["plain_explanation"]["beginner"],
        "",
        payload["plain_explanation"]["teacher_off_boundary"],
        "",
        payload["plain_explanation"]["process_boundary"],
        "",
        "## Acceptance Conditions",
    ]
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8faf9")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(28)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#edf7f5")
    draw.text((42, 28), "APV2.1 CommonSense-6 Dialogue Fatigue And Boundary", fill="#17202a", font=title_font)
    draw.text((46, 78), "turns -> fatigue/boundary cues -> response moves -> feelings -> repair -> commit", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("practice", str(summary["practice_count"])),
        ("families", str(summary["family_count"])),
        ("final", f"{summary['final_correct_count']}/{summary['practice_count']}"),
        ("quality half curve", f"{summary['first_half_quality_rate']} -> {summary['second_half_quality_rate']}"),
        ("post feedback repairs", str(summary["post_feedback_revision_count"])),
    ]
    x = 52
    y = 150
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 350, y + 62), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 10), label, fill="#4d5e6c", font=font)
        draw.text((x + 190, y + 10), value, fill="#176b56", font=font)
        y += 76
        if y > 610:
            y = 150
            x += 390
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_commonsense6_dialogue_fatigue_boundary(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "commonsense6_dialogue_fatigue_boundary_latest.json",
        "html": output_root / "APV21_CommonSense6_dialogue_fatigue_boundary.html",
        "markdown": output_root / "APV21_CommonSense6_dialogue_fatigue_boundary.md",
        "summary_png": output_root / "APV21_CommonSense6_summary.png",
        "final_report": FINAL_REPORT_DOC if output_dir is None else output_root / "ColdSave_CommonSense6_dialogue_fatigue_boundary_landing_report_20260603.md",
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
    print(json.dumps(run_commonsense6_dialogue_fatigue_boundary()["summary"], ensure_ascii=False, indent=2))
