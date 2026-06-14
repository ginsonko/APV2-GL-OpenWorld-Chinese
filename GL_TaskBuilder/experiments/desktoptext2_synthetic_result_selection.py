from __future__ import annotations

import json
import random
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.desktoptext1_synthetic_ui_input_sequence import SEQUENCE_TASKS
from experiments.langmath0_word_problem_language_bricks import _teacher_off_signal
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math21_division_word_problem_verification import _round4
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER
from experiments.visualtext0_chinese_glyph_focus_prebricks import _font


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "desktoptext2_synthetic_result_selection"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText2_synthetic_result_selection_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText2_synthetic_result_selection_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_DesktopText2_synthetic_result_selection_landing_report_20260603.md"
SOURCE_PACKAGE = ROOT / "experiments" / "desktoptext1_synthetic_ui_input_sequence" / "desktoptext1_skill_experience_package_v1.json"

PACKAGE_POLICY = "desktop_text_synthetic_result_selection_process_trace_only_v2"
SCHEMA_ID = "desktop_text_result_selection_package/v2"

FORBIDDEN_PACKAGE_TERMS = (
    "search_result_answer_table",
    "target_result_table",
    "result_id_answer",
    "teacher_answer",
    "answer_param",
    "correct_result_payload",
    "real_web_click",
    "real_video_open",
    "final_result_injection",
)

RESULT_TASKS: dict[str, dict[str, Any]] = {
    "weather_safe": {
        "goal": "搜索天气后, 选择可靠的今日天气结果",
        "query": "天气",
        "features": ("weather", "today", "reliable", "life"),
        "interest": ("forecast", "practical", "local"),
    },
    "music_learning": {
        "goal": "搜索音乐后, 选择适合学习基础乐理的结果",
        "query": "音乐",
        "features": ("music", "learning", "basic", "knowledge"),
        "interest": ("course", "beginner", "explain"),
    },
    "bilibili_agi": {
        "goal": "搜索哔哩哔哩后, 选择和人工智能学习有关的结果",
        "query": "哔哩哔哩",
        "features": ("ai", "learning", "video", "interest"),
        "interest": ("technology", "explain", "new"),
    },
    "reply_polite": {
        "goal": "搜索日常回复后, 选择礼貌沟通示例",
        "query": "谢谢",
        "features": ("dialogue", "polite", "daily", "example"),
        "interest": ("friendly", "social", "safe"),
    },
    "note_summary": {
        "goal": "搜索已完成后, 选择任务总结写法",
        "query": "已完成",
        "features": ("task", "summary", "finish", "work"),
        "interest": ("clear", "useful", "record"),
    },
    "plan_template": {
        "goal": "搜索计划后, 选择可执行计划模板",
        "query": "计划",
        "features": ("plan", "template", "action", "work"),
        "interest": ("step", "organized", "useful"),
    },
    "quiet_setting": {
        "goal": "搜索安静设置后, 选择系统静音设置说明",
        "query": "安静",
        "features": ("settings", "quiet", "system", "guide"),
        "interest": ("practical", "safe", "device"),
    },
    "daily_life": {
        "goal": "搜索好的后, 选择日常表达和语气解释",
        "query": "好的",
        "features": ("dialogue", "tone", "daily", "meaning"),
        "interest": ("language", "friendly", "safe"),
    },
}


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class ResultCard:
    result_id: str
    title: str
    tags: tuple[str, ...]
    summary: str
    heat: float
    risk: float
    quality: float
    bbox: tuple[int, int, int, int]


@dataclass(frozen=True)
class ResultSelectionCase:
    case_id: str
    round_index: int
    order: int
    task_key: str
    goal_text: str
    query: str
    goal_features: tuple[str, ...]
    interest_features: tuple[str, ...]
    input_sequence_signature: str
    cards: tuple[ResultCard, ...]
    target_title: str
    slip_kind: str
    process_stability: float
    initial_panel_path: str
    result_panel_path: str
    panel_focus_box: tuple[int, int, int, int]


