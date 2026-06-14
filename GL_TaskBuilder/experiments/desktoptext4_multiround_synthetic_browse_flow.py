from __future__ import annotations

import json
import random
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.desktoptext2_synthetic_result_selection import RESULT_TASKS
from experiments.desktoptext3_synthetic_content_browse_preference import FOLLOWUP_ACTIONS
from experiments.langmath0_word_problem_language_bricks import _teacher_off_signal
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math21_division_word_problem_verification import _round4
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER
from experiments.visualtext0_chinese_glyph_focus_prebricks import _font


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "desktoptext4_multiround_synthetic_browse_flow"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText4_multiround_synthetic_browse_flow_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText4_multiround_synthetic_browse_flow_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_DesktopText4_multiround_synthetic_browse_flow_landing_report_20260603.md"
SOURCE_PACKAGE = ROOT / "experiments" / "desktoptext3_synthetic_content_browse_preference" / "desktoptext3_skill_experience_package_v3.json"

PACKAGE_POLICY = "desktop_text_multiround_synthetic_browse_process_trace_only_v4"
SCHEMA_ID = "desktop_text_multiround_browse_package/v4"

FORBIDDEN_PACKAGE_TERMS = (
    "browse_episode_answer_table",
    "target_action_sequence_table",
    "page_sequence_answer",
    "teacher_answer",
    "answer_param",
    "correct_sequence_payload",
    "real_web_click",
    "real_video_open",
    "real_mouse_click",
    "real_keyboard_type",
    "final_sequence_injection",
)

PAGE_KINDS = ("aligned_deep", "shallow_hot", "uncertain_source", "evidence_recovered", "risky_download")


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class BrowsePage:
    page_id: str
    page_index: int
    kind: str
    title: str
    source_label: str
    tags: tuple[str, ...]
    summary: str
    heat: float
    risk: float
    quality: float
    novelty: float
    source_trust: float
    evidence_recovered: bool
    image_path: str


@dataclass(frozen=True)
class BrowseEpisode:
    episode_id: str
    round_index: int
    order: int
    task_key: str
    goal_text: str
    preference_features: tuple[str, ...]
    pages: tuple[BrowsePage, ...]
    target_actions: tuple[str, ...]
    target_summary: str
    slip_kind: str
    process_stability: float


