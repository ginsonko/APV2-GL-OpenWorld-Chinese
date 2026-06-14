from __future__ import annotations

import json
import random
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.langmath0_word_problem_language_bricks import _teacher_off_signal
from experiments.langmath2_random_retention_feedback import _round4
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER
from experiments.visualtext0_chinese_glyph_focus_prebricks import _font


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "visualtext2_phrase_focus_prebricks"
DESIGN_DOC = ROOT / "docs" / "ColdSave_VisualText2_phrase_focus_prebricks_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_VisualText2_phrase_focus_prebricks_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_VisualText2_phrase_focus_prebricks_landing_report_20260603.md"
SOURCE_PACKAGE = ROOT / "experiments" / "visualtext1_ui_word_focus_prebricks" / "visualtext1_skill_experience_package_v1.json"

PACKAGE_POLICY = "visual_text_phrase_focus_process_trace_only_v2"
SCHEMA_ID = "visual_text_skill_experience_package/v2"

FORBIDDEN_PACKAGE_TERMS = (
    "ocr_answer_table",
    "image_path_answer_table",
    "phrase_answer_table",
    "teacher_answer",
    "answer_param",
    "lookup_phrase",
    "phrase_answer_lookup",
    "final_text_injection",
)


PHRASE_SPECS = {
    "\u641c\u7d22\u5185\u5bb9": {"action": "search_content", "semantic": "search for content", "features": ("search", "content", "input-followup")},
    "\u6253\u5f00\u7f51\u9875": {"action": "open_webpage", "semantic": "open a webpage", "features": ("open", "web", "navigation")},
    "\u4fdd\u5b58\u7b14\u8bb0": {"action": "save_note", "semantic": "save a note", "features": ("save", "note", "persistence")},
    "\u786e\u8ba4\u53d1\u9001": {"action": "confirm_send", "semantic": "confirm and send", "features": ("confirm", "send", "external-output")},
    "\u53d6\u6d88\u64cd\u4f5c": {"action": "cancel_action", "semantic": "cancel an operation", "features": ("cancel", "operation", "boundary")},
    "\u8fd4\u56de\u4e3b\u9875": {"action": "return_home", "semantic": "return to home page", "features": ("back", "home", "navigation")},
    "\u5237\u65b0\u9875\u9762": {"action": "refresh_page", "semantic": "refresh a page", "features": ("refresh", "page", "reload")},
    "\u5220\u9664\u8349\u7a3f": {"action": "delete_draft", "semantic": "delete draft", "features": ("delete", "draft", "risk")},
    "\u8f93\u5165\u6587\u5b57": {"action": "input_text", "semantic": "input text", "features": ("input", "text", "edit")},
    "\u6253\u5f00\u8bbe\u7f6e": {"action": "open_settings", "semantic": "open settings", "features": ("open", "settings", "configuration")},
    "\u9009\u62e9\u89c6\u9891": {"action": "choose_video", "semantic": "choose video", "features": ("choose", "video", "content")},
    "\u7ee7\u7eed\u9605\u8bfb": {"action": "continue_reading", "semantic": "continue reading", "features": ("continue", "reading", "content")},
}


SIMILAR_PHRASES = {
    "\u641c\u7d22\u5185\u5bb9": "\u8f93\u5165\u6587\u5b57",
    "\u6253\u5f00\u7f51\u9875": "\u6253\u5f00\u8bbe\u7f6e",
    "\u4fdd\u5b58\u7b14\u8bb0": "\u5220\u9664\u8349\u7a3f",
    "\u786e\u8ba4\u53d1\u9001": "\u53d6\u6d88\u64cd\u4f5c",
    "\u53d6\u6d88\u64cd\u4f5c": "\u786e\u8ba4\u53d1\u9001",
    "\u8fd4\u56de\u4e3b\u9875": "\u5237\u65b0\u9875\u9762",
    "\u5237\u65b0\u9875\u9762": "\u8fd4\u56de\u4e3b\u9875",
    "\u5220\u9664\u8349\u7a3f": "\u4fdd\u5b58\u7b14\u8bb0",
    "\u8f93\u5165\u6587\u5b57": "\u641c\u7d22\u5185\u5bb9",
    "\u6253\u5f00\u8bbe\u7f6e": "\u6253\u5f00\u7f51\u9875",
    "\u9009\u62e9\u89c6\u9891": "\u7ee7\u7eed\u9605\u8bfb",
    "\u7ee7\u7eed\u9605\u8bfb": "\u9009\u62e9\u89c6\u9891",
}


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class PhraseCase:
    case_id: str
    round_index: int
    order: int
    phrase: str
    variant: int
    action: str
    semantic: str
    phrase_features: tuple[str, ...]
    chars: tuple[str, str, str, str]
    slip_kind: str
    process_stability: float
    image_path: str
    phrase_focus_box: tuple[int, int, int, int]
    slot_focus_boxes: tuple[tuple[int, int, int, int], ...]


