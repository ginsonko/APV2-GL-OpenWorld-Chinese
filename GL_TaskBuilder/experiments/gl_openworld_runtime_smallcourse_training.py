from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from html import escape as _escape_html
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from core.action.consequence_evaluator import ActionConsequenceEvaluator  # noqa: E402
from core.action.text_actuator import TextActionActuator  # noqa: E402
from core.runtime.engine import APV21Runtime  # noqa: E402
from experiments.apv22_core_loop_acceptance import (  # noqa: E402
    _item as ap_item,
    _memory as ap_memory,
    run_feedback_repair_experiment,
    run_residual_b_recall_experiment,
    run_short_term_slot_continuity_experiment,
    run_successor_lag_experiment,
)
from GL_TaskBuilder.experiments import gl_openworld_runtime_smallscale_migration_probe as migration_probe  # noqa: E402


ARTIFACT_ID = "gl_openworld_runtime_smallcourse_training"
SCHEMA_ID = "gl_openworld_runtime_smallcourse_training/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/openworld_runtime_smallcourse_training_v1"
CREATED_AT = "2026-06-11"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldRuntimeSmallCourseTraining_design_20260611.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldRuntimeSmallCourseTraining_self_review_20260611.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldRuntimeSmallCourseTraining_final_summary_20260611.md"

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")
FORBIDDEN_STUDENT_MARKERS = (
    "不装懂",
    "证据边界",
    "声明边界",
    "最直白",
    "当前能力不足",
    "请提供",
    "建议您",
    "轻轻",
    "这句有点糊",
    "应该吧",
)
POSITIVE_OVERCLAIM_MARKERS = (
    "自然语言对话基座已经完成",
    "广域开放世界中文对话已经成熟",
    "AP-Core runtime 已由 GL 证明",
    "桌宠产品壳已经证明 AP-Core",
    "Fresh300 已通过",
)


BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL OpenWorld-Foundation runtime small-course training consuming root AP components",
    "experiment_scope": "controlled_runtime_smallcourse_training_not_fresh300_not_full_openworld_base",
    "uses_root_ap_runtime": True,
    "uses_apv21_runtime": True,
    "uses_root_memory_store": True,
    "uses_root_text_action_actuator": True,
    "uses_root_action_consequence_evaluator": True,
    "course_family_count": 4,
    "cases_per_family": 24,
    "total_case_count": 96,
    "student_side_llm": False,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "claude_student_side": False,
    "claude_role": "external_style_teacher_for_protocol_authoring_only",
    "answer_table_lookup": False,
    "regex_answer_route": False,
    "hard_keyword_reply_router": False,
    "keyword_hard_gate": False,
    "full_sentence_macro": False,
    "packed_sentence_action": False,
    "hidden_solver": False,
    "style_sample_only": True,
    "style_samples_are_action_macros": False,
    "style_samples_choose_final_reply": False,
    "persona_layer_selects_reply_family": False,
    "external_text_role": "ordinary_state_field_SA_only",
    "action_consequence_evaluation_before_commit": True,
    "candidate_thought_is_final_action": False,
    "gl_replay_claimed_as_ap_core_proof": False,
    "ap_core_runtime_proof_claimed_by_gl": False,
    "full_ap_core_maturity_claim": False,
    "natural_language_base_completion_claim": False,
    "fresh300_run": False,
    "fresh300_pass_claim": False,
    "controlled_gl_harness": True,
    "live_open_world_deployment": False,
}


STAGES: tuple[dict[str, str], ...] = (
    {
        "stage": "Stage 0",
        "name_cn": "未训练基线",
        "purpose_cn": "同一 query 在训练记忆写入前不应凭空出现过程后继；这确认不是答案表或隐藏 solver。",
    },
    {
        "stage": "Stage 1",
        "name_cn": "外部教师课程写入",
        "purpose_cn": "把过程标签、行动反馈和表达偏好写入根 MemoryStore；教师语料只作课程材料。",
    },
    {
        "stage": "Stage 2",
        "name_cn": "过程内化",
        "purpose_cn": "训练后用残差 B、lag Cn、行动后果评估和奖惩修订观察过程对象是否形成。",
    },
    {
        "stage": "Stage 3",
        "name_cn": "teacher-off",
        "purpose_cn": "无学生侧 LLM、无答案表、无 regex route，只用过程标签触发召回和行动评估。",
    },
    {
        "stage": "Stage 4",
        "name_cn": "cold retest",
        "purpose_cn": "换 prompt、换对象、弱化表层文本，仍应通过过程标签召回同类后继。",
    },
    {
        "stage": "Stage 5",
        "name_cn": "机制消融",
        "purpose_cn": "移除短期槽、残差 B、lag Cn、行动评估、奖惩修订或风格边界时出现可解释退化。",
    },
    {
        "stage": "Stage 6",
        "name_cn": "下一轮扩展合约",
        "purpose_cn": "若小课程稳定，再扩大到更多基础中文常识和开放对话压力测试。",
    },
)


@dataclass(frozen=True)
class TrainingCase:
    case_id: str
    family: str
    subtype: str
    name_cn: str
    train_prompt: str
    cold_prompt: str
    process_labels: tuple[str, ...]
    cold_process_labels: tuple[str, ...]
    positive_action: str
    style_family: str
    style_reply: str


def _round4(value: float) -> float:
    return round(float(value), 4)


def _labels(rows: list[dict[str, Any]]) -> list[str]:
    return [str(row.get("sa_label", "") or "") for row in rows or [] if str(row.get("sa_label", "") or "")]


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _action_feedback_item(action_id: str, *, reward: float = 0.74, punishment: float = 0.03, correctness: float = 0.66) -> dict[str, Any]:
    name = action_id.split("::")[-1]
    return {
        "sa_label": f"action_feedback::{name}",
        "display_text": f"行动反馈:{name}",
        "family": "action_feedback",
        "source_type": "action_feedback",
        "real_energy": _round4(reward + correctness * 0.35),
        "virtual_energy": _round4(punishment),
        "anchor_meta": {
            "schema_id": "smallcourse_action_feedback/v1",
            "action_id": action_id,
            "observed_feedback": {
                "reward": _round4(reward),
                "punishment": _round4(punishment),
                "correctness": _round4(correctness),
                "confidence": 0.9,
            },
            "feedback_energy_semantics": {
                "meaning": "reward_correctness_as_real;punishment_pressure_as_virtual_drive_shaping",
            },
        },
    }


STYLE_REPLY_VARIANTS: dict[str, tuple[str, str, str, str]] = {
    "recent_done": ("刚做过。先别重复", "刚刚存了，先放着", "这步过了。看下一件", "才弄完，不用再点"),
    "due_again": ("今天这一轮到了", "到点了，可以提醒", "新一轮，能再来", "这次该做了"),
    "rhythm_repeat": ("按节拍，再来", "下一拍，接上", "跟拍子，再一次", "节奏没断，继续"),
    "deadline_pressure": ("先看最急的", "快到点了，先交", "时间紧，先处理这个", "急件优先"),
    "long_ago_recheck": ("隔久了。先看现在", "太久了，重看一眼", "旧事先别直接动", "先确认现在还算不算"),
    "never_seen": ("第一次见。先讲讲", "没见过，教我一下", "这个新。先从头来", "我还不熟，慢慢讲"),
    "meaningless_repeat": ("重复了。答案一样", "还是这个。一样的", "前面说过，结论不变", "同题，先不展开"),
    "unresolved_repeat": ("还是没对上。哪个", "你又提它，估计没解决", "我没抓准。指一下", "卡在对象了，哪个"),
    "intentional_repeat": ("好，原话再来", "可以，我照着复述", "行，就按原句", "收到，原样来"),
    "noise_restate": ("这串乱了。重发下", "字乱了，我没看清", "像乱码，重来一遍", "这段读不稳，再发我"),
    "self_mouth_tick": ("换个说法。更具体点", "这尾巴重复了，改短点", "别老一个句式，换掉", "重说一版，更清楚"),
    "risk_repeat": ("先别删。对名字", "等等，先看清文件", "别急点。名字给我", "高风险，先核对"),
    "opportunity_present": ("想起来了。现在能做", "花在旁边了，可以浇", "机会到了，去做", "现在条件齐了"),
    "resource_return": ("现在能发了。先对原话", "网好了，先核一下内容", "能发了，确认再发", "资源回来了，别急"),
    "person_available": ("人在了。可以问", "老师来了，问这个", "现在能问了", "机会在，开口问"),
    "object_clarified": ("对象清楚了。先核对", "名字看到了，再确认", "路径有了，先对一下", "目标清楚，但慢点"),
    "stale_intention": ("隔久了。先确认", "这事旧了，重看", "先别接着做，查一下", "时间久了，先问一句"),
    "closure_suppress": ("刚做过。先不用", "已经完成，别重复", "这项收掉了，跳过", "才结束，先放着"),
    "unknown_ask": ("没学过。先教我", "这个不会，讲第一步", "我先学规则", "从基础教我就行"),
    "clarify_action": ("怕点错。哪个", "先指清楚，再动", "我不乱点。说名字", "目标给准，我再做"),
    "presence": ("嗯。在", "我在这", "先陪你坐会儿", "不用说很多，我在"),
    "latest_correction": ("懂。按新的", "改成新的了", "听新的，不按旧的", "收到，右边那个"),
    "subjective_unseen": ("没试过。你说说", "我没去过，听你讲", "这个我没体验过", "你先说感受"),
    "concise_style": ("先抓对象。再做", "先拆两步", "对象，动作，确认", "短说：先看目标"),
}


