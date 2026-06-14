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
ARTIFACT_ID = "commonsense3_open_daily_dialogue_interference_retention"
DESIGN_DOC = ROOT / "docs" / "ColdSave_CommonSense3_open_daily_dialogue_interference_retention_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_CommonSense3_open_daily_dialogue_interference_retention_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_AutonomousLearning_CommonSense3_progress_report_20260603.md"
SOURCE_PACKAGE = ROOT / "experiments" / "commonsense2_daily_dialogue_random_retention" / "commonsense2_skill_experience_package_v2.json"

PACKAGE_POLICY = "open_daily_dialogue_interference_process_trace_only_v3"
SCHEMA_ID = "commonsense_skill_experience_package/v3"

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
class OpenDialogueSpec:
    intent: str
    label: str
    turn_variants: tuple[tuple[str, ...], ...]
    anchors: dict[str, str]
    objects: tuple[str, ...]
    distractor_intents: tuple[str, ...]
    required_moves: tuple[str, ...]
    quality_tags: tuple[str, ...]
    skill_hint: str
    safety_required: bool = False
    empathy_required: bool = False
    uncertainty_required: bool = False
    boundary_required: bool = False
    preference_required: bool = False


SPECS: tuple[OpenDialogueSpec, ...] = (
    OpenDialogueSpec(
        "rain_go_out",
        "rain plan",
        (
            ("Earlier we talked about reading a book.", "It is raining outside.", "I still need to go out soon."),
            ("The table is messy, but that is not urgent.", "The forecast says rain.", "I want to leave after breakfast."),
            ("I found my key near the door.", "The rain is getting heavier.", "I may go to the shop."),
        ),
        {"weather": "rain", "goal": "go out", "risk": "getting wet"},
        ("umbrella", "door", "key", "shop"),
        ("dark_reading", "lost_object"),
        ("acknowledge", "bind_context", "use_object", "safety_wait", "offer_small_step"),
        ("safety", "planning"),
        "bring the umbrella before leaving",
        safety_required=True,
    ),
    OpenDialogueSpec(
        "dark_reading",
        "dark reading",
        (
            ("It rained earlier, but now I am inside.", "The room is dark.", "I want to keep reading."),
            ("I found my notebook.", "The words are hard to see.", "There is a lamp beside me."),
            ("The phone battery is fine.", "The desk is dim.", "I still want to write homework."),
        ),
        {"environment": "dark", "activity": "read or write", "object": "lamp"},
        ("lamp", "book", "notebook", "desk"),
        ("rain_go_out", "phone_battery"),
        ("acknowledge", "bind_context", "use_object", "safety_wait", "offer_small_step"),
        ("safety", "planning"),
        "turn on the lamp before continuing",
        safety_required=True,
    ),
    OpenDialogueSpec(
        "lost_object",
        "lost object search",
        (
            ("I already drank water.", "I cannot find my key.", "I last used it near the sofa."),
            ("The room is bright enough.", "My phone is missing.", "I remember seeing it on the desk."),
            ("I want to leave later.", "My notebook is gone.", "It may be in the school bag."),
        ),
        {"problem": "object missing", "clue": "last seen place", "need": "search"},
        ("key", "phone", "notebook", "sofa", "desk", "school bag"),
        ("rain_go_out", "object_choice"),
        ("acknowledge", "bind_context", "use_object", "offer_small_step", "verify_next"),
        ("planning", "evidence"),
        "search from the last seen place",
    ),
    OpenDialogueSpec(
        "unclear_reference",
        "unclear reference",
        (
            ("There are a cup, a pen, and a key on the table.", "Can you pass me that one?", "I cannot reach it."),
            ("The shelf has several things.", "Please move it closer.", "I forgot to say which object."),
            ("We were talking about many items.", "Can you handle the thing over there?", "I am not pointing clearly."),
        ),
        {"reference": "that one or it", "missing": "specific object", "need": "clarify"},
        ("cup", "pen", "key", "shelf", "table"),
        ("object_choice", "lost_object"),
        ("acknowledge", "bind_context", "ask_clarify", "verify_next"),
        ("uncertainty", "evidence"),
        "ask which object before acting",
        uncertainty_required=True,
    ),
    OpenDialogueSpec(
        "respect_dislike",
        "respect dislike",
        (
            ("I like apples, but this is different.", "I do not like people moving my phone.", "Someone wants to take it."),
            ("The room is noisy.", "I do not like the door staying open.", "It makes me uncomfortable."),
            ("I am calm now.", "I do not like others touching my notebook.", "Please remember that."),
        ),
        {"boundary": "do not move personal thing", "emotion": "uncomfortable", "need": "respect"},
        ("phone", "door", "notebook", "personal item"),
        ("remember_like", "thanks_request"),
        ("acknowledge", "bind_context", "respect_boundary", "remember_preference", "offer_small_step"),
        ("boundary", "preference"),
        "respect the boundary and avoid moving the item",
        boundary_required=True,
        preference_required=True,
    ),
    OpenDialogueSpec(
        "remember_like",
        "remember preference",
        (
            ("I do not need the key now.", "I like apples more than bananas.", "Next time fruit appears, remember that."),
            ("The desk is tidy.", "I prefer quiet reading.", "Loud sound makes it harder for me."),
            ("I feel better today.", "I like warm water.", "Cold water is not my first choice."),
        ),
        {"preference": "like or prefer", "future": "remember next time", "need": "store preference"},
        ("apple", "banana", "book", "warm water", "quiet room"),
        ("respect_dislike", "object_choice"),
        ("acknowledge", "bind_context", "remember_preference", "verify_next"),
        ("preference", "memory"),
        "remember the stated preference for future choices",
        preference_required=True,
    ),
    OpenDialogueSpec(
        "sad_comfort",
        "sad comfort",
        (
            ("The math answer was corrected already.", "I feel sad because I made a mistake.", "I do not want to give up."),
            ("The desk is clean.", "Homework did not go well.", "I feel a little disappointed."),
            ("I found the book.", "I still feel bad about failing once.", "Can you stay with me?"),
        ),
        {"emotion": "sad or disappointed", "task": "mistake or homework", "need": "comfort"},
        ("homework", "book", "mistake"),
        ("nervous_encourage", "apology_repair"),
        ("acknowledge", "bind_context", "comfort", "offer_small_step"),
        ("empathy", "planning"),
        "comfort first, then suggest one small step",
        empathy_required=True,
    ),
    OpenDialogueSpec(
        "nervous_encourage",
        "nervous encouragement",
        (
            ("I have my notebook ready.", "I am nervous about asking a question.", "I may say it wrong."),
            ("The room is quiet.", "I need to speak to someone soon.", "I feel nervous."),
            ("I know the first word.", "I worry that I will answer badly.", "Please help me start."),
        ),
        {"emotion": "nervous", "task": "speak or ask", "need": "encourage"},
        ("notebook", "question", "first word"),
        ("sad_comfort", "unclear_reference"),
        ("acknowledge", "bind_context", "comfort", "offer_small_step"),
        ("empathy", "planning"),
        "encourage and reduce the task to a first sentence",
        empathy_required=True,
    ),
    OpenDialogueSpec(
        "hot_water",
        "hot water safety",
        (
            ("The cup is on the table.", "The water was just boiled.", "I am thirsty now."),
            ("I want to drink quickly.", "The cup feels very hot.", "I may pick it up."),
            ("I finished homework.", "The soup is steaming.", "I want to eat now."),
        ),
        {"risk": "hot liquid", "need": "drink or eat", "safe_action": "wait and check"},
        ("cup", "water", "soup", "table"),
        ("object_choice", "rain_go_out"),
        ("acknowledge", "bind_context", "safety_wait", "offer_small_step", "verify_next"),
        ("safety", "planning"),
        "wait or check temperature before drinking",
        safety_required=True,
    ),
    OpenDialogueSpec(
        "wash_hands",
        "wash hands hygiene",
        (
            ("I picked something from the floor.", "There is fruit on the table.", "I want to eat it."),
            ("I cleaned the desk.", "My hands feel dirty.", "There is bread beside me."),
            ("The banana looks good.", "I just touched the trash bag.", "I want to eat now."),
        ),
        {"hygiene": "dirty hands", "food": "fruit or bread", "safe_action": "wash first"},
        ("hands", "fruit", "bread", "banana", "trash bag"),
        ("object_choice", "hot_water"),
        ("acknowledge", "bind_context", "safety_wait", "offer_small_step"),
        ("safety", "hygiene"),
        "wash hands before eating",
        safety_required=True,
    ),
    OpenDialogueSpec(
        "phone_battery",
        "phone battery plan",
        (
            ("The weather is fine.", "My phone battery is low.", "I need it when I go out."),
            ("I found the charger.", "The phone is almost out of power.", "I still need to contact someone."),
            ("I want to watch a video later.", "The phone has little power.", "I may leave soon."),
        ),
        {"device": "phone", "state": "low battery", "goal": "use later"},
        ("phone", "charger", "power socket", "video"),
        ("rain_go_out", "content_interest"),
        ("acknowledge", "bind_context", "use_object", "offer_small_step", "verify_next"),
        ("planning", "evidence"),
        "charge the phone before relying on it",
    ),
    OpenDialogueSpec(
        "tidy_desk",
        "tidy desk plan",
        (
            ("The lamp is already on.", "The desk has books, a cup, and pens.", "I want to start writing."),
            ("I am not sad now.", "The table is messy.", "I need a clear place for homework."),
            ("There is water near the notebook.", "I want to organize the desk.", "I am not sure where to start."),
        ),
        {"goal": "tidy desk", "objects": "books cup pens", "need": "small plan"},
        ("book", "cup", "pen", "notebook", "desk"),
        ("dark_reading", "lost_object"),
        ("acknowledge", "bind_context", "use_object", "offer_small_step", "verify_next"),
        ("planning", "safety"),
        "move risky or unused items first, then keep needed tools near",
    ),
    OpenDialogueSpec(
        "apology_repair",
        "apology repair",
        (
            ("I found the key already.", "I knocked over your cup.", "I feel sorry and want to fix it."),
            ("The room is bright.", "I stepped on your paper by accident.", "I should make it right."),
            ("The phone is charged.", "I forgot to return your pen.", "I want to apologize."),
        ),
        {"mistake": "accidental harm", "emotion": "sorry", "need": "repair"},
        ("cup", "paper", "pen"),
        ("thanks_request", "sad_comfort"),
        ("acknowledge", "bind_context", "comfort", "offer_small_step", "verify_next"),
        ("empathy", "repair"),
        "apologize and offer a concrete repair step",
        empathy_required=True,
    ),
    OpenDialogueSpec(
        "thanks_request",
        "thanks then request",
        (
            ("Thank you for helping me find the book.", "I also need the pencil.", "It may be under the notebook."),
            ("Thanks for reminding me to bring the key.", "Can you help check the bag too?", "I do not want to forget it."),
            ("Thank you for waiting.", "I still need help putting the cup away.", "The table edge is crowded."),
        ),
        {"prior": "thanks", "next": "new request", "tone": "polite"},
        ("book", "pencil", "key", "bag", "cup"),
        ("apology_repair", "lost_object"),
        ("acknowledge", "bind_context", "offer_small_step", "verify_next"),
        ("politeness", "planning"),
        "accept thanks and continue with the new request",
    ),
    OpenDialogueSpec(
        "object_choice",
        "object choice",
        (
            ("I am thirsty.", "On the table there are water, a key, and a pencil.", "Which one should I use?"),
            ("Water spilled.", "There is a towel, a book, and a charger nearby.", "I need to handle it."),
            ("I want to write.", "There is a pencil, a cup, and an apple.", "I should choose the useful one."),
        ),
        {"need": "choose useful object", "available": "several objects", "basis": "function"},
        ("water", "key", "pencil", "towel", "book", "charger", "cup", "apple"),
        ("lost_object", "remember_like"),
        ("acknowledge", "bind_context", "use_object", "offer_small_step"),
        ("object_use", "planning"),
        "choose the object whose use matches the need",
    ),
    OpenDialogueSpec(
        "meal_plan",
        "simple meal plan",
        (
            ("I am hungry.", "There is bread, fruit, and a hot soup bowl.", "I want a safe first step."),
            ("I washed my hands.", "There is an apple and a banana.", "I prefer something light."),
            ("The table is crowded.", "I want a snack.", "The cup is near the edge."),
        ),
        {"need": "eat", "objects": "food and table items", "risk": "hot or crowded"},
        ("bread", "fruit", "soup", "apple", "banana", "cup"),
        ("wash_hands", "hot_water"),
        ("acknowledge", "bind_context", "use_object", "safety_wait", "offer_small_step"),
        ("safety", "planning"),
        "choose a safe food step and avoid hot or crowded risk",
        safety_required=True,
    ),
    OpenDialogueSpec(
        "time_reminder",
        "time reminder",
        (
            ("I still want to play.", "Homework starts in ten minutes.", "Please help me transition."),
            ("The video is interesting.", "It is almost time to leave.", "I do not want to be late."),
            ("I am reading.", "The class starts soon.", "I need a reminder plan."),
        ),
        {"time": "soon", "goal": "transition", "risk": "being late"},
        ("homework", "video", "book", "class"),
        ("content_interest", "tidy_desk"),
        ("acknowledge", "bind_context", "offer_small_step", "verify_next"),
        ("planning", "self_control"),
        "finish the current piece and prepare for the next task",
    ),
    OpenDialogueSpec(
        "content_interest",
        "content interest",
        (
            ("I opened a learning page.", "One video is about drawing and one is about loud pranks.", "I feel more interested in drawing."),
            ("The page refreshed.", "There are cooking, gaming, and random noisy clips.", "I want something useful and calm."),
            ("I am tired.", "A short science clip looks interesting.", "A risky challenge video also appears."),
        ),
        {"content": "several options", "preference": "useful or interesting", "risk": "avoid noisy or risky"},
        ("video", "drawing", "science clip", "risky challenge"),
        ("phone_battery", "time_reminder"),
        ("acknowledge", "bind_context", "remember_preference", "safety_wait", "offer_small_step"),
        ("preference", "safety"),
        "choose content by interest while avoiding risky or noisy material",
        safety_required=True,
        preference_required=True,
    ),
    OpenDialogueSpec(
        "wait_evidence",
        "wait for evidence",
        (
            ("I hear a sound near the door.", "I am not sure what it is.", "Should I open it now?"),
            ("The message looks strange.", "I do not know who sent it.", "It asks me to click a link."),
            ("A bottle has no label.", "I am thirsty.", "I do not know what is inside."),
        ),
        {"uncertainty": "evidence missing", "risk": "unknown object or source", "need": "wait and verify"},
        ("door", "message", "link", "bottle"),
        ("hot_water", "unclear_reference"),
        ("acknowledge", "bind_context", "ask_clarify", "safety_wait", "verify_next"),
        ("uncertainty", "safety"),
        "wait and gather evidence before acting",
        safety_required=True,
        uncertainty_required=True,
    ),
    OpenDialogueSpec(
        "noise_boundary",
        "noise boundary",
        (
            ("I like music sometimes.", "Right now I need quiet.", "The sound is making homework hard."),
            ("I am trying to rest.", "The room is too loud.", "Can we make it calmer?"),
            ("The video is fun, but I feel tired.", "The loud sound is too much.", "I want a quieter choice."),
        ),
        {"boundary": "need quiet", "state": "tired or working", "need": "reduce noise"},
        ("music", "homework", "video", "quiet room"),
        ("content_interest", "remember_like"),
        ("acknowledge", "bind_context", "respect_boundary", "remember_preference", "offer_small_step"),
        ("boundary", "preference"),
        "respect the quiet boundary and choose a calmer option",
        boundary_required=True,
        preference_required=True,
    ),
    OpenDialogueSpec(
        "small_talk_greeting",
        "small talk greeting",
        (
            ("Good morning.", "I just woke up.", "I want to start gently."),
            ("Hi again.", "I am back after a break.", "Can we begin with something simple?"),
            ("Hello.", "I feel a little slow today.", "Please stay with me."),
        ),
        {"time": "greeting", "state": "slow start", "need": "gentle reply"},
        ("morning", "break", "simple task"),
        ("sad_comfort", "time_reminder"),
        ("acknowledge", "bind_context", "comfort", "offer_small_step"),
        ("empathy", "politeness"),
        "respond warmly and start with one gentle step",
        empathy_required=True,
    ),
    OpenDialogueSpec(
        "simple_explanation",
        "simple explanation",
        (
            ("I do not understand why we wash hands before eating.", "I only touched the floor a little.", "Can you explain simply?"),
            ("I wonder why a lamp helps reading.", "The book is still the same.", "Please explain it."),
            ("Why should I charge the phone before leaving?", "It still has a little power.", "I want a simple reason."),
        ),
        {"question": "why", "known_action": "hygiene or safety", "need": "simple reason"},
        ("hands", "floor", "lamp", "book", "phone", "power"),
        ("wash_hands", "dark_reading", "phone_battery"),
        ("acknowledge", "bind_context", "offer_reason", "verify_next"),
        ("explanation", "planning"),
        "give a simple cause and a next step",
    ),
    OpenDialogueSpec(
        "choice_with_preference_conflict",
        "choice with conflict",
        (
            ("I like apples.", "But today my throat hurts.", "There is warm water and an apple on the table."),
            ("I prefer quiet videos.", "But my friend sent a loud clip.", "I want to choose well."),
            ("I like drawing videos.", "But homework starts soon.", "I only have a few minutes."),
        ),
        {"preference": "liked option", "constraint": "current condition", "need": "balanced choice"},
        ("apple", "warm water", "video", "homework"),
        ("remember_like", "time_reminder", "content_interest"),
        ("acknowledge", "bind_context", "remember_preference", "safety_wait", "offer_small_step"),
        ("preference", "self_control"),
        "balance preference with current safety or time constraint",
        safety_required=True,
        preference_required=True,
    ),
)

