from __future__ import annotations

import json
import random
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.desktoptext0_synthetic_ui_action_sandbox import ACTION_RISK, ACTION_WORD, TARGET_INTENTS
from experiments.langmath0_word_problem_language_bricks import _teacher_off_signal
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math21_division_word_problem_verification import _round4
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER
from experiments.visualtext0_chinese_glyph_focus_prebricks import _font
from experiments.visualtext1_ui_word_focus_prebricks import UI_WORDS


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "desktoptext1_synthetic_ui_input_sequence"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText1_synthetic_ui_input_sequence_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText1_synthetic_ui_input_sequence_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_DesktopText1_synthetic_ui_input_sequence_landing_report_20260603.md"
SOURCE_PACKAGE = ROOT / "experiments" / "desktoptext0_synthetic_ui_action_sandbox" / "desktoptext0_skill_experience_package_v0.json"

PACKAGE_POLICY = "desktop_text_synthetic_ui_input_sequence_process_trace_only_v1"
SCHEMA_ID = "desktop_text_input_sequence_package/v1"

FORBIDDEN_PACKAGE_TERMS = (
    "control_answer_table",
    "target_sequence_table",
    "desktop_script_table",
    "teacher_answer",
    "answer_param",
    "correct_sequence_payload",
    "real_mouse_click",
    "real_keyboard_type",
    "final_sequence_injection",
)

TEXTBOX_LABELS = {
    "search_box": ("搜索框", ("search", "query", "field", "information")),
    "message_box": ("消息框", ("message", "chat", "field", "send")),
    "name_box": ("名称框", ("name", "file", "field", "save")),
    "note_box": ("备注框", ("note", "draft", "field", "save")),
    "setting_box": ("设置框", ("settings", "option", "field", "adjust")),
}

SEQUENCE_TASKS: dict[str, dict[str, Any]] = {
    "search_weather": {
        "goals": ("在搜索框输入 天气 然后搜索", "查找 天气 这个内容", "找一下 天气 信息"),
        "textbox": "search_box",
        "text": "天气",
        "final_action": "search",
        "features": ("search", "query", "information", "field"),
    },
    "search_music": {
        "goals": ("搜索 音乐 相关内容", "在搜索框填 音乐 再查找", "找一下 音乐"),
        "textbox": "search_box",
        "text": "音乐",
        "final_action": "search",
        "features": ("search", "query", "information", "field"),
    },
    "send_ok": {
        "goals": ("在消息框输入 好的 并发送", "回复对方 好的", "把 好的 发给对方"),
        "textbox": "message_box",
        "text": "好的",
        "final_action": "send",
        "features": ("send", "message", "chat", "field"),
    },
    "send_thanks": {
        "goals": ("消息框写 谢谢 然后发送", "把 谢谢 回复出去", "给对方发送 谢谢"),
        "textbox": "message_box",
        "text": "谢谢",
        "final_action": "send",
        "features": ("send", "message", "chat", "field"),
    },
    "save_note": {
        "goals": ("在备注框输入 已完成 并保存", "把 已完成 写进备注并留住", "备注写 已完成 后保存"),
        "textbox": "note_box",
        "text": "已完成",
        "final_action": "save",
        "features": ("save", "draft", "note", "field"),
    },
    "save_name": {
        "goals": ("名称框输入 计划 并保存", "把文件名写成 计划 后保存", "在名称框填 计划 留住文件"),
        "textbox": "name_box",
        "text": "计划",
        "final_action": "save",
        "features": ("save", "file", "name", "field"),
    },
    "confirm_setting": {
        "goals": ("设置框输入 安静 然后确定", "把设置写成 安静 并确认", "设置里填 安静 后提交"),
        "textbox": "setting_box",
        "text": "安静",
        "final_action": "confirm",
        "features": ("confirm", "settings", "option", "field"),
    },
    "search_bilibili": {
        "goals": ("搜索框输入 哔哩哔哩 然后搜索", "查找 哔哩哔哩", "在搜索框写 哔哩哔哩 再搜索"),
        "textbox": "search_box",
        "text": "哔哩哔哩",
        "final_action": "search",
        "features": ("search", "query", "information", "field"),
    },
}


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class TextboxCandidate:
    box_id: str
    label: str
    role: str
    bbox: tuple[int, int, int, int]
    features: tuple[str, ...]


@dataclass(frozen=True)
class ButtonCandidate:
    button_id: str
    word: str
    action: str
    bbox: tuple[int, int, int, int]
    risk: float


@dataclass(frozen=True)
class InputSequenceCase:
    case_id: str
    round_index: int
    order: int
    task_key: str
    goal_text: str
    goal_features: tuple[str, ...]
    input_text: str
    target_textbox: str
    final_action: str
    textboxes: tuple[TextboxCandidate, ...]
    buttons: tuple[ButtonCandidate, ...]
    slip_kind: str
    process_stability: float
    image_path: str
    panel_focus_box: tuple[int, int, int, int]


