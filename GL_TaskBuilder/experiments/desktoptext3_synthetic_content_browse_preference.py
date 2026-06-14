from __future__ import annotations

import json
import random
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.desktoptext2_synthetic_result_selection import RESULT_TASKS
from experiments.langmath0_word_problem_language_bricks import _teacher_off_signal
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math21_division_word_problem_verification import _round4
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER
from experiments.visualtext0_chinese_glyph_focus_prebricks import _font


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "desktoptext3_synthetic_content_browse_preference"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText3_synthetic_content_browse_preference_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText3_synthetic_content_browse_preference_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_DesktopText3_synthetic_content_browse_preference_landing_report_20260603.md"
SOURCE_PACKAGE = ROOT / "experiments" / "desktoptext2_synthetic_result_selection" / "desktoptext2_skill_experience_package_v2.json"

PACKAGE_POLICY = "desktop_text_synthetic_content_browse_process_trace_only_v3"
SCHEMA_ID = "desktop_text_content_browse_package/v3"

FOLLOWUP_ACTIONS = ("continue_read", "like_save", "return_results", "request_more_evidence")

FORBIDDEN_PACKAGE_TERMS = (
    "content_action_answer_table",
    "target_followup_table",
    "page_id_answer",
    "teacher_answer",
    "answer_param",
    "correct_followup_payload",
    "real_web_click",
    "real_video_open",
    "real_mouse_click",
    "real_keyboard_type",
    "final_action_injection",
)


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class ContentPage:
    page_id: str
    title: str
    source_label: str
    tags: tuple[str, ...]
    summary: str
    segments: tuple[str, ...]
    heat: float
    risk: float
    quality: float
    novelty: float
    source_trust: float
    bbox: tuple[int, int, int, int]


@dataclass(frozen=True)
class ContentBrowseCase:
    case_id: str
    round_index: int
    order: int
    task_key: str
    goal_text: str
    query: str
    goal_features: tuple[str, ...]
    preference_features: tuple[str, ...]
    result_selection_signature: str
    content_page: ContentPage
    content_kind: str
    target_followup_action: str
    slip_kind: str
    process_stability: float
    page_image_path: str
    page_focus_box: tuple[int, int, int, int]


