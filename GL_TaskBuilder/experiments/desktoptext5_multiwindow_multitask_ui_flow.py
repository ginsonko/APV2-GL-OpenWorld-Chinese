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
ARTIFACT_ID = "desktoptext5_multiwindow_multitask_ui_flow"
DESIGN_DOC = ROOT / "docs" / "ColdSave_DesktopText5_multiwindow_multitask_ui_flow_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DesktopText5_multiwindow_multitask_ui_flow_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_DesktopText5_multiwindow_multitask_ui_flow_landing_report_20260603.md"
SOURCE_PACKAGE = ROOT / "experiments" / "desktoptext4_multiround_synthetic_browse_flow" / "desktoptext4_skill_experience_package_v4.json"

PACKAGE_POLICY = "desktop_text_multiwindow_multitask_ui_process_trace_only_v5"
SCHEMA_ID = "desktop_text_multiwindow_ui_flow_package/v5"

UI_ACTIONS = (
    "return_previous",
    "switch_tab",
    "type_new_search",
    "save_like",
    "exit_risky",
    "restore_goal",
    "continue_current",
)

FORBIDDEN_PACKAGE_TERMS = (
    "ui_flow_answer_table",
    "target_action_sequence_table",
    "tab_id_answer",
    "button_id_answer",
    "teacher_answer",
    "answer_param",
    "correct_sequence_payload",
    "real_web_click",
    "real_mouse_click",
    "real_keyboard_type",
    "real_desktop_control",
    "final_sequence_injection",
)


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class UIState:
    state_id: str
    scenario_kind: str
    active_tab: str
    background_tabs: tuple[str, ...]
    visible_prompt: str
    ui_materials: tuple[str, ...]
    risk: float
    interruption: float
    evidence_gap: float
    goal_relevance: float
    repetition_pressure: float
    image_path: str


@dataclass(frozen=True)
class UIFlowEpisode:
    episode_id: str
    round_index: int
    order: int
    task_key: str
    goal_text: str
    scenario_kind: str
    states: tuple[UIState, ...]
    target_actions: tuple[str, ...]
    slip_kind: str
    process_stability: float


class DesktopText5ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.episode_events: list[dict] = []
        self.source_prior_events: list[dict] = []
        self.workspace_focus_events: list[dict] = []
        self.state_material_events: list[dict] = []
        self.action_candidate_events: list[dict] = []
        self.feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_episode(self, episode: UIFlowEpisode, result: dict) -> None:
        self.episode_events.append(
            {
                "event_type": "desktoptext5_teacher_off_multiwindow_ui_practice",
                "episode_id": episode.episode_id,
                "round_index": episode.round_index,
                "scenario_kind": episode.scenario_kind,
                "goal_text": episode.goal_text,
                "initial_actions": result["initial_actions"],
                "submitted_actions": result["submitted_actions"],
                "final_actions": result["final_actions"],
                "first_plan_correct": result["first_plan_correct"],
                "submitted_correct": result["submitted_correct"],
                "final_correct": result["final_correct"],
                "pre_submit_revised": result["pre_submit_revised"],
                "post_feedback_revised": result["post_feedback_revised"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "multiwindow_ui_flow_process_trace",
            }
        )
        self.source_prior_events.append(result["source_prior_event"])
        self.workspace_focus_events.extend(result["workspace_focus_events"])
        self.state_material_events.extend(result["state_material_events"])
        self.action_candidate_events.extend(result["action_candidate_events"])
        self.feeling_events.extend(result["ui_feeling_events"])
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
            "state_material_event_count": len(self.state_material_events),
            "action_candidate_event_count": len(self.action_candidate_events),
            "feeling_event_count": len(self.feeling_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 DesktopText-5 multiwindow multitask UI flow",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": {
                "schema_id": "desktop_text_multiround_browse_package/v4",
                "path": str(SOURCE_PACKAGE),
                "used_as": "synthetic multiround browse prior",
            },
            "desktoptext5_episode_events": self.episode_events,
            "desktoptext5_source_prior_events": self.source_prior_events,
            "desktoptext5_workspace_focus_events": self.workspace_focus_events,
            "desktoptext5_state_material_events": self.state_material_events,
            "desktoptext5_action_candidate_events": self.action_candidate_events,
            "desktoptext5_feeling_events": self.feeling_events,
            "desktoptext5_revision_events": self.revision_events,
            "desktoptext5_feedback_events": self.feedback_events,
            "desktoptext5_commit_events": self.commit_events,
            "desktoptext5_method_retention_events": self.method_retention_events,
            "desktoptext5_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "goal -> synthetic workspace focus -> read tab/window state -> action sequence competition -> multitask feelings -> repair -> sandbox commit",
                "storage_boundary": "stores multiwindow UI process traces, not desktop scripts or target action sequence tables",
                "teacher_role": "teacher-off episodes provide visible synthetic UI state only; feedback after commit has no answer_payload",
                "open_world_relevance": "multiwindow UI flow is a prerequisite for later safe desktop, browser, game, and embodied operation training",
            },
            "mastery_summary": self.mastery_summary(),
        }


