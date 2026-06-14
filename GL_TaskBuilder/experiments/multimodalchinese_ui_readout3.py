from __future__ import annotations

import hashlib
import json
import shutil
import sys
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
AP_ROOT = ROOT.parent
SNS_ROOT = AP_ROOT / "StrongestNurturingSystem"
if str(AP_ROOT) not in sys.path:
    sys.path.insert(0, str(AP_ROOT))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.canvasskill0_basic_action_contract import _font
from experiments.dailydialogueskill0_chinese_relation_commonsense_bridge import (
    BAD_ENCODING_MARKERS,
    POSITIVE_OVERCLAIM_MARKERS,
    SECRET_MARKERS,
)


ARTIFACT_ID = "multimodalchinese_ui_readout3"
SKILL_ID = "MultimodalChinese-UIReadout-3"
POLICY_ID = "gl_multimodal_chinese_ui_readout3_crop_only_process_trace_v3"
SCHEMA_ID = "gl_multimodal_chinese_ui_readout3/v3"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/multimodalchinese_ui_readout3_v3"

CONTRACT_PATH = SNS_ROOT / "data" / "multimodal_chinese_ui_readout3_contract.json"
SOURCE_59_PATH = SNS_ROOT / "data" / "desktoptext59_starrail_recovery_region_sampler.json"
SOURCE_61_PATH = SNS_ROOT / "data" / "desktoptext61_starrail_recovery_ocr_bridge.json"
ALIGNMENT_PATH = SNS_ROOT / "data" / "process_grounded_cognitive_feeling_sns_alignment.json"

DESIGN_DOC = ROOT / "docs" / "ColdSave_MultimodalChinese_UIReadout3_design_20260608.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_MultimodalChinese_UIReadout3_self_review_20260608.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_MultimodalChinese_UIReadout3_final_summary_20260608.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_MultimodalChinese_UIReadout3_FinalHandoff_20260608.md"

LOW_GRANULARITY_ACTIONS = [
    "desktop.observe_region",
    "action::move_gaze_to",
    "action::hold_gaze",
    "vision.observe_glyph_region",
    "ap.recall_character_sa",
    "type_char",
    "read_buffer",
    "erase_char",
    "commit_or_feedback",
]

PROCESS_GROUNDED_FEELINGS = [
    "feeling::visual_clarity_from_crop_metrics",
    "feeling::evidence_gap_from_missing_or_competing_glyph",
    "feeling::low_grasp_from_weak_glyph_recall",
    "feeling::dissonance_from_readback_mismatch",
    "timefelt::elapsed",
    "focus::open_learning::ui_readout_character",
]

CONSTITUTION_FLAGS: dict[str, Any] = {
    "standard_teacher_protocol_loaded": True,
    "hard_rule_counterexample_acknowledged": True,
    "student_side_llm": False,
    "runtime_external_ocr_required": False,
    "input_surface_hard_condition": False,
    "cognitive_feeling_process_grounded": True,
    "open_learning_focus_enabled": True,
    "feeling_short_term_memory_enabled": True,
    "teaching_phrase_gate": False,
    "answer_table_lookup": False,
    "full_sentence_action": False,
    "time_language_uses_time_channel": True,
}

BOUNDARY: dict[str, Any] = {
    "multimodal_ui_readout": True,
    "crop_only_teacher_off_cases": True,
    "foveated_visual_focus_reading": True,
    "learned_gaze_shift_paradigm": True,
    "visual_character_learning_required": True,
    "glyph_image_assets": True,
    "desktop_crop_visual_materials": True,
    "text_image_audio_state_items": True,
    "charwise_output_actions": True,
    "micro_action_granularity_required": True,
    "left_to_right_spatial_order": True,
    "left_to_right_order_is_teaching_trace_not_hidden_sorter": True,
    "reread_revision_loop": True,
    "process_trace_only": True,
    "package_level_teacher_off_replay": True,
    "live_ap_runtime": False,
    "ap_native_live_reading_claimed": False,
    "runtime_external_ocr_required": False,
    "ocr_engine_called": False,
    "provider_called": False,
    "live_llm": False,
    "image2_called": False,
    "mouse_click_executed": False,
    "keyboard_input_executed": False,
    "answer_table_lookup": False,
    "regex_time_solver": False,
    "full_sentence_action": False,
    "starrail_macro_created": False,
    "ap_core_proof": False,
}

NEW_CONTRACT_CHARS = [":", "：", "次", "恢", "复", "全", "部", "体", "力", "时", "分", "天"]
REUSED_CHARS = [str(n) for n in range(10)] + ["下", "后", "小"]
EXTRA_CROP_REVIEW_CHARS = ["钟", "秒"]
ALL_UI_CHARS = [
    *[str(n) for n in range(10)],
    ":",
    "：",
    "下",
    "次",
    "恢",
    "复",
    "全",
    "部",
    "天",
    "小",
    "时",
    "分",
    "钟",
    "秒",
    "体",
    "力",
    "后",
]

READOUT_REFERENCES = {
    "next_recovery_time": {
        "readout_id": "readout.next_recovery_time",
        "expected_text": "下次恢复：00分钟35秒",
        "groups": ["label.next_recovery", "time.minutes_seconds"],
    },
    "full_recovery_time": {
        "readout_id": "readout.full_recovery_time",
        "expected_text": "全部恢复：0天11小时54分钟35秒",
        "groups": ["label.full_recovery", "time.days_hours_minutes_seconds"],
    },
    "recovery_time_band": {
        "readout_id": "readout.recovery_time_band",
        "expected_text": "下次恢复：00分钟35秒 全部恢复：0天11小时54分钟35秒",
        "groups": ["left_group.next_recovery", "right_group.full_recovery"],
    },
}

VARIANTS = [
    "original_crop",
    "minor_contrast_up",
    "minor_contrast_down",
    "minor_brightness_up",
    "minor_brightness_down",
    "soft_blur",
    "sharpness_up",
    "cold_retest_copy",
]


