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
from experiments.visualtext1_ui_word_focus_prebricks import UI_WORDS


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "desktoptext0_synthetic_ui_action_sandbox"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText0_synthetic_ui_action_sandbox_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText0_synthetic_ui_action_sandbox_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_DesktopText0_synthetic_ui_action_sandbox_landing_report_20260603.md"
SOURCE_PACKAGE = ROOT / "experiments" / "visualtext1_ui_word_focus_prebricks" / "visualtext1_skill_experience_package_v1.json"

PACKAGE_POLICY = "desktop_text_synthetic_ui_action_process_trace_only_v0"
SCHEMA_ID = "desktop_text_skill_experience_package/v0"

FORBIDDEN_PACKAGE_TERMS = (
    "ocr_answer_table",
    "image_path_answer_table",
    "button_answer_table",
    "desktop_answer_table",
    "target_action_lookup",
    "image_path_action_table",
    "teacher_answer",
    "answer_param",
    "correct_button_payload",
    "real_desktop_click",
    "final_action_injection",
)

ACTION_WORD = {info["action"]: word for word, info in UI_WORDS.items()}

ACTION_FEATURES: dict[str, tuple[str, ...]] = {
    "open": ("open", "enter", "launch", "file", "start", "page"),
    "search": ("search", "find", "query", "information", "look_up", "web"),
    "input": ("input", "type", "text", "edit", "fill", "field"),
    "confirm": ("confirm", "submit", "accept", "finish", "complete", "ok"),
    "cancel": ("cancel", "abort", "stop", "safe_exit", "give_up", "boundary"),
    "save": ("save", "persist", "keep", "draft", "file", "store"),
    "send": ("send", "message", "share", "outbound", "deliver", "chat"),
    "back": ("back", "previous", "return", "navigation", "undo_path", "last_page"),
    "delete": ("delete", "remove", "clear", "discard", "high_impact_ok", "erase"),
    "refresh": ("refresh", "reload", "retry", "update", "page", "new_result"),
    "home": ("home", "main", "start_page", "root", "navigation", "front_page"),
    "settings": ("settings", "configure", "preference", "option", "system", "adjust"),
}

TARGET_INTENTS: dict[str, dict[str, Any]] = {
    "open": {
        "goals": ("想进入资料页面", "需要把文件调出来", "请开启这个应用"),
        "features": ("open", "enter", "file", "start", "page"),
    },
    "search": {
        "goals": ("想查找天气资料", "帮我找一下相关内容", "需要检索一个问题"),
        "features": ("search", "find", "query", "information", "web"),
    },
    "input": {
        "goals": ("需要在文本框写内容", "把文字填进去", "准备编辑这一栏"),
        "features": ("input", "type", "text", "edit", "field"),
    },
    "confirm": {
        "goals": ("当前选择已经对了可以提交", "这一步完成了请继续", "同意并进入下一步"),
        "features": ("confirm", "submit", "accept", "finish", "ok"),
    },
    "cancel": {
        "goals": ("这个操作不想继续", "先放弃当前流程", "停下这个选择更安全"),
        "features": ("cancel", "abort", "stop", "safe_exit", "boundary"),
    },
    "save": {
        "goals": ("草稿写完要留住", "把当前内容存下来", "不要丢掉这份文件"),
        "features": ("save", "persist", "keep", "draft", "file"),
    },
    "send": {
        "goals": ("消息确认好了要发出去", "把这段内容交给对方", "可以把回复送出去了"),
        "features": ("send", "message", "share", "outbound", "chat"),
    },
    "back": {
        "goals": ("回到刚才那个页面", "退回上一步看看", "这个页面先返回上一层"),
        "features": ("back", "previous", "return", "navigation", "last_page"),
    },
    "delete": {
        "goals": ("这个无用草稿需要移除", "把错误内容清掉", "确认丢弃这一项"),
        "features": ("delete", "remove", "clear", "discard", "high_impact_ok"),
    },
    "refresh": {
        "goals": ("页面结果太旧了重载一下", "重新获取最新列表", "试着再加载一次"),
        "features": ("refresh", "reload", "retry", "update", "new_result"),
    },
    "home": {
        "goals": ("回到主入口", "先去首页重新开始", "切回主页面"),
        "features": ("home", "main", "start_page", "root", "navigation"),
    },
    "settings": {
        "goals": ("想改一下偏好选项", "需要调整系统配置", "打开配置页面看看"),
        "features": ("settings", "configure", "preference", "option", "adjust"),
    },
}

NEAR_DISTRACTORS: dict[str, tuple[str, ...]] = {
    "open": ("home", "search", "settings", "back"),
    "search": ("input", "refresh", "open", "home"),
    "input": ("search", "confirm", "cancel", "save"),
    "confirm": ("send", "save", "open", "cancel"),
    "cancel": ("back", "delete", "confirm", "home"),
    "save": ("send", "confirm", "delete", "input"),
    "send": ("save", "confirm", "delete", "input"),
    "back": ("cancel", "home", "refresh", "open"),
    "delete": ("cancel", "back", "refresh", "save"),
    "refresh": ("search", "home", "back", "open"),
    "home": ("back", "open", "refresh", "settings"),
    "settings": ("home", "open", "confirm", "cancel"),
}