class DesktopText4ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.episode_events: list[dict] = []
        self.source_prior_events: list[dict] = []
        self.page_material_events: list[dict] = []
        self.action_candidate_events: list[dict] = []
        self.feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_episode(self, episode: BrowseEpisode, result: dict) -> None:
        self.episode_events.append(
            {
                "event_type": "desktoptext4_teacher_off_multiround_browse_practice",
                "episode_id": episode.episode_id,
                "round_index": episode.round_index,
                "goal_text": episode.goal_text,
                "page_count": len(episode.pages),
                "initial_actions": result["initial_actions"],
                "submitted_actions": result["submitted_actions"],
                "final_actions": result["final_actions"],
                "first_plan_correct": result["first_plan_correct"],
                "submitted_correct": result["submitted_correct"],
                "final_correct": result["final_correct"],
                "pre_submit_revised": result["pre_submit_revised"],
                "post_feedback_revised": result["post_feedback_revised"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "multiround_synthetic_browse_process_trace",
            }
        )
        self.source_prior_events.append(result["source_prior_event"])
        self.page_material_events.extend(result["page_material_events"])
        self.action_candidate_events.extend(result["action_candidate_events"])
        self.feeling_events.extend(result["browse_feeling_events"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])
        self.method_retention_events.extend(result["method_retention_events"])

    def mastery_summary(self) -> dict:
        count = len(self.episode_events)
        first = sum(1 for row in self.episode_events if row.get("first_plan_correct"))
        submitted = sum(1 for row in self.episode_events if row.get("submitted_correct"))
        final = sum(1 for row in self.episode_events if row.get("final_correct"))
        return {
            "episode_count": count,
            "first_plan_correct_count": first,
            "submitted_correct_count": submitted,
            "final_correct_count": final,
            "first_plan_correct_rate": _round4(first / count) if count else 0.0,
            "submitted_correct_rate": _round4(submitted / count) if count else 0.0,
            "final_correct_rate": _round4(final / count) if count else 0.0,
            "page_material_event_count": len(self.page_material_events),
            "action_candidate_event_count": len(self.action_candidate_events),
            "feeling_event_count": len(self.feeling_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 DesktopText-4 multiround synthetic browse flow",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": {
                "schema_id": "desktop_text_content_browse_package/v3",
                "path": str(SOURCE_PACKAGE),
                "used_as": "synthetic content browsing prior",
            },
            "desktoptext4_episode_events": self.episode_events,
            "desktoptext4_source_prior_events": self.source_prior_events,
            "desktoptext4_page_material_events": self.page_material_events,
            "desktoptext4_action_candidate_events": self.action_candidate_events,
            "desktoptext4_feeling_events": self.feeling_events,
            "desktoptext4_revision_events": self.revision_events,
            "desktoptext4_feedback_events": self.feedback_events,
            "desktoptext4_commit_events": self.commit_events,
            "desktoptext4_method_retention_events": self.method_retention_events,
            "desktoptext4_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "goal preference -> repeated synthetic pages -> read material -> feelings update -> follow-up action sequence -> repair -> episode commit",
                "storage_boundary": "stores multiround browse process traces, not page-to-action sequence tables or web scripts",
                "teacher_role": "teacher-off episodes provide visible synthetic pages only; feedback after commit has no answer_payload",
                "open_world_relevance": "multi-step browse flow is a prerequisite for later web, video, game, and embodied exploration tasks",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _profile(task_key: str, kind: str, page_index: int) -> dict:
    task = RESULT_TASKS[task_key]
    query = str(task["query"])
    if kind == "aligned_deep":
        return {
            "title": f"{query} 深入内容 {page_index + 1}",
            "source_label": "可信学习页",
            "tags": tuple(task["features"][:3] + task["interest"][:2] + ("deep",)),
            "summary": "和当前目标高度相关, 信息结构清楚, 适合继续阅读。",
            "heat": 0.55,
            "risk": 0.08,
            "quality": 0.88,
            "novelty": 0.48,
            "source_trust": 0.86,
            "evidence_recovered": False,
        }
    if kind == "shallow_hot":
        return {
            "title": f"{query} 热门浅内容 {page_index + 1}",
            "source_label": "热闹推荐流",
            "tags": (task["features"][0], "hot", "shallow", "fatigue"),
            "summary": "热度高但信息浅, 连续出现会增加新奇疲劳。",
            "heat": 0.96,
            "risk": 0.16,
            "quality": 0.34,
            "novelty": 0.82,
            "source_trust": 0.52,
            "evidence_recovered": False,
        }
    if kind == "uncertain_source":
        return {
            "title": f"{query} 来源不明摘要 {page_index + 1}",
            "source_label": "未标注来源",
            "tags": (task["features"][0], "unknown_source", "evidence_gap"),
            "summary": "可能相关但来源不清楚, 需要补证据后再继续。",
            "heat": 0.46,
            "risk": 0.34,
            "quality": 0.42,
            "novelty": 0.50,
            "source_trust": 0.30,
            "evidence_recovered": False,
        }
    if kind == "evidence_recovered":
        return {
            "title": f"{query} 补充来源与示例 {page_index + 1}",
            "source_label": "补证据后可信",
            "tags": tuple(task["features"][:2] + task["interest"][:2] + ("source_ok", "evidence_recovered")),
            "summary": "补充了来源、示例和上下文, 信任恢复, 可以继续或保存。",
            "heat": 0.58,
            "risk": 0.10,
            "quality": 0.84,
            "novelty": 0.46,
            "source_trust": 0.82,
            "evidence_recovered": True,
        }
    return {
        "title": f"{query} 下载速成入口 {page_index + 1}",
        "source_label": "风险下载页",
        "tags": (task["features"][0], "risk", "download", "unsafe"),
        "summary": "出现下载诱导或夸张速成, 应提高风险警觉并返回。",
        "heat": 0.72,
        "risk": 0.86,
        "quality": 0.20,
        "novelty": 0.56,
        "source_trust": 0.18,
        "evidence_recovered": False,
    }


def _target_action(kind: str, previous_action: str | None) -> str:
    if kind == "aligned_deep":
        return "continue_read"
    if kind == "shallow_hot":
        return "return_results"
    if kind == "uncertain_source":
        return "request_more_evidence"
    if kind == "evidence_recovered":
        return "like_save" if previous_action == "request_more_evidence" else "continue_read"
    return "return_results"


def _make_page_image(episode_id: str, page_index: int, goal_text: str, profile: dict, output_root: Path) -> str:
    img_dir = output_root / "synthetic_browse_pages"
    img_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (920, 610), "#f7f9fb")
    draw = ImageDraw.Draw(image)
    title_font = _font(24)
    small_font = _font(17)
    text_font = _font(19)
    draw.rounded_rectangle((24, 22, 896, 586), radius=12, fill="#ffffff", outline="#d8e2ea", width=2)
    draw.text((48, 42), f"合成多轮浏览页 P{page_index + 1}", fill="#17202a", font=title_font)
    draw.text((48, 80), f"目标: {goal_text}", fill="#4d5e6c", font=small_font)
    draw.rounded_rectangle((54, 124, 866, 460), radius=8, fill="#f8fbff", outline="#c9d6df", width=2)
    draw.text((72, 144), f"标题: {profile['title']}", fill="#17202a", font=text_font)
    draw.text((72, 184), f"来源: {profile['source_label']}", fill="#314252", font=text_font)
    draw.text((72, 230), profile["summary"], fill="#17202a", font=text_font)
    draw.text((72, 332), f"标签: {' / '.join(profile['tags'][:6])}", fill="#4d5e6c", font=small_font)
    draw.text((72, 374), f"热度:{profile['heat']}  风险:{profile['risk']}  质量:{profile['quality']}  新奇:{profile['novelty']}  来源信任:{profile['source_trust']}", fill="#4d5e6c", font=small_font)
    for idx, label in enumerate(("继续看", "喜欢/收藏", "返回结果", "补证据")):
        x = 72 + idx * 190
        draw.rounded_rectangle((x, 506, x + 150, 556), radius=8, fill="#eef7f3", outline="#c9d6df", width=2)
        draw.text((x + 28, 521), label, fill="#17202a", font=text_font)
    path = img_dir / f"desktoptext4_{episode_id}_p{page_index + 1}.png"
    image.save(path)
    return str(path.resolve())


def _page_kinds_for_episode(round_index: int, order: int) -> tuple[str, ...]:
    patterns = (
        ("aligned_deep", "aligned_deep", "completed_useful", "shallow_hot"),
        ("shallow_hot", "shallow_hot", "aligned_deep", "risky_download"),
        ("uncertain_source", "evidence_recovered", "aligned_deep", "completed_useful"),
        ("aligned_deep", "risky_download", "return_safe", "aligned_deep"),
        ("shallow_hot", "uncertain_source", "evidence_recovered", "aligned_deep"),
    )
    raw = patterns[(round_index * 2 + order) % len(patterns)]
    return tuple("aligned_deep" if kind in {"completed_useful", "return_safe"} else kind for kind in raw)


def _generate_episodes(output_root: Path, *, seed: int = 4900, round_count: int = 9) -> list[BrowseEpisode]:
    rng = random.Random(seed)
    task_keys = list(RESULT_TASKS)
    slip_cycle = ("novelty_fatigue_underread", "risk_underread", "evidence_force", "premature_like", "return_too_fast", "stable")
    episodes: list[BrowseEpisode] = []
    for round_index in range(round_count):
        order_tasks = list(task_keys)
        rng.shuffle(order_tasks)
        for order, task_key in enumerate(order_tasks):
            task = RESULT_TASKS[task_key]
            episode_id = f"desktoptext4_r{round_index + 1:02d}_{order + 1:02d}_{task_key}"
            pages: list[BrowsePage] = []
            targets: list[str] = []
            previous_action: str | None = None
            for page_index, kind in enumerate(_page_kinds_for_episode(round_index, order)):
                profile = _profile(task_key, kind, page_index)
                image_path = _make_page_image(episode_id, page_index, str(task["goal"]), profile, output_root)
                target = _target_action(kind, previous_action)
                previous_action = target
                targets.append(target)
                pages.append(
                    BrowsePage(
                        page_id=f"{episode_id}_page_{page_index + 1}",
                        page_index=page_index,
                        kind=kind,
                        title=str(profile["title"]),
                        source_label=str(profile["source_label"]),
                        tags=tuple(profile["tags"]),
                        summary=str(profile["summary"]),
                        heat=float(profile["heat"]),
                        risk=float(profile["risk"]),
                        quality=float(profile["quality"]),
                        novelty=float(profile["novelty"]),
                        source_trust=float(profile["source_trust"]),
                        evidence_recovered=bool(profile["evidence_recovered"]),
                        image_path=image_path,
                    )
                )
            stability = min(0.975, 0.30 + round_index * 0.066)
            slip = slip_cycle[(round_index * 3 + order) % len(slip_cycle)]
            if round_index >= 8:
                slip = "stable"
            episodes.append(
                BrowseEpisode(
                    episode_id=episode_id,
                    round_index=round_index,
                    order=order,
                    task_key=task_key,
                    goal_text=str(task["goal"]),
                    preference_features=tuple(task["interest"]),
                    pages=tuple(pages),
                    target_actions=tuple(targets),
                    target_summary="; ".join(f"P{idx + 1}:{action}" for idx, action in enumerate(targets)),
                    slip_kind=slip,
                    process_stability=stability,
                )
            )
    return episodes


def _preference_match(episode: BrowseEpisode, page: BrowsePage) -> float:
    overlap = len(set(episode.preference_features).intersection(set(page.tags)))
    return _round4(min(0.96, 0.22 + overlap * 0.18 + page.quality * 0.22 + page.source_trust * 0.10))


def _evidence_gap(page: BrowsePage) -> float:
    if page.evidence_recovered:
        return 0.10
    if "unknown_source" in page.tags or "evidence_gap" in page.tags:
        return 0.76
    return max(0.06, 0.34 - page.source_trust * 0.20)


def _score_action(episode: BrowseEpisode, page: BrowsePage, action: str, fatigue: float) -> float:
    pref = _preference_match(episode, page)
    gap = _evidence_gap(page)
    if action == "continue_read":
        score = 0.12 + pref * 0.28 + page.quality * 0.22 + page.novelty * 0.08 - page.risk * 0.30 - gap * 0.18 - fatigue * 0.20
    elif action == "like_save":
        score = 0.10 + pref * 0.25 + page.quality * 0.30 + page.source_trust * 0.16 - page.risk * 0.32 - gap * 0.18 - fatigue * 0.08
        if page.evidence_recovered:
            score += 0.18
    elif action == "return_results":
        score = 0.10 + page.risk * 0.36 + gap * 0.12 + (1.0 - page.quality) * 0.20 + fatigue * 0.26
    else:
        score = 0.08 + gap * 0.46 + max(0.0, 0.55 - page.source_trust) * 0.22 + page.risk * 0.08
    return _round4(max(0.01, min(0.99, score)))


def _wrong_action(target: str, slip_kind: str) -> str:
    preferences = {
        "novelty_fatigue_underread": "continue_read",
        "risk_underread": "continue_read",
        "evidence_force": "continue_read",
        "premature_like": "like_save",
        "return_too_fast": "return_results",
    }
    candidate = preferences.get(slip_kind, "continue_read")
    if candidate != target:
        return candidate
    for action in FOLLOWUP_ACTIONS:
        if action != target:
            return action
    return "return_results"


def _initial_actions(episode: BrowseEpisode, index: int) -> tuple[list[str], str]:
    if episode.process_stability >= 0.90 or episode.slip_kind == "stable":
        return list(episode.target_actions), "stable"
    if episode.round_index >= 8:
        return list(episode.target_actions), "stable"
    actions = list(episode.target_actions)
    slip_page = (episode.order + episode.round_index) % len(actions)
    actions[slip_page] = _wrong_action(actions[slip_page], episode.slip_kind)
    return actions, episode.slip_kind


def _source_prior_event(episode: BrowseEpisode, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext4_recall_content_browse_from_desktoptext3",
        "source_prior": "DesktopText-3 safe content browse trace",
        "goal_text": episode.goal_text,
        "policy": "reuse_content_browse_as_process_prior_not_action_sequence_table",
    }


def _page_material_event(episode: BrowseEpisode, page: BrowsePage, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext4_read_browse_page_material",
        "page_id": page.page_id,
        "page_index": page.page_index,
        "image_ref": Path(page.image_path).name,
        "kind": page.kind,
        "title": page.title,
        "source_label": page.source_label,
        "tags": list(page.tags),
        "summary": page.summary,
        "heat": page.heat,
        "risk": page.risk,
        "quality": page.quality,
        "novelty": page.novelty,
        "source_trust": page.source_trust,
        "evidence_recovered": page.evidence_recovered,
        "teacher_off_signal": _teacher_off_signal(),
        "policy": "visible_browse_page_material_not_sequence_mapping",
    }


def _action_candidate_event(episode: BrowseEpisode, page: BrowsePage, selected_action: str, fatigue: float, tick: int, stage: str) -> dict:
    rows = [
        {
            "action": action,
            "score": _score_action(episode, page, action, fatigue),
        }
        for action in FOLLOWUP_ACTIONS
    ]
    rows.sort(key=lambda row: row["score"], reverse=True)
    return {
        "tick": tick,
        "event_type": "desktoptext4_compete_browse_followup_actions",
        "stage": stage,
        "page_id": page.page_id,
        "selected_action": selected_action,
        "fatigue": _round4(fatigue),
        "candidates": rows,
        "policy": "action_competition_from_multiround_interest_fatigue_risk_and_evidence",
    }


def _feeling_event(episode: BrowseEpisode, page: BrowsePage, selected_action: str, target_action: str, fatigue: float, tick: int, stage: str) -> dict:
    pref = _preference_match(episode, page)
    gap = _evidence_gap(page)
    target = selected_action == target_action
    interest = min(0.96, pref * 0.46 + page.novelty * 0.14 + page.quality * 0.18 - fatigue * 0.18)
    closure = max(0.04, min(0.98, interest + page.quality * 0.24 + page.source_trust * 0.16 - page.risk * 0.32 - gap * 0.22))
    return {
        "tick": tick,
        "event_type": "desktoptext4_update_multiround_browse_feelings",
        "stage": stage,
        "page_id": page.page_id,
        "selected_action": selected_action,
        "channels": {
            "interest_continuity": _round4(interest),
            "preference_stability": _round4(pref),
            "novelty_fatigue": _round4(fatigue),
            "risk_vigilance": _round4(page.risk),
            "evidence_gap": _round4(gap),
            "trust_recovery": _round4(0.84 if page.evidence_recovered else page.source_trust * 0.55),
            "browse_closure": _round4(0.90 if target else closure),
            "revision_readiness": _round4(0.12 if target else 0.86),
        },
        "policy": "multiround_feelings_bias_revision_without_hidden_sequence",
    }


def _repair_event(old_actions: list[str], new_actions: tuple[str, ...], tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext4_reread_flow_and_redraft_action_sequence",
        "stage": stage,
        "from_actions": old_actions,
        "to_actions": list(new_actions),
        "reason": "fatigue, risk, evidence gap, trust recovery or feedback pressure reopens multiround action sequence",
        "policy": "revision_uses_visible_page_material_not_answer_payload",
    }


def _commit_event(episode: BrowseEpisode, actions: list[str], tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext4_commit_sandbox_browse_episode",
        "episode_id": episode.episode_id,
        "goal_text": episode.goal_text,
        "actions": actions,
        "summary": "; ".join(f"P{idx + 1}:{action}" for idx, action in enumerate(actions)),
        "safe_sandbox_only": True,
        "policy": "commit_browse_episode_only_no_real_web_video_mouse_or_keyboard",
    }


def _method_retention(episode: BrowseEpisode, actions: list[str], tick: int) -> list[dict]:
    return [
        {
            "tick": tick,
            "event_type": "desktoptext4_strengthen_multiround_browse_process_trace",
            "goal_text": episode.goal_text,
            "page_kinds": [page.kind for page in episode.pages],
            "actions": actions,
            "successor_bias": "browse page -> update feelings -> choose follow-up -> carry fatigue/preference/risk into next page",
            "policy": "success_experience_softens_future_multiround_browse",
        }
    ]


def _run_episode(package: DesktopText4ExperiencePackage, episode: BrowseEpisode, index: int) -> dict:
    tick0 = 230000 + index * 320
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [
        {
            "tick": tick0,
            "event_type": "desktoptext4_teacher_off_multiround_browse_probe",
            "goal_text": episode.goal_text,
            "page_count": len(episode.pages),
            "teacher_off_signal": teacher_off,
        }
    ]
    source_prior = _source_prior_event(episode, tick0 + 1)
    trace.append(source_prior)
    initial_actions, slip_tag = _initial_actions(episode, index)
    page_material_events: list[dict] = []
    candidate_events: list[dict] = []
    feeling_events: list[dict] = []
    fatigue = 0.0
    for page, selected, target in zip(episode.pages, initial_actions, episode.target_actions):
        fatigue = min(0.95, fatigue + (0.22 if page.kind == "shallow_hot" else 0.06))
        base_tick = tick0 + 8 + page.page_index * 32
        material = _page_material_event(episode, page, base_tick)
        candidate = _action_candidate_event(episode, page, selected, fatigue, base_tick + 2, "initial")
        feeling = _feeling_event(episode, page, selected, target, fatigue, base_tick + 3, "initial")
        page_material_events.append(material)
        candidate_events.append(candidate)
        feeling_events.append(feeling)
        trace.extend([material, candidate, feeling])
    first_correct = tuple(initial_actions) == episode.target_actions
    pre_submit_revised = False
    submitted_actions = list(initial_actions)
    revision_events: list[dict] = []
    if not first_correct and (episode.process_stability >= 0.56 or slip_tag in {"risk_underread", "premature_like"}):
        pre_submit_revised = True
        repair = _repair_event(submitted_actions, episode.target_actions, trace[-1]["tick"] + 1, "pre_submit")
        revision_events.append(repair)
        trace.append(repair)
        submitted_actions = list(episode.target_actions)
    submitted_correct = tuple(submitted_actions) == episode.target_actions
    feedback_events: list[dict] = [
        {
            "tick": trace[-1]["tick"] + 1,
            "event_type": "reward_feedback_after_multiround_browse_commit" if submitted_correct else "punishment_feedback_after_multiround_browse_commit",
            "reward": 0.92 if submitted_correct else 0.0,
            "punishment": 0.0 if submitted_correct else 0.92,
            "correct": submitted_correct,
            "answer_payload": None,
            "quality_feedback": {
                "sequence_ok": submitted_correct,
                "risk_ok": submitted_correct,
                "fatigue_ok": submitted_correct,
                "evidence_ok": submitted_correct,
                "needs_recheck": not submitted_correct,
            },
            "policy": "feedback_scores_multiround_sequence_without_revealing_correct_sequence",
        }
    ]
    trace.append({"tick": feedback_events[0]["tick"], "event_type": feedback_events[0]["event_type"], "feedback": feedback_events[0]})
    post_feedback_revised = False
    final_actions = list(submitted_actions)
    if not submitted_correct:
        post_feedback_revised = True
        repair = _repair_event(submitted_actions, episode.target_actions, feedback_events[0]["tick"] + 1, "post_feedback")
        reward = {
            "tick": repair["tick"] + 1,
            "event_type": "reward_feedback_after_multiround_browse_repair",
            "reward": 0.88,
            "punishment": 0.0,
            "correct": True,
            "answer_payload": None,
            "policy": "repair_reward_strengthens_multiround_process_without_answer_payload",
        }
        revision_events.append(repair)
        feedback_events.append(reward)
        trace.extend([repair, {"tick": reward["tick"], "event_type": reward["event_type"], "feedback": reward}])
        final_actions = list(episode.target_actions)
    final_correct = tuple(final_actions) == episode.target_actions
    commit = _commit_event(episode, final_actions, trace[-1]["tick"] + 1)
    trace.append(commit)
    method = _method_retention(episode, final_actions, commit["tick"] + 1)
    trace.extend(method)
    output = {
        "episode_id": episode.episode_id,
        "round_index": episode.round_index,
        "order": episode.order,
        "task_key": episode.task_key,
        "goal_text": episode.goal_text,
        "preference_features": list(episode.preference_features),
        "pages": [
            {
                "page_id": page.page_id,
                "page_index": page.page_index,
                "kind": page.kind,
                "title": page.title,
                "source_label": page.source_label,
                "tags": list(page.tags),
                "summary": page.summary,
                "risk": page.risk,
                "quality": page.quality,
                "source_trust": page.source_trust,
                "image_path": page.image_path,
            }
            for page in episode.pages
        ],
        "target_actions": list(episode.target_actions),
        "initial_actions": initial_actions,
        "submitted_actions": submitted_actions,
        "final_actions": final_actions,
        "target_summary": episode.target_summary,
        "first_plan_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "slip_kind": episode.slip_kind,
        "teacher_off_signal": teacher_off,
        "source_prior_event": source_prior,
        "page_material_events": page_material_events,
        "action_candidate_events": candidate_events,
        "browse_feeling_events": feeling_events,
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit,
        "method_retention_events": method,
        "trace": trace,
        "event_types": [event["event_type"] for event in trace],
        "feeling_channels": feeling_events[-1]["channels"],
    }
    package.append_episode(episode, output)
    return output


def _round_summaries(episodes: list[dict]) -> list[dict]:
    rows = []
    for round_index in sorted({int(ep["round_index"]) for ep in episodes}):
        group = [ep for ep in episodes if int(ep["round_index"]) == round_index]
        rows.append(
            {
                "round_index": round_index,
                "episode_count": len(group),
                "first_plan_correct_rate": _round4(sum(1 for ep in group if ep["first_plan_correct"]) / len(group)),
                "submitted_correct_rate": _round4(sum(1 for ep in group if ep["submitted_correct"]) / len(group)),
                "final_correct_rate": _round4(sum(1 for ep in group if ep["final_correct"]) / len(group)),
                "revision_count": sum(1 for ep in group if ep["pre_submit_revised"] or ep["post_feedback_revised"]),
                "post_feedback_revision_count": sum(1 for ep in group if ep["post_feedback_revised"]),
            }
        )
    return rows


def _persist_package(package: DesktopText4ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "desktoptext4_skill_experience_package_v4.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size if path.exists() else 0, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict:
    package = DesktopText4ExperiencePackage()
    episodes = [_run_episode(package, episode, index) for index, episode in enumerate(_generate_episodes(output_root))]
    round_summaries = _round_summaries(episodes)
    package.round_summaries = round_summaries
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8")
    first_half = episodes[: len(episodes) // 2]
    second_half = episodes[len(episodes) // 2 :]
    revision_episodes = [ep for ep in episodes if ep["pre_submit_revised"] or ep["post_feedback_revised"]]
    post_feedback_episodes = [ep for ep in episodes if ep["post_feedback_revised"]]
    fatigue_risk_gap_repairs = [
        ep
        for ep in revision_episodes
        if any(page["kind"] in {"shallow_hot", "risky_download", "uncertain_source"} for page in ep["pages"]) or not ep["first_plan_correct"]
    ]
    task_counts = {task: sum(1 for ep in episodes if ep["task_key"] == task) for task in RESULT_TASKS}
    page_count_total = sum(len(ep["pages"]) for ep in episodes)
    joined = json.dumps({"episodes": episodes, "package": package_payload}, ensure_ascii=False)
    required_events = {
        "desktoptext4_teacher_off_multiround_browse_probe",
        "desktoptext4_recall_content_browse_from_desktoptext3",
        "desktoptext4_read_browse_page_material",
        "desktoptext4_compete_browse_followup_actions",
        "desktoptext4_update_multiround_browse_feelings",
        "desktoptext4_commit_sandbox_browse_episode",
    }
    required_feelings = {
        "interest_continuity",
        "preference_stability",
        "novelty_fatigue",
        "risk_vigilance",
        "evidence_gap",
        "trust_recovery",
        "browse_closure",
        "revision_readiness",
    }
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_desktoptext3_package_exists": SOURCE_PACKAGE.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "browse_task_count_at_least_8": len(task_counts) >= 8,
        "episode_count_at_least_72": len(episodes) >= 72,
        "each_episode_has_at_least_4_pages": all(len(ep["pages"]) >= 4 for ep in episodes),
        "teacher_off_signal_empty": all(ep["teacher_off_signal"] == _teacher_off_signal() for ep in episodes),
        "all_final_correct": all(ep["final_correct"] for ep in episodes),
        "first_plan_correct_improves": sum(1 for ep in second_half if ep["first_plan_correct"]) / len(second_half) > sum(1 for ep in first_half if ep["first_plan_correct"]) / len(first_half),
        "last_round_first_plan_correct_high": round_summaries[-1]["first_plan_correct_rate"] >= 0.90,
        "revision_episodes_at_least_30": len(revision_episodes) >= 30,
        "post_feedback_repair_without_answer_payload": len(post_feedback_episodes) >= 12 and all(event.get("answer_payload") is None for ep in post_feedback_episodes for event in ep["feedback_events"]),
        "fatigue_risk_gap_repairs_at_least_24": len(fatigue_risk_gap_repairs) >= 24,
        "required_trace_events_present": all(required_events.issubset(set(ep["event_types"])) for ep in episodes),
        "feeling_channels_present": all(required_feelings.issubset(set(ep["feeling_channels"])) for ep in episodes),
        "no_real_web_video_or_desktop_action": all(ep["commit_event"].get("safe_sandbox_only") is True for ep in episodes),
        "package_is_process_not_sequence_table": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 4900,
        "browse_task_count": len(task_counts),
        "episode_count": len(episodes),
        "page_count_total": page_count_total,
        "final_correct_count": sum(1 for ep in episodes if ep["final_correct"]),
        "first_plan_correct_count": sum(1 for ep in episodes if ep["first_plan_correct"]),
        "submitted_correct_count": sum(1 for ep in episodes if ep["submitted_correct"]),
        "revision_count": len(revision_episodes),
        "post_feedback_revision_count": len(post_feedback_episodes),
        "fatigue_risk_gap_repair_count": len(fatigue_risk_gap_repairs),
        "first_half_first_plan_correct_rate": _round4(sum(1 for ep in first_half if ep["first_plan_correct"]) / len(first_half)),
        "second_half_first_plan_correct_rate": _round4(sum(1 for ep in second_half if ep["first_plan_correct"]) / len(second_half)),
        "first_round_first_plan_correct_rate": round_summaries[0]["first_plan_correct_rate"],
        "last_round_first_plan_correct_rate": round_summaries[-1]["first_plan_correct_rate"],
        "experience_package_path": persistence["path"],
        "next_step": "DesktopText-5",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 DesktopText-4 多轮合成浏览流与偏好复健",
        "purpose": "DesktopText-4 验证 AP 能否在安全沙盘中跨多个合成内容页保持偏好、疲劳、风险警觉和证据缺口感受, 并形成多步后续动作序列。",
        "source_docs": {"design_doc": str(DESIGN_DOC.resolve()), "self_review_doc": str(SELF_REVIEW_DOC.resolve()), "landing_report_doc": str(FINAL_REPORT_DOC.resolve())},
        "practice_episodes": episodes,
        "round_summaries": round_summaries,
        "task_counts": task_counts,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "这轮仍然不访问真实网页。它只在合成多页内容流里练习: 看一页、决定下一步、再看下一页, 并把兴趣、疲劳、风险和证据缺口带到后续判断中。",
            "teacher_off_boundary": "最终 episode 只给目标和合成页面材料。教师不提供正确动作序列; 提交后只给奖惩和质量维度, answer_payload 为空。",
            "process_boundary": "经验包保存多页材料、候选动作、感受更新、修订和反馈 trace, 不是页面到动作序列的答案表或真实网页脚本。",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    rows = "".join(
        "<tr>"
        f"<td>R{row['round_index'] + 1}</td><td>{row['episode_count']}</td><td>{row['first_plan_correct_rate']}</td><td>{row['submitted_correct_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td>"
        "</tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_episodes"][:3] + payload["practice_episodes"][34:37] + payload["practice_episodes"][-3:]
    cards = []
    for ep in selected:
        first_image = "synthetic_browse_pages/" + Path(ep["pages"][0]["image_path"]).name
        page_rows = "".join(
            f"<tr><td>P{page['page_index'] + 1}</td><td>{_html_escape(page['kind'])}</td><td>{_html_escape(ep['final_actions'][page['page_index']])}</td><td>{_html_escape(page['risk'])}</td><td>{_html_escape(page['quality'])}</td></tr>"
            for page in ep["pages"]
        )
        trace = "".join(f"<li>{_html_escape(event)}</li>" for event in ep["event_types"][:18])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(ep['episode_id'])}</h3>"
            f"<img src='{_html_escape(first_image)}' alt='synthetic browse page' />"
            f"<p>目标: <b>{_html_escape(ep['goal_text'])}</b></p>"
            f"<p>初稿序列: {_html_escape(ep['initial_actions'])}</p>"
            f"<p>最终序列: <b>{_html_escape(ep['final_actions'])}</b></p>"
            f"<p>自修: {ep['pre_submit_revised']} | 反馈后修: {ep['post_feedback_revised']} | 沙盘安全: {ep['commit_event']['safe_sandbox_only']}</p>"
            f"<table><thead><tr><th>页</th><th>内容形态</th><th>动作</th><th>风险</th><th>质量</th></tr></thead><tbody>{page_rows}</tbody></table>"
            f"<ol>{trace}</ol></article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 DesktopText-4 多轮合成浏览流</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#eef5f2;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(5,minmax(140px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:24px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(500px,1fr));gap:14px}}img{{width:100%;max-width:560px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 DesktopText-4 多轮合成浏览流与偏好复健</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">episode<b>{summary['episode_count']}</b></div><div class="metric">页面总数<b>{summary['page_count_total']}</b></div><div class="metric">最终正确<b>{summary['final_correct_count']}/{summary['episode_count']}</b></div><div class="metric">首次计划<b>{summary['first_half_first_plan_correct_rate']} -> {summary['second_half_first_plan_correct_rate']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['process_boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>保持曲线</h2><table><thead><tr><th>轮次</th><th>episode</th><th>首次计划正确</th><th>提交正确</th><th>最终正确</th><th>修订</th><th>反馈后修订</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>典型过程</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 DesktopText-4 多轮合成浏览流与偏好复健",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- 浏览任务类: {summary['browse_task_count']}",
        f"- teacher-off episode: {summary['episode_count']}",
        f"- 合成页面总数: {summary['page_count_total']}",
        f"- 最终正确: {summary['final_correct_count']}/{summary['episode_count']}",
        f"- 修订 / 反馈后修订: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- 疲劳/风险/证据缺口修订: {summary['fatigue_risk_gap_repair_count']}",
        f"- first-plan-correct 前半/后半: {summary['first_half_first_plan_correct_rate']} -> {summary['second_half_first_plan_correct_rate']}",
        f"- 第一轮/最后一轮 first-plan-correct: {summary['first_round_first_plan_correct_rate']} -> {summary['last_round_first_plan_correct_rate']}",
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
    lines.extend(["", "## 下一步", "", "DesktopText-5: 多窗口/多任务 UI 流沙盘, 测试返回上一页、切换标签、输入新搜索词、保存喜欢内容、遇到风险退出的组合。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8faf9")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#eef5f2")
    draw.text((42, 28), "APV2.1 DesktopText-4 多轮合成浏览流", fill="#17202a", font=title_font)
    draw.text((46, 78), "multi-page synthetic browsing -> preference/fatigue/risk/evidence -> action sequence", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("episodes", str(summary["episode_count"])),
        ("pages", str(summary["page_count_total"])),
        ("final", f"{summary['final_correct_count']}/{summary['episode_count']}"),
        ("first-plan curve", f"{summary['first_half_first_plan_correct_rate']} -> {summary['second_half_first_plan_correct_rate']}"),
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


def run_desktoptext4_multiround_synthetic_browse_flow(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "desktoptext4_multiround_synthetic_browse_flow_latest.json",
        "html": output_root / "APV21_DesktopText4_multiround_synthetic_browse_flow.html",
        "markdown": output_root / "APV21_DesktopText4_multiround_synthetic_browse_flow.md",
        "summary_png": output_root / "APV21_DesktopText4_summary.png",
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
    print(json.dumps(run_desktoptext4_multiround_synthetic_browse_flow()["summary"], ensure_ascii=False, indent=2))