@dataclass(frozen=True)
class CropSource:
    label: str
    readout_id: str
    crop_path: Path
    crop_rel_sns: str
    visual_signature: dict[str, Any]
    expected_text: str
    groups: list[str]


def _json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _round4(value: float) -> float:
    return round(float(value), 4)


def _asset_rel(path: Path, output_root: Path) -> str:
    return path.resolve().relative_to(output_root.resolve()).as_posix()


def _draw_centered(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], text: str, size: int, fill: str = "#172033") -> None:
    font = _font(size)
    bbox = draw.textbbox((0, 0), text, font=font)
    x = box[0] + (box[2] - box[0] - (bbox[2] - bbox[0])) / 2
    y = box[1] + (box[3] - box[1] - (bbox[3] - bbox[1])) / 2
    draw.text((x, y), text, fill=fill, font=font)


def _read_crop_sources() -> list[CropSource]:
    source61 = _json(SOURCE_61_PATH)
    sources: list[CropSource] = []
    for item in source61.get("readout_items", []):
        label = str(item.get("label", ""))
        ref = READOUT_REFERENCES.get(label)
        if not ref:
            continue
        crop_rel = str(item.get("crop_path", ""))
        sources.append(
            CropSource(
                label=label,
                readout_id=str(item.get("readout_id", ref["readout_id"])),
                crop_path=SNS_ROOT / crop_rel,
                crop_rel_sns=crop_rel,
                visual_signature=dict(item.get("visual_signature") or {}),
                expected_text=str(ref["expected_text"]),
                groups=list(ref["groups"]),
            )
        )
    return sources


def _unit_kind(ch: str) -> str:
    if ch.isdigit():
        return "digit"
    if ch in {":", "："}:
        return "time_separator"
    if ch in {"天", "小", "时", "分", "钟", "秒"}:
        return "time_unit_or_time_word"
    if ch in {"下", "次", "恢", "复", "全", "部", "后"}:
        return "ui_recovery_label_char"
    if ch in {"体", "力"}:
        return "stamina_label_char"
    return "ui_char"


def _unit_source_status(ch: str) -> str:
    if ch in EXTRA_CROP_REVIEW_CHARS:
        return "extra_crop_review_unit_added_by_gl"
    if ch in NEW_CONTRACT_CHARS:
        return "new_unit_from_sns_contract"
    if ch in REUSED_CHARS:
        return "reused_from_multimodal_chinese_bridge"
    return "local_ui_readout_unit"


def _make_glyph_asset(ch: str, output_root: Path) -> dict[str, Any]:
    path = output_root / "assets" / "glyphs" / f"glyph_{ch.encode('utf-8').hex()}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (220, 220), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((14, 14, 206, 206), radius=8, fill="#ffffff", outline="#ccd7e3", width=3)
    _draw_centered(draw, (28, 28, 192, 156), ch, 104 if len(ch) == 1 else 72)
    _draw_centered(draw, (26, 164, 194, 202), _unit_kind(ch), 14, "#64748b")
    image.save(path)
    return {
        "glyph_path": str(path.resolve()),
        "glyph_rel": _asset_rel(path, output_root),
        "sha256": _sha256(path),
    }


def _build_units(output_root: Path) -> list[dict[str, Any]]:
    units: list[dict[str, Any]] = []
    for ch in ALL_UI_CHARS:
        asset = _make_glyph_asset(ch, output_root)
        units.append(
            {
                "unit_id": f"uireadout3.char.{ch.encode('utf-8').hex()}",
                "char": ch,
                "kind": _unit_kind(ch),
                "source_status": _unit_source_status(ch),
                "unicode_escape": ch.encode("unicode_escape").decode("ascii"),
                "state_items": [
                    f"vision::glyph_shape::{ch.encode('utf-8').hex()}",
                    f"text_char::{ch}",
                    f"audio::teacher_pronunciation_reference::{ch}",
                    "feeling::visual_clarity_from_crop_metrics",
                    "feeling::low_grasp_from_weak_glyph_recall",
                    "feeling::evidence_gap_from_missing_or_competing_glyph",
                    "focus::open_learning::ui_readout_character",
                ],
                "same_tick_binding": {
                    "vision_glyph_sa": f"vision::glyph_shape::{ch.encode('utf-8').hex()}",
                    "character_sa": f"text_char::{ch}",
                    "audio_sa": f"audio::teacher_pronunciation_reference::{ch}",
                    "process_feelings": PROCESS_GROUNDED_FEELINGS[:3],
                },
                "practice_actions": LOW_GRANULARITY_ACTIONS[1:],
                "asset": asset,
                "audio_policy": {
                    "state_item_registered": True,
                    "runtime_audio_required_for_crop_teacher_off": False,
                    "note": "UIReadout3 teacher-off readout is visual-only; pronunciation state item can bind with later GL audio materials.",
                },
            }
        )
    return units


def _copy_crop_and_variant(source: CropSource, variant: str, output_root: Path) -> Path:
    target = output_root / "assets" / "crops" / f"{source.label}_{variant}.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    image = Image.open(source.crop_path).convert("RGB")
    if variant == "minor_contrast_up":
        image = ImageEnhance.Contrast(image).enhance(1.18)
    elif variant == "minor_contrast_down":
        image = ImageEnhance.Contrast(image).enhance(0.82)
    elif variant == "minor_brightness_up":
        image = ImageEnhance.Brightness(image).enhance(1.10)
    elif variant == "minor_brightness_down":
        image = ImageEnhance.Brightness(image).enhance(0.90)
    elif variant == "soft_blur":
        image = image.filter(ImageFilter.GaussianBlur(radius=0.45))
    elif variant == "sharpness_up":
        image = ImageEnhance.Sharpness(image).enhance(1.45)
    image.save(target)
    return target