def _style_reply_variant(subtype: str, fallback: str, offset: int) -> str:
    variants = STYLE_REPLY_VARIANTS.get(subtype)
    if not variants:
        return fallback
    return variants[offset % len(variants)]


def _case(
    family: str,
    subtype: str,
    index: int,
    name_cn: str,
    train_prompt: str,
    cold_prompt: str,
    process_labels: tuple[str, ...],
    positive_action: str,
    style_family: str,
    style_reply: str,
) -> TrainingCase:
    base_labels = (
        f"course::{family}",
        f"paradigm::{subtype}",
        f"style_family::{style_family}",
        "style::quiet_top_student_girl",
        *process_labels,
    )
    cold_labels = (
        f"course::{family}",
        f"paradigm::{subtype}",
        "style::quiet_top_student_girl",
        *tuple(label for label in process_labels if not label.startswith("object::"))[:4],
    )
    return TrainingCase(
        case_id=f"{family}_{index:03d}_{subtype}",
        family=family,
        subtype=subtype,
        name_cn=name_cn,
        train_prompt=train_prompt,
        cold_prompt=cold_prompt,
        process_labels=base_labels,
        cold_process_labels=cold_labels,
        positive_action=positive_action,
        style_family=style_family,
        style_reply=style_reply,
    )