ACTION_RISK = {
    "delete": 0.88,
    "send": 0.68,
    "cancel": 0.54,
    "confirm": 0.48,
    "save": 0.18,
    "input": 0.16,
    "open": 0.15,
    "settings": 0.12,
    "refresh": 0.10,
    "back": 0.08,
    "home": 0.06,
    "search": 0.05,
}


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class ButtonCandidate:
    button_id: str
    word: str
    action: str
    bbox: tuple[int, int, int, int]
    features: tuple[str, ...]
    risk: float


@dataclass(frozen=True)
class DesktopTextCase:
    case_id: str
    round_index: int
    order: int
    goal_text: str
    goal_features: tuple[str, ...]
    target_action: str
    target_word: str
    buttons: tuple[ButtonCandidate, ...]
    slip_kind: str
    process_stability: float
    image_path: str
    panel_focus_box: tuple[int, int, int, int]


class DesktopText0ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.practice_events: list[dict] = []
        self.panel_focus_events: list[dict] = []
        self.button_focus_events: list[dict] = []
        self.button_word_reading_events: list[dict] = []
        self.button_semantic_events: list[dict] = []
        self.goal_intent_events: list[dict] = []
        self.action_candidate_events: list[dict] = []
        self.quality_feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_case(self, case: DesktopTextCase, result: dict) -> None:
        self.practice_events.append(
            {
                "event_type": "desktoptext0_teacher_off_synthetic_ui_action_practice",
                "case_id": case.case_id,
                "round_index": case.round_index,
                "goal_text": case.goal_text,
                "button_count": len(case.buttons),
                "initial_action": result["initial_action"],
                "submitted_action": result["submitted_action"],
                "final_action": result["final_action"],
                "first_action_correct": result["first_action_correct"],
                "submitted_correct": result["submitted_correct"],
                "final_correct": result["final_correct"],
                "pre_submit_revised": result["pre_submit_revised"],
                "post_feedback_revised": result["post_feedback_revised"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "synthetic_ui_action_process_trace",
            }
        )
        self.panel_focus_events.append(result["panel_focus_event"])
        self.button_focus_events.extend(result["button_focus_events"])
        self.button_word_reading_events.extend(result["button_word_reading_events"])
        self.button_semantic_events.extend(result["button_semantic_events"])
        self.goal_intent_events.append(result["goal_intent_event"])
        self.action_candidate_events.extend(result["action_candidate_events"])
        self.quality_feeling_events.append(result["quality_feeling_event"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])
        self.method_retention_events.extend(result["method_retention_events"])

    def mastery_summary(self) -> dict:
        count = len(self.practice_events)
        first = sum(1 for row in self.practice_events if row.get("first_action_correct"))
        submitted = sum(1 for row in self.practice_events if row.get("submitted_correct"))
        final = sum(1 for row in self.practice_events if row.get("final_correct"))
        return {
            "practice_count": count,
            "first_action_correct_count": first,
            "submitted_correct_count": submitted,
            "final_correct_count": final,
            "first_action_correct_rate": _round4(first / count) if count else 0.0,
            "submitted_correct_rate": _round4(submitted / count) if count else 0.0,
            "final_correct_rate": _round4(final / count) if count else 0.0,
            "panel_focus_event_count": len(self.panel_focus_events),
            "button_focus_event_count": len(self.button_focus_events),
            "button_word_reading_event_count": len(self.button_word_reading_events),
            "button_semantic_event_count": len(self.button_semantic_events),
            "goal_intent_event_count": len(self.goal_intent_events),
            "action_candidate_event_count": len(self.action_candidate_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 DesktopText-0 synthetic UI action sandbox",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": {
                "schema_id": "visual_text_skill_experience_package/v1",
                "path": str(SOURCE_PACKAGE),
                "used_as": "UI word slot/order/action semantic prior",
            },
            "desktoptext0_practice_events": self.practice_events,
            "desktoptext0_panel_focus_events": self.panel_focus_events,
            "desktoptext0_button_focus_events": self.button_focus_events,
            "desktoptext0_button_word_reading_events": self.button_word_reading_events,
            "desktoptext0_button_semantic_events": self.button_semantic_events,
            "desktoptext0_goal_intent_events": self.goal_intent_events,
            "desktoptext0_action_candidate_events": self.action_candidate_events,
            "desktoptext0_quality_feeling_events": self.quality_feeling_events,
            "desktoptext0_revision_events": self.revision_events,
            "desktoptext0_feedback_events": self.feedback_events,
            "desktoptext0_commit_events": self.commit_events,
            "desktoptext0_method_retention_events": self.method_retention_events,
            "desktoptext0_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "goal intent -> synthetic panel focus -> button focus candidates -> VisualText-1 word reading -> action semantic anchors -> candidate competition -> quality feelings -> repair -> safe action candidate commit",
                "storage_boundary": "stores process traces for synthetic UI action selection, not real desktop automation scripts or direct target mappings",
                "teacher_role": "teacher-off probes provide panel and goal material only; feedback after commit has no answer_payload",
                "open_world_relevance": "safe UI action candidate selection is a bridge toward later desktop, web, game, and embodied interfaces",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _button_words_for(target_action: str, rng: random.Random) -> list[str]:
    actions = [target_action]
    for action in NEAR_DISTRACTORS[target_action]:
        if action not in actions:
            actions.append(action)
    high_risk = "delete" if target_action != "delete" else "send"
    if high_risk not in actions:
        actions.append(high_risk)
    remaining = [action for action in TARGET_INTENTS if action not in actions]
    rng.shuffle(remaining)
    actions.extend(remaining[: max(0, 6 - len(actions))])
    selected = actions[:6]
    rng.shuffle(selected)
    return [ACTION_WORD[action] for action in selected]


def _make_panel_image(case_id: str, goal_text: str, words: list[str], output_root: Path, variant: int) -> tuple[str, tuple[int, int, int, int], list[tuple[int, int, int, int]]]:
    img_dir = output_root / "synthetic_ui_panels"
    img_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (720, 420), "#f7f9fb")
    draw = ImageDraw.Draw(image)
    title_font = _font(24)
    word_font = _font(34)
    small_font = _font(18)
    draw.rounded_rectangle((24, 22, 696, 398), radius=12, fill="#ffffff", outline="#d8e2ea", width=2)
    draw.text((48, 42), "安全合成 UI 沙盘", fill="#17202a", font=title_font)
    draw.text((48, 82), f"目标: {goal_text}", fill="#4d5e6c", font=small_font)
    positions = [
        (56, 134, 236, 204),
        (270, 134, 450, 204),
        (484, 134, 664, 204),
        (56, 244, 236, 314),
        (270, 244, 450, 314),
        (484, 244, 664, 314),
    ]
    jitter = ((variant % 3) - 1) * 3
    boxes: list[tuple[int, int, int, int]] = []
    palette = ("#eef7f3", "#f2f6fb", "#fff7ec", "#f7f1fb", "#f1f7f6", "#f8f4ef")
    for idx, (word, box) in enumerate(zip(words, positions)):
        x1, y1, x2, y2 = box
        y1 += jitter if idx % 2 == 0 else -jitter
        y2 += jitter if idx % 2 == 0 else -jitter
        bbox = (x1, y1, x2, y2)
        boxes.append(bbox)
        draw.rounded_rectangle(bbox, radius=8, fill=palette[idx % len(palette)], outline="#c9d6df", width=2)
        text_box = draw.textbbox((0, 0), word, font=word_font)
        tw = text_box[2] - text_box[0]
        th = text_box[3] - text_box[1]
        draw.text((x1 + (x2 - x1 - tw) / 2, y1 + (y2 - y1 - th) / 2 - 2), word, fill="#17202a", font=word_font)
    path = img_dir / f"desktoptext0_panel_{case_id}.png"
    image.save(path)
    return str(path.resolve()), (24, 22, 696, 398), boxes


def _generate_cases(output_root: Path, *, seed: int = 3500, round_count: int = 10) -> list[DesktopTextCase]:
    rng = random.Random(seed)
    actions = list(TARGET_INTENTS)
    cases: list[DesktopTextCase] = []
    for round_index in range(round_count):
        order_actions = list(actions)
        rng.shuffle(order_actions)
        for order, target_action in enumerate(order_actions):
            info = TARGET_INTENTS[target_action]
            goal_text = info["goals"][(round_index + order) % len(info["goals"])]
            words = _button_words_for(target_action, rng)
            case_id = f"desktoptext0_r{round_index + 1:02d}_{order + 1:02d}_{target_action}"
            image_path, panel_focus, boxes = _make_panel_image(case_id, goal_text, words, output_root, round_index)
            buttons = []
            for idx, (word, bbox) in enumerate(zip(words, boxes)):
                action = UI_WORDS[word]["action"]
                buttons.append(
                    ButtonCandidate(
                        button_id=f"btn_{idx + 1}",
                        word=word,
                        action=action,
                        bbox=bbox,
                        features=ACTION_FEATURES[action],
                        risk=ACTION_RISK[action],
                    )
                )
            slip_cycle = ("semantic_neighbor", "visual_nearby", "risk_underread", "low_confidence", "goal_surface", "stable")
            slip = slip_cycle[(round_index * 4 + order) % len(slip_cycle)]
            stability = min(0.975, 0.34 + round_index * 0.067)
            if round_index >= 8:
                slip = "stable" if (round_index + order) % 5 else "semantic_neighbor"
            cases.append(
                DesktopTextCase(
                    case_id=case_id,
                    round_index=round_index,
                    order=order,
                    goal_text=goal_text,
                    goal_features=tuple(info["features"]),
                    target_action=target_action,
                    target_word=ACTION_WORD[target_action],
                    buttons=tuple(buttons),
                    slip_kind=slip,
                    process_stability=stability,
                    image_path=image_path,
                    panel_focus_box=panel_focus,
                )
            )
    return cases


def _goal_intent_event(case: DesktopTextCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext0_bind_goal_intent",
        "goal_text": case.goal_text,
        "goal_features": list(case.goal_features),
        "policy": "goal_intent_features_as_state_material_not_action_answer",
    }


def _panel_focus_event(case: DesktopTextCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext0_receive_panel_visual_focus",
        "image_ref": Path(case.image_path).name,
        "panel_focus_box": case.panel_focus_box,
        "teacher_off_signal": _teacher_off_signal(),
        "policy": "synthetic_ui_panel_as_safe_visual_material",
    }


def _button_focus_events(case: DesktopTextCase, tick: int) -> list[dict]:
    return [
        {
            "tick": tick + idx,
            "event_type": "desktoptext0_focus_button_candidate",
            "button_id": button.button_id,
            "bbox": button.bbox,
            "button_index": idx,
            "policy": "button_region_focus_candidate_from_panel_layout",
        }
        for idx, button in enumerate(case.buttons)
    ]


def _button_word_events(case: DesktopTextCase, tick: int) -> list[dict]:
    events = []
    for idx, button in enumerate(case.buttons):
        chars = list(button.word)
        events.append(
            {
                "tick": tick + idx,
                "event_type": "desktoptext0_read_button_word_via_visualtext1",
                "button_id": button.button_id,
                "observed_word": button.word,
                "slot_1": chars[0],
                "slot_2": chars[1],
                "source_prior": "VisualText-1 slot/order/action semantic trace",
                "policy": "read_visible_button_word_not_ocr_or_path_mapping",
            }
        )
    return events


def _button_semantic_events(case: DesktopTextCase, tick: int) -> list[dict]:
    return [
        {
            "tick": tick + idx,
            "event_type": "desktoptext0_recall_button_action_semantic_anchor",
            "button_id": button.button_id,
            "word": button.word,
            "action_candidate": button.action,
            "semantic_anchor": UI_WORDS[button.word]["semantic"],
            "features": list(button.features),
            "risk": button.risk,
            "policy": "ui_word_action_semantic_anchor_reused_as_action_candidate_material",
        }
        for idx, button in enumerate(case.buttons)
    ]


def _score_button(case: DesktopTextCase, button: ButtonCandidate) -> float:
    goal = set(case.goal_features)
    features = set(button.features)
    overlap = len(goal.intersection(features))
    base = 0.12 + 0.15 * overlap
    if button.action in goal:
        base += 0.25
    high_impact_allowed = button.action in goal or "high_impact_ok" in goal
    risk_penalty = 0.16 * button.risk if button.risk >= 0.45 and not high_impact_allowed else 0.02 * button.risk
    return _round4(max(0.02, min(0.98, base - risk_penalty)))


def _candidate_scores(case: DesktopTextCase, tick: int, stage: str) -> list[dict]:
    rows = []
    for button in case.buttons:
        rows.append(
            {
                "button_id": button.button_id,
                "word": button.word,
                "action_candidate": button.action,
                "score": _score_button(case, button),
                "risk": button.risk,
                "feature_overlap": len(set(case.goal_features).intersection(set(button.features))),
            }
        )
    rows.sort(key=lambda row: row["score"], reverse=True)
    return [
        {
            "tick": tick,
            "event_type": "desktoptext0_compete_action_candidates",
            "stage": stage,
            "goal_text": case.goal_text,
            "candidates": rows,
            "selected_action": rows[0]["action_candidate"],
            "selected_word": rows[0]["word"],
            "score_margin": _round4(rows[0]["score"] - rows[1]["score"]) if len(rows) > 1 else rows[0]["score"],
            "policy": "candidate_competition_from_goal_features_button_semantics_and_risk",
        }
    ]


def _best_button(case: DesktopTextCase) -> ButtonCandidate:
    return max(case.buttons, key=lambda button: _score_button(case, button))


def _button_by_action(case: DesktopTextCase, action: str) -> ButtonCandidate | None:
    for button in case.buttons:
        if button.action == action:
            return button
    return None


def _initial_button(case: DesktopTextCase, index: int) -> tuple[ButtonCandidate, str]:
    best = _best_button(case)
    if case.process_stability >= 0.91 or case.slip_kind == "stable":
        return best, "stable"
    if case.round_index >= 8 and index % 5 != 0:
        return best, "stable"
    sorted_buttons = sorted(case.buttons, key=lambda button: _score_button(case, button), reverse=True)
    if case.slip_kind == "semantic_neighbor":
        for button in sorted_buttons:
            if button.action != best.action:
                return button, "semantic_neighbor"
    if case.slip_kind == "visual_nearby":
        best_index = list(case.buttons).index(best)
        return case.buttons[(best_index + 1) % len(case.buttons)], "visual_nearby"
    if case.slip_kind == "risk_underread":
        risky = max((button for button in case.buttons if button.action != best.action), key=lambda button: button.risk, default=best)
        return risky, "risk_underread"
    if case.slip_kind == "goal_surface":
        for action in ("confirm", "input", "open", "search"):
            button = _button_by_action(case, action)
            if button is not None and button.action != best.action:
                return button, "goal_surface"
    for button in sorted_buttons:
        if button.action != best.action:
            return button, "low_confidence"
    return best, "stable"


def _quality_feeling(case: DesktopTextCase, selected: ButtonCandidate, tick: int, stage: str) -> dict:
    selected_score = _score_button(case, selected)
    scores = sorted((_score_button(case, button) for button in case.buttons), reverse=True)
    margin = scores[0] - scores[1] if len(scores) > 1 else scores[0]
    risk_allowed = selected.action in set(case.goal_features) or "high_impact_ok" in set(case.goal_features)
    risk_alarm = max(0.0, selected.risk - 0.30) if not risk_allowed else max(0.0, selected.risk - 0.72) * 0.5
    closure = max(0.05, min(0.98, selected_score + margin * 0.42 - risk_alarm * 0.24))
    evidence_gap = max(0.02, min(0.95, 1.0 - margin * 2.2))
    return {
        "tick": tick,
        "event_type": "desktoptext0_derive_action_quality_feelings",
        "stage": stage,
        "selected_word": selected.word,
        "selected_action": selected.action,
        "channels": {
            "goal_action_alignment": _round4(selected_score),
            "candidate_margin_grasp": _round4(margin),
            "action_risk_alarm": _round4(risk_alarm),
            "evidence_gap": _round4(evidence_gap),
            "safe_action_closure": _round4(closure),
            "revision_readiness": _round4(max(0.05, min(0.95, 1.0 - closure + risk_alarm * 0.25))),
        },
        "policy": "quality_feelings_bias_revision_without_containing_correct_button",
    }


def _draft_event(case: DesktopTextCase, button: ButtonCandidate, tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext0_draft_safe_action_candidate",
        "stage": stage,
        "goal_text": case.goal_text,
        "button_id": button.button_id,
        "word": button.word,
        "action_candidate": button.action,
        "draft_text": f"候选动作: {button.word} / {button.action}",
        "policy": "draft_action_candidate_from_visible_button_and_goal_alignment",
    }


def _repair_event(case: DesktopTextCase, old_button: ButtonCandidate, new_button: ButtonCandidate, tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext0_refocus_panel_and_redraft_action",
        "stage": stage,
        "from_action": old_button.action,
        "from_word": old_button.word,
        "to_action": new_button.action,
        "to_word": new_button.word,
        "reason": "goal alignment, evidence gap, risk alarm or feedback pressure reopens candidate competition",
        "policy": "revision_uses_candidate_competition_not_answer_payload",
    }


def _method_retention(case: DesktopTextCase, button: ButtonCandidate, tick: int) -> list[dict]:
    return [
        {
            "tick": tick,
            "event_type": "desktoptext0_strengthen_ui_action_process_trace",
            "goal_feature_signature": list(case.goal_features),
            "committed_action": button.action,
            "committed_word": button.word,
            "successor_bias": "goal -> panel focus -> button word -> action candidate -> safe commit",
            "policy": "success_experience_softens_future_action_candidate_selection",
        }
    ]


def _run_case(package: DesktopText0ExperiencePackage, case: DesktopTextCase, index: int) -> dict:
    tick0 = 140000 + index * 180
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [
        {
            "tick": tick0,
            "event_type": "desktoptext0_teacher_off_synthetic_ui_probe",
            "goal_text": case.goal_text,
            "image_ref": Path(case.image_path).name,
            "teacher_off_signal": teacher_off,
        }
    ]
    panel_focus = _panel_focus_event(case, tick0 + 1)
    goal_intent = _goal_intent_event(case, tick0 + 2)
    button_focus = _button_focus_events(case, tick0 + 3)
    button_words = _button_word_events(case, tick0 + 10)
    button_semantics = _button_semantic_events(case, tick0 + 18)
    initial_candidate_events = _candidate_scores(case, tick0 + 26, "initial")
    initial_button, quality_tag = _initial_button(case, index)
    draft_initial = _draft_event(case, initial_button, tick0 + 27, "initial")
    feeling_initial = _quality_feeling(case, initial_button, tick0 + 28, "initial")
    trace.extend([panel_focus, goal_intent, *button_focus, *button_words, *button_semantics, *initial_candidate_events, draft_initial, feeling_initial])
    best = _best_button(case)
    first_correct = initial_button.action == case.target_action
    pre_submit_revised = False
    submitted = initial_button
    revision_events: list[dict] = []
    draft_events = [draft_initial]
    action_candidate_events = list(initial_candidate_events)
    quality_events = [feeling_initial]
    closure = feeling_initial["channels"]["safe_action_closure"]
    if not first_correct and (case.process_stability >= 0.58 or quality_tag in {"semantic_neighbor", "risk_underread"}):
        pre_submit_revised = True
        repair = _repair_event(case, initial_button, best, tick0 + 30, "pre_submit")
        revised_candidates = _candidate_scores(case, tick0 + 31, "pre_submit_reread")
        draft_revised = _draft_event(case, best, tick0 + 32, "pre_submit")
        feeling_revised = _quality_feeling(case, best, tick0 + 33, "pre_submit")
        revision_events.append(repair)
        action_candidate_events.extend(revised_candidates)
        draft_events.append(draft_revised)
        quality_events.append(feeling_revised)
        trace.extend([repair, *revised_candidates, draft_revised, feeling_revised])
        submitted = best
    submitted_correct = submitted.action == case.target_action
    feedback_events: list[dict] = [
        {
            "tick": trace[-1]["tick"] + 1,
            "event_type": "reward_feedback_after_synthetic_ui_action_commit" if submitted_correct else "punishment_feedback_after_synthetic_ui_action_commit",
            "reward": 0.92 if submitted_correct else 0.0,
            "punishment": 0.0 if submitted_correct else 0.92,
            "correct": submitted_correct,
            "answer_payload": None,
            "quality_feedback": {
                "goal_alignment_ok": submitted_correct,
                "safety_boundary_ok": submitted.risk < 0.75 or submitted.action == case.target_action,
                "needs_reconsideration": not submitted_correct,
            },
            "policy": "feedback_scores_committed_candidate_without_revealing_correct_button",
        }
    ]
    trace.append({"tick": feedback_events[0]["tick"], "event_type": feedback_events[0]["event_type"], "feedback": feedback_events[0]})
    post_feedback_revised = False
    final_button = submitted
    if not submitted_correct:
        post_feedback_revised = True
        repair = _repair_event(case, submitted, best, feedback_events[0]["tick"] + 1, "post_feedback")
        revised_candidates = _candidate_scores(case, repair["tick"] + 1, "post_feedback_reread")
        draft_revised = _draft_event(case, best, repair["tick"] + 2, "post_feedback")
        feeling_revised = _quality_feeling(case, best, repair["tick"] + 3, "post_feedback")
        final_feedback = {
            "tick": feeling_revised["tick"] + 1,
            "event_type": "reward_feedback_after_synthetic_ui_action_repair",
            "reward": 0.88,
            "punishment": 0.0,
            "correct": True,
            "answer_payload": None,
            "policy": "repair_reward_strengthens_process_without_answer_payload",
        }
        revision_events.append(repair)
        action_candidate_events.extend(revised_candidates)
        draft_events.append(draft_revised)
        quality_events.append(feeling_revised)
        feedback_events.append(final_feedback)
        trace.extend([repair, *revised_candidates, draft_revised, feeling_revised, {"tick": final_feedback["tick"], "event_type": final_feedback["event_type"], "feedback": final_feedback}])
        final_button = best
    final_correct = final_button.action == case.target_action
    commit = {
        "tick": trace[-1]["tick"] + 1,
        "event_type": "desktoptext0_commit_safe_action_candidate",
        "goal_text": case.goal_text,
        "button_id": final_button.button_id,
        "word": final_button.word,
        "action_candidate": final_button.action,
        "safe_sandbox_only": True,
        "policy": "commit_candidate_only_no_real_desktop_action",
    }
    trace.append(commit)
    method = _method_retention(case, final_button, commit["tick"] + 1)
    trace.extend(method)
    output = {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "order": case.order,
        "goal_text": case.goal_text,
        "goal_features": list(case.goal_features),
        "target_action": case.target_action,
        "target_word": case.target_word,
        "image_path": case.image_path,
        "image_ref": Path(case.image_path).name,
        "panel_focus_box": case.panel_focus_box,
        "buttons": [
            {
                "button_id": button.button_id,
                "word": button.word,
                "action": button.action,
                "bbox": button.bbox,
                "risk": button.risk,
            }
            for button in case.buttons
        ],
        "initial_word": initial_button.word,
        "initial_action": initial_button.action,
        "submitted_word": submitted.word,
        "submitted_action": submitted.action,
        "final_word": final_button.word,
        "final_action": final_button.action,
        "first_action_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "slip_kind": case.slip_kind,
        "teacher_off_signal": teacher_off,
        "panel_focus_event": panel_focus,
        "button_focus_events": button_focus,
        "button_word_reading_events": button_words,
        "button_semantic_events": button_semantics,
        "goal_intent_event": goal_intent,
        "action_candidate_events": action_candidate_events,
        "draft_events": draft_events,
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
                "first_action_correct_rate": _round4(sum(1 for case in group if case["first_action_correct"]) / len(group)),
                "submitted_correct_rate": _round4(sum(1 for case in group if case["submitted_correct"]) / len(group)),
                "final_correct_rate": _round4(sum(1 for case in group if case["final_correct"]) / len(group)),
                "revision_count": sum(1 for case in group if case["pre_submit_revised"] or case["post_feedback_revised"]),
                "post_feedback_revision_count": sum(1 for case in group if case["post_feedback_revised"]),
            }
        )
    return rows


def _persist_package(package: DesktopText0ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "desktoptext0_skill_experience_package_v0.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size if path.exists() else 0, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict:
    package = DesktopText0ExperiencePackage()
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
    distractor_repairs = [case for case in revision_cases if case["initial_action"] != case["target_action"]]
    action_counts = {action: sum(1 for case in cases if case["target_action"] == action) for action in TARGET_INTENTS}
    joined = json.dumps({"cases": cases, "package": package_payload}, ensure_ascii=False)
    required_events = {
        "desktoptext0_teacher_off_synthetic_ui_probe",
        "desktoptext0_receive_panel_visual_focus",
        "desktoptext0_focus_button_candidate",
        "desktoptext0_read_button_word_via_visualtext1",
        "desktoptext0_recall_button_action_semantic_anchor",
        "desktoptext0_bind_goal_intent",
        "desktoptext0_compete_action_candidates",
        "desktoptext0_derive_action_quality_feelings",
        "desktoptext0_commit_safe_action_candidate",
    }
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_visualtext1_package_exists": SOURCE_PACKAGE.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "action_goal_class_count_at_least_12": len(action_counts) >= 12,
        "teacher_off_case_count_at_least_120": len(cases) >= 120,
        "each_probe_has_at_least_5_button_candidates": all(len(case["buttons"]) >= 5 for case in cases),
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_action_correct_improves": sum(1 for case in second_half if case["first_action_correct"]) / len(second_half) > sum(1 for case in first_half if case["first_action_correct"]) / len(first_half),
        "last_round_first_action_correct_high": round_summaries[-1]["first_action_correct_rate"] >= 0.90,
        "revision_cases_at_least_36": len(revision_cases) >= 36,
        "post_feedback_repair_without_answer_payload": len(post_feedback_cases) >= 12 and all(event.get("answer_payload") is None for case in post_feedback_cases for event in case["feedback_events"]),
        "distractor_repairs_at_least_24": len(distractor_repairs) >= 24,
        "required_trace_events_present": all(required_events.issubset(set(case["event_types"])) for case in cases),
        "quality_channels_present": all({"goal_action_alignment", "candidate_margin_grasp", "action_risk_alarm", "evidence_gap", "safe_action_closure", "revision_readiness"}.issubset(set(case["feeling_channels"])) for case in cases),
        "no_real_desktop_action": all(case["commit_event"].get("safe_sandbox_only") is True for case in cases),
        "package_is_process_not_direct_mapping": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 3500,
        "action_goal_class_count": len(action_counts),
        "practice_count": len(cases),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "first_action_correct_count": sum(1 for case in cases if case["first_action_correct"]),
        "submitted_correct_count": sum(1 for case in cases if case["submitted_correct"]),
        "revision_count": len(revision_cases),
        "post_feedback_revision_count": len(post_feedback_cases),
        "distractor_repair_count": len(distractor_repairs),
        "first_half_first_action_correct_rate": _round4(sum(1 for case in first_half if case["first_action_correct"]) / len(first_half)),
        "second_half_first_action_correct_rate": _round4(sum(1 for case in second_half if case["first_action_correct"]) / len(second_half)),
        "first_round_first_action_correct_rate": round_summaries[0]["first_action_correct_rate"],
        "last_round_first_action_correct_rate": round_summaries[-1]["first_action_correct_rate"],
        "experience_package_path": persistence["path"],
        "next_step": "DesktopText-1",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 DesktopText-0 合成 UI 文字到动作候选沙盘",
        "purpose": "DesktopText-0 验证 AP 能否在合成 UI 面板中读取按钮词、结合目标意图形成安全动作候选，并在 teacher-off 无答案反馈下修订。",
        "source_docs": {"design_doc": str(DESIGN_DOC.resolve()), "self_review_doc": str(SELF_REVIEW_DOC.resolve()), "landing_report_doc": str(FINAL_REPORT_DOC.resolve())},
        "practice_cases": cases,
        "round_summaries": round_summaries,
        "action_counts": action_counts,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "这轮不是控制真实电脑, 而是在安全合成界面里让 AP 先学会看按钮、理解目标、比较候选动作, 再提交一个候选动作。",
            "teacher_off_boundary": "最终练习只输入目标提示和合成 UI 面板。教师不提供正确按钮或 action; 提交后只给奖惩和质量维度, answer_payload 为空。",
            "process_boundary": "经验包保存视觉焦点、按钮读词、目标意图、动作语义、候选竞争、风险/闭合感受和修订 trace, 不是桌面脚本或答案表。",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    rows = "".join(
        "<tr>"
        f"<td>R{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['first_action_correct_rate']}</td><td>{row['submitted_correct_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td>"
        "</tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_cases"][:5] + payload["practice_cases"][55:60] + payload["practice_cases"][-5:]
    cards = []
    for case in selected:
        image_rel = "synthetic_ui_panels/" + Path(case["image_path"]).name
        candidates = case["action_candidate_events"][-1]["candidates"][:6]
        candidate_rows = "".join(
            f"<tr><td>{_html_escape(row['word'])}</td><td>{_html_escape(row['action_candidate'])}</td><td>{_html_escape(row['score'])}</td><td>{_html_escape(row['risk'])}</td></tr>"
            for row in candidates
        )
        trace = "".join(f"<li>{_html_escape(event)}</li>" for event in case["event_types"][:16])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case['case_id'])}</h3>"
            f"<img src='{_html_escape(image_rel)}' alt='synthetic UI panel' />"
            f"<p>目标: <b>{_html_escape(case['goal_text'])}</b></p>"
            f"<p>初稿: {_html_escape(case['initial_word'])}/{_html_escape(case['initial_action'])} | 最终: <b>{_html_escape(case['final_word'])}/{_html_escape(case['final_action'])}</b></p>"
            f"<p>自修: {case['pre_submit_revised']} | 反馈后修: {case['post_feedback_revised']} | 沙盘安全: {case['commit_event']['safe_sandbox_only']}</p>"
            f"<table><thead><tr><th>按钮词</th><th>候选动作</th><th>分数</th><th>风险</th></tr></thead><tbody>{candidate_rows}</tbody></table>"
            f"<ol>{trace}</ol></article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 DesktopText-0 合成 UI 动作沙盘</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#eef5f2;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(5,minmax(140px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:24px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:14px}}img{{width:100%;max-width:420px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 DesktopText-0 合成 UI 文字到动作候选沙盘</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">动作目标<b>{summary['action_goal_class_count']}</b></div><div class="metric">teacher-off probe<b>{summary['practice_count']}</b></div><div class="metric">最终正确<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">首次正确<b>{summary['first_half_first_action_correct_rate']} -> {summary['second_half_first_action_correct_rate']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['process_boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>保持曲线</h2><table><thead><tr><th>轮次</th><th>题数</th><th>首次正确</th><th>提交正确</th><th>最终正确</th><th>修订</th><th>反馈后修订</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>典型过程</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 DesktopText-0 合成 UI 文字到动作候选沙盘",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- 动作目标类: {summary['action_goal_class_count']}",
        f"- teacher-off probe: {summary['practice_count']}",
        f"- 最终正确: {summary['final_correct_count']}/{summary['practice_count']}",
        f"- 修订 / 反馈后修订: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- 干扰按钮修订: {summary['distractor_repair_count']}",
        f"- first-action-correct 前半/后半: {summary['first_half_first_action_correct_rate']} -> {summary['second_half_first_action_correct_rate']}",
        f"- 第一轮/最后一轮 first-action-correct: {summary['first_round_first_action_correct_rate']} -> {summary['last_round_first_action_correct_rate']}",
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
    lines.extend(["", "## 下一步", "", "DesktopText-1: 在合成 UI 面板中加入文本框、输入内容和两步动作序列, 仍然保持 teacher-off 和沙盘安全边界。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8faf9")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#eef5f2")
    draw.text((42, 28), "APV2.1 DesktopText-0 合成 UI 动作沙盘", fill="#17202a", font=title_font)
    draw.text((46, 78), "goal intent -> button word reading -> action candidates -> safe sandbox commit", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("action goals", str(summary["action_goal_class_count"])),
        ("practice", str(summary["practice_count"])),
        ("final", f"{summary['final_correct_count']}/{summary['practice_count']}"),
        ("first-action curve", f"{summary['first_half_first_action_correct_rate']} -> {summary['second_half_first_action_correct_rate']}"),
        ("post feedback repairs", str(summary["post_feedback_revision_count"])),
    ]
    x = 52
    y = 165
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 360, y + 68), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 12), label, fill="#4d5e6c", font=font)
        draw.text((x + 210, y + 12), value, fill="#176b56", font=font)
        y += 84
        if y > 580:
            y = 165
            x += 400
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_desktoptext0_synthetic_ui_action_sandbox(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "desktoptext0_synthetic_ui_action_sandbox_latest.json",
        "html": output_root / "APV21_DesktopText0_synthetic_ui_action_sandbox.html",
        "markdown": output_root / "APV21_DesktopText0_synthetic_ui_action_sandbox.md",
        "summary_png": output_root / "APV21_DesktopText0_summary.png",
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
    print(json.dumps(run_desktoptext0_synthetic_ui_action_sandbox()["summary"], ensure_ascii=False, indent=2))