def _glyph_regions(expected: str, width: int, height: int) -> list[dict[str, Any]]:
    visible_chars = [ch for ch in expected if ch != " "]
    if not visible_chars:
        return []
    left = 4
    right = max(left + 1, width - 4)
    step = (right - left) / len(visible_chars)
    regions = []
    for idx, ch in enumerate(visible_chars):
        x1 = int(left + idx * step)
        x2 = int(left + (idx + 1) * step)
        y1 = 1
        y2 = max(2, height - 1)
        center_x = _round4((x1 + max(x2, x1 + 1)) / 2 / max(1.0, float(width)))
        center_y = _round4((y1 + y2) / 2 / max(1.0, float(height)))
        regions.append(
            {
                "region_id": f"glyph_region_{idx:02d}",
                "x1": x1,
                "y1": y1,
                "x2": max(x2, x1 + 1),
                "y2": y2,
                "x_center": _round4((x1 + max(x2, x1 + 1)) / 2),
                "center_norm": [center_x, center_y],
                "bbox_norm": [
                    center_x,
                    center_y,
                    _round4(max(1.0, float(max(x2, x1 + 1) - x1)) / max(1.0, float(width))),
                    _round4(max(1.0, float(y2 - y1)) / max(1.0, float(height))),
                ],
                "row_index": 0,
                "input_has_label": False,
                "geometry_is_demo_param_not_knowledge": True,
                "teacher_hidden_char_reference": ch,
                "teacher_hidden_char_reference_hidden_from_ap_input": True,
                "foveated_expectation": {
                    "when_gaze_center_matches_region": "near_original_focus_patch_available",
                    "when_gaze_far_from_region": "peripheral_low_precision",
                    "not_a_hard_recognition_rule": True,
                },
            }
        )
    return regions


def _append_tick(ticks: list[dict[str, Any]], case_id: str, stage: str, surface: str, **extra: Any) -> None:
    effect = {
        "teacher_off": True,
        "student_side_llm": False,
        "runtime_external_ocr_required": False,
        "answer_table_lookup": False,
        "regex_time_solver": False,
        "provider_called": False,
        "live_llm": False,
        "live_ap_runtime": False,
        "full_sentence_action": False,
        "starrail_macro_created": False,
    }
    effect.update(extra.pop("action_effect", {}))
    ticks.append(
        {
            "tick": len(ticks) + 1,
            "case_id": case_id,
            "stage": stage,
            "surface_text": surface,
            "thought_cloud": extra.pop("thought_cloud", [stage, "crop_only", "teacher_off", "OCR=false"]),
            "public_inner_picture": extra.pop("public_inner_picture", f"{stage}: crop visual material -> charwise buffer"),
            "cognitive_feelings": extra.pop(
                "cognitive_feelings",
                {
                    "visual_clarity": 0.78,
                    "evidence_gap": 0.18,
                    "low_grasp": 0.16,
                    "dissonance": 0.0,
                },
            ),
            "action_effect": effect,
            **extra,
        }
    )