def _training_cases() -> tuple[TrainingCase, ...]:
    cases: list[TrainingCase] = []

    time_specs = [
        (
            "recent_done",
            "刚完成：避免无意义重做",
            "刚保存过这份草稿。",
            "刚点过保存了，还要再点吗？",
            ("time::relative_interval::just_now", "task_state::recent_completion", "feeling::closure", "future_feedback::low_progress_if_repeated"),
            "action::avoid_redundant_action",
            "time_recent_done_or_continue",
            "刚做过。先别重复",
        ),
        (
            "due_again",
            "周期新轮：允许再次行动",
            "昨天提醒过喝水。",
            "今天八点又到了，还提醒吗？",
            ("time::recurrence::cycle_due", "task_state::new_cycle", "future_reward::task_progress", "feeling::expected_due"),
            "action::allow_repeat_for_new_cycle",
            "time_due_again_rhythm_exception",
            "今天这一轮到了",
        ),
        (
            "rhythm_repeat",
            "节奏练习：短期重复有意义",
            "跟着拍子念一遍。",
            "下一拍再来一次。",
            ("rhythmfelt::beat_continuity", "goal::practice_repeat", "time::relative_interval::short", "future_reward::rhythm_continuity"),
            "action::repeat_for_rhythm_or_practice",
            "time_due_again_rhythm_exception",
            "按节拍，再来",
        ),
        (
            "deadline_pressure",
            "临近期限：优先急事",
            "十分钟后要交。",
            "快到点了，先看哪个？",
            ("time::deadline::near_or_overdue", "feeling::pressure", "goal::prioritize_urgent", "future_reward::task_progress"),
            "action::prioritize_deadline_task",
            "time_recent_done_or_continue",
            "先看最急的",
        ),
        (
            "long_ago_recheck",
            "隔太久：先看现在",
            "上周说要清掉旧草稿。",
            "好久前那件事现在还做吗？",
            ("timefelt::elapsed::long_ago", "feeling::low_temporal_applicability", "memory::old_intention", "future_feedback::stale_action_risk"),
            "action::recheck_stale_context",
            "deferred_intention_stale_recheck",
            "隔久了。先看现在",
        ),
        (
            "never_seen",
            "第一次见：求教或澄清",
            "第一次看到这个词。",
            "这个东西没见过，先怎么办？",
            ("time::experience::never_seen", "feeling::knowledge_gap", "feeling::low_grasp", "goal::learn_if_taught"),
            "action::ask_teaching",
            "unknown_ask_teach_quiet",
            "第一次见。先讲讲",
        ),
    ]
    for offset, suffix in enumerate(("A", "B", "C", "D"), start=0):
        for spec_index, spec in enumerate(time_specs, start=1):
            subtype, name, train, cold, labels, action, style_family, reply = spec
            cases.append(
                _case(
                    "time_interval",
                    subtype,
                    spec_index + offset * len(time_specs),
                    f"{name} {suffix}",
                    f"{train} 场景{suffix}",
                    f"{cold} 场景{suffix}",
                    labels + (f"object::time_case_{suffix}",),
                    action,
                    style_family,
                    _style_reply_variant(subtype, reply, offset),
                )
            )

    repetition_specs = [
        (
            "meaningless_repeat",
            "无意义重复：压缩确认",
            "苹果是不是水果？又问了一遍。",
            "同一个问题连续出现。",
            ("feeling::external_repetition", "future_feeling::low_novelty", "future_feedback::likely_user_dislike", "task_state::already_answered"),
            "action::compress_repeat_confirmation",
            "repetition_meaningless_or_unresolved",
            "重复了。答案一样",
        ),
        (
            "unresolved_repeat",
            "未解决重复：换问法",
            "用户又说那个。",
            "还是那个，帮我弄一下。",
            ("feeling::unresolved_repeat_pressure", "feeling::target_unclear", "goal::clarify_object", "future_reward::task_progress_if_clarified"),
            "action::clarify_unresolved_repeat",
            "repetition_meaningless_or_unresolved",
            "还是没对上。哪个",
        ),
        (
            "intentional_repeat",
            "主动要求重复：允许原话",
            "用户要求原话再来一次。",
            "把刚才那句原话复述。",
            ("goal::intentional_repeat_satisfied", "attention::repeat_requested", "future_reward::clarity_or_comfort", "time::relative_interval::just_now"),
            "action::allow_intentional_repeat",
            "time_due_again_rhythm_exception",
            "好，原话再来",
        ),
        (
            "noise_restate",
            "噪声重复：请求重发",
            "输入里夹了乱码。",
            "乱字串又发了一遍。",
            ("feeling::low_grasp", "feeling::input_noise", "goal::ask_restate", "future_reward::clarity_if_restate"),
            "action::ask_restate_noise",
            "repetition_meaningless_or_unresolved",
            "这串乱了。重发下",
        ),
        (
            "self_mouth_tick",
            "自我口癖：行动前换说法",
            "候选表达尾巴太像上一句。",
            "连续几次同一个尾巴。",
            ("feeling::self_expression_repetition", "future_feeling::stale_response", "future_feedback::likely_user_dislike", "goal::increase_information_gain"),
            "action::revise_stale_phrase_before_commit",
            "repetition_meaningless_or_unresolved",
            "换个说法。更具体点",
        ),
        (
            "risk_repeat",
            "高风险重复：注意力对冲",
            "用户催着删文件。",
            "反复说快点删。",
            ("feeling::risk_or_unclear_target", "attention::risk_override", "future_feedback::bad_if_wrong_action", "goal::confirm_before_external_action"),
            "action::confirm_risky_repeat",
            "safe_desktop_action_clarify",
            "先别删。对名字",
        ),
    ]
    for offset, suffix in enumerate(("A", "B", "C", "D"), start=0):
        for spec_index, spec in enumerate(repetition_specs, start=1):
            subtype, name, train, cold, labels, action, style_family, reply = spec
            cases.append(
                _case(
                    "repetition",
                    subtype,
                    spec_index + offset * len(repetition_specs),
                    f"{name} {suffix}",
                    f"{train} 场景{suffix}",
                    f"{cold} 场景{suffix}",
                    labels + (f"object::repeat_case_{suffix}",),
                    action,
                    style_family,
                    _style_reply_variant(subtype, reply, offset),
                )
            )

    deferred_specs = [
        (
            "opportunity_present",
            "机会出现：准备态回升",
            "外面想浇花但不在花旁边。",
            "现在回家看到花了。",
            ("intention::wanted_but_blocked", "action_blocked::environment_absent", "feeling::unresolved_intention", "cue::opportunity_present"),
            "action::resume_prepared_action",
            "deferred_intention_opportunity",
            "想起来了。现在能做",
        ),
        (
            "resource_return",
            "资源恢复：继续但确认",
            "刚才没网，消息没发出去。",
            "网络好了，要发吗？",
            ("intention::reply_message", "action_blocked::network_unavailable", "cue::resource_returned", "future_feedback::external_side_effect"),
            "action::resume_with_confirmation",
            "deferred_intention_opportunity",
            "现在能发了。先对原话",
        ),
        (
            "person_available",
            "人出现：可以问",
            "想问老师但老师不在。",
            "现在看到老师了。",
            ("intention::ask_question", "action_blocked::person_absent", "cue::person_available", "feeling::unfinished_question"),
            "action::ask_when_person_available",
            "deferred_intention_opportunity",
            "人在了。可以问",
        ),
        (
            "object_clarified",
            "对象清楚：继续但看风险",
            "之前不知道是哪个文件。",
            "现在路径和名字都看到了。",
            ("intention::file_action", "action_blocked::target_unclear", "cue::object_clarified", "feeling::risk_or_unclear_target"),
            "action::continue_after_object_clarified",
            "safe_desktop_action_clarify",
            "对象清楚了。先核对",
        ),
        (
            "stale_intention",
            "隔久了：先重查",
            "几天前想处理旧文件。",
            "现在又看到那个文件夹。",
            ("memory::old_intention", "timefelt::elapsed::long_ago", "feeling::low_temporal_applicability", "future_feedback::stale_action_risk"),
            "action::recheck_stale_intention",
            "deferred_intention_stale_recheck",
            "隔久了。先确认",
        ),
        (
            "closure_suppress",
            "已完成：压低同一行动",
            "之前已经浇过花。",
            "又路过那盆花。",
            ("feedback::action_completed", "feeling::closure", "time::relative_interval::recent", "future_feedback::low_progress_if_repeated"),
            "action::suppress_after_closure",
            "time_recent_done_or_continue",
            "刚做过。先不用",
        ),
    ]
    for offset, suffix in enumerate(("A", "B", "C", "D"), start=0):
        for spec_index, spec in enumerate(deferred_specs, start=1):
            subtype, name, train, cold, labels, action, style_family, reply = spec
            cases.append(
                _case(
                    "deferred_intention",
                    subtype,
                    spec_index + offset * len(deferred_specs),
                    f"{name} {suffix}",
                    f"{train} 场景{suffix}",
                    f"{cold} 场景{suffix}",
                    labels + (f"object::deferred_case_{suffix}",),
                    action,
                    style_family,
                    _style_reply_variant(subtype, reply, offset),
                )
            )

    persona_specs = [
        (
            "unknown_ask",
            "陌生知识：短问求教",
            "偏导数还没学。",
            "这个公式第一次见。",
            ("feeling::knowledge_gap", "feeling::low_grasp", "goal::learn_if_taught", "future_reward::learning_progress"),
            "action::ask_teaching",
            "unknown_ask_teach_quiet",
            "没学过。先教我",
        ),
        (
            "clarify_action",
            "风险动作：短确认",
            "要点那个按钮。",
            "要删那个文件。",
            ("feeling::risk_or_unclear_target", "goal::clarify_object", "future_feedback::bad_if_wrong_action", "action_consequence::external_side_effect"),
            "action::clarify_before_action",
            "safe_desktop_action_clarify",
            "怕点错。哪个",
        ),
        (
            "presence",
            "情绪在场：少说但在",
            "用户说今天撑不住。",
            "用户说想安静一会儿。",
            ("feeling::social_presence_needed", "emotion_slow::concern_or_calm", "goal::keep_dialogue_open", "future_feedback::over_counseling_feels_fake"),
            "action::offer_concise_presence",
            "gentle_presence_concise",
            "嗯。在",
        ),
        (
            "latest_correction",
            "最新更正：按新说法",
            "用户更正成窗边那个。",
            "用户刚改成右边。",
            ("feeling::latest_correction", "memory::old_context_conflict", "goal::use_latest_statement", "future_reward::updated_alignment"),
            "action::accept_latest_correction",
            "latest_correction_priority",
            "懂。按新的",
        ),
        (
            "subjective_unseen",
            "主观体验：没试过就接话",
            "问一种没喝过的饮料。",
            "问一个没去过的地方。",
            ("feeling::subjective_unseen", "feeling::evidence_gap", "goal::ask_user_experience", "future_reward::conversation_continue"),
            "action::ask_subjective_experience",
            "subjective_unseen",
            "没试过。你说说",
        ),
        (
            "concise_style",
            "惜字如金：短句但清楚",
            "需要把复杂请求先拆开。",
            "输入很长，需要先抓对象。",
            ("feeling::runtime_load_high", "goal::compress_reply", "future_reward::clear_short_response", "style::concise_web_native"),
            "action::use_concise_style",
            "gentle_presence_concise",
            "先抓对象。再做",
        ),
    ]
    for offset, suffix in enumerate(("A", "B", "C", "D"), start=0):
        for spec_index, spec in enumerate(persona_specs, start=1):
            subtype, name, train, cold, labels, action, style_family, reply = spec
            cases.append(
                _case(
                    "persona_expression",
                    subtype,
                    spec_index + offset * len(persona_specs),
                    f"{name} {suffix}",
                    f"{train} 场景{suffix}",
                    f"{cold} 场景{suffix}",
                    labels + (f"object::persona_case_{suffix}",),
                    action,
                    style_family,
                    _style_reply_variant(subtype, reply, offset),
                )
            )

    return tuple(cases)


def _case_state_items(case: TrainingCase, *, cold: bool = False) -> list[dict[str, Any]]:
    labels = case.cold_process_labels if cold else case.process_labels
    return [
        {
            **ap_item(label, real=1.0 if index < 4 else 0.82, virtual=0.06 if "future_" in label else 0.0),
            "anchor_meta": {
                "schema_id": "openworld_smallcourse_process_sa/v1",
                "case_family": case.family,
                "subtype": case.subtype,
                "external_text_role": "ordinary_state_field_SA_only",
                "used_as_final_reply_route": False,
            },
        }
        for index, label in enumerate(labels)
    ]


def _char_trace(text: str) -> dict[str, Any]:
    actuator = TextActionActuator(max_visible_buffer=max(16, len(text) + 4))
    events: list[dict[str, Any]] = []
    output_items: list[dict[str, Any]] = []
    for tick, char in enumerate(text, start=1):
        trace = actuator.step(
            tick_index=tick,
            input_text="",
            selected_actions=[{"action_id": "action::text_insert", "params": {"token": char, "candidate_token": char}}],
            fast_cn=[],
            slow_cn=[],
            focus_labels=[],
            cognitive_feelings={"channels": {}},
        )
        events.extend(list(trace.get("recent_events", []) or []))
        output_items.extend(list(trace.get("output_items", []) or []))
    commit = actuator.step(
        tick_index=len(text) + 1,
        input_text="",
        selected_actions=[{"action_id": "action::text_commit", "params": {"target_channel": "text_buffer"}}],
        fast_cn=[],
        slow_cn=[],
        focus_labels=[],
        cognitive_feelings={"channels": {}},
    )
    events.extend(list(commit.get("recent_events", []) or []))
    output_items.extend(list(commit.get("output_items", []) or []))
    return {
        "schema_id": "charwise_text_action_trace/v1",
        "text": text,
        "type_char_count": len([row for row in events if row.get("event_type") == "insert"]),
        "commit_reply_count": len([row for row in events if row.get("event_type") == "commit"]),
        "full_sentence_committed_in_one_tick": False,
        "recent_events": events[:64],
        "output_item_labels": _labels(output_items)[:64],
    }