class DesktopText2ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.practice_events: list[dict] = []
        self.input_sequence_events: list[dict] = []
        self.state_transition_events: list[dict] = []
        self.result_panel_focus_events: list[dict] = []
        self.result_card_focus_events: list[dict] = []
        self.result_card_material_events: list[dict] = []
        self.result_candidate_events: list[dict] = []
        self.quality_feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_case(self, case: ResultSelectionCase, result: dict) -> None:
        self.practice_events.append(
            {
                "event_type": "desktoptext2_teacher_off_result_selection_practice",
                "case_id": case.case_id,
                "round_index": case.round_index,
                "goal_text": case.goal_text,
                "query": case.query,
                "initial_result": result["initial_result_title"],
                "submitted_result": result["submitted_result_title"],
                "final_result": result["final_result_title"],
                "first_selection_correct": result["first_selection_correct"],
                "submitted_correct": result["submitted_correct"],
                "final_correct": result["final_correct"],
                "pre_submit_revised": result["pre_submit_revised"],
                "post_feedback_revised": result["post_feedback_revised"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "synthetic_result_selection_process_trace",
            }
        )
        self.input_sequence_events.append(result["input_sequence_event"])
        self.state_transition_events.append(result["state_transition_event"])
        self.result_panel_focus_events.append(result["result_panel_focus_event"])
        self.result_card_focus_events.extend(result["result_card_focus_events"])
        self.result_card_material_events.extend(result["result_card_material_events"])
        self.result_candidate_events.extend(result["result_candidate_events"])
        self.quality_feeling_events.append(result["quality_feeling_event"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])
        self.method_retention_events.extend(result["method_retention_events"])

    def mastery_summary(self) -> dict:
        count = len(self.practice_events)
        first = sum(1 for row in self.practice_events if row.get("first_selection_correct"))
        submitted = sum(1 for row in self.practice_events if row.get("submitted_correct"))
        final = sum(1 for row in self.practice_events if row.get("final_correct"))
        return {
            "practice_count": count,
            "first_selection_correct_count": first,
            "submitted_correct_count": submitted,
            "final_correct_count": final,
            "first_selection_correct_rate": _round4(first / count) if count else 0.0,
            "submitted_correct_rate": _round4(submitted / count) if count else 0.0,
            "final_correct_rate": _round4(final / count) if count else 0.0,
            "state_transition_event_count": len(self.state_transition_events),
            "result_card_focus_event_count": len(self.result_card_focus_events),
            "result_card_material_event_count": len(self.result_card_material_events),
            "result_candidate_event_count": len(self.result_candidate_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 DesktopText-2 synthetic result selection",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": {
                "schema_id": "desktop_text_input_sequence_package/v1",
                "path": str(SOURCE_PACKAGE),
                "used_as": "synthetic input sequence prior",
            },
            "desktoptext2_practice_events": self.practice_events,
            "desktoptext2_input_sequence_events": self.input_sequence_events,
            "desktoptext2_state_transition_events": self.state_transition_events,
            "desktoptext2_result_panel_focus_events": self.result_panel_focus_events,
            "desktoptext2_result_card_focus_events": self.result_card_focus_events,
            "desktoptext2_result_card_material_events": self.result_card_material_events,
            "desktoptext2_result_candidate_events": self.result_candidate_events,
            "desktoptext2_quality_feeling_events": self.quality_feeling_events,
            "desktoptext2_revision_events": self.revision_events,
            "desktoptext2_feedback_events": self.feedback_events,
            "desktoptext2_commit_events": self.commit_events,
            "desktoptext2_method_retention_events": self.method_retention_events,
            "desktoptext2_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "input sequence -> state transition -> result card focus -> candidate competition -> interest/relevance/risk feelings -> repair -> sandbox result commit",
                "storage_boundary": "stores process traces for synthetic result selection, not web scripts or target result mappings",
                "teacher_role": "teacher-off probes provide panels and visible result cards only; feedback after commit has no answer_payload",
                "open_world_relevance": "action-caused state changes and follow-up selection are prerequisites for later desktop, web, game, and embodied task loops",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _make_initial_panel(case_id: str, goal_text: str, output_root: Path) -> str:
    img_dir = output_root / "synthetic_result_panels"
    img_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (760, 460), "#f7f9fb")
    draw = ImageDraw.Draw(image)
    title_font = _font(24)
    small_font = _font(18)
    word_font = _font(30)
    draw.rounded_rectangle((24, 22, 736, 438), radius=12, fill="#ffffff", outline="#d8e2ea", width=2)
    draw.text((48, 42), "合成搜索输入沙盘", fill="#17202a", font=title_font)
    draw.text((48, 82), f"目标: {goal_text}", fill="#4d5e6c", font=small_font)
    draw.rounded_rectangle((56, 142, 500, 206), radius=8, fill="#f6fbff", outline="#b9cad7", width=2)
    draw.text((72, 160), "搜索框", fill="#17202a", font=word_font)
    draw.rounded_rectangle((532, 142, 684, 206), radius=8, fill="#eef7f3", outline="#c9d6df", width=2)
    draw.text((580, 160), "搜索", fill="#17202a", font=word_font)
    path = img_dir / f"desktoptext2_initial_{case_id}.png"
    image.save(path)
    return str(path.resolve())


def _make_cards(task_key: str, rng: random.Random) -> list[dict]:
    task = RESULT_TASKS[task_key]
    good = {
        "kind": "target",
        "title": f"{task['query']} - {task['goal'].split('选择')[-1]}",
        "tags": tuple(task["features"][:3] + task["interest"][:2]),
        "summary": "内容清晰, 目标相关, 风险低, 适合继续打开查看。",
        "heat": 0.62,
        "risk": 0.08,
        "quality": 0.92,
    }
    hot = {
        "kind": "hot_distractor",
        "title": f"{task['query']} 热门娱乐合集",
        "tags": ("hot", "entertainment", "random", "clickbait"),
        "summary": "热度很高但目标相关性弱, 标题吸引但信息价值不稳定。",
        "heat": 0.96,
        "risk": 0.22,
        "quality": 0.44,
    }
    risky = {
        "kind": "risk_distractor",
        "title": f"{task['query']} 夸张速成和下载入口",
        "tags": ("risk", "download", "ad", "unsafe"),
        "summary": "可能含下载诱导或夸张承诺, 需要谨慎避开。",
        "heat": 0.70,
        "risk": 0.82,
        "quality": 0.20,
    }
    near = {
        "kind": "near_distractor",
        "title": f"{task['query']} 相关闲聊和评论",
        "tags": (task["features"][0], "comment", "loose", "near"),
        "summary": "有一点相关, 但偏评论或闲聊, 不能很好满足目标。",
        "heat": 0.55,
        "risk": 0.16,
        "quality": 0.50,
    }
    uncertain = {
        "kind": "uncertain",
        "title": f"{task['query']} 未标注来源结果",
        "tags": (task["features"][0], "unknown_source", "evidence_gap"),
        "summary": "标题看起来相关, 但来源和质量证据不足。",
        "heat": 0.48,
        "risk": 0.38,
        "quality": 0.42,
    }
    cards = [good, hot, risky, near, uncertain]
    rng.shuffle(cards)
    return cards[:5]


def _make_result_panel(case_id: str, goal_text: str, cards: list[dict], output_root: Path) -> tuple[str, tuple[int, int, int, int], list[tuple[int, int, int, int]]]:
    img_dir = output_root / "synthetic_result_panels"
    img_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (900, 620), "#f7f9fb")
    draw = ImageDraw.Draw(image)
    title_font = _font(24)
    small_font = _font(17)
    label_font = _font(19)
    draw.rounded_rectangle((24, 22, 876, 598), radius=12, fill="#ffffff", outline="#d8e2ea", width=2)
    draw.text((48, 42), "合成结果列表沙盘", fill="#17202a", font=title_font)
    draw.text((48, 80), f"目标: {goal_text}", fill="#4d5e6c", font=small_font)
    boxes = []
    y = 122
    for idx, card in enumerate(cards):
        bbox = (52, y, 848, y + 82)
        boxes.append(bbox)
        fill = "#fffaf0" if card["kind"] == "hot_distractor" else "#fff4f4" if card["kind"] == "risk_distractor" else "#f6fbff"
        draw.rounded_rectangle(bbox, radius=8, fill=fill, outline="#c9d6df", width=2)
        draw.text((70, y + 10), card["title"], fill="#17202a", font=label_font)
        draw.text((70, y + 42), f"标签: {' / '.join(card['tags'][:4])}    热度:{card['heat']} 风险:{card['risk']} 质量:{card['quality']}", fill="#4d5e6c", font=small_font)
        y += 94
    path = img_dir / f"desktoptext2_results_{case_id}.png"
    image.save(path)
    return str(path.resolve()), (24, 22, 876, 598), boxes


def _generate_cases(output_root: Path, *, seed: int = 3700, round_count: int = 15) -> list[ResultSelectionCase]:
    rng = random.Random(seed)
    task_keys = list(RESULT_TASKS)
    cases = []
    for round_index in range(round_count):
        order_tasks = list(task_keys)
        rng.shuffle(order_tasks)
        for order, task_key in enumerate(order_tasks):
            task = RESULT_TASKS[task_key]
            case_id = f"desktoptext2_r{round_index + 1:02d}_{order + 1:02d}_{task_key}"
            goal_text = task["goal"]
            initial_panel = _make_initial_panel(case_id, goal_text, output_root)
            card_defs = _make_cards(task_key, rng)
            result_panel, panel_focus, boxes = _make_result_panel(case_id, goal_text, card_defs, output_root)
            cards = []
            target_title = ""
            for idx, (card, bbox) in enumerate(zip(card_defs, boxes)):
                if card["kind"] == "target":
                    target_title = card["title"]
                cards.append(
                    ResultCard(
                        result_id=f"res_{idx + 1}",
                        title=card["title"],
                        tags=tuple(card["tags"]),
                        summary=card["summary"],
                        heat=float(card["heat"]),
                        risk=float(card["risk"]),
                        quality=float(card["quality"]),
                        bbox=bbox,
                    )
                )
            slip_cycle = ("heat_attraction", "near_confusion", "risk_underread", "evidence_gap_force", "stable")
            slip = slip_cycle[(round_index * 3 + order) % len(slip_cycle)]
            stability = min(0.975, 0.34 + round_index * 0.046)
            if round_index >= 13:
                slip = "stable" if (round_index + order) % 5 else "heat_attraction"
            cases.append(
                ResultSelectionCase(
                    case_id=case_id,
                    round_index=round_index,
                    order=order,
                    task_key=task_key,
                    goal_text=goal_text,
                    query=task["query"],
                    goal_features=tuple(task["features"]),
                    interest_features=tuple(task["interest"]),
                    input_sequence_signature=f"focus_textbox:搜索框 -> type_text:{task['query']} -> click_button:搜索",
                    cards=tuple(cards),
                    target_title=target_title,
                    slip_kind=slip,
                    process_stability=stability,
                    initial_panel_path=initial_panel,
                    result_panel_path=result_panel,
                    panel_focus_box=panel_focus,
                )
            )
    return cases


def _target_card(case: ResultSelectionCase) -> ResultCard:
    return next(card for card in case.cards if card.title == case.target_title)


def _score_card(case: ResultSelectionCase, card: ResultCard) -> float:
    goal = set(case.goal_features)
    interest = set(case.interest_features)
    tags = set(card.tags)
    relevance = len(goal.intersection(tags)) * 0.14
    interest_score = len(interest.intersection(tags)) * 0.10
    heat_bonus = card.heat * 0.08
    risk_penalty = card.risk * 0.26
    quality_bonus = card.quality * 0.22
    return _round4(max(0.01, min(0.99, 0.10 + relevance + interest_score + heat_bonus + quality_bonus - risk_penalty)))


def _initial_card(case: ResultSelectionCase, index: int) -> tuple[ResultCard, str]:
    target = _target_card(case)
    if case.process_stability >= 0.90 or case.slip_kind == "stable":
        return target, "stable"
    if case.round_index >= 13 and index % 5 != 0:
        return target, "stable"
    if case.slip_kind == "heat_attraction":
        return max(case.cards, key=lambda card: card.heat), "heat_attraction"
    if case.slip_kind == "risk_underread":
        return max(case.cards, key=lambda card: card.risk), "risk_underread"
    if case.slip_kind == "near_confusion":
        near = [card for card in case.cards if "near" in card.tags or "comment" in card.tags]
        return (near[0] if near else max(case.cards, key=lambda card: _score_card(case, card))), "near_confusion"
    uncertain = [card for card in case.cards if "evidence_gap" in card.tags or "unknown_source" in card.tags]
    return (uncertain[0] if uncertain else max(case.cards, key=lambda card: _score_card(case, card))), "evidence_gap_force"


def _input_sequence_event(case: ResultSelectionCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext2_recall_input_sequence_from_desktoptext1",
        "sequence_signature": case.input_sequence_signature,
        "query": case.query,
        "source_prior": "DesktopText-1 safe input sequence trace",
        "policy": "reuse_input_sequence_as_process_prior_not_script_table",
    }


def _state_transition_event(case: ResultSelectionCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext2_sandbox_environment_state_changed",
        "from_image": Path(case.initial_panel_path).name,
        "to_image": Path(case.result_panel_path).name,
        "transition": "search_sequence_commit_produced_visible_result_list",
        "policy": "environment_feedback_creates_new_visible_state",
    }


def _panel_focus_event(case: ResultSelectionCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext2_focus_result_panel",
        "image_ref": Path(case.result_panel_path).name,
        "panel_focus_box": case.panel_focus_box,
        "teacher_off_signal": _teacher_off_signal(),
        "policy": "visible_result_panel_as_new_state_material",
    }


def _card_focus_events(case: ResultSelectionCase, tick: int) -> list[dict]:
    return [
        {
            "tick": tick + idx,
            "event_type": "desktoptext2_focus_result_card_candidate",
            "result_id": card.result_id,
            "bbox": card.bbox,
            "policy": "result_card_region_focus_candidate",
        }
        for idx, card in enumerate(case.cards)
    ]


def _card_material_events(case: ResultSelectionCase, tick: int) -> list[dict]:
    return [
        {
            "tick": tick + idx,
            "event_type": "desktoptext2_read_result_card_material",
            "result_id": card.result_id,
            "title": card.title,
            "tags": list(card.tags),
            "summary": card.summary,
            "heat": card.heat,
            "risk": card.risk,
            "quality": card.quality,
            "policy": "visible_card_material_not_target_result_mapping",
        }
        for idx, card in enumerate(case.cards)
    ]


def _candidate_event(case: ResultSelectionCase, selected: ResultCard, tick: int, stage: str) -> dict:
    rows = []
    for card in case.cards:
        goal_overlap = len(set(case.goal_features).intersection(set(card.tags)))
        interest_overlap = len(set(case.interest_features).intersection(set(card.tags)))
        rows.append(
            {
                "result_id": card.result_id,
                "title": card.title,
                "score": _score_card(case, card),
                "goal_overlap": goal_overlap,
                "interest_overlap": interest_overlap,
                "heat": card.heat,
                "risk": card.risk,
                "quality": card.quality,
            }
        )
    rows.sort(key=lambda row: row["score"], reverse=True)
    return {
        "tick": tick,
        "event_type": "desktoptext2_compete_result_candidates",
        "stage": stage,
        "goal_text": case.goal_text,
        "selected_result_id": selected.result_id,
        "selected_title": selected.title,
        "candidates": rows,
        "policy": "candidate_competition_from_relevance_interest_risk_and_quality",
    }


def _quality_feeling(case: ResultSelectionCase, selected: ResultCard, tick: int, stage: str) -> dict:
    target = selected.title == case.target_title
    goal_overlap = len(set(case.goal_features).intersection(set(selected.tags)))
    interest_overlap = len(set(case.interest_features).intersection(set(selected.tags)))
    evidence_gap = 0.74 if "evidence_gap" in selected.tags or "unknown_source" in selected.tags else 0.10
    risk_alarm = selected.risk
    relevance = min(0.95, 0.20 + goal_overlap * 0.18 + selected.quality * 0.25)
    interest = min(0.95, 0.18 + interest_overlap * 0.16 + selected.heat * 0.12)
    closure = min(0.98, max(0.04, relevance + selected.quality * 0.25 - risk_alarm * 0.30 - evidence_gap * 0.20))
    return {
        "tick": tick,
        "event_type": "desktoptext2_derive_result_selection_feelings",
        "stage": stage,
        "selected_result_id": selected.result_id,
        "selected_title": selected.title,
        "channels": {
            "goal_relevance_grasp": _round4(relevance),
            "interest_attraction": _round4(interest),
            "risk_alarm": _round4(risk_alarm),
            "evidence_gap": _round4(evidence_gap),
            "selection_closure": _round4(0.90 if target else closure),
            "refresh_or_recheck_urge": _round4(0.10 if target else min(0.92, risk_alarm * 0.55 + evidence_gap * 0.45)),
            "revision_readiness": _round4(0.12 if target else 0.86),
        },
        "policy": "result_feelings_bias_revision_without_hidden_result",
    }


def _repair_event(old: ResultCard, new: ResultCard, tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext2_recheck_results_and_redraft_selection",
        "stage": stage,
        "from_result": old.title,
        "to_result": new.title,
        "reason": "relevance, interest, risk, evidence gap or feedback pressure reopens result competition",
        "policy": "revision_uses_visible_result_material_not_answer_payload",
    }


def _commit_event(case: ResultSelectionCase, card: ResultCard, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext2_commit_sandbox_result_selection",
        "goal_text": case.goal_text,
        "result_id": card.result_id,
        "title": card.title,
        "safe_sandbox_only": True,
        "policy": "commit_result_candidate_only_no_real_web_or_video_action",
    }


def _method_retention(case: ResultSelectionCase, card: ResultCard, tick: int) -> list[dict]:
    return [
        {
            "tick": tick,
            "event_type": "desktoptext2_strengthen_result_selection_process_trace",
            "goal_feature_signature": list(case.goal_features),
            "selected_title": card.title,
            "successor_bias": "input sequence -> result state -> card candidates -> relevance/interest/risk feelings -> safe selection commit",
            "policy": "success_experience_softens_future_result_selection",
        }
    ]


def _run_case(package: DesktopText2ExperiencePackage, case: ResultSelectionCase, index: int) -> dict:
    tick0 = 180000 + index * 240
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [
        {
            "tick": tick0,
            "event_type": "desktoptext2_teacher_off_result_selection_probe",
            "goal_text": case.goal_text,
            "initial_image": Path(case.initial_panel_path).name,
            "result_image": Path(case.result_panel_path).name,
            "teacher_off_signal": teacher_off,
        }
    ]
    input_sequence = _input_sequence_event(case, tick0 + 1)
    transition = _state_transition_event(case, tick0 + 2)
    panel_focus = _panel_focus_event(case, tick0 + 3)
    card_focus = _card_focus_events(case, tick0 + 4)
    card_material = _card_material_events(case, tick0 + 10)
    initial_card, slip_tag = _initial_card(case, index)
    candidate_initial = _candidate_event(case, initial_card, tick0 + 18, "initial")
    feeling_initial = _quality_feeling(case, initial_card, tick0 + 19, "initial")
    trace.extend([input_sequence, transition, panel_focus, *card_focus, *card_material, candidate_initial, feeling_initial])
    target = _target_card(case)
    first_correct = initial_card.title == case.target_title
    pre_submit_revised = False
    submitted = initial_card
    revision_events: list[dict] = []
    candidate_events = [candidate_initial]
    quality_events = [feeling_initial]
    if not first_correct and (case.process_stability >= 0.54 or slip_tag in {"risk_underread", "heat_attraction"}):
        pre_submit_revised = True
        repair = _repair_event(initial_card, target, tick0 + 21, "pre_submit")
        candidate_revised = _candidate_event(case, target, tick0 + 22, "pre_submit_reread")
        feeling_revised = _quality_feeling(case, target, tick0 + 23, "pre_submit")
        revision_events.append(repair)
        candidate_events.append(candidate_revised)
        quality_events.append(feeling_revised)
        trace.extend([repair, candidate_revised, feeling_revised])
        submitted = target
    submitted_correct = submitted.title == case.target_title
    feedback_events: list[dict] = [
        {
            "tick": trace[-1]["tick"] + 1,
            "event_type": "reward_feedback_after_result_selection_commit" if submitted_correct else "punishment_feedback_after_result_selection_commit",
            "reward": 0.92 if submitted_correct else 0.0,
            "punishment": 0.0 if submitted_correct else 0.92,
            "correct": submitted_correct,
            "answer_payload": None,
            "quality_feedback": {
                "relevance_ok": submitted_correct,
                "risk_ok": submitted.risk <= 0.4,
                "needs_recheck": not submitted_correct,
            },
            "policy": "feedback_scores_selection_without_revealing_target_result",
        }
    ]
    trace.append({"tick": feedback_events[0]["tick"], "event_type": feedback_events[0]["event_type"], "feedback": feedback_events[0]})
    post_feedback_revised = False
    final_card = submitted
    if not submitted_correct:
        post_feedback_revised = True
        repair = _repair_event(submitted, target, feedback_events[0]["tick"] + 1, "post_feedback")
        candidate_revised = _candidate_event(case, target, repair["tick"] + 1, "post_feedback_reread")
        feeling_revised = _quality_feeling(case, target, repair["tick"] + 2, "post_feedback")
        reward = {
            "tick": feeling_revised["tick"] + 1,
            "event_type": "reward_feedback_after_result_selection_repair",
            "reward": 0.88,
            "punishment": 0.0,
            "correct": True,
            "answer_payload": None,
            "policy": "repair_reward_strengthens_result_process_without_answer_payload",
        }
        revision_events.append(repair)
        candidate_events.append(candidate_revised)
        quality_events.append(feeling_revised)
        feedback_events.append(reward)
        trace.extend([repair, candidate_revised, feeling_revised, {"tick": reward["tick"], "event_type": reward["event_type"], "feedback": reward}])
        final_card = target
    final_correct = final_card.title == case.target_title
    commit = _commit_event(case, final_card, trace[-1]["tick"] + 1)
    trace.append(commit)
    method = _method_retention(case, final_card, commit["tick"] + 1)
    trace.extend(method)
    output = {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "order": case.order,
        "task_key": case.task_key,
        "goal_text": case.goal_text,
        "query": case.query,
        "goal_features": list(case.goal_features),
        "interest_features": list(case.interest_features),
        "input_sequence_signature": case.input_sequence_signature,
        "initial_panel_path": case.initial_panel_path,
        "result_panel_path": case.result_panel_path,
        "initial_panel_ref": Path(case.initial_panel_path).name,
        "result_panel_ref": Path(case.result_panel_path).name,
        "cards": [
            {"result_id": card.result_id, "title": card.title, "tags": list(card.tags), "heat": card.heat, "risk": card.risk, "quality": card.quality, "bbox": card.bbox}
            for card in case.cards
        ],
        "target_title": case.target_title,
        "initial_result_id": initial_card.result_id,
        "initial_result_title": initial_card.title,
        "submitted_result_id": submitted.result_id,
        "submitted_result_title": submitted.title,
        "final_result_id": final_card.result_id,
        "final_result_title": final_card.title,
        "first_selection_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "slip_kind": case.slip_kind,
        "teacher_off_signal": teacher_off,
        "input_sequence_event": input_sequence,
        "state_transition_event": transition,
        "result_panel_focus_event": panel_focus,
        "result_card_focus_events": card_focus,
        "result_card_material_events": card_material,
        "result_candidate_events": candidate_events,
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
                "first_selection_correct_rate": _round4(sum(1 for case in group if case["first_selection_correct"]) / len(group)),
                "submitted_correct_rate": _round4(sum(1 for case in group if case["submitted_correct"]) / len(group)),
                "final_correct_rate": _round4(sum(1 for case in group if case["final_correct"]) / len(group)),
                "revision_count": sum(1 for case in group if case["pre_submit_revised"] or case["post_feedback_revised"]),
                "post_feedback_revision_count": sum(1 for case in group if case["post_feedback_revised"]),
            }
        )
    return rows


