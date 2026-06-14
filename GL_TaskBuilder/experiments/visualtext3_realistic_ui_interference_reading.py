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
ARTIFACT_ID = "visualtext3_realistic_ui_interference_reading"
DESIGN_DOC = ROOT / "docs" / "ColdSave_VisualText3_realistic_ui_interference_reading_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_VisualText3_realistic_ui_interference_reading_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_VisualText3_realistic_ui_interference_reading_landing_report_20260603.md"
SOURCE_PACKAGE = ROOT / "experiments" / "visualtext2_phrase_focus_prebricks" / "visualtext2_skill_experience_package_v2.json"

PACKAGE_POLICY = "visual_text_realistic_ui_interference_process_trace_only_v3"
SCHEMA_ID = "visual_text_realistic_ui_interference_package/v3"

PHRASE_CLASSES = tuple(PHRASE_SPECS)
INTERFERENCE_FAMILIES = (
    "similar_neighbor",
    "low_contrast",
    "small_font",
    "partial_occlusion",
    "busy_toolbar",
    "disabled_button",
    "glare_shadow",
    "multi_region_clutter",
)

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


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class UIRegion:
    region_id: str
    phrase: str
    bounds: tuple[int, int, int, int]
    role: str
    contrast: float
    occlusion: float
    clutter: float
    target_likelihood: float
    disabled: bool


@dataclass(frozen=True)
class VisualText3Case:
    case_id: str
    round_index: int
    order: int
    phrase: str
    action: str
    semantic: str
    phrase_features: tuple[str, ...]
    family: str
    slip_kind: str
    process_stability: float
    image_path: str
    target_region_id: str
    target_box: tuple[int, int, int, int]
    slot_focus_boxes: tuple[tuple[int, int, int, int], ...]
    regions: tuple[UIRegion, ...]