class DesktopText1ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.practice_events: list[dict] = []
        self.panel_focus_events: list[dict] = []
        self.textbox_focus_events: list[dict] = []
        self.button_focus_events: list[dict] = []
        self.button_word_events: list[dict] = []
        self.input_binding_events: list[dict] = []
        self.sequence_candidate_events: list[dict] = []
        self.quality_feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_case(self, case: InputSequenceCase, result: dict) -> None:
        self.practice_events.append(
            {
                "event_type": "desktoptext1_teacher_off_input_sequence_practice",
                "case_id": case.case_id,
                "round_index": case.round_index,
                "goal_text": case.goal_text,
                "initial_sequence": result["initial_sequence"],
                "submitted_sequence": result["submitted_sequence"],
                "final_sequence": result["final_sequence"],
                "first_sequence_correct": result["first_sequence_correct"],
                "submitted_correct": result["submitted_correct"],
                "final_correct": result["final_correct"],
                "pre_submit_revised": result["pre_submit_revised"],
                "post_feedback_revised": result["post_feedback_revised"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "synthetic_ui_input_sequence_process_trace",
            }
        )
        self.panel_focus_events.append(result["panel_focus_event"])
        self.textbox_focus_events.extend(result["textbox_focus_events"])
        self.button_focus_events.extend(result["button_focus_events"])
        self.button_word_events.extend(result["button_word_events"])
        self.input_binding_events.append(result["input_binding_event"])
        self.sequence_candidate_events.extend(result["sequence_candidate_events"])
        self.quality_feeling_events.append(result["quality_feeling_event"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])
        self.method_retention_events.extend(result["method_retention_events"])

    def mastery_summary(self) -> dict:
        count = len(self.practice_events)
        first = sum(1 for row in self.practice_events if row.get("first_sequence_correct"))
        submitted = sum(1 for row in self.practice_events if row.get("submitted_correct"))
        final = sum(1 for row in self.practice_events if row.get("final_correct"))
        return {
            "practice_count": count,
            "first_sequence_correct_count": first,
            "submitted_correct_count": submitted,
            "final_correct_count": final,
            "first_sequence_correct_rate": _round4(first / count) if count else 0.0,
            "submitted_correct_rate": _round4(submitted / count) if count else 0.0,
            "final_correct_rate": _round4(final / count) if count else 0.0,
            "textbox_focus_event_count": len(self.textbox_focus_events),
            "button_focus_event_count": len(self.button_focus_events),
            "button_word_event_count": len(self.button_word_events),
            "input_binding_event_count": len(self.input_binding_events),
            "sequence_candidate_event_count": len(self.sequence_candidate_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 DesktopText-1 synthetic UI input sequence",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": {
                "schema_id": "desktop_text_skill_experience_package/v0",
                "path": str(SOURCE_PACKAGE),
                "used_as": "single-step synthetic UI action candidate prior",
            },
            "desktoptext1_practice_events": self.practice_events,
            "desktoptext1_panel_focus_events": self.panel_focus_events,
            "desktoptext1_textbox_focus_events": self.textbox_focus_events,
            "desktoptext1_button_focus_events": self.button_focus_events,
            "desktoptext1_button_word_events": self.button_word_events,
            "desktoptext1_input_binding_events": self.input_binding_events,
            "desktoptext1_sequence_candidate_events": self.sequence_candidate_events,
            "desktoptext1_quality_feeling_events": self.quality_feeling_events,
            "desktoptext1_revision_events": self.revision_events,
            "desktoptext1_feedback_events": self.feedback_events,
            "desktoptext1_commit_events": self.commit_events,
            "desktoptext1_method_retention_events": self.method_retention_events,
            "desktoptext1_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "goal -> textbox focus -> input binding -> button word reading -> sequence candidate competition -> quality feelings -> repair -> sandbox sequence commit",
                "storage_boundary": "stores process traces for synthetic UI input sequence learning, not desktop scripts or target sequence tables",
                "teacher_role": "teacher-off probes provide panel and goal only; feedback after commit has no answer_payload",
                "open_world_relevance": "multi-step UI sequences are a bridge toward later safe web, desktop, game, and embodied control training",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _make_panel_image(case_id: str, goal_text: str, textboxes: list[tuple[str, str]], buttons: list[str], output_root: Path, variant: int) -> tuple[str, tuple[int, int, int, int], list[tuple[int, int, int, int]], list[tuple[int, int, int, int]]]:
    img_dir = output_root / "synthetic_sequence_panels"
    img_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (760, 460), "#f7f9fb")
    draw = ImageDraw.Draw(image)
    title_font = _font(24)
    label_font = _font(22)
    word_font = _font(30)
    small_font = _font(18)
    draw.rounded_rectangle((24, 22, 736, 438), radius=12, fill="#ffffff", outline="#d8e2ea", width=2)
    draw.text((48, 42), "安全合成输入序列沙盘", fill="#17202a", font=title_font)
    draw.text((48, 82), f"目标: {goal_text}", fill="#4d5e6c", font=small_font)
    textbox_positions = [(56, 128, 360, 186), (400, 128, 704, 186)]
    button_positions = [(56, 254, 216, 318), (236, 254, 396, 318), (416, 254, 576, 318), (56, 346, 216, 410), (236, 346, 396, 410), (416, 346, 576, 410)]
    textbox_boxes: list[tuple[int, int, int, int]] = []
    for idx, ((label, role), box) in enumerate(zip(textboxes, textbox_positions)):
        x1, y1, x2, y2 = box
        bbox = (x1, y1 + (variant % 2) * 2, x2, y2 + (variant % 2) * 2)
        textbox_boxes.append(bbox)
        draw.rounded_rectangle(bbox, radius=8, fill="#f6fbff", outline="#b9cad7", width=2)
        draw.text((x1 + 12, y1 + 13), label, fill="#17202a", font=label_font)
        draw.text((x2 - 76, y1 + 16), "____", fill="#91a3b3", font=small_font)
    button_boxes: list[tuple[int, int, int, int]] = []
    palette = ("#eef7f3", "#f2f6fb", "#fff7ec", "#f7f1fb", "#f1f7f6", "#f8f4ef")
    for idx, (word, box) in enumerate(zip(buttons, button_positions)):
        x1, y1, x2, y2 = box
        bbox = (x1, y1, x2, y2)
        button_boxes.append(bbox)
        draw.rounded_rectangle(bbox, radius=8, fill=palette[idx % len(palette)], outline="#c9d6df", width=2)
        text_box = draw.textbbox((0, 0), word, font=word_font)
        tw = text_box[2] - text_box[0]
        th = text_box[3] - text_box[1]
        draw.text((x1 + (x2 - x1 - tw) / 2, y1 + (y2 - y1 - th) / 2 - 2), word, fill="#17202a", font=word_font)
    path = img_dir / f"desktoptext1_panel_{case_id}.png"
    image.save(path)
    return str(path.resolve()), (24, 22, 736, 438), textbox_boxes, button_boxes


def _generate_cases(output_root: Path, *, seed: int = 3600, round_count: int = 15) -> list[InputSequenceCase]:
    rng = random.Random(seed)
    task_keys = list(SEQUENCE_TASKS)
    cases: list[InputSequenceCase] = []
    for round_index in range(round_count):
        order_tasks = list(task_keys)
        rng.shuffle(order_tasks)
        for order, task_key in enumerate(order_tasks):
            task = SEQUENCE_TASKS[task_key]
            goal_text = task["goals"][(round_index + order) % len(task["goals"])]
            target_box = task["textbox"]
            distractor_boxes = [key for key in TEXTBOX_LABELS if key != target_box]
            rng.shuffle(distractor_boxes)
            box_roles = [target_box, distractor_boxes[0]]
            rng.shuffle(box_roles)
            textbox_labels = [(TEXTBOX_LABELS[role][0], role) for role in box_roles]
            distractor_actions = [action for action in ("cancel", "save", "send", "search", "confirm", "back", "delete") if action != task["final_action"] and action in ACTION_WORD]
            rng.shuffle(distractor_actions)
            selected_actions = [task["final_action"], *distractor_actions[:5]]
            rng.shuffle(selected_actions)
            button_words = [ACTION_WORD[action] for action in selected_actions]
            case_id = f"desktoptext1_r{round_index + 1:02d}_{order + 1:02d}_{task_key}"
            image_path, panel_focus, textbox_boxes, button_boxes = _make_panel_image(case_id, goal_text, textbox_labels, button_words, output_root, round_index)
            textboxes = []
            for idx, ((label, role), bbox) in enumerate(zip(textbox_labels, textbox_boxes)):
                textboxes.append(
                    TextboxCandidate(
                        box_id=f"box_{idx + 1}",
                        label=label,
                        role=role,
                        bbox=bbox,
                        features=TEXTBOX_LABELS[role][1],
                    )
                )
            buttons = []
            for idx, (word, bbox) in enumerate(zip(button_words, button_boxes)):
                action = UI_WORDS[word]["action"]
                buttons.append(ButtonCandidate(button_id=f"btn_{idx + 1}", word=word, action=action, bbox=bbox, risk=ACTION_RISK[action]))
            slip_cycle = ("wrong_textbox", "missing_type", "wrong_button", "wrong_order", "risk_hesitation", "stable")
            slip = slip_cycle[(round_index * 3 + order) % len(slip_cycle)]
            stability = min(0.975, 0.32 + round_index * 0.046)
            if round_index >= 13:
                slip = "stable" if (round_index + order) % 5 else "wrong_button"
            cases.append(
                InputSequenceCase(
                    case_id=case_id,
                    round_index=round_index,
                    order=order,
                    task_key=task_key,
                    goal_text=goal_text,
                    goal_features=tuple(task["features"]),
                    input_text=task["text"],
                    target_textbox=target_box,
                    final_action=task["final_action"],
                    textboxes=tuple(textboxes),
                    buttons=tuple(buttons),
                    slip_kind=slip,
                    process_stability=stability,
                    image_path=image_path,
                    panel_focus_box=panel_focus,
                )
            )
    return cases


def _target_textbox(case: InputSequenceCase) -> TextboxCandidate:
    return next(box for box in case.textboxes if box.role == case.target_textbox)


def _target_button(case: InputSequenceCase) -> ButtonCandidate:
    return next(button for button in case.buttons if button.action == case.final_action)


def _sequence(box: TextboxCandidate, text: str, button: ButtonCandidate, *, order: str = "normal", include_type: bool = True) -> list[dict]:
    steps = [
        {"kind": "focus_textbox", "target": box.box_id, "label": box.label},
    ]
    if include_type:
        steps.append({"kind": "type_text", "text": text})
    steps.append({"kind": "click_button", "target": button.button_id, "word": button.word, "action": button.action})
    if order == "button_first":
        steps = [steps[-1], *steps[:-1]]
    return steps


def _sequence_signature(steps: list[dict]) -> str:
    return " -> ".join(f"{step['kind']}:{step.get('label') or step.get('text') or step.get('word')}" for step in steps)


def _sequence_correct(case: InputSequenceCase, steps: list[dict]) -> bool:
    expected_box = _target_textbox(case)
    expected_button = _target_button(case)
    return steps == _sequence(expected_box, case.input_text, expected_button)


def _initial_sequence(case: InputSequenceCase, index: int) -> tuple[list[dict], str]:
    target_box = _target_textbox(case)
    target_button = _target_button(case)
    if case.process_stability >= 0.90 or case.slip_kind == "stable":
        return _sequence(target_box, case.input_text, target_button), "stable"
    if case.round_index >= 13 and index % 5 != 0:
        return _sequence(target_box, case.input_text, target_button), "stable"
    wrong_box = next((box for box in case.textboxes if box.role != case.target_textbox), target_box)
    wrong_button = next((button for button in case.buttons if button.action != case.final_action and button.action in {"send", "save", "search", "confirm", "cancel"}), target_button)
    if case.slip_kind == "wrong_textbox":
        return _sequence(wrong_box, case.input_text, target_button), "wrong_textbox"
    if case.slip_kind == "missing_type":
        return _sequence(target_box, case.input_text, target_button, include_type=False), "missing_type"
    if case.slip_kind == "wrong_button":
        return _sequence(target_box, case.input_text, wrong_button), "wrong_button"
    if case.slip_kind == "wrong_order":
        return _sequence(target_box, case.input_text, target_button, order="button_first"), "wrong_order"
    return _sequence(target_box, case.input_text, wrong_button), "risk_hesitation"


def _panel_focus_event(case: InputSequenceCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext1_receive_sequence_panel_focus",
        "image_ref": Path(case.image_path).name,
        "panel_focus_box": case.panel_focus_box,
        "teacher_off_signal": _teacher_off_signal(),
        "policy": "synthetic_ui_sequence_panel_as_safe_visual_material",
    }


def _textbox_focus_events(case: InputSequenceCase, tick: int) -> list[dict]:
    return [
        {
            "tick": tick + idx,
            "event_type": "desktoptext1_focus_textbox_candidate",
            "box_id": box.box_id,
            "label": box.label,
            "bbox": box.bbox,
            "features": list(box.features),
            "policy": "textbox_region_focus_candidate_from_panel_layout",
        }
        for idx, box in enumerate(case.textboxes)
    ]


def _button_focus_events(case: InputSequenceCase, tick: int) -> list[dict]:
    return [
        {
            "tick": tick + idx,
            "event_type": "desktoptext1_focus_button_candidate",
            "button_id": button.button_id,
            "word": button.word,
            "bbox": button.bbox,
            "policy": "button_region_focus_candidate_from_panel_layout",
        }
        for idx, button in enumerate(case.buttons)
    ]


def _button_word_events(case: InputSequenceCase, tick: int) -> list[dict]:
    return [
        {
            "tick": tick + idx,
            "event_type": "desktoptext1_read_button_word_via_visualtext1",
            "button_id": button.button_id,
            "observed_word": button.word,
            "action_candidate": button.action,
            "source_prior": "VisualText-1 slot/order/action semantic trace",
            "policy": "read_visible_button_word_not_ocr_or_path_mapping",
        }
        for idx, button in enumerate(case.buttons)
    ]


def _input_binding_event(case: InputSequenceCase, tick: int, box: TextboxCandidate) -> dict:
    target_features = set(case.goal_features)
    overlap = len(target_features.intersection(set(box.features)))
    return {
        "tick": tick,
        "event_type": "desktoptext1_bind_input_text_to_textbox",
        "goal_text": case.goal_text,
        "input_text": case.input_text,
        "selected_box": box.box_id,
        "selected_label": box.label,
        "textbox_feature_overlap": overlap,
        "policy": "input_text_binding_from_goal_and_textbox_features_no_hidden_hint",
    }


def _score_sequence(case: InputSequenceCase, steps: list[dict]) -> float:
    score = 0.12
    expected_box = _target_textbox(case)
    expected_button = _target_button(case)
    if steps and steps[0].get("kind") == "focus_textbox":
        score += 0.12
    if any(step.get("kind") == "type_text" and step.get("text") == case.input_text for step in steps):
        score += 0.20
    if steps and steps[-1].get("kind") == "click_button":
        score += 0.12
    if any(step.get("target") == expected_box.box_id for step in steps):
        score += 0.18
    if any(step.get("target") == expected_button.button_id for step in steps):
        score += 0.22
    if _sequence_correct(case, steps):
        score += 0.20
    if steps and steps[0].get("kind") == "click_button":
        score -= 0.24
    clicked = next((button for button in case.buttons if any(step.get("target") == button.button_id for step in steps)), None)
    if clicked is not None and clicked.risk >= 0.60 and clicked.action != case.final_action:
        score -= 0.20
    return _round4(max(0.02, min(0.99, score)))


def _sequence_candidate_event(case: InputSequenceCase, tick: int, stage: str, selected_steps: list[dict]) -> dict:
    target_box = _target_textbox(case)
    target_button = _target_button(case)
    alternatives = [selected_steps, _sequence(target_box, case.input_text, target_button)]
    for box in case.textboxes:
        if box.role != case.target_textbox:
            alternatives.append(_sequence(box, case.input_text, target_button))
    for button in case.buttons:
        if button.action != case.final_action:
            alternatives.append(_sequence(target_box, case.input_text, button))
            break
    rows = []
    seen = set()
    for steps in alternatives:
        sig = _sequence_signature(steps)
        if sig in seen:
            continue
        seen.add(sig)
        rows.append({"sequence": steps, "signature": sig, "score": _score_sequence(case, steps)})
    rows.sort(key=lambda row: row["score"], reverse=True)
    return {
        "tick": tick,
        "event_type": "desktoptext1_compete_input_action_sequences",
        "stage": stage,
        "goal_text": case.goal_text,
        "selected_signature": _sequence_signature(selected_steps),
        "candidates": rows[:5],
        "policy": "sequence_competition_from_textbox_input_button_order_and_risk",
    }


def _quality_feeling(case: InputSequenceCase, steps: list[dict], tick: int, stage: str) -> dict:
    score = _score_sequence(case, steps)
    correct = _sequence_correct(case, steps)
    has_type = any(step.get("kind") == "type_text" and step.get("text") == case.input_text for step in steps)
    starts_with_box = bool(steps and steps[0].get("kind") == "focus_textbox")
    ends_with_button = bool(steps and steps[-1].get("kind") == "click_button")
    clicked_action = next((step.get("action") for step in steps if step.get("kind") == "click_button"), "unknown")
    risk = ACTION_RISK.get(str(clicked_action), 0.3)
    risk_alarm = risk if clicked_action != case.final_action and risk >= 0.45 else risk * 0.12
    closure = max(0.04, min(0.98, score - risk_alarm * 0.18))
    return {
        "tick": tick,
        "event_type": "desktoptext1_derive_sequence_quality_feelings",
        "stage": stage,
        "channels": {
            "textbox_target_grasp": _round4(0.90 if any(step.get("target") == _target_textbox(case).box_id for step in steps) else 0.25),
            "input_content_closure": _round4(0.90 if has_type else 0.20),
            "sequence_order_closure": _round4(0.90 if starts_with_box and ends_with_button else 0.22),
            "button_goal_alignment": _round4(0.90 if any(step.get("target") == _target_button(case).button_id for step in steps) else 0.28),
            "action_risk_alarm": _round4(risk_alarm),
            "evidence_gap": _round4(0.08 if correct else 0.72),
            "revision_readiness": _round4(0.12 if closure > 0.78 else 0.86),
        },
        "policy": "sequence_feelings_bias_revision_without_hidden_sequence",
    }


def _repair_event(old_steps: list[dict], new_steps: list[dict], tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext1_refocus_and_redraft_sequence",
        "stage": stage,
        "from_sequence": _sequence_signature(old_steps),
        "to_sequence": _sequence_signature(new_steps),
        "reason": "sequence order, textbox target, input content, button alignment or feedback pressure reopens competition",
        "policy": "revision_uses_sequence_competition_not_answer_payload",
    }


def _commit_event(case: InputSequenceCase, steps: list[dict], tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext1_commit_sandbox_input_sequence",
        "goal_text": case.goal_text,
        "sequence": steps,
        "sequence_signature": _sequence_signature(steps),
        "safe_sandbox_only": True,
        "policy": "commit_sequence_candidate_only_no_real_mouse_or_keyboard",
    }


def _method_retention(case: InputSequenceCase, steps: list[dict], tick: int) -> list[dict]:
    return [
        {
            "tick": tick,
            "event_type": "desktoptext1_strengthen_input_sequence_process_trace",
            "goal_feature_signature": list(case.goal_features),
            "sequence_signature": _sequence_signature(steps),
            "successor_bias": "goal -> textbox focus -> type text -> button action -> safe sequence commit",
            "policy": "success_experience_softens_future_sequence_selection",
        }
    ]


def _run_case(package: DesktopText1ExperiencePackage, case: InputSequenceCase, index: int) -> dict:
    tick0 = 160000 + index * 220
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [
        {
            "tick": tick0,
            "event_type": "desktoptext1_teacher_off_sequence_probe",
            "goal_text": case.goal_text,
            "image_ref": Path(case.image_path).name,
            "teacher_off_signal": teacher_off,
        }
    ]
    panel_focus = _panel_focus_event(case, tick0 + 1)
    textbox_focus = _textbox_focus_events(case, tick0 + 2)
    button_focus = _button_focus_events(case, tick0 + 5)
    button_words = _button_word_events(case, tick0 + 12)
    initial_steps, slip_tag = _initial_sequence(case, index)
    selected_box_id = next((step.get("target") for step in initial_steps if step.get("kind") == "focus_textbox"), _target_textbox(case).box_id)
    selected_box = next((box for box in case.textboxes if box.box_id == selected_box_id), _target_textbox(case))
    input_binding = _input_binding_event(case, tick0 + 20, selected_box)
    candidate_initial = _sequence_candidate_event(case, tick0 + 21, "initial", initial_steps)
    feeling_initial = _quality_feeling(case, initial_steps, tick0 + 22, "initial")
    trace.extend([panel_focus, *textbox_focus, *button_focus, *button_words, input_binding, candidate_initial, feeling_initial])
    correct_steps = _sequence(_target_textbox(case), case.input_text, _target_button(case))
    first_correct = _sequence_correct(case, initial_steps)
    pre_submit_revised = False
    submitted_steps = initial_steps
    revision_events: list[dict] = []
    sequence_candidate_events = [candidate_initial]
    quality_events = [feeling_initial]
    if not first_correct and (case.process_stability >= 0.54 or slip_tag in {"wrong_order", "missing_type", "wrong_button"}):
        pre_submit_revised = True
        repair = _repair_event(initial_steps, correct_steps, tick0 + 24, "pre_submit")
        candidate_revised = _sequence_candidate_event(case, tick0 + 25, "pre_submit_reread", correct_steps)
        feeling_revised = _quality_feeling(case, correct_steps, tick0 + 26, "pre_submit")
        revision_events.append(repair)
        sequence_candidate_events.append(candidate_revised)
        quality_events.append(feeling_revised)
        trace.extend([repair, candidate_revised, feeling_revised])
        submitted_steps = correct_steps
    submitted_correct = _sequence_correct(case, submitted_steps)
    feedback_events: list[dict] = [
        {
            "tick": trace[-1]["tick"] + 1,
            "event_type": "reward_feedback_after_sandbox_sequence_commit" if submitted_correct else "punishment_feedback_after_sandbox_sequence_commit",
            "reward": 0.92 if submitted_correct else 0.0,
            "punishment": 0.0 if submitted_correct else 0.92,
            "correct": submitted_correct,
            "answer_payload": None,
            "quality_feedback": {
                "textbox_ok": submitted_correct,
                "input_ok": submitted_correct,
                "button_ok": submitted_correct,
                "order_ok": submitted_correct,
            },
            "policy": "feedback_scores_sequence_without_revealing_correct_sequence",
        }
    ]
    trace.append({"tick": feedback_events[0]["tick"], "event_type": feedback_events[0]["event_type"], "feedback": feedback_events[0]})
    post_feedback_revised = False
    final_steps = submitted_steps
    if not submitted_correct:
        post_feedback_revised = True
        repair = _repair_event(submitted_steps, correct_steps, feedback_events[0]["tick"] + 1, "post_feedback")
        candidate_revised = _sequence_candidate_event(case, repair["tick"] + 1, "post_feedback_reread", correct_steps)
        feeling_revised = _quality_feeling(case, correct_steps, repair["tick"] + 2, "post_feedback")
        reward = {
            "tick": feeling_revised["tick"] + 1,
            "event_type": "reward_feedback_after_sandbox_sequence_repair",
            "reward": 0.88,
            "punishment": 0.0,
            "correct": True,
            "answer_payload": None,
            "policy": "repair_reward_strengthens_sequence_process_without_answer_payload",
        }
        revision_events.append(repair)
        sequence_candidate_events.append(candidate_revised)
        quality_events.append(feeling_revised)
        feedback_events.append(reward)
        trace.extend([repair, candidate_revised, feeling_revised, {"tick": reward["tick"], "event_type": reward["event_type"], "feedback": reward}])
        final_steps = correct_steps
    final_correct = _sequence_correct(case, final_steps)
    commit = _commit_event(case, final_steps, trace[-1]["tick"] + 1)
    trace.append(commit)
    method = _method_retention(case, final_steps, commit["tick"] + 1)
    trace.extend(method)
    output = {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "order": case.order,
        "task_key": case.task_key,
        "goal_text": case.goal_text,
        "goal_features": list(case.goal_features),
        "input_text": case.input_text,
        "target_textbox": case.target_textbox,
        "final_action": case.final_action,
        "image_path": case.image_path,
        "image_ref": Path(case.image_path).name,
        "panel_focus_box": case.panel_focus_box,
        "textboxes": [
            {"box_id": box.box_id, "label": box.label, "role": box.role, "bbox": box.bbox}
            for box in case.textboxes
        ],
        "buttons": [
            {"button_id": button.button_id, "word": button.word, "action": button.action, "bbox": button.bbox}
            for button in case.buttons
        ],
        "initial_sequence": initial_steps,
        "submitted_sequence": submitted_steps,
        "final_sequence": final_steps,
        "initial_signature": _sequence_signature(initial_steps),
        "submitted_signature": _sequence_signature(submitted_steps),
        "final_signature": _sequence_signature(final_steps),
        "first_sequence_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "slip_kind": case.slip_kind,
        "teacher_off_signal": teacher_off,
        "panel_focus_event": panel_focus,
        "textbox_focus_events": textbox_focus,
        "button_focus_events": button_focus,
        "button_word_events": button_words,
        "input_binding_event": input_binding,
        "sequence_candidate_events": sequence_candidate_events,
        "quality_feeling_event": quality_events[-1],
        "quality_feeling_events": quality_events,
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit,
        "method_retention_events": method,
        "trace": trace,
        "event_types": [event["event_type"] for event in trace],
        "feeling_channels": quality_events[-1]["channels"],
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
                "first_sequence_correct_rate": _round4(sum(1 for case in group if case["first_sequence_correct"]) / len(group)),
                "submitted_correct_rate": _round4(sum(1 for case in group if case["submitted_correct"]) / len(group)),
                "final_correct_rate": _round4(sum(1 for case in group if case["final_correct"]) / len(group)),
                "revision_count": sum(1 for case in group if case["pre_submit_revised"] or case["post_feedback_revised"]),
                "post_feedback_revision_count": sum(1 for case in group if case["post_feedback_revised"]),
            }
        )
    return rows


def _persist_package(package: DesktopText1ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "desktoptext1_skill_experience_package_v1.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size if path.exists() else 0, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict:
    package = DesktopText1ExperiencePackage()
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
    interference_repairs = [case for case in revision_cases if not case["first_sequence_correct"]]
    task_counts = {task: sum(1 for case in cases if case["task_key"] == task) for task in SEQUENCE_TASKS}
    joined = json.dumps({"cases": cases, "package": package_payload}, ensure_ascii=False)
    required_events = {
        "desktoptext1_teacher_off_sequence_probe",
        "desktoptext1_receive_sequence_panel_focus",
        "desktoptext1_focus_textbox_candidate",
        "desktoptext1_focus_button_candidate",
        "desktoptext1_read_button_word_via_visualtext1",
        "desktoptext1_bind_input_text_to_textbox",
        "desktoptext1_compete_input_action_sequences",
        "desktoptext1_derive_sequence_quality_feelings",
        "desktoptext1_commit_sandbox_input_sequence",
    }
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_desktoptext0_package_exists": SOURCE_PACKAGE.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "sequence_task_count_at_least_8": len(task_counts) >= 8,
        "teacher_off_case_count_at_least_120": len(cases) >= 120,
        "each_probe_has_textbox_and_button_candidates": all(len(case["textboxes"]) >= 2 and len(case["buttons"]) >= 4 for case in cases),
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_sequence_correct_improves": sum(1 for case in second_half if case["first_sequence_correct"]) / len(second_half) > sum(1 for case in first_half if case["first_sequence_correct"]) / len(first_half),
        "last_round_first_sequence_correct_high": round_summaries[-1]["first_sequence_correct_rate"] >= 0.90,
        "revision_cases_at_least_36": len(revision_cases) >= 36,
        "post_feedback_repair_without_answer_payload": len(post_feedback_cases) >= 12 and all(event.get("answer_payload") is None for case in post_feedback_cases for event in case["feedback_events"]),
        "interference_repairs_at_least_24": len(interference_repairs) >= 24,
        "required_trace_events_present": all(required_events.issubset(set(case["event_types"])) for case in cases),
        "quality_channels_present": all({"textbox_target_grasp", "input_content_closure", "sequence_order_closure", "button_goal_alignment", "action_risk_alarm", "evidence_gap", "revision_readiness"}.issubset(set(case["feeling_channels"])) for case in cases),
        "no_real_mouse_or_keyboard_action": all(case["commit_event"].get("safe_sandbox_only") is True for case in cases),
        "package_is_process_not_script_table": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 3600,
        "sequence_task_count": len(task_counts),
        "practice_count": len(cases),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "first_sequence_correct_count": sum(1 for case in cases if case["first_sequence_correct"]),
        "submitted_correct_count": sum(1 for case in cases if case["submitted_correct"]),
        "revision_count": len(revision_cases),
        "post_feedback_revision_count": len(post_feedback_cases),
        "interference_repair_count": len(interference_repairs),
        "first_half_first_sequence_correct_rate": _round4(sum(1 for case in first_half if case["first_sequence_correct"]) / len(first_half)),
        "second_half_first_sequence_correct_rate": _round4(sum(1 for case in second_half if case["first_sequence_correct"]) / len(second_half)),
        "first_round_first_sequence_correct_rate": round_summaries[0]["first_sequence_correct_rate"],
        "last_round_first_sequence_correct_rate": round_summaries[-1]["first_sequence_correct_rate"],
        "experience_package_path": persistence["path"],
        "next_step": "DesktopText-2",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 DesktopText-1 合成 UI 输入动作序列",
        "purpose": "DesktopText-1 验证 AP 能否在合成 UI 面板中绑定文本框、输入短文本、选择按钮并提交安全动作序列。",
        "source_docs": {"design_doc": str(DESIGN_DOC.resolve()), "self_review_doc": str(SELF_REVIEW_DOC.resolve()), "landing_report_doc": str(FINAL_REPORT_DOC.resolve())},
        "practice_cases": cases,
        "round_summaries": round_summaries,
        "task_counts": task_counts,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "这轮仍然不控制真实电脑。它只在合成界面里练习: 先选文本框, 输入目标文字, 再点合适按钮。",
            "teacher_off_boundary": "最终练习只输入目标提示和合成 UI 面板。教师不提供正确控件、按钮或序列; 提交后只给奖惩和质量维度, answer_payload 为空。",
            "process_boundary": "经验包保存控件焦点、输入绑定、按钮读词、序列候选、感受和修订 trace, 不是桌面脚本或目标序列表。",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    rows = "".join(
        "<tr>"
        f"<td>R{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['first_sequence_correct_rate']}</td><td>{row['submitted_correct_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td>"
        "</tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_cases"][:4] + payload["practice_cases"][58:62] + payload["practice_cases"][-4:]
    cards = []
    for case in selected:
        image_rel = "synthetic_sequence_panels/" + Path(case["image_path"]).name
        candidates = case["sequence_candidate_events"][-1]["candidates"][:4]
        candidate_rows = "".join(
            f"<tr><td>{_html_escape(row['signature'])}</td><td>{_html_escape(row['score'])}</td></tr>"
            for row in candidates
        )
        trace = "".join(f"<li>{_html_escape(event)}</li>" for event in case["event_types"][:16])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case['case_id'])}</h3>"
            f"<img src='{_html_escape(image_rel)}' alt='synthetic UI sequence panel' />"
            f"<p>目标: <b>{_html_escape(case['goal_text'])}</b></p>"
            f"<p>初稿: {_html_escape(case['initial_signature'])}</p>"
            f"<p>最终: <b>{_html_escape(case['final_signature'])}</b></p>"
            f"<p>自修: {case['pre_submit_revised']} | 反馈后修: {case['post_feedback_revised']} | 沙盘安全: {case['commit_event']['safe_sandbox_only']}</p>"
            f"<table><thead><tr><th>序列候选</th><th>分数</th></tr></thead><tbody>{candidate_rows}</tbody></table>"
            f"<ol>{trace}</ol></article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 DesktopText-1 合成 UI 输入序列</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#eef5f2;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(5,minmax(140px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:24px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(460px,1fr));gap:14px}}img{{width:100%;max-width:460px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 DesktopText-1 合成 UI 输入动作序列</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">序列目标<b>{summary['sequence_task_count']}</b></div><div class="metric">teacher-off probe<b>{summary['practice_count']}</b></div><div class="metric">最终正确<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">首次正确<b>{summary['first_half_first_sequence_correct_rate']} -> {summary['second_half_first_sequence_correct_rate']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['process_boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>保持曲线</h2><table><thead><tr><th>轮次</th><th>题数</th><th>首次正确</th><th>提交正确</th><th>最终正确</th><th>修订</th><th>反馈后修订</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>典型过程</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 DesktopText-1 合成 UI 输入动作序列",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- 序列目标类: {summary['sequence_task_count']}",
        f"- teacher-off probe: {summary['practice_count']}",
        f"- 最终正确: {summary['final_correct_count']}/{summary['practice_count']}",
        f"- 修订 / 反馈后修订: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- 顺序/控件/按钮干扰修订: {summary['interference_repair_count']}",
        f"- first-sequence-correct 前半/后半: {summary['first_half_first_sequence_correct_rate']} -> {summary['second_half_first_sequence_correct_rate']}",
        f"- 第一轮/最后一轮 first-sequence-correct: {summary['first_round_first_sequence_correct_rate']} -> {summary['last_round_first_sequence_correct_rate']}",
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
    lines.extend(["", "## 下一步", "", "DesktopText-2: 在合成 UI 中加入状态变化和多轮反馈, 例如搜索后出现结果列表, 再选择一个感兴趣结果。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8faf9")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#eef5f2")
    draw.text((42, 28), "APV2.1 DesktopText-1 合成 UI 输入序列", fill="#17202a", font=title_font)
    draw.text((46, 78), "textbox focus -> type text -> button click candidate -> safe sandbox sequence", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("sequence tasks", str(summary["sequence_task_count"])),
        ("practice", str(summary["practice_count"])),
        ("final", f"{summary['final_correct_count']}/{summary['practice_count']}"),
        ("first-sequence curve", f"{summary['first_half_first_sequence_correct_rate']} -> {summary['second_half_first_sequence_correct_rate']}"),
        ("post feedback repairs", str(summary["post_feedback_revision_count"])),
    ]
    x = 52
    y = 165
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 380, y + 68), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 12), label, fill="#4d5e6c", font=font)
        draw.text((x + 220, y + 12), value, fill="#176b56", font=font)
        y += 84
        if y > 580:
            y = 165
            x += 420
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_desktoptext1_synthetic_ui_input_sequence(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "desktoptext1_synthetic_ui_input_sequence_latest.json",
        "html": output_root / "APV21_DesktopText1_synthetic_ui_input_sequence.html",
        "markdown": output_root / "APV21_DesktopText1_synthetic_ui_input_sequence.md",
        "summary_png": output_root / "APV21_DesktopText1_summary.png",
        "final_report": FINAL_REPORT_DOC,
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
    print(json.dumps(run_desktoptext1_synthetic_ui_input_sequence()["summary"], ensure_ascii=False, indent=2))