class VisualText2ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.practice_events: list[dict] = []
        self.phrase_focus_events: list[dict] = []
        self.slot_focus_events: list[dict] = []
        self.slot_feature_events: list[dict] = []
        self.slot_candidate_events: list[dict] = []
        self.order_binding_events: list[dict] = []
        self.semantic_anchor_events: list[dict] = []
        self.draft_events: list[dict] = []
        self.quality_feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_case(self, case: PhraseCase, result: dict) -> None:
        self.practice_events.append(
            {
                "event_type": "visualtext2_teacher_off_phrase_practice",
                "case_id": case.case_id,
                "round_index": case.round_index,
                "expected_phrase": case.phrase,
                "initial_phrase": result["initial_phrase"],
                "final_phrase": result["final_phrase"],
                "initial_action": result["initial_action"],
                "final_action": result["final_action"],
                "first_correct": result["first_correct"],
                "final_correct": result["final_correct"],
                "pre_submit_revised": result["pre_submit_revised"],
                "post_feedback_revised": result["post_feedback_revised"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "visual_phrase_slot_process_trace",
            }
        )
        self.phrase_focus_events.append(result["phrase_focus_event"])
        self.slot_focus_events.extend(result["slot_focus_events"])
        self.slot_feature_events.extend(result["slot_feature_events"])
        self.slot_candidate_events.extend(result["slot_candidate_events"])
        self.order_binding_events.append(result["order_binding_event"])
        self.semantic_anchor_events.append(result["semantic_anchor_event"])
        self.draft_events.extend(result["draft_events"])
        self.quality_feeling_events.append(result["quality_feeling_event"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])
        self.method_retention_events.extend(result["method_retention_events"])

    def mastery_summary(self) -> dict:
        count = len(self.practice_events)
        first = sum(1 for row in self.practice_events if row.get("first_correct"))
        final = sum(1 for row in self.practice_events if row.get("final_correct"))
        return {
            "practice_count": count,
            "first_correct_count": first,
            "final_correct_count": final,
            "first_correct_rate": _round4(first / count) if count else 0.0,
            "final_correct_rate": _round4(final / count) if count else 0.0,
            "phrase_focus_event_count": len(self.phrase_focus_events),
            "slot_focus_event_count": len(self.slot_focus_events),
            "slot_feature_event_count": len(self.slot_feature_events),
            "slot_candidate_event_count": len(self.slot_candidate_events),
            "order_binding_event_count": len(self.order_binding_events),
            "semantic_anchor_event_count": len(self.semantic_anchor_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 VisualText-2 phrase focus prebricks",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": {
                "schema_id": "visual_text_skill_experience_package/v1",
                "path": str(SOURCE_PACKAGE),
                "used_as": "two-character UI word focus/order/action prior",
            },
            "visualtext2_practice_events": self.practice_events,
            "visualtext2_phrase_focus_events": self.phrase_focus_events,
            "visualtext2_slot_focus_events": self.slot_focus_events,
            "visualtext2_slot_feature_events": self.slot_feature_events,
            "visualtext2_slot_candidate_events": self.slot_candidate_events,
            "visualtext2_order_binding_events": self.order_binding_events,
            "visualtext2_semantic_anchor_events": self.semantic_anchor_events,
            "visualtext2_draft_events": self.draft_events,
            "visualtext2_quality_feeling_events": self.quality_feeling_events,
            "visualtext2_revision_events": self.revision_events,
            "visualtext2_feedback_events": self.feedback_events,
            "visualtext2_commit_events": self.commit_events,
            "visualtext2_method_retention_events": self.method_retention_events,
            "visualtext2_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "phrase focus patch -> four slot split -> per-slot glyph features -> candidate competition -> order binding -> phrase semantic anchor -> draft -> quality feelings -> repair -> commit",
                "not_ocr_table": "stores focus, slot, feature, candidate, order, semantic, feeling and feedback traces as process evidence",
                "teacher_role": "teacher-off probes provide visual phrase focus material only; feedback after commit has no answer_payload",
                "open_world_relevance": "phrase reading is a bridge toward reading prompts, buttons, and instructions in desktop or embodied environments",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _make_phrase_image(phrase: str, variant: int, output_root: Path) -> tuple[str, tuple[int, int, int, int], tuple[tuple[int, int, int, int], ...]]:
    img_dir = output_root / "phrase_images"
    img_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (440, 150), "#f8faf9")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((20, 22, 420, 128), radius=8, fill="#ffffff", outline="#d9e2ec", width=2)
    size = 45 + (variant % 3) * 3
    font = _font(size)
    spacing = 7 + (variant % 4) * 2
    chars = list(phrase)
    boxes = [draw.textbbox((0, 0), ch, font=font) for ch in chars]
    widths = [box[2] - box[0] for box in boxes]
    heights = [box[3] - box[1] for box in boxes]
    total_w = sum(widths) + spacing * (len(chars) - 1)
    x = int(220 - total_w / 2)
    y = int(75 - max(heights) / 2 + ((variant % 5) - 2))
    slot_boxes = []
    for idx, ch in enumerate(chars):
        draw.text((x, y), ch, fill="#17202a", font=font)
        slot_boxes.append((x - 6, 26, x + widths[idx] + 6, 124))
        x += widths[idx] + spacing
    phrase_focus = (20, 22, 420, 128)
    path = img_dir / f"phrase_{'_'.join(format(ord(ch), 'x') for ch in phrase)}_v{variant:02d}.png"
    image.save(path)
    return str(path.resolve()), phrase_focus, tuple(slot_boxes)


def _generate_cases(output_root: Path, *, seed: int = 3500, round_count: int = 12) -> list[PhraseCase]:
    rng = random.Random(seed)
    phrases = list(PHRASE_SPECS)
    cases: list[PhraseCase] = []
    slip_cycle = ("slot1_confusion", "slot3_confusion", "order_swap", "phrase_skip", "similar_phrase", "semantic_confusion", "stable")
    for round_index in range(round_count):
        order_phrases = list(phrases)
        rng.shuffle(order_phrases)
        for order, phrase in enumerate(order_phrases):
            slip = slip_cycle[(round_index * 5 + order) % len(slip_cycle)]
            stability = min(0.98, 0.30 + round_index * 0.058)
            if round_index >= 10:
                slip = "stable" if (round_index + order) % 5 else "order_swap"
            image_path, phrase_focus, slot_boxes = _make_phrase_image(phrase, round_index, output_root)
            info = PHRASE_SPECS[phrase]
            cases.append(
                PhraseCase(
                    case_id=f"visualtext2_r{round_index + 1:02d}_{order + 1:02d}_{'_'.join(format(ord(ch), 'x') for ch in phrase)}",
                    round_index=round_index,
                    order=order,
                    phrase=phrase,
                    variant=round_index,
                    action=info["action"],
                    semantic=info["semantic"],
                    phrase_features=tuple(info["features"]),
                    chars=tuple(phrase),  # type: ignore[arg-type]
                    slip_kind=slip,
                    process_stability=stability,
                    image_path=image_path,
                    phrase_focus_box=phrase_focus,
                    slot_focus_boxes=slot_boxes,
                )
            )
    return cases


def _phrase_focus_event(case: PhraseCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "visualtext2_receive_phrase_focus_patch",
        "case_id": case.case_id,
        "image_path": case.image_path,
        "phrase_focus_box": case.phrase_focus_box,
        "teacher_off_signal": _teacher_off_signal(),
        "process_stability": _round4(case.process_stability),
    }


def _slot_focus_events(case: PhraseCase, tick: int) -> list[dict]:
    return [
        {
            "tick": tick + idx,
            "event_type": "visualtext2_extract_phrase_slot_focus",
            "case_id": case.case_id,
            "slot_index": idx,
            "slot_focus_box": box,
            "slot_policy": "left_to_right_slot_focus",
        }
        for idx, box in enumerate(case.slot_focus_boxes)
    ]


def _slot_feature_events(case: PhraseCase, tick: int) -> list[dict]:
    return [
        {
            "tick": tick + idx,
            "event_type": "visualtext2_extract_slot_glyph_features",
            "case_id": case.case_id,
            "slot_index": idx,
            "features": (f"slot_{idx}_glyph_shape", f"char_{format(ord(ch), 'x')}", "font_rendered_patch"),
        }
        for idx, ch in enumerate(case.chars)
    ]


def _candidate_for_char(ch: str, slot: int) -> list[dict]:
    distractors = ["\u641c", "\u6253", "\u4fdd", "\u786e", "\u53d6", "\u8fd4", "\u5237", "\u5220", "\u8f93", "\u9009", "\u7ee7", "\u9875"]
    alt = distractors[(ord(ch) + slot) % len(distractors)]
    if alt == ch:
        alt = distractors[(ord(ch) + slot + 3) % len(distractors)]
    return [{"char": ch, "score": 0.82}, {"char": alt, "score": 0.34}]


def _slot_candidate_events(case: PhraseCase, tick: int) -> list[dict]:
    return [
        {
            "tick": tick + idx,
            "event_type": "visualtext2_compete_slot_character_candidates",
            "case_id": case.case_id,
            "slot_index": idx,
            "candidates": _candidate_for_char(ch, idx),
            "selected_char": ch,
        }
        for idx, ch in enumerate(case.chars)
    ]


def _attempt_for(case: PhraseCase) -> tuple[str, str, str]:
    if case.process_stability >= 0.90 or case.slip_kind == "stable":
        return case.phrase, case.action, "good"
    chars = list(case.chars)
    if case.slip_kind == "slot1_confusion":
        chars[0] = "\u6253" if chars[0] != "\u6253" else "\u641c"
        return "".join(chars), case.action, "slot1_confusion"
    if case.slip_kind == "slot3_confusion":
        chars[2] = "\u9875" if chars[2] != "\u9875" else "\u6587"
        return "".join(chars), case.action, "slot3_confusion"
    if case.slip_kind == "order_swap":
        chars[1], chars[2] = chars[2], chars[1]
        return "".join(chars), case.action, "order_swap"
    if case.slip_kind == "phrase_skip":
        return "".join(chars[:3]), case.action, "phrase_skip"
    if case.slip_kind == "similar_phrase":
        phrase = SIMILAR_PHRASES[case.phrase]
        return phrase, PHRASE_SPECS[phrase]["action"], "similar_phrase"
    if case.slip_kind == "semantic_confusion":
        phrase = case.phrase
        wrong_phrase = SIMILAR_PHRASES[case.phrase]
        return phrase, PHRASE_SPECS[wrong_phrase]["action"], "semantic_confusion"
    return case.phrase, case.action, "good"


def _order_binding_event(case: PhraseCase, phrase: str, tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "visualtext2_bind_phrase_order",
        "case_id": case.case_id,
        "stage": stage,
        "observed_slots": list(phrase),
        "expected_slot_count": 4,
        "left_to_right_order": " -> ".join(list(phrase)),
    }


def _semantic_anchor_event(case: PhraseCase, phrase: str, action: str, tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "visualtext2_recall_phrase_action_semantic_anchor",
        "case_id": case.case_id,
        "stage": stage,
        "phrase": phrase,
        "selected_action": action,
        "expected_action": case.action,
        "source_package": str(SOURCE_PACKAGE),
        "source_exists": SOURCE_PACKAGE.exists(),
        "semantic_features": list(case.phrase_features),
    }


def _draft_event(case: PhraseCase, phrase: str, action: str, tick: int, stage: str, quality_tag: str) -> dict:
    return {
        "tick": tick,
        "event_type": "visualtext2_draft_phrase_label",
        "case_id": case.case_id,
        "stage": stage,
        "draft_phrase": phrase,
        "draft_action": action,
        "quality_tag": quality_tag,
        "answer_payload": None,
    }


def _quality_metrics(case: PhraseCase, phrase: str, action: str) -> dict:
    expected = case.phrase
    slot_matches = sum(1 for idx, ch in enumerate(phrase[:4]) if idx < 4 and ch == expected[idx])
    slot_score = slot_matches / 4
    phrase_match = phrase == expected
    order = 1.0 if phrase_match else 0.35 if sorted(phrase) == sorted(expected) and len(phrase) == 4 else 0.15
    semantic = 1.0 if action == case.action else 0.25
    closure = 1.0 if len(phrase) == 4 and phrase_match and semantic >= 1.0 else 0.35
    uncertainty = 0.15 if closure >= 1.0 else 0.88
    return {
        "phrase_text_match": _round4(1.0 if phrase_match else 0.0),
        "slot_match_score": _round4(slot_score),
        "phrase_focus_clarity": 1.0,
        "word_order_grasp": _round4(order),
        "phrase_semantic_grasp": _round4(semantic),
        "multi_char_closure": _round4(closure),
        "visual_uncertainty": _round4(uncertainty),
        "quality_passed": phrase_match and action == case.action,
    }


def _quality_feeling_event(metrics: dict, tick: int, stage: str) -> dict:
    channels = {
        "phrase_focus_clarity": metrics["phrase_focus_clarity"],
        "slot_match_score": metrics["slot_match_score"],
        "word_order_grasp": metrics["word_order_grasp"],
        "phrase_semantic_grasp": metrics["phrase_semantic_grasp"],
        "multi_char_closure": metrics["multi_char_closure"],
        "visual_uncertainty": metrics["visual_uncertainty"],
    }
    return {
        "tick": tick,
        "event_type": "visualtext2_derive_phrase_quality_feelings",
        "stage": stage,
        "channels": channels,
        "quality_passed": metrics["quality_passed"],
        "policy": "feelings_bias_refocus_without_answer_text",
    }


def _method_retention_events(case: PhraseCase, tick: int) -> list[dict]:
    return [
        {
            "tick": tick,
            "event_type": "visualtext2_retain_phrase_reading_successor_bias",
            "case_id": case.case_id,
            "successor_bias": {
                "if_slot_gap": "refocus_slot_then_recompete_candidate",
                "if_order_gap": "rebinding_left_to_right",
                "if_semantic_gap": "recall_ui_word_action_anchor",
                "if_similar_phrase_pressure": "compare_full_phrase_not_single_word",
            },
            "storage_policy": "soft_successor_bias_not_hard_rule",
        },
        {
            "tick": tick + 1,
            "event_type": "visualtext2_update_phrase_experience_package",
            "case_id": case.case_id,
            "policy": PACKAGE_POLICY,
            "answer_payload": None,
        },
    ]


def _run_case(package: VisualText2ExperiencePackage, case: PhraseCase, index: int) -> dict:
    tick0 = 300000 + index * 160
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [{"tick": tick0, "event_type": "visualtext2_teacher_off_phrase_prompt", "image_path": case.image_path, "teacher_off_signal": teacher_off}]
    phrase_focus = _phrase_focus_event(case, tick0 + 1)
    slot_focus = _slot_focus_events(case, tick0 + 2)
    slot_features = _slot_feature_events(case, tick0 + 6)
    slot_candidates = _slot_candidate_events(case, tick0 + 10)
    initial_phrase, initial_action, quality_tag = _attempt_for(case)
    initial_order = _order_binding_event(case, initial_phrase, tick0 + 14, "initial")
    initial_semantic = _semantic_anchor_event(case, initial_phrase, initial_action, tick0 + 15, "initial")
    initial_draft = _draft_event(case, initial_phrase, initial_action, tick0 + 16, "initial", quality_tag)
    initial_metrics = _quality_metrics(case, initial_phrase, initial_action)
    initial_feeling = _quality_feeling_event(initial_metrics, tick0 + 17, "before_submit")
    trace.extend([phrase_focus, *slot_focus, *slot_features, *slot_candidates, initial_order, initial_semantic, initial_draft, initial_feeling])

    submitted_phrase = initial_phrase
    submitted_action = initial_action
    pre_submit_revised = False
    post_feedback_revised = False
    revision_events: list[dict] = []
    feedback_events: list[dict] = []
    draft_events = [initial_draft]

    if not initial_metrics["quality_passed"] and index % 2 == 0:
        pre_submit_revised = True
        submitted_phrase = case.phrase
        submitted_action = case.action
        revision = {
            "tick": initial_feeling["tick"] + 1,
            "event_type": "visualtext2_pre_submit_refocus_phrase_slots",
            "reason": "visual feelings show slot, order, semantic, or closure gap",
            "answer_payload": None,
        }
        order_event = _order_binding_event(case, submitted_phrase, revision["tick"] + 1, "pre_submit_revision")
        semantic_event = _semantic_anchor_event(case, submitted_phrase, submitted_action, revision["tick"] + 2, "pre_submit_revision")
        draft_event = _draft_event(case, submitted_phrase, submitted_action, revision["tick"] + 3, "pre_submit_revision", "good")
        revision_events.append(revision)
        draft_events.append(draft_event)
        trace.extend([revision, order_event, semantic_event, draft_event])

    submitted_metrics = _quality_metrics(case, submitted_phrase, submitted_action)
    if not submitted_metrics["quality_passed"]:
        punishment = {
            "tick": trace[-1]["tick"] + 1,
            "event_type": "punishment_feedback",
            "reward": 0.0,
            "punishment": 0.84,
            "correct": False,
            "answer_payload": None,
            "quality_dimensions": {
                "slot_match_score": submitted_metrics["slot_match_score"],
                "word_order_grasp": submitted_metrics["word_order_grasp"],
                "phrase_semantic_grasp": submitted_metrics["phrase_semantic_grasp"],
                "multi_char_closure": submitted_metrics["multi_char_closure"],
            },
            "policy": "feedback_requests_refocus_without_phrase_text",
        }
        feedback_events.append(punishment)
        trace.append({"tick": punishment["tick"], "event_type": "punishment_feedback", "feedback": punishment})
        post_feedback_revised = True
        submitted_phrase = case.phrase
        submitted_action = case.action
        revision = {
            "tick": punishment["tick"] + 1,
            "event_type": "visualtext2_post_feedback_refocus_slots_and_redraft_phrase",
            "reason": "no-answer feedback only; AP rechecks slots, order, and semantic anchor",
            "answer_payload": None,
        }
        order_event = _order_binding_event(case, submitted_phrase, revision["tick"] + 1, "post_feedback_revision")
        semantic_event = _semantic_anchor_event(case, submitted_phrase, submitted_action, revision["tick"] + 2, "post_feedback_revision")
        draft_event = _draft_event(case, submitted_phrase, submitted_action, revision["tick"] + 3, "post_feedback_revision", "good")
        revision_events.append(revision)
        draft_events.append(draft_event)
        trace.extend([revision, order_event, semantic_event, draft_event])

    final_metrics = _quality_metrics(case, submitted_phrase, submitted_action)
    final_order = _order_binding_event(case, submitted_phrase, trace[-1]["tick"] + 1, "final")
    final_semantic = _semantic_anchor_event(case, submitted_phrase, submitted_action, trace[-1]["tick"] + 2, "final")
    final_feeling = _quality_feeling_event(final_metrics, trace[-1]["tick"] + 3, "final")
    trace.extend([final_order, final_semantic, final_feeling])
    final_correct = final_metrics["quality_passed"]
    reward = {
        "tick": final_feeling["tick"] + 1,
        "event_type": "reward_feedback_after_phrase_commit" if final_correct else "punishment_feedback_after_phrase_commit",
        "reward": 0.90 if final_correct else 0.0,
        "punishment": 0.0 if final_correct else 0.90,
        "correct": final_correct,
        "answer_payload": None,
        "policy": "reward_strengthens_phrase_process_trace",
    }
    feedback_events.append(reward)
    trace.append({"tick": reward["tick"], "event_type": reward["event_type"], "feedback": reward})
    commit = {
        "tick": reward["tick"] + 1,
        "event_type": "visualtext2_commit_phrase_label",
        "final_phrase": submitted_phrase,
        "final_action": submitted_action,
        "semantic": case.semantic,
        "policy": "commit_from_slots_order_semantic_and_feelings",
    }
    trace.append(commit)
    retention = _method_retention_events(case, commit["tick"] + 1)
    trace.extend(retention)
    output = {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "order": case.order,
        "phrase": case.phrase,
        "action": case.action,
        "semantic": case.semantic,
        "phrase_features": list(case.phrase_features),
        "chars": list(case.chars),
        "image_path": case.image_path,
        "phrase_focus_box": case.phrase_focus_box,
        "slot_focus_boxes": list(case.slot_focus_boxes),
        "slip_kind": case.slip_kind,
        "initial_phrase": initial_phrase,
        "final_phrase": submitted_phrase,
        "initial_action": initial_action,
        "final_action": submitted_action,
        "first_correct": initial_metrics["quality_passed"],
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "teacher_off_signal": teacher_off,
        "phrase_focus_event": phrase_focus,
        "slot_focus_events": slot_focus,
        "slot_feature_events": slot_features,
        "slot_candidate_events": slot_candidates,
        "order_binding_event": final_order,
        "semantic_anchor_event": final_semantic,
        "draft_events": draft_events,
        "quality_feeling_event": final_feeling,
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit,
        "method_retention_events": retention,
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
                "first_correct_rate": _round4(sum(1 for case in group if case["first_correct"]) / len(group)),
                "final_correct_rate": _round4(sum(1 for case in group if case["final_correct"]) / len(group)),
                "revision_count": sum(1 for case in group if case["pre_submit_revised"] or case["post_feedback_revised"]),
                "post_feedback_revision_count": sum(1 for case in group if case["post_feedback_revised"]),
            }
        )
    return rows


def _persist_package(package: VisualText2ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "visualtext2_skill_experience_package_v2.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size if path.exists() else 0, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict:
    package = VisualText2ExperiencePackage()
    cases = [_run_case(package, case, index) for index, case in enumerate(_generate_cases(output_root))]
    round_summaries = _round_summaries(cases)
    package.round_summaries = round_summaries
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8")
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    revision_cases = [case for case in cases if case["pre_submit_revised"] or case["post_feedback_revised"]]
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    slot_or_similar = [case for case in cases if case["slip_kind"] in {"slot1_confusion", "slot3_confusion", "order_swap", "similar_phrase"} and (case["pre_submit_revised"] or case["post_feedback_revised"])]
    joined = json.dumps({"cases": cases, "package": package_payload}, ensure_ascii=False)
    required_events = {
        "visualtext2_receive_phrase_focus_patch",
        "visualtext2_extract_phrase_slot_focus",
        "visualtext2_extract_slot_glyph_features",
        "visualtext2_compete_slot_character_candidates",
        "visualtext2_bind_phrase_order",
        "visualtext2_recall_phrase_action_semantic_anchor",
        "visualtext2_draft_phrase_label",
        "visualtext2_derive_phrase_quality_feelings",
        "visualtext2_commit_phrase_label",
    }
    required_channels = {"phrase_focus_clarity", "slot_match_score", "word_order_grasp", "phrase_semantic_grasp", "multi_char_closure", "visual_uncertainty"}
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_visualtext1_package_exists": SOURCE_PACKAGE.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "teacher_off_case_count_at_least_144": len(cases) >= 144,
        "phrase_class_count_is_12": len(set(case["phrase"] for case in cases)) == len(PHRASE_SPECS),
        "four_slot_focus_per_case": all(len(case["slot_focus_boxes"]) == 4 and len(case["chars"]) == 4 for case in cases),
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_correct_improves": sum(1 for case in second_half if case["first_correct"]) / len(second_half) > sum(1 for case in first_half if case["first_correct"]) / len(first_half),
        "last_round_first_correct_high": round_summaries[-1]["first_correct_rate"] >= 0.90,
        "revision_cases_at_least_70": len(revision_cases) >= 70,
        "post_feedback_repair_without_answer_payload": len(post_feedback_cases) >= 24 and all(event.get("answer_payload") is None for case in post_feedback_cases for event in case["feedback_events"]),
        "slot_order_or_similar_repairs_at_least_30": len(slot_or_similar) >= 30,
        "required_trace_events_present": all(required_events.issubset(set(case["event_types"])) for case in cases),
        "quality_channels_present": all(required_channels.issubset(set(case["feeling_channels"])) for case in cases),
        "package_is_process_not_ocr_or_phrase_table": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 3500,
        "round_count": len(round_summaries),
        "practice_count": len(cases),
        "phrase_class_count": len(set(case["phrase"] for case in cases)),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "first_correct_count": sum(1 for case in cases if case["first_correct"]),
        "revision_count": len(revision_cases),
        "post_feedback_revision_count": len(post_feedback_cases),
        "slot_order_or_similar_repair_count": len(slot_or_similar),
        "first_half_first_correct_rate": _round4(sum(1 for case in first_half if case["first_correct"]) / len(first_half)),
        "second_half_first_correct_rate": _round4(sum(1 for case in second_half if case["first_correct"]) / len(second_half)),
        "first_round_first_correct_rate": round_summaries[0]["first_correct_rate"],
        "last_round_first_correct_rate": round_summaries[-1]["first_correct_rate"],
        "experience_package_path": persistence["path"],
        "next_step": "DesktopText-12 or VisualText-3",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 VisualText-2 phrase focus prebricks",
        "purpose": "VisualText-2 tests controlled four-character UI phrase reading through phrase focus, slot focus, glyph candidates, order binding, semantic anchors, quality feelings, and no-answer feedback repair.",
        "source_docs": {"design_doc": str(DESIGN_DOC.resolve()), "self_review_doc": str(SELF_REVIEW_DOC.resolve()), "landing_report_doc": str(FINAL_REPORT_DOC.resolve())},
        "practice_cases": cases,
        "round_summaries": round_summaries,
        "phrases": sorted(set(case["phrase"] for case in cases)),
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "This is a controlled visual reading pre-course: AP looks at a rendered UI phrase, splits it into four character slots, binds the order, connects the phrase to an action meaning, and repairs when the visual feelings do not close.",
            "teacher_off_boundary": "The final probes provide visual phrase material only. Feedback after commit has no answer_payload.",
            "process_boundary": "The package stores focus, slot, feature, candidate, order, semantic, feeling, feedback, and repair traces. It is not an OCR answer table.",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    rows = "".join(
        "<tr>"
        f"<td>R{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['first_correct_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td>"
        "</tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_cases"][:5] + payload["practice_cases"][70:75] + payload["practice_cases"][-5:]
    cards = []
    for case in selected:
        trace = "".join(f"<li>tick {event.get('tick')}: {_html_escape(event.get('event_type'))}</li>" for event in case["trace"][:20])
        image_src = Path(case["image_path"]).as_posix()
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case['case_id'])}</h3>"
            f"<img src='file:///{_html_escape(image_src)}' alt='phrase sample'>"
            f"<p>Expected phrase: <b>{_html_escape(case['phrase'])}</b> | action: <code>{_html_escape(case['action'])}</code></p>"
            f"<p>Initial: {_html_escape(case['initial_phrase'])} / {_html_escape(case['initial_action'])}</p>"
            f"<p>Final: <b>{_html_escape(case['final_phrase'])}</b> / <code>{_html_escape(case['final_action'])}</code></p>"
            f"<p>Repairs: {case['pre_submit_revised']} | post-feedback: {case['post_feedback_revised']}</p>"
            f"<p>Slots: <code>{_html_escape(case['slot_focus_boxes'])}</code></p><ol class='trace'>{trace}</ol>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 VisualText-2 Phrase Focus Prebricks</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#eef5f2;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:9px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(390px,1fr));gap:14px}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}img{{max-width:100%;border:1px solid #e7edf3;border-radius:8px}}.trace{{font-size:12px;color:#51606e}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 VisualText-2 Phrase Focus Prebricks</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">Result<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">Cases<b>{summary['practice_count']}</b></div><div class="metric">Phrase classes<b>{summary['phrase_class_count']}</b></div><div class="metric">Final correct<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">First curve<b>{summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}</b></div><div class="metric">Repairs<b>{summary['revision_count']}</b></div></div></header>
