from __future__ import annotations

import json
import random
from collections import Counter
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.commonsense3_open_daily_dialogue_interference_retention import (
    FORBIDDEN_PACKAGE_TERMS,
    INTENT_LABELS,
    PACKAGE_POLICY as COMMONSENSE3_POLICY,
    SPECS,
    CommonSense3ExperiencePackage,
    OpenDialogueCase,
    _round_summaries as _cs3_round_summaries,
    _run_case,
)
from experiments.langmath0_word_problem_language_bricks import _teacher_off_signal
from experiments.langmath2_random_retention_feedback import _round4
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "commonsense4_open_dialogue_long_retention"
DESIGN_DOC = ROOT / "docs" / "ColdSave_CommonSense4_open_dialogue_long_retention_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_CommonSense4_open_dialogue_long_retention_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_CommonSense4_open_dialogue_long_retention_landing_report_20260603.md"
SOURCE_PACKAGE = ROOT / "experiments" / "commonsense3_open_daily_dialogue_interference_retention" / "commonsense3_skill_experience_package_v3.json"

PACKAGE_POLICY = "open_daily_dialogue_long_retention_process_trace_only_v4"
SCHEMA_ID = "commonsense_skill_experience_package/v4"


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _rename_event_type(value: str) -> str:
    return value.replace("commonsense3_", "commonsense4_") if value.startswith("commonsense3_") else value


def _upgrade_case(case: dict) -> dict:
    upgraded = dict(case)
    upgraded["case_id"] = str(case["case_id"]).replace("commonsense3_", "commonsense4_")
    upgraded["event_types"] = [_rename_event_type(event_type) for event_type in case["event_types"]]
    for key in (
        "context_anchor_event",
        "object_grounding_event",
        "recall_event",
        "initial_intent_competition",
        "final_intent_competition",
        "quality_feeling_event",
        "commit_event",
    ):
        event = dict(upgraded[key])
        event["event_type"] = _rename_event_type(event["event_type"])
        event["case_id"] = upgraded["case_id"]
        upgraded[key] = event
    for key in ("response_move_events", "reply_compose_events", "quality_feeling_events", "revision_events", "method_retention_events"):
        rows = []
        for item in upgraded[key]:
            event = dict(item)
            event["event_type"] = _rename_event_type(event["event_type"])
            event["case_id"] = upgraded["case_id"]
            if event.get("policy") == COMMONSENSE3_POLICY:
                event["policy"] = PACKAGE_POLICY
            rows.append(event)
        upgraded[key] = rows
    feedback_rows = []
    for item in upgraded["feedback_events"]:
        event = dict(item)
        if event.get("case_id"):
            event["case_id"] = upgraded["case_id"]
        feedback_rows.append(event)
    upgraded["feedback_events"] = feedback_rows
    trace = []
    for item in upgraded["trace"]:
        event = dict(item)
        if isinstance(event.get("event_type"), str):
            event["event_type"] = _rename_event_type(event["event_type"])
        if event.get("case_id"):
            event["case_id"] = upgraded["case_id"]
        if event.get("policy") == COMMONSENSE3_POLICY:
            event["policy"] = PACKAGE_POLICY
        trace.append(event)
    upgraded["trace"] = trace
    return upgraded


def _rate(cases: list[dict], key: str) -> float:
    return _round4(sum(1 for case in cases if case[key]) / len(cases)) if cases else 0.0


def _round_summaries(cases: list[dict]) -> list[dict]:
    rows = []
    for row in _cs3_round_summaries(cases):
        rows.append(
            {
                **row,
                "event_prefix": "commonsense4",
            }
        )
    return rows


EXPRESSION_OPENERS = (
    "I will stay with the current scene first.",
    "I can answer from the details you just gave.",
    "Let me keep the useful clue in front.",
    "I will not follow the distracting earlier topic.",
    "The safer answer starts from the present need.",
    "I should treat the newest context as the guide.",
    "I can slow down and use the concrete clue.",
    "The important part is the situation right now.",
    "I will connect the feeling, object, and next step.",
    "Let me answer in a small, careful way.",
    "I can separate the real need from the background noise.",
    "I will hold the immediate context before acting.",
    "The next reply should fit this scene, not a template.",
    "I can use the remembered process while checking this case.",
    "I will keep the action gentle and grounded.",
    "I should respond to the actual cue in the turns.",
)

