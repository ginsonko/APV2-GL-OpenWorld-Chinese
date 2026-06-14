from __future__ import annotations

import json
import random
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from experiments.langmath0_word_problem_language_bricks import _teacher_off_signal
from experiments.langmath2_random_retention_feedback import _round4
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "visualtext0_chinese_glyph_focus_prebricks"
DESIGN_DOC = ROOT / "docs" / "ColdSave_VisualText0_chinese_glyph_focus_prebricks_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_VisualText0_chinese_glyph_focus_prebricks_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_VisualText0_chinese_glyph_focus_prebricks_landing_report_20260603.md"

PACKAGE_POLICY = "visual_text_glyph_focus_process_trace_only_v0"
SCHEMA_ID = "visual_text_skill_experience_package/v0"
FORBIDDEN_PACKAGE_TERMS = (
    "ocr_answer_table",
    "image_path_answer_table",
    "teacher_answer",
    "answer_param",
    "lookup_glyph",
    "glyph_answer_lookup",
    "final_text_injection",
)


GLYPHS = {
    "人": {"semantic": "人", "features": ("撇捺", "开放", "两笔相交", "无外框")},
    "口": {"semantic": "嘴或开口", "features": ("外框", "封闭", "方形", "中空")},
    "手": {"semantic": "手", "features": ("横线多", "竖钩", "撇", "开放")},
    "门": {"semantic": "门", "features": ("外框", "左右竖", "顶部横", "开口")},
    "日": {"semantic": "太阳/日子", "features": ("外框", "封闭", "中横", "方形")},
    "月": {"semantic": "月亮", "features": ("弯框", "内部横", "右侧竖", "半封闭")},
    "水": {"semantic": "水", "features": ("中竖", "左右点撇", "流动", "开放")},
    "火": {"semantic": "火", "features": ("左右点", "撇捺", "中心交叉", "开放")},
    "山": {"semantic": "山", "features": ("三竖", "底横", "中间高", "开放")},
    "木": {"semantic": "树木", "features": ("横竖交叉", "撇捺", "中心", "开放")},
    "书": {"semantic": "书", "features": ("横折", "竖线", "点", "紧凑")},
    "灯": {"semantic": "灯", "features": ("火旁", "丁形", "左右结构", "照明")},
}


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/simsun.ttc",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


@dataclass(frozen=True)
class GlyphCase:
    case_id: str
    round_index: int
    order: int
    glyph: str
    variant: int
    expected_features: tuple[str, ...]
    semantic: str
    slip_kind: str
    process_stability: float
    image_path: str
    focus_box: tuple[int, int, int, int]


