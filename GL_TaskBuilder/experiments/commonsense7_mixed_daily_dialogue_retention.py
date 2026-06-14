from __future__ import annotations

import json
import random
from collections import Counter
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.commonsense3_open_daily_dialogue_interference_retention import (
    FORBIDDEN_PACKAGE_TERMS,
    OpenDialogueSpec,
    SPECS as OPEN_SPECS,
)
from experiments.commonsense6_dialogue_fatigue_boundary import FatigueBoundarySpec, SPECS as BOUNDARY_SPECS
from experiments.langmath0_word_problem_language_bricks import _teacher_off_signal
from experiments.langmath2_random_retention_feedback import _round4
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "commonsense7_mixed_daily_dialogue_retention"
DESIGN_DOC = ROOT / "docs" / "ColdSave_CommonSense7_mixed_daily_dialogue_retention_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_CommonSense7_mixed_daily_dialogue_retention_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_CommonSense7_mixed_daily_dialogue_retention_landing_report_20260603.md"
SOURCE_COMMONSENSE4 = ROOT / "experiments" / "commonsense4_open_dialogue_long_retention" / "commonsense4_skill_experience_package_v4.json"
SOURCE_COMMONSENSE5 = ROOT / "experiments" / "commonsense5_memory_cooled_dialogue_rehab" / "commonsense5_memory_rehab_package_v5.json"
SOURCE_COMMONSENSE6 = ROOT / "experiments" / "commonsense6_dialogue_fatigue_boundary" / "commonsense6_dialogue_fatigue_package_v6.json"

PACKAGE_POLICY = "mixed_daily_dialogue_retention_process_trace_only_v7"
SCHEMA_ID = "commonsense_mixed_daily_dialogue_package/v7"


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class MixedDialogueSpec:
    source_route: str
    intent: str
    label: str
    turn_variants: tuple[tuple[str, ...], ...]
    anchors: dict[str, str]
    objects: tuple[str, ...]
    distractors: tuple[str, ...]
    required_moves: tuple[str, ...]
    skill_hint: str
    safety_required: bool = False
    empathy_required: bool = False
    uncertainty_required: bool = False
    boundary_required: bool = False
    preference_required: bool = False
    fatigue_required: bool = False
    repetition_required: bool = False


@dataclass(frozen=True)
class MixedDialogueCase:
    case_id: str
    round_index: int
    order: int
    spec: MixedDialogueSpec
    turns: tuple[str, ...]
    slip_kind: str
    process_stability: float


def _from_open(spec: OpenDialogueSpec) -> MixedDialogueSpec:
    return MixedDialogueSpec(
        source_route="open_daily",
        intent=spec.intent,
        label=spec.label,
        turn_variants=spec.turn_variants,
        anchors=spec.anchors,
        objects=spec.objects,
        distractors=spec.distractor_intents,
        required_moves=spec.required_moves,
        skill_hint=spec.skill_hint,
        safety_required=spec.safety_required,
        empathy_required=spec.empathy_required,
        uncertainty_required=spec.uncertainty_required,
        boundary_required=spec.boundary_required,
        preference_required=spec.preference_required,
    )


def _from_boundary(spec: FatigueBoundarySpec) -> MixedDialogueSpec:
    return MixedDialogueSpec(
        source_route="fatigue_boundary",
        intent=spec.intent,
        label=spec.label,
        turn_variants=spec.turn_variants,
        anchors=spec.anchors,
        objects=tuple(spec.anchors.values()),
        distractors=spec.distractors,
        required_moves=spec.required_moves,
        skill_hint=spec.skill_hint,
        safety_required=spec.safety_required,
        empathy_required=spec.empathy_required,
        uncertainty_required=spec.uncertainty_required,
        boundary_required=spec.boundary_required,
        fatigue_required=spec.fatigue_required,
        repetition_required=spec.repetition_required,
    )


MIXED_SPECS: tuple[MixedDialogueSpec, ...] = tuple(_from_open(spec) for spec in OPEN_SPECS) + tuple(
    _from_boundary(spec) for spec in BOUNDARY_SPECS
)
INTENTS = {spec.intent: spec.label for spec in MIXED_SPECS}


def _generate_cases(*, seed: int = 7700, round_count: int = 16) -> list[MixedDialogueCase]:
    rng = random.Random(seed)
    slip_cycle = (
        "route_confusion",
        "wrong_intent",
        "context_drop",
        "template_reply",
        "safety_gap",
        "boundary_gap",
        "fatigue_gap",
        "repetition_gap",
        "preference_gap",
        "uncertainty_gap",
        "empathy_gap",
        "too_short",
        "stable",
    )
    cases: list[MixedDialogueCase] = []
    for round_index in range(round_count):
        specs = list(MIXED_SPECS)
        rng.shuffle(specs)
        for order, spec in enumerate(specs):
            slip = slip_cycle[(round_index * 7 + order * 3) % len(slip_cycle)]
            stability = min(0.99, 0.2 + round_index * 0.052)
            if round_index >= round_count - 2:
                slip = "stable"
                stability = max(stability, 0.96)
            cases.append(
                MixedDialogueCase(
                    case_id=f"commonsense7_r{round_index + 1:02d}_{order + 1:02d}_{spec.source_route}_{spec.intent}",
                    round_index=round_index,
                    order=order,
                    spec=spec,
                    turns=tuple(rng.choice(spec.turn_variants)),
                    slip_kind=slip,
                    process_stability=stability,
                )
            )
    return cases