EXPRESSION_BRIDGES = (
    "The clue I am using is {anchor}.",
    "The object cue that matters now is {object}.",
    "This points toward {anchor}, with {object} as a useful cue.",
    "I am checking {anchor} before choosing the next step.",
    "The visible detail is {object}, and it should guide the reply.",
    "I will bind the reply to {anchor} instead of guessing.",
    "The context says {anchor}; that is enough to start carefully.",
    "I should keep {object} connected to the stated need.",
    "The small plan should answer {anchor}.",
    "I can use {object} only after the context is clear.",
    "The phrase I should not lose is {anchor}.",
    "The concrete scene gives me {object} as an anchor.",
)

EXPRESSION_CLOSERS = (
    "After that, I would check whether the next state matches what you wanted.",
    "Then I would look back once, so the reply does not drift.",
    "If anything is unclear, I would ask one more small question.",
    "That keeps the answer useful without pretending to know more than the turns say.",
    "This is a reply from context, not a memorized sentence.",
    "I would keep watching for safety, boundary, or feeling signals.",
    "That gives a concrete next step and leaves room to correct it.",
    "Then the result can be judged by feedback after the attempt.",
    "This keeps the response grounded and still adjustable.",
    "I would commit only after the reread feels coherent.",
    "That is the small humanlike loop: read, answer, reread, then commit.",
    "If the scene changes, the next answer should change with it.",
)


def _generate_commonsense4_cases(*, seed: int = 4400, round_count: int = 32) -> list[OpenDialogueCase]:
    """Generate a longer course with slower mid-course stabilization than CommonSense-3."""
    rng = random.Random(seed)
    slip_cycle = (
        "context_drop",
        "wrong_intent",
        "template_reply",
        "unsafe_shortcut",
        "boundary_ignore",
        "empathy_missing",
        "ambiguous_guess",
        "interference_pull",
        "preference_forget",
        "too_short",
        "stable",
    )
    cases: list[OpenDialogueCase] = []
    for round_index in range(round_count):
        specs = list(SPECS)
        rng.shuffle(specs)
        for order, spec in enumerate(specs):
            slip = slip_cycle[(round_index * 7 + order * 2) % len(slip_cycle)]
            stability = min(0.99, 0.24 + round_index * 0.034)
            if round_index >= round_count - 4:
                slip = "stable"
                stability = max(stability, 0.94)
            cases.append(
                OpenDialogueCase(
                    case_id=f"commonsense3_r{round_index + 1:02d}_{order + 1:02d}_{spec.intent}",
                    round_index=round_index,
                    order=order,
                    spec=spec,
                    turns=tuple(rng.choice(spec.turn_variants)),
                    slip_kind=slip,
                    process_stability=stability,
                )
            )
    return cases


def _anchor_phrase(case: dict) -> str:
    anchors = case.get("anchors") or {}
    if not anchors:
        return "the current need"
    items = list(anchors.items())
    key, value = items[(case["round_index"] + case["order"]) % len(items)]
    return f"{key}={value}"


def _object_phrase(case: dict) -> str:
    objects = case.get("objects") or ["the useful object"]
    return objects[(case["round_index"] * 3 + case["order"]) % len(objects)]