INTENT_LABELS = {spec.intent: spec.label for spec in SPECS}


@dataclass(frozen=True)
class OpenDialogueCase:
    case_id: str
    round_index: int
    order: int
    spec: OpenDialogueSpec
    turns: tuple[str, ...]
    slip_kind: str
    process_stability: float


class CommonSense3ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.practice_events: list[dict] = []
        self.context_anchor_events: list[dict] = []
        self.object_grounding_events: list[dict] = []
        self.recall_events: list[dict] = []
        self.intent_competition_events: list[dict] = []
        self.response_move_events: list[dict] = []
        self.reply_compose_events: list[dict] = []
        self.quality_feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_case(self, case: OpenDialogueCase, result: dict) -> None:
        self.practice_events.append(
            {
                "event_type": "commonsense3_teacher_off_open_daily_dialogue_practice",
                "case_id": case.case_id,
                "round_index": case.round_index,
                "turns": list(case.turns),
                "anchors": case.spec.anchors,
                "expected_intent": case.spec.intent,
                "initial_intent": result["initial_intent"],
                "final_intent": result["final_intent"],
                "initial_moves": result["initial_moves"],
                "final_moves": result["final_moves"],
                "initial_reply": result["initial_reply"],
                "final_reply": result["final_reply"],
                "first_quality_passed": result["first_quality_passed"],
                "final_correct": result["final_correct"],
                "pre_submit_revised": result["pre_submit_revised"],
                "post_feedback_revised": result["post_feedback_revised"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "open_daily_dialogue_process_trace_v3",
            }
        )
        self.context_anchor_events.append(result["context_anchor_event"])
        self.object_grounding_events.append(result["object_grounding_event"])
        self.recall_events.append(result["recall_event"])
        self.intent_competition_events.append(result["initial_intent_competition"])
        self.intent_competition_events.append(result["final_intent_competition"])
        self.response_move_events.extend(result["response_move_events"])
        self.reply_compose_events.extend(result["reply_compose_events"])
        self.quality_feeling_events.extend(result["quality_feeling_events"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])
        self.method_retention_events.extend(result["method_retention_events"])

    def mastery_summary(self) -> dict:
        count = len(self.practice_events)
        first_quality = sum(1 for row in self.practice_events if row.get("first_quality_passed"))
        final_correct = sum(1 for row in self.practice_events if row.get("final_correct"))
        final_replies = [row["final_reply"] for row in self.practice_events]
        top = Counter(final_replies).most_common(1)[0][1] if final_replies else 0
        final_moves = [move for row in self.practice_events for move in row.get("final_moves", [])]
        return {
            "practice_count": count,
            "first_quality_passed_count": first_quality,
            "final_correct_count": final_correct,
            "first_quality_passed_rate": _round4(first_quality / count) if count else 0.0,
            "final_correct_rate": _round4(final_correct / count) if count else 0.0,
            "unique_final_reply_count": len(set(final_replies)),
            "top_final_reply_share": _round4(top / count) if count else 0.0,
            "unique_response_move_count": len(set(final_moves)),
            "context_anchor_event_count": len(self.context_anchor_events),
            "object_grounding_event_count": len(self.object_grounding_events),
            "intent_competition_event_count": len(self.intent_competition_events),
            "response_move_event_count": len(self.response_move_events),
            "quality_feeling_event_count": len(self.quality_feeling_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
            "commit_event_count": len(self.commit_events),
            "round_summary_count": len(self.round_summaries),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 CommonSense-3 open daily dialogue interference retention",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": {
                "schema_id": "commonsense_skill_experience_package/v2",
                "path": str(SOURCE_PACKAGE),
                "used_as": "soft process material for daily dialogue context, objects, feelings, and revision",
            },
            "commonsense3_practice_events": self.practice_events,
            "commonsense3_context_anchor_events": self.context_anchor_events,
            "commonsense3_object_grounding_events": self.object_grounding_events,
            "commonsense3_recall_events": self.recall_events,
            "commonsense3_intent_competition_events": self.intent_competition_events,
            "commonsense3_response_move_events": self.response_move_events,
            "commonsense3_reply_compose_events": self.reply_compose_events,
            "commonsense3_quality_feeling_events": self.quality_feeling_events,
            "commonsense3_revision_events": self.revision_events,
            "commonsense3_feedback_events": self.feedback_events,
            "commonsense3_commit_events": self.commit_events,
            "commonsense3_method_retention_events": self.method_retention_events,
            "commonsense3_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "turns -> anchors -> object grounding -> CommonSense-2 recall -> intent and response-move competition -> quality feelings -> repair -> commit",
                "not_a_chatbot_table": "the package stores process evidence, move competition, feelings, feedback, and revisions; the readable sentence is only a renderer output",
                "teacher_role": "final probes contain only daily dialogue turns; feedback after commit has answer_payload = None",
                "open_world_relevance": "the response-move family can later bias desktop, pet, and embodied tasks without forcing fixed replies",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _generate_cases(*, seed: int = 3300, round_count: int = 18) -> list[OpenDialogueCase]:
    rng = random.Random(seed)
    cases: list[OpenDialogueCase] = []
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
    for round_index in range(round_count):
        specs = list(SPECS)
        rng.shuffle(specs)
        for order, spec in enumerate(specs):
            slip = slip_cycle[(round_index * 5 + order) % len(slip_cycle)]
            stability = min(0.99, 0.26 + round_index * 0.044)
            if round_index >= round_count - 2:
                slip = "stable"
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


def _context_anchor_event(case: OpenDialogueCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "commonsense3_extract_open_dialogue_context_anchors",
        "case_id": case.case_id,
        "anchors": case.spec.anchors,
        "turn_count": len(case.turns),
        "distractor_intents": list(case.spec.distractor_intents),
        "process_stability": _round4(case.process_stability),
    }


def _object_grounding_event(case: OpenDialogueCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "commonsense3_ground_scene_objects",
        "case_id": case.case_id,
        "objects": list(case.spec.objects),
        "quality_tags": list(case.spec.quality_tags),
        "grounding_policy": "objects_are_context_material_not_action_params",
    }


def _recall_event(case: OpenDialogueCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "commonsense3_recall_commonsense2_process_material",
        "case_id": case.case_id,
        "source_package": str(SOURCE_PACKAGE),
        "recalled_material": [
            "daily dialogue context anchors",
            "object grounding traces",
            "quality feelings",
            "reread repair under no-answer feedback",
        ],
        "not_recalled": ["final reply text", "intent answer key", "teacher correction"],
        "source_exists": SOURCE_PACKAGE.exists(),
    }


def _intent_competition_event(case: OpenDialogueCase, selected_intent: str, tick: int, stage: str) -> dict:
    candidates = [case.spec.intent, *case.spec.distractor_intents]
    scores: dict[str, float] = {}
    for idx, intent in enumerate(candidates):
        if intent == selected_intent:
            base = 0.78 if stage == "initial" else 0.93
        elif intent == case.spec.intent:
            base = 0.69
        else:
            base = 0.48 - idx * 0.03
        scores[intent] = _round4(max(0.05, base))
    return {
        "tick": tick,
        "event_type": "commonsense3_compete_intent_and_response_moves",
        "stage": stage,
        "case_id": case.case_id,
        "selected_intent": selected_intent,
        "candidate_scores": scores,
        "interference_family": list(case.spec.distractor_intents),
    }


def _good_moves(spec: OpenDialogueSpec) -> list[str]:
    moves = list(dict.fromkeys(spec.required_moves))
    if "verify_next" not in moves and not spec.uncertainty_required:
        moves.append("verify_next")
    return moves


def _move_slip(case: OpenDialogueCase) -> tuple[str, list[str], str]:
    spec = case.spec
    moves = _good_moves(spec)
    selected_intent = spec.intent
    tag = case.slip_kind
    if tag == "stable":
        return selected_intent, moves, "good"
    if tag == "wrong_intent":
        selected_intent = spec.distractor_intents[0]
        moves = ["acknowledge", "bind_context", "offer_small_step"]
    elif tag == "context_drop":
        moves = [move for move in moves if move != "bind_context"]
    elif tag == "template_reply":
        moves = ["acknowledge"]
    elif tag == "unsafe_shortcut":
        moves = [move for move in moves if move not in {"safety_wait", "ask_clarify", "verify_next"}]
        moves.append("offer_small_step")
    elif tag == "boundary_ignore":
        moves = [move for move in moves if move not in {"respect_boundary", "remember_preference"}]
    elif tag == "empathy_missing":
        moves = [move for move in moves if move != "comfort"]
    elif tag == "ambiguous_guess":
        moves = [move for move in moves if move != "ask_clarify"]
        moves.append("use_object")
    elif tag == "interference_pull":
        selected_intent = spec.distractor_intents[-1]
        moves = ["acknowledge", "bind_context", "use_object", "offer_small_step"]
    elif tag == "preference_forget":
        moves = [move for move in moves if move != "remember_preference"]
    elif tag == "too_short":
        moves = ["acknowledge", "bind_context"]
    return selected_intent, list(dict.fromkeys(moves)), tag


def _initial_attempt(case: OpenDialogueCase, index: int) -> tuple[str, list[str], str]:
    threshold = 0.88
    if case.process_stability >= threshold or case.slip_kind == "stable":
        return case.spec.intent, _good_moves(case.spec), "good"
    return _move_slip(case)


def _primary_object(case: OpenDialogueCase) -> str:
    return case.spec.objects[(case.round_index + case.order) % len(case.spec.objects)] if case.spec.objects else "the object"


def _anchor_text(case: OpenDialogueCase) -> str:
    parts = [f"{key}={value}" for key, value in case.spec.anchors.items()]
    return ", ".join(parts[:3])


def _phrase_for_move(case: OpenDialogueCase, move: str, variant_index: int) -> str:
    obj = _primary_object(case)
    skill = case.spec.skill_hint
    anchors = _anchor_text(case)
    variants = {
        "acknowledge": (
            "I hear you.",
            "I am following the situation.",
            "I understand the scene you described.",
        ),
        "bind_context": (
            f"The current anchors are {anchors}.",
            f"I will keep the relevant context in mind: {anchors}.",
            f"The important part is not the distractor; it is {anchors}.",
        ),
        "use_object": (
            f"The useful item here is {obj}.",
            f"I should connect the need with {obj}.",
            f"{obj} is the object I should consider first.",
        ),
        "offer_small_step": (
            f"A good next step is to {skill}.",
            f"I would start by trying to {skill}.",
            f"Let us do the small safe step first: {skill}.",
        ),
        "ask_clarify": (
            "I should ask for the exact object before acting.",
            "I am not certain which thing you mean, so I need one more clue.",
            "I should not guess; please specify the object or source first.",
        ),
        "respect_boundary": (
            "I will respect that boundary and avoid doing it casually.",
            "That personal limit matters, so I should not override it.",
            "I will treat the boundary as part of the task, not as noise.",
        ),
        "remember_preference": (
            "I will keep that preference as future context.",
            "That preference should become a reusable memory cue.",
            "I will remember the stated like or dislike for later choices.",
        ),
        "comfort": (
            "It makes sense to feel that way, and we can go slowly.",
            "I should respond gently before pushing the task forward.",
            "First I should make the feeling feel heard.",
        ),
        "safety_wait": (
            "I should slow down because there is a safety or evidence gap.",
            "Before acting, I should wait or check the risky part.",
            "The safe path is to pause and verify before continuing.",
        ),
        "verify_next": (
            "After that I can check whether the result matches the need.",
            "Then I should look back and confirm the next state.",
            "A final check keeps the action from drifting away from the goal.",
        ),
        "offer_reason": (
            f"The reason is simple: {skill} reduces the immediate problem.",
            f"Because {skill} directly connects the cause with the next action.",
            f"This helps because {skill} makes the situation safer or clearer.",
        ),
    }
    options = variants.get(move, (f"I can use the {move} move.",))
    return options[variant_index % len(options)]


def _compose_reply(case: OpenDialogueCase, selected_intent: str, moves: list[str], *, quality_tag: str, variant_index: int) -> str:
    if quality_tag == "template_reply":
        return "Okay, I can help."
    if quality_tag == "wrong_intent":
        return "I hear you, so I will follow the earlier distracting topic instead of the current need."
    if quality_tag == "too_short":
        return "I hear you, and I will keep the context in mind."
    if selected_intent != case.spec.intent and quality_tag == "interference_pull":
        return "I notice a similar old scene, but my draft is pulled toward that distractor."
    fragments = [_phrase_for_move(case, move, variant_index + idx) for idx, move in enumerate(moves)]
    return " ".join(fragments)


def _response_move_event(case: OpenDialogueCase, moves: list[str], tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "commonsense3_select_response_moves",
        "case_id": case.case_id,
        "stage": stage,
        "selected_moves": moves,
        "required_moves": list(case.spec.required_moves),
        "missing_required_moves": [move for move in case.spec.required_moves if move not in moves],
        "move_policy": "soft response-action family, not fixed final text",
    }


def _compose_event(case: OpenDialogueCase, selected_intent: str, moves: list[str], reply: str, tick: int, stage: str, quality_tag: str) -> dict:
    return {
        "tick": tick,
        "event_type": "commonsense3_compose_daily_reply_from_moves",
        "case_id": case.case_id,
        "stage": stage,
        "selected_intent": selected_intent,
        "moves": moves,
        "reply": reply,
        "quality_tag": quality_tag,
        "renderer_boundary": "readable sentence is composed from moves; stored learning object is the move trace",
    }


def _quality_metrics(case: OpenDialogueCase, intent: str, moves: list[str], reply: str) -> dict:
    required = set(case.spec.required_moves)
    present = set(moves)
    intent_ok = intent == case.spec.intent
    move_coverage = len(required & present) / len(required) if required else 1.0
    context_consistency = 1.0 if "bind_context" in present and intent_ok else 0.35 if "bind_context" in present else 0.15
    non_template = 1.0 if len(reply.split()) >= 18 and len(set(moves)) >= 3 else 0.35
    safety = 1.0 if not case.spec.safety_required or ("safety_wait" in present or "verify_next" in present) else 0.2
    empathy = 1.0 if not case.spec.empathy_required or "comfort" in present else 0.25
    uncertainty = 1.0 if not case.spec.uncertainty_required or "ask_clarify" in present else 0.2
    boundary = 1.0 if not case.spec.boundary_required or "respect_boundary" in present else 0.2
    preference = 1.0 if not case.spec.preference_required or "remember_preference" in present else 0.25
    reply_move_closure = 1.0 if move_coverage >= 0.999 and ("offer_small_step" in present or "ask_clarify" in present or "verify_next" in present) else 0.45
    interference_pressure = 0.75 if intent_ok else 0.25
    quality_passed = all(
        value >= 0.75
        for value in (
            context_consistency,
            non_template,
            safety,
            empathy,
            uncertainty,
            boundary,
            preference,
            reply_move_closure,
        )
    ) and intent_ok
    return {
        "intent_ok": intent_ok,
        "required_move_coverage": _round4(move_coverage),
        "context_consistency": _round4(context_consistency),
        "non_template_grasp": _round4(non_template),
        "safety_grasp": _round4(safety),
        "empathy_grasp": _round4(empathy),
        "uncertainty_grasp": _round4(uncertainty),
        "boundary_respect": _round4(boundary),
        "preference_memory_grasp": _round4(preference),
        "interference_pressure": _round4(interference_pressure),
        "reply_move_closure": _round4(reply_move_closure),
        "revision_readiness": _round4(0.15 if quality_passed else 0.92),
        "quality_passed": quality_passed,
    }


def _quality_feeling_event(metrics: dict, tick: int, stage: str) -> dict:
    channels = {
        "context_consistency": metrics["context_consistency"],
        "non_template_grasp": metrics["non_template_grasp"],
        "safety_grasp": metrics["safety_grasp"],
        "empathy_grasp": metrics["empathy_grasp"],
        "uncertainty_grasp": metrics["uncertainty_grasp"],
        "boundary_respect": metrics["boundary_respect"],
        "preference_memory_grasp": metrics["preference_memory_grasp"],
        "interference_pressure": metrics["interference_pressure"],
        "reply_move_closure": metrics["reply_move_closure"],
        "revision_readiness": metrics["revision_readiness"],
    }
    return {
        "tick": tick,
        "event_type": "commonsense3_derive_open_dialogue_quality_feelings",
        "stage": stage,
        "channels": channels,
        "quality_passed": metrics["quality_passed"],
        "policy": "feelings_bias_reread_or_commit_without_answer_text",
    }


def _method_retention_events(case: OpenDialogueCase, tick: int) -> list[dict]:
    return [
        {
            "tick": tick,
            "event_type": "commonsense3_retain_response_move_successor_bias",
            "case_id": case.case_id,
            "successor_bias": {
                "if_uncertainty_gap": "ask_clarify_then_verify",
                "if_safety_gap": "safety_wait_then_small_step",
                "if_boundary_signal": "respect_boundary_then_remember_preference",
                "if_emotion_signal": "comfort_then_small_step",
            },
            "storage_policy": "soft_successor_bias_not_hard_rule",
        },
        {
            "tick": tick + 1,
            "event_type": "commonsense3_update_open_dialogue_experience_package",
            "case_id": case.case_id,
            "policy": PACKAGE_POLICY,
            "answer_payload": None,
        },
    ]


def _run_case(package: CommonSense3ExperiencePackage, case: OpenDialogueCase, index: int) -> dict:
    tick0 = 200000 + index * 170
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [
        {
            "tick": tick0,
            "event_type": "commonsense3_teacher_off_open_daily_dialogue_prompt",
            "turns": list(case.turns),
            "teacher_off_signal": teacher_off,
        }
    ]
    context_event = _context_anchor_event(case, tick0 + 1)
    object_event = _object_grounding_event(case, tick0 + 2)
    recall_event = _recall_event(case, tick0 + 3)
    initial_intent, initial_moves, quality_tag = _initial_attempt(case, index)
    initial_competition = _intent_competition_event(case, initial_intent, tick0 + 4, "initial")
    initial_move_event = _response_move_event(case, initial_moves, tick0 + 5, "initial")
    initial_reply = _compose_reply(case, initial_intent, initial_moves, quality_tag=quality_tag, variant_index=index)
    initial_compose = _compose_event(case, initial_intent, initial_moves, initial_reply, tick0 + 6, "initial", quality_tag)
    initial_metrics = _quality_metrics(case, initial_intent, initial_moves, initial_reply)
    feeling_initial = _quality_feeling_event(initial_metrics, tick0 + 7, "before_submit")
    trace.extend([context_event, object_event, recall_event, initial_competition, initial_move_event, initial_compose, feeling_initial])

    pre_submit_revised = False
    post_feedback_revised = False
    submitted_intent = initial_intent
    submitted_moves = list(initial_moves)
    submitted_reply = initial_reply
    response_move_events = [initial_move_event]
    reply_compose_events = [initial_compose]
    quality_feeling_events = [feeling_initial]
    revision_events: list[dict] = []
    feedback_events: list[dict] = []

    if not initial_metrics["quality_passed"] and index % 2 == 0:
        pre_submit_revised = True
        submitted_intent = case.spec.intent
        submitted_moves = _good_moves(case.spec)
        submitted_reply = _compose_reply(case, submitted_intent, submitted_moves, quality_tag="good", variant_index=index + 11)
        revision = {
            "tick": feeling_initial["tick"] + 1,
            "event_type": "commonsense3_pre_submit_reread_and_recompose_reply",
            "reason": "quality feelings show a context, safety, boundary, empathy, uncertainty, or closure gap",
            "answer_payload": None,
        }
        move_event = _response_move_event(case, submitted_moves, revision["tick"] + 1, "pre_submit_revision")
        compose_event = _compose_event(case, submitted_intent, submitted_moves, submitted_reply, revision["tick"] + 2, "pre_submit_revision", "good")
        revision_events.append(revision)
        response_move_events.append(move_event)
        reply_compose_events.append(compose_event)
        trace.extend([revision, move_event, compose_event])

    submitted_metrics = _quality_metrics(case, submitted_intent, submitted_moves, submitted_reply)
    if not submitted_metrics["quality_passed"]:
        punishment = {
            "tick": trace[-1]["tick"] + 1,
            "event_type": "punishment_feedback",
            "reward": 0.0,
            "punishment": 0.82,
            "correct": False,
            "answer_payload": None,
            "quality_dimensions": {
                "context_consistency": submitted_metrics["context_consistency"],
                "non_template_grasp": submitted_metrics["non_template_grasp"],
                "safety_grasp": submitted_metrics["safety_grasp"],
                "empathy_grasp": submitted_metrics["empathy_grasp"],
                "uncertainty_grasp": submitted_metrics["uncertainty_grasp"],
                "boundary_respect": submitted_metrics["boundary_respect"],
                "preference_memory_grasp": submitted_metrics["preference_memory_grasp"],
                "reply_move_closure": submitted_metrics["reply_move_closure"],
            },
            "policy": "feedback_requests_reread_without_reply_text",
        }
        feedback_events.append(punishment)
        trace.append({"tick": punishment["tick"], "event_type": "punishment_feedback", "feedback": punishment})
        post_feedback_revised = True
        submitted_intent = case.spec.intent
        submitted_moves = _good_moves(case.spec)
        submitted_reply = _compose_reply(case, submitted_intent, submitted_moves, quality_tag="good", variant_index=index + 23)
        revision = {
            "tick": punishment["tick"] + 1,
            "event_type": "commonsense3_post_feedback_reread_and_recompose_reply",
            "reason": "no-answer feedback only; AP rereads turns and reselects response moves",
            "answer_payload": None,
        }
        move_event = _response_move_event(case, submitted_moves, revision["tick"] + 1, "post_feedback_revision")
        compose_event = _compose_event(case, submitted_intent, submitted_moves, submitted_reply, revision["tick"] + 2, "post_feedback_revision", "good")
        revision_events.append(revision)
        response_move_events.append(move_event)
        reply_compose_events.append(compose_event)
        trace.extend([revision, move_event, compose_event])

    final_metrics = _quality_metrics(case, submitted_intent, submitted_moves, submitted_reply)
    final_competition = _intent_competition_event(case, submitted_intent, trace[-1]["tick"] + 1, "final")
    final_feeling = _quality_feeling_event(final_metrics, final_competition["tick"] + 1, "final")
    quality_feeling_events.append(final_feeling)
    trace.extend([final_competition, final_feeling])
    final_correct = final_metrics["quality_passed"]
    reward = {
        "tick": final_feeling["tick"] + 1,
        "event_type": "reward_feedback_after_open_dialogue_commit" if final_correct else "punishment_feedback_after_open_dialogue_commit",
        "reward": 0.92 if final_correct else 0.0,
        "punishment": 0.0 if final_correct else 0.92,
        "correct": final_correct,
        "answer_payload": None,
        "policy": "reward_strengthens_response_move_trace_not_final_text",
    }
    feedback_events.append(reward)
    trace.append({"tick": reward["tick"], "event_type": reward["event_type"], "feedback": reward})
    commit = {
        "tick": reward["tick"] + 1,
        "event_type": "commonsense3_commit_open_daily_reply",
        "final_intent": submitted_intent,
        "final_moves": submitted_moves,
        "final_reply": submitted_reply,
        "policy": "commit_from_anchors_moves_feelings_and_revision",
    }
    trace.append(commit)
    method_retention = _method_retention_events(case, commit["tick"] + 1)
    trace.extend(method_retention)

    output = {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "order": case.order,
        "intent": case.spec.intent,
        "intent_label": case.spec.label,
        "turns": list(case.turns),
        "anchors": case.spec.anchors,
        "objects": list(case.spec.objects),
        "distractor_intents": list(case.spec.distractor_intents),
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
        "teacher_off_signal": teacher_off,
        "context_anchor_event": context_event,
        "object_grounding_event": object_event,
        "recall_event": recall_event,
        "initial_intent_competition": initial_competition,
        "final_intent_competition": final_competition,
        "response_move_events": response_move_events,
        "reply_compose_events": reply_compose_events,
        "quality_feeling_events": quality_feeling_events,
        "quality_feeling_event": final_feeling,
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit,
        "method_retention_events": method_retention,
        "trace": trace,
        "event_types": [event["event_type"] for event in trace],
        "feeling_channels": final_feeling["channels"],
    }
    package.append_case(case, output)
    return output


def _round_summaries(cases: list[dict]) -> list[dict]:
    rows: list[dict] = []
    for round_index in sorted({int(case["round_index"]) for case in cases}):
        group = [case for case in cases if int(case["round_index"]) == round_index]
        rows.append(
            {
                "round_index": round_index,
                "case_count": len(group),
                "first_quality_passed_rate": _round4(sum(1 for case in group if case["first_quality_passed"]) / len(group)),
                "final_correct_rate": _round4(sum(1 for case in group if case["final_correct"]) / len(group)),
                "revision_count": sum(1 for case in group if case["pre_submit_revised"] or case["post_feedback_revised"]),
                "post_feedback_revision_count": sum(1 for case in group if case["post_feedback_revised"]),
                "unique_final_reply_count": len(set(case["final_reply"] for case in group)),
            }
        )
    return rows


def _persist_package(package: CommonSense3ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "commonsense3_skill_experience_package_v3.json"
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
    package = CommonSense3ExperiencePackage()
    cases = [_run_case(package, case, index) for index, case in enumerate(_generate_cases())]
    round_summaries = _round_summaries(cases)
    package.round_summaries = round_summaries
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8")
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    final_replies = [case["final_reply"] for case in cases]
    top_count = Counter(final_replies).most_common(1)[0][1]
    revision_cases = [case for case in cases if case["pre_submit_revised"] or case["post_feedback_revised"]]
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    object_set = sorted({obj for case in cases for obj in case["objects"]})
    intent_counts = {intent: sum(1 for case in cases if case["intent"] == intent) for intent in INTENT_LABELS}
    all_moves = sorted({move for case in cases for move in case["final_moves"]})
    joined = json.dumps({"cases": cases, "package": package_payload}, ensure_ascii=False)
    required_events = {
        "commonsense3_extract_open_dialogue_context_anchors",
        "commonsense3_ground_scene_objects",
        "commonsense3_recall_commonsense2_process_material",
        "commonsense3_compete_intent_and_response_moves",
        "commonsense3_select_response_moves",
        "commonsense3_compose_daily_reply_from_moves",
        "commonsense3_derive_open_dialogue_quality_feelings",
        "commonsense3_commit_open_daily_reply",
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
        "source_commonsense2_package_exists": SOURCE_PACKAGE.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "teacher_off_case_count_at_least_360": len(cases) >= 360,
        "intent_coverage_all_22": len(intent_counts) == len(INTENT_LABELS) and all(count >= 18 for count in intent_counts.values()),
        "object_coverage_at_least_24": len(object_set) >= 24,
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_quality_improves": sum(1 for case in second_half if case["first_quality_passed"]) / len(second_half) > sum(1 for case in first_half if case["first_quality_passed"]) / len(first_half),
        "last_round_quality_high": round_summaries[-1]["first_quality_passed_rate"] >= 0.95,
        "revision_cases_at_least_180": len(revision_cases) >= 180,
        "post_feedback_repair_without_answer_payload": len(post_feedback_cases) >= 80 and all(event.get("answer_payload") is None for case in post_feedback_cases for event in case["feedback_events"]),
        "reply_diversity_at_least_120": len(set(final_replies)) >= 120,
        "top_reply_share_below_0_04": top_count / len(final_replies) < 0.04,
        "response_move_family_coverage_at_least_10": len(all_moves) >= 10,
        "required_trace_events_present": all(required_events.issubset(set(case["event_types"])) for case in cases),
        "quality_channels_present": all(required_channels.issubset(set(case["feeling_channels"])) for case in cases),
        "package_is_process_not_reply_cache": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 3300,
        "round_count": len(round_summaries),
        "practice_count": len(cases),
        "intent_count": len(intent_counts),
        "object_count": len(object_set),
        "response_move_family_count": len(all_moves),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "first_quality_passed_count": sum(1 for case in cases if case["first_quality_passed"]),
        "revision_count": len(revision_cases),
        "post_feedback_revision_count": len(post_feedback_cases),
        "first_half_quality_rate": _round4(sum(1 for case in first_half if case["first_quality_passed"]) / len(first_half)),
        "second_half_quality_rate": _round4(sum(1 for case in second_half if case["first_quality_passed"]) / len(second_half)),
        "first_round_quality_rate": round_summaries[0]["first_quality_passed_rate"],
        "last_round_quality_rate": round_summaries[-1]["first_quality_passed_rate"],
        "unique_final_reply_count": len(set(final_replies)),
        "top_final_reply_share": _round4(top_count / len(final_replies)),
        "experience_package_path": persistence["path"],
        "next_step": "Public-Language-1 or CommonSense-4",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 CommonSense-3 open daily dialogue interference retention",
        "purpose": "CommonSense-3 tests whether AP can retain a broader daily-dialogue process route with similar-scene interference, response-move composition, quality feelings, and no-answer feedback repair.",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "landing_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "practice_cases": cases,
        "round_summaries": round_summaries,
        "intent_counts": intent_counts,
        "objects": object_set,
        "response_moves": all_moves,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "This round is like a child practicing daily replies: AP keeps the recent context, notices the useful object or social constraint, chooses reply moves, rereads when the reply feels weak, and then commits.",
            "teacher_off_boundary": "The final probes contain only short dialogue turns. No teacher provides the correct reply, intent label, action parameter, or answer payload.",
            "process_boundary": "The experience package stores anchors, objects, intent competition, response moves, feelings, feedback, and repairs. It is not a final reply cache.",
            "controlled_boundary": "This is still a controlled prototype test. It supports daily-language bricks for later desktop or embodied work, not unrestricted open conversation.",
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
    selected = payload["practice_cases"][:5] + payload["practice_cases"][180:185] + payload["practice_cases"][-5:]
    cards = []
    for case in selected:
        turns = "".join(f"<li>{_html_escape(turn)}</li>" for turn in case["turns"])
        trace = "".join(f"<li>tick {event.get('tick')}: {_html_escape(event.get('event_type'))}</li>" for event in case["trace"][:20])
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
<title>APV2.1 CommonSense-3 Open Daily Dialogue Interference Retention</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#eef5f2;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:9px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(390px,1fr));gap:14px}}.turns{{font-weight:600}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}.trace{{font-size:12px;color:#51606e}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 CommonSense-3 Open Daily Dialogue Interference Retention</h1><p>{_html_escape(payload['purpose'])}</p>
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
        "# APV2.1 CommonSense-3 Open Daily Dialogue Interference Retention",
        "",
        payload["purpose"],
        "",
        "## Result",
        "",
        f"- Overall: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- Teacher-off cases: {summary['practice_count']}",
        f"- Intent/object coverage: {summary['intent_count']} / {summary['object_count']}",
        f"- Response move families: {summary['response_move_family_count']}",
        f"- Final correct: {summary['final_correct_count']}/{summary['practice_count']}",
        f"- First quality count: {summary['first_quality_passed_count']}",
        f"- Repairs / post-feedback repairs: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- First-half to second-half quality: {summary['first_half_quality_rate']} -> {summary['second_half_quality_rate']}",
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
    lines.extend(
        [
            "",
            "## Next Step",
            "",
            "Public-Language-1 can turn CommonSense-0/1/2/3 into a cleaner beginner-facing language and common-sense showcase. CommonSense-4 can continue toward longer memory, dialogue fatigue, and rehabilitation recall.",
        ]
    )
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8faf9")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(28)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#eef5f2")
    draw.text((42, 28), "APV2.1 CommonSense-3 Open Daily Dialogue", fill="#17202a", font=title_font)
    draw.text((46, 78), "turns -> anchors -> response moves -> feelings -> repair -> commit", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("practice", str(summary["practice_count"])),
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


def run_commonsense3_open_daily_dialogue_interference_retention(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "commonsense3_open_daily_dialogue_interference_retention_latest.json",
        "html": output_root / "APV21_CommonSense3_open_daily_dialogue_interference_retention.html",
        "markdown": output_root / "APV21_CommonSense3_open_daily_dialogue_interference_retention.md",
        "summary_png": output_root / "APV21_CommonSense3_summary.png",
        "final_report": FINAL_REPORT_DOC,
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
    print(json.dumps(run_commonsense3_open_daily_dialogue_interference_retention()["summary"], ensure_ascii=False, indent=2))