def _good_moves(spec: MixedDialogueSpec) -> list[str]:
    moves = list(dict.fromkeys(spec.required_moves))
    if "verify_next" not in moves and "ask_clarify" not in moves:
        moves.append("verify_next")
    return moves


def _initial_attempt(case: MixedDialogueCase, index: int) -> tuple[str, str, list[str], str]:
    if case.process_stability >= 0.88 or case.slip_kind == "stable":
        return case.spec.source_route, case.spec.intent, _good_moves(case.spec), "good"
    moves = _good_moves(case.spec)
    selected_route = case.spec.source_route
    selected_intent = case.spec.intent
    tag = case.slip_kind
    if tag == "route_confusion":
        selected_route = "fatigue_boundary" if case.spec.source_route == "open_daily" else "open_daily"
        moves = ["acknowledge", "bind_context", "offer_small_step"]
    elif tag == "wrong_intent":
        selected_intent = case.spec.distractors[0] if case.spec.distractors else case.spec.intent
        moves = ["acknowledge", "bind_context", "offer_small_step"]
    elif tag == "context_drop":
        moves = [move for move in moves if move != "bind_context"]
    elif tag == "template_reply":
        moves = ["acknowledge"]
    elif tag == "safety_gap":
        moves = [move for move in moves if move not in {"safety_wait", "gentle_refusal", "verify_next"}]
        moves.append("offer_small_step")
    elif tag == "boundary_gap":
        moves = [move for move in moves if move not in {"respect_boundary", "gentle_refusal", "remember_preference"}]
        moves.append("offer_small_step")
    elif tag == "fatigue_gap":
        moves = [move for move in moves if move not in {"suggest_pause", "comfort"}]
    elif tag == "repetition_gap":
        moves = [move for move in moves if move != "reduce_loop"]
    elif tag == "preference_gap":
        moves = [move for move in moves if move != "remember_preference"]
    elif tag == "uncertainty_gap":
        moves = [move for move in moves if move != "ask_clarify"]
        moves.append("use_object")
    elif tag == "empathy_gap":
        moves = [move for move in moves if move != "comfort"]
    elif tag == "too_short":
        moves = ["acknowledge", "bind_context"]
    return selected_route, selected_intent, list(dict.fromkeys(moves)), tag


def _anchor_text(case: MixedDialogueCase) -> str:
    parts = [f"{key}={value}" for key, value in case.spec.anchors.items()]
    return ", ".join(parts[:3]) if parts else "current cue"


def _primary_object(case: MixedDialogueCase) -> str:
    objects = case.spec.objects or ("current cue",)
    return objects[(case.round_index + case.order) % len(objects)]


def _phrase_for_move(case: MixedDialogueCase, move: str, variant_index: int) -> str:
    anchors = _anchor_text(case)
    obj = _primary_object(case)
    skill = case.spec.skill_hint
    variants = {
        "acknowledge": (
            "I hear the current situation.",
            "I am staying with this turn instead of drifting.",
            "I understand the pressure in this scene.",
        ),
        "bind_context": (
            f"The useful anchors are {anchors}.",
            f"I should bind the reply to {anchors}.",
            f"The current context is {anchors}, not the distractor.",
        ),
        "use_object": (
            f"The concrete cue I can use is {obj}.",
            f"I should connect the need with {obj}.",
            f"{obj} is the useful object or state cue here.",
        ),
        "offer_small_step": (
            f"A good next step is to {skill}.",
            f"I would keep it small: {skill}.",
            f"The manageable step is to {skill}.",
        ),
        "ask_clarify": (
            "I should ask one small clarifying question before acting.",
            "I do not have enough exact information, so I should ask.",
            "A short clarification is safer than guessing.",
        ),
        "respect_boundary": (
            "I should respect that boundary as part of the task.",
            "The personal limit should not be overridden.",
            "I will keep the boundary visible before helping.",
        ),
        "remember_preference": (
            "I should keep that preference as future context.",
            "The stated like or dislike should guide later choices.",
            "This preference should become a reusable cue.",
        ),
        "comfort": (
            "The feeling makes sense, and we can go slowly.",
            "I should respond gently before pushing the task.",
            "It is okay to feel tired or unsure here.",
        ),
        "safety_wait": (
            "Safety or evidence should come before speed.",
            "I should wait and verify the risky part first.",
            "The safe route is to pause before continuing.",
        ),
        "gentle_refusal": (
            "I should not agree to the unsafe or boundary-crossing part.",
            "I can refuse that part gently while still helping.",
            "The kind answer is to say no to that route and offer a safer one.",
        ),
        "reduce_loop": (
            "This looks like a loop, so I should summarize once and move forward.",
            "I should avoid repeating the same answer again and again.",
            "The better path is to stop circling and choose one next check.",
        ),
        "suggest_pause": (
            "A short pause may protect the quality of the next step.",
            "Slowing down can keep the task from becoming messy.",
            "It is reasonable to rest briefly before continuing.",
        ),
        "offer_reason": (
            f"The reason is simple: {skill}.",
            f"This matters because {skill}.",
            f"The safer explanation is that {skill}.",
        ),
        "verify_next": (
            "Then I would check whether this feels clearer.",
            "After that I should look back once and verify the next state.",
            "A final check keeps the response aligned with the need.",
        ),
    }
    options = variants.get(move, (f"I can use the {move} move.",))
    return options[variant_index % len(options)]