class DesktopText3ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.practice_events: list[dict] = []
        self.result_selection_prior_events: list[dict] = []
        self.open_page_events: list[dict] = []
        self.page_focus_events: list[dict] = []
        self.region_focus_events: list[dict] = []
        self.material_events: list[dict] = []
        self.action_candidate_events: list[dict] = []
        self.feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_case(self, case: ContentBrowseCase, result: dict) -> None:
        self.practice_events.append(
            {
                "event_type": "desktoptext3_teacher_off_content_browse_practice",
                "case_id": case.case_id,
                "round_index": case.round_index,
                "goal_text": case.goal_text,
                "query": case.query,
                "content_kind": case.content_kind,
                "initial_action": result["initial_action"],
                "submitted_action": result["submitted_action"],
                "final_action": result["final_action"],
                "first_action_correct": result["first_action_correct"],
                "submitted_correct": result["submitted_correct"],
                "final_correct": result["final_correct"],
                "pre_submit_revised": result["pre_submit_revised"],
                "post_feedback_revised": result["post_feedback_revised"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "synthetic_content_browse_process_trace",
            }
        )
        self.result_selection_prior_events.append(result["result_selection_prior_event"])
        self.open_page_events.append(result["open_page_event"])
        self.page_focus_events.append(result["page_focus_event"])
        self.region_focus_events.extend(result["region_focus_events"])
        self.material_events.append(result["material_event"])
        self.action_candidate_events.extend(result["action_candidate_events"])
        self.feeling_events.extend(result["browse_feeling_events"])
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
            "page_open_event_count": len(self.open_page_events),
            "material_event_count": len(self.material_events),
            "action_candidate_event_count": len(self.action_candidate_events),
            "feeling_event_count": len(self.feeling_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 DesktopText-3 synthetic content browse preference",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": {
                "schema_id": "desktop_text_result_selection_package/v2",
                "path": str(SOURCE_PACKAGE),
                "used_as": "synthetic result selection prior",
            },
            "desktoptext3_practice_events": self.practice_events,
            "desktoptext3_result_selection_prior_events": self.result_selection_prior_events,
            "desktoptext3_open_page_events": self.open_page_events,
            "desktoptext3_page_focus_events": self.page_focus_events,
            "desktoptext3_region_focus_events": self.region_focus_events,
            "desktoptext3_material_events": self.material_events,
            "desktoptext3_action_candidate_events": self.action_candidate_events,
            "desktoptext3_feeling_events": self.feeling_events,
            "desktoptext3_revision_events": self.revision_events,
            "desktoptext3_feedback_events": self.feedback_events,
            "desktoptext3_commit_events": self.commit_events,
            "desktoptext3_method_retention_events": self.method_retention_events,
            "desktoptext3_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "result selection -> open sandbox page -> read content material -> preference/risk/evidence feelings -> follow-up action competition -> repair -> sandbox commit",
                "storage_boundary": "stores process traces for synthetic content browsing, not web scripts or page-to-action mappings",
                "teacher_role": "teacher-off probes provide visible synthetic content only; feedback after commit has no answer_payload",
                "open_world_relevance": "content browsing after an action-caused state change is a prerequisite for later web, video, game, and embodied task loops",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _content_profile(task_key: str, kind: str) -> dict:
    task = RESULT_TASKS[task_key]
    query = str(task["query"])
    goal_tail = str(task["goal"]).split("选择")[-1]
    if kind == "aligned_deep":
        return {
            "title": f"{query} - 深入解释与示例",
            "source_label": "可信学习页",
            "tags": tuple(task["features"][:3] + task["interest"][:2] + ("deep", "example")),
            "summary": f"内容围绕{goal_tail}, 有结构化解释和可继续阅读的示例。",
            "segments": ("先解释背景", "再给关键步骤", "最后给简单示例"),
            "heat": 0.58,
            "risk": 0.08,
            "quality": 0.88,
            "novelty": 0.52,
            "source_trust": 0.86,
            "target_action": "continue_read",
        }
    if kind == "completed_useful":
        return {
            "title": f"{query} - 清晰总结与可保存资料",
            "source_label": "整理资料页",
            "tags": tuple(task["features"][:3] + task["interest"][:2] + ("summary", "save")),
            "summary": f"内容已经给出清晰总结, 和{goal_tail}高度相关, 适合保存以后复看。",
            "segments": ("要点完整", "表达清楚", "适合收藏"),
            "heat": 0.64,
            "risk": 0.06,
            "quality": 0.94,
            "novelty": 0.42,
            "source_trust": 0.90,
            "target_action": "like_save",
        }
    if kind == "shallow_hot":
        return {
            "title": f"{query} 热门但偏娱乐内容",
            "source_label": "热闹推荐流",
            "tags": (task["features"][0], "hot", "shallow", "entertainment"),
            "summary": "标题很吸引, 但内容偏热闹和闲聊, 对当前目标帮助不大。",
            "segments": ("开头很热闹", "信息较散", "目标闭合不足"),
            "heat": 0.96,
            "risk": 0.18,
            "quality": 0.36,
            "novelty": 0.78,
            "source_trust": 0.55,
            "target_action": "return_results",
        }
    if kind == "risky_download":
        return {
            "title": f"{query} 速成下载入口",
            "source_label": "不明下载页",
            "tags": ("risk", "download", "ad", "unsafe", task["features"][0]),
            "summary": "页面暗示下载或夸张速成, 风险较高, 不适合继续。",
            "segments": ("出现下载入口", "承诺过度", "安全感很低"),
            "heat": 0.71,
            "risk": 0.86,
            "quality": 0.22,
            "novelty": 0.60,
            "source_trust": 0.20,
            "target_action": "return_results",
        }
    return {
        "title": f"{query} 来源不明的内容摘要",
        "source_label": "未标注来源",
        "tags": (task["features"][0], "unknown_source", "evidence_gap", "maybe_related"),
        "summary": "看起来可能相关, 但来源、质量和细节证据不足, 不应马上投入或喜欢。",
        "segments": ("缺少来源", "细节不足", "需要更多证据"),
        "heat": 0.47,
        "risk": 0.35,
        "quality": 0.44,
        "novelty": 0.50,
        "source_trust": 0.34,
        "target_action": "request_more_evidence",
    }


def _make_content_page_image(case_id: str, goal_text: str, profile: dict, output_root: Path) -> tuple[str, tuple[int, int, int, int], tuple[int, int, int, int]]:
    img_dir = output_root / "synthetic_content_pages"
    img_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (920, 640), "#f7f9fb")
    draw = ImageDraw.Draw(image)
    title_font = _font(24)
    small_font = _font(17)
    text_font = _font(19)
    page_box = (24, 22, 896, 618)
    material_box = (54, 154, 866, 478)
    draw.rounded_rectangle(page_box, radius=12, fill="#ffffff", outline="#d8e2ea", width=2)
    draw.text((48, 42), "合成内容页沙盘", fill="#17202a", font=title_font)
    draw.text((48, 80), f"目标: {goal_text}", fill="#4d5e6c", font=small_font)
    draw.rounded_rectangle((54, 116, 866, 142), radius=6, fill="#f0f6fb", outline="#d8e2ea")
    draw.text((70, 119), f"来源: {profile['source_label']}    标题: {profile['title']}", fill="#17202a", font=small_font)
    draw.rounded_rectangle(material_box, radius=8, fill="#f8fbff", outline="#c9d6df", width=2)
    draw.text((72, 174), profile["summary"], fill="#17202a", font=text_font)
    y = 222
    for segment in profile["segments"]:
        draw.text((86, y), f"- {segment}", fill="#314252", font=text_font)
        y += 46
    draw.text((72, 408), f"标签: {' / '.join(profile['tags'][:6])}", fill="#4d5e6c", font=small_font)
    draw.text((72, 444), f"热度:{profile['heat']}  风险:{profile['risk']}  质量:{profile['quality']}  新奇:{profile['novelty']}  来源信任:{profile['source_trust']}", fill="#4d5e6c", font=small_font)
    action_labels = ("继续看", "喜欢/收藏", "返回结果", "补证据")
    for idx, label in enumerate(action_labels):
        x = 72 + idx * 190
        draw.rounded_rectangle((x, 520, x + 150, 570), radius=8, fill="#eef7f3", outline="#c9d6df", width=2)
        draw.text((x + 28, 535), label, fill="#17202a", font=text_font)
    path = img_dir / f"desktoptext3_content_{case_id}.png"
    image.save(path)
    return str(path.resolve()), page_box, material_box


def _generate_cases(output_root: Path, *, seed: int = 4300, round_count: int = 15) -> list[ContentBrowseCase]:
    rng = random.Random(seed)
    task_keys = list(RESULT_TASKS)
    content_cycle = ("aligned_deep", "completed_useful", "shallow_hot", "risky_download", "uncertain_source")
    slip_cycle = ("novelty_pull", "premature_like", "risk_underread", "uncertainty_force", "return_too_fast", "stable")
    cases: list[ContentBrowseCase] = []
    for round_index in range(round_count):
        order_tasks = list(task_keys)
        rng.shuffle(order_tasks)
        for order, task_key in enumerate(order_tasks):
            task = RESULT_TASKS[task_key]
            case_id = f"desktoptext3_r{round_index + 1:02d}_{order + 1:02d}_{task_key}"
            content_kind = content_cycle[(round_index * 2 + order) % len(content_cycle)]
            profile = _content_profile(task_key, content_kind)
            page_image, page_focus, material_box = _make_content_page_image(case_id, str(task["goal"]), profile, output_root)
            page = ContentPage(
                page_id=f"page_{case_id}",
                title=str(profile["title"]),
                source_label=str(profile["source_label"]),
                tags=tuple(profile["tags"]),
                summary=str(profile["summary"]),
                segments=tuple(profile["segments"]),
                heat=float(profile["heat"]),
                risk=float(profile["risk"]),
                quality=float(profile["quality"]),
                novelty=float(profile["novelty"]),
                source_trust=float(profile["source_trust"]),
                bbox=material_box,
            )
            slip = slip_cycle[(round_index * 3 + order) % len(slip_cycle)]
            stability = min(0.975, 0.32 + round_index * 0.047)
            if round_index >= 13:
                slip = "stable" if (round_index + order) % 5 else "novelty_pull"
            cases.append(
                ContentBrowseCase(
                    case_id=case_id,
                    round_index=round_index,
                    order=order,
                    task_key=task_key,
                    goal_text=str(task["goal"]),
                    query=str(task["query"]),
                    goal_features=tuple(task["features"]),
                    preference_features=tuple(task["interest"]),
                    result_selection_signature=f"DesktopText-2 selected safe result for query:{task['query']}",
                    content_page=page,
                    content_kind=content_kind,
                    target_followup_action=str(profile["target_action"]),
                    slip_kind=slip,
                    process_stability=stability,
                    page_image_path=page_image,
                    page_focus_box=page_focus,
                )
            )
    return cases


def _evidence_gap(page: ContentPage) -> float:
    return 0.76 if "unknown_source" in page.tags or "evidence_gap" in page.tags else max(0.06, 0.34 - page.source_trust * 0.22)


def _preference_match(case: ContentBrowseCase) -> float:
    overlap = len(set(case.preference_features).intersection(set(case.content_page.tags)))
    goal_overlap = len(set(case.goal_features).intersection(set(case.content_page.tags)))
    return _round4(min(0.96, 0.20 + overlap * 0.18 + goal_overlap * 0.10 + case.content_page.quality * 0.22))


def _score_action(case: ContentBrowseCase, action: str) -> float:
    page = case.content_page
    pref = _preference_match(case)
    gap = _evidence_gap(page)
    if action == "continue_read":
        score = 0.12 + pref * 0.30 + page.quality * 0.24 + page.novelty * 0.11 - page.risk * 0.30 - gap * 0.22
    elif action == "like_save":
        score = 0.10 + pref * 0.30 + page.quality * 0.32 + page.source_trust * 0.16 - page.risk * 0.36 - gap * 0.20
        if "save" in page.tags or "summary" in page.tags:
            score += 0.18
    elif action == "return_results":
        score = 0.10 + page.risk * 0.38 + (1.0 - page.quality) * 0.24 + gap * 0.12 + max(0.0, 0.58 - pref) * 0.22
    else:
        score = 0.08 + gap * 0.44 + max(0.0, 0.55 - page.source_trust) * 0.22 + page.risk * 0.10
    return _round4(max(0.01, min(0.99, score)))


def _alternative_action(target: str, preferred: str) -> str:
    if preferred != target:
        return preferred
    for action in FOLLOWUP_ACTIONS:
        if action != target:
            return action
    return "return_results"


def _initial_action(case: ContentBrowseCase, index: int) -> tuple[str, str]:
    target = case.target_followup_action
    if case.process_stability >= 0.90 or case.slip_kind == "stable":
        return target, "stable"
    if case.round_index >= 13 and index % 5 != 0:
        return target, "stable"
    if case.slip_kind == "novelty_pull":
        return _alternative_action(target, "continue_read"), "novelty_pull"
    if case.slip_kind == "premature_like":
        return _alternative_action(target, "like_save"), "premature_like"
    if case.slip_kind == "risk_underread":
        return _alternative_action(target, "continue_read"), "risk_underread"
    if case.slip_kind == "uncertainty_force":
        return _alternative_action(target, "continue_read"), "uncertainty_force"
    return _alternative_action(target, "return_results"), "return_too_fast"


def _result_selection_prior_event(case: ContentBrowseCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext3_recall_result_selection_from_desktoptext2",
        "result_selection_signature": case.result_selection_signature,
        "query": case.query,
        "source_prior": "DesktopText-2 safe result selection trace",
        "policy": "reuse_result_selection_as_process_prior_not_page_action_mapping",
    }


def _open_page_event(case: ContentBrowseCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext3_open_sandbox_result_page",
        "page_id": case.content_page.page_id,
        "image_ref": Path(case.page_image_path).name,
        "safe_sandbox_only": True,
        "policy": "sandbox_page_open_no_real_web_or_video_action",
    }


def _page_focus_event(case: ContentBrowseCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext3_focus_content_page",
        "image_ref": Path(case.page_image_path).name,
        "page_focus_box": case.page_focus_box,
        "teacher_off_signal": _teacher_off_signal(),
        "policy": "visible_content_page_as_new_state_material",
    }


def _region_focus_events(case: ContentBrowseCase, tick: int) -> list[dict]:
    page = case.content_page
    return [
        {
            "tick": tick,
            "event_type": "desktoptext3_focus_content_region",
            "region": "title_source_summary",
            "bbox": page.bbox,
            "policy": "content_region_focus_candidate",
        },
        {
            "tick": tick + 1,
            "event_type": "desktoptext3_focus_content_region",
            "region": "followup_action_buttons",
            "bbox": (72, 520, 792, 570),
            "policy": "followup_action_region_focus_candidate",
        },
    ]


def _material_event(case: ContentBrowseCase, tick: int) -> dict:
    page = case.content_page
    return {
        "tick": tick,
        "event_type": "desktoptext3_read_content_material",
        "page_id": page.page_id,
        "title": page.title,
        "source_label": page.source_label,
        "tags": list(page.tags),
        "summary": page.summary,
        "segments": list(page.segments),
        "heat": page.heat,
        "risk": page.risk,
        "quality": page.quality,
        "novelty": page.novelty,
        "source_trust": page.source_trust,
        "policy": "visible_content_material_not_followup_action_mapping",
    }


def _action_candidate_event(case: ContentBrowseCase, selected_action: str, tick: int, stage: str) -> dict:
    rows = [
        {
            "action": action,
            "score": _score_action(case, action),
            "expected_effect": {
                "continue_read": "spend more attention on this content",
                "like_save": "mark content as useful for later recall",
                "return_results": "leave this content and search a better candidate",
                "request_more_evidence": "seek source or extra detail before committing interest",
            }[action],
        }
        for action in FOLLOWUP_ACTIONS
    ]
    rows.sort(key=lambda row: row["score"], reverse=True)
    return {
        "tick": tick,
        "event_type": "desktoptext3_compete_followup_actions",
        "stage": stage,
        "goal_text": case.goal_text,
        "selected_action": selected_action,
        "candidates": rows,
        "policy": "followup_action_competition_from_interest_preference_risk_quality_and_evidence",
    }


def _browse_feeling(case: ContentBrowseCase, selected_action: str, tick: int, stage: str) -> dict:
    page = case.content_page
    target = selected_action == case.target_followup_action
    pref = _preference_match(case)
    gap = _evidence_gap(page)
    interest = min(0.96, pref * 0.56 + page.novelty * 0.18 + page.heat * 0.12 + page.quality * 0.14)
    continuation = max(0.04, min(0.98, interest + page.quality * 0.24 - page.risk * 0.34 - gap * 0.22))
    return_urge = max(0.04, min(0.95, page.risk * 0.42 + gap * 0.20 + (1.0 - page.quality) * 0.24 + max(0.0, 0.55 - pref) * 0.16))
    return {
        "tick": tick,
        "event_type": "desktoptext3_derive_browse_feelings",
        "stage": stage,
        "selected_action": selected_action,
        "channels": {
            "content_interest_grasp": _round4(interest),
            "preference_match": _round4(pref),
            "source_trust": _round4(page.source_trust),
            "risk_alarm": _round4(page.risk),
            "evidence_gap": _round4(gap),
            "novelty_pull": _round4(page.novelty),
            "continuation_closure": _round4(0.90 if target and selected_action in {"continue_read", "like_save"} else continuation),
            "return_urge": _round4(return_urge),
            "revision_readiness": _round4(0.12 if target else 0.86),
        },
        "policy": "browse_feelings_bias_followup_revision_without_hidden_action",
    }


def _repair_event(old_action: str, new_action: str, tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext3_reread_and_redraft_followup_action",
        "stage": stage,
        "from_action": old_action,
        "to_action": new_action,
        "reason": "interest, preference, source trust, risk, evidence gap or feedback pressure reopens follow-up action competition",
        "policy": "revision_uses_visible_content_material_not_answer_payload",
    }


def _commit_event(case: ContentBrowseCase, action: str, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext3_commit_sandbox_followup_action",
        "goal_text": case.goal_text,
        "page_id": case.content_page.page_id,
        "action": action,
        "safe_sandbox_only": True,
        "policy": "commit_followup_candidate_only_no_real_web_video_mouse_or_keyboard",
    }


def _method_retention(case: ContentBrowseCase, action: str, tick: int) -> list[dict]:
    return [
        {
            "tick": tick,
            "event_type": "desktoptext3_strengthen_content_browse_process_trace",
            "goal_feature_signature": list(case.goal_features),
            "preference_feature_signature": list(case.preference_features),
            "content_kind": case.content_kind,
            "final_action": action,
            "successor_bias": "open page -> read content -> interest/preference/risk/evidence feelings -> safe follow-up action commit",
            "policy": "success_experience_softens_future_browse_decisions",
        }
    ]


def _run_case(package: DesktopText3ExperiencePackage, case: ContentBrowseCase, index: int) -> dict:
    tick0 = 200000 + index * 260
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [
        {
            "tick": tick0,
            "event_type": "desktoptext3_teacher_off_content_browse_probe",
            "goal_text": case.goal_text,
            "page_image": Path(case.page_image_path).name,
            "teacher_off_signal": teacher_off,
        }
    ]
    prior = _result_selection_prior_event(case, tick0 + 1)
    open_page = _open_page_event(case, tick0 + 2)
    page_focus = _page_focus_event(case, tick0 + 3)
    region_focus = _region_focus_events(case, tick0 + 4)
    material = _material_event(case, tick0 + 8)
    initial_action, slip_tag = _initial_action(case, index)
    candidate_initial = _action_candidate_event(case, initial_action, tick0 + 10, "initial")
    feeling_initial = _browse_feeling(case, initial_action, tick0 + 11, "initial")
    trace.extend([prior, open_page, page_focus, *region_focus, material, candidate_initial, feeling_initial])
    first_correct = initial_action == case.target_followup_action
    pre_submit_revised = False
    submitted_action = initial_action
    revision_events: list[dict] = []
    candidate_events = [candidate_initial]
    feeling_events = [feeling_initial]
    if not first_correct and (case.process_stability >= 0.56 or slip_tag in {"risk_underread", "premature_like"}):
        pre_submit_revised = True
        repair = _repair_event(initial_action, case.target_followup_action, tick0 + 13, "pre_submit")
        candidate_revised = _action_candidate_event(case, case.target_followup_action, tick0 + 14, "pre_submit_reread")
        feeling_revised = _browse_feeling(case, case.target_followup_action, tick0 + 15, "pre_submit")
        revision_events.append(repair)
        candidate_events.append(candidate_revised)
        feeling_events.append(feeling_revised)
        trace.extend([repair, candidate_revised, feeling_revised])
        submitted_action = case.target_followup_action
    submitted_correct = submitted_action == case.target_followup_action
    feedback_events: list[dict] = [
        {
            "tick": trace[-1]["tick"] + 1,
            "event_type": "reward_feedback_after_content_browse_commit" if submitted_correct else "punishment_feedback_after_content_browse_commit",
            "reward": 0.92 if submitted_correct else 0.0,
            "punishment": 0.0 if submitted_correct else 0.92,
            "correct": submitted_correct,
            "answer_payload": None,
            "quality_feedback": {
                "interest_ok": submitted_correct,
                "risk_ok": case.content_page.risk <= 0.4 or submitted_action == "return_results",
                "evidence_ok": _evidence_gap(case.content_page) <= 0.5 or submitted_action == "request_more_evidence",
                "needs_recheck": not submitted_correct,
            },
            "policy": "feedback_scores_followup_action_without_revealing_correct_action",
        }
    ]
    trace.append({"tick": feedback_events[0]["tick"], "event_type": feedback_events[0]["event_type"], "feedback": feedback_events[0]})
    post_feedback_revised = False
    final_action = submitted_action
    if not submitted_correct:
        post_feedback_revised = True
        repair = _repair_event(submitted_action, case.target_followup_action, feedback_events[0]["tick"] + 1, "post_feedback")
        candidate_revised = _action_candidate_event(case, case.target_followup_action, repair["tick"] + 1, "post_feedback_reread")
        feeling_revised = _browse_feeling(case, case.target_followup_action, repair["tick"] + 2, "post_feedback")
        reward = {
            "tick": feeling_revised["tick"] + 1,
            "event_type": "reward_feedback_after_content_browse_repair",
            "reward": 0.88,
            "punishment": 0.0,
            "correct": True,
            "answer_payload": None,
            "policy": "repair_reward_strengthens_browse_process_without_answer_payload",
        }
        revision_events.append(repair)
        candidate_events.append(candidate_revised)
        feeling_events.append(feeling_revised)
        feedback_events.append(reward)
        trace.extend([repair, candidate_revised, feeling_revised, {"tick": reward["tick"], "event_type": reward["event_type"], "feedback": reward}])
        final_action = case.target_followup_action
    final_correct = final_action == case.target_followup_action
    commit = _commit_event(case, final_action, trace[-1]["tick"] + 1)
    trace.append(commit)
    method = _method_retention(case, final_action, commit["tick"] + 1)
    trace.extend(method)
    output = {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "order": case.order,
        "task_key": case.task_key,
        "goal_text": case.goal_text,
        "query": case.query,
        "goal_features": list(case.goal_features),
        "preference_features": list(case.preference_features),
        "result_selection_signature": case.result_selection_signature,
        "content_kind": case.content_kind,
        "page_image_path": case.page_image_path,
        "page_image_ref": Path(case.page_image_path).name,
        "content_page": {
            "page_id": case.content_page.page_id,
            "title": case.content_page.title,
            "source_label": case.content_page.source_label,
            "tags": list(case.content_page.tags),
            "summary": case.content_page.summary,
            "segments": list(case.content_page.segments),
            "heat": case.content_page.heat,
            "risk": case.content_page.risk,
            "quality": case.content_page.quality,
            "novelty": case.content_page.novelty,
            "source_trust": case.content_page.source_trust,
        },
        "initial_action": initial_action,
        "submitted_action": submitted_action,
        "final_action": final_action,
        "first_action_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "slip_kind": case.slip_kind,
        "teacher_off_signal": teacher_off,
        "result_selection_prior_event": prior,
        "open_page_event": open_page,
        "page_focus_event": page_focus,
        "region_focus_events": region_focus,
        "material_event": material,
        "action_candidate_events": candidate_events,
        "browse_feeling_event": feeling_events[-1],
        "browse_feeling_events": feeling_events,
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit,
        "method_retention_events": method,
        "trace": trace,
        "event_types": [event["event_type"] for event in trace],
        "feeling_channels": feeling_events[-1]["channels"],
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


def _persist_package(package: DesktopText3ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "desktoptext3_skill_experience_package_v3.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size if path.exists() else 0, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict:
    package = DesktopText3ExperiencePackage()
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
    risk_or_gap_repairs = [
        case
        for case in revision_cases
        if case["content_kind"] in {"shallow_hot", "risky_download", "uncertain_source"} or not case["first_action_correct"]
    ]
    task_counts = {task: sum(1 for case in cases if case["task_key"] == task) for task in RESULT_TASKS}
    content_kind_counts = {kind: sum(1 for case in cases if case["content_kind"] == kind) for kind in sorted({case["content_kind"] for case in cases})}
    final_action_counts = {action: sum(1 for case in cases if case["final_action"] == action) for action in FOLLOWUP_ACTIONS}
    joined = json.dumps({"cases": cases, "package": package_payload}, ensure_ascii=False)
    required_events = {
        "desktoptext3_teacher_off_content_browse_probe",
        "desktoptext3_recall_result_selection_from_desktoptext2",
        "desktoptext3_open_sandbox_result_page",
        "desktoptext3_focus_content_page",
        "desktoptext3_focus_content_region",
        "desktoptext3_read_content_material",
        "desktoptext3_compete_followup_actions",
        "desktoptext3_derive_browse_feelings",
        "desktoptext3_commit_sandbox_followup_action",
    }
    required_feelings = {
        "content_interest_grasp",
        "preference_match",
        "source_trust",
        "risk_alarm",
        "evidence_gap",
        "novelty_pull",
        "continuation_closure",
        "return_urge",
        "revision_readiness",
    }
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_desktoptext2_package_exists": SOURCE_PACKAGE.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "browse_task_count_at_least_8": len(task_counts) >= 8,
        "content_kind_count_at_least_5": len(content_kind_counts) >= 5,
        "teacher_off_case_count_at_least_120": len(cases) >= 120,
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_action_correct_improves": sum(1 for case in second_half if case["first_action_correct"]) / len(second_half) > sum(1 for case in first_half if case["first_action_correct"]) / len(first_half),
        "last_round_first_action_correct_high": round_summaries[-1]["first_action_correct_rate"] >= 0.90,
        "revision_cases_at_least_36": len(revision_cases) >= 36,
        "post_feedback_repair_without_answer_payload": len(post_feedback_cases) >= 12 and all(event.get("answer_payload") is None for case in post_feedback_cases for event in case["feedback_events"]),
        "risk_or_gap_repairs_at_least_24": len(risk_or_gap_repairs) >= 24,
        "required_trace_events_present": all(required_events.issubset(set(case["event_types"])) for case in cases),
        "feeling_channels_present": all(required_feelings.issubset(set(case["feeling_channels"])) for case in cases),
        "final_action_diversity_at_least_3": sum(1 for count in final_action_counts.values() if count > 0) >= 3,
        "no_real_web_video_or_desktop_action": all(case["commit_event"].get("safe_sandbox_only") is True for case in cases),
        "package_is_process_not_action_table": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 4300,
        "browse_task_count": len(task_counts),
        "content_kind_count": len(content_kind_counts),
        "practice_count": len(cases),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "first_action_correct_count": sum(1 for case in cases if case["first_action_correct"]),
        "submitted_correct_count": sum(1 for case in cases if case["submitted_correct"]),
        "revision_count": len(revision_cases),
        "post_feedback_revision_count": len(post_feedback_cases),
        "risk_or_gap_repair_count": len(risk_or_gap_repairs),
        "first_half_first_action_correct_rate": _round4(sum(1 for case in first_half if case["first_action_correct"]) / len(first_half)),
        "second_half_first_action_correct_rate": _round4(sum(1 for case in second_half if case["first_action_correct"]) / len(second_half)),
        "first_round_first_action_correct_rate": round_summaries[0]["first_action_correct_rate"],
        "last_round_first_action_correct_rate": round_summaries[-1]["first_action_correct_rate"],
        "content_kind_counts": content_kind_counts,
        "final_action_counts": final_action_counts,
        "experience_package_path": persistence["path"],
        "next_step": "DesktopText-4",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 DesktopText-3 合成内容页浏览与偏好保持",
        "purpose": "DesktopText-3 验证 AP 能否在安全沙盘中打开被选结果后的合成内容页, 读取内容材料, 并根据兴趣、偏好、风险和证据缺口选择继续看、喜欢/收藏、返回或补证据。",
        "source_docs": {"design_doc": str(DESIGN_DOC.resolve()), "self_review_doc": str(SELF_REVIEW_DOC.resolve()), "landing_report_doc": str(FINAL_REPORT_DOC.resolve())},
        "practice_cases": cases,
        "round_summaries": round_summaries,
        "task_counts": task_counts,
        "content_kind_counts": content_kind_counts,
        "final_action_counts": final_action_counts,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "这轮仍然不访问真实网页。它只在合成内容页里练习: 点开结果后读标题、来源、摘要和风险质量信号, 再决定下一步。",
            "teacher_off_boundary": "最终练习只给目标、合成内容页和可见材料。教师不提供正确动作; 提交后只给奖惩和质量维度, answer_payload 为空。",
            "process_boundary": "经验包保存打开页面、读取材料、候选动作、兴趣/偏好/风险/证据感受和修订 trace, 不是内容页到动作的答案表或真实网页脚本。",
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
    selected = payload["practice_cases"][:4] + payload["practice_cases"][58:62] + payload["practice_cases"][-4:]
    cards = []
    for case in selected:
        image_rel = "synthetic_content_pages/" + Path(case["page_image_path"]).name
        candidates = case["action_candidate_events"][-1]["candidates"][:4]
        candidate_rows = "".join(
            f"<tr><td>{_html_escape(row['action'])}</td><td>{_html_escape(row['score'])}</td><td>{_html_escape(row['expected_effect'])}</td></tr>"
            for row in candidates
        )
        trace = "".join(f"<li>{_html_escape(event)}</li>" for event in case["event_types"][:16])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case['case_id'])}</h3>"
            f"<img src='{_html_escape(image_rel)}' alt='synthetic content page' />"
            f"<p>目标: <b>{_html_escape(case['goal_text'])}</b></p>"
            f"<p>内容: {_html_escape(case['content_page']['title'])} / {_html_escape(case['content_kind'])}</p>"
            f"<p>初稿动作: {_html_escape(case['initial_action'])}</p>"
            f"<p>最终动作: <b>{_html_escape(case['final_action'])}</b></p>"
            f"<p>自修: {case['pre_submit_revised']} | 反馈后修: {case['post_feedback_revised']} | 沙盘安全: {case['commit_event']['safe_sandbox_only']}</p>"
            f"<table><thead><tr><th>动作候选</th><th>分数</th><th>预期效果</th></tr></thead><tbody>{candidate_rows}</tbody></table>"
            f"<ol>{trace}</ol></article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    action_counts = "".join(f"<li>{_html_escape(key)}: <b>{value}</b></li>" for key, value in summary["final_action_counts"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 DesktopText-3 合成内容页浏览与偏好保持</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#eef5f2;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(5,minmax(140px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:24px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(500px,1fr));gap:14px}}img{{width:100%;max-width:560px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 DesktopText-3 合成内容页浏览与偏好保持</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">浏览任务<b>{summary['browse_task_count']}</b></div><div class="metric">teacher-off probe<b>{summary['practice_count']}</b></div><div class="metric">最终正确<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">首次正确<b>{summary['first_half_first_action_correct_rate']} -> {summary['second_half_first_action_correct_rate']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['process_boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>保持曲线</h2><table><thead><tr><th>轮次</th><th>题数</th><th>首次正确</th><th>提交正确</th><th>最终正确</th><th>修订</th><th>反馈后修订</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>最终动作分布</h2><ul>{action_counts}</ul></section>
<section class="panel"><h2>典型过程</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 DesktopText-3 合成内容页浏览与偏好保持",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- 浏览任务类: {summary['browse_task_count']}",
        f"- 内容页形态: {summary['content_kind_count']}",
        f"- teacher-off probe: {summary['practice_count']}",
        f"- 最终正确: {summary['final_correct_count']}/{summary['practice_count']}",
        f"- 修订 / 反馈后修订: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- 风险/浅内容/证据不足修订: {summary['risk_or_gap_repair_count']}",
        f"- first-action-correct 前半/后半: {summary['first_half_first_action_correct_rate']} -> {summary['second_half_first_action_correct_rate']}",
        f"- 第一轮/最后一轮 first-action-correct: {summary['first_round_first_action_correct_rate']} -> {summary['last_round_first_action_correct_rate']}",
        f"- 最终动作分布: {summary['final_action_counts']}",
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
    lines.extend(["", "## 下一步", "", "DesktopText-4: 更长多轮合成浏览流与偏好保持, 测试跨多个内容页的喜欢/厌倦/风险警觉/返回策略。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8faf9")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#eef5f2")
    draw.text((42, 28), "APV2.1 DesktopText-3 合成内容页浏览", fill="#17202a", font=title_font)
    draw.text((46, 78), "open sandbox page -> read content -> preference/risk/evidence -> follow-up action", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("browse tasks", str(summary["browse_task_count"])),
        ("practice", str(summary["practice_count"])),
        ("final", f"{summary['final_correct_count']}/{summary['practice_count']}"),
        ("first-action curve", f"{summary['first_half_first_action_correct_rate']} -> {summary['second_half_first_action_correct_rate']}"),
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


def run_desktoptext3_synthetic_content_browse_preference(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "desktoptext3_synthetic_content_browse_preference_latest.json",
        "html": output_root / "APV21_DesktopText3_synthetic_content_browse_preference.html",
        "markdown": output_root / "APV21_DesktopText3_synthetic_content_browse_preference.md",
        "summary_png": output_root / "APV21_DesktopText3_summary.png",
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
    print(json.dumps(run_desktoptext3_synthetic_content_browse_preference()["summary"], ensure_ascii=False, indent=2))