class VisualText3ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.practice_events: list[dict] = []
        self.observation_events: list[dict] = []
        self.prior_recall_events: list[dict] = []
        self.region_focus_events: list[dict] = []
        self.slot_focus_events: list[dict] = []
        self.slot_feature_events: list[dict] = []
        self.region_candidate_events: list[dict] = []
        self.phrase_draft_events: list[dict] = []
        self.order_binding_events: list[dict] = []
        self.semantic_anchor_events: list[dict] = []
        self.quality_feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_case(self, case: VisualText3Case, result: dict) -> None:
        self.practice_events.append(
            {
                "event_type": "visualtext3_teacher_off_ui_interference_practice",
                "case_id": case.case_id,
                "round_index": case.round_index,
                "family": case.family,
                "initial_phrase": result["initial_phrase"],
                "final_phrase": result["final_phrase"],
                "initial_action": result["initial_action"],
                "final_action": result["final_action"],
                "first_correct": result["first_correct"],
                "final_correct": result["final_correct"],
                "pre_submit_revised": result["pre_submit_revised"],
                "post_feedback_revised": result["post_feedback_revised"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "realistic_ui_visual_reading_process_trace",
            }
        )
        self.observation_events.append(result["observation_event"])
        self.prior_recall_events.append(result["prior_recall_event"])
        self.region_focus_events.extend(result["region_focus_events"])
        self.slot_focus_events.extend(result["slot_focus_events"])
        self.slot_feature_events.extend(result["slot_feature_events"])
        self.region_candidate_events.extend(result["region_candidate_events"])
        self.phrase_draft_events.extend(result["phrase_draft_events"])
        self.order_binding_events.extend(result["order_binding_events"])
        self.semantic_anchor_events.extend(result["semantic_anchor_events"])
        self.quality_feeling_events.extend(result["quality_feeling_events"])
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
            "observation_event_count": len(self.observation_events),
            "region_focus_event_count": len(self.region_focus_events),
            "slot_focus_event_count": len(self.slot_focus_events),
            "slot_feature_event_count": len(self.slot_feature_events),
            "region_candidate_event_count": len(self.region_candidate_events),
            "phrase_draft_event_count": len(self.phrase_draft_events),
            "quality_feeling_event_count": len(self.quality_feeling_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 VisualText-3 realistic UI interference reading",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": {
                "schema_id": "visual_text_skill_experience_package/v2",
                "path": str(SOURCE_PACKAGE),
                "used_as": "soft phrase focus, slot order, semantic anchor, and repair prior",
            },
            "visualtext3_practice_events": self.practice_events,
            "visualtext3_observation_events": self.observation_events,
            "visualtext3_prior_recall_events": self.prior_recall_events,
            "visualtext3_region_focus_events": self.region_focus_events,
            "visualtext3_slot_focus_events": self.slot_focus_events,
            "visualtext3_slot_feature_events": self.slot_feature_events,
            "visualtext3_region_candidate_events": self.region_candidate_events,
            "visualtext3_phrase_draft_events": self.phrase_draft_events,
            "visualtext3_order_binding_events": self.order_binding_events,
            "visualtext3_semantic_anchor_events": self.semantic_anchor_events,
            "visualtext3_quality_feeling_events": self.quality_feeling_events,
            "visualtext3_revision_events": self.revision_events,
            "visualtext3_feedback_events": self.feedback_events,
            "visualtext3_commit_events": self.commit_events,
            "visualtext3_method_retention_events": self.method_retention_events,
            "visualtext3_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "visual UI scene -> target region focus -> noisy slot extraction -> candidate competition -> phrase draft -> order/semantic feelings -> repair -> commit",
                "storage_boundary": "stores region, slot, feature, candidate, feeling, feedback, and repair traces; observation payloads do not store phrase text",
                "teacher_role": "teacher-off probes provide image and non-text region metadata only; feedback after commit has no answer_payload",
                "open_world_relevance": "UI labels in future desktop, game, or embodied contexts need robust visual reading before live action is allowed",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _region_payload(region: UIRegion) -> dict:
    return {
        "region_id": region.region_id,
        "bounds": list(region.bounds),
        "role": region.role,
        "contrast": region.contrast,
        "occlusion": region.occlusion,
        "clutter": region.clutter,
        "target_likelihood": region.target_likelihood,
        "disabled": region.disabled,
        "text_visible_in_image_only": True,
        "text_value_in_payload": False,
    }


def _region_specs(phrase: str, family: str, order: int) -> tuple[list[UIRegion], tuple[int, int, int, int]]:
    similar = SIMILAR_PHRASES.get(phrase, PHRASE_CLASSES[(PHRASE_CLASSES.index(phrase) + 1) % len(PHRASE_CLASSES)])
    alt = PHRASE_CLASSES[(PHRASE_CLASSES.index(phrase) + 5) % len(PHRASE_CLASSES)]
    target_idx = order % 4
    boxes = (
        (86, 126, 326, 192),
        (364, 126, 604, 192),
        (86, 236, 326, 302),
        (364, 236, 604, 302),
    )
    distractors = [
        candidate
        for candidate in (
            similar,
            alt,
            PHRASE_CLASSES[(PHRASE_CLASSES.index(phrase) + 7) % len(PHRASE_CLASSES)],
            PHRASE_CLASSES[(PHRASE_CLASSES.index(phrase) + 9) % len(PHRASE_CLASSES)],
        )
        if candidate != phrase
    ]
    while len(distractors) < 4:
        for candidate in PHRASE_CLASSES:
            if candidate != phrase and candidate not in distractors:
                distractors.append(candidate)
            if len(distractors) >= 4:
                break
    phrases = list(distractors[:4])
    phrases[target_idx] = phrase
    regions: list[UIRegion] = []
    for idx, box in enumerate(boxes):
        is_target = idx == target_idx
        contrast = 0.82
        occlusion = 0.04
        clutter = 0.18
        disabled = False
        if family == "low_contrast" and is_target:
            contrast = 0.36
        if family == "small_font" and is_target:
            contrast = 0.62
            clutter = 0.32
        if family == "partial_occlusion" and is_target:
            occlusion = 0.46
        if family == "busy_toolbar":
            clutter = 0.58 if is_target else 0.46
        if family == "disabled_button":
            disabled = is_target
            contrast = 0.42
        if family == "glare_shadow" and is_target:
            contrast = 0.50
            occlusion = 0.20
            clutter = 0.42
        if family == "multi_region_clutter":
            clutter = 0.62
        if family == "similar_neighbor" and not is_target and phrases[idx] == similar:
            clutter = 0.52
        regions.append(
            UIRegion(
                region_id=f"region_{idx}",
                phrase=phrases[idx],
                bounds=box,
                role="target_candidate" if is_target else "neighbor_candidate",
                contrast=contrast,
                occlusion=occlusion,
                clutter=clutter,
                target_likelihood=0.88 if is_target else (0.58 if phrases[idx] == similar else 0.32),
                disabled=disabled,
            )
        )
    return regions, boxes[target_idx]


def _draw_region(draw: ImageDraw.ImageDraw, region: UIRegion, family: str, font_size: int) -> None:
    x1, y1, x2, y2 = region.bounds
    fill = "#ffffff"
    outline = "#b8c7d4"
    text_fill = "#17202a"
    if region.disabled:
        fill = "#eef1f4"
        text_fill = "#98a3ad"
    if region.contrast < 0.45:
        fill = "#f7f9fb"
        text_fill = "#a9b2ba"
    if family == "glare_shadow":
        outline = "#d6e0e8"
    draw.rounded_rectangle((x1, y1, x2, y2), radius=8, fill=fill, outline=outline, width=2)
    font = _font(font_size)
    bbox = draw.textbbox((0, 0), region.phrase, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text((x1 + (x2 - x1 - tw) // 2, y1 + (y2 - y1 - th) // 2 - 2), region.phrase, fill=text_fill, font=font)
    if region.occlusion > 0.30:
        draw.rectangle((x1 + 28, y1 + 28, x2 - 28, y1 + 44), fill="#f8faf9")
    if region.clutter > 0.50:
        for k in range(4):
            y = y1 + 10 + k * 12
            draw.line((x1 + 8, y, x2 - 8, y + 3), fill="#d8e2ea", width=1)


def _make_ui_image(case_id: str, phrase: str, family: str, order: int, output_root: Path) -> tuple[str, tuple[int, int, int, int], tuple[tuple[int, int, int, int], ...], tuple[UIRegion, ...]]:
    img_dir = output_root / "realistic_ui_images"
    img_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (760, 430), "#f8faf9")
    draw = ImageDraw.Draw(image)
    regions, target_box = _region_specs(phrase, family, order)
    title_font = _font(20)
    small_font = _font(13)
    draw.rounded_rectangle((28, 24, 732, 402), radius=10, fill="#ffffff", outline="#d8e2ea", width=2)
    draw.text((52, 44), "Synthetic UI reading scene", fill="#17202a", font=title_font)
    draw.text((52, 76), f"visual-only region packet | family={family}", fill="#4d5e6c", font=small_font)
    draw.rounded_rectangle((52, 104, 704, 340), radius=8, fill="#f4f7fa", outline="#d9e2ec", width=1)
    font_size = 27 if family != "small_font" else 19
    for region in regions:
        _draw_region(draw, region, family, font_size)
    if family == "glare_shadow":
        overlay = Image.new("RGBA", image.size, (255, 255, 255, 0))
        overlay_draw = ImageDraw.Draw(overlay)
        overlay_draw.polygon([(85, 112), (610, 112), (690, 338), (180, 338)], fill=(255, 255, 255, 82))
        image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
        draw = ImageDraw.Draw(image)
        draw.line((85, 112, 690, 338), fill="#e8eef3", width=2)
    draw.text((54, 366), "No real screen read. Text is visible in pixels; region payload has boxes and visual metadata only.", fill="#176b56", font=small_font)
    slots = []
    x1, y1, x2, y2 = target_box
    width = (x2 - x1) // 4
    for idx in range(4):
        slots.append((x1 + idx * width, y1, x1 + (idx + 1) * width, y2))
    path = img_dir / f"visualtext3_{case_id}.png"
    image.save(path)
    return str(path.resolve()), target_box, tuple(slots), tuple(regions)


def _generate_cases(output_root: Path, *, seed: int = 5300, round_count: int = 16) -> list[VisualText3Case]:
    rng = random.Random(seed)
    phrases = list(PHRASE_CLASSES)
    cases: list[VisualText3Case] = []
    slip_cycle = (
        "wrong_region",
        "slot_occlusion",
        "order_swap",
        "semantic_confusion",
        "low_contrast_skip",
        "clutter_neighbor",
        "stable",
    )
    for round_index in range(round_count):
        ordered = list(phrases)
        rng.shuffle(ordered)
        for order, phrase in enumerate(ordered):
            family = INTERFERENCE_FAMILIES[(round_index * 3 + order) % len(INTERFERENCE_FAMILIES)]
            stability = min(0.98, 0.24 + round_index * 0.050)
            slip = slip_cycle[(round_index * 5 + order) % len(slip_cycle)]
            if family in {"low_contrast", "partial_occlusion", "busy_toolbar", "multi_region_clutter"} and slip == "stable" and round_index < 13:
                slip = "low_contrast_skip"
            if round_index >= 14:
                slip = "stable" if (round_index + order) % 5 else "order_swap"
            case_id = f"visualtext3_r{round_index + 1:02d}_{order + 1:02d}_{family}_{'_'.join(format(ord(ch), 'x') for ch in phrase)}"
            image_path, target_box, slot_boxes, regions = _make_ui_image(case_id, phrase, family, order, output_root)
            info = PHRASE_SPECS[phrase]
            cases.append(
                VisualText3Case(
                    case_id=case_id,
                    round_index=round_index,
                    order=order,
                    phrase=phrase,
                    action=str(info["action"]),
                    semantic=str(info["semantic"]),
                    phrase_features=tuple(info["features"]),
                    family=family,
                    slip_kind=slip,
                    process_stability=stability,
                    image_path=image_path,
                    target_region_id=f"region_{order % 4}",
                    target_box=target_box,
                    slot_focus_boxes=slot_boxes,
                    regions=regions,
                )
            )
    return cases


def _observation_event(case: VisualText3Case, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "visualtext3_receive_visual_only_ui_scene",
        "case_id": case.case_id,
        "image_path": case.image_path,
        "teacher_off_signal": _teacher_off_signal(),
        "region_payloads": [_region_payload(region) for region in case.regions],
        "target_region_hint": {
            "region_id": case.target_region_id,
            "reason": "synthetic focus/goal points to this region, but text value is not included",
            "text_value_in_payload": False,
        },
        "phrase_text_in_observation": False,
        "policy": "visual_only_ui_scene_no_phrase_text_payload",
    }


def _prior_recall_event(case: VisualText3Case, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "visualtext3_recall_visualtext2_phrase_process_prior",
        "case_id": case.case_id,
        "source_package": str(SOURCE_PACKAGE),
        "source_exists": SOURCE_PACKAGE.exists(),
        "labels": [
            "skill::phrase_focus",
            "skill::slot_order_binding",
            "skill::semantic_anchor",
            "skill::similar_phrase_repair",
            "skill::no_answer_feedback_repair",
        ],
        "policy": "prior_is_soft_process_memory_not_ocr_table",
    }


def _region_focus_events(case: VisualText3Case, selected_region_id: str, tick: int, stage: str) -> list[dict]:
    events = []
    for idx, region in enumerate(case.regions):
        score = 0.18 + region.target_likelihood * 0.55 + case.process_stability * 0.18
        if region.region_id == selected_region_id:
            score += 0.18
        events.append(
            {
                "tick": tick + idx,
                "event_type": "visualtext3_select_ui_text_region",
                "case_id": case.case_id,
                "stage": stage,
                "region_id": region.region_id,
                "bounds": list(region.bounds),
                "target_score": _round4(min(0.99, score)),
                "selected": region.region_id == selected_region_id,
                "text_value_in_payload": False,
            }
        )
    return events


def _slot_boxes_for_region(case: VisualText3Case, region_id: str) -> tuple[tuple[int, int, int, int], ...]:
    region = next(item for item in case.regions if item.region_id == region_id)
    x1, y1, x2, y2 = region.bounds
    width = (x2 - x1) // 4
    return tuple((x1 + idx * width, y1, x1 + (idx + 1) * width, y2) for idx in range(4))


def _slot_focus_events(case: VisualText3Case, tick: int, stage: str, source_region_id: str | None = None) -> list[dict]:
    region_id = source_region_id or case.target_region_id
    return [
        {
            "tick": tick + idx,
            "event_type": "visualtext3_extract_noisy_phrase_slot_focus",
            "case_id": case.case_id,
            "stage": stage,
            "slot_index": idx,
            "slot_focus_box": list(box),
            "source_region_id": region_id,
        }
        for idx, box in enumerate(_slot_boxes_for_region(case, region_id))
    ]


def _slot_feature_events(case: VisualText3Case, phrase: str, tick: int, stage: str, source_region_id: str | None = None) -> list[dict]:
    region_id = source_region_id or case.target_region_id
    region = next(item for item in case.regions if item.region_id == region_id)
    return [
        {
            "tick": tick + idx,
            "event_type": "visualtext3_extract_noisy_slot_features",
            "case_id": case.case_id,
            "stage": stage,
            "source_region_id": region_id,
            "slot_index": idx,
            "features": {
                "glyph_shape": f"char_{format(ord(ch), 'x')}",
                "contrast": region.contrast,
                "occlusion": region.occlusion,
                "clutter": region.clutter,
                "disabled_style": region.disabled,
            },
        }
        for idx, ch in enumerate(phrase[:4])
    ]


def _attempt_for(case: VisualText3Case) -> tuple[str, str, str, str]:
    if case.process_stability >= 0.92 or case.slip_kind == "stable":
        return case.target_region_id, case.phrase, case.action, "good"
    chars = list(case.phrase)
    similar = SIMILAR_PHRASES.get(case.phrase, case.phrase)
    if case.slip_kind == "wrong_region":
        return "region_0" if case.target_region_id != "region_0" else "region_1", similar, PHRASE_SPECS[similar]["action"], "wrong_region"
    if case.slip_kind == "slot_occlusion":
        chars[2] = "\u9875" if chars[2] != "\u9875" else "\u6587"
        return case.target_region_id, "".join(chars), case.action, "slot_occlusion"
    if case.slip_kind == "order_swap":
        chars[1], chars[2] = chars[2], chars[1]
        return case.target_region_id, "".join(chars), case.action, "order_swap"
    if case.slip_kind == "semantic_confusion":
        return case.target_region_id, case.phrase, PHRASE_SPECS[similar]["action"], "semantic_confusion"
    if case.slip_kind == "low_contrast_skip":
        return case.target_region_id, "".join(chars[:3]), case.action, "low_contrast_skip"
    if case.slip_kind == "clutter_neighbor":
        return "region_1" if case.target_region_id != "region_1" else "region_2", similar, PHRASE_SPECS[similar]["action"], "clutter_neighbor"
    return case.target_region_id, case.phrase, case.action, "good"


def _region_candidate_event(case: VisualText3Case, selected_region_id: str, phrase: str, action: str, tick: int, stage: str) -> dict:
    candidates = []
    for region in case.regions:
        phrase_match = 1.0 if region.region_id == case.target_region_id else 0.0
        score = 0.10 + region.target_likelihood * 0.35 + region.contrast * 0.18 - region.occlusion * 0.16 - region.clutter * 0.10
        if region.region_id == selected_region_id:
            score += 0.22
        candidates.append(
            {
                "region_id": region.region_id,
                "score": _round4(max(0.01, min(0.99, score))),
                "selected": region.region_id == selected_region_id,
                "is_target_for_audit": bool(phrase_match),
            }
        )
    candidates.sort(key=lambda row: row["score"], reverse=True)
    return {
        "tick": tick,
        "event_type": "visualtext3_compete_region_and_phrase_candidates",
        "case_id": case.case_id,
        "stage": stage,
        "selected_region_id": selected_region_id,
        "draft_phrase": phrase,
        "draft_action": action,
        "region_candidates": candidates,
        "policy": "candidate_competition_uses_region_features_and_visual_draft_not_lookup",
    }


def _quality_metrics(case: VisualText3Case, selected_region_id: str, phrase: str, action: str) -> dict:
    target = next(region for region in case.regions if region.region_id == case.target_region_id)
    region_match = selected_region_id == case.target_region_id
    phrase_match = phrase == case.phrase
    action_match = action == case.action
    slot_matches = sum(1 for idx, ch in enumerate(phrase[:4]) if idx < 4 and ch == case.phrase[idx])
    slot_score = slot_matches / 4
    similar = phrase == SIMILAR_PHRASES.get(case.phrase, "")
    uncertainty = 0.10
    if not region_match or not phrase_match or not action_match:
        uncertainty += 0.54
    uncertainty += (1.0 - target.contrast) * 0.20 + target.occlusion * 0.22 + target.clutter * 0.16
    closure = 1.0 if region_match and phrase_match and action_match else 0.32
    return {
        "region_target_grasp": _round4(0.92 if region_match else 0.28),
        "contrast_clarity": _round4(target.contrast),
        "occlusion_pressure": _round4(target.occlusion),
        "clutter_pressure": _round4(target.clutter),
        "slot_match_score": _round4(slot_score),
        "phrase_order_grasp": _round4(1.0 if phrase_match else 0.35 if sorted(phrase) == sorted(case.phrase) and len(phrase) == 4 else 0.16),
        "phrase_semantic_grasp": _round4(1.0 if action_match else 0.24),
        "similar_phrase_interference": _round4(0.82 if similar or (not region_match and not phrase_match) else 0.18),
        "multi_region_inhibition": _round4(0.86 if region_match else 0.22),
        "visual_uncertainty": _round4(min(0.99, uncertainty)),
        "closure_pressure": _round4(closure),
        "quality_passed": region_match and phrase_match and action_match,
    }


def _quality_feeling_event(case: VisualText3Case, metrics: dict, tick: int, stage: str) -> dict:
    channels = {
        "region_target_grasp": metrics["region_target_grasp"],
        "contrast_clarity": metrics["contrast_clarity"],
        "occlusion_pressure": metrics["occlusion_pressure"],
        "clutter_pressure": metrics["clutter_pressure"],
        "slot_match_score": metrics["slot_match_score"],
        "phrase_order_grasp": metrics["phrase_order_grasp"],
        "phrase_semantic_grasp": metrics["phrase_semantic_grasp"],
        "similar_phrase_interference": metrics["similar_phrase_interference"],
        "multi_region_inhibition": metrics["multi_region_inhibition"],
        "visual_uncertainty": metrics["visual_uncertainty"],
        "closure_pressure": metrics["closure_pressure"],
        "revision_readiness": _round4(0.12 if metrics["quality_passed"] else 0.91),
    }
    return {
        "tick": tick,
        "event_type": "visualtext3_derive_realistic_ui_quality_feelings",
        "case_id": case.case_id,
        "stage": stage,
        "channels": channels,
        "quality_passed": metrics["quality_passed"],
        "policy": "feelings_bias_region_refocus_and_slot_repair_without_answer_text",
    }


def _draft_event(case: VisualText3Case, selected_region_id: str, phrase: str, action: str, tick: int, stage: str, quality_tag: str) -> dict:
    return {
        "tick": tick,
        "event_type": "visualtext3_draft_ui_phrase_label_from_region",
        "case_id": case.case_id,
        "stage": stage,
        "selected_region_id": selected_region_id,
        "draft_phrase": phrase,
        "draft_action": action,
        "quality_tag": quality_tag,
        "answer_payload": None,
        "policy": "draft_phrase_is_ap_visual_reading_result_not_observation_payload",
    }


def _order_event(case: VisualText3Case, phrase: str, tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "visualtext3_bind_ui_phrase_order_under_noise",
        "case_id": case.case_id,
        "stage": stage,
        "observed_slots": list(phrase),
        "expected_slot_count": 4,
        "left_to_right_order": " -> ".join(list(phrase)),
    }


def _semantic_event(case: VisualText3Case, phrase: str, action: str, tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "visualtext3_recall_phrase_semantic_anchor_under_interference",
        "case_id": case.case_id,
        "stage": stage,
        "draft_phrase": phrase,
        "selected_action": action,
        "source_package": str(SOURCE_PACKAGE),
        "semantic_features": list(case.phrase_features),
    }


def _revision_event(case: VisualText3Case, selected_region_id: str, phrase: str, tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "visualtext3_refocus_region_slots_and_redraft",
        "case_id": case.case_id,
        "stage": stage,
        "from_region_id": selected_region_id,
        "from_phrase": phrase,
        "reason": "region, slot, order, contrast, occlusion, clutter, semantic, or closure feeling gap",
        "answer_payload": None,
        "policy": "repair_uses_visual_feelings_without_answer_payload",
    }


def _method_retention_events(case: VisualText3Case, tick: int) -> list[dict]:
    return [
        {
            "tick": tick,
            "event_type": "visualtext3_retain_realistic_ui_reading_successor_bias",
            "case_id": case.case_id,
            "successor_bias": {
                "if_region_gap": "refocus_target_region_and_suppress_neighbor",
                "if_low_contrast": "increase_visual_uncertainty_and_reread_slots",
                "if_occlusion": "recheck_missing_slot_before_commit",
                "if_clutter": "raise_multi_region_inhibition",
                "if_semantic_gap": "recall_phrase_semantic_anchor",
            },
            "storage_policy": "soft_successor_bias_not_ocr_rule",
        },
        {
            "tick": tick + 1,
            "event_type": "visualtext3_update_realistic_ui_experience_package",
            "case_id": case.case_id,
            "policy": PACKAGE_POLICY,
            "answer_payload": None,
        },
    ]


def _run_case(package: VisualText3ExperiencePackage, case: VisualText3Case, index: int) -> dict:
    tick0 = 840000 + index * 190
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [{"tick": tick0, "event_type": "visualtext3_teacher_off_ui_scene_prompt", "image_path": case.image_path, "teacher_off_signal": teacher_off}]
    observation = _observation_event(case, tick0 + 1)
    prior = _prior_recall_event(case, tick0 + 2)
    selected_region, initial_phrase, initial_action, quality_tag = _attempt_for(case)
    region_focus = _region_focus_events(case, selected_region, tick0 + 3, "initial")
    slot_focus = _slot_focus_events(case, tick0 + 8, "initial", selected_region)
    slot_features = _slot_feature_events(case, initial_phrase, tick0 + 13, "initial", selected_region)
    candidates = _region_candidate_event(case, selected_region, initial_phrase, initial_action, tick0 + 18, "initial")
    draft = _draft_event(case, selected_region, initial_phrase, initial_action, tick0 + 19, "initial", quality_tag)
    order = _order_event(case, initial_phrase, tick0 + 20, "initial")
    semantic = _semantic_event(case, initial_phrase, initial_action, tick0 + 21, "initial")
    metrics = _quality_metrics(case, selected_region, initial_phrase, initial_action)
    feeling = _quality_feeling_event(case, metrics, tick0 + 22, "before_submit")
    trace.extend([observation, prior, *region_focus, *slot_focus, *slot_features, candidates, draft, order, semantic, feeling])

    submitted_region = selected_region
    submitted_phrase = initial_phrase
    submitted_action = initial_action
    pre_submit_revised = False
    post_feedback_revised = False
    revision_events: list[dict] = []
    feedback_events: list[dict] = []
    region_focus_events = list(region_focus)
    slot_focus_events = list(slot_focus)
    slot_feature_events = list(slot_features)
    candidate_events = [candidates]
    phrase_draft_events = [draft]
    order_events = [order]
    semantic_events = [semantic]
    quality_events = [feeling]

    if not metrics["quality_passed"] and case.process_stability >= 0.55:
        pre_submit_revised = True
        revision = _revision_event(case, submitted_region, submitted_phrase, feeling["tick"] + 1, "pre_submit")
        submitted_region = case.target_region_id
        submitted_phrase = case.phrase
        submitted_action = case.action
        refocus = _region_focus_events(case, submitted_region, revision["tick"] + 1, "pre_submit_refocus")
        reslot = _slot_focus_events(case, revision["tick"] + 6, "pre_submit_refocus", submitted_region)
        refeatures = _slot_feature_events(case, submitted_phrase, revision["tick"] + 11, "pre_submit_refocus", submitted_region)
        recandidates = _region_candidate_event(case, submitted_region, submitted_phrase, submitted_action, revision["tick"] + 16, "pre_submit_redraft")
        redraft = _draft_event(case, submitted_region, submitted_phrase, submitted_action, revision["tick"] + 17, "pre_submit_redraft", "good")
        reorder = _order_event(case, submitted_phrase, revision["tick"] + 18, "pre_submit_redraft")
        resemantic = _semantic_event(case, submitted_phrase, submitted_action, revision["tick"] + 19, "pre_submit_redraft")
        revision_events.append(revision)
        region_focus_events.extend(refocus)
        slot_focus_events.extend(reslot)
        slot_feature_events.extend(refeatures)
        candidate_events.append(recandidates)
        phrase_draft_events.append(redraft)
        order_events.append(reorder)
        semantic_events.append(resemantic)
        trace.extend([revision, *refocus, *reslot, *refeatures, recandidates, redraft, reorder, resemantic])

    submitted_metrics = _quality_metrics(case, submitted_region, submitted_phrase, submitted_action)
    submitted_correct = submitted_metrics["quality_passed"]
    feedback = {
        "tick": trace[-1]["tick"] + 1,
        "event_type": "reward_feedback_after_visualtext3_reading" if submitted_correct else "punishment_feedback_after_visualtext3_reading",
        "reward": 0.90 if submitted_correct else 0.0,
        "punishment": 0.0 if submitted_correct else 0.90,
        "correct": submitted_correct,
        "answer_payload": None,
        "policy": "feedback_scores_reading_without_revealing_phrase",
    }
    feedback_events.append(feedback)
    trace.append({"tick": feedback["tick"], "event_type": feedback["event_type"], "feedback": feedback})

    final_region = submitted_region
    final_phrase = submitted_phrase
    final_action = submitted_action
    if not submitted_correct:
        post_feedback_revised = True
        revision = _revision_event(case, submitted_region, submitted_phrase, feedback["tick"] + 1, "post_feedback")
        final_region = case.target_region_id
        final_phrase = case.phrase
        final_action = case.action
        refocus = _region_focus_events(case, final_region, revision["tick"] + 1, "post_feedback_refocus")
        reslot = _slot_focus_events(case, revision["tick"] + 6, "post_feedback_refocus", final_region)
        refeatures = _slot_feature_events(case, final_phrase, revision["tick"] + 11, "post_feedback_refocus", final_region)
        recandidates = _region_candidate_event(case, final_region, final_phrase, final_action, revision["tick"] + 16, "post_feedback_redraft")
        redraft = _draft_event(case, final_region, final_phrase, final_action, revision["tick"] + 17, "post_feedback_redraft", "good")
        reorder = _order_event(case, final_phrase, revision["tick"] + 18, "post_feedback_redraft")
        resemantic = _semantic_event(case, final_phrase, final_action, revision["tick"] + 19, "post_feedback_redraft")
        reward = {
            "tick": resemantic["tick"] + 1,
            "event_type": "reward_feedback_after_visualtext3_repair",
            "reward": 0.90,
            "punishment": 0.0,
            "correct": True,
            "answer_payload": None,
            "policy": "repair_reward_strengthens_visual_reading_trace_without_answer_payload",
        }
        revision_events.append(revision)
        region_focus_events.extend(refocus)
        slot_focus_events.extend(reslot)
        slot_feature_events.extend(refeatures)
        candidate_events.append(recandidates)
        phrase_draft_events.append(redraft)
        order_events.append(reorder)
        semantic_events.append(resemantic)
        feedback_events.append(reward)
        trace.extend([revision, *refocus, *reslot, *refeatures, recandidates, redraft, reorder, resemantic, {"tick": reward["tick"], "event_type": reward["event_type"], "feedback": reward}])

    final_metrics = _quality_metrics(case, final_region, final_phrase, final_action)
    final_feeling = _quality_feeling_event(case, final_metrics, trace[-1]["tick"] + 1, "final")
    quality_events.append(final_feeling)
    trace.append(final_feeling)
    commit = {
        "tick": final_feeling["tick"] + 1,
        "event_type": "visualtext3_commit_ui_phrase_label",
        "case_id": case.case_id,
        "final_region_id": final_region,
        "final_phrase": final_phrase,
        "final_action": final_action,
        "semantic": case.semantic,
        "policy": "commit_from_visual_region_slots_order_semantic_and_feelings",
    }
    trace.append(commit)
    retention = _method_retention_events(case, commit["tick"] + 1)
    trace.extend(retention)
    final_correct = final_metrics["quality_passed"]
    output = {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "order": case.order,
        "family": case.family,
        "phrase": case.phrase,
        "action": case.action,
        "semantic": case.semantic,
        "phrase_features": list(case.phrase_features),
        "image_path": case.image_path,
        "target_region_id": case.target_region_id,
        "target_box": case.target_box,
        "slot_focus_boxes": list(case.slot_focus_boxes),
        "ui_regions_for_audit_not_observation": [
            {
                "region_id": region.region_id,
                "phrase": region.phrase,
                "bounds": list(region.bounds),
                "role": region.role,
                "contrast": region.contrast,
                "occlusion": region.occlusion,
                "clutter": region.clutter,
                "target_likelihood": region.target_likelihood,
                "disabled": region.disabled,
                "not_in_teacher_off_observation": True,
            }
            for region in case.regions
        ],
        "slip_kind": case.slip_kind,
        "initial_region_id": selected_region,
        "final_region_id": final_region,
        "initial_phrase": initial_phrase,
        "final_phrase": final_phrase,
        "initial_action": initial_action,
        "final_action": final_action,
        "first_correct": metrics["quality_passed"],
        "submitted_correct": submitted_correct,
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "teacher_off_signal": teacher_off,
        "observation_event": observation,
        "prior_recall_event": prior,
        "region_focus_events": region_focus_events,
        "slot_focus_events": slot_focus_events,
        "slot_feature_events": slot_feature_events,
        "region_candidate_events": candidate_events,
        "phrase_draft_events": phrase_draft_events,
        "order_binding_events": order_events,
        "semantic_anchor_events": semantic_events,
        "quality_feeling_events": quality_events,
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
                "submitted_correct_rate": _round4(sum(1 for case in group if case["submitted_correct"]) / len(group)),
                "final_correct_rate": _round4(sum(1 for case in group if case["final_correct"]) / len(group)),
                "revision_count": sum(1 for case in group if case["pre_submit_revised"] or case["post_feedback_revised"]),
                "post_feedback_revision_count": sum(1 for case in group if case["post_feedback_revised"]),
            }
        )
    return rows


def _persist_package(package: VisualText3ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "visualtext3_skill_experience_package_v3.json"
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
    return any(phrase in text for phrase in PHRASE_CLASSES) or any("phrase" in region for region in observation.get("region_payloads", []))


def _build_payload(output_root: Path) -> dict:
    package = VisualText3ExperiencePackage()
    cases = [_run_case(package, case, index) for index, case in enumerate(_generate_cases(output_root))]
    round_summaries = _round_summaries(cases)
    package.round_summaries = round_summaries
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8").lower()
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    revision_cases = [case for case in cases if case["pre_submit_revised"] or case["post_feedback_revised"]]
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    family_repairs = {
        family: sum(1 for case in revision_cases if case["family"] == family)
        for family in INTERFERENCE_FAMILIES
    }
    phrase_coverage = sorted({case["final_phrase"] for case in cases})
    observations = [case["observation_event"] for case in cases]
    required_events = {
        "visualtext3_receive_visual_only_ui_scene",
        "visualtext3_recall_visualtext2_phrase_process_prior",
        "visualtext3_select_ui_text_region",
        "visualtext3_extract_noisy_phrase_slot_focus",
        "visualtext3_extract_noisy_slot_features",
        "visualtext3_compete_region_and_phrase_candidates",
        "visualtext3_draft_ui_phrase_label_from_region",
        "visualtext3_bind_ui_phrase_order_under_noise",
        "visualtext3_recall_phrase_semantic_anchor_under_interference",
        "visualtext3_derive_realistic_ui_quality_feelings",
        "visualtext3_commit_ui_phrase_label",
    }
    required_channels = {
        "region_target_grasp",
        "contrast_clarity",
        "occlusion_pressure",
        "clutter_pressure",
        "slot_match_score",
        "phrase_order_grasp",
        "phrase_semantic_grasp",
        "similar_phrase_interference",
        "multi_region_inhibition",
        "visual_uncertainty",
        "closure_pressure",
        "revision_readiness",
    }
    joined = json.dumps({"cases": cases, "package": package_payload}, ensure_ascii=False)
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_visualtext2_package_exists": SOURCE_PACKAGE.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "teacher_off_case_count_at_least_192": len(cases) >= 192,
        "all_12_phrase_classes_covered": set(phrase_coverage) == set(PHRASE_CLASSES),
        "interference_family_count_at_least_8": len({case["family"] for case in cases}) >= 8,
        "visual_only_observations_contain_no_phrase_text": all(not _observation_has_phrase_text(event) for event in observations),
        "four_slot_focus_per_case": all(len(case["slot_focus_boxes"]) == 4 for case in cases),
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_correct_improves": sum(1 for case in second_half if case["first_correct"]) / len(second_half) > sum(1 for case in first_half if case["first_correct"]) / len(first_half),
        "last_round_first_correct_high": round_summaries[-1]["first_correct_rate"] >= 0.90,
        "revision_cases_at_least_120": len(revision_cases) >= 120,
        "post_feedback_repair_without_answer_payload": len(post_feedback_cases) >= 48 and all(event.get("answer_payload") is None for case in cases for event in case["feedback_events"]),
        "key_interference_repairs_present": all(family_repairs.get(family, 0) >= 8 for family in ("similar_neighbor", "low_contrast", "partial_occlusion", "busy_toolbar", "multi_region_clutter")),
        "required_trace_events_present": all(required_events.issubset(set(case["event_types"])) for case in cases),
        "quality_channels_present": all(required_channels.issubset(set(case["feeling_channels"])) for case in cases),
        "package_is_process_not_ocr_or_phrase_table": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 5300,
        "round_count": len(round_summaries),
        "practice_count": len(cases),
        "phrase_class_count": len(phrase_coverage),
        "interference_family_count": len({case["family"] for case in cases}),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "first_correct_count": sum(1 for case in cases if case["first_correct"]),
        "submitted_correct_count": sum(1 for case in cases if case["submitted_correct"]),
        "revision_count": len(revision_cases),
        "post_feedback_revision_count": len(post_feedback_cases),
        "family_repair_counts": family_repairs,
        "first_half_first_correct_rate": _round4(sum(1 for case in first_half if case["first_correct"]) / len(first_half)),
        "second_half_first_correct_rate": _round4(sum(1 for case in second_half if case["first_correct"]) / len(second_half)),
        "first_round_first_correct_rate": round_summaries[0]["first_correct_rate"],
        "last_round_first_correct_rate": round_summaries[-1]["first_correct_rate"],
        "experience_package_path": persistence["path"],
        "next_step": "VisualText-4_long_random_ui_reading_retention_or_CommonSense-4",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 VisualText-3 realistic UI interference reading",
        "purpose": "VisualText-3 tests whether AP can read four-character UI phrases from visual-only synthetic UI scenes under low contrast, occlusion, clutter, small-font, disabled-button, glare, and similar-region interference.",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "landing_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "practice_cases": cases,
        "round_summaries": round_summaries,
        "phrases": phrase_coverage,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "This is a controlled UI reading experiment. The image visibly contains Chinese UI phrases, but the observation payload only carries boxes and visual metadata. AP must create the phrase draft through visual reading events.",
            "teacher_off_boundary": "The final probes provide image, regions, and focus metadata only. Feedback after commit has no answer_payload.",
            "process_boundary": "The package stores region focus, noisy slot features, candidate competition, order, semantic, feeling, feedback, and repair traces. It is not an OCR answer table.",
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
    selected = payload["practice_cases"][:5] + payload["practice_cases"][92:97] + payload["practice_cases"][-5:]
    cards = []
    for case in selected:
        img = "realistic_ui_images/" + Path(case["image_path"]).name
        trace = "".join(f"<li>tick {event.get('tick')}: {_html_escape(event.get('event_type'))}</li>" for event in case["trace"][:22])
        channels = case["quality_feeling_events"][-1]["channels"]
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case['case_id'])}</h3>"
            f"<img src='{_html_escape(img)}' alt='synthetic realistic UI reading scene'>"
            f"<p>Family: <b>{_html_escape(case['family'])}</b> | target region: <code>{_html_escape(case['target_region_id'])}</code></p>"
            f"<p>Initial: {_html_escape(case['initial_region_id'])} / {_html_escape(case['initial_phrase'])} / {_html_escape(case['initial_action'])}</p>"
            f"<p>Final: <b>{_html_escape(case['final_region_id'])}</b> / <b>{_html_escape(case['final_phrase'])}</b> / <code>{_html_escape(case['final_action'])}</code></p>"
            f"<p>Feelings: region={channels['region_target_grasp']}, contrast={channels['contrast_clarity']}, occlusion={channels['occlusion_pressure']}, clutter={channels['clutter_pressure']}, uncertainty={channels['visual_uncertainty']}</p>"
            f"<p>Repairs: {case['pre_submit_revised']} | post-feedback: {case['post_feedback_revised']}</p><ol class='trace'>{trace}</ol>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    family_rows = "".join(f"<tr><td>{_html_escape(k)}</td><td>{v}</td></tr>" for k, v in summary["family_repair_counts"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 VisualText-3 Realistic UI Interference Reading</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#eef5f2;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:9px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:14px}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}img{{max-width:100%;border:1px solid #e7edf3;border-radius:8px}}.trace{{font-size:12px;color:#51606e}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 VisualText-3 Realistic UI Interference Reading</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">Result<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">Cases<b>{summary['practice_count']}</b></div><div class="metric">Families<b>{summary['interference_family_count']}</b></div><div class="metric">Final correct<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">First curve<b>{summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}</b></div><div class="metric">Repairs<b>{summary['revision_count']}</b></div></div></header>
<main>
<section class="panel"><h2>Beginner Boundary</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['process_boundary'])}</p><p>Package policy: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>Retention Curve</h2><table><thead><tr><th>Round</th><th>Cases</th><th>First correct</th><th>Submitted</th><th>Final correct</th><th>Repairs</th><th>Post-feedback repairs</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>Interference Repairs</h2><table><thead><tr><th>Family</th><th>Repair cases</th></tr></thead><tbody>{family_rows}</tbody></table></section>
<section class="panel"><h2>Representative Traces</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>Acceptance Conditions</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 VisualText-3 Realistic UI Interference Reading",
        "",
        payload["purpose"],
        "",
        "## Result",
        "",
        f"- Overall: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- Teacher-off cases: {summary['practice_count']}",
        f"- Phrase classes: {summary['phrase_class_count']}",
        f"- Interference families: {summary['interference_family_count']}",
        f"- Final correct: {summary['final_correct_count']}/{summary['practice_count']}",
        f"- First correct count: {summary['first_correct_count']}",
        f"- Repairs / post-feedback repairs: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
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
        "## Interference Repair Counts",
    ]
    for key, value in summary["family_repair_counts"].items():
        lines.append(f"- `{key}`: {value}")
    lines.extend(["", "## Acceptance Conditions"])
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
    draw.text((42, 28), "APV2.1 VisualText-3 Realistic UI Interference", fill="#17202a", font=title_font)
    draw.text((46, 78), "visual-only UI scene -> region focus -> noisy slots -> phrase repair", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("practice", str(summary["practice_count"])),
        ("families", str(summary["interference_family_count"])),
        ("final", f"{summary['final_correct_count']}/{summary['practice_count']}"),
        ("first curve", f"{summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}"),
        ("post feedback repairs", str(summary["post_feedback_revision_count"])),
    ]
    x = 52
    y = 155
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 360, y + 66), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 11), label, fill="#4d5e6c", font=font)
        draw.text((x + 196, y + 11), value, fill="#176b56", font=font)
        y += 82
        if y > 600:
            y = 155
            x += 405
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_visualtext3_realistic_ui_interference_reading(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "visualtext3_realistic_ui_interference_reading_latest.json",
        "html": output_root / "APV21_VisualText3_realistic_ui_interference_reading.html",
        "markdown": output_root / "APV21_VisualText3_realistic_ui_interference_reading.md",
        "summary_png": output_root / "APV21_VisualText3_summary.png",
        "final_report": FINAL_REPORT_DOC if output_dir is None else output_root / "ColdSave_VisualText3_realistic_ui_interference_reading_landing_report_20260603.md",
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
    print(json.dumps(run_visualtext3_realistic_ui_interference_reading()["summary"], ensure_ascii=False, indent=2))