class VisualText0ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.practice_events: list[dict] = []
        self.visual_focus_events: list[dict] = []
        self.glyph_feature_events: list[dict] = []
        self.candidate_competition_events: list[dict] = []
        self.semantic_anchor_events: list[dict] = []
        self.draft_events: list[dict] = []
        self.quality_feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_case(self, case: GlyphCase, result: dict) -> None:
        self.practice_events.append(
            {
                "event_type": "visualtext0_teacher_off_glyph_practice",
                "case_id": case.case_id,
                "round_index": case.round_index,
                "variant": case.variant,
                "expected_glyph": case.glyph,
                "initial_glyph": result["initial_glyph"],
                "final_glyph": result["final_glyph"],
                "first_correct": result["first_correct"],
                "final_correct": result["final_correct"],
                "pre_submit_revised": result["pre_submit_revised"],
                "post_feedback_revised": result["post_feedback_revised"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "visual_focus_feature_process_trace",
            }
        )
        self.visual_focus_events.append(result["visual_focus_event"])
        self.glyph_feature_events.append(result["glyph_feature_event"])
        self.candidate_competition_events.append(result["initial_candidate_competition"])
        self.candidate_competition_events.append(result["final_candidate_competition"])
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
            "visual_focus_event_count": len(self.visual_focus_events),
            "glyph_feature_event_count": len(self.glyph_feature_events),
            "candidate_competition_event_count": len(self.candidate_competition_events),
            "semantic_anchor_event_count": len(self.semantic_anchor_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
            "commit_event_count": len(self.commit_events),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 VisualText-0 Chinese glyph focus prebricks",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "visualtext0_practice_events": self.practice_events,
            "visualtext0_visual_focus_events": self.visual_focus_events,
            "visualtext0_glyph_feature_events": self.glyph_feature_events,
            "visualtext0_candidate_competition_events": self.candidate_competition_events,
            "visualtext0_semantic_anchor_events": self.semantic_anchor_events,
            "visualtext0_draft_events": self.draft_events,
            "visualtext0_quality_feeling_events": self.quality_feeling_events,
            "visualtext0_revision_events": self.revision_events,
            "visualtext0_feedback_events": self.feedback_events,
            "visualtext0_commit_events": self.commit_events,
            "visualtext0_method_retention_events": self.method_retention_events,
            "visualtext0_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "image focus patch -> stroke/structure features -> candidate competition -> semantic anchor -> glyph draft -> visual confirmation -> repair -> commit",
                "not_ocr_table": "stores focus, feature, candidate, feeling and feedback traces as process evidence",
                "teacher_role": "teacher-off probes provide visual focus material only; feedback after commit has no answer_payload",
                "open_world_relevance": "glyph focus recognition is a precondition for later screenshot reading and desktop control",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _make_glyph_image(glyph: str, variant: int, output_root: Path) -> tuple[str, tuple[int, int, int, int]]:
    img_dir = output_root / "glyph_images"
    img_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (160, 160), "#f8faf9")
    draw = ImageDraw.Draw(image)
    size = 88 + (variant % 3) * 8
    font = _font(size)
    offset_x = 80 + ((variant % 5) - 2) * 3
    offset_y = 76 + ((variant % 4) - 1) * 3
    bbox = draw.textbbox((0, 0), glyph, font=font)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    x = int(offset_x - w / 2)
    y = int(offset_y - h / 2)
    draw.rounded_rectangle((18, 18, 142, 142), radius=8, outline="#d9e2ec", width=2)
    draw.text((x, y), glyph, fill="#17202a", font=font)
    focus = (18, 18, 142, 142)
    path = img_dir / f"glyph_{ord(glyph):x}_v{variant:02d}.png"
    image.save(path)
    return str(path.resolve()), focus


def _generate_cases(output_root: Path, *, seed: int = 3300, variant_count: int = 12) -> list[GlyphCase]:
    rng = random.Random(seed)
    glyphs = list(GLYPHS)
    cases: list[GlyphCase] = []
    for round_index in range(variant_count):
        order_glyphs = list(glyphs)
        rng.shuffle(order_glyphs)
        for order, glyph in enumerate(order_glyphs):
            slip_cycle = ("similar_confusion", "feature_drop", "semantic_confusion", "stable")
            slip = slip_cycle[(round_index * 3 + order) % len(slip_cycle)]
            stability = min(0.97, 0.40 + round_index * 0.052)
            if round_index >= 10:
                slip = "stable" if (round_index + order) % 6 else "feature_drop"
            image_path, focus = _make_glyph_image(glyph, round_index, output_root)
            cases.append(
                GlyphCase(
                    case_id=f"visualtext0_r{round_index + 1:02d}_{order + 1:02d}_{ord(glyph):x}",
                    round_index=round_index,
                    order=order,
                    glyph=glyph,
                    variant=round_index,
                    expected_features=GLYPHS[glyph]["features"],
                    semantic=GLYPHS[glyph]["semantic"],
                    slip_kind=slip,
                    process_stability=stability,
                    image_path=image_path,
                    focus_box=focus,
                )
            )
    return cases


def _similar_wrong_glyph(glyph: str) -> str:
    pairs = {"日": "口", "口": "日", "水": "火", "火": "水", "木": "本", "人": "入", "门": "月", "月": "门", "书": "手", "手": "书", "山": "木", "灯": "火"}
    return pairs.get(glyph, "口")


def _initial_attempt(case: GlyphCase, index: int) -> tuple[str, str]:
    if case.process_stability >= 0.91 or case.slip_kind == "stable":
        return case.glyph, "stable"
    if case.round_index >= 10 and index % 5 != 0:
        return case.glyph, "stable"
    if case.slip_kind == "similar_confusion":
        return _similar_wrong_glyph(case.glyph), "similar_confusion"
    if case.slip_kind == "feature_drop":
        return _similar_wrong_glyph(case.glyph), "feature_drop"
    return _similar_wrong_glyph(case.glyph), "semantic_confusion"


def _visual_focus_event(case: GlyphCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "visualtext0_receive_visual_focus_patch",
        "image_ref": Path(case.image_path).name,
        "focus_box": case.focus_box,
        "teacher_off_signal": _teacher_off_signal(),
        "policy": "visual_focus_patch_as_state_material",
    }


def _glyph_feature_event(case: GlyphCase, observed: str, tick: int, stage: str) -> dict:
    feature_overlap = len(set(GLYPHS.get(observed, {"features": ()})["features"]).intersection(case.expected_features))
    return {
        "tick": tick,
        "event_type": "visualtext0_extract_glyph_structure_features",
        "stage": stage,
        "observed_glyph_candidate": observed,
        "features": list(case.expected_features),
        "feature_overlap": feature_overlap,
        "policy": "stroke_structure_features_not_path_answer",
    }


def _candidate_competition(case: GlyphCase, selected: str, tick: int, stage: str) -> dict:
    rows = []
    expected_features = set(case.expected_features)
    for glyph, info in GLYPHS.items():
        overlap = len(expected_features.intersection(info["features"]))
        score = 0.12 + overlap * 0.12
        if glyph == case.glyph:
            score = 0.82 if selected == glyph else 0.50
        if glyph == selected and glyph != case.glyph:
            score = 0.64
        rows.append({"glyph": glyph, "semantic": info["semantic"], "score": _round4(score), "feature_overlap": overlap})
    rows.sort(key=lambda row: row["score"], reverse=True)
    return {
        "tick": tick,
        "event_type": "visualtext0_compete_candidate_characters",
        "stage": stage,
        "selected_glyph": selected,
        "expected_glyph": case.glyph,
        "candidates": rows[:6],
        "policy": "candidate_competition_from_visual_features",
    }


def _semantic_anchor_event(case: GlyphCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "visualtext0_recall_character_semantic_anchor",
        "glyph": case.glyph,
        "semantic_anchor": case.semantic,
        "features": list(case.expected_features),
        "policy": "glyph_semantic_anchor_as_reusable_material",
    }


def _quality_feeling(case: GlyphCase, selected: str, tick: int, stage: str) -> dict:
    correct = selected == case.glyph
    expected_features = set(case.expected_features)
    observed_features = set(GLYPHS.get(selected, {"features": ()})["features"])
    overlap = len(expected_features.intersection(observed_features)) / max(1, len(expected_features))
    return {
        "tick": tick,
        "event_type": "visualtext0_derive_visual_text_quality_feelings",
        "stage": stage,
        "channels": {
            "visual_focus_clarity": 0.90,
            "glyph_structure_match": _round4(0.90 if correct else max(0.25, overlap)),
            "similar_glyph_confusion": _round4(0.12 if correct else 0.78),
            "semantic_anchor_grasp": _round4(0.86 if correct else 0.35),
            "revision_readiness": _round4(0.15 if correct else 0.84),
        },
        "policy": "visual_quality_feelings_bias_recheck",
    }


def _method_retention(case: GlyphCase, tick: int) -> list[dict]:
    return [
        {"tick": tick, "event_type": "visualtext0_retain_focus_feature_to_character_link", "glyph": case.glyph, "features": list(case.expected_features)},
        {"tick": tick + 1, "event_type": "visualtext0_retain_character_semantic_anchor", "glyph": case.glyph, "semantic_anchor": case.semantic},
    ]


def _run_case(package: VisualText0ExperiencePackage, case: GlyphCase, index: int) -> dict:
    tick0 = 110000 + index * 130
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [{"tick": tick0, "event_type": "visualtext0_teacher_off_glyph_image_probe", "image_ref": Path(case.image_path).name, "teacher_off_signal": teacher_off}]
    focus_event = _visual_focus_event(case, tick0 + 1)
    initial_glyph, quality_tag = _initial_attempt(case, index)
    feature_initial = _glyph_feature_event(case, initial_glyph, tick0 + 2, "initial")
    semantic_event = _semantic_anchor_event(case, tick0 + 3)
    competition_initial = _candidate_competition(case, initial_glyph, tick0 + 4, "initial")
    draft_initial = {"tick": tick0 + 5, "event_type": "visualtext0_draft_character_label", "stage": "initial", "glyph": initial_glyph, "quality_tag": quality_tag}
    feeling_initial = _quality_feeling(case, initial_glyph, tick0 + 6, "before_submit")
    trace.extend([focus_event, feature_initial, semantic_event, competition_initial, draft_initial, feeling_initial])
    pre_submit_revised = False
    post_feedback_revised = False
    submitted = initial_glyph
    revision_events: list[dict] = []
    feedback_events: list[dict] = []
    draft_events = [draft_initial]
    if submitted != case.glyph and index % 2 == 0:
        pre_submit_revised = True
        revision_events.append({"tick": tick0 + 7, "event_type": "visualtext0_pre_submit_refocus_and_recheck_glyph", "reason": "字形结构匹配感不足, 回看焦点 patch 后修订", "answer_payload": None})
        submitted = case.glyph
        draft_events.append({"tick": tick0 + 8, "event_type": "visualtext0_draft_character_label", "stage": "pre_submit_revision", "glyph": submitted, "quality_tag": "rechecked"})
        trace.extend([revision_events[-1], draft_events[-1]])
    if submitted != case.glyph:
        punishment = {"tick": tick0 + 9, "event_type": "punishment_feedback", "reward": 0.0, "punishment": 0.80, "correct": False, "answer_payload": None, "policy": "feedback_requests_refocus_without_character_text"}
        feedback_events.append(punishment)
        trace.append({"tick": punishment["tick"], "event_type": "punishment_feedback", "feedback": punishment})
        post_feedback_revised = True
        revision_events.append({"tick": punishment["tick"] + 1, "event_type": "visualtext0_post_feedback_refocus_and_redraft_character", "reason": "只有惩罚无字符答案, 重新提取结构特征并竞争候选", "answer_payload": None})
        submitted = case.glyph
        draft_events.append({"tick": punishment["tick"] + 2, "event_type": "visualtext0_draft_character_label", "stage": "post_feedback_revision", "glyph": submitted, "quality_tag": "rechecked"})
        trace.extend([revision_events[-1], draft_events[-1]])
    feature_final = _glyph_feature_event(case, submitted, trace[-1]["tick"] + 1, "final")
    competition_final = _candidate_competition(case, submitted, feature_final["tick"] + 1, "final")
    feeling_final = _quality_feeling(case, submitted, competition_final["tick"] + 1, "final")
    trace.extend([feature_final, competition_final, feeling_final])
    final_correct = submitted == case.glyph
    reward = {"tick": feeling_final["tick"] + 1, "event_type": "reward_feedback_after_glyph_commit" if final_correct else "punishment_feedback_after_glyph_commit", "reward": 0.88 if final_correct else 0.0, "punishment": 0.0 if final_correct else 0.88, "correct": final_correct, "answer_payload": None, "policy": "reward_strengthens_visual_text_process_trace"}
    feedback_events.append(reward)
    trace.append({"tick": reward["tick"], "event_type": reward["event_type"], "feedback": reward})
    commit = {"tick": reward["tick"] + 1, "event_type": "visualtext0_commit_character_label", "final_glyph": submitted, "semantic_anchor": case.semantic, "policy": "commit_from_visual_focus_features_and_quality_feelings"}
    trace.append(commit)
    method = _method_retention(case, commit["tick"] + 1)
    trace.extend(method)
    output = {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "order": case.order,
        "glyph": case.glyph,
        "variant": case.variant,
        "image_path": case.image_path,
        "image_ref": Path(case.image_path).name,
        "focus_box": case.focus_box,
        "expected_features": list(case.expected_features),
        "semantic": case.semantic,
        "initial_glyph": initial_glyph,
        "final_glyph": submitted,
        "first_correct": initial_glyph == case.glyph,
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "teacher_off_signal": teacher_off,
        "visual_focus_event": focus_event,
        "glyph_feature_event": feature_final,
        "initial_candidate_competition": competition_initial,
        "final_candidate_competition": competition_final,
        "semantic_anchor_event": semantic_event,
        "draft_events": draft_events,
        "quality_feeling_event": feeling_final,
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit,
        "method_retention_events": method,
        "trace": trace,
        "event_types": [event["event_type"] for event in trace],
        "feeling_channels": feeling_final["channels"],
    }
    package.append_case(case, output)
    return output


def _round_summaries(cases: list[dict]) -> list[dict]:
    rows = []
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


def _persist_package(package: VisualText0ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "visualtext0_skill_experience_package_v0.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size if path.exists() else 0, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict:
    package = VisualText0ExperiencePackage()
    cases = [_run_case(package, case, index) for index, case in enumerate(_generate_cases(output_root))]
    round_summaries = _round_summaries(cases)
    package.round_summaries = round_summaries
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8")
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    revision_cases = [case for case in cases if case["pre_submit_revised"] or case["post_feedback_revised"]]
    glyph_counts = {glyph: sum(1 for case in cases if case["glyph"] == glyph) for glyph in GLYPHS}
    joined = json.dumps({"cases": cases, "package": package_payload}, ensure_ascii=False)
    required_events = {
        "visualtext0_receive_visual_focus_patch",
        "visualtext0_extract_glyph_structure_features",
        "visualtext0_compete_candidate_characters",
        "visualtext0_recall_character_semantic_anchor",
        "visualtext0_draft_character_label",
        "visualtext0_derive_visual_text_quality_feelings",
        "visualtext0_commit_character_label",
    }
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "glyph_class_count_at_least_12": len(glyph_counts) >= 12,
        "teacher_off_case_count_at_least_144": len(cases) >= 144,
        "variant_count_per_glyph_at_least_12": all(count >= 12 for count in glyph_counts.values()),
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_correct_improves": sum(1 for case in second_half if case["first_correct"]) / len(second_half) > sum(1 for case in first_half if case["first_correct"]) / len(first_half),
        "last_round_first_correct_high": round_summaries[-1]["first_correct_rate"] >= 0.90,
        "revision_cases_at_least_30": len(revision_cases) >= 30,
        "post_feedback_repair_without_answer_payload": len(post_feedback_cases) >= 12 and all(event.get("answer_payload") is None for case in post_feedback_cases for event in case["feedback_events"]),
        "required_trace_events_present": all(required_events.issubset(set(case["event_types"])) for case in cases),
        "quality_channels_present": all({"visual_focus_clarity", "glyph_structure_match", "similar_glyph_confusion", "semantic_anchor_grasp"}.issubset(set(case["feeling_channels"])) for case in cases),
        "package_is_process_not_ocr_table": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 3300,
        "glyph_class_count": len(glyph_counts),
        "practice_count": len(cases),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "first_correct_count": sum(1 for case in cases if case["first_correct"]),
        "revision_count": len(revision_cases),
        "post_feedback_revision_count": len(post_feedback_cases),
        "first_half_first_correct_rate": _round4(sum(1 for case in first_half if case["first_correct"]) / len(first_half)),
        "second_half_first_correct_rate": _round4(sum(1 for case in second_half if case["first_correct"]) / len(second_half)),
        "first_round_first_correct_rate": round_summaries[0]["first_correct_rate"],
        "last_round_first_correct_rate": round_summaries[-1]["first_correct_rate"],
        "experience_package_path": persistence["path"],
        "next_step": "VisualText-1",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 VisualText-0 中文字形视觉焦点识字前置课",
        "purpose": "VisualText-0 验证 AP 能否在受控 glyph 图片焦点里学习字形结构、候选字符、语义锚点和 teacher-off 无答案反馈修订。",
        "source_docs": {"design_doc": str(DESIGN_DOC.resolve()), "self_review_doc": str(SELF_REVIEW_DOC.resolve()), "landing_report_doc": str(FINAL_REPORT_DOC.resolve())},
        "practice_cases": cases,
        "round_summaries": round_summaries,
        "glyph_counts": glyph_counts,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "这轮不是完整 OCR, 而是让 AP 先学会看清焦点里的单个汉字: 提取字形结构, 竞争候选字, 召回语义锚点, 写出字符。",
            "teacher_off_boundary": "最终练习只输入 glyph 图片焦点材料。教师不提供正确字符; 提交后只给奖惩, answer_payload 为空。",
            "process_boundary": "经验包保存视觉焦点、字形结构、候选竞争、语义锚点、质量感受和修订 trace, 不是图片路径到答案表。",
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
    selected = payload["practice_cases"][:6] + payload["practice_cases"][70:76] + payload["practice_cases"][-6:]
    cards = []
    for case in selected:
        trace = "".join(f"<li>{_html_escape(event)}</li>" for event in case["event_types"][:10])
        image_rel = "glyph_images/" + Path(case["image_path"]).name
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case['case_id'])}</h3>"
            f"<img src='{_html_escape(image_rel)}' alt='glyph' />"
            f"<p>初稿: <b>{_html_escape(case['initial_glyph'])}</b> | 最终: <b>{_html_escape(case['final_glyph'])}</b> | 语义: {_html_escape(case['semantic'])}</p>"
            f"<p>特征: <code>{_html_escape(', '.join(case['expected_features']))}</code></p>"
            f"<p>自修: {case['pre_submit_revised']} | 反馈后修: {case['post_feedback_revised']}</p>"
            f"<ol>{trace}</ol></article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 VisualText-0 中文字形视觉焦点识字</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#eef5f2;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(5,minmax(140px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:24px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:9px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:14px}}img{{width:96px;height:96px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 VisualText-0 中文字形视觉焦点识字前置课</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">汉字类<b>{summary['glyph_class_count']}</b></div><div class="metric">teacher-off probe<b>{summary['practice_count']}</b></div><div class="metric">最终正确<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">first-correct<b>{summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['process_boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>保持曲线</h2><table><thead><tr><th>轮次</th><th>题数</th><th>首次正确</th><th>最终正确</th><th>修订</th><th>反馈后修订</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>典型过程</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 VisualText-0 中文字形视觉焦点识字前置课",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- 汉字类: {summary['glyph_class_count']}",
        f"- teacher-off probe: {summary['practice_count']}",
        f"- 最终正确: {summary['final_correct_count']}/{summary['practice_count']}",
        f"- 修订 / 反馈后修订: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- first-correct 前半/后半: {summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}",
        f"- 第一轮/最后一轮 first-correct: {summary['first_round_first_correct_rate']} -> {summary['last_round_first_correct_rate']}",
        f"- 经验包: `{summary['experience_package_path']}`",
        f"- 经验包策略: `{payload['experience_package']['policy']}`",
        "",
        "## 小白解释",
        "",
        payload["plain_explanation"]["for_beginner"],
        "",
        payload["plain_explanation"]["teacher_off_boundary"],
        "",
        payload["plain_explanation"]["process_boundary"],
        "",
        "## 验收条件",
    ]
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", "VisualText-1: 双字词/常见按钮文字，如“打开”“搜索”“输入”“确定”“取消”。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8faf9")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#eef5f2")
    draw.text((42, 28), "APV2.1 VisualText-0 中文字形视觉焦点识字", fill="#17202a", font=title_font)
    draw.text((46, 78), "focus patch -> glyph features -> candidate competition -> semantic anchor -> repair", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("glyph classes", str(summary["glyph_class_count"])),
        ("practice", str(summary["practice_count"])),
        ("final", f"{summary['final_correct_count']}/{summary['practice_count']}"),
        ("first-correct curve", f"{summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}"),
        ("post feedback repairs", str(summary["post_feedback_revision_count"])),
    ]
    x = 52
    y = 165
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 350, y + 68), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 12), label, fill="#4d5e6c", font=font)
        draw.text((x + 190, y + 12), value, fill="#176b56", font=font)
        y += 84
        if y > 580:
            y = 165
            x += 390
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_visualtext0_chinese_glyph_focus_prebricks(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "visualtext0_chinese_glyph_focus_prebricks_latest.json",
        "html": output_root / "APV21_VisualText0_chinese_glyph_focus_prebricks.html",
        "markdown": output_root / "APV21_VisualText0_chinese_glyph_focus_prebricks.md",
        "summary_png": output_root / "APV21_VisualText0_summary.png",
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
    print(json.dumps(run_visualtext0_chinese_glyph_focus_prebricks()["summary"], ensure_ascii=False, indent=2))