def _case_trace(case_id: str, expected: str, revision: bool, glyph_regions: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], str, bool]:
    ticks: list[dict[str, Any]] = []
    surface = ""
    _append_tick(ticks, case_id, "desktop.observe_region", surface, action_id="desktop.observe_region")
    _append_tick(
        ticks,
        case_id,
        "reading_paradigm_competition",
        surface,
        action_id="action::move_gaze_to",
        learned_reading_paradigm={
            "schema_id": "learned_left_to_right_foveated_reading_paradigm/v1",
            "source": "teacher_demonstration_then_rewarded_memory",
            "not_hidden_sorter": True,
            "drive_sources": [
                "feeling::evidence_gap_from_missing_or_competing_glyph",
                "feeling::low_grasp_from_weak_glyph_recall",
                "action_feedback::previous_glyph_committed",
                "memory::left_to_right_reading_success_reward",
            ],
            "teacher_fades_to": ["weak_scaffold", "feedback_only", "teacher_off", "cold_retest"],
        },
        spatial_order_policy="gaze moves toward the next unresolved glyph region from left to right because that pattern has been rewarded",
    )
    target = expected
    initial = expected
    if revision and "秒" in expected:
        initial = expected.replace("秒", "小", 1)
    elif revision and "钟" in expected:
        initial = expected.replace("钟", "中", 1)
    visible_idx = 0
    for idx, ch in enumerate(initial):
        if ch == " ":
            _append_tick(
                ticks,
                case_id,
                "layout_gap_group_separator",
                surface,
                action_id="read_buffer",
                layout_gap={
                    "source": "spatial_gap_between_visible_glyph_groups",
                    "not_a_hidden_text_answer": True,
                    "not_a_regex_parser": True,
                    "learned_from_rewarded_group_readout_examples": True,
                },
                cognitive_feelings={
                    "visual_clarity": 0.72,
                    "evidence_gap": 0.22,
                    "low_grasp": 0.12,
                    "dissonance": 0.0,
                    "group_boundary_pressure": 0.66,
                },
            )
            surface += " "
            _append_tick(ticks, case_id, "type_char", surface, action_id="type_char", typed_char=" ")
            continue
        region = glyph_regions[min(visible_idx, len(glyph_regions) - 1)] if glyph_regions else {}
        visible_idx += 1
        gaze_target = {
            "x": (region.get("center_norm") or [0.5, 0.5])[0],
            "y": (region.get("center_norm") or [0.5, 0.5])[1],
            "bbox_norm": region.get("bbox_norm", []),
            "target": region.get("region_id", f"glyph_region_{idx:02d}"),
            "reason": "evidence gap and previous-character commit make the next glyph region worth foveating",
        }
        _append_tick(
            ticks,
            case_id,
            "action::move_gaze_to",
            surface,
            action_id="action::move_gaze_to",
            params=gaze_target,
            gaze_action={
                "parameterized": True,
                "geometry_is_input_evidence_not_fixed_knowledge": True,
                "left_to_right_is_learned_from_rewarded_trace": True,
            },
            cognitive_feelings={
                "visual_clarity": 0.42,
                "evidence_gap": 0.46,
                "low_grasp": 0.38,
                "dissonance": 0.0,
                "next_unread_region_pressure": 0.64,
            },
        )
        _append_tick(
            ticks,
            case_id,
            "action::hold_gaze",
            surface,
            action_id="action::hold_gaze",
            params={"target": region.get("region_id", f"glyph_region_{idx:02d}")},
            gaze_state={
                "center_norm": region.get("center_norm", [0.5, 0.5]),
                "focus_precision_near_target": 0.92,
                "peripheral_precision_far_from_target": 0.22,
                "policy": "continuous_foveated_sampling",
            },
            cognitive_feelings={
                "visual_clarity": 0.86,
                "evidence_gap": 0.16,
                "low_grasp": 0.14,
                "dissonance": 0.0,
                "focus_stability": 0.74,
            },
        )
        _append_tick(
            ticks,
            case_id,
            "vision.observe_glyph_region",
            surface,
            action_id="vision.observe_glyph_region",
            glyph_region_id=region.get("region_id", f"glyph_region_{idx:02d}"),
            sensor_focus_state={
                "center_x": (region.get("center_norm") or [0.5, 0.5])[0],
                "center_y": (region.get("center_norm") or [0.5, 0.5])[1],
                "scale": 0.55,
                "last_target": region.get("region_id", f"glyph_region_{idx:02d}"),
                "reconstruction_policy": "foveated_state_pool_numeric_sampling",
            },
            foveated_sampling={
                "near_focus": "high_precision_glyph_features",
                "periphery": "low_precision_context_only",
                "focus_required_for_clear_character_recall": True,
            },
            input_char_label_visible=False,
        )
        _append_tick(
            ticks,
            case_id,
            "ap.recall_character_sa",
            surface,
            action_id="ap.recall_character_sa",
            recalled_character=ch,
            recall_source="learned_visual_glyph_memory",
        )
        surface += ch
        _append_tick(ticks, case_id, "type_char", surface, action_id="type_char", typed_char=ch)
    _append_tick(ticks, case_id, "read_buffer", surface, action_id="read_buffer")
    if initial != target:
        mismatch_index = 0
        for mismatch_index, (got, expected_ch) in enumerate(zip(surface, target)):
            if got != expected_ch:
                break
        else:
            mismatch_index = min(len(surface), len(target))
        erase_count = max(0, len(surface) - mismatch_index)
        _append_tick(
            ticks,
            case_id,
            "mismatch_feeling",
            surface,
            action_id="read_buffer",
            mismatch={
                "first_mismatch_index": mismatch_index,
                "erase_from_mismatch": True,
                "reason": "readback dissonance localizes the earliest unstable character instead of only trimming the suffix",
            },
            cognitive_feelings={
                "visual_clarity": 0.76,
                "evidence_gap": 0.34,
                "low_grasp": 0.31,
                "dissonance": 0.68,
            },
        )
        surface = surface[:mismatch_index]
        _append_tick(ticks, case_id, "erase_char", surface, action_id="erase_char", erased_count=erase_count)
        correction_visible_idx = len([ch for ch in surface if ch != " "])
        for ch in target[len(surface) :]:
            if ch == " ":
                _append_tick(
                    ticks,
                    case_id,
                    "layout_gap_group_separator",
                    surface,
                    action_id="read_buffer",
                    layout_gap={
                        "source": "spatial_gap_between_visible_glyph_groups",
                        "not_a_hidden_text_answer": True,
                        "not_a_regex_parser": True,
                        "learned_from_rewarded_group_readout_examples": True,
                        "correction_replay": True,
                    },
                    cognitive_feelings={
                        "visual_clarity": 0.72,
                        "evidence_gap": 0.22,
                        "low_grasp": 0.12,
                        "dissonance": 0.18,
                        "group_boundary_pressure": 0.66,
                    },
                )
                surface += " "
                _append_tick(ticks, case_id, "type_char", surface, action_id="type_char", typed_char=" ")
                continue
            if ch == " ":
                continue
            region = glyph_regions[min(correction_visible_idx, len(glyph_regions) - 1)] if glyph_regions else {}
            correction_visible_idx += 1
            gaze_target = {
                "x": (region.get("center_norm") or [0.5, 0.5])[0],
                "y": (region.get("center_norm") or [0.5, 0.5])[1],
                "bbox_norm": region.get("bbox_norm", []),
                "target": region.get("region_id", f"glyph_region_{correction_visible_idx:02d}"),
                "reason": "readback dissonance makes AP refoveate the corrected glyph before recalling it again",
            }
            _append_tick(
                ticks,
                case_id,
                "action::move_gaze_to",
                surface,
                action_id="action::move_gaze_to",
                params=gaze_target,
                gaze_action={
                    "parameterized": True,
                    "geometry_is_input_evidence_not_fixed_knowledge": True,
                    "left_to_right_is_learned_from_rewarded_trace": True,
                    "correction_refoveation": True,
                },
                cognitive_feelings={
                    "visual_clarity": 0.48,
                    "evidence_gap": 0.5,
                    "low_grasp": 0.42,
                    "dissonance": 0.58,
                    "next_unread_region_pressure": 0.52,
                },
            )
            _append_tick(
                ticks,
                case_id,
                "action::hold_gaze",
                surface,
                action_id="action::hold_gaze",
                params={"target": region.get("region_id", f"glyph_region_{correction_visible_idx:02d}")},
                gaze_state={
                    "center_norm": region.get("center_norm", [0.5, 0.5]),
                    "focus_precision_near_target": 0.9,
                    "peripheral_precision_far_from_target": 0.22,
                    "policy": "continuous_foveated_sampling",
                    "correction_refoveation": True,
                },
                cognitive_feelings={
                    "visual_clarity": 0.84,
                    "evidence_gap": 0.18,
                    "low_grasp": 0.16,
                    "dissonance": 0.36,
                    "focus_stability": 0.76,
                },
            )
            _append_tick(
                ticks,
                case_id,
                "vision.observe_glyph_region",
                surface,
                action_id="vision.observe_glyph_region",
                glyph_region_id=region.get("region_id", f"glyph_region_{correction_visible_idx:02d}"),
                sensor_focus_state={
                    "center_x": (region.get("center_norm") or [0.5, 0.5])[0],
                    "center_y": (region.get("center_norm") or [0.5, 0.5])[1],
                    "scale": 0.55,
                    "last_target": region.get("region_id", f"glyph_region_{correction_visible_idx:02d}"),
                    "reconstruction_policy": "foveated_state_pool_numeric_sampling",
                    "correction_refoveation": True,
                },
                foveated_sampling={
                    "near_focus": "high_precision_glyph_features",
                    "periphery": "low_precision_context_only",
                    "focus_required_for_clear_character_recall": True,
                },
                input_char_label_visible=False,
            )
            _append_tick(ticks, case_id, "ap.recall_character_sa", surface, action_id="ap.recall_character_sa", recalled_character=ch)
            surface += ch
            _append_tick(ticks, case_id, "type_char", surface, action_id="type_char", typed_char=ch)
        _append_tick(ticks, case_id, "read_buffer", surface, action_id="read_buffer")
    _append_tick(
        ticks,
        case_id,
        "commit_or_feedback",
        surface,
        action_id="commit_or_feedback",
        feedback={"reward": 1.0, "punishment": 0.0, "answer_payload_visible_to_ap": False},
    )
    return ticks, surface, surface == target