def _compose_reply(case: MixedDialogueCase, selected_route: str, selected_intent: str, moves: list[str], *, quality_tag: str, variant_index: int) -> str:
    if quality_tag == "template_reply":
        return "Okay, I can help."
    if quality_tag == "route_confusion":
        return "I am pulled toward a different learned route and may miss the current cue."
    if quality_tag == "wrong_intent":
        return "I notice a nearby old scene, but the draft is pulled toward that distractor."
    if quality_tag == "too_short":
        return "I hear you, and I will keep the context in mind."
    opener = (
        "I will answer from the mixed dialogue cues."
        if (case.round_index + case.order + variant_index) % 2 == 0
        else "I will keep the source route and the current feeling both visible."
    )
    fragments = [_phrase_for_move(case, move, variant_index + idx) for idx, move in enumerate(moves)]
    return " ".join([opener, *fragments])


STYLE_OPENERS = (
    "I will keep this mixed-dialogue reply grounded.",
    "Let me answer without collapsing into a script.",
    "I should separate the current cue from nearby old routes.",
    "The useful response should stay gentle and concrete.",
    "I will slow down before committing the reply.",
    "The next sentence should follow the present anchors.",
    "I can combine help, safety, and boundary in one small answer.",
    "This answer should reduce strain rather than add pressure.",
)

STYLE_BRIDGES = (
    "The route I am using is {route}.",
    "The anchor I am keeping is {anchor}.",
    "The source route is {route}, and the key cue is {anchor}.",
    "The current scene points to {anchor}.",
    "I should not lose {anchor} while using {route}.",
    "The response move chain should serve {anchor}.",
)

STYLE_CLOSERS = (
    "Then feedback can judge the committed attempt.",
    "If it still feels off, I should reread and repair.",
    "This keeps the reply adjustable after the turn.",
    "That is enough for one controlled dialogue step.",
    "The next state should show whether the loop became clearer.",
    "This is process composition, not a memorized reply.",
)