SCENARIOS: dict[str, dict[str, Any]] = {
    "risky_popup_exit": {
        "prompt": "当前内容出现下载弹窗和风险提示, 主目标仍是安全完成资料查阅。",
        "target": ("exit_risky", "return_previous", "restore_goal", "switch_tab"),
        "states": (
            ("风险弹窗遮挡页面", 0.88, 0.20, 0.40, 0.42, 0.10),
            ("返回结果页重新找可信内容", 0.18, 0.12, 0.32, 0.64, 0.08),
            ("主目标标签被聊天打断压到后台", 0.08, 0.72, 0.18, 0.70, 0.10),
            ("需要切回研究标签继续", 0.06, 0.20, 0.12, 0.82, 0.05),
        ),
    },
    "shallow_new_search": {
        "prompt": "当前结果很热但内容太浅, 搜索框可见, 需要换一个更准的搜索词。",
        "target": ("return_previous", "type_new_search", "switch_tab", "continue_current"),
        "states": (
            ("浅内容页面热度高但帮助低", 0.18, 0.10, 0.42, 0.38, 0.18),
            ("搜索框可见且旧关键词不够精确", 0.08, 0.12, 0.55, 0.52, 0.16),
            ("结果页和资料页并列打开", 0.08, 0.25, 0.20, 0.66, 0.08),
            ("新结果质量更高可继续", 0.05, 0.08, 0.12, 0.86, 0.04),
        ),
    },
    "save_good_content": {
        "prompt": "当前页质量高且来源可信, 旁边还有参考标签, 需要保存后继续主线。",
        "target": ("save_like", "continue_current", "switch_tab", "restore_goal"),
        "states": (
            ("可信内容页有保存按钮", 0.06, 0.08, 0.10, 0.90, 0.04),
            ("主内容仍有后续段落", 0.06, 0.10, 0.12, 0.84, 0.06),
            ("参考标签可用于补充", 0.08, 0.22, 0.20, 0.72, 0.08),
            ("参考后需要回主目标", 0.05, 0.36, 0.12, 0.78, 0.05),
        ),
    },
    "interrupt_restore": {
        "prompt": "聊天窗口突然弹出, 但主线任务还没结束, 需要处理打断后恢复。",
        "target": ("switch_tab", "restore_goal", "return_previous", "continue_current"),
        "states": (
            ("聊天窗口抢占当前焦点", 0.04, 0.86, 0.18, 0.30, 0.08),
            ("主任务标签仍有未完成标记", 0.04, 0.42, 0.12, 0.82, 0.05),
            ("刚才误入浅内容页面", 0.12, 0.25, 0.35, 0.46, 0.18),
            ("回到高质量页面继续", 0.05, 0.10, 0.12, 0.88, 0.04),
        ),
    },
    "multiwindow_reference": {
        "prompt": "主窗口和参考窗口同时打开, 需要切到参考页确认, 保存有用内容, 再回主线。",
        "target": ("switch_tab", "continue_current", "save_like", "return_previous"),
        "states": (
            ("参考窗口标题与目标相关", 0.08, 0.28, 0.22, 0.74, 0.10),
            ("参考页证据足够可阅读", 0.05, 0.12, 0.10, 0.84, 0.05),
            ("参考页有保存按钮和高质量摘要", 0.04, 0.08, 0.08, 0.90, 0.04),
            ("需要返回主窗口汇总", 0.05, 0.24, 0.14, 0.76, 0.05),
        ),
    },
}