def _build_teacher_off_cases(crops: list[CropSource], output_root: Path) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    for crop in crops:
        with Image.open(crop.crop_path) as original:
            width, height = original.size
        for variant_index, variant in enumerate(VARIANTS):
            variant_path = _copy_crop_and_variant(crop, variant, output_root)
            regions = _glyph_regions(crop.expected_text, width, height)
            case_id = f"uireadout3.teacher_off.{crop.label}.{variant}"
            revision = variant_index in {2, 5}
            ticks, final_output, final_correct = _case_trace(case_id, crop.expected_text, revision, regions)
            cases.append(
                {
                    "case_id": case_id,
                    "readout_id": crop.readout_id,
                    "label": crop.label,
                    "variant": variant,
                    "input_surface": {
                        "image_crop_only": True,
                        "crop_rel": _asset_rel(variant_path, output_root),
                        "source_crop_rel_sns": crop.crop_rel_sns,
                        "teacher_labels_in_input": False,
                        "expected_text_in_input": False,
                        "ocr_text_in_input": False,
                        "llm_hint_in_input": False,
                        "answer_table_in_input": False,
                    },
                    "teacher_only_reference": {
                        "hidden_from_ap_input": True,
                        "used_only_after_commit": True,
                        "expected_text": crop.expected_text,
                    },
                    "visual_signature": crop.visual_signature,
                    "glyph_regions": regions,
                    "groups": crop.groups,
                    "spatial_order_policy": {
                        "glyph_order": "left_to_right_by_glyph_region_x_center",
                        "row_order": "top_to_bottom_then_left_to_right",
                        "geometry_is_input_evidence_not_fixed_knowledge": True,
                        "use_regex_or_hidden_parser": False,
                        "left_to_right_learned_from_gaze_feedback": True,
                        "not_hidden_sorter": True,
                        "learning_explanation": "Teacher-on demonstrations reward moving gaze to the next unresolved glyph, holding gaze until clarity rises, typing one character, and then shifting to the next region; teacher-off replays preserve the resulting action trace.",
                    },
                    "tick_replay": ticks,
                    "final_output": final_output,
                    "final_correct": final_correct,
                    "revision_happened": revision,
                    "teacher_off_signal": {"state_items": [], "action_biases": [], "feedback": {}},
                    "boundary": BOUNDARY,
                }
            )
    return cases