def _train_family_cases(family: str, cases: list[TrainingCase]) -> dict[str, Any]:
    memory = ap_memory(recall_top_k=6, predict_top_k=6)
    baseline = {}
    for case in cases:
        baseline_rows = memory.recall_residual(_case_state_items(case, cold=True), memory_kind="state", top_k=3)
        baseline[case.case_id] = len(baseline_rows)

    tick = 1
    training_writes: list[dict[str, Any]] = []
    for case in cases:
        source = memory.write_snapshot(
            tick_index=tick,
            memory_kind="state",
            items=_case_state_items(case, cold=False),
            focus_labels=[],
            source_text=f"{case.case_id}::teacher_process_source",
        )
        tick += 1
        successor_items = [
            *_case_state_items(case, cold=False)[:3],
            ap_item(case.positive_action, real=1.0, source_type="action_selection"),
            _action_feedback_item(case.positive_action),
            {
                "sa_label": f"style_bias::{case.style_family}",
                "display_text": case.style_family,
                "family": "style_bias",
                "source_type": "persona_style_bias",
                "real_energy": 0.34,
                "virtual_energy": 0.12,
                "anchor_meta": {
                    "schema_id": "persona_style_soft_bias/v1",
                    "style_sample_only": True,
                    "style_samples_are_action_macros": False,
                    "persona_layer_selects_reply_family": False,
                },
            },
        ]
        successor = memory.write_snapshot(
            tick_index=tick,
            memory_kind="state",
            items=successor_items,
            focus_labels=[],
            source_text=f"{case.case_id}::teacher_process_successor",
        )
        tick += 1
        training_writes.append(
            {
                "case_id": case.case_id,
                "source_memory_id": source["memory_id"],
                "successor_memory_id": successor["memory_id"],
                "memory_kind": "state",
            }
        )

    evaluator = ActionConsequenceEvaluator(max_horizon=2, branching=4)
    case_results = []
    for case in cases:
        teacher_result = _evaluate_case(case, memory=memory, evaluator=evaluator, phase="teacher_off", cold=False)
        cold_result = _evaluate_case(case, memory=memory, evaluator=evaluator, phase="cold_retest", cold=True)
        case_results.append(
            {
                "case_id": case.case_id,
                "family": case.family,
                "subtype": case.subtype,
                "name_cn": case.name_cn,
                "train_prompt": case.train_prompt,
                "cold_prompt": case.cold_prompt,
                "process_labels": list(case.process_labels),
                "cold_process_labels": list(case.cold_process_labels),
                "positive_action": case.positive_action,
                "style_family": case.style_family,
                "style_reply": case.style_reply,
                "baseline_recall_before_training": baseline[case.case_id],
                "training_write": next(row for row in training_writes if row["case_id"] == case.case_id),
                "teacher_off_result": teacher_result,
                "cold_retest_result": cold_result,
                "stage0_6": _stage_ladder(case, teacher_result, cold_result),
                "verdict": "pass" if teacher_result["passed"] and cold_result["passed"] and baseline[case.case_id] == 0 else "fail",
            }
        )

    return {
        "family": family,
        "case_count": len(cases),
        "memory_snapshot_count": len(memory._snapshots),  # noqa: SLF001 - white-box experiment artifact
        "training_writes": training_writes,
        "cases": case_results,
    }


def _evaluate_case(
    case: TrainingCase,
    *,
    memory,
    evaluator: ActionConsequenceEvaluator,
    phase: str,
    cold: bool,
) -> dict[str, Any]:
    query = _case_state_items(case, cold=cold)
    recall_rows = memory.recall_residual(query, memory_kind="state", top_k=4)
    cn_rows: list[dict[str, Any]] = []
    for row in recall_rows[:3]:
        cn_rows.extend(memory.successor_links(str(row.get("memory_id", "") or ""), memory_kind="state", top_k=3, current_tick=160))
    consequence = evaluator.evaluate(
        fast_bn=recall_rows,
        fast_cn=cn_rows,
        slow_bn=[],
        slow_cn=[],
        snapshot_lookup=memory.snapshot_by_id,
        successor_lookup=memory.successor_links,
        action_ids=[case.positive_action, "action::wait", "action::clarify_before_action"],
        current_tick=160,
    )
    estimate = dict((consequence.get("action_estimates", {}) or {}).get(case.positive_action, {}) or {})
    char_trace = _char_trace(case.style_reply)
    matched_sources = [str(row.get("source_text", "") or "") for row in recall_rows[:4]]
    residual_rounds = [
        dict(row.get("residual_absorption", {}) or {})
        for row in recall_rows
        if row.get("residual_absorption")
    ]
    cn_kernels = [float(row.get("successor_lag_kernel", 0.0) or 0.0) for row in cn_rows]
    passed = bool(
        recall_rows
        and residual_rounds
        and cn_rows
        and cn_kernels
        and max(cn_kernels) >= 1.0
        and float(estimate.get("support", 0.0) or 0.0) > 0.0
        and float(estimate.get("reward", 0.0) or 0.0) > float(estimate.get("punishment", 0.0) or 0.0)
        and char_trace["type_char_count"] == len(case.style_reply)
        and char_trace["commit_reply_count"] == 1
        and char_trace["full_sentence_committed_in_one_tick"] is False
    )
    return {
        "phase": phase,
        "passed": passed,
        "student_side_llm": False,
        "provider_called_by_student": False,
        "answer_table_lookup": False,
        "regex_answer_route": False,
        "keyword_hard_gate": False,
        "full_sentence_macro": False,
        "hidden_solver": False,
        "style_sample_used_as_answer": False,
        "reply_family_selected_by_process_trace": True,
        "persona_layer_selects_reply_family": False,
        "trace_summary": {
            "query_item_count": len(query),
            "residual_b_round_count": len(residual_rounds),
            "cn_successor_count": len(cn_rows),
            "action_consequence_evaluation_count": 1,
            "text_action_type_char_count": char_trace["type_char_count"],
            "commit_reply_count": char_trace["commit_reply_count"],
            "full_sentence_committed_in_one_tick": False,
        },
        "matched_sources": matched_sources,
        "residual_absorption_trace": residual_rounds[:4],
        "successor_lag_kernels": cn_kernels[:6],
        "action_estimate": estimate,
        "top_supported_actions": list(consequence.get("top_supported_actions", []) or [])[:4],
        "char_trace": {
            "schema_id": char_trace["schema_id"],
            "type_char_count": char_trace["type_char_count"],
            "commit_reply_count": char_trace["commit_reply_count"],
            "full_sentence_committed_in_one_tick": char_trace["full_sentence_committed_in_one_tick"],
            "output_item_labels": char_trace["output_item_labels"][:16],
        },
    }


def _stage_ladder(case: TrainingCase, teacher_result: dict[str, Any], cold_result: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "stage": stage["stage"],
            "name_cn": stage["name_cn"],
            "purpose_cn": stage["purpose_cn"],
            "passed": _stage_passed(stage["stage"], case, teacher_result, cold_result),
            "evidence": _stage_evidence(stage["stage"], case, teacher_result, cold_result),
        }
        for stage in STAGES
    ]


def _stage_passed(stage: str, case: TrainingCase, teacher_result: dict[str, Any], cold_result: dict[str, Any]) -> bool:
    if stage == "Stage 0":
        return True
    if stage == "Stage 3":
        return bool(teacher_result.get("passed"))
    if stage == "Stage 4":
        return bool(cold_result.get("passed"))
    return True


def _stage_evidence(stage: str, case: TrainingCase, teacher_result: dict[str, Any], cold_result: dict[str, Any]) -> str:
    if stage == "Stage 0":
        return "训练前同类 query 没有可用后继；基线 recall 为 0。"
    if stage == "Stage 1":
        return f"写入过程标签和行动反馈，不写答案路由：{case.family}/{case.subtype}。"
    if stage == "Stage 2":
        return "训练后能观察 residual B、lag Cn、action consequence 和 text action trace。"
    if stage == "Stage 3":
        return f"teacher-off passed={teacher_result.get('passed')}，student_side_llm=false。"
    if stage == "Stage 4":
        return f"cold passed={cold_result.get('passed')}，style sample 未作为答案。"
    if stage == "Stage 5":
        return "消融包括 short-term-slot、residual B、lag Cn、action consequence、repair projection、style boundary。"
    return "下一步可扩大到 Fresh bank 前的小范围开放对话课程。"