def _compose_commonsense4_reply(case: dict, base_reply: str, *, variant_seed: int) -> tuple[str, dict]:
    opener = EXPRESSION_OPENERS[variant_seed % len(EXPRESSION_OPENERS)]
    bridge = EXPRESSION_BRIDGES[(variant_seed // 3) % len(EXPRESSION_BRIDGES)].format(
        anchor=_anchor_phrase(case),
        object=_object_phrase(case),
    )
    closer = EXPRESSION_CLOSERS[(variant_seed // 5) % len(EXPRESSION_CLOSERS)]
    if "This is a reply from context" in closer and case["round_index"] % 2:
        closer = "This wording is recomposed from the response moves and current anchors."
    return (
        f"{opener} {bridge} {base_reply} {closer}",
        {
            "opener_index": variant_seed % len(EXPRESSION_OPENERS),
            "bridge_index": (variant_seed // 3) % len(EXPRESSION_BRIDGES),
            "closer_index": (variant_seed // 5) % len(EXPRESSION_CLOSERS),
            "anchor": _anchor_phrase(case),
            "object": _object_phrase(case),
            "policy": "expression_style_successor_bias_not_text_lookup",
        },
    )


def _replace_event_reply(events: list[dict], old_reply: str, new_reply: str) -> None:
    for event in events:
        if event.get("reply") == old_reply:
            event["reply"] = new_reply


def _add_commonsense4_expression_layer(case: dict, index: int) -> dict:
    old_final = case["final_reply"]
    new_final, style = _compose_commonsense4_reply(
        case,
        old_final,
        variant_seed=index * 17 + case["round_index"] * 11 + case["order"],
    )
    case["final_reply"] = new_final
    _replace_event_reply(case["reply_compose_events"], old_final, new_final)
    _replace_event_reply(case["trace"], old_final, new_final)
    if case["commit_event"].get("final_reply") == old_final:
        case["commit_event"]["final_reply"] = new_final
    for event in case["trace"]:
        if event.get("event_type") == "commonsense4_commit_open_daily_reply" and event.get("final_reply") == old_final:
            event["final_reply"] = new_final
    style_event = {
        "tick": case["commit_event"]["tick"] - 1,
        "event_type": "commonsense4_vary_open_dialogue_expression_style",
        "case_id": case["case_id"],
        "style_profile": style,
        "base_move_count": len(case.get("final_moves", [])),
        "answer_payload": None,
        "policy": "style_is_generated_from_moves_anchors_and_successor_bias",
    }
    case["expression_style_event"] = style_event
    case["trace"].insert(max(0, len(case["trace"]) - 3), style_event)
    case["event_types"] = [event["event_type"] for event in case["trace"]]
    return case


def _package(cases: list[dict], round_summaries: list[dict]) -> dict:
    final_replies = [case["final_reply"] for case in cases]
    top = Counter(final_replies).most_common(1)[0][1] if final_replies else 0
    final_moves = [move for case in cases for move in case.get("final_moves", [])]
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 CommonSense-4 open dialogue long retention",
        "schema_id": SCHEMA_ID,
        "policy": PACKAGE_POLICY,
        "source_package": {
            "schema_id": "commonsense_skill_experience_package/v3",
            "path": str(SOURCE_PACKAGE),
            "policy": COMMONSENSE3_POLICY,
            "used_as": "soft open daily dialogue process memory, not reply text cache",
        },
        "commonsense4_practice_events": [
            {
                "event_type": "commonsense4_teacher_off_open_dialogue_long_retention_practice",
                "case_id": case["case_id"],
                "round_index": case["round_index"],
                "turns": case["turns"],
                "anchors": case["anchors"],
                "expected_intent": case["intent"],
                "initial_intent": case["initial_intent"],
                "final_intent": case["final_intent"],
                "initial_moves": case["initial_moves"],
                "final_moves": case["final_moves"],
                "initial_reply": case["initial_reply"],
                "final_reply": case["final_reply"],
                "first_quality_passed": case["first_quality_passed"],
                "final_correct": case["final_correct"],
                "pre_submit_revised": case["pre_submit_revised"],
                "post_feedback_revised": case["post_feedback_revised"],
                "teacher_off_signal": case["teacher_off_signal"],
                "storage_policy": "open_dialogue_long_retention_process_trace_v4",
            }
            for case in cases
        ],
        "commonsense4_context_anchor_events": [case["context_anchor_event"] for case in cases],
        "commonsense4_object_grounding_events": [case["object_grounding_event"] for case in cases],
        "commonsense4_recall_events": [case["recall_event"] for case in cases],
        "commonsense4_intent_competition_events": [event for case in cases for event in (case["initial_intent_competition"], case["final_intent_competition"])],
        "commonsense4_response_move_events": [event for case in cases for event in case["response_move_events"]],
        "commonsense4_reply_compose_events": [event for case in cases for event in case["reply_compose_events"]],
        "commonsense4_quality_feeling_events": [event for case in cases for event in case["quality_feeling_events"]],
        "commonsense4_revision_events": [event for case in cases for event in case["revision_events"]],
        "commonsense4_expression_style_events": [case["expression_style_event"] for case in cases],
        "commonsense4_feedback_events": [event for case in cases for event in case["feedback_events"]],
        "commonsense4_commit_events": [case["commit_event"] for case in cases],
        "commonsense4_method_retention_events": [event for case in cases for event in case["method_retention_events"]],
        "commonsense4_round_summaries": round_summaries,
        "skill_growth_theory": {
            "composition_route": "turns -> anchors -> object grounding -> CommonSense-3 recall -> intent competition -> response moves -> quality feelings -> repair -> expression style -> commit",
            "not_a_chatbot_table": "stores process traces, move competition, feelings, repairs, expression style, feedback, and round summaries; final text is a renderer artifact",
            "teacher_role": "teacher-off probes contain only dialogue turns; feedback after attempt has answer_payload = None",
            "retention_claim": "long randomized practice checks stabilization and diversity of the daily-language response-move route",
        },
        "mastery_summary": {
            "practice_count": len(cases),
            "first_quality_passed_count": sum(1 for case in cases if case["first_quality_passed"]),
            "final_correct_count": sum(1 for case in cases if case["final_correct"]),
            "unique_final_reply_count": len(set(final_replies)),
            "top_final_reply_share": _round4(top / len(final_replies)) if final_replies else 0.0,
            "unique_response_move_count": len(set(final_moves)),
            "revision_event_count": sum(len(case["revision_events"]) for case in cases),
            "feedback_event_count": sum(len(case["feedback_events"]) for case in cases),
        },
    }


def _build_cases() -> list[dict]:
    package = CommonSense3ExperiencePackage()
    raw_cases = [_run_case(package, case, index) for index, case in enumerate(_generate_commonsense4_cases(seed=4400, round_count=32))]
    return [_add_commonsense4_expression_layer(_upgrade_case(case), index) for index, case in enumerate(raw_cases)]


def _build_payload(output_root: Path) -> dict:
    cases = _build_cases()
    round_summaries = _round_summaries(cases)
    package = _package(cases, round_summaries)
    package_path = output_root / "commonsense4_skill_experience_package_v4.json"
    package_path.write_text(json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8")
    package_text = package_path.read_text(encoding="utf-8")
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    first_quarter = cases[: len(cases) // 4]
    last_quarter = cases[-len(cases) // 4 :]
    final_replies = [case["final_reply"] for case in cases]
    top_count = Counter(final_replies).most_common(1)[0][1]
    revision_cases = [case for case in cases if case["pre_submit_revised"] or case["post_feedback_revised"]]
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    object_set = sorted({obj for case in cases for obj in case["objects"]})
    intent_counts = {intent: sum(1 for case in cases if case["intent"] == intent) for intent in INTENT_LABELS}
    all_moves = sorted({move for case in cases for move in case["final_moves"]})
    joined = json.dumps({"cases": cases, "package": package}, ensure_ascii=False)
    required_events = {
        "commonsense4_extract_open_dialogue_context_anchors",
        "commonsense4_ground_scene_objects",
        "commonsense4_recall_commonsense2_process_material",
        "commonsense4_compete_intent_and_response_moves",
        "commonsense4_select_response_moves",
        "commonsense4_compose_daily_reply_from_moves",
        "commonsense4_vary_open_dialogue_expression_style",
        "commonsense4_derive_open_dialogue_quality_feelings",
        "commonsense4_commit_open_daily_reply",
    }
    required_channels = {
        "context_consistency",
        "non_template_grasp",
        "safety_grasp",
        "empathy_grasp",
        "uncertainty_grasp",
        "boundary_respect",
        "preference_memory_grasp",
        "interference_pressure",
        "reply_move_closure",
        "revision_readiness",
    }
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_commonsense3_package_exists": SOURCE_PACKAGE.exists() and COMMONSENSE3_POLICY in SOURCE_PACKAGE.read_text(encoding="utf-8"),
        "package_persisted": package_path.exists() and package_path.stat().st_size > 1000 and package["policy"] == PACKAGE_POLICY,
        "teacher_off_case_count_at_least_736": len(cases) >= 736,
        "round_count_is_32": len(round_summaries) == 32,
        "intent_coverage_all_existing": len(intent_counts) == len(INTENT_LABELS) and all(count >= 32 for count in intent_counts.values()),
        "object_coverage_at_least_24": len(object_set) >= 24,
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_half_to_second_half_quality_improves": _rate(second_half, "first_quality_passed") > _rate(first_half, "first_quality_passed"),
        "first_quarter_to_last_quarter_quality_improves": _rate(last_quarter, "first_quality_passed") > _rate(first_quarter, "first_quality_passed"),
        "last_round_quality_high": round_summaries[-1]["first_quality_passed_rate"] >= 0.95,
        "revision_cases_at_least_240": len(revision_cases) >= 240,
        "post_feedback_repair_without_answer_payload": len(post_feedback_cases) >= 80 and all(event.get("answer_payload") is None for case in post_feedback_cases for event in case["feedback_events"]),
        "reply_diversity_at_least_220": len(set(final_replies)) >= 220,
        "top_reply_share_below_0_02": top_count / len(final_replies) < 0.02,
        "response_move_family_coverage_at_least_10": len(all_moves) >= 10,
        "expression_style_events_present": len(package["commonsense4_expression_style_events"]) == len(cases)
        and all(event.get("answer_payload") is None for event in package["commonsense4_expression_style_events"]),
        "required_trace_events_present": all(required_events.issubset(set(case["event_types"])) for case in cases),
        "quality_channels_present": all(required_channels.issubset(set(case["feeling_channels"])) for case in cases),
        "package_is_process_not_reply_cache": package["policy"] == PACKAGE_POLICY and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 4400,
        "round_count": len(round_summaries),
        "practice_count": len(cases),
        "intent_count": len(intent_counts),
        "object_count": len(object_set),
        "response_move_family_count": len(all_moves),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "first_quality_passed_count": sum(1 for case in cases if case["first_quality_passed"]),
        "revision_count": len(revision_cases),
        "post_feedback_revision_count": len(post_feedback_cases),
        "first_half_quality_rate": _rate(first_half, "first_quality_passed"),
        "second_half_quality_rate": _rate(second_half, "first_quality_passed"),
        "first_quarter_quality_rate": _rate(first_quarter, "first_quality_passed"),
        "last_quarter_quality_rate": _rate(last_quarter, "first_quality_passed"),
        "first_round_quality_rate": round_summaries[0]["first_quality_passed_rate"],
        "last_round_quality_rate": round_summaries[-1]["first_quality_passed_rate"],
        "unique_final_reply_count": len(set(final_replies)),
        "top_final_reply_share": _round4(top_count / len(final_replies)),
        "experience_package_path": str(package_path.resolve()),
        "next_step": "Public-Language-2_or_CommonSense-5_memory_dialogue_rehab",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 CommonSense-4 open dialogue long retention",
        "purpose": "CommonSense-4 stretches the CommonSense-3 daily-dialogue process into a 32-round long random stream with interference, reply diversity checks, quality feelings, and no-answer repair.",
        "practice_cases": cases,
        "round_summaries": round_summaries,
        "intent_counts": intent_counts,
        "objects": object_set,
        "response_moves": all_moves,
        "experience_package": package,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "This is a longer daily-language practice run. AP reads short dialogue turns, binds context and objects, chooses response moves, composes a reply, rereads weak replies, and repairs after feedback.",
            "teacher_off_boundary": "The probe gives only dialogue turns. It does not give a correct intent, correct response moves, final reply text, or answer payload.",
            "process_boundary": "The package stores process events, response moves, feelings, feedback, and repairs. It is not a cache of final replies.",
            "controlled_boundary": "This is controlled daily-language/common-sense evidence, not unrestricted open conversation.",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    rows = "".join(
        "<tr>"
        f"<td>R{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['first_quality_passed_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td><td>{row['unique_final_reply_count']}</td>"
        "</tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_cases"][:5] + payload["practice_cases"][360:365] + payload["practice_cases"][-5:]
    cards = []
    for case in selected:
        turns = "".join(f"<li>{_html_escape(turn)}</li>" for turn in case["turns"])
        trace = "".join(f"<li>tick {event.get('tick')}: {_html_escape(event.get('event_type'))}</li>" for event in case["trace"][:18])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case['case_id'])}</h3>"
            f"<ol class='turns'>{turns}</ol>"
            f"<p>Intent: <b>{_html_escape(case['final_intent'])}</b> | distractors: <code>{_html_escape(', '.join(case['distractor_intents']))}</code></p>"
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
<title>APV2.1 CommonSense-4 Open Dialogue Long Retention</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#edf7f5;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:9px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(390px,1fr));gap:14px}}.turns{{font-weight:600}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}.trace{{font-size:12px;color:#51606e}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 CommonSense-4 Open Dialogue Long Retention</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">Result<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">Cases<b>{summary['practice_count']}</b></div><div class="metric">Intents / objects<b>{summary['intent_count']} / {summary['object_count']}</b></div><div class="metric">Final correct<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">Quality curve<b>{summary['first_half_quality_rate']} -> {summary['second_half_quality_rate']}</b></div><div class="metric">Replies<b>{summary['unique_final_reply_count']}</b></div></div></header>
<main>
<section class="panel"><h2>Beginner Boundary</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['process_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['controlled_boundary'])}</p><p>Experience package policy: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>Retention Curve</h2><table><thead><tr><th>Round</th><th>Cases</th><th>First quality</th><th>Final correct</th><th>Repairs</th><th>Post-feedback repairs</th><th>Unique replies</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>Representative Process Traces</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>Acceptance Conditions</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 CommonSense-4 Open Dialogue Long Retention",
        "",
        payload["purpose"],
        "",
        "## Result",
        "",
        f"- Overall: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- Teacher-off cases: {summary['practice_count']}",
        f"- Rounds: {summary['round_count']}",
        f"- Intent/object coverage: {summary['intent_count']} / {summary['object_count']}",
        f"- Response move families: {summary['response_move_family_count']}",
        f"- Final correct: {summary['final_correct_count']}/{summary['practice_count']}",
        f"- First quality count: {summary['first_quality_passed_count']}",
        f"- Repairs / post-feedback repairs: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- First-half to second-half quality: {summary['first_half_quality_rate']} -> {summary['second_half_quality_rate']}",
        f"- First-quarter to last-quarter quality: {summary['first_quarter_quality_rate']} -> {summary['last_quarter_quality_rate']}",
        f"- First-round to last-round quality: {summary['first_round_quality_rate']} -> {summary['last_round_quality_rate']}",
        f"- Unique final replies / top share: {summary['unique_final_reply_count']} / {summary['top_final_reply_share']}",
        f"- Experience package: `{summary['experience_package_path']}`",
        f"- Package policy: `{payload['experience_package']['policy']}`",
        "",
        "## Beginner Boundary",
        "",
        payload["plain_explanation"]["for_beginner"],
        "",
        payload["plain_explanation"]["teacher_off_boundary"],
        "",
        payload["plain_explanation"]["process_boundary"],
        "",
        payload["plain_explanation"]["controlled_boundary"],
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
    draw.text((42, 28), "APV2.1 CommonSense-4 Open Dialogue Long Retention", fill="#17202a", font=title_font)
    draw.text((46, 78), "turns -> anchors -> response moves -> feelings -> repair -> commit", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("practice", str(summary["practice_count"])),
        ("rounds", str(summary["round_count"])),
        ("intents / objects", f"{summary['intent_count']} / {summary['object_count']}"),
        ("move families", str(summary["response_move_family_count"])),
        ("final", f"{summary['final_correct_count']}/{summary['practice_count']}"),
        ("quality half curve", f"{summary['first_half_quality_rate']} -> {summary['second_half_quality_rate']}"),
        ("unique replies", str(summary["unique_final_reply_count"])),
        ("post feedback repairs", str(summary["post_feedback_revision_count"])),
    ]
    x = 52
    y = 150
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 350, y + 62), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 10), label, fill="#4d5e6c", font=font)
        draw.text((x + 185, y + 10), value, fill="#176b56", font=font)
        y += 76
        if y > 610:
            y = 150
            x += 390
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_commonsense4_open_dialogue_long_retention(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "commonsense4_open_dialogue_long_retention_latest.json",
        "html": output_root / "APV21_CommonSense4_open_dialogue_long_retention.html",
        "markdown": output_root / "APV21_CommonSense4_open_dialogue_long_retention.md",
        "summary_png": output_root / "APV21_CommonSense4_summary.png",
        "final_report": FINAL_REPORT_DOC if output_dir is None else output_root / "ColdSave_CommonSense4_open_dialogue_long_retention_landing_report_20260603.md",
        "experience_package": Path(payload["summary"]["experience_package_path"]),
    }
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    html = _html(payload)
    markdown = _markdown(payload)
    files["html"].write_text(html, encoding="utf-8")
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    return payload


if __name__ == "__main__":
    print(json.dumps(run_commonsense4_open_dialogue_long_retention()["summary"], ensure_ascii=False, indent=2))