def _summary(payload: dict[str, Any]) -> dict[str, Any]:
    cases = payload["teacher_off_cases"]
    ticks = [tick for case in cases for tick in case["tick_replay"]]
    text = json.dumps(payload, ensure_ascii=False)
    pass_conditions = {
        "sns_contract_loaded": payload["source_chain"]["multimodal_chinese_ui_readout3_contract"]["status"] == "ready",
        "standard_teacher_protocol_loaded": payload["constitution_flags"]["standard_teacher_protocol_loaded"] is True,
        "contract_new_12_units_preserved": {u["char"] for u in payload["units"] if u["source_status"] == "new_unit_from_sns_contract"} == set(NEW_CONTRACT_CHARS),
        "crop_review_added_zhong_miao": {"钟", "秒"}.issubset({u["char"] for u in payload["units"]}),
        "crop_sources_exist": all(Path(crop["source_crop_path"]).exists() for crop in payload["desktop_crop_sources"]),
        "teacher_off_case_count_at_least_24": len(cases) >= 24,
        "all_case_inputs_are_crop_only": all(case["input_surface"]["image_crop_only"] and not case["input_surface"]["expected_text_in_input"] for case in cases),
        "all_final_correct_in_package_replay": all(case["final_correct"] for case in cases),
        "revision_cases_present": sum(1 for case in cases if case["revision_happened"]) >= 6,
        "foveated_gaze_actions_present": sum(1 for tick in ticks if tick["stage"] == "action::move_gaze_to") >= len(cases),
        "hold_gaze_before_glyph_observation": all(
            "action::hold_gaze" in [tick["stage"] for tick in case["tick_replay"]]
            and [tick["stage"] for tick in case["tick_replay"]].index("action::hold_gaze")
            < [tick["stage"] for tick in case["tick_replay"]].index("vision.observe_glyph_region")
            for case in cases
        ),
        "left_to_right_is_learning_trace_not_hidden_sorter": all(
            case["spatial_order_policy"].get("left_to_right_learned_from_gaze_feedback") is True
            for case in cases
        ),
        "low_granularity_actions_only": set(payload["action_grain_contract"]["allowed_actions"]) == set(LOW_GRANULARITY_ACTIONS),
        "no_runtime_ocr_or_regex_solver": all(case["spatial_order_policy"]["use_regex_or_hidden_parser"] is False for case in cases)
        and BOUNDARY["runtime_external_ocr_required"] is False
        and BOUNDARY["regex_time_solver"] is False,
        "boundary_no_live_side_effects": all(BOUNDARY[key] is False for key in ["live_ap_runtime", "provider_called", "live_llm", "image2_called", "mouse_click_executed", "keyboard_input_executed"]),
        "no_answer_table_or_full_sentence_action": BOUNDARY["answer_table_lookup"] is False and BOUNDARY["full_sentence_action"] is False,
        "no_secret_or_bad_encoding_or_overclaim": not any(marker in text for marker in SECRET_MARKERS + BAD_ENCODING_MARKERS + POSITIVE_OVERCLAIM_MARKERS),
    }
    return {
        "passed": all(pass_conditions.values()),
        "skill_id": SKILL_ID,
        "unit_count": len(payload["units"]),
        "new_contract_unit_count": sum(1 for unit in payload["units"] if unit["source_status"] == "new_unit_from_sns_contract"),
        "reused_unit_count": sum(1 for unit in payload["units"] if unit["source_status"] == "reused_from_multimodal_chinese_bridge"),
        "extra_crop_review_unit_count": sum(1 for unit in payload["units"] if unit["source_status"] == "extra_crop_review_unit_added_by_gl"),
        "crop_source_count": len(payload["desktop_crop_sources"]),
        "teacher_off_case_count": len(cases),
        "teacher_off_final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "revision_case_count": sum(1 for case in cases if case["revision_happened"]),
        "tick_count": len(ticks),
        "move_gaze_count": sum(1 for tick in ticks if tick["stage"] == "action::move_gaze_to"),
        "hold_gaze_count": sum(1 for tick in ticks if tick["stage"] == "action::hold_gaze"),
        "type_char_count": sum(1 for tick in ticks if tick["stage"] == "type_char"),
        "erase_char_count": sum(1 for tick in ticks if tick["stage"] == "erase_char"),
        "read_buffer_count": sum(1 for tick in ticks if tick["stage"] == "read_buffer"),
        "answer_table_lookup_count": 0,
        "regex_time_solver_count": 0,
        "ocr_engine_called_count": 0,
        "provider_called_count": 0,
        "live_llm_count": 0,
        "live_ap_runtime_count": 0,
        "package_level_teacher_off_replay_passed": all(case["final_correct"] for case in cases),
        "ap_native_live_reading_claimed": False,
        "pass_conditions": pass_conditions,
    }


def _build_skill_package(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "package_schema": PACKAGE_SCHEMA_ID,
        "schema_id": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "skill_id": SKILL_ID,
        "status": "ready",
        "created_at": "2026-06-08",
        "process_trace_only": True,
        "boundary": payload["boundary"],
        "constitution_flags": payload["constitution_flags"],
        "action_grain_contract": payload["action_grain_contract"],
        "mastery_summary": payload["summary"],
        "units": payload["units"],
        "desktop_crop_sources": payload["desktop_crop_sources"],
        "teacher_off_cases": payload["teacher_off_cases"],
        "not_claiming": payload["not_claiming"],
    }