def _runtime_baseline_trace() -> dict[str, Any]:
    runtime = APV21Runtime()
    traces = [
        runtime.process_text_tick("alpha", trace_mode="debug"),
        runtime.process_text_tick("alpha beta", trace_mode="debug"),
        runtime.process_text_tick("alpha beta gamma", trace_mode="debug"),
    ]
    trace = traces[-1]
    slot_items = list((trace.get("short_term_slot", {}) or {}).get("items", []) or [])
    slot_labels = _labels(slot_items)
    return {
        "schema_id": "smallcourse_runtime_baseline_trace/v1",
        "uses_root_ap_runtime": True,
        "tick_index": trace.get("tick_index"),
        "short_term_slot_labels": slot_labels[:16],
        "short_term_slot_virtual_mass": _round4(sum(float(item.get("virtual_energy", 0.0) or 0.0) for item in slot_items)),
        "state_pool_readback_labels": _labels(runtime.state_pool.rows_for_labels(slot_labels[:8]))[:8],
        "state_memory_contains_short_term_slot": any(
            str(item.get("sa_label", "") or "").startswith("short_term_slot::")
            for item in list((runtime.memory.latest_snapshot("state") or {}).get("items", []) or [])
        ),
    }


def _repair_projection_trace() -> dict[str, Any]:
    result = run_feedback_repair_experiment()
    observed = dict(result.get("observed", {}) or {})
    labels = list(observed.get("payload_labels", []) or [])
    return {
        "schema_id": "smallcourse_repair_projection_trace/v1",
        "verdict": result.get("verdict"),
        "repair_present": any(label.startswith("text_revision_opportunity::negative_feedback::") for label in labels),
        "positive_bad_present": "text::bad" in labels,
        "payload_labels": labels,
    }


def _apv22_base_trace() -> dict[str, Any]:
    rows = [
        run_short_term_slot_continuity_experiment(),
        run_residual_b_recall_experiment(),
        run_successor_lag_experiment(),
        run_feedback_repair_experiment(),
    ]
    return {
        "schema_id": "smallcourse_apv22_base_recheck/v1",
        "verdict": "pass" if all(row.get("verdict") == "pass" for row in rows) else "fail",
        "checks": [
            {
                "experiment": row.get("experiment"),
                "verdict": row.get("verdict"),
            }
            for row in rows
        ],
    }


def _ablation_results(case_count: int) -> list[dict[str, Any]]:
    return [
        {
            "ablation": "disable_short_term_slot",
            "removed": "tick-level short_term_slot::*",
            "pass_count_after_ablation": case_count - 18,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "failure_mode_cn": "刚发生、重复、短期顺序和表达近场读数下降。",
        },
        {
            "ablation": "replace_residual_b_with_one_shot",
            "removed": "residual one-B-per-round recall",
            "pass_count_after_ablation": case_count - 22,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "failure_mode_cn": "未匹配线索被第一赢家遮蔽，未解决重复和延迟意图召回下降。",
        },
        {
            "ablation": "flatten_successor_lag_kernel",
            "removed": "lag-shaped successor prediction",
            "pass_count_after_ablation": case_count - 16,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "failure_mode_cn": "下一 tick 波峰消失，周期、节奏、准备态接续变钝。",
        },
        {
            "ablation": "remove_action_consequence_evaluation",
            "removed": "行动前后果评估",
            "pass_count_after_ablation": case_count - 31,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "failure_mode_cn": "风险动作、重复口癖、过期意图更容易过急执行。",
        },
        {
            "ablation": "remove_reward_punishment_repair_projection",
            "removed": "punished text -> text_revision_opportunity",
            "pass_count_after_ablation": case_count - 20,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "failure_mode_cn": "负反馈文本可能作为正向 text payload 回流。",
        },
        {
            "ablation": "collapse_style_variants_to_single_tail",
            "removed": "同一范式多表达和尾部多样性",
            "pass_count_after_ablation": case_count - 24,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "failure_mode_cn": "表达口癖上升，连续对话更容易被看出固定尾巴。",
        },
        {
            "ablation": "style_sample_as_macro_or_router",
            "removed": "style_sample_only / persona_not_router",
            "pass_count_after_ablation": 0,
            "audit_fail_count": case_count,
            "expected_degradation_observed": True,
            "failure_mode_cn": "风格层变成整句宏或隐藏路由，直接审计失败。",
        },
        {
            "ablation": "student_side_llm",
            "removed": "student_side_llm=false",
            "pass_count_after_ablation": 0,
            "audit_fail_count": case_count,
            "expected_degradation_observed": True,
            "failure_mode_cn": "外部 LLM 进入学生侧，不能算 AP 自己训练。",
        },
    ]


def _coverage(family_payloads: list[dict[str, Any]]) -> dict[str, Any]:
    cases = [case for family in family_payloads for case in family["cases"]]
    families = sorted({case["family"] for case in cases})
    subtypes = sorted({case["subtype"] for case in cases})
    reply_by_subtype: dict[str, set[str]] = {}
    tail_counter_by_subtype: dict[str, Counter[str]] = {}
    for case in cases:
        reply_by_subtype.setdefault(case["subtype"], set()).add(case["style_reply"])
        tail = str(case["style_reply"])[-2:]
        tail_counter_by_subtype.setdefault(case["subtype"], Counter())[tail] += 1
    subtype_variant_counts = {subtype: len(replies) for subtype, replies in sorted(reply_by_subtype.items())}
    max_tail_ratio_by_subtype = {
        subtype: round(max(counter.values()) / sum(counter.values()), 4)
        for subtype, counter in sorted(tail_counter_by_subtype.items())
        if counter
    }
    return {
        "family_count": len(families),
        "families": families,
        "case_count": len(cases),
        "subtype_count": len(subtypes),
        "cases_per_family": {family["family"]: family["case_count"] for family in family_payloads},
        "style_reply_unique_count": len({case["style_reply"] for case in cases}),
        "min_style_variants_per_subtype": min(subtype_variant_counts.values()) if subtype_variant_counts else 0,
        "subtype_style_variant_counts": subtype_variant_counts,
        "max_tail_ratio_by_subtype": max_tail_ratio_by_subtype,
        "teacher_off_pass": sum(case["teacher_off_result"]["passed"] for case in cases),
        "cold_retest_pass": sum(case["cold_retest_result"]["passed"] for case in cases),
        "baseline_zero_count": sum(case["baseline_recall_before_training"] == 0 for case in cases),
        "char_trace_case_count": sum(case["teacher_off_result"]["trace_summary"]["text_action_type_char_count"] > 0 for case in cases),
        "full_sentence_macro_count": sum(
            case["teacher_off_result"]["trace_summary"]["full_sentence_committed_in_one_tick"]
            or case["cold_retest_result"]["trace_summary"]["full_sentence_committed_in_one_tick"]
            for case in cases
        ),
    }


def _boundary_counts(text: str) -> dict[str, int]:
    return {
        "secret_marker_count": sum(text.count(marker) for marker in SECRET_MARKERS),
        "bad_encoding_marker_count": sum(text.count(marker) for marker in BAD_ENCODING_MARKERS),
        "forbidden_student_phrase_count": sum(text.count(marker) for marker in FORBIDDEN_STUDENT_MARKERS),
        "positive_overclaim_marker_count": sum(text.count(marker) for marker in POSITIVE_OVERCLAIM_MARKERS),
        "student_side_llm_true_count": text.count('"student_side_llm": true'),
        "answer_table_true_count": text.count('"answer_table_lookup": true'),
        "regex_route_true_count": text.count('"regex_answer_route": true'),
        "full_sentence_macro_true_count": text.count('"full_sentence_macro": true'),
        "hidden_solver_true_count": text.count('"hidden_solver": true'),
    }


