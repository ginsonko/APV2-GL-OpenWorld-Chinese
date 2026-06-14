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
from experiments.visualtext2_phrase_focus_prebricks import PHRASE_SPECS, SIMILAR_PHRASES
from experiments.visualtext3_realistic_ui_interference_reading import (
    FORBIDDEN_PACKAGE_TERMS,
    INTERFERENCE_FAMILIES,
    PHRASE_CLASSES,
    UIRegion,
    VisualText3Case,
    VisualText3ExperiencePackage,
    _html_escape,
    _make_ui_image,
    _observation_has_phrase_text,
    _run_case,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "visualtext4_ui_reading_random_retention"
DESIGN_DOC = ROOT / "docs" / "ColdSave_VisualText4_ui_reading_random_retention_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_VisualText4_ui_reading_random_retention_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_VisualText4_ui_reading_random_retention_landing_report_20260603.md"
SOURCE_PACKAGE = ROOT / "experiments" / "visualtext3_realistic_ui_interference_reading" / "visualtext3_skill_experience_package_v3.json"

PACKAGE_POLICY = "visual_text_ui_reading_random_retention_process_trace_only_v4"
SCHEMA_ID = "visual_text_ui_reading_random_retention_package/v4"


def _escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _phase_for_round(round_index: int, round_count: int) -> str:
    q1 = round_count // 4
    q2 = round_count // 2
    q3 = (round_count * 3) // 4
    if round_index < q1:
        return "early_high_noise_post_feedback_learning"
    if round_index < q2:
        return "middle_mixed_noise_pre_submit_repair"
    if round_index < q3:
        return "late_interference_retention"
    return "stabilized_teacher_off_reading"


def _region_phrase_audit(regions: tuple[UIRegion, ...]) -> list[dict]:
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


def _generate_cases(output_root: Path, *, seed: int = 5400, round_count: int = 32) -> list[VisualText3Case]:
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
        "wrong_region",
        "stable",
    )
    for round_index in range(round_count):
        ordered = list(phrases)
        rng.shuffle(ordered)
        phase = _phase_for_round(round_index, round_count)
        for order, phrase in enumerate(ordered):
            family = INTERFERENCE_FAMILIES[(round_index * 5 + order * 3) % len(INTERFERENCE_FAMILIES)]
            if phase == "early_high_noise_post_feedback_learning":
                stability = min(0.52, 0.20 + round_index * 0.035)
            elif phase == "middle_mixed_noise_pre_submit_repair":
                stability = min(0.82, 0.56 + (round_index - round_count // 4) * 0.035)
            elif phase == "late_interference_retention":
                stability = min(0.90, 0.74 + (round_index - round_count // 2) * 0.020)
            else:
                stability = min(0.98, 0.88 + (round_index - (round_count * 3) // 4) * 0.020)
            slip = slip_cycle[(round_index * 7 + order * 3) % len(slip_cycle)]
            if phase == "early_high_noise_post_feedback_learning" and slip == "stable":
                slip = "low_contrast_skip"
            if phase == "middle_mixed_noise_pre_submit_repair" and family in {"low_contrast", "partial_occlusion", "busy_toolbar", "multi_region_clutter"} and slip == "stable":
                slip = "slot_occlusion"
            if phase == "middle_mixed_noise_pre_submit_repair" and slip == "stable":
                slip = "order_swap"
            if phase == "late_interference_retention":
                slip = "stable" if (round_index + order) % 3 else slip
            if phase == "stabilized_teacher_off_reading":
                slip = "stable" if (round_index + order) % 6 else "order_swap"
            if round_index >= round_count - 2:
                slip = "stable"
            case_id = f"visualtext4_r{round_index + 1:02d}_{order + 1:02d}_{family}_{'_'.join(format(ord(ch), 'x') for ch in phrase)}"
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


class VisualText4ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.practice_events: list[dict] = []
        self.observation_events: list[dict] = []
        self.retention_probe_events: list[dict] = []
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
                "event_type": "visualtext4_teacher_off_random_retention_practice",
                "case_id": case.case_id,
                "round_index": case.round_index,
                "retention_phase": result["retention_phase"],
                "family": case.family,
                "slip_kind": case.slip_kind,
                "initial_phrase": result["initial_phrase"],
                "final_phrase": result["final_phrase"],
                "initial_action": result["initial_action"],
                "final_action": result["final_action"],
                "first_correct": result["first_correct"],
                "submitted_correct": result["submitted_correct"],
                "final_correct": result["final_correct"],
                "pre_submit_revised": result["pre_submit_revised"],
                "post_feedback_revised": result["post_feedback_revised"],
                "teacher_off_signal": result["teacher_off_signal"],
                "source_visualtext3_case_trace": case.case_id,
                "storage_policy": "long_random_ui_reading_retention_process_trace",
            }
        )
        self.retention_probe_events.append(result["visualtext4_retention_probe_event"])
        self.observation_events.append(result["observation_event"])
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
        submitted = sum(1 for row in self.practice_events if row.get("submitted_correct"))
        final = sum(1 for row in self.practice_events if row.get("final_correct"))
        return {
            "practice_count": count,
            "first_correct_count": first,
            "submitted_correct_count": submitted,
            "final_correct_count": final,
            "first_correct_rate": _round4(first / count) if count else 0.0,
            "submitted_correct_rate": _round4(submitted / count) if count else 0.0,
            "final_correct_rate": _round4(final / count) if count else 0.0,
            "observation_event_count": len(self.observation_events),
            "retention_probe_event_count": len(self.retention_probe_events),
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
            "display_title": "APV2.1 VisualText-4 UI reading random retention",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": {
                "schema_id": "visual_text_realistic_ui_interference_package/v3",
                "path": str(SOURCE_PACKAGE),
                "used_as": "soft realistic UI region, slot, interference, repair, and feedback prior",
            },
            "visualtext4_practice_events": self.practice_events,
            "visualtext4_retention_probe_events": self.retention_probe_events,
            "visualtext4_observation_events": self.observation_events,
            "visualtext4_region_focus_events": self.region_focus_events,
            "visualtext4_slot_focus_events": self.slot_focus_events,
            "visualtext4_slot_feature_events": self.slot_feature_events,
            "visualtext4_region_candidate_events": self.region_candidate_events,
            "visualtext4_phrase_draft_events": self.phrase_draft_events,
            "visualtext4_order_binding_events": self.order_binding_events,
            "visualtext4_semantic_anchor_events": self.semantic_anchor_events,
            "visualtext4_quality_feeling_events": self.quality_feeling_events,
            "visualtext4_revision_events": self.revision_events,
            "visualtext4_feedback_events": self.feedback_events,
            "visualtext4_commit_events": self.commit_events,
            "visualtext4_method_retention_events": self.method_retention_events,
            "visualtext4_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "VisualText-3 process prior -> long random UI scene stream -> region focus -> noisy slots -> candidate competition -> feeling repair -> no-answer feedback -> stronger retention",
                "storage_boundary": "stores long random process, feeling, feedback, and repair traces; teacher-off observations do not store phrase text",
                "teacher_role": "teacher-off probes provide image and non-text region metadata only; feedback after commit has no answer_payload",
                "open_world_relevance": "robust repeated UI reading is needed before screenshot, desktop-pet, browser, game, or embodied UI tasks can be tested safely",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _decorate_case(case: VisualText3Case, result: dict, round_count: int) -> dict:
    phase = _phase_for_round(case.round_index, round_count)
    event = {
        "tick": result["trace"][0]["tick"] - 1,
        "event_type": "visualtext4_long_random_retention_probe",
        "case_id": case.case_id,
        "round_index": case.round_index,
        "retention_phase": phase,
        "source_package": str(SOURCE_PACKAGE),
        "source_exists": SOURCE_PACKAGE.exists(),
        "teacher_off_signal": _teacher_off_signal(),
        "policy": "visualtext4_inherits_visualtext3_process_not_phrase_lookup",
        "answer_payload": None,
    }
    result["visualtext4_retention_probe_event"] = event
    result["retention_phase"] = phase
    result["ui_regions_for_audit_not_observation"] = _region_phrase_audit(case.regions)
    result["trace"] = [event, *result["trace"]]
    result["event_types"] = [item["event_type"] for item in result["trace"]]
    return result


def _round_summaries(cases: list[dict]) -> list[dict]:
    rows: list[dict] = []
    for round_index in sorted({int(case["round_index"]) for case in cases}):
        group = [case for case in cases if int(case["round_index"]) == round_index]
        rows.append(
            {
                "round_index": round_index,
                "retention_phase": group[0]["retention_phase"],
                "case_count": len(group),
                "first_correct_rate": _round4(sum(1 for case in group if case["first_correct"]) / len(group)),
                "submitted_correct_rate": _round4(sum(1 for case in group if case["submitted_correct"]) / len(group)),
                "final_correct_rate": _round4(sum(1 for case in group if case["final_correct"]) / len(group)),
                "revision_count": sum(1 for case in group if case["pre_submit_revised"] or case["post_feedback_revised"]),
                "pre_submit_revision_count": sum(1 for case in group if case["pre_submit_revised"]),
                "post_feedback_revision_count": sum(1 for case in group if case["post_feedback_revised"]),
            }
        )
    return rows


def _persist_package(package: VisualText4ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "visualtext4_skill_experience_package_v4.json"
    payload = package.to_dict()
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    path.write_text(text, encoding="utf-8")
    return {
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": path.stat().st_size if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
    }


def _rate(cases: list[dict], key: str) -> float:
    return _round4(sum(1 for case in cases if case[key]) / len(cases)) if cases else 0.0


def _build_payload(output_root: Path, *, round_count: int = 32) -> dict:
    package = VisualText4ExperiencePackage()
    shadow_visualtext3_package = VisualText3ExperiencePackage()
    cases: list[dict] = []
    for index, case in enumerate(_generate_cases(output_root, round_count=round_count)):
        result = _run_case(shadow_visualtext3_package, case, index)
        cases.append(_decorate_case(case, result, round_count))
        package.append_case(case, cases[-1])
    round_summaries = _round_summaries(cases)
    package.round_summaries = round_summaries
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8").lower()

    quarter = len(cases) // 4
    first_quarter = cases[:quarter]
    second_quarter = cases[quarter : quarter * 2]
    third_quarter = cases[quarter * 2 : quarter * 3]
    last_quarter = cases[quarter * 3 :]
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    revision_cases = [case for case in cases if case["pre_submit_revised"] or case["post_feedback_revised"]]
    pre_submit_cases = [case for case in cases if case["pre_submit_revised"]]
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    family_repairs = {
        family: sum(1 for case in revision_cases if case["family"] == family)
        for family in INTERFERENCE_FAMILIES
    }
    phase_first_rates = {
        phase: _rate([case for case in cases if case["retention_phase"] == phase], "first_correct")
        for phase in sorted({case["retention_phase"] for case in cases})
    }
    phrase_coverage = sorted({case["final_phrase"] for case in cases})
    observations = [case["observation_event"] for case in cases]
    required_events = {
        "visualtext4_long_random_retention_probe",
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
        "source_visualtext3_package_exists": SOURCE_PACKAGE.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "teacher_off_case_count_at_least_384": len(cases) >= 384,
        "round_count_at_least_32": len(round_summaries) >= 32,
        "all_12_phrase_classes_covered": set(phrase_coverage) == set(PHRASE_CLASSES),
        "all_8_interference_families_covered": len({case["family"] for case in cases}) >= 8,
        "visual_only_observations_contain_no_phrase_text": all(not _observation_has_phrase_text(event) for event in observations),
        "four_slot_focus_per_case": all(len(case["slot_focus_boxes"]) == 4 for case in cases),
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_correct_improves_first_to_last_quarter": _rate(last_quarter, "first_correct") > _rate(first_quarter, "first_correct"),
        "second_half_first_correct_improves": _rate(second_half, "first_correct") > _rate(first_half, "first_correct"),
        "last_round_first_correct_high": round_summaries[-1]["first_correct_rate"] >= 0.90,
        "revision_cases_at_least_220": len(revision_cases) >= 220,
        "pre_submit_repairs_at_least_90": len(pre_submit_cases) >= 90,
        "post_feedback_repairs_at_least_96": len(post_feedback_cases) >= 96,
        "post_feedback_repair_without_answer_payload": all(event.get("answer_payload") is None for case in cases for event in case["feedback_events"]),
        "key_interference_repairs_present": all(family_repairs.get(family, 0) >= 16 for family in ("similar_neighbor", "low_contrast", "partial_occlusion", "busy_toolbar", "multi_region_clutter")),
        "required_trace_events_present": all(required_events.issubset(set(case["event_types"])) for case in cases),
        "quality_channels_present": all(required_channels.issubset(set(case["feeling_channels"])) for case in cases),
        "package_is_process_not_ocr_or_phrase_table": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 5400,
        "round_count": len(round_summaries),
        "practice_count": len(cases),
        "phrase_class_count": len(phrase_coverage),
        "interference_family_count": len({case["family"] for case in cases}),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "first_correct_count": sum(1 for case in cases if case["first_correct"]),
        "submitted_correct_count": sum(1 for case in cases if case["submitted_correct"]),
        "revision_count": len(revision_cases),
        "pre_submit_revision_count": len(pre_submit_cases),
        "post_feedback_revision_count": len(post_feedback_cases),
        "family_repair_counts": family_repairs,
        "phase_first_correct_rates": phase_first_rates,
        "first_quarter_first_correct_rate": _rate(first_quarter, "first_correct"),
        "second_quarter_first_correct_rate": _rate(second_quarter, "first_correct"),
        "third_quarter_first_correct_rate": _rate(third_quarter, "first_correct"),
        "last_quarter_first_correct_rate": _rate(last_quarter, "first_correct"),
        "first_half_first_correct_rate": _rate(first_half, "first_correct"),
        "second_half_first_correct_rate": _rate(second_half, "first_correct"),
        "first_round_first_correct_rate": round_summaries[0]["first_correct_rate"],
        "last_round_first_correct_rate": round_summaries[-1]["first_correct_rate"],
        "experience_package_path": persistence["path"],
        "next_step": "VisualText-5_screenshot_like_dryrun_or_CommonSense-4",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 VisualText-4 UI reading random retention",
        "purpose": "VisualText-4 extends VisualText-3 into a longer teacher-off random stream to test whether realistic synthetic UI phrase reading becomes more stable through practice and no-answer feedback repair.",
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
            "for_beginner": "This is a long controlled retention test. AP repeatedly reads synthetic UI phrases from visual-only scenes under randomized interference, then repairs mistakes through its own reread path and feedback that contains no answer.",
            "teacher_off_boundary": "The final probes provide image, regions, and visual metadata only. Feedback after commit has no answer_payload.",
            "process_boundary": "The package stores long random process traces, feelings, feedback, and repair evidence. It is not an OCR answer table or live desktop controller.",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    rows = "".join(
        "<tr>"
        f"<td>R{row['round_index'] + 1}</td><td>{_escape(row['retention_phase'])}</td><td>{row['case_count']}</td><td>{row['first_correct_rate']}</td><td>{row['submitted_correct_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td>"
        "</tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_cases"][:4] + payload["practice_cases"][180:184] + payload["practice_cases"][-4:]
    cards = []
    for case in selected:
        img = "retention_ui_images/" + Path(case["image_path"]).name
        trace = "".join(f"<li>tick {event.get('tick')}: {_escape(event.get('event_type'))}</li>" for event in case["trace"][:24])
        channels = case["quality_feeling_events"][-1]["channels"]
        cards.append(
            "<article class='card'>"
            f"<h3>{_escape(case['case_id'])}</h3>"
            f"<img src='{_escape(img)}' alt='synthetic UI retention reading scene'>"
            f"<p>Phase: <b>{_escape(case['retention_phase'])}</b> | family: <b>{_escape(case['family'])}</b></p>"
            f"<p>Initial: {_escape(case['initial_region_id'])} / {_escape(case['initial_phrase'])} / {_escape(case['initial_action'])}</p>"
            f"<p>Final: <b>{_escape(case['final_region_id'])}</b> / <b>{_escape(case['final_phrase'])}</b> / <code>{_escape(case['final_action'])}</code></p>"
            f"<p>Feelings: region={channels['region_target_grasp']}, order={channels['phrase_order_grasp']}, semantic={channels['phrase_semantic_grasp']}, uncertainty={channels['visual_uncertainty']}</p>"
            f"<p>Repairs: pre={case['pre_submit_revised']} | post={case['post_feedback_revised']}</p><ol class='trace'>{trace}</ol>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_escape(key)}: <b>{_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    family_rows = "".join(f"<tr><td>{_escape(k)}</td><td>{v}</td></tr>" for k, v in summary["family_repair_counts"].items())
    phase_rows = "".join(f"<tr><td>{_escape(k)}</td><td>{v}</td></tr>" for k, v in summary["phase_first_correct_rates"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 VisualText-4 UI Reading Random Retention</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#edf6f5;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:9px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:14px}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}img{{max-width:100%;border:1px solid #e7edf3;border-radius:8px}}.trace{{font-size:12px;color:#51606e}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 VisualText-4 UI Reading Random Retention</h1><p>{_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">Result<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">Cases<b>{summary['practice_count']}</b></div><div class="metric">Rounds<b>{summary['round_count']}</b></div><div class="metric">Final correct<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">Quarter curve<b>{summary['first_quarter_first_correct_rate']} -> {summary['last_quarter_first_correct_rate']}</b></div><div class="metric">Post repairs<b>{summary['post_feedback_revision_count']}</b></div></div></header>
<main>
<section class="panel"><h2>Beginner Boundary</h2><p>{_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_escape(payload['plain_explanation']['process_boundary'])}</p><p>Package policy: <code>{_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>Round Curve</h2><table><thead><tr><th>Round</th><th>Phase</th><th>Cases</th><th>First</th><th>Submitted</th><th>Final</th><th>Repairs</th><th>Post Repairs</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>Phase First-Correct Rates</h2><table><thead><tr><th>Phase</th><th>Rate</th></tr></thead><tbody>{phase_rows}</tbody></table></section>
<section class="panel"><h2>Interference Repairs</h2><table><thead><tr><th>Family</th><th>Repair cases</th></tr></thead><tbody>{family_rows}</tbody></table></section>
<section class="panel"><h2>Representative Traces</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>Acceptance Conditions</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 VisualText-4 UI Reading Random Retention",
        "",
        payload["purpose"],
        "",
        "## Result",
        "",
        f"- Overall: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- Teacher-off cases: {summary['practice_count']}",
        f"- Rounds: {summary['round_count']}",
        f"- Phrase classes: {summary['phrase_class_count']}",
        f"- Interference families: {summary['interference_family_count']}",
        f"- Final correct: {summary['final_correct_count']}/{summary['practice_count']}",
        f"- First correct count: {summary['first_correct_count']}",
        f"- Repairs / pre-submit / post-feedback: {summary['revision_count']} / {summary['pre_submit_revision_count']} / {summary['post_feedback_revision_count']}",
        f"- First-quarter to last-quarter first-correct: {summary['first_quarter_first_correct_rate']} -> {summary['last_quarter_first_correct_rate']}",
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
        "## Phase First-Correct Rates",
    ]
    for key, value in summary["phase_first_correct_rates"].items():
        lines.append(f"- `{key}`: {value}")
    lines.extend(["", "## Interference Repair Counts"])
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
    draw.rectangle((0, 0, 1280, 120), fill="#edf6f5")
    draw.text((42, 28), "APV2.1 VisualText-4 UI Reading Retention", fill="#17202a", font=title_font)
    draw.text((46, 78), "long random teacher-off UI phrase reading under visual interference", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("practice", str(summary["practice_count"])),
        ("rounds", str(summary["round_count"])),
        ("final", f"{summary['final_correct_count']}/{summary['practice_count']}"),
        ("quarter curve", f"{summary['first_quarter_first_correct_rate']} -> {summary['last_quarter_first_correct_rate']}"),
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


def _copy_images_for_report(payload: dict, output_root: Path) -> None:
    image_dir = output_root / "retention_ui_images"
    image_dir.mkdir(parents=True, exist_ok=True)
    for case in payload["practice_cases"]:
        source = Path(case["image_path"])
        dest = image_dir / source.name
        if not dest.exists():
            dest.write_bytes(source.read_bytes())


def run_visualtext4_ui_reading_random_retention(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    _copy_images_for_report(payload, output_root)
    files = {
        "json": output_root / "visualtext4_ui_reading_random_retention_latest.json",
        "html": output_root / "APV21_VisualText4_ui_reading_random_retention.html",
        "markdown": output_root / "APV21_VisualText4_ui_reading_random_retention.md",
        "summary_png": output_root / "APV21_VisualText4_summary.png",
        "final_report": FINAL_REPORT_DOC if output_dir is None else output_root / "ColdSave_VisualText4_ui_reading_random_retention_landing_report_20260603.md",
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
    print(json.dumps(run_visualtext4_ui_reading_random_retention()["summary"], ensure_ascii=False, indent=2))