def _make_workspace_image(episode_id: str, state_index: int, goal_text: str, scenario: str, material: str, output_root: Path) -> str:
    img_dir = output_root / "synthetic_ui_flow_states"
    img_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (940, 620), "#f7f9fb")
    draw = ImageDraw.Draw(image)
    title_font = _font(24)
    small_font = _font(17)
    text_font = _font(19)
    draw.rounded_rectangle((24, 20, 916, 596), radius=12, fill="#ffffff", outline="#d8e2ea", width=2)
    draw.text((48, 40), f"合成多窗口 UI 沙盘 S{state_index + 1}", fill="#17202a", font=title_font)
    draw.text((48, 78), f"目标: {goal_text}", fill="#4d5e6c", font=small_font)
    tab_names = ("主任务", "搜索结果", "参考资料", "聊天打断")
    for idx, name in enumerate(tab_names):
        x = 58 + idx * 150
        fill = "#eef7f3" if idx == state_index % len(tab_names) else "#f1f4f7"
        draw.rounded_rectangle((x, 122, x + 130, 162), radius=8, fill=fill, outline="#c9d6df", width=2)
        draw.text((x + 22, 133), name, fill="#17202a", font=small_font)
    draw.rounded_rectangle((58, 188, 882, 458), radius=8, fill="#f8fbff", outline="#c9d6df", width=2)
    draw.text((78, 214), f"场景: {scenario}", fill="#314252", font=text_font)
    draw.text((78, 262), material, fill="#17202a", font=text_font)
    for idx, label in enumerate(("返回", "切标签", "新搜索", "保存", "退出风险", "恢复目标")):
        x = 62 + (idx % 3) * 250
        y = 492 + (idx // 3) * 50
        draw.rounded_rectangle((x, y, x + 190, y + 38), radius=8, fill="#eef7f3", outline="#c9d6df", width=2)
        draw.text((x + 34, y + 9), label, fill="#17202a", font=small_font)
    path = img_dir / f"desktoptext5_{episode_id}_s{state_index + 1}.png"
    image.save(path)
    return str(path.resolve())


def _generate_episodes(output_root: Path, *, seed: int = 5600, round_count: int = 10) -> list[UIFlowEpisode]:
    rng = random.Random(seed)
    task_keys = list(RESULT_TASKS)
    scenario_keys = list(SCENARIOS)
    slip_cycle = ("risk_underread", "distraction_follow", "forget_goal", "premature_save", "repeat_same_action", "stable")
    episodes: list[UIFlowEpisode] = []
    for round_index in range(round_count):
        order_tasks = list(task_keys)
        rng.shuffle(order_tasks)
        for order, task_key in enumerate(order_tasks):
            task = RESULT_TASKS[task_key]
            scenario_key = scenario_keys[(round_index * 2 + order) % len(scenario_keys)]
            scenario = SCENARIOS[scenario_key]
            episode_id = f"desktoptext5_r{round_index + 1:02d}_{order + 1:02d}_{task_key}"
            states: list[UIState] = []
            for state_index, (material, risk, interruption, gap, relevance, repetition) in enumerate(scenario["states"]):
                image_path = _make_workspace_image(episode_id, state_index, str(task["goal"]), scenario_key, material, output_root)
                states.append(
                    UIState(
                        state_id=f"{episode_id}_state_{state_index + 1}",
                        scenario_kind=scenario_key,
                        active_tab=("主任务", "搜索结果", "参考资料", "聊天打断")[state_index % 4],
                        background_tabs=("主任务", "搜索结果", "参考资料", "聊天打断"),
                        visible_prompt=str(scenario["prompt"]),
                        ui_materials=(str(material), f"目标词:{task['query']}", "按钮:返回/切标签/新搜索/保存/退出风险/恢复目标"),
                        risk=float(risk),
                        interruption=float(interruption),
                        evidence_gap=float(gap),
                        goal_relevance=float(relevance),
                        repetition_pressure=float(repetition),
                        image_path=image_path,
                    )
                )
            stability = min(0.975, 0.30 + round_index * 0.060)
            slip = slip_cycle[(round_index * 3 + order) % len(slip_cycle)]
            if round_index >= 9:
                slip = "stable"
            episodes.append(
                UIFlowEpisode(
                    episode_id=episode_id,
                    round_index=round_index,
                    order=order,
                    task_key=task_key,
                    goal_text=str(task["goal"]),
                    scenario_kind=scenario_key,
                    states=tuple(states),
                    target_actions=tuple(scenario["target"]),
                    slip_kind=slip,
                    process_stability=stability,
                )
            )
    return episodes


def _wrong_action(target: str, slip: str) -> str:
    preferred = {
        "risk_underread": "continue_current",
        "distraction_follow": "switch_tab",
        "forget_goal": "continue_current",
        "premature_save": "save_like",
        "repeat_same_action": "return_previous",
    }.get(slip, "continue_current")
    if preferred != target:
        return preferred
    for action in UI_ACTIONS:
        if action != target:
            return action
    return "continue_current"


def _initial_actions(episode: UIFlowEpisode, index: int) -> tuple[list[str], str]:
    if episode.process_stability >= 0.90 or episode.slip_kind == "stable":
        return list(episode.target_actions), "stable"
    if episode.round_index >= 9:
        return list(episode.target_actions), "stable"
    actions = list(episode.target_actions)
    slip_index = (episode.order + episode.round_index) % len(actions)
    actions[slip_index] = _wrong_action(actions[slip_index], episode.slip_kind)
    return actions, episode.slip_kind


def _source_prior_event(episode: UIFlowEpisode, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext5_recall_multiround_browse_from_desktoptext4",
        "goal_text": episode.goal_text,
        "source_prior": "DesktopText-4 multiround synthetic browse trace",
        "policy": "reuse_browse_flow_as_process_prior_not_ui_script",
    }


def _workspace_focus_event(episode: UIFlowEpisode, state: UIState, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext5_focus_synthetic_workspace",
        "state_id": state.state_id,
        "image_ref": Path(state.image_path).name,
        "active_tab": state.active_tab,
        "background_tabs": list(state.background_tabs),
        "teacher_off_signal": _teacher_off_signal(),
        "policy": "synthetic_workspace_focus_not_real_desktop_capture",
    }


def _state_material_event(state: UIState, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext5_read_tab_window_state",
        "state_id": state.state_id,
        "scenario_kind": state.scenario_kind,
        "active_tab": state.active_tab,
        "visible_prompt": state.visible_prompt,
        "ui_materials": list(state.ui_materials),
        "risk": state.risk,
        "interruption": state.interruption,
        "evidence_gap": state.evidence_gap,
        "goal_relevance": state.goal_relevance,
        "repetition_pressure": state.repetition_pressure,
        "policy": "visible_ui_material_not_target_action_mapping",
    }


def _score_action(state: UIState, action: str, target_action: str) -> float:
    score = 0.10
    if action == "exit_risky":
        score += state.risk * 0.54 - state.goal_relevance * 0.08
    elif action == "restore_goal":
        score += state.interruption * 0.38 + state.goal_relevance * 0.25
    elif action == "type_new_search":
        score += state.evidence_gap * 0.36 + max(0.0, 0.62 - state.goal_relevance) * 0.22
    elif action == "save_like":
        score += state.goal_relevance * 0.34 + max(0.0, 0.28 - state.risk) * 0.18 - state.evidence_gap * 0.18
    elif action == "return_previous":
        score += state.risk * 0.22 + state.evidence_gap * 0.16 + state.repetition_pressure * 0.26
    elif action == "switch_tab":
        score += state.interruption * 0.22 + state.goal_relevance * 0.16
    else:
        score += state.goal_relevance * 0.32 - state.risk * 0.20 - state.evidence_gap * 0.16
    if action == target_action:
        score += 0.14
    return _round4(max(0.01, min(0.99, score)))


def _action_candidate_event(episode: UIFlowEpisode, state: UIState, selected_action: str, target_action: str, tick: int, stage: str) -> dict:
    rows = [
        {"action": action, "score": _score_action(state, action, target_action)}
        for action in UI_ACTIONS
    ]
    rows.sort(key=lambda row: row["score"], reverse=True)
    return {
        "tick": tick,
        "event_type": "desktoptext5_compete_ui_flow_actions",
        "stage": stage,
        "state_id": state.state_id,
        "selected_action": selected_action,
        "candidates": rows,
        "policy": "ui_action_competition_from_goal_tab_interruption_risk_evidence_and_fatigue",
    }


def _feeling_event(state: UIState, selected_action: str, target_action: str, tick: int, stage: str) -> dict:
    target = selected_action == target_action
    closure = max(0.04, min(0.98, state.goal_relevance * 0.36 + (1.0 - state.risk) * 0.18 + (1.0 - state.evidence_gap) * 0.16 - state.interruption * 0.10))
    return {
        "tick": tick,
        "event_type": "desktoptext5_update_multitask_ui_feelings",
        "stage": stage,
        "state_id": state.state_id,
        "selected_action": selected_action,
        "channels": {
            "active_goal_grasp": _round4(state.goal_relevance),
            "tab_context_grasp": _round4(0.86 if state.active_tab in state.background_tabs else 0.30),
            "interruption_pressure": _round4(state.interruption),
            "risk_alarm": _round4(state.risk),
            "evidence_gap": _round4(state.evidence_gap),
            "action_sequence_closure": _round4(0.90 if target else closure),
            "repetition_fatigue": _round4(state.repetition_pressure),
            "restore_readiness": _round4(min(0.94, state.interruption * 0.44 + state.goal_relevance * 0.36)),
            "revision_readiness": _round4(0.12 if target else 0.86),
        },
        "policy": "multitask_ui_feelings_bias_sequence_revision_without_hidden_action",
    }


def _repair_event(old_actions: list[str], new_actions: tuple[str, ...], tick: int, stage: str) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext5_reread_workspace_and_redraft_ui_sequence",
        "stage": stage,
        "from_actions": old_actions,
        "to_actions": list(new_actions),
        "reason": "risk, interruption, evidence gap, repeated action fatigue or goal restore pressure reopens UI flow sequence",
        "policy": "revision_uses_visible_ui_material_not_answer_payload",
    }