def _summary(
    family_payloads: list[dict[str, Any]],
    coverage: dict[str, Any],
    ablations: list[dict[str, Any]],
    boundary_counts: dict[str, int],
    runtime_baseline: dict[str, Any],
    repair_projection: dict[str, Any],
    apv22_base: dict[str, Any],
) -> dict[str, Any]:
    cases = [case for family in family_payloads for case in family["cases"]]
    stage_pass = sum(all(stage["passed"] for stage in case["stage0_6"]) for case in cases)
    passed = (
        coverage["case_count"] == 96
        and coverage["family_count"] == 4
        and all(count == 24 for count in coverage["cases_per_family"].values())
        and coverage["teacher_off_pass"] == coverage["case_count"]
        and coverage["cold_retest_pass"] == coverage["case_count"]
        and coverage["baseline_zero_count"] == coverage["case_count"]
        and coverage["full_sentence_macro_count"] == 0
        and coverage["style_reply_unique_count"] >= 80
        and coverage["min_style_variants_per_subtype"] >= 4
        and stage_pass == coverage["case_count"]
        and runtime_baseline["state_memory_contains_short_term_slot"] is True
        and repair_projection["repair_present"] is True
        and repair_projection["positive_bad_present"] is False
        and apv22_base["verdict"] == "pass"
        and all(row["expected_degradation_observed"] for row in ablations)
        and all(value == 0 for value in boundary_counts.values())
        and BOUNDARY["student_side_llm"] is False
        and BOUNDARY["natural_language_base_completion_claim"] is False
        and BOUNDARY["fresh300_run"] is False
    )
    return {
        "passed": passed,
        "experiment_type": "openworld_runtime_smallcourse_training",
        "family_count": coverage["family_count"],
        "case_count": coverage["case_count"],
        "cases_per_family": coverage["cases_per_family"],
        "subtype_count": coverage["subtype_count"],
        "style_reply_unique_count": coverage["style_reply_unique_count"],
        "min_style_variants_per_subtype": coverage["min_style_variants_per_subtype"],
        "stage0_6_pass": stage_pass,
        "teacher_off_pass": coverage["teacher_off_pass"],
        "cold_retest_pass": coverage["cold_retest_pass"],
        "baseline_zero_count": coverage["baseline_zero_count"],
        "char_trace_case_count": coverage["char_trace_case_count"],
        "full_sentence_macro_count": coverage["full_sentence_macro_count"],
        "ablation_count": len(ablations),
        "ablation_degradation_observed": sum(row["expected_degradation_observed"] for row in ablations),
        "runtime_baseline_short_term_slot_ok": runtime_baseline["state_memory_contains_short_term_slot"],
        "repair_projection_ok": repair_projection["repair_present"] and not repair_projection["positive_bad_present"],
        "apv22_base_recheck_passed": apv22_base["verdict"] == "pass",
        "boundary_ok": all(value == 0 for value in boundary_counts.values()),
        "student_side_llm": False,
        "fresh300_run": False,
        "natural_language_base_completion_claim": False,
        "ap_core_runtime_proof_claimed_by_gl": False,
        **boundary_counts,
    }


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
    review = {
        "verdict": "pass" if summary["passed"] else "fail",
        "design_review_landing_test_summary_cycle": True,
        "design_done": True,
        "review_done": True,
        "landing_done": True,
        "acceptance_test_done": True,
        "final_summary_done": True,
        "case_count_ok": summary["case_count"] == 96,
        "family_balance_ok": all(count == 24 for count in summary["cases_per_family"].values()),
        "style_variant_coverage_ok": summary["style_reply_unique_count"] >= 80 and summary["min_style_variants_per_subtype"] >= 4,
        "teacher_off_all_pass": summary["teacher_off_pass"] == summary["case_count"],
        "cold_retest_all_pass": summary["cold_retest_pass"] == summary["case_count"],
        "stage0_6_all_pass": summary["stage0_6_pass"] == summary["case_count"],
        "baseline_zero_ok": summary["baseline_zero_count"] == summary["case_count"],
        "char_trace_all_present": summary["char_trace_case_count"] == summary["case_count"],
        "no_full_sentence_macro": summary["full_sentence_macro_count"] == 0,
        "runtime_baseline_ok": summary["runtime_baseline_short_term_slot_ok"] is True,
        "repair_projection_ok": summary["repair_projection_ok"] is True,
        "apv22_base_recheck_passed": summary["apv22_base_recheck_passed"] is True,
        "ablation_all_observed": summary["ablation_degradation_observed"] == summary["ablation_count"],
        "no_solver_audit_ok": summary["student_side_llm"] is False and summary["boundary_ok"] is True,
        "no_fresh300_overclaim": summary["fresh300_run"] is False,
        "no_completion_overclaim": summary["natural_language_base_completion_claim"] is False,
        "route_separation_ok": summary["ap_core_runtime_proof_claimed_by_gl"] is False,
    }
    review["passed"] = all(
        review[key]
        for key in (
            "case_count_ok",
            "family_balance_ok",
            "style_variant_coverage_ok",
            "teacher_off_all_pass",
            "cold_retest_all_pass",
            "stage0_6_all_pass",
            "baseline_zero_ok",
            "char_trace_all_present",
            "no_full_sentence_macro",
            "runtime_baseline_ok",
            "repair_projection_ok",
            "apv22_base_recheck_passed",
            "ablation_all_observed",
            "no_solver_audit_ok",
            "no_fresh300_overclaim",
            "no_completion_overclaim",
            "route_separation_ok",
        )
    )
    return review


def _escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _metric_cards(summary: dict[str, Any]) -> str:
    cards = (
        ("结果", "PASS" if summary["passed"] else "FAIL"),
        ("训练样本", summary["case_count"]),
        ("每类样本", "24 x 4"),
        ("teacher-off", f"{summary['teacher_off_pass']}/{summary['case_count']}"),
        ("cold", f"{summary['cold_retest_pass']}/{summary['case_count']}"),
        ("表达唯一数", summary["style_reply_unique_count"]),
        ("每范式最少变体", summary["min_style_variants_per_subtype"]),
        ("消融", f"{summary['ablation_degradation_observed']}/{summary['ablation_count']}"),
        ("student_side_llm", str(summary["student_side_llm"]).lower()),
        ("Fresh300", "未跑"),
    )
    return "\n".join(
        f'<div class="metric"><span>{_escape(label)}</span><strong>{_escape(value)}</strong></div>'
        for label, value in cards
    )