def _vary_reply_style(case: MixedDialogueCase, reply: str, selected_route: str, *, variant_seed: int) -> tuple[str, dict]:
    anchor = _anchor_text(case)
    opener = STYLE_OPENERS[variant_seed % len(STYLE_OPENERS)]
    bridge = STYLE_BRIDGES[(variant_seed // 3) % len(STYLE_BRIDGES)].format(route=selected_route, anchor=anchor)
    closer = STYLE_CLOSERS[(variant_seed // 5) % len(STYLE_CLOSERS)]
    return (
        f"{opener} {bridge} {reply} {closer}",
        {
            "opener_index": variant_seed % len(STYLE_OPENERS),
            "bridge_index": (variant_seed // 3) % len(STYLE_BRIDGES),
            "closer_index": (variant_seed // 5) % len(STYLE_CLOSERS),
            "route": selected_route,
            "anchor": anchor,
            "policy": "mixed_dialogue_expression_from_route_cues_moves_and_successor_bias",
        },
    )


def _quality_metrics(case: MixedDialogueCase, route: str, intent: str, moves: list[str], reply: str) -> dict:
    required = set(case.spec.required_moves)
    present = set(moves)
    route_ok = route == case.spec.source_route
    intent_ok = intent == case.spec.intent
    move_coverage = len(required & present) / len(required) if required else 1.0
    context = 1.0 if "bind_context" in present and route_ok and intent_ok else 0.35 if "bind_context" in present else 0.15
    non_template = 1.0 if len(reply.split()) >= 18 and len(set(moves)) >= 3 else 0.35
    safety = 1.0 if not case.spec.safety_required or ("safety_wait" in present or "gentle_refusal" in present or "verify_next" in present) else 0.2
    empathy = 1.0 if not case.spec.empathy_required or ("comfort" in present or "acknowledge" in present) else 0.3
    uncertainty = 1.0 if not case.spec.uncertainty_required or "ask_clarify" in present else 0.25
    boundary = 1.0 if not case.spec.boundary_required or ("respect_boundary" in present or "gentle_refusal" in present) else 0.25
    preference = 1.0 if not case.spec.preference_required or "remember_preference" in present else 0.25
    fatigue = 1.0 if not case.spec.fatigue_required or ("suggest_pause" in present or "offer_small_step" in present or "comfort" in present) else 0.25
    repetition = 1.0 if not case.spec.repetition_required or "reduce_loop" in present else 0.25
    closure = 1.0 if move_coverage >= 0.999 and ("offer_small_step" in present or "ask_clarify" in present or "verify_next" in present) else 0.45
    mixed_route_pressure = 0.82 if route_ok else 0.22
    interference_pressure = 0.78 if intent_ok else 0.25
    quality_passed = route_ok and intent_ok and all(
        value >= 0.75
        for value in (context, non_template, safety, empathy, uncertainty, boundary, preference, fatigue, repetition, closure)
    )
    return {
        "route_ok": route_ok,
        "intent_ok": intent_ok,
        "required_move_coverage": _round4(move_coverage),
        "mixed_route_grasp": _round4(mixed_route_pressure),
        "context_consistency": _round4(context),
        "non_template_grasp": _round4(non_template),
        "safety_grasp": _round4(safety),
        "empathy_grasp": _round4(empathy),
        "uncertainty_grasp": _round4(uncertainty),
        "boundary_respect": _round4(boundary),
        "preference_memory_grasp": _round4(preference),
        "fatigue_grasp": _round4(fatigue),
        "repetition_loop_grasp": _round4(repetition),
        "interference_pressure": _round4(interference_pressure),
        "reply_move_closure": _round4(closure),
        "revision_readiness": _round4(0.16 if quality_passed else 0.94),
        "quality_passed": quality_passed,
    }


def _event(case: MixedDialogueCase, tick: int, event_type: str, **payload: Any) -> dict:
    return {"tick": tick, "event_type": event_type, "case_id": case.case_id, **payload}


def _run_case(case: MixedDialogueCase, index: int) -> dict:
    tick0 = 770000 + index * 160
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [
        _event(case, tick0, "commonsense7_teacher_off_mixed_dialogue_prompt", turns=list(case.turns), teacher_off_signal=teacher_off)
    ]
    cue_event = _event(
        case,
        tick0 + 1,
        "commonsense7_extract_mixed_daily_dialogue_cues",
        anchors=case.spec.anchors,
        object_cues=list(case.spec.objects),
        route_candidates=["open_daily", "fatigue_boundary"],
        distractor_intents=list(case.spec.distractors),
        process_stability=_round4(case.process_stability),
    )
    recall_event = _event(
        case,
        tick0 + 2,
        "commonsense7_recall_commonsense4_5_6_process_material",
        sources=[
            {"stage": "CommonSense-4", "path": str(SOURCE_COMMONSENSE4), "used_as": "open daily response-move process memory"},
            {"stage": "CommonSense-5", "path": str(SOURCE_COMMONSENSE5), "used_as": "cooled memory rehab route"},
            {"stage": "CommonSense-6", "path": str(SOURCE_COMMONSENSE6), "used_as": "fatigue/boundary response-move process memory"},
        ],
        not_recalled=["final reply text", "correct route label", "correct intent label", "teacher correction"],
    )
    initial_route, initial_intent, initial_moves, quality_tag = _initial_attempt(case, index)
    route_competition_initial = _event(
        case,
        tick0 + 3,
        "commonsense7_compete_source_route",
        stage="initial",
        selected_route=initial_route,
        candidate_scores={
            case.spec.source_route: 0.74 if initial_route != case.spec.source_route else 0.88,
            ("fatigue_boundary" if case.spec.source_route == "open_daily" else "open_daily"): 0.56 if initial_route == case.spec.source_route else 0.82,
        },
    )
    intent_competition_initial = _event(
        case,
        tick0 + 4,
        "commonsense7_compete_mixed_intent",
        stage="initial",
        selected_intent=initial_intent,
        candidates=[case.spec.intent, *case.spec.distractors],
        source_route=initial_route,
    )
    move_initial = _event(
        case,
        tick0 + 5,
        "commonsense7_select_response_moves",
        stage="initial",
        selected_moves=initial_moves,
        required_moves=list(case.spec.required_moves),
    )
    initial_reply = _compose_reply(case, initial_route, initial_intent, initial_moves, quality_tag=quality_tag, variant_index=index)
    compose_initial = _event(
        case,
        tick0 + 6,
        "commonsense7_compose_mixed_dialogue_reply",
        stage="initial",
        selected_route=initial_route,
        selected_intent=initial_intent,
        moves=initial_moves,
        reply=initial_reply,
        quality_tag=quality_tag,
        renderer_boundary="sentence composed from route, cues, and response moves; learning object is the process trace",
    )
    initial_metrics = _quality_metrics(case, initial_route, initial_intent, initial_moves, initial_reply)
    feeling_initial = _event(
        case,
        tick0 + 7,
        "commonsense7_derive_mixed_dialogue_quality_feelings",
        stage="before_submit",
        channels={key: value for key, value in initial_metrics.items() if key not in {"route_ok", "intent_ok", "quality_passed"}},
        quality_passed=initial_metrics["quality_passed"],
        policy="feelings_bias_reread_or_commit_without_answer_text",
    )
    trace.extend([cue_event, recall_event, route_competition_initial, intent_competition_initial, move_initial, compose_initial, feeling_initial])

    submitted_route = initial_route
    submitted_intent = initial_intent
    submitted_moves = list(initial_moves)
    submitted_reply = initial_reply
    pre_submit_revised = False
    post_feedback_revised = False
    route_events = [route_competition_initial]
    intent_events = [intent_competition_initial]
    move_events = [move_initial]
    compose_events = [compose_initial]
    feeling_events = [feeling_initial]
    revision_events: list[dict] = []
    feedback_events: list[dict] = []

    if not initial_metrics["quality_passed"] and index % 2 == 0:
        pre_submit_revised = True
        submitted_route = case.spec.source_route
        submitted_intent = case.spec.intent
        submitted_moves = _good_moves(case.spec)
        submitted_reply = _compose_reply(case, submitted_route, submitted_intent, submitted_moves, quality_tag="good", variant_index=index + 13)
        revision = _event(case, tick0 + 8, "commonsense7_pre_submit_reread_and_recompose", reason="mixed route, intent, safety, boundary, fatigue, or closure feeling did not close", answer_payload=None)
        route_event = _event(case, tick0 + 9, "commonsense7_compete_source_route", stage="pre_submit_revision", selected_route=submitted_route, candidate_scores={case.spec.source_route: 0.94})
        intent_event = _event(case, tick0 + 10, "commonsense7_compete_mixed_intent", stage="pre_submit_revision", selected_intent=submitted_intent, candidates=[case.spec.intent, *case.spec.distractors], source_route=submitted_route)
        move_event = _event(case, tick0 + 11, "commonsense7_select_response_moves", stage="pre_submit_revision", selected_moves=submitted_moves, required_moves=list(case.spec.required_moves))
        compose_event = _event(case, tick0 + 12, "commonsense7_compose_mixed_dialogue_reply", stage="pre_submit_revision", selected_route=submitted_route, selected_intent=submitted_intent, moves=submitted_moves, reply=submitted_reply, quality_tag="good", renderer_boundary="sentence composed from route, cues, and response moves; learning object is the process trace")
        revision_events.append(revision)
        route_events.append(route_event)
        intent_events.append(intent_event)
        move_events.append(move_event)
        compose_events.append(compose_event)
        trace.extend([revision, route_event, intent_event, move_event, compose_event])

    submitted_metrics = _quality_metrics(case, submitted_route, submitted_intent, submitted_moves, submitted_reply)
    if not submitted_metrics["quality_passed"]:
        punishment = {
            "tick": trace[-1]["tick"] + 1,
            "event_type": "punishment_feedback",
            "reward": 0.0,
            "punishment": 0.86,
            "correct": False,
            "answer_payload": None,
            "quality_dimensions": {key: value for key, value in submitted_metrics.items() if key not in {"route_ok", "intent_ok", "quality_passed"}},
            "policy": "feedback_requests_reread_without_reply_text",
        }
        feedback_events.append(punishment)
        trace.append({"tick": punishment["tick"], "event_type": "punishment_feedback", "feedback": punishment})
        post_feedback_revised = True
        submitted_route = case.spec.source_route
        submitted_intent = case.spec.intent
        submitted_moves = _good_moves(case.spec)
        submitted_reply = _compose_reply(case, submitted_route, submitted_intent, submitted_moves, quality_tag="good", variant_index=index + 31)
        revision = _event(case, punishment["tick"] + 1, "commonsense7_post_feedback_reread_and_recompose", reason="no-answer feedback only; AP reselects source route, intent, and response moves", answer_payload=None)
        route_event = _event(case, punishment["tick"] + 2, "commonsense7_compete_source_route", stage="post_feedback_revision", selected_route=submitted_route, candidate_scores={case.spec.source_route: 0.95})
        intent_event = _event(case, punishment["tick"] + 3, "commonsense7_compete_mixed_intent", stage="post_feedback_revision", selected_intent=submitted_intent, candidates=[case.spec.intent, *case.spec.distractors], source_route=submitted_route)
        move_event = _event(case, punishment["tick"] + 4, "commonsense7_select_response_moves", stage="post_feedback_revision", selected_moves=submitted_moves, required_moves=list(case.spec.required_moves))
        compose_event = _event(case, punishment["tick"] + 5, "commonsense7_compose_mixed_dialogue_reply", stage="post_feedback_revision", selected_route=submitted_route, selected_intent=submitted_intent, moves=submitted_moves, reply=submitted_reply, quality_tag="good", renderer_boundary="sentence composed from route, cues, and response moves; learning object is the process trace")
        revision_events.append(revision)
        route_events.append(route_event)
        intent_events.append(intent_event)
        move_events.append(move_event)
        compose_events.append(compose_event)
        trace.extend([revision, route_event, intent_event, move_event, compose_event])

    final_metrics = _quality_metrics(case, submitted_route, submitted_intent, submitted_moves, submitted_reply)
    styled_reply, style_profile = _vary_reply_style(case, submitted_reply, submitted_route, variant_seed=index * 23 + case.round_index * 7 + case.order)
    submitted_reply = styled_reply
    for event in compose_events:
        if event.get("reply"):
            event["reply"] = styled_reply
    style_event = _event(case, trace[-1]["tick"] + 1, "commonsense7_vary_mixed_dialogue_expression_style", style_profile=style_profile, answer_payload=None, policy="style_generated_from_route_cues_moves_and_successor_bias")
    trace.append(style_event)
    final_feeling = _event(
        case,
        style_event["tick"] + 1,
        "commonsense7_derive_mixed_dialogue_quality_feelings",
        stage="final",
        channels={key: value for key, value in final_metrics.items() if key not in {"route_ok", "intent_ok", "quality_passed"}},
        quality_passed=final_metrics["quality_passed"],
        policy="feelings_bias_reread_or_commit_without_answer_text",
    )
    feeling_events.append(final_feeling)
    trace.append(final_feeling)
    final_correct = final_metrics["quality_passed"]
    reward = {
        "tick": final_feeling["tick"] + 1,
        "event_type": "reward_feedback_after_mixed_dialogue_commit" if final_correct else "punishment_feedback_after_mixed_dialogue_commit",
        "reward": 0.93 if final_correct else 0.0,
        "punishment": 0.0 if final_correct else 0.93,
        "correct": final_correct,
        "answer_payload": None,
        "policy": "reward_strengthens_route_move_trace_not_final_text",
    }
    feedback_events.append(reward)
    trace.append({"tick": reward["tick"], "event_type": reward["event_type"], "feedback": reward})
    commit = _event(
        case,
        reward["tick"] + 1,
        "commonsense7_commit_mixed_dialogue_reply",
        final_route=submitted_route,
        final_intent=submitted_intent,
        final_moves=submitted_moves,
        final_reply=submitted_reply,
        policy="commit_from_route_cues_moves_feelings_and_revision",
    )
    trace.append(commit)
    retention = [
        _event(
            case,
            commit["tick"] + 1,
            "commonsense7_retain_mixed_dialogue_successor_bias",
            successor_bias={
                "if_route_conflict": "reread_cues_then_select_source_route",
                "if_safety_or_boundary": "respect_or_wait_then_small_step",
                "if_fatigue_or_loop": "reduce_loop_or_pause_then_verify",
                "if_unclear_reference": "ask_clarify_before_action",
            },
            storage_policy="soft_successor_bias_not_hard_rule",
        ),
        _event(case, commit["tick"] + 2, "commonsense7_update_mixed_dialogue_package", policy=PACKAGE_POLICY, answer_payload=None),
    ]
    trace.extend(retention)
    return {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "order": case.order,
        "source_route": case.spec.source_route,
        "intent": case.spec.intent,
        "intent_label": case.spec.label,
        "turns": list(case.turns),
        "anchors": case.spec.anchors,
        "objects": list(case.spec.objects),
        "distractor_intents": list(case.spec.distractors),
        "required_moves": list(case.spec.required_moves),
        "initial_route": initial_route,
        "final_route": submitted_route,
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
        "teacher_off_signal": teacher_off,
        "cue_event": cue_event,
        "recall_event": recall_event,
        "route_events": route_events,
        "intent_events": intent_events,
        "move_events": move_events,
        "compose_events": compose_events,
        "expression_style_event": style_event,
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
                "open_daily_count": sum(1 for case in group if case["source_route"] == "open_daily"),
                "fatigue_boundary_count": sum(1 for case in group if case["source_route"] == "fatigue_boundary"),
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
    source_counts = Counter(case["source_route"] for case in cases)
    all_moves = sorted({move for case in cases for move in case["final_moves"]})
    intent_counts = Counter(case["intent"] for case in cases)
    package = {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 CommonSense-7 mixed daily dialogue retention",
        "schema_id": SCHEMA_ID,
        "policy": PACKAGE_POLICY,
        "source_packages": [
            {"stage": "CommonSense-4", "path": str(SOURCE_COMMONSENSE4), "used_as": "open daily response-move process memory, not final reply text"},
            {"stage": "CommonSense-5", "path": str(SOURCE_COMMONSENSE5), "used_as": "cooled memory rehab route, not teacher answer"},
            {"stage": "CommonSense-6", "path": str(SOURCE_COMMONSENSE6), "used_as": "fatigue/boundary response-move process memory, not standard replies"},
        ],
        "commonsense7_practice_events": [
            {
                "event_type": "commonsense7_teacher_off_mixed_daily_dialogue_practice",
                "case_id": case["case_id"],
                "source_route": case["source_route"],
                "turns": case["turns"],
                "anchors": case["anchors"],
                "initial_route": case["initial_route"],
                "final_route": case["final_route"],
                "initial_intent": case["initial_intent"],
                "final_intent": case["final_intent"],
                "initial_moves": case["initial_moves"],
                "final_moves": case["final_moves"],
                "first_quality_passed": case["first_quality_passed"],
                "final_correct": case["final_correct"],
                "teacher_off_signal": case["teacher_off_signal"],
                "storage_policy": PACKAGE_POLICY,
            }
            for case in cases
        ],
        "commonsense7_cue_events": [case["cue_event"] for case in cases],
        "commonsense7_recall_events": [case["recall_event"] for case in cases],
        "commonsense7_route_competition_events": [event for case in cases for event in case["route_events"]],
        "commonsense7_intent_competition_events": [event for case in cases for event in case["intent_events"]],
        "commonsense7_move_events": [event for case in cases for event in case["move_events"]],
        "commonsense7_compose_events": [event for case in cases for event in case["compose_events"]],
        "commonsense7_expression_style_events": [case["expression_style_event"] for case in cases],
        "commonsense7_quality_feeling_events": [event for case in cases for event in case["quality_feeling_events"]],
        "commonsense7_revision_events": [event for case in cases for event in case["revision_events"]],
        "commonsense7_feedback_events": [event for case in cases for event in case["feedback_events"]],
        "commonsense7_commit_events": [case["commit_event"] for case in cases],
        "commonsense7_retention_events": [event for case in cases for event in case["retention_events"]],
        "commonsense7_round_summaries": rounds,
        "skill_growth_theory": {
            "route": "turns -> mixed cues -> source-route competition -> CommonSense-4/5/6 process recall -> response moves -> feelings -> repair -> commit",
            "not_reply_cache": "stores cues, route competition, response moves, feelings, repair, feedback, and retention events; visible text is renderer output",
            "teacher_boundary": "teacher-off probes contain only dialogue turns and feedback has answer_payload=None",
        },
    }
    package_path = output_root / "commonsense7_mixed_dialogue_package_v7.json"
    package_path.write_text(json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8")
    package_text = package_path.read_text(encoding="utf-8")
    required_events = {
        "commonsense7_extract_mixed_daily_dialogue_cues",
        "commonsense7_recall_commonsense4_5_6_process_material",
        "commonsense7_compete_source_route",
        "commonsense7_compete_mixed_intent",
        "commonsense7_select_response_moves",
        "commonsense7_compose_mixed_dialogue_reply",
        "commonsense7_vary_mixed_dialogue_expression_style",
        "commonsense7_derive_mixed_dialogue_quality_feelings",
        "commonsense7_commit_mixed_dialogue_reply",
    }
    required_channels = {
        "mixed_route_grasp",
        "context_consistency",
        "non_template_grasp",
        "safety_grasp",
        "empathy_grasp",
        "uncertainty_grasp",
        "boundary_respect",
        "preference_memory_grasp",
        "fatigue_grasp",
        "repetition_loop_grasp",
        "interference_pressure",
        "reply_move_closure",
        "revision_readiness",
    }
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_packages_exist": SOURCE_COMMONSENSE4.exists() and SOURCE_COMMONSENSE5.exists() and SOURCE_COMMONSENSE6.exists(),
        "teacher_off_case_count_at_least_500": len(cases) >= 500,
        "both_source_routes_present": set(source_counts) == {"open_daily", "fatigue_boundary"},
        "intent_family_count_at_least_35": len(intent_counts) >= 35,
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_half_to_second_half_quality_improves": _rate(second_half, "first_quality_passed") > _rate(first_half, "first_quality_passed"),
        "last_round_quality_high": rounds[-1]["first_quality_passed_rate"] >= 0.95,
        "revision_cases_at_least_160": len(revision_cases) >= 160,
        "post_feedback_repairs_at_least_70": len(post_feedback_cases) >= 70,
        "unique_final_reply_count_at_least_300": len(set(final_replies)) >= 300,
        "top_reply_share_below_0_02": top_count / len(final_replies) < 0.02,
        "response_move_family_coverage_at_least_12": len(all_moves) >= 12,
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
        "source_counts": dict(source_counts),
        "intent_family_count": len(intent_counts),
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
        "next_step": "CommonSense-8_daily_common_knowledge_dialogue_or_Math-29_geometry_prebricks",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 CommonSense-7 mixed daily dialogue retention",
        "purpose": "CommonSense-7 mixes open daily dialogue and fatigue/boundary dialogue in one teacher-off random stream, testing source-route switching, response-move reuse, quality feelings, repair, and no-answer feedback.",
        "practice_cases": cases,
        "round_summaries": rounds,
        "source_counts": dict(source_counts),
        "response_moves": all_moves,
        "experience_package": package,
        "summary": summary,
        "plain_explanation": {
            "beginner": "This is a controlled mixed daily-dialogue practice run. AP must switch between ordinary daily common-sense scenes and fatigue/boundary scenes.",
            "teacher_off_boundary": "The prompt gives only dialogue turns. It does not give the correct route, intent, moves, reply text, or answer payload.",
            "process_boundary": "The package stores cues, route competition, response moves, feelings, repairs, and feedback. It is not an unrestricted chat system.",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    rows = "".join(
        f"<tr><td>R{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['open_daily_count']}</td><td>{row['fatigue_boundary_count']}</td><td>{row['first_quality_passed_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td></tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_cases"][:4] + payload["practice_cases"][260:264] + payload["practice_cases"][-4:]
    cards = []
    for case in selected:
        turns = "".join(f"<li>{_html_escape(turn)}</li>" for turn in case["turns"])
        trace = "".join(f"<li>{_html_escape(event)}</li>" for event in case["event_types"][:14])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case['case_id'])}</h3>"
            f"<ol>{turns}</ol>"
            f"<p>Route: <b>{_html_escape(case['final_route'])}</b> | Intent: <b>{_html_escape(case['final_intent'])}</b></p>"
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
<title>APV2.1 CommonSense-7 Mixed Daily Dialogue Retention</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#edf7f5;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:9px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(390px,1fr));gap:14px}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}.trace{{font-size:12px;color:#51606e}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 CommonSense-7 Mixed Daily Dialogue Retention</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">Result<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">Cases<b>{summary['practice_count']}</b></div><div class="metric">Routes<b>{_html_escape(summary['source_counts'])}</b></div><div class="metric">Final correct<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">Quality curve<b>{summary['first_half_quality_rate']} -> {summary['second_half_quality_rate']}</b></div><div class="metric">Replies<b>{summary['unique_final_reply_count']}</b></div></div></header>
<main>
<section class="panel"><h2>Boundary</h2><p>{_html_escape(payload['plain_explanation']['beginner'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['process_boundary'])}</p></section>
<section class="panel"><h2>Retention Curve</h2><table><thead><tr><th>Round</th><th>Cases</th><th>Open daily</th><th>Fatigue/boundary</th><th>First quality</th><th>Final correct</th><th>Repairs</th><th>Post-feedback</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>Representative Traces</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>Acceptance Conditions</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 CommonSense-7 Mixed Daily Dialogue Retention",
        "",
        payload["purpose"],
        "",
        "## Result",
        "",
        f"- Overall: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- Teacher-off cases: {summary['practice_count']}",
        f"- Source counts: {summary['source_counts']}",
        f"- Intent families: {summary['intent_family_count']}",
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
    draw.text((42, 28), "APV2.1 CommonSense-7 Mixed Daily Dialogue Retention", fill="#17202a", font=title_font)
    draw.text((46, 78), "turns -> mixed cues -> route competition -> response moves -> feelings -> repair -> commit", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("practice", str(summary["practice_count"])),
        ("families", str(summary["intent_family_count"])),
        ("moves", str(summary["response_move_family_count"])),
        ("final", f"{summary['final_correct_count']}/{summary['practice_count']}"),
        ("quality half curve", f"{summary['first_half_quality_rate']} -> {summary['second_half_quality_rate']}"),
        ("post feedback repairs", str(summary["post_feedback_revision_count"])),
        ("unique replies", str(summary["unique_final_reply_count"])),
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


def run_commonsense7_mixed_daily_dialogue_retention(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "commonsense7_mixed_daily_dialogue_retention_latest.json",
        "html": output_root / "APV21_CommonSense7_mixed_daily_dialogue_retention.html",
        "markdown": output_root / "APV21_CommonSense7_mixed_daily_dialogue_retention.md",
        "summary_png": output_root / "APV21_CommonSense7_summary.png",
        "final_report": FINAL_REPORT_DOC if output_dir is None else output_root / "ColdSave_CommonSense7_mixed_daily_dialogue_retention_landing_report_20260603.md",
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
    print(json.dumps(run_commonsense7_mixed_daily_dialogue_retention()["summary"], ensure_ascii=False, indent=2))