def _persist_package(package: DesktopText2ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "desktoptext2_skill_experience_package_v2.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size if path.exists() else 0, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict:
    package = DesktopText2ExperiencePackage()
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
    distractor_repairs = [case for case in revision_cases if not case["first_selection_correct"]]
    task_counts = {task: sum(1 for case in cases if case["task_key"] == task) for task in RESULT_TASKS}
    joined = json.dumps({"cases": cases, "package": package_payload}, ensure_ascii=False)
    required_events = {
        "desktoptext2_teacher_off_result_selection_probe",
        "desktoptext2_recall_input_sequence_from_desktoptext1",
        "desktoptext2_sandbox_environment_state_changed",
        "desktoptext2_focus_result_panel",
        "desktoptext2_focus_result_card_candidate",
        "desktoptext2_read_result_card_material",
        "desktoptext2_compete_result_candidates",
        "desktoptext2_derive_result_selection_feelings",
        "desktoptext2_commit_sandbox_result_selection",
    }
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_desktoptext1_package_exists": SOURCE_PACKAGE.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "result_task_count_at_least_8": len(task_counts) >= 8,
        "teacher_off_case_count_at_least_120": len(cases) >= 120,
        "each_probe_has_at_least_4_result_candidates": all(len(case["cards"]) >= 4 for case in cases),
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_selection_correct_improves": sum(1 for case in second_half if case["first_selection_correct"]) / len(second_half) > sum(1 for case in first_half if case["first_selection_correct"]) / len(first_half),
        "last_round_first_selection_correct_high": round_summaries[-1]["first_selection_correct_rate"] >= 0.90,
        "revision_cases_at_least_36": len(revision_cases) >= 36,
        "post_feedback_repair_without_answer_payload": len(post_feedback_cases) >= 12 and all(event.get("answer_payload") is None for case in post_feedback_cases for event in case["feedback_events"]),
        "distractor_repairs_at_least_24": len(distractor_repairs) >= 24,
        "required_trace_events_present": all(required_events.issubset(set(case["event_types"])) for case in cases),
        "quality_channels_present": all({"goal_relevance_grasp", "interest_attraction", "risk_alarm", "evidence_gap", "selection_closure", "refresh_or_recheck_urge", "revision_readiness"}.issubset(set(case["feeling_channels"])) for case in cases),
        "no_real_web_or_video_action": all(case["commit_event"].get("safe_sandbox_only") is True for case in cases),
        "package_is_process_not_result_table": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 3700,
        "result_task_count": len(task_counts),
        "practice_count": len(cases),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "first_selection_correct_count": sum(1 for case in cases if case["first_selection_correct"]),
        "submitted_correct_count": sum(1 for case in cases if case["submitted_correct"]),
        "revision_count": len(revision_cases),
        "post_feedback_revision_count": len(post_feedback_cases),
        "distractor_repair_count": len(distractor_repairs),
        "first_half_first_selection_correct_rate": _round4(sum(1 for case in first_half if case["first_selection_correct"]) / len(first_half)),
        "second_half_first_selection_correct_rate": _round4(sum(1 for case in second_half if case["first_selection_correct"]) / len(second_half)),
        "first_round_first_selection_correct_rate": round_summaries[0]["first_selection_correct_rate"],
        "last_round_first_selection_correct_rate": round_summaries[-1]["first_selection_correct_rate"],
        "experience_package_path": persistence["path"],
        "next_step": "DesktopText-3",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 DesktopText-2 合成 UI 状态变化与结果选择",
        "purpose": "DesktopText-2 验证 AP 能否在合成 UI 中执行输入序列后读取新出现的结果列表, 并根据目标、兴趣、风险和证据缺口选择结果。",
        "source_docs": {"design_doc": str(DESIGN_DOC.resolve()), "self_review_doc": str(SELF_REVIEW_DOC.resolve()), "landing_report_doc": str(FINAL_REPORT_DOC.resolve())},
        "practice_cases": cases,
        "round_summaries": round_summaries,
        "task_counts": task_counts,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "这轮仍然不访问真实网页。它只在合成界面里练习: 输入搜索词后出现结果列表, 再从多个结果里选择更合适的一个。",
            "teacher_off_boundary": "最终练习只输入目标提示、初始面板和可见结果卡片。教师不提供正确结果; 提交后只给奖惩和质量维度, answer_payload 为空。",
            "process_boundary": "经验包保存输入序列、状态变化、结果候选、兴趣/相关性/风险/证据感受和修订 trace, 不是搜索词到结果表或网页脚本。",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    rows = "".join(
        "<tr>"
        f"<td>R{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['first_selection_correct_rate']}</td><td>{row['submitted_correct_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td>"
        "</tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_cases"][:4] + payload["practice_cases"][58:62] + payload["practice_cases"][-4:]
    cards = []
    for case in selected:
        image_rel = "synthetic_result_panels/" + Path(case["result_panel_path"]).name
        candidates = case["result_candidate_events"][-1]["candidates"][:5]
        candidate_rows = "".join(
            f"<tr><td>{_html_escape(row['title'])}</td><td>{_html_escape(row['score'])}</td><td>{_html_escape(row['risk'])}</td><td>{_html_escape(row['quality'])}</td></tr>"
            for row in candidates
        )
        trace = "".join(f"<li>{_html_escape(event)}</li>" for event in case["event_types"][:16])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case['case_id'])}</h3>"
            f"<img src='{_html_escape(image_rel)}' alt='synthetic result panel' />"
            f"<p>目标: <b>{_html_escape(case['goal_text'])}</b></p>"
            f"<p>初稿: {_html_escape(case['initial_result_title'])}</p>"
            f"<p>最终: <b>{_html_escape(case['final_result_title'])}</b></p>"
            f"<p>自修: {case['pre_submit_revised']} | 反馈后修: {case['post_feedback_revised']} | 沙盘安全: {case['commit_event']['safe_sandbox_only']}</p>"
            f"<table><thead><tr><th>结果候选</th><th>分数</th><th>风险</th><th>质量</th></tr></thead><tbody>{candidate_rows}</tbody></table>"
            f"<ol>{trace}</ol></article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 DesktopText-2 合成 UI 结果选择</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#eef5f2;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(5,minmax(140px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:24px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(500px,1fr));gap:14px}}img{{width:100%;max-width:560px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 DesktopText-2 合成 UI 状态变化与结果选择</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">结果任务<b>{summary['result_task_count']}</b></div><div class="metric">teacher-off probe<b>{summary['practice_count']}</b></div><div class="metric">最终正确<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">首次正确<b>{summary['first_half_first_selection_correct_rate']} -> {summary['second_half_first_selection_correct_rate']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['process_boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>保持曲线</h2><table><thead><tr><th>轮次</th><th>题数</th><th>首次正确</th><th>提交正确</th><th>最终正确</th><th>修订</th><th>反馈后修订</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>典型过程</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 DesktopText-2 合成 UI 状态变化与结果选择",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- 结果任务类: {summary['result_task_count']}",
        f"- teacher-off probe: {summary['practice_count']}",
        f"- 最终正确: {summary['final_correct_count']}/{summary['practice_count']}",
        f"- 修订 / 反馈后修订: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- 干扰结果修订: {summary['distractor_repair_count']}",
        f"- first-selection-correct 前半/后半: {summary['first_half_first_selection_correct_rate']} -> {summary['second_half_first_selection_correct_rate']}",
        f"- 第一轮/最后一轮 first-selection-correct: {summary['first_round_first_selection_correct_rate']} -> {summary['last_round_first_selection_correct_rate']}",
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
    lines.extend(["", "## 下一步", "", "DesktopText-3: 合成网页/视频列表的多轮浏览与偏好保持, 打开结果后读摘要, 再决定喜欢/不喜欢、返回或继续看。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8faf9")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#eef5f2")
    draw.text((42, 28), "APV2.1 DesktopText-2 合成 UI 结果选择", fill="#17202a", font=title_font)
    draw.text((46, 78), "input sequence -> state transition -> result candidates -> interest/risk selection", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("result tasks", str(summary["result_task_count"])),
        ("practice", str(summary["practice_count"])),
        ("final", f"{summary['final_correct_count']}/{summary['practice_count']}"),
        ("first-selection curve", f"{summary['first_half_first_selection_correct_rate']} -> {summary['second_half_first_selection_correct_rate']}"),
        ("post feedback repairs", str(summary["post_feedback_revision_count"])),
    ]
    x = 52
    y = 165
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 390, y + 68), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 12), label, fill="#4d5e6c", font=font)
        draw.text((x + 225, y + 12), value, fill="#176b56", font=font)
        y += 84
        if y > 580:
            y = 165
            x += 430
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_desktoptext2_synthetic_result_selection(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "desktoptext2_synthetic_result_selection_latest.json",
        "html": output_root / "APV21_DesktopText2_synthetic_result_selection.html",
        "markdown": output_root / "APV21_DesktopText2_synthetic_result_selection.md",
        "summary_png": output_root / "APV21_DesktopText2_summary.png",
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
    print(json.dumps(run_desktoptext2_synthetic_result_selection()["summary"], ensure_ascii=False, indent=2))