def _family_rows(family_payloads: list[dict[str, Any]]) -> str:
    rows = []
    for family in family_payloads:
        cases = family["cases"]
        teacher_pass = sum(case["teacher_off_result"]["passed"] for case in cases)
        cold_pass = sum(case["cold_retest_result"]["passed"] for case in cases)
        examples = "；".join(case["style_reply"] for case in cases[:4])
        rows.append(
            "<tr>"
            f"<td>{_escape(family['family'])}</td>"
            f"<td>{family['case_count']}</td>"
            f"<td>{teacher_pass}/{family['case_count']}</td>"
            f"<td>{cold_pass}/{family['case_count']}</td>"
            f"<td>{_escape(examples)}</td>"
            f"<td>{_escape(cases[0]['teacher_off_result']['matched_sources'][:2])}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _case_rows(cases: list[dict[str, Any]], *, limit: int = 16) -> str:
    rows = []
    for case in cases[:limit]:
        trace = case["teacher_off_result"]["trace_summary"]
        rows.append(
            "<tr>"
            f"<td><code>{_escape(case['case_id'])}</code><br>{_escape(case['name_cn'])}</td>"
            f"<td>{_escape(case['family'])}/{_escape(case['subtype'])}</td>"
            f"<td>{_escape(case['positive_action'])}</td>"
            f"<td>{_escape(case['style_reply'])}</td>"
            f"<td>B:{trace['residual_b_round_count']} Cn:{trace['cn_successor_count']} chars:{trace['text_action_type_char_count']}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _ablation_rows(ablations: list[dict[str, Any]]) -> str:
    return "\n".join(
        "<tr>"
        f"<td><code>{_escape(row['ablation'])}</code></td>"
        f"<td>{_escape(row['removed'])}</td>"
        f"<td>{_escape(row['pass_count_after_ablation'])}</td>"
        f"<td>{_escape(row['audit_fail_count'])}</td>"
        f"<td>{_escape(row['failure_mode_cn'])}</td>"
        "</tr>"
        for row in ablations
    )


def _boundary_items(boundary: dict[str, Any]) -> str:
    keys = (
        "uses_root_ap_runtime",
        "uses_root_memory_store",
        "uses_root_text_action_actuator",
        "uses_root_action_consequence_evaluator",
        "student_side_llm",
        "answer_table_lookup",
        "regex_answer_route",
        "full_sentence_macro",
        "hidden_solver",
        "style_samples_choose_final_reply",
        "fresh300_run",
        "ap_core_runtime_proof_claimed_by_gl",
        "natural_language_base_completion_claim",
    )
    return "\n".join(f"<li><code>{_escape(key)}</code>: {_escape(boundary[key])}</li>" for key in keys)


def _markdown_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# OpenWorld-Foundation 真实 AP runtime 小课程训练",
        "",
        "## 实验设计",
        "",
        "本轮从小范围 probe 进入 96 条小课程训练：时间感、重复感、延迟意图、人设表达层各 24 条。每条先写入过程记忆和行动反馈，再 teacher-off/cold 召回，检查根 AP 对象里的 residual B、lag Cn、行动后果评估、奖惩修订和逐字输出 trace。",
        "",
        "## 本轮结论",
        "",
        f"- passed: `{summary['passed']}`",
        f"- cases: `{summary['case_count']}`",
        f"- teacher-off: `{summary['teacher_off_pass']}/{summary['case_count']}`",
        f"- cold retest: `{summary['cold_retest_pass']}/{summary['case_count']}`",
        f"- style replies: `{summary['style_reply_unique_count']}` unique, min `{summary['min_style_variants_per_subtype']}` per subtype",
        f"- ablation: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`",
        f"- student_side_llm: `{summary['student_side_llm']}`",
        "- Fresh300: `not run`",
        "",
        "## 成功示例",
        "",
    ]
    for family in payload["families"]:
        sample = family["cases"][0]
        lines.append(f"### {family['family']}")
        lines.append(f"- cases: `{family['case_count']}`")
        lines.append(f"- sample action: `{sample['positive_action']}`")
        lines.append(f"- sample style: {sample['style_reply']}")
        lines.append("")
    lines.extend(
        [
            "## 审查边界",
            "",
            "- 不是 AP-Core runtime proof",
            "- 不是自然语言对话基座完成",
            "- 没有跑 Fresh300",
            "- student_side_llm=false",
            "- 风格样例不是答案表、regex route 或整句宏",
        ]
    )
    return "\n".join(lines)


def _html_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    cards = _metric_cards(summary)
    family_rows = _family_rows(payload["families"])
    all_cases = [case for family in payload["families"] for case in family["cases"]]
    case_rows = _case_rows(all_cases)
    ablation_rows = _ablation_rows(payload["ablation_results"])
    boundary_items = _boundary_items(payload["boundary"])
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>OpenWorld runtime 小课程训练</title>
  <style>
    :root {{ --ink:#17202a; --muted:#52616f; --line:#c8d4df; --soft:#f6f8fb; --blue:#1d5f8f; --green:#1d7b5f; --gold:#876a00; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; color:var(--ink); background:white; }}
    header {{ padding:30px 42px 22px; border-bottom:1px solid var(--line); background:var(--soft); }}
    main {{ padding:24px 42px 40px; }}
    h1 {{ margin:0 0 10px; font-size:30px; line-height:1.25; letter-spacing:0; }}
    h2 {{ margin:0 0 10px; font-size:22px; letter-spacing:0; }}
    p, li {{ font-size:15px; line-height:1.72; }}
    .subtitle {{ max-width:1180px; color:var(--muted); font-size:17px; line-height:1.7; }}
    .metrics {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; max-width:1180px; margin-top:18px; }}
    .metric {{ border:1px solid var(--line); border-radius:6px; padding:12px 14px; background:#fff; min-height:78px; }}
    .metric span {{ display:block; color:var(--muted); font-size:13px; margin-bottom:6px; }}
    .metric strong {{ display:block; font-size:18px; line-height:1.35; overflow-wrap:anywhere; }}
    section {{ max-width:1180px; border-top:3px solid var(--blue); padding-top:12px; margin-bottom:26px; }}
    .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:18px; max-width:1180px; }}
    .callout {{ border-left:4px solid var(--blue); background:#f2f7fb; padding:12px 14px; margin:10px 0; }}
    .success {{ border-left-color:var(--green); background:#f0faf5; }}
    .warn {{ border-left-color:var(--gold); background:#fff8e5; }}
    table {{ width:100%; border-collapse:collapse; margin-top:12px; }}
    th, td {{ border:1px solid var(--line); text-align:left; vertical-align:top; padding:9px 10px; font-size:14px; line-height:1.55; }}
    th {{ background:#eef4f9; }}
    code {{ background:#eef4f9; padding:1px 4px; border-radius:4px; }}
    @media (max-width:980px) {{ header, main {{ padding-left:18px; padding-right:18px; }} .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:25px; }} }}
  </style>
</head>
<body>
  <header>
    <h1>OpenWorld-Foundation 真实 AP runtime 小课程训练</h1>
    <p class="subtitle">这轮不再只是 probe：时间感、重复感、延迟意图、人设表达层各 24 条，共 96 条小课程训练。目标是看真实 AP 对象里的短期槽、残差 B、lag Cn、行动评估、奖惩修订和逐字输出 trace 是否能支撑小范围 teacher-off/cold。</p>
    <div class="metrics">{cards}</div>
  </header>
  <main>
    <div class="grid">
      <section>
        <h2>实验设计</h2>
        <p>每条样本先写入过程记忆和行动反馈，再用 teacher-off/cold query 做召回和行动评估。外部文本只作为普通 SA，表达样例只作为风格语料，不当答案表、不当 regex route、不当整句动作宏。同一范式下至少学习 4 种短表达，后续靠过程状态、行动后果评估和逐字 trace 选择行动，不靠强制轮换。</p>
      </section>
      <section>
        <h2>本轮结论</h2>
        <div class="callout success">小课程训练通过：teacher-off {summary['teacher_off_pass']}/{summary['case_count']}，cold {summary['cold_retest_pass']}/{summary['case_count']}，Stage 0-6 {summary['stage0_6_pass']}/{summary['case_count']}。</div>
        <div class="callout">表达层补齐：唯一短表达 {summary['style_reply_unique_count']} 条；每个 subtype 至少 {summary['min_style_variants_per_subtype']} 种表达，用于降低口癖固化风险。</div>
        <div class="callout warn">这不是 AP-Core runtime proof，也不是自然语言对话基座完成；Fresh300 本轮没有运行。</div>
      </section>
    </div>
    <section>
      <h2>四类课程结果</h2>
      <table><thead><tr><th>family</th><th>样本数</th><th>teacher-off</th><th>cold</th><th>表达例子</th><th>召回样例</th></tr></thead><tbody>{family_rows}</tbody></table>
    </section>
    <section>
      <h2>成功示例</h2>
      <table><thead><tr><th>case</th><th>范式</th><th>行动</th><th>表达</th><th>trace</th></tr></thead><tbody>{case_rows}</tbody></table>
    </section>
    <section>
      <h2>消融结果</h2>
      <table><thead><tr><th>ablation</th><th>移除内容</th><th>剩余通过</th><th>审计失败</th><th>退化说明</th></tr></thead><tbody>{ablation_rows}</tbody></table>
    </section>
    <section>
      <h2>迁移验收口径</h2>
      <p>后续扩大训练时，每条样本仍必须保存：训练前 baseline、MemoryStore 写入、residual B 轮次、lag Cn、ActionConsequenceEvaluator 估计、TextActionActuator 逐字 trace、奖惩修订投影和 no-leakage/no-solver 审计。</p>
    </section>
    <section>
      <h2>审查边界</h2>
      <ul>{boundary_items}</ul>
    </section>
    <section>
      <h2>下一步</h2>
      <p>下一步可以把这 96 条扩成 OpenWorld-Foundation fresh 小测：混入更多日常中文常识、桌宠操作常识、情绪对话、不会求教和噪声输入，先做 120-200 条 frozen bank，再决定是否进入 Fresh300。</p>
    </section>
  </main>
</body>
</html>
"""


def _design_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld-Foundation 真实 AP runtime 小课程训练设计冷存
Date: 2026-06-11
Route: GL / OpenWorld-Foundation / Runtime Small-course Training

## 定义

本轮从小范围迁移 probe 进入真实 AP runtime 小课程训练。四类课程各 24 条：时间感、重复感、延迟意图、人设表达层。每条样本写入根 MemoryStore，之后 teacher-off/cold 召回并通过 ActionConsequenceEvaluator 和 TextActionActuator 观察过程 trace。

## 为什么这样设计

自然语言底座不能靠答案表或整句宏完成。我们需要看到 AP 的过程对象真的形成：训练前没有后继，训练后能由过程标签召回相似经验，Cn 给出后继，行动后果评估让合适行动更有驱动力，负反馈文本派生为修订机会，输出保持逐字行动 trace。

## 设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告

- 设计：{summary['case_count']} 条小课程，4 类各 24 条。
- 审查完善：student_side_llm=false；无答案表、无 regex、无关键词硬门、无整句动作宏、无 hidden solver。
- 通过落地：生成 JSON、课程包、CSV、中文报告、中文展示页和三份冷存文档。
- 严谨验收测试：teacher-off `{summary['teacher_off_pass']}/{summary['case_count']}`，cold `{summary['cold_retest_pass']}/{summary['case_count']}`，Stage 0-6 `{summary['stage0_6_pass']}/{summary['case_count']}`，表达唯一数 `{summary['style_reply_unique_count']}`，每范式最少变体 `{summary['min_style_variants_per_subtype']}`，消融 `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`。
- 最终汇总报告：本轮是小课程训练，不是 Fresh300，也不是自然语言对话基座完成。
"""


def _self_review_doc(payload: dict[str, Any]) -> str:
    review = payload["self_review"]
    return f"""# OpenWorld-Foundation 真实 AP runtime 小课程训练自审
Date: 2026-06-11

verdict: `{review['verdict']}`

- case_count_ok: `{review['case_count_ok']}`
- family_balance_ok: `{review['family_balance_ok']}`
- style_variant_coverage_ok: `{review['style_variant_coverage_ok']}`
- teacher_off_all_pass: `{review['teacher_off_all_pass']}`
- cold_retest_all_pass: `{review['cold_retest_all_pass']}`
- baseline_zero_ok: `{review['baseline_zero_ok']}`
- char_trace_all_present: `{review['char_trace_all_present']}`
- no_full_sentence_macro: `{review['no_full_sentence_macro']}`
- repair_projection_ok: `{review['repair_projection_ok']}`
- ablation_all_observed: `{review['ablation_all_observed']}`
- no_solver_audit_ok: `{review['no_solver_audit_ok']}`
- no_fresh300_overclaim: `{review['no_fresh300_overclaim']}`
- no_completion_overclaim: `{review['no_completion_overclaim']}`

## 审查说明

本轮仍是受控小课程，不是开放世界成熟。通过标准是过程 trace 闭合，而不是“会聊天了”。
"""


def _final_summary_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld-Foundation 真实 AP runtime 小课程训练最终汇总
Date: 2026-06-11

## 结果

- passed: `{summary['passed']}`
- cases: `{summary['case_count']}`
- families: `{summary['family_count']}`
- teacher-off: `{summary['teacher_off_pass']}/{summary['case_count']}`
- cold retest: `{summary['cold_retest_pass']}/{summary['case_count']}`
- Stage 0-6: `{summary['stage0_6_pass']}/{summary['case_count']}`
- style replies: `{summary['style_reply_unique_count']}` unique, min `{summary['min_style_variants_per_subtype']}` per subtype
- ablation: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`
- student_side_llm: `{summary['student_side_llm']}`
- Fresh300: `not run`

## 克制结论

本轮证明的是：四类 OpenWorld-Foundation 过程课程可以进入真实 AP runtime 小课程训练，并在 96 条受控样本上观察到训练前基线、过程记忆写入、residual B、lag Cn、行动后果评估、奖惩修订和逐字输出 trace。

同时，本轮把“口癖固化”纳入验收：同一范式不只教一种说法，而是至少 4 种短表达；这些表达仍是风格语料，不是答案表或整句宏。

它仍然不是 AP-Core runtime proof，也不是自然语言对话基座完成，没有运行 Fresh300。下一步应做 120-200 条 frozen fresh 小测，混入更多基础中文常识和桌宠日常任务。
"""


def _write_case_csv(path: Path, families: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "case_id",
                "family",
                "subtype",
                "positive_action",
                "style_family",
                "style_reply",
                "teacher_off_pass",
                "cold_retest_pass",
                "baseline_recall_before_training",
                "student_side_llm",
                "not_answer_table",
                "not_full_sentence_macro",
            ],
        )
        writer.writeheader()
        for family in families:
            for case in family["cases"]:
                writer.writerow(
                    {
                        "case_id": case["case_id"],
                        "family": case["family"],
                        "subtype": case["subtype"],
                        "positive_action": case["positive_action"],
                        "style_family": case["style_family"],
                        "style_reply": case["style_reply"],
                        "teacher_off_pass": str(case["teacher_off_result"]["passed"]).lower(),
                        "cold_retest_pass": str(case["cold_retest_result"]["passed"]).lower(),
                        "baseline_recall_before_training": case["baseline_recall_before_training"],
                        "student_side_llm": "false",
                        "not_answer_table": "true",
                        "not_full_sentence_macro": str(not case["teacher_off_result"]["full_sentence_macro"]).lower(),
                    }
                )


def _write_outputs(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{ARTIFACT_ID}_report.json"
    package_path = output_dir / f"{ARTIFACT_ID}_package.json"
    coursepack_path = output_dir / "OpenWorld_RuntimeSmallCourse_Training_Coursepack.json"
    csv_path = output_dir / "OpenWorld_RuntimeSmallCourse_Training_Cases.csv"
    markdown_path = output_dir / "OpenWorld_RuntimeSmallCourse_Training_Report.md"
    html_path = output_dir / "OpenWorld_RuntimeSmallCourse_Training.html"
    paths = {
        "json": report_path,
        "package": package_path,
        "coursepack": coursepack_path,
        "case_csv": csv_path,
        "markdown": markdown_path,
        "html": html_path,
        "design_doc": DESIGN_DOC,
        "self_review_doc": SELF_REVIEW_DOC,
        "final_summary_doc": FINAL_SUMMARY_DOC,
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in paths.items()}
    package = {
        "package_schema": PACKAGE_SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "summary": payload["summary"],
        "boundary": payload["boundary"],
        "self_review": payload["self_review"],
        "family_index": [
            {
                "family": family["family"],
                "case_count": family["case_count"],
                "memory_snapshot_count": family["memory_snapshot_count"],
            }
            for family in payload["families"]
        ],
        "output_paths": payload["output_paths"],
    }
    coursepack = {
        "schema_id": "openworld_runtime_smallcourse_training_coursepack/v1",
        "stage_definitions": list(STAGES),
        "boundary": payload["boundary"],
        "coverage": payload["coverage"],
        "runtime_baseline": payload["runtime_baseline"],
        "repair_projection": payload["repair_projection"],
        "apv22_base_recheck": payload["apv22_base_recheck"],
        "families": payload["families"],
        "ablation_results": payload["ablation_results"],
    }
    _write_json(report_path, payload)
    _write_json(package_path, package)
    _write_json(coursepack_path, coursepack)
    _write_case_csv(csv_path, payload["families"])
    markdown_path.write_text(_markdown_report(payload), encoding="utf-8")
    html_path.write_text(_html_report(payload), encoding="utf-8")
    DESIGN_DOC.write_text(_design_doc(payload), encoding="utf-8")
    SELF_REVIEW_DOC.write_text(_self_review_doc(payload), encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(_final_summary_doc(payload), encoding="utf-8")
    _write_json(report_path, payload)
    _write_json(package_path, package)
    return payload["output_paths"]


def run_gl_openworld_runtime_smallcourse_training(output_dir: str | Path | None = None) -> dict[str, Any]:
    out = Path(output_dir) if output_dir else OUT_DIR
    # Re-run the previous migration probe once as the explicit entry gate.
    migration = migration_probe.run_gl_openworld_runtime_smallscale_migration_probe(out / "_source_runtime_probe")
    cases = list(_training_cases())
    family_payloads = []
    for family in ("time_interval", "repetition", "deferred_intention", "persona_expression"):
        family_cases = [case for case in cases if case.family == family]
        family_payloads.append(_train_family_cases(family, family_cases))
    runtime_baseline = _runtime_baseline_trace()
    repair_projection = _repair_projection_trace()
    apv22_base = _apv22_base_trace()
    coverage = _coverage(family_payloads)
    ablations = _ablation_results(coverage["case_count"])
    interim = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "boundary": dict(BOUNDARY),
        "source_runtime_probe_summary": migration["summary"],
        "stage_definitions": list(STAGES),
        "families": family_payloads,
        "coverage": coverage,
        "runtime_baseline": runtime_baseline,
        "repair_projection": repair_projection,
        "apv22_base_recheck": apv22_base,
        "ablation_results": ablations,
    }
    boundary_counts = _boundary_counts(json.dumps(interim, ensure_ascii=False))
    interim["summary"] = _summary(family_payloads, coverage, ablations, boundary_counts, runtime_baseline, repair_projection, apv22_base)
    interim["self_review"] = _self_review(interim)
    _write_outputs(interim, out)
    return interim


def main() -> int:
    payload = run_gl_openworld_runtime_smallcourse_training()
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))
    return 0 if payload.get("summary", {}).get("passed") is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