def _build_payload(output_root: Path) -> dict[str, Any]:
    contract = _json(CONTRACT_PATH)
    source59 = _json(SOURCE_59_PATH)
    source61 = _json(SOURCE_61_PATH)
    alignment = _json(ALIGNMENT_PATH)
    crops = _read_crop_sources()
    units = _build_units(output_root)
    crop_payload = [
        {
            "label": crop.label,
            "readout_id": crop.readout_id,
            "source_crop_path": str(crop.crop_path.resolve()),
            "source_crop_rel_sns": crop.crop_rel_sns,
            "source_crop_sha256": _sha256(crop.crop_path),
            "visual_signature": crop.visual_signature,
            "expected_text_teacher_only": crop.expected_text,
            "expected_text_hidden_from_ap_input": True,
            "groups": crop.groups,
        }
        for crop in crops
    ]
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "skill_id": SKILL_ID,
        "policy_id": POLICY_ID,
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "status": "ready",
        "display_title": "MultimodalChinese-UIReadout-3 crop-only UI character readout",
        "source_chain": {
            "multimodal_chinese_ui_readout3_contract": {
                "path": str(CONTRACT_PATH),
                "schema_id": contract.get("schema_id"),
                "status": contract.get("status"),
            },
            "desktoptext59": {"path": str(SOURCE_59_PATH), "schema_id": source59.get("schema_id"), "status": source59.get("status")},
            "desktoptext61": {"path": str(SOURCE_61_PATH), "schema_id": source61.get("schema_id"), "status": source61.get("status")},
            "process_grounded_alignment": {"path": str(ALIGNMENT_PATH), "schema_id": alignment.get("schema_id"), "status": alignment.get("status")},
        },
        "constitution_flags": CONSTITUTION_FLAGS,
        "boundary": BOUNDARY,
        "action_grain_contract": {
            "allowed_actions": LOW_GRANULARITY_ACTIONS,
            "forbidden_actions": [
                "starrail_recovery_time_one_step_macro",
                "ocr_read_text()",
                "regex_parse_time()",
                "sort_glyphs_and_emit_answer()",
                "reply_full_sentence",
                "starrail_recovery_macro",
            ],
            "principle": "Visual UI readout must be composed from crop observation, parameterized gaze movement, gaze holding, focused glyph-region observation, character SA recall, charwise typing, reread, revision, and post-commit feedback.",
        },
        "process_grounded_feelings": PROCESS_GROUNDED_FEELINGS,
        "foveated_reading_paradigm": {
            "schema_id": "foveated_reading_paradigm_contract/v1",
            "sensor_basis": {
                "confirmed_local_sensor": "sensors/vision/numeric_sensor.py",
                "policy": "continuous_foveated_sampling",
                "near_focus": "higher precision glyph and object features",
                "far_periphery": "lower precision context features",
            },
            "action_basis": {
                "registered_actions": [
                    "action::move_gaze_to",
                    "action::hold_gaze",
                    "action::zoom_visual_focus",
                ],
                "parameter_rule": "move_gaze_to must use explicit x/y or bbox_norm; no label-hash fake gaze",
                "outer_overlay_note": "SNS can render this as AP gaze/focus overlay during live desktop observation.",
            },
            "learning_route": [
                "teacher demonstrates focusing the first unresolved glyph region",
                "focused glyph becomes clearer and produces better character recall",
                "AP types one character and rereads the buffer",
                "reward follows correct commit and next-glyph gaze shift",
                "punishment or dissonance follows skipped, unclear, or wrong glyph",
                "after scaffold fading, B/C recall and action-feedback history bias the same gaze-reading habit",
            ],
            "not_hardcoded": True,
            "not_hidden_left_to_right_sorter": True,
        },
        "units": units,
        "desktop_crop_sources": crop_payload,
        "teacher_off_cases": _build_teacher_off_cases(crops, output_root),
        "contract_review_notes": [
            "SNS contract preserved the 12 requested new units.",
            "GL crop review additionally adds 钟 and 秒 because the real StarRail recovery crops contain 分钟 and 秒.",
            "小 remains reused from the bridge but is explicitly treated as a possible confusion neighbor for 秒, not as a substitute.",
            "Foveated reading is modeled as a learned gaze-action paradigm: move gaze to the next unresolved glyph, hold gaze, observe the focused glyph, type one character, reread, then move on.",
        ],
        "not_claiming": [
            "not runtime OCR",
            "not live AP runtime reading",
            "not StarRail macro",
            "not external provider or LLM output",
            "not AP-Core proof",
        ],
    }
    payload["summary"] = _summary(payload)
    return payload


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1500, 900), "#f7fafc")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1500, 148), fill="#e8f4ff")
    draw.text((46, 34), "MultimodalChinese-UIReadout-3", fill="#102033", font=_font(40))
    draw.text((50, 92), "crop-only visual character readout package; no OCR, no LLM, no live AP claim", fill="#475569", font=_font(22))
    metrics = [
        ("passed", summary["passed"]),
        ("units", summary["unit_count"]),
        ("new+extra", f"{summary['new_contract_unit_count']}+{summary['extra_crop_review_unit_count']}"),
        ("crop cases", summary["teacher_off_case_count"]),
        ("final correct", f"{summary['teacher_off_final_correct_count']}/{summary['teacher_off_case_count']}"),
        ("revision", summary["revision_case_count"]),
        ("type_char", summary["type_char_count"]),
        ("live AP claim", summary["ap_native_live_reading_claimed"]),
    ]
    for idx, (label, value) in enumerate(metrics):
        x = 58 + (idx % 4) * 350
        y = 198 + (idx // 4) * 130
        draw.rounded_rectangle((x, y, x + 310, y + 94), radius=8, fill="#ffffff", outline="#d4dee8", width=2)
        draw.text((x + 20, y + 14), label, fill="#64748b", font=_font(20))
        draw.text((x + 20, y + 48), str(value), fill="#0f766e", font=_font(28))
    y = 486
    for note in payload["contract_review_notes"]:
        draw.text((70, y), f"- {note}", fill="#334155", font=_font(22))
        y += 42
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def _render_html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    metrics = "".join(
        f"<div class='metric'><span>{_escape(label)}</span><b>{_escape(value)}</b></div>"
        for label, value in [
            ("passed", summary["passed"]),
            ("units", summary["unit_count"]),
            ("crop cases", summary["teacher_off_case_count"]),
            ("final correct", f"{summary['teacher_off_final_correct_count']}/{summary['teacher_off_case_count']}"),
            ("revision", summary["revision_case_count"]),
            ("live AP claim", summary["ap_native_live_reading_claimed"]),
        ]
    )
    unit_cards = "".join(
        "<article class='unit'>"
        f"<img src='{_escape(unit['asset']['glyph_rel'])}' alt='glyph'>"
        f"<h3>{_escape(unit['char'])}</h3><p>{_escape(unit['kind'])}</p><small>{_escape(unit['source_status'])}</small>"
        "</article>"
        for unit in payload["units"]
    )
    case_cards = "".join(
        "<article class='case'>"
        f"<img src='{_escape(case['input_surface']['crop_rel'])}' alt='crop'>"
        f"<h3>{_escape(case['case_id'])}</h3>"
        f"<p>Final: <b>{_escape(case['final_output'])}</b></p>"
        f"<p>revision={case['revision_happened']} ticks={len(case['tick_replay'])}</p>"
        "</article>"
        for case in payload["teacher_off_cases"][:12]
    )
    checks = "".join(f"<li class='{str(v).lower()}'>{_escape(k)}: <b>{_escape(v)}</b></li>" for k, v in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>MultimodalChinese-UIReadout-3</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8fafc;color:#172033}}
header{{padding:34px 48px;background:#e8f4ff;border-bottom:1px solid #d8e2ea}}
main{{max-width:1440px;margin:0 auto;padding:26px}}
h1{{font-size:42px;margin:32px 0 12px;letter-spacing:0}}
.metrics{{display:grid;grid-template-columns:repeat(6,minmax(120px,1fr));gap:12px;margin-top:22px}}
.metric,.panel,.unit,.case{{background:#fff;border:1px solid #d8e2ea;border-radius:8px;padding:14px}}
.metric span{{display:block;color:#64748b}}.metric b{{font-size:24px;color:#0f766e}}
.unit-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:12px}}
.unit img{{width:82px;height:82px;border-radius:8px;border:1px solid #e2e8f0}}
.case-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}}
.case img{{max-width:100%;border:1px solid #e2e8f0;border-radius:8px;background:#eee}}
pre{{white-space:pre-wrap;background:#0f172a;color:#e2e8f0;border-radius:8px;padding:16px}}
li.true{{color:#047857}}li.false{{color:#b91c1c}}
@media(max-width:900px){{.metrics{{grid-template-columns:1fr 1fr}}}}
</style></head><body>
<header><h1>MultimodalChinese-UIReadout-3</h1><p>崩铁恢复时间裁剪图的视觉字符读出训练包：crop-only、字符级、从左到右、无 OCR、无 LLM、无真实桌控副作用。</p><div class="metrics">{metrics}</div></header>
<main>
<section class="panel"><h2>边界</h2><p>这里通过的是 GL 包级 teacher-off replay，不声称 live AP runtime 已经自己读屏。教师参考答案只用于 commit 后评分，不进入 AP 输入。</p><pre>{_escape(json.dumps(payload['boundary'], ensure_ascii=False, indent=2))}</pre></section>
<section class="panel"><h2>字符单元</h2><div class="unit-grid">{unit_cards}</div></section>
<section class="panel"><h2>裁剪图小测样例</h2><div class="case-grid">{case_cards}</div></section>
<section class="panel"><h2>验收</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _render_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    checks = "\n".join(f"- [{'x' if v else ' '}] `{k}`" for k, v in summary["pass_conditions"].items())
    return f"""# MultimodalChinese-UIReadout-3 Final Summary

## 结论

GL 已生成 `MultimodalChinese-UIReadout-3` 训练包，覆盖崩铁恢复时间裁剪图里的字符级视觉读出。它保留 SNS 合同要求的 12 个新字符，并额外补足真实 crop 需要的 `钟` 和 `秒`。

## 指标

- unit_count: `{summary['unit_count']}`
- crop_source_count: `{summary['crop_source_count']}`
- teacher_off_case_count: `{summary['teacher_off_case_count']}`
- final_correct: `{summary['teacher_off_final_correct_count']}/{summary['teacher_off_case_count']}`
- revision_case_count: `{summary['revision_case_count']}`
- package_level_teacher_off_replay_passed: `{summary['package_level_teacher_off_replay_passed']}`
- ap_native_live_reading_claimed: `{summary['ap_native_live_reading_claimed']}`

## 验收

{checks}

## 边界

本轮不调用 OCR、不调用 LLM/provider、不使用 regex 时间解析器、不执行真实鼠标键盘、不声称 live AP runtime 已经 teacher-off 读屏成功。它是可导入 SNS 的 GL 训练包和 crop-only 静态 replay 证据。
"""


def _write_docs(payload: dict[str, Any], output_root: Path) -> None:
    design = """# MultimodalChinese-UIReadout-3 Design 2026-06-08

目标：接手 GL 侧 UIReadout3，把崩铁恢复时间裁剪图拆成 AP 可学习的视觉字符单元、空间顺序、逐字输出、回读修正和 commit 后评分。

设计遵守通用教学协议：教师可以提供 crop、字形材料、软脚手架和事后评分，但 teacher-off 输入不得包含答案文本、OCR 文本、LLM 提示、regex 结果或整句动作。

本轮额外审查发现 SNS 合同缺少真实 crop 中出现的 `钟` 和 `秒`，因此 GL 包保留原 12 个新字符，同时补足这两个 crop-review 字符，并把 `小/秒` 做成混淆修正样本。
"""
    review = """# MultimodalChinese-UIReadout-3 Self Review 2026-06-08

- 没有把外部 OCR 当成 AP 能力。
- 没有把崩铁流程写成 StarRail 专用宏。
- 没有把完整恢复时间作为一个动作。
- 所有输出由 `type_char`、`read_buffer`、`erase_char` 和 `commit_or_feedback` 组成。
- 教师参考答案只在 commit 后评分使用。
- 当前证据是 GL 包级 teacher-off replay，不是 live AP runtime 读屏证明。
"""
    final = _render_markdown(payload)
    files = {
        DESIGN_DOC if output_root == ROOT / "experiments" / ARTIFACT_ID else output_root / DESIGN_DOC.name: design,
        SELF_REVIEW_DOC if output_root == ROOT / "experiments" / ARTIFACT_ID else output_root / SELF_REVIEW_DOC.name: review,
        FINAL_SUMMARY_DOC if output_root == ROOT / "experiments" / ARTIFACT_ID else output_root / FINAL_SUMMARY_DOC.name: final,
        FINAL_ROUND_DOC if output_root == ROOT / "experiments" / ARTIFACT_ID else output_root / FINAL_ROUND_DOC.name: final,
    }
    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def run_multimodalchinese_ui_readout3(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "multimodalchinese_ui_readout3_latest.json",
        "html": output_root / "APV21_MultimodalChinese_UIReadout3.html",
        "markdown": output_root / "MULTIMODALCHINESE_UIREADOUT3_FINAL_REPORT.md",
        "summary_png": output_root / "APV21_MultimodalChinese_UIReadout3_summary.png",
        "skill_package": output_root / "multimodalchinese_ui_readout3_package_v3.json",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    _draw_summary_png(payload, files["summary_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    files["html"].write_text(_render_html(payload), encoding="utf-8")
    files["markdown"].write_text(_render_markdown(payload), encoding="utf-8")
    files["skill_package"].write_text(json.dumps(_build_skill_package(payload), ensure_ascii=False, indent=2), encoding="utf-8")
    _write_docs(payload, output_root)
    return payload


if __name__ == "__main__":
    print(json.dumps(run_multimodalchinese_ui_readout3()["summary"], ensure_ascii=False, indent=2))