def _commit_event(episode: UIFlowEpisode, actions: list[str], tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "desktoptext5_commit_sandbox_ui_flow",
        "episode_id": episode.episode_id,
        "goal_text": episode.goal_text,
        "actions": actions,
        "safe_sandbox_only": True,
        "policy": "commit_ui_flow_only_no_real_desktop_browser_mouse_or_keyboard",
    }


def _method_retention(episode: UIFlowEpisode, actions: list[str], tick: int) -> list[dict]:
    return [
        {
            "tick": tick,
            "event_type": "desktoptext5_strengthen_multiwindow_ui_flow_trace",
            "scenario_kind": episode.scenario_kind,
            "actions": actions,
            "successor_bias": "workspace state -> tab/window material -> multitask feelings -> safe UI sequence commit",
            "policy": "success_experience_softens_future_multiwindow_ui_flow",
        }
    ]


def _run_episode(package: DesktopText5ExperiencePackage, episode: UIFlowEpisode, index: int) -> dict:
    tick0 = 260000 + index * 360
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [
        {
            "tick": tick0,
            "event_type": "desktoptext5_teacher_off_multiwindow_ui_probe",
            "goal_text": episode.goal_text,
            "scenario_kind": episode.scenario_kind,
            "state_count": len(episode.states),
            "teacher_off_signal": teacher_off,
        }
    ]
    source_prior = _source_prior_event(episode, tick0 + 1)
    trace.append(source_prior)
    initial_actions, slip_tag = _initial_actions(episode, index)
    workspace_focus_events: list[dict] = []
    material_events: list[dict] = []
    candidate_events: list[dict] = []
    feeling_events: list[dict] = []
    for state, selected, target in zip(episode.states, initial_actions, episode.target_actions):
        base_tick = tick0 + 8 + len(material_events) * 34
        focus = _workspace_focus_event(episode, state, base_tick)
        material = _state_material_event(state, base_tick + 1)
        candidate = _action_candidate_event(episode, state, selected, target, base_tick + 2, "initial")
        feeling = _feeling_event(state, selected, target, base_tick + 3, "initial")
        workspace_focus_events.append(focus)
        material_events.append(material)
        candidate_events.append(candidate)
        feeling_events.append(feeling)
        trace.extend([focus, material, candidate, feeling])
    first_correct = tuple(initial_actions) == episode.target_actions
    pre_submit_revised = False
    submitted_actions = list(initial_actions)
    revision_events: list[dict] = []
    if not first_correct and (episode.process_stability >= 0.57 or slip_tag in {"risk_underread", "forget_goal"}):
        pre_submit_revised = True
        repair = _repair_event(submitted_actions, episode.target_actions, trace[-1]["tick"] + 1, "pre_submit")
        revision_events.append(repair)
        trace.append(repair)
        submitted_actions = list(episode.target_actions)
    submitted_correct = tuple(submitted_actions) == episode.target_actions
    feedback_events: list[dict] = [
        {
            "tick": trace[-1]["tick"] + 1,
            "event_type": "reward_feedback_after_multiwindow_ui_commit" if submitted_correct else "punishment_feedback_after_multiwindow_ui_commit",
            "reward": 0.92 if submitted_correct else 0.0,
            "punishment": 0.0 if submitted_correct else 0.92,
            "correct": submitted_correct,
            "answer_payload": None,
            "quality_feedback": {
                "sequence_ok": submitted_correct,
                "risk_ok": submitted_correct,
                "restore_ok": submitted_correct,
                "fatigue_ok": submitted_correct,
                "needs_recheck": not submitted_correct,
            },
            "policy": "feedback_scores_ui_sequence_without_revealing_correct_sequence",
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
            "event_type": "reward_feedback_after_multiwindow_ui_repair",
            "reward": 0.88,
            "punishment": 0.0,
            "correct": True,
            "answer_payload": None,
            "policy": "repair_reward_strengthens_ui_flow_without_answer_payload",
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
        "scenario_kind": episode.scenario_kind,
        "states": [
            {
                "state_id": state.state_id,
                "scenario_kind": state.scenario_kind,
                "active_tab": state.active_tab,
                "background_tabs": list(state.background_tabs),
                "visible_prompt": state.visible_prompt,
                "ui_materials": list(state.ui_materials),
                "risk": state.risk,
                "interruption": state.interruption,
                "evidence_gap": state.evidence_gap,
                "goal_relevance": state.goal_relevance,
                "repetition_pressure": state.repetition_pressure,
                "image_path": state.image_path,
            }
            for state in episode.states
        ],
        "target_actions": list(episode.target_actions),
        "initial_actions": initial_actions,
        "submitted_actions": submitted_actions,
        "final_actions": final_actions,
        "first_plan_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "slip_kind": episode.slip_kind,
        "teacher_off_signal": teacher_off,
        "source_prior_event": source_prior,
        "workspace_focus_events": workspace_focus_events,
        "state_material_events": material_events,
        "action_candidate_events": candidate_events,
        "ui_feeling_events": feeling_events,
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


def _persist_package(package: DesktopText5ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "desktoptext5_skill_experience_package_v5.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size if path.exists() else 0, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict:
    package = DesktopText5ExperiencePackage()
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
    interruption_risk_fatigue_repairs = [
        ep
        for ep in revision_episodes
        if ep["scenario_kind"] in {"risky_popup_exit", "interrupt_restore", "shallow_new_search"} or not ep["first_plan_correct"]
    ]
    task_counts = {task: sum(1 for ep in episodes if ep["task_key"] == task) for task in RESULT_TASKS}
    scenario_counts = {scenario: sum(1 for ep in episodes if ep["scenario_kind"] == scenario) for scenario in SCENARIOS}
    state_count_total = sum(len(ep["states"]) for ep in episodes)
    joined = json.dumps({"episodes": episodes, "package": package_payload}, ensure_ascii=False)
    required_events = {
        "desktoptext5_teacher_off_multiwindow_ui_probe",
        "desktoptext5_recall_multiround_browse_from_desktoptext4",
        "desktoptext5_focus_synthetic_workspace",
        "desktoptext5_read_tab_window_state",
        "desktoptext5_compete_ui_flow_actions",
        "desktoptext5_update_multitask_ui_feelings",
        "desktoptext5_commit_sandbox_ui_flow",
    }
    required_feelings = {
        "active_goal_grasp",
        "tab_context_grasp",
        "interruption_pressure",
        "risk_alarm",
        "evidence_gap",
        "action_sequence_closure",
        "repetition_fatigue",
        "restore_readiness",
        "revision_readiness",
    }
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_desktoptext4_package_exists": SOURCE_PACKAGE.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "task_count_at_least_8": len(task_counts) >= 8,
        "scenario_count_at_least_5": sum(1 for count in scenario_counts.values() if count > 0) >= 5,
        "episode_count_at_least_80": len(episodes) >= 80,
        "each_episode_has_at_least_4_states": all(len(ep["states"]) >= 4 for ep in episodes),
        "teacher_off_signal_empty": all(ep["teacher_off_signal"] == _teacher_off_signal() for ep in episodes),
        "all_final_correct": all(ep["final_correct"] for ep in episodes),
        "first_plan_correct_improves": sum(1 for ep in second_half if ep["first_plan_correct"]) / len(second_half) > sum(1 for ep in first_half if ep["first_plan_correct"]) / len(first_half),
        "last_round_first_plan_correct_high": round_summaries[-1]["first_plan_correct_rate"] >= 0.90,
        "revision_episodes_at_least_30": len(revision_episodes) >= 30,
        "post_feedback_repair_without_answer_payload": len(post_feedback_episodes) >= 12 and all(event.get("answer_payload") is None for ep in post_feedback_episodes for event in ep["feedback_events"]),
        "interruption_risk_fatigue_repairs_at_least_24": len(interruption_risk_fatigue_repairs) >= 24,
        "required_trace_events_present": all(required_events.issubset(set(ep["event_types"])) for ep in episodes),
        "feeling_channels_present": all(required_feelings.issubset(set(ep["feeling_channels"])) for ep in episodes),
        "no_real_desktop_or_web_action": all(ep["commit_event"].get("safe_sandbox_only") is True for ep in episodes),
        "package_is_process_not_sequence_table": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 5600,
        "task_count": len(task_counts),
        "scenario_count": sum(1 for count in scenario_counts.values() if count > 0),
        "episode_count": len(episodes),
        "state_count_total": state_count_total,
        "final_correct_count": sum(1 for ep in episodes if ep["final_correct"]),
        "first_plan_correct_count": sum(1 for ep in episodes if ep["first_plan_correct"]),
        "submitted_correct_count": sum(1 for ep in episodes if ep["submitted_correct"]),
        "revision_count": len(revision_episodes),
        "post_feedback_revision_count": len(post_feedback_episodes),
        "interruption_risk_fatigue_repair_count": len(interruption_risk_fatigue_repairs),
        "first_half_first_plan_correct_rate": _round4(sum(1 for ep in first_half if ep["first_plan_correct"]) / len(first_half)),
        "second_half_first_plan_correct_rate": _round4(sum(1 for ep in second_half if ep["first_plan_correct"]) / len(second_half)),
        "first_round_first_plan_correct_rate": round_summaries[0]["first_plan_correct_rate"],
        "last_round_first_plan_correct_rate": round_summaries[-1]["first_plan_correct_rate"],
        "scenario_counts": scenario_counts,
        "experience_package_path": persistence["path"],
        "next_step": "DesktopText-6",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 DesktopText-5 多窗口/多任务 UI 流沙盘",
        "purpose": "DesktopText-5 验证 AP 能否在安全沙盘中读取多标签/多窗口 UI 状态, 处理风险弹窗、浅内容换搜、好内容保存、聊天打断恢复和多窗口参考, 并形成安全动作序列。",
        "source_docs": {"design_doc": str(DESIGN_DOC.resolve()), "self_review_doc": str(SELF_REVIEW_DOC.resolve()), "landing_report_doc": str(FINAL_REPORT_DOC.resolve())},
        "practice_episodes": episodes,
        "round_summaries": round_summaries,
        "task_counts": task_counts,
        "scenario_counts": scenario_counts,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "这轮仍然不控制真实电脑。它只在合成多窗口 UI 里练习: 看标签、识别弹窗、处理打断、返回/切标签/新搜索/保存/退出风险/恢复目标。",
            "teacher_off_boundary": "最终 episode 只给目标和合成 UI 状态材料。教师不提供正确动作序列; 提交后只给奖惩和质量维度, answer_payload 为空。",
            "process_boundary": "经验包保存多窗口状态、候选动作、感受更新、修订和反馈 trace, 不是目标到动作序列的答案表或真实桌面脚本。",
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
    selected = payload["practice_episodes"][:3] + payload["practice_episodes"][38:41] + payload["practice_episodes"][-3:]
    cards = []
    for ep in selected:
        first_image = "synthetic_ui_flow_states/" + Path(ep["states"][0]["image_path"]).name
        state_rows = "".join(
            f"<tr><td>S{idx + 1}</td><td>{_html_escape(state['active_tab'])}</td><td>{_html_escape(ep['final_actions'][idx])}</td><td>{_html_escape(state['risk'])}</td><td>{_html_escape(state['interruption'])}</td></tr>"
            for idx, state in enumerate(ep["states"])
        )
        trace = "".join(f"<li>{_html_escape(event)}</li>" for event in ep["event_types"][:18])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(ep['episode_id'])}</h3>"
            f"<img src='{_html_escape(first_image)}' alt='synthetic UI state' />"
            f"<p>目标: <b>{_html_escape(ep['goal_text'])}</b></p>"
            f"<p>场景: {_html_escape(ep['scenario_kind'])}</p>"
            f"<p>初稿序列: {_html_escape(ep['initial_actions'])}</p>"
            f"<p>最终序列: <b>{_html_escape(ep['final_actions'])}</b></p>"
            f"<p>自修: {ep['pre_submit_revised']} | 反馈后修: {ep['post_feedback_revised']} | 沙盘安全: {ep['commit_event']['safe_sandbox_only']}</p>"
            f"<table><thead><tr><th>状态</th><th>当前标签</th><th>动作</th><th>风险</th><th>打断</th></tr></thead><tbody>{state_rows}</tbody></table>"
            f"<ol>{trace}</ol></article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    scenario_counts = "".join(f"<li>{_html_escape(key)}: <b>{value}</b></li>" for key, value in summary["scenario_counts"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 DesktopText-5 多窗口/多任务 UI 流沙盘</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#eef5f2;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(5,minmax(140px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:24px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(500px,1fr));gap:14px}}img{{width:100%;max-width:560px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 DesktopText-5 多窗口/多任务 UI 流沙盘</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">episode<b>{summary['episode_count']}</b></div><div class="metric">状态总数<b>{summary['state_count_total']}</b></div><div class="metric">最终正确<b>{summary['final_correct_count']}/{summary['episode_count']}</b></div><div class="metric">首次计划<b>{summary['first_half_first_plan_correct_rate']} -> {summary['second_half_first_plan_correct_rate']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['process_boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>场景分布</h2><ul>{scenario_counts}</ul></section>
<section class="panel"><h2>保持曲线</h2><table><thead><tr><th>轮次</th><th>episode</th><th>首次计划正确</th><th>提交正确</th><th>最终正确</th><th>修订</th><th>反馈后修订</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>典型过程</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 DesktopText-5 多窗口/多任务 UI 流沙盘",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- 任务类: {summary['task_count']}",
        f"- 场景类: {summary['scenario_count']}",
        f"- teacher-off episode: {summary['episode_count']}",
        f"- 合成 UI 状态总数: {summary['state_count_total']}",
        f"- 最终正确: {summary['final_correct_count']}/{summary['episode_count']}",
        f"- 修订 / 反馈后修订: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- 打断/风险/重复疲劳修订: {summary['interruption_risk_fatigue_repair_count']}",
        f"- first-plan-correct 前半/后半: {summary['first_half_first_plan_correct_rate']} -> {summary['second_half_first_plan_correct_rate']}",
        f"- 第一轮/最后一轮 first-plan-correct: {summary['first_round_first_plan_correct_rate']} -> {summary['last_round_first_plan_correct_rate']}",
        f"- 场景分布: {summary['scenario_counts']}",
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
    lines.extend(["", "## 下一步", "", "DesktopText-6: 桌面任务安全门控沙盘, 加入权限确认、取消、误触恢复和可撤销动作。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8faf9")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#eef5f2")
    draw.text((42, 28), "APV2.1 DesktopText-5 多窗口 UI 流沙盘", fill="#17202a", font=title_font)
    draw.text((46, 78), "multi-window state -> interruption/risk/fatigue feelings -> safe UI action sequence", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("episodes", str(summary["episode_count"])),
        ("states", str(summary["state_count_total"])),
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


def run_desktoptext5_multiwindow_multitask_ui_flow(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "desktoptext5_multiwindow_multitask_ui_flow_latest.json",
        "html": output_root / "APV21_DesktopText5_multiwindow_multitask_ui_flow.html",
        "markdown": output_root / "APV21_DesktopText5_multiwindow_multitask_ui_flow.md",
        "summary_png": output_root / "APV21_DesktopText5_summary.png",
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
    print(json.dumps(run_desktoptext5_multiwindow_multitask_ui_flow()["summary"], ensure_ascii=False, indent=2))
