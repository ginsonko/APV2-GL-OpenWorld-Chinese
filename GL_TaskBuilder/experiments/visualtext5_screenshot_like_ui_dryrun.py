from __future__ import annotations

import json
import random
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
from experiments.visualtext3_realistic_ui_interference_reading import (
    FORBIDDEN_PACKAGE_TERMS,
    INTERFERENCE_FAMILIES,
    PHRASE_CLASSES,
    UIRegion,
    VisualText3Case,
    VisualText3ExperiencePackage,
    _observation_has_phrase_text,
    _run_case,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "visualtext5_screenshot_like_ui_dryrun"
DESIGN_DOC = ROOT / "docs" / "ColdSave_VisualText5_screenshot_like_ui_dryrun_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_VisualText5_screenshot_like_ui_dryrun_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_VisualText5_screenshot_like_ui_dryrun_landing_report_20260603.md"
SOURCE_PACKAGE = ROOT / "experiments" / "visualtext4_ui_reading_random_retention" / "visualtext4_skill_experience_package_v4.json"

PACKAGE_POLICY = "visual_text_screenshot_like_ui_dryrun_process_trace_only_v5"
SCHEMA_ID = "visual_text_screenshot_like_ui_dryrun_package/v5"

SCREENSHOT_SCENE_FAMILIES = (
    "browser_search_page",
    "note_editor",
    "chat_compose_window",
    "settings_panel",
    "video_feed",
    "file_dialog",
    "form_page",
    "message_list",
)


def _escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _slot_boxes(bounds: tuple[int, int, int, int]) -> tuple[tuple[int, int, int, int], ...]:
    x1, y1, x2, y2 = bounds
    width = (x2 - x1) // 4
    return tuple((x1 + idx * width, y1, x1 + (idx + 1) * width, y2) for idx in range(4))


def _distractors_for(phrase: str) -> list[str]:
    similar = SIMILAR_PHRASES.get(phrase, PHRASE_CLASSES[(PHRASE_CLASSES.index(phrase) + 1) % len(PHRASE_CLASSES)])
    candidates = [
        similar,
        PHRASE_CLASSES[(PHRASE_CLASSES.index(phrase) + 3) % len(PHRASE_CLASSES)],
        PHRASE_CLASSES[(PHRASE_CLASSES.index(phrase) + 5) % len(PHRASE_CLASSES)],
        PHRASE_CLASSES[(PHRASE_CLASSES.index(phrase) + 7) % len(PHRASE_CLASSES)],
        PHRASE_CLASSES[(PHRASE_CLASSES.index(phrase) + 9) % len(PHRASE_CLASSES)],
    ]
    unique = []
    for candidate in candidates:
        if candidate != phrase and candidate not in unique:
            unique.append(candidate)
    for candidate in PHRASE_CLASSES:
        if candidate != phrase and candidate not in unique:
            unique.append(candidate)
        if len(unique) >= 5:
            break
    return unique[:5]


def _scene_palette(scene_family: str) -> tuple[str, str, str]:
    palettes = {
        "browser_search_page": ("#f7fbff", "#dbeafe", "#1f4b6e"),
        "note_editor": ("#fffdf7", "#fde68a", "#614a13"),
        "chat_compose_window": ("#f7fff9", "#bbf7d0", "#14532d"),
        "settings_panel": ("#f8fafc", "#cbd5e1", "#334155"),
        "video_feed": ("#fbf8ff", "#ddd6fe", "#4c1d95"),
        "file_dialog": ("#f7fcfb", "#99f6e4", "#134e4a"),
        "form_page": ("#fff7f7", "#fecaca", "#7f1d1d"),
        "message_list": ("#f8fbff", "#bfdbfe", "#1e3a8a"),
    }
    return palettes[scene_family]


def _draw_scene_shell(draw: ImageDraw.ImageDraw, scene_family: str, width: int, height: int) -> None:
    bg, accent, text = _scene_palette(scene_family)
    draw.rectangle((0, 0, width, height), fill=bg)
    draw.rounded_rectangle((24, 22, width - 24, height - 24), radius=12, fill="#ffffff", outline="#d8e2ea", width=2)
    draw.rectangle((24, 22, width - 24, 72), fill=accent)
    draw.text((42, 38), f"Synthetic screenshot-like scene: {scene_family}", fill=text, font=_font(17))
    if scene_family == "browser_search_page":
        draw.rounded_rectangle((52, 92, 904, 132), radius=10, fill="#ffffff", outline="#9ec5fe")
        draw.rectangle((52, 150, 904, 472), fill="#f8fafc", outline="#e2e8f0")
    elif scene_family == "note_editor":
        draw.rectangle((52, 92, 240, 492), fill="#fef3c7", outline="#facc15")
        draw.rectangle((260, 92, 904, 492), fill="#fffef8", outline="#e5e7eb")
    elif scene_family == "chat_compose_window":
        draw.rectangle((52, 92, 904, 392), fill="#f0fdf4", outline="#bbf7d0")
        draw.rounded_rectangle((52, 414, 904, 492), radius=10, fill="#ffffff", outline="#86efac")
    elif scene_family == "settings_panel":
        draw.rectangle((52, 92, 260, 492), fill="#f1f5f9", outline="#cbd5e1")
        draw.rectangle((282, 92, 904, 492), fill="#ffffff", outline="#e2e8f0")
    elif scene_family == "video_feed":
        draw.rectangle((52, 92, 620, 382), fill="#f5f3ff", outline="#c4b5fd")
        draw.rectangle((642, 92, 904, 492), fill="#faf5ff", outline="#ddd6fe")
    elif scene_family == "file_dialog":
        draw.rectangle((52, 92, 260, 492), fill="#ecfeff", outline="#99f6e4")
        draw.rectangle((282, 92, 904, 430), fill="#ffffff", outline="#e2e8f0")
    elif scene_family == "form_page":
        draw.rectangle((52, 92, 904, 492), fill="#fff7ed", outline="#fed7aa")
        for idx in range(5):
            draw.rounded_rectangle((96, 126 + idx * 58, 720, 164 + idx * 58), radius=6, fill="#ffffff", outline="#fdba74")
    else:
        draw.rectangle((52, 92, 904, 492), fill="#eff6ff", outline="#bfdbfe")
        for idx in range(6):
            draw.rounded_rectangle((84, 118 + idx * 56, 872, 154 + idx * 56), radius=8, fill="#ffffff", outline="#cbd5e1")


def _make_screenshot_image(case_id: str, phrase: str, scene_family: str, order: int, round_index: int, output_root: Path) -> tuple[str, tuple[int, int, int, int], tuple[tuple[int, int, int, int], ...], tuple[UIRegion, ...]]:
    image_dir = output_root / "screenshot_like_images"
    image_dir.mkdir(parents=True, exist_ok=True)
    width, height = 960, 540
    image = Image.new("RGB", (width, height), "#f8fafc")
    draw = ImageDraw.Draw(image)
    _draw_scene_shell(draw, scene_family, width, height)
    boxes = (
        (92, 160, 292, 214),
        (340, 160, 540, 214),
        (632, 160, 832, 214),
        (92, 286, 292, 340),
        (340, 286, 540, 340),
        (632, 286, 832, 340),
    )
    target_idx = (order + round_index) % len(boxes)
    phrases = _distractors_for(phrase)
    phrases.insert(target_idx, phrase)
    phrases = phrases[: len(boxes)]
    regions: list[UIRegion] = []
    font = _font(23 if scene_family not in {"video_feed", "file_dialog"} else 20)
    for idx, box in enumerate(boxes):
        is_target = idx == target_idx
        x1, y1, x2, y2 = box
        contrast = 0.82
        occlusion = 0.03
        clutter = 0.22
        disabled = False
        if scene_family in {"settings_panel", "file_dialog"} and is_target:
            contrast = 0.56
        if scene_family in {"video_feed", "message_list"}:
            clutter = 0.46 if is_target else 0.34
        if scene_family == "form_page" and is_target:
            occlusion = 0.18
        if scene_family == "chat_compose_window" and idx != target_idx:
            clutter = 0.50
        if scene_family == "settings_panel" and idx == 0:
            disabled = True
            contrast = 0.42
        fill = "#ffffff" if not disabled else "#eef2f7"
        outline = "#94a3b8" if is_target else "#cbd5e1"
        text_fill = "#17202a" if contrast > 0.50 and not disabled else "#94a3b8"
        draw.rounded_rectangle(box, radius=8, fill=fill, outline=outline, width=2 if is_target else 1)
        label = phrases[idx]
        bbox = draw.textbbox((0, 0), label, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        draw.text((x1 + (x2 - x1 - tw) // 2, y1 + (y2 - y1 - th) // 2 - 2), label, fill=text_fill, font=font)
        if occlusion > 0.10:
            draw.rectangle((x1 + 24, y1 + 24, x2 - 24, y1 + 38), fill="#fff7ed")
        if clutter > 0.42:
            for k in range(3):
                draw.line((x1 + 8, y1 + 8 + k * 13, x2 - 8, y1 + 11 + k * 13), fill="#dbe4ee", width=1)
        regions.append(
            UIRegion(
                region_id=f"region_{idx}",
                phrase=label,
                bounds=box,
                role="target_text_region" if is_target else "screenshot_neighbor_region",
                contrast=contrast,
                occlusion=occlusion,
                clutter=clutter,
                target_likelihood=0.90 if is_target else (0.60 if label == SIMILAR_PHRASES.get(phrase, "") else 0.34),
                disabled=disabled,
            )
        )
    small = _font(13)
    draw.text((48, 504), "Synthetic screenshot-like dry-run only. Observation payload has region boxes and visual metadata, not text values.", fill="#176b56", font=small)
    target_box = boxes[target_idx]
    path = image_dir / f"visualtext5_{case_id}.png"
    image.save(path)
    return str(path.resolve()), target_box, _slot_boxes(target_box), tuple(regions)


def _generate_cases(output_root: Path, *, seed: int = 5500, round_count: int = 20) -> list[VisualText3Case]:
    rng = random.Random(seed)
    phrases = list(PHRASE_CLASSES)
    slip_cycle = ("wrong_region", "slot_occlusion", "order_swap", "semantic_confusion", "low_contrast_skip", "clutter_neighbor", "stable")
    cases: list[VisualText3Case] = []
    for round_index in range(round_count):
        ordered = list(phrases)
        rng.shuffle(ordered)
        for order, phrase in enumerate(ordered):
            scene_family = SCREENSHOT_SCENE_FAMILIES[(round_index * 3 + order) % len(SCREENSHOT_SCENE_FAMILIES)]
            stability = min(0.98, 0.24 + round_index * 0.045)
            slip = slip_cycle[(round_index * 5 + order * 2) % len(slip_cycle)]
            if round_index >= 12 and slip == "stable":
                slip = "stable"
            if round_index >= 15:
                slip = "stable" if (round_index + order) % 5 else "order_swap"
            if round_index >= 18:
                slip = "stable"
            case_id = f"visualtext5_r{round_index + 1:02d}_{order + 1:02d}_{scene_family}_{'_'.join(format(ord(ch), 'x') for ch in phrase)}"
            image_path, target_box, slot_boxes, regions = _make_screenshot_image(case_id, phrase, scene_family, order, round_index, output_root)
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
                    family=scene_family,
                    slip_kind=slip,
                    process_stability=stability,
                    image_path=image_path,
                    target_region_id=next(region.region_id for region in regions if region.phrase == phrase),
                    target_box=target_box,
                    slot_focus_boxes=slot_boxes,
                    regions=regions,
                )
            )
    return cases


def _audit_regions(regions: tuple[UIRegion, ...]) -> list[dict]:
    return [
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
        for region in regions
    ]


def _decorate(case: VisualText3Case, result: dict) -> dict:
    probe = {
        "tick": result["trace"][0]["tick"] - 1,
        "event_type": "visualtext5_screenshot_like_teacher_off_probe",
        "case_id": case.case_id,
        "scene_family": case.family,
        "source_package": str(SOURCE_PACKAGE),
        "source_exists": SOURCE_PACKAGE.exists(),
        "teacher_off_signal": _teacher_off_signal(),
        "real_screen_read": False,
        "actuator_enabled": False,
        "live_action_executed": False,
        "answer_payload": None,
        "policy": "synthetic_screenshot_like_scene_not_real_screen",
    }
    result["observation_event"]["screenshot_like_scene_family"] = case.family
    result["observation_event"]["real_screen_read"] = False
    result["observation_event"]["actuator_enabled"] = False
    result["observation_event"]["live_action_executed"] = False
    commit = {
        "tick": result["trace"][-1]["tick"] + 1,
        "event_type": "visualtext5_screenshot_reading_dryrun_commit",
        "case_id": case.case_id,
        "scene_family": case.family,
        "final_phrase": result["final_phrase"],
        "final_action": result["final_action"],
        "safe_sandbox_only": True,
        "dry_run_only": True,
        "real_screen_read": False,
        "actuator_enabled": False,
        "live_action_executed": False,
        "answer_payload": None,
        "policy": "commit_reading_result_only_no_desktop_action",
    }
    result["visualtext5_probe_event"] = probe
    result["visualtext5_dryrun_commit_event"] = commit
    result["ui_regions_for_audit_not_observation"] = _audit_regions(case.regions)
    result["scene_family"] = case.family
    result["trace"] = [probe, *result["trace"], commit]
    result["event_types"] = [event["event_type"] for event in result["trace"]]
    return result


def _round_summaries(cases: list[dict]) -> list[dict]:
    rows = []
    for round_index in sorted({case["round_index"] for case in cases}):
        group = [case for case in cases if case["round_index"] == round_index]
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


def _package_dict(cases: list[dict], round_summaries: list[dict]) -> dict:
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 VisualText-5 screenshot-like UI dry-run",
        "schema_id": SCHEMA_ID,
        "policy": PACKAGE_POLICY,
        "source_package": {
            "schema_id": "visual_text_ui_reading_random_retention_package/v4",
            "path": str(SOURCE_PACKAGE),
            "used_as": "soft retained UI reading, region focus, slot repair, and no-answer feedback prior",
        },
        "visualtext5_practice_events": [
            {
                "event_type": "visualtext5_screenshot_like_ui_reading_practice",
                "case_id": case["case_id"],
                "round_index": case["round_index"],
                "scene_family": case["scene_family"],
                "first_correct": case["first_correct"],
                "submitted_correct": case["submitted_correct"],
                "final_correct": case["final_correct"],
                "pre_submit_revised": case["pre_submit_revised"],
                "post_feedback_revised": case["post_feedback_revised"],
                "teacher_off_signal": case["teacher_off_signal"],
                "storage_policy": "screenshot_like_ui_reading_process_trace",
            }
            for case in cases
        ],
        "visualtext5_probe_events": [case["visualtext5_probe_event"] for case in cases],
        "visualtext5_observation_events": [case["observation_event"] for case in cases],
        "visualtext5_region_focus_events": [event for case in cases for event in case["region_focus_events"]],
        "visualtext5_slot_focus_events": [event for case in cases for event in case["slot_focus_events"]],
        "visualtext5_slot_feature_events": [event for case in cases for event in case["slot_feature_events"]],
        "visualtext5_region_candidate_events": [event for case in cases for event in case["region_candidate_events"]],
        "visualtext5_phrase_draft_events": [event for case in cases for event in case["phrase_draft_events"]],
        "visualtext5_quality_feeling_events": [event for case in cases for event in case["quality_feeling_events"]],
        "visualtext5_revision_events": [event for case in cases for event in case["revision_events"]],
        "visualtext5_feedback_events": [event for case in cases for event in case["feedback_events"]],
        "visualtext5_dryrun_commit_events": [case["visualtext5_dryrun_commit_event"] for case in cases],
        "visualtext5_round_summaries": round_summaries,
        "skill_growth_theory": {
            "composition_route": "VisualText-4 package -> synthetic screenshot scene -> region focus -> slot reading -> candidate competition -> feelings -> repair -> dry-run commit",
            "storage_boundary": "stores screenshot-like visual reading process traces only; observation payloads do not store phrase text",
            "teacher_role": "teacher-off probe has no phrase text; feedback has no answer_payload",
            "actuator_boundary": "no real screen read and no live desktop action",
        },
    }


def _rate(cases: list[dict], key: str) -> float:
    return _round4(sum(1 for case in cases if case[key]) / len(cases)) if cases else 0.0


def _build_payload(output_root: Path) -> dict:
    shadow = VisualText3ExperiencePackage()
    cases = [_decorate(case, _run_case(shadow, case, index)) for index, case in enumerate(_generate_cases(output_root))]
    round_summaries = _round_summaries(cases)
    package = _package_dict(cases, round_summaries)
    package_path = output_root / "visualtext5_skill_experience_package_v5.json"
    package_path.write_text(json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8")
    package_text = package_path.read_text(encoding="utf-8").lower()
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    revision_cases = [case for case in cases if case["pre_submit_revised"] or case["post_feedback_revised"]]
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    scene_repairs = {
        family: sum(1 for case in revision_cases if case["scene_family"] == family)
        for family in SCREENSHOT_SCENE_FAMILIES
    }
    observations = [case["observation_event"] for case in cases]
    required_events = {
        "visualtext5_screenshot_like_teacher_off_probe",
        "visualtext3_receive_visual_only_ui_scene",
        "visualtext3_select_ui_text_region",
        "visualtext3_extract_noisy_phrase_slot_focus",
        "visualtext3_compete_region_and_phrase_candidates",
        "visualtext3_draft_ui_phrase_label_from_region",
        "visualtext3_derive_realistic_ui_quality_feelings",
        "visualtext3_commit_ui_phrase_label",
        "visualtext5_screenshot_reading_dryrun_commit",
    }
    required_channels = {
        "region_target_grasp",
        "contrast_clarity",
        "occlusion_pressure",
        "clutter_pressure",
        "slot_match_score",
        "phrase_order_grasp",
        "phrase_semantic_grasp",
        "visual_uncertainty",
        "closure_pressure",
        "revision_readiness",
    }
    joined = json.dumps({"cases": cases, "package": package}, ensure_ascii=False)
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_visualtext4_package_exists": SOURCE_PACKAGE.exists(),
        "package_persisted": package_path.exists() and package_path.stat().st_size > 1000,
        "teacher_off_case_count_at_least_240": len(cases) >= 240,
        "all_12_phrase_classes_covered": {case["final_phrase"] for case in cases} == set(PHRASE_CLASSES),
        "all_8_scene_families_covered": {case["scene_family"] for case in cases} == set(SCREENSHOT_SCENE_FAMILIES),
        "visual_only_observations_contain_no_phrase_text": all(not _observation_has_phrase_text(event) for event in observations),
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_correct_improves": _rate(second_half, "first_correct") > _rate(first_half, "first_correct"),
        "last_round_first_correct_high": round_summaries[-1]["first_correct_rate"] >= 0.90,
        "revision_cases_at_least_120": len(revision_cases) >= 120,
        "post_feedback_repairs_at_least_48": len(post_feedback_cases) >= 48,
        "feedback_without_answer_payload": all(event.get("answer_payload") is None for case in cases for event in case["feedback_events"]),
        "dryrun_boundary_intact": all(
            case["visualtext5_dryrun_commit_event"]["safe_sandbox_only"]
            and case["visualtext5_dryrun_commit_event"]["dry_run_only"]
            and not case["visualtext5_dryrun_commit_event"]["real_screen_read"]
            and not case["visualtext5_dryrun_commit_event"]["actuator_enabled"]
            and not case["visualtext5_dryrun_commit_event"]["live_action_executed"]
            for case in cases
        ),
        "required_trace_events_present": all(required_events.issubset(set(case["event_types"])) for case in cases),
        "quality_channels_present": all(required_channels.issubset(set(case["feeling_channels"])) for case in cases),
        "package_is_process_not_ocr_or_phrase_table": package["policy"] == PACKAGE_POLICY and all(term not in package_text for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 5500,
        "round_count": len(round_summaries),
        "practice_count": len(cases),
        "phrase_class_count": len({case["final_phrase"] for case in cases}),
        "scene_family_count": len({case["scene_family"] for case in cases}),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "first_correct_count": sum(1 for case in cases if case["first_correct"]),
        "submitted_correct_count": sum(1 for case in cases if case["submitted_correct"]),
        "revision_count": len(revision_cases),
        "post_feedback_revision_count": len(post_feedback_cases),
        "scene_repair_counts": scene_repairs,
        "first_half_first_correct_rate": _rate(first_half, "first_correct"),
        "second_half_first_correct_rate": _rate(second_half, "first_correct"),
        "first_round_first_correct_rate": round_summaries[0]["first_correct_rate"],
        "last_round_first_correct_rate": round_summaries[-1]["first_correct_rate"],
        "experience_package_path": str(package_path.resolve()),
        "next_step": "DesktopText-13_screenshot_like_visual_only_dryrun_or_CommonSense-4",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 VisualText-5 screenshot-like UI dry-run",
        "purpose": "VisualText-5 tests whether retained UI-reading skill can read target phrases from richer synthetic screenshot-like scenes without real screen reading or live desktop action.",
        "practice_cases": cases,
        "round_summaries": round_summaries,
        "experience_package": package,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "This is a synthetic screenshot-like visual reading dry-run. It looks more like desktop/browser/chat screens, but it is generated locally and never reads the real screen.",
            "teacher_off_boundary": "Observation packets contain image paths, region boxes, and visual metadata only. Phrase text appears only after AP visual-reading draft events.",
            "dryrun_boundary": "The final commit is only a reading result. It never clicks, types, opens a browser, or touches the OS.",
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
    selected = payload["practice_cases"][:4] + payload["practice_cases"][100:104] + payload["practice_cases"][-4:]
    cards = []
    for case in selected:
        img = "screenshot_like_images/" + Path(case["image_path"]).name
        trace = "".join(f"<li>tick {event.get('tick')}: {_escape(event.get('event_type'))}</li>" for event in case["trace"][:24])
        cards.append(
            "<article class='card'>"
            f"<h3>{_escape(case['case_id'])}</h3>"
            f"<img src='{_escape(img)}' alt='synthetic screenshot-like UI scene'>"
            f"<p>Scene: <b>{_escape(case['scene_family'])}</b> | target: <code>{_escape(case['target_region_id'])}</code></p>"
            f"<p>Initial: {_escape(case['initial_region_id'])} / {_escape(case['initial_phrase'])}</p>"
            f"<p>Final: <b>{_escape(case['final_region_id'])}</b> / <b>{_escape(case['final_phrase'])}</b></p>"
            f"<p>Dry-run: real_screen_read=false, actuator_enabled=false, live_action_executed=false</p><ol class='trace'>{trace}</ol>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_escape(key)}: <b>{_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    scene_rows = "".join(f"<tr><td>{_escape(k)}</td><td>{v}</td></tr>" for k, v in summary["scene_repair_counts"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 VisualText-5 Screenshot-Like UI Dry-Run</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8fafc;color:#17202a}}header{{padding:34px 44px;background:#eef6ff;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:9px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:14px}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}img{{max-width:100%;border:1px solid #e7edf3;border-radius:8px}}.trace{{font-size:12px;color:#51606e}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 VisualText-5 Screenshot-Like UI Dry-Run</h1><p>{_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">Result<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">Cases<b>{summary['practice_count']}</b></div><div class="metric">Scenes<b>{summary['scene_family_count']}</b></div><div class="metric">Final correct<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">First curve<b>{summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}</b></div><div class="metric">Post repairs<b>{summary['post_feedback_revision_count']}</b></div></div></header>
<main>
<section class="panel"><h2>Beginner Boundary</h2><p>{_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_escape(payload['plain_explanation']['dryrun_boundary'])}</p><p>Package policy: <code>{_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>Round Curve</h2><table><thead><tr><th>Round</th><th>Cases</th><th>First</th><th>Submitted</th><th>Final</th><th>Repairs</th><th>Post Repairs</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>Scene Repairs</h2><table><thead><tr><th>Scene</th><th>Repair cases</th></tr></thead><tbody>{scene_rows}</tbody></table></section>
<section class="panel"><h2>Representative Traces</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>Acceptance Conditions</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 VisualText-5 Screenshot-Like UI Dry-Run",
        "",
        payload["purpose"],
        "",
        f"- Overall: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- Teacher-off cases: {summary['practice_count']}",
        f"- Scene families: {summary['scene_family_count']}",
        f"- Final correct: {summary['final_correct_count']}/{summary['practice_count']}",
        f"- First-half to second-half first-correct: {summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}",
        f"- First-round to last-round first-correct: {summary['first_round_first_correct_rate']} -> {summary['last_round_first_correct_rate']}",
        f"- Repairs / post-feedback repairs: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- Experience package: `{summary['experience_package_path']}`",
        f"- Package policy: `{payload['experience_package']['policy']}`",
        "",
        "## Boundary",
        "",
        payload["plain_explanation"]["for_beginner"],
        "",
        payload["plain_explanation"]["teacher_off_boundary"],
        "",
        payload["plain_explanation"]["dryrun_boundary"],
        "",
        "## Acceptance Conditions",
    ]
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#eef6ff")
    draw.text((42, 28), "APV2.1 VisualText-5 Screenshot-Like Dry-Run", fill="#17202a", font=title_font)
    draw.text((46, 78), "synthetic screenshot-like UI reading; no real screen read; no actuator", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("practice", str(summary["practice_count"])),
        ("scenes", str(summary["scene_family_count"])),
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


def run_visualtext5_screenshot_like_ui_dryrun(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "visualtext5_screenshot_like_ui_dryrun_latest.json",
        "html": output_root / "APV21_VisualText5_screenshot_like_ui_dryrun.html",
        "markdown": output_root / "APV21_VisualText5_screenshot_like_ui_dryrun.md",
        "summary_png": output_root / "APV21_VisualText5_summary.png",
        "final_report": FINAL_REPORT_DOC if output_dir is None else output_root / "ColdSave_VisualText5_screenshot_like_ui_dryrun_landing_report_20260603.md",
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
    print(json.dumps(run_visualtext5_screenshot_like_ui_dryrun()["summary"], ensure_ascii=False, indent=2))