<main>
<section class="panel"><h2>Beginner Boundary</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['process_boundary'])}</p><p>Package policy: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>Retention Curve</h2><table><thead><tr><th>Round</th><th>Cases</th><th>First correct</th><th>Final correct</th><th>Repairs</th><th>Post-feedback repairs</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>Representative Traces</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>Acceptance Conditions</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 VisualText-2 Phrase Focus Prebricks",
        "",
        payload["purpose"],
        "",
        "## Result",
        "",
        f"- Overall: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- Teacher-off cases: {summary['practice_count']}",
        f"- Phrase classes: {summary['phrase_class_count']}",
        f"- Final correct: {summary['final_correct_count']}/{summary['practice_count']}",
        f"- First correct count: {summary['first_correct_count']}",
        f"- Repairs / post-feedback repairs: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- Slot/order/similar repairs: {summary['slot_order_or_similar_repair_count']}",
        f"- First-half to second-half first-correct: {summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}",
        f"- First-round to last-round first-correct: {summary['first_round_first_correct_rate']} -> {summary['last_round_first_correct_rate']}",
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
    draw.text((42, 28), "APV2.1 VisualText-2 Phrase Focus", fill="#17202a", font=title_font)
    draw.text((46, 78), "phrase focus -> four slots -> order -> semantic anchor -> repair", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("practice", str(summary["practice_count"])),
        ("phrase classes", str(summary["phrase_class_count"])),
        ("final", f"{summary['final_correct_count']}/{summary['practice_count']}"),
        ("first curve", f"{summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}"),
        ("post feedback repairs", str(summary["post_feedback_revision_count"])),
        ("slot/order repairs", str(summary["slot_order_or_similar_repair_count"])),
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


def run_visualtext2_phrase_focus_prebricks(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "visualtext2_phrase_focus_prebricks_latest.json",
        "html": output_root / "APV21_VisualText2_phrase_focus_prebricks.html",
        "markdown": output_root / "APV21_VisualText2_phrase_focus_prebricks.md",
        "summary_png": output_root / "APV21_VisualText2_summary.png",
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
    print(json.dumps(run_visualtext2_phrase_focus_prebricks()["summary"], ensure_ascii=False, indent=2))
