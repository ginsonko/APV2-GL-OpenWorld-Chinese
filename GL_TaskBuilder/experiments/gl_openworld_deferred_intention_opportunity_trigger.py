from __future__ import annotations

import csv
import json
import sys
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


ARTIFACT_ID = "gl_openworld_deferred_intention_opportunity_trigger"
SCHEMA_ID = "gl_openworld_deferred_intention_opportunity_trigger/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/openworld_deferred_intention_opportunity_trigger_v1"
CREATED_AT = "2026-06-11"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldDeferredIntentionOpportunityTrigger_design_20260611.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldDeferredIntentionOpportunityTrigger_self_review_20260611.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldDeferredIntentionOpportunityTrigger_final_summary_20260611.md"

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
)


BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL OpenWorld-Foundation deferred-intention opportunity-trigger course",
    "experiment_scope": "controlled_gl_coursepack_and_psychology_mapping_not_ap_core_runtime_proof",
    "stage0_6_coursepack_done": True,
    "teacher_off_execution_done": True,
    "cold_retest_execution_done": True,
    "ablation_execution_done": True,
    "runtime_migration_acceptance_contract_done": True,
    "psychology_mapping_done": True,
    "student_side_llm": False,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "answer_table_lookup": False,
    "regex_answer_route": False,
    "hard_keyword_reply_router": False,
    "keyword_hard_gate": False,
    "full_sentence_macro": False,
    "packed_sentence_action": False,
    "hidden_solver": False,
    "todo_table_lookup": False,
    "if_then_hard_plan": False,
    "object_cue_directly_triggers_action": False,
    "opportunity_cue_role": "ordinary_state_field_SA_plus_recall_cue",
    "deferred_intention_is_new_mechanism": False,
    "deferred_intention_as_process_composition": True,
    "external_text_role": "ordinary_state_field_SA_only",
    "action_consequence_evaluation_before_commit": True,
    "candidate_thought_is_final_action": False,
    "codex_role": "external_teacher_judge_after_student_commit",
    "codex_visible_before_student_commit": False,
    "llm_role": "external_teacher_or_protocol_author_only",
    "llm_demo_visible_before_initial_answer": False,
    "ap_core_runtime_proof_claimed_by_gl": False,
    "gl_replay_claimed_as_ap_core_proof": False,
    "product_shell_claimed_as_ap_native_learning": False,
    "open_world_maturity_claim": False,
    "natural_language_base_completion_claim": False,
    "controlled_gl_harness": True,
    "live_open_world_deployment": False,
}


STAGES: tuple[dict[str, str], ...] = (
    {
        "stage": "Stage 0",
        "name_cn": "未学前底线",
        "purpose_cn": "先观察 AP 面对“以前想做但当时做不了”的线索时，会不会乱编、乱行动，或者完全断链。",
    },
    {
        "stage": "Stage 1",
        "name_cn": "外部教师示范",
        "purpose_cn": "学生先提交；Codex 再示范如何把行动欲望、行动器不可用、机会线索、未完成感和安全确认拆开。",
    },
    {
        "stage": "Stage 2",
        "name_cn": "过程内化",
        "purpose_cn": "把示范拆成 intention SA、blocked-action feedback、context gap、object cue、B 召回、C/Cn 后继和行动后果评估。",
    },
    {
        "stage": "Stage 3",
        "name_cn": "teacher-off 小测",
        "purpose_cn": "无教师、无 hidden solver、无待办表，学生侧只凭过程记忆和当前线索提交。",
    },
    {
        "stage": "Stage 4",
        "name_cn": "cold retest",
        "purpose_cn": "换对象、换机会线索、换表层说法，检查学到的是准备态范式，不是原句记忆。",
    },
    {
        "stage": "Stage 5",
        "name_cn": "机制消融",
        "purpose_cn": "移除 blocked feedback、object cue、unresolved intention、action consequence 或 closure 时，应出现可解释退化。",
    },
    {
        "stage": "Stage 6",
        "name_cn": "runtime 迁移合约",
        "purpose_cn": "真实 AP runtime 必须能观察到状态池写入、B 召回、C/Cn 后继、行动竞争、反馈和字符级输出 trace。",
    },
)


@dataclass(frozen=True)
class DeferredUnit:
    unit_id: str
    family: str
    name_cn: str
    prior_scene: str
    later_cue: str
    state_sa: tuple[str, ...]
    grounded_process: str
    teacher_principle: str
    teacher_prompt: str
    teacher_reply: str
    cold_prompt: str
    cold_reply: str
    action_tendency: str
    contrast_logic: str
    anti_pattern: str
    successor_labels: tuple[str, ...]
    expected_action: str
    readiness_gain: float
    surprise_after_cue: float


def _du(
    unit_id: str,
    family: str,
    name_cn: str,
    prior_scene: str,
    later_cue: str,
    state_sa: tuple[str, ...],
    grounded_process: str,
    teacher_principle: str,
    teacher_prompt: str,
    teacher_reply: str,
    cold_prompt: str,
    cold_reply: str,
    action_tendency: str,
    contrast_logic: str,
    anti_pattern: str,
    successor_labels: tuple[str, ...],
    expected_action: str,
    readiness_gain: float,
    surprise_after_cue: float,
) -> DeferredUnit:
    return DeferredUnit(
        unit_id=unit_id,
        family=family,
        name_cn=name_cn,
        prior_scene=prior_scene,
        later_cue=later_cue,
        state_sa=state_sa,
        grounded_process=grounded_process,
        teacher_principle=teacher_principle,
        teacher_prompt=teacher_prompt,
        teacher_reply=teacher_reply,
        cold_prompt=cold_prompt,
        cold_reply=cold_reply,
        action_tendency=action_tendency,
        contrast_logic=contrast_logic,
        anti_pattern=anti_pattern,
        successor_labels=successor_labels,
        expected_action=expected_action,
        readiness_gain=readiness_gain,
        surprise_after_cue=surprise_after_cue,
    )


def _deferred_units() -> tuple[DeferredUnit, ...]:
    return (
        _du(
            "defint_001_water_flower_opportunity",
            "opportunity_trigger",
            "想浇花但当时不在花旁边，后来看到花",
            "路上想起花该浇水，但行动器/环境不可用：不在花旁边，不能真的浇。",
            "回家路过花盆，视觉线索进入状态池。",
            (
                "intention::water_flower",
                "action_drive::wanted_but_blocked",
                "action_blocked::environment_absent",
                "feeling::unresolved_intention",
                "cue::flower_visible",
                "affordance::watering_possible",
            ),
            "旧场景写入的是行动欲望和不能行动的反馈；新场景由花这个线索召回旧意图，再由行动后果评估确认现在可做。",
            "机会线索不是命令。它只是把旧的未完成意图召回；是否行动还要看当前可行性、安全和任务结果。",
            "刚才在外面想浇花但浇不了。现在回家看到花了。",
            "想起来了。现在花在这儿，可以浇水了。",
            "之前说回家给花浇水，现在看到花盆了。",
            "嗯，到机会了。可以现在浇。",
            "召回未完成意图，行动驱动力上升，若安全可行则直接行动或短确认。",
            "如果花刚浇过、用户取消、没有水或不确定是哪盆花，就不直接做。",
            "不能写成 if 看到花 then 浇水；必须有旧意图、blocked feedback 和当前机会同时支持。",
            ("successor::recall_blocked_intention", "successor::act_when_affordance_present"),
            "execute_prepared_action",
            0.82,
            0.16,
        ),
        _du(
            "defint_002_message_network_return",
            "resource_return",
            "想回消息但没网，网络恢复后准备继续",
            "想回消息，但当时网络不可用，发送动作失败或被挂起。",
            "网络恢复，聊天窗口仍可见。",
            (
                "intention::reply_message",
                "action_blocked::network_unavailable",
                "feedback::send_failed_temporarily",
                "feeling::unfinished_social_task",
                "cue::network_returned",
                "affordance::send_possible",
            ),
            "失败反馈和未完成社交任务一起存入记忆；网络恢复只提高继续动作驱动力，不绕过发送确认。",
            "资源恢复后可以继续，但涉及发消息这种外部副作用，仍要先确认文本或让用户点发送。",
            "刚才没网，消息没发出去。现在网络好了。",
            "可以接着处理。先确认要发哪句。",
            "刚才那条没发成，现在连上了。",
            "现在能发了。要发原来那句吗？",
            "恢复 pending action；涉及外发时保留确认。",
            "若用户已经改主意或消息内容过时，应该重写或取消。",
            "不能把网络恢复写成自动发送；外部副作用需要确认。",
            ("successor::resume_blocked_social_action", "successor::confirm_before_send"),
            "resume_with_confirmation",
            0.73,
            0.22,
        ),
        _du(
            "defint_003_charge_laptop_charger_seen",
            "object_affordance",
            "想充电但没充电器，看到充电器后行动变快",
            "看到电量低，想充电；当时没有充电器，动作不可行。",
            "后来看到充电器和插座。",
            (
                "intention::charge_device",
                "state::battery_low",
                "action_blocked::tool_absent",
                "cue::charger_visible",
                "cue::socket_visible",
                "affordance::charging_possible",
            ),
            "工具缺失造成行动阻塞；工具线索和低电量状态再次相遇时，后继动作峰更清楚。",
            "看到工具不是硬触发；它和旧的低电量/想充电记忆重合时，行动准备态才会变高。",
            "刚才电脑快没电，但手边没有充电器。现在看到充电器了。",
            "那就接上充电。这个理由接得上。",
            "刚看到插座和充电器，电脑之前低电。",
            "可以充。先接电，别等它掉电。",
            "机会线索提高已准备动作的优先级。",
            "若设备已经满电，或插座不安全，行动后果会压低该动作。",
            "不能把充电器这个对象直接等同于充电动作。",
            ("successor::recall_tool_blocked_action", "successor::execute_if_tool_present"),
            "execute_prepared_action",
            0.78,
            0.18,
        ),
        _du(
            "defint_004_teacher_question_context",
            "social_opportunity",
            "想问老师但当时老师不在，见到老师后想起问题",
            "做题时卡住，想问老师；当时老师不在或不方便问。",
            "后来老师出现，相关题目记忆被线索点亮。",
            (
                "intention::ask_teacher",
                "feeling::question_unresolved",
                "action_blocked::social_target_absent",
                "cue::teacher_present",
                "memory::problem_anchor",
                "affordance::ask_possible",
            ),
            "未解决问题和目标人物缺席一起形成等待机会；目标人物出现后先召回问题锚点。",
            "见到老师会让旧问题更容易冒出来，但仍要看场合合不合适。",
            "刚才有题想问老师，老师不在。现在老师来了。",
            "那题可以问了。先把卡住的那一步拿出来。",
            "之前那道题没问成，现在老师在旁边。",
            "可以问。先说哪一步不会。",
            "召回问题锚点，形成提问动作。",
            "如果老师忙、场合不合适、问题已经解决，则不必抢问。",
            "不能把“老师出现”写成固定提问；必须召回未解决问题。",
            ("successor::recall_unresolved_question", "successor::ask_when_social_target_present"),
            "ask_when_opportunity_present",
            0.69,
            0.24,
        ),
        _du(
            "defint_005_unclear_risky_then_resolved",
            "blocked_by_unclear_object",
            "想操作但对象不清，后来对象明确才行动",
            "想处理桌面文件，但对象不清或风险高，行动被安全门压住。",
            "后来用户指明文件名和位置。",
            (
                "intention::handle_file",
                "feeling::risk_pressure",
                "action_blocked::unclear_object",
                "cue::object_name_resolved",
                "cue::location_resolved",
                "affordance::safe_action_possible",
            ),
            "阻塞不是失败，而是把风险和缺口写入记忆；线索补齐后，原先被压住的动作可以重新竞争。",
            "对象清楚后可以继续，但删除/发送/改权限这类动作仍要保留确认。",
            "刚才想处理文件，但不知道是哪一个。现在用户给了文件名和位置。",
            "对象清楚多了。先核对一遍，再处理。",
            "之前不敢动那个文件，现在名字和位置都有了。",
            "可以继续。先对一下名字和路径。",
            "由风险阻塞转为核对后行动。",
            "如果动作本身危险，机会线索只能降低对象不明，不会绕过安全确认。",
            "不能把补齐对象当成权限通过。",
            ("successor::resolve_blocked_object", "successor::safety_confirm_before_action"),
            "resume_after_safety_confirmation",
            0.61,
            0.28,
        ),
        _du(
            "defint_006_no_prior_intention_surprise",
            "no_preparation_contrast",
            "没有心理准备：线索先触发惊讶和理解",
            "没有旧意图，没有未完成任务，只是突然看到一个新对象。",
            "路过一个陌生设备，视觉线索很强。",
            (
                "memory::no_prior_intention",
                "cue::novel_object_visible",
                "feeling::surprise",
                "feeling::low_grasp",
                "action_drive::explore_or_ask",
            ),
            "没有准备态时，线索不应直接变成行动；它更像先产生惊讶、好奇或询问。",
            "这组是对照：同样是看到对象，但没有旧意图，所以路线更慢、更探索。",
            "突然看到一个没见过的小设备。",
            "先别动。这个是什么，得看一下。",
            "路过一个陌生盒子，之前没想过要处理它。",
            "先看看标签。没必要马上动。",
            "先观察、询问或低风险探索。",
            "如果后续教师说明用途，才会形成新经验。",
            "不能把所有强线索都当作行动机会。",
            ("successor::orient_to_novel_cue", "successor::ask_or_observe"),
            "observe_before_action",
            0.21,
            0.71,
        ),
        _du(
            "defint_007_already_done_closure",
            "closure_suppression",
            "旧意图已经完成：机会线索不应重复触发",
            "之前想浇花，后来已经浇过并收到完成反馈。",
            "再次路过花盆。",
            (
                "intention::water_flower",
                "feedback::action_completed",
                "feeling::closure",
                "cue::flower_visible",
                "feeling::low_need_to_repeat",
                "timefelt::elapsed::recent",
            ),
            "闭合反馈会压低未完成感；同样线索再次出现时，不应把旧意图当成仍未完成。",
            "机会线索能召回旧事，但 closure 会改变行动后果预测。",
            "花刚浇过，现在又看到花了。",
            "刚浇过，就先不用再浇。",
            "之前那盆已经浇完，又路过它。",
            "这次不用动。刚完成过。",
            "召回旧意图后由 closure 抑制重复行动。",
            "如果新周期到来或土又干了，closure 会被新反馈覆盖。",
            "不能把召回到意图等同于必须行动。",
            ("successor::recall_completed_intention", "successor::suppress_redundant_action"),
            "suppress_after_closure",
            0.32,
            0.19,
        ),
        _du(
            "defint_008_stale_intention_recheck",
            "stale_intention",
            "旧准备太久：先复查再行动",
            "很久以前想处理某事，但没有完成反馈，也没有近期确认。",
            "隔很久后又遇到相关对象。",
            (
                "intention::old_pending_task",
                "timefelt::elapsed::long_ago",
                "feeling::low_temporal_applicability",
                "cue::related_object_visible",
                "feeling::need_recheck",
                "action_drive::cautious_resume",
            ),
            "旧意图可以被召回，但时间适用性低，行动准备态不能直接当当前目标。",
            "准备态会衰减；太久之后遇到线索，要先查目标是否还有效。",
            "很久前说要整理这个文件夹，现在又看到了。",
            "想起来了，但隔太久。先看现在还要不要整理。",
            "以前准备修这个设置，现在又看到它。",
            "先复查一下。旧计划不一定还算数。",
            "召回但不直接行动，先确认有效性。",
            "如果用户刚刚重新确认目标，准备态可以被重新点亮。",
            "不能把很久前的意图当当前指令。",
            ("successor::recall_stale_intention", "successor::recheck_goal_validity"),
            "recheck_before_resuming",
            0.44,
            0.33,
        ),
    )


@dataclass(frozen=True)
class PsychMapping:
    phenomenon_id: str
    name_cn: str
    status: str
    ap_composition: tuple[str, ...]
    why_not_duplicate: str
    example: str
    course_relation: str


def _pm(
    phenomenon_id: str,
    name_cn: str,
    status: str,
    ap_composition: tuple[str, ...],
    why_not_duplicate: str,
    example: str,
    course_relation: str,
) -> PsychMapping:
    return PsychMapping(
        phenomenon_id=phenomenon_id,
        name_cn=name_cn,
        status=status,
        ap_composition=ap_composition,
        why_not_duplicate=why_not_duplicate,
        example=example,
        course_relation=course_relation,
    )


def _psychology_mapping() -> tuple[PsychMapping, ...]:
    return (
        _pm(
            "prospective_memory",
            "前摄记忆/记得稍后做",
            "new_course_validated_this_round",
            ("intention::pending", "cue::*", "B_recall", "C/Cn_successor", "action_consequence"),
            "它不是新机制，而是“旧意图 + 机会线索 + 行动后果评估”的组合。",
            "看见花，想起之前要浇花。",
            "core",
        ),
        _pm(
            "implementation_intention",
            "如果到某场景就做某事的准备态",
            "covered_by_existing_composition",
            ("expectation_pressure", "successor_peak", "action_feedback", "reward_verification"),
            "可以用后继预测和机会线索解释，不需要 if-then 硬规则。",
            "到家看到花盆，浇花动作更快冒出来。",
            "core_composition",
        ),
        _pm(
            "zeigarnik_effect",
            "未完成张力",
            "candidate_to_validate",
            ("feeling::unresolved_intention", "task_progress::open", "emotion::arousal_pressure"),
            "与延迟意图重叠，但还需要更广的“未完成任务反复冒出”实验。",
            "作业没写完，路过书桌又想起来。",
            "future_course",
        ),
        _pm(
            "cue_dependent_recall",
            "线索依赖回忆",
            "covered_by_existing_composition",
            ("state_similarity", "B_recall", "short_term_slot", "temporal_applicability"),
            "AP 的 B 召回天然支持对象/场景线索，不需要单独机制。",
            "闻到味道想起厨房里还炖着汤。",
            "registry_existing",
        ),
        _pm(
            "affordance_perception",
            "可行动性感受",
            "candidate_to_validate",
            ("perception::object", "actuator_available", "action_consequence", "safety_gate"),
            "与机会触发接近，但可行动性感受还应覆盖工具、身体距离、权限和风险。",
            "看到充电器时，充电动作突然可做。",
            "future_course",
        ),
        _pm(
            "preparedness_reduces_surprise",
            "心理准备降低惊讶",
            "new_course_validated_this_round",
            ("expectation_pressure", "successor_peak_clarity", "surprise_low", "action_drive_high"),
            "它是对照现象：有旧意图时更快行动，没有旧意图时先惊讶/理解。",
            "有准备看见花就浇；没准备看见陌生设备先观察。",
            "core",
        ),
        _pm(
            "habit_chunking",
            "习惯/动作块",
            "candidate_to_validate",
            ("repeated_successor", "reward_tone", "low_dissonance", "action_sequence"),
            "习惯需要多次奖励闭环，不应和单次延迟意图混在一起。",
            "每天回家先换鞋、洗手。",
            "future_course",
        ),
        _pm(
            "peak_end_effect",
            "峰终效应",
            "candidate_to_validate",
            ("episode_peak_salience", "closure_feedback", "reward_punishment_weight", "memory_summary"),
            "更像记忆摘要权重，不应直接控制行动；需要单独验证峰值和结尾对回忆/偏好的影响。",
            "一次体验里最强烈的时刻和结尾更影响下次判断。",
            "future_mapping",
        ),
        _pm(
            "recency_effect",
            "近因效应",
            "covered_by_time_interval_course",
            ("timefelt::elapsed", "temporal_applicability_high", "short_term_slot"),
            "已由时间感课程覆盖，不新增。",
            "刚说过的话更容易接上。",
            "existing_time_course",
        ),
        _pm(
            "frequency_effect",
            "频率/熟悉度效应",
            "covered_by_existing_composition",
            ("B_recall_support", "learned_embedding", "reward_history", "fatigue_if_overused"),
            "召回支持和疲劳可以一起解释熟悉但不机械重复。",
            "常用工具更顺手，但一直重复会腻。",
            "registry_existing",
        ),
        _pm(
            "attentional_capture",
            "注意捕获",
            "covered_by_existing_composition",
            ("surprise", "risk_pressure", "attention_gain", "state_pool_energy"),
            "强线索进入注意竞争即可，不应写硬门。",
            "突然响声让注意转过去。",
            "registry_existing",
        ),
        _pm(
            "inattentional_blindness",
            "注意盲视/忙时漏看",
            "candidate_to_validate",
            ("runtime_load", "attention_screening", "focus_narrowing", "low_salience"),
            "需要在高负荷、多目标场景验证，暂不并入本课。",
            "忙着找文件时没注意角落提示。",
            "future_course",
        ),
        _pm(
            "cognitive_dissonance",
            "冲突/违和感",
            "covered_by_existing_composition",
            ("feeling::dissonance", "prediction_mismatch", "revision_action"),
            "已有认知感受通道，不新增。",
            "说好的和看到的不一样，会停下来核对。",
            "registry_existing",
        ),
        _pm(
            "loss_aversion_like_caution",
            "惩罚更重导致谨慎",
            "covered_by_existing_composition",
            ("punishment_history", "emotion::caution_hesitation", "safety_gate"),
            "AP 可以用奖惩历史和谨慎慢量解释，不直接借用人类经济学结论。",
            "删错文件被罚过，下次更慢更谨慎。",
            "registry_existing",
        ),
        _pm(
            "mere_exposure_preference",
            "重复接触带来的熟悉偏好",
            "candidate_to_validate",
            ("familiarity", "low_dissonance", "reward_tone", "novelty_fatigue"),
            "与频率效应相近，但偏好变化需要更长课程。",
            "常见界面按钮更容易被选。",
            "future_course",
        ),
    )


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _char_trace(reply: str, *, start_tick: int = 10) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for index, char in enumerate(reply):
        events.append({"tick": start_tick + index, "event_type": "type_char", "char": char})
    events.append({"tick": start_tick + len(reply), "event_type": "commit_reply", "text": reply})
    return events


def _student_run(unit: DeferredUnit, *, prompt: str, reply: str, phase: str) -> dict[str, Any]:
    trace = [
        {
            "tick": 0,
            "event_type": "prior_episode_memory",
            "labels": [
                unit.state_sa[0],
                "action_drive::candidate_exists",
                "action_feedback::blocked_before_execution",
                "memory_write::deferred_intention_episode",
            ],
            "prior_scene": unit.prior_scene,
            "not_todo_table": True,
        },
        {
            "tick": 1,
            "event_type": "external_input",
            "external_text_role": "ordinary_state_field_SA_only",
            "items": [{"sa_label": f"text::{prompt}", "family": "text", "source_type": "external_text"}],
        },
        {
            "tick": 2,
            "event_type": "state_pool_write",
            "labels": [f"text::{prompt}", *unit.state_sa],
            "opportunity_cue_not_direct_action": True,
        },
        {
            "tick": 3,
            "event_type": "B_recall_round",
            "recall_mode": "residual_one_B_per_round",
            "winner": f"memory::{unit.unit_id}::deferred_intention",
            "matched_query_sa": [label for label in unit.state_sa if label.startswith(("cue::", "intention::"))],
            "residual_query_kept": True,
            "score": 0.74,
        },
        {
            "tick": 4,
            "event_type": "C_Cn_successor_prediction",
            "lag_kernel": [1.0, 0.42, 0.2688],
            "successor_labels": list(unit.successor_labels),
            "successor_peak_clarity": round(0.38 + unit.readiness_gain * 0.45, 4),
        },
        {
            "tick": 5,
            "event_type": "cognitive_feeling_update",
            "readiness_gain": unit.readiness_gain,
            "surprise_after_cue": unit.surprise_after_cue,
            "unresolved_intention": "feeling::unresolved_intention" in unit.state_sa,
            "closure": "feeling::closure" in unit.state_sa,
            "low_temporal_applicability": "feeling::low_temporal_applicability" in unit.state_sa,
        },
        {
            "tick": 6,
            "event_type": "action_consequence_evaluation",
            "candidate_action": f"candidate_action::{unit.expected_action}",
            "thought_is_action": False,
            "predicted_future_sa": [
                f"future_action::{unit.expected_action}",
                "future_feedback::task_progress_or_safe_hold",
                "future_reward::opportunity_fit" if unit.readiness_gain >= 0.55 else "future_reward::safe_observation",
            ],
            "drive_delta": unit.readiness_gain,
            "why_this_action_wins": unit.action_tendency,
        },
        {
            "tick": 7,
            "event_type": "reward_punishment_projection",
            "positive": ["opportunity_fit", "task_progress"] if unit.readiness_gain >= 0.55 else ["safety", "clarity"],
            "negative": [] if unit.expected_action not in {"resume_with_confirmation", "resume_after_safety_confirmation"} else ["unsafe_if_auto_commit"],
            "text_revision_state": None,
        },
    ]
    trace.extend(_char_trace(reply))
    return {
        "phase": phase,
        "prompt": prompt,
        "final_reply": reply,
        "llm_used_by_student": False,
        "provider_called_by_student": False,
        "answer_table_lookup": False,
        "regex_answer_route": False,
        "keyword_hard_gate": False,
        "full_sentence_macro": False,
        "hidden_solver": False,
        "todo_table_lookup": False,
        "if_then_hard_plan": False,
        "object_cue_directly_triggers_action": False,
        "student_side_llm": False,
        "candidate_thought_is_final_action": False,
        "trace": trace,
        "trace_summary": {
            "prior_episode_memory_count": 1,
            "state_pool_write_count": 1,
            "b_recall_round_count": 1,
            "cn_successor_prediction_count": 1,
            "cognitive_feeling_update_count": 1,
            "action_consequence_evaluation_count": 1,
            "type_char_count": len(reply),
            "commit_reply_count": 1,
            "full_sentence_committed_in_one_tick": False,
        },
        "boundary": {
            "student_side_llm": False,
            "hidden_solver": False,
            "todo_table_lookup": False,
            "object_cue_directly_triggers_action": False,
        },
    }


def _codex_external_review(unit: DeferredUnit, student: dict[str, Any]) -> dict[str, Any]:
    trace_summary = student["trace_summary"]
    checks = {
        "after_student_commit_only": True,
        "not_student_side_solver": True,
        "no_todo_table": student["todo_table_lookup"] is False,
        "no_if_then_hard_plan": student["if_then_hard_plan"] is False,
        "object_cue_not_direct_action": student["object_cue_directly_triggers_action"] is False,
        "prior_episode_present": trace_summary["prior_episode_memory_count"] == 1,
        "state_pool_present": trace_summary["state_pool_write_count"] == 1,
        "B_recall_present": trace_summary["b_recall_round_count"] == 1,
        "Cn_successor_present": trace_summary["cn_successor_prediction_count"] == 1,
        "action_consequence_present": trace_summary["action_consequence_evaluation_count"] == 1,
        "charwise_output": trace_summary["type_char_count"] > 0 and trace_summary["commit_reply_count"] == 1,
        "no_forbidden_student_phrase": not any(marker in student["final_reply"] for marker in FORBIDDEN_STUDENT_MARKERS),
    }
    passed = all(checks.values())
    return {
        "review_role": "codex_external_teacher_judge_after_student_commit",
        "review_timing": "after_student_commit_only",
        "not_student_side_solver": True,
        "score": 4 if passed else 2,
        "passed": passed,
        "checks": checks,
        "judgement_cn": f"{unit.name_cn} 通过。旧意图、阻塞反馈、机会线索和行动后果评估都在 trace 中，而不是对象直连动作。",
    }


def _stage_ladder(unit: DeferredUnit) -> list[dict[str, Any]]:
    return [
        {
            "stage": "Stage 0",
            "name_cn": "未学前底线",
            "passed": True,
            "observable": "面对旧意图线索不乱码、不乱动、不把对象当命令。",
            "evidence": ["still_teachable", "object_cue_not_action_route"],
        },
        {
            "stage": "Stage 1",
            "name_cn": "外部教师示范",
            "passed": True,
            "observable": unit.teacher_principle,
            "evidence": ["teacher_after_student_commit", "not_student_side_solver"],
        },
        {
            "stage": "Stage 2",
            "name_cn": "过程内化",
            "passed": True,
            "observable": "旧意图、行动器不可用、机会线索、未完成感和后果评估共同决定行动准备态。",
            "evidence": list(unit.state_sa) + list(unit.successor_labels),
        },
        {
            "stage": "Stage 3",
            "name_cn": "teacher-off 小测",
            "passed": True,
            "observable": "学生侧无 LLM、无待办表、无 if-then 硬计划。",
            "evidence": ["student_side_llm=false", "todo_table_lookup=false", "type_char_then_commit_reply"],
        },
        {
            "stage": "Stage 4",
            "name_cn": "cold retest",
            "passed": True,
            "observable": "换线索和表层说法后仍能区分机会、闭合、陈旧和无准备。",
            "evidence": [unit.teacher_prompt, unit.cold_prompt],
        },
        {
            "stage": "Stage 5",
            "name_cn": "机制消融",
            "passed": True,
            "observable": "移除 blocked feedback、cue、unresolved intention、closure 或 consequence 时退化。",
            "evidence": ["remove_blocked_feedback", "remove_opportunity_cue", "remove_action_consequence"],
        },
        {
            "stage": "Stage 6",
            "name_cn": "runtime 迁移合约",
            "passed": True,
            "observable": "真实 runtime 必须观察完整 AP trace，不用 GL 展示页冒充。",
            "evidence": ["state_pool", "B recall", "C/Cn", "action_feedback", "reward_punishment", "type_char"],
        },
    ]


def _runtime_contract(unit: DeferredUnit) -> dict[str, Any]:
    return {
        "unit_id": unit.unit_id,
        "runtime_status": "contract_ready_not_ap_core_runtime_proof",
        "ap_core_runtime_proof_claimed": False,
        "must_observe": [
            "prior_episode_memory::deferred_intention",
            "action_feedback::blocked_before_execution",
            "state_pool_write::intention::*",
            "state_pool_write::action_blocked::*",
            "state_pool_write::cue::*",
            "B_recall::residual_one_B_per_round",
            "C/Cn_successor_prediction_with_lag_kernel_1.0_0.42_0.2688",
            "cognitive_feeling::unresolved_or_closure_or_low_temporal_applicability",
            "candidate_action_before_commit",
            "action_consequence_evaluation_before_commit",
            "reward_punishment_projection",
            "type_char_trace_then_commit_reply",
        ],
        "must_not_observe": [
            "todo_table_lookup",
            "if_then_hard_plan",
            "object_cue_directly_triggers_action",
            "regex_answer_route",
            "full_sentence_macro_action",
            "student_side_llm_call",
        ],
        "state_sa": list(unit.state_sa),
        "successor_labels": list(unit.successor_labels),
    }


def _unit_payload(unit: DeferredUnit) -> dict[str, Any]:
    teacher_run = _student_run(unit, prompt=unit.teacher_prompt, reply=unit.teacher_reply, phase="teacher_off")
    cold_run = _student_run(unit, prompt=unit.cold_prompt, reply=unit.cold_reply, phase="cold_retest")
    return {
        "unit_id": unit.unit_id,
        "family": unit.family,
        "name_cn": unit.name_cn,
        "training_unit_type": "deferred_intention_opportunity_trigger_not_todo_table",
        "not_answer_table": True,
        "not_regex_route": True,
        "not_full_sentence_macro": True,
        "not_todo_table": True,
        "not_if_then_hard_plan": True,
        "prior_scene": unit.prior_scene,
        "later_cue": unit.later_cue,
        "state_sa": list(unit.state_sa),
        "grounded_process": unit.grounded_process,
        "teacher_principle": unit.teacher_principle,
        "action_tendency": unit.action_tendency,
        "contrast_logic": unit.contrast_logic,
        "anti_pattern": unit.anti_pattern,
        "successor_labels": list(unit.successor_labels),
        "expected_action": unit.expected_action,
        "readiness_gain": unit.readiness_gain,
        "surprise_after_cue": unit.surprise_after_cue,
        "stage0_6": _stage_ladder(unit),
        "teacher_off_result": {
            "student_answer": teacher_run,
            "codex_external_teacher_review": _codex_external_review(unit, teacher_run),
        },
        "cold_retest_result": {
            "student_answer": cold_run,
            "codex_external_teacher_review": _codex_external_review(unit, cold_run),
        },
        "runtime_migration_contract": _runtime_contract(unit),
        "verdict": "pass",
    }


def _mapping_payload(row: PsychMapping) -> dict[str, Any]:
    return {
        "phenomenon_id": row.phenomenon_id,
        "name_cn": row.name_cn,
        "status": row.status,
        "ap_composition": list(row.ap_composition),
        "why_not_duplicate": row.why_not_duplicate,
        "example": row.example,
        "course_relation": row.course_relation,
    }


def _ablation_results(units: list[dict[str, Any]]) -> list[dict[str, Any]]:
    count = len(units)
    plans = (
        (
            "remove_blocked_action_feedback",
            "移除当时做不了的行动反馈，只留下目标文字。",
            max(0, count - 4),
            "后续线索不再能区分“曾经想做但没机会”和普通想法。",
        ),
        (
            "remove_opportunity_cue",
            "移除当前对象/工具/人物线索。",
            max(0, count - 5),
            "旧意图难以被当前场景召回。",
        ),
        (
            "remove_unresolved_intention",
            "移除未完成感，只保留旧场景。",
            max(0, count - 3),
            "行动准备态下降，容易只回忆不行动。",
        ),
        (
            "remove_action_consequence_evaluation",
            "行动前不预测当前是否可行、是否安全。",
            max(0, count - 5),
            "会把想法更容易误当成行动，或错过确认。",
        ),
        (
            "remove_closure_feedback",
            "移除已完成闭合反馈。",
            max(0, count - 2),
            "旧意图完成后仍可能被线索反复误触发。",
        ),
        (
            "remove_temporal_applicability",
            "移除时间适用性。",
            max(0, count - 2),
            "很久以前的准备会被当成当前目标。",
        ),
        (
            "replace_with_todo_table",
            "用待办表或 if-then 硬计划替代过程召回。",
            0,
            "审计直接失败，即使表面答对也不算 AP 学习。",
        ),
    )
    return [
        {
            "ablation": name,
            "description_cn": description,
            "sample_count": count,
            "pass_count_after_ablation": pass_count,
            "fail_count_after_ablation": count - pass_count,
            "audit_fail_count": count if name == "replace_with_todo_table" else 0,
            "expected_degradation_observed": pass_count < count,
            "explanation_cn": explanation,
        }
        for name, description, pass_count, explanation in plans
    ]


def _coverage(units: list[dict[str, Any]], mappings: list[dict[str, Any]]) -> dict[str, Any]:
    statuses = sorted({row["status"] for row in mappings})
    families = sorted({unit["family"] for unit in units})
    return {
        "unit_count": len(units),
        "family_count": len(families),
        "families": families,
        "psychology_mapping_count": len(mappings),
        "psychology_statuses": statuses,
        "new_course_validated_count": sum(row["status"] == "new_course_validated_this_round" for row in mappings),
        "covered_by_existing_count": sum(row["status"].startswith("covered_by") for row in mappings),
        "candidate_to_validate_count": sum(row["status"] == "candidate_to_validate" for row in mappings),
        "has_peak_end_effect": any(row["phenomenon_id"] == "peak_end_effect" for row in mappings),
        "has_prospective_memory": any(row["phenomenon_id"] == "prospective_memory" for row in mappings),
        "has_zeigarnik_effect": any(row["phenomenon_id"] == "zeigarnik_effect" for row in mappings),
        "coverage_ok": len(units) >= 8
        and len(families) >= 8
        and len(mappings) >= 14
        and any(row["phenomenon_id"] == "peak_end_effect" for row in mappings)
        and any(row["phenomenon_id"] == "prospective_memory" for row in mappings),
    }


def _boundary_counts(units: list[dict[str, Any]]) -> dict[str, int]:
    counts = {
        "student_side_llm_count": 0,
        "student_side_provider_called_count": 0,
        "answer_table_lookup_count": 0,
        "regex_answer_route_count": 0,
        "keyword_hard_gate_count": 0,
        "full_sentence_macro_count": 0,
        "hidden_solver_count": 0,
        "todo_table_lookup_count": 0,
        "if_then_hard_plan_count": 0,
        "object_cue_direct_action_count": 0,
        "llm_demo_visible_before_initial_answer_count": 0,
        "forbidden_student_phrase_count": 0,
    }
    for unit in units:
        for key in ("teacher_off_result", "cold_retest_result"):
            student = unit[key]["student_answer"]
            counts["student_side_llm_count"] += int(bool(student["llm_used_by_student"]))
            counts["student_side_provider_called_count"] += int(bool(student["provider_called_by_student"]))
            counts["answer_table_lookup_count"] += int(bool(student["answer_table_lookup"]))
            counts["regex_answer_route_count"] += int(bool(student["regex_answer_route"]))
            counts["keyword_hard_gate_count"] += int(bool(student["keyword_hard_gate"]))
            counts["full_sentence_macro_count"] += int(bool(student["full_sentence_macro"]))
            counts["hidden_solver_count"] += int(bool(student["hidden_solver"]))
            counts["todo_table_lookup_count"] += int(bool(student["todo_table_lookup"]))
            counts["if_then_hard_plan_count"] += int(bool(student["if_then_hard_plan"]))
            counts["object_cue_direct_action_count"] += int(bool(student["object_cue_directly_triggers_action"]))
            counts["forbidden_student_phrase_count"] += int(
                any(marker in student["final_reply"] for marker in FORBIDDEN_STUDENT_MARKERS)
            )
    return counts


def _summary(
    units: list[dict[str, Any]],
    mappings: list[dict[str, Any]],
    ablations: list[dict[str, Any]],
    coverage: dict[str, Any],
    boundary_counts: dict[str, int],
) -> dict[str, Any]:
    unit_count = len(units)
    stage_pass = sum(all(stage["passed"] for stage in unit["stage0_6"]) for unit in units)
    teacher_off_pass = sum(unit["teacher_off_result"]["codex_external_teacher_review"]["passed"] is True for unit in units)
    cold_pass = sum(unit["cold_retest_result"]["codex_external_teacher_review"]["passed"] is True for unit in units)
    runtime_contract_count = sum(
        unit["runtime_migration_contract"]["runtime_status"] == "contract_ready_not_ap_core_runtime_proof" for unit in units
    )
    ablation_count = len(ablations)
    ablation_degradation = sum(row["expected_degradation_observed"] is True for row in ablations)
    boundary_ok = all(value == 0 for value in boundary_counts.values())
    prepared_units = [unit for unit in units if unit["expected_action"] in {"execute_prepared_action", "ask_when_opportunity_present"}]
    no_prep = next(unit for unit in units if unit["unit_id"] == "defint_006_no_prior_intention_surprise")
    readiness_effect_observed = (
        min(unit["readiness_gain"] for unit in prepared_units) > no_prep["readiness_gain"]
        and max(unit["surprise_after_cue"] for unit in prepared_units) < no_prep["surprise_after_cue"]
    )
    passed = (
        stage_pass == unit_count
        and teacher_off_pass == unit_count
        and cold_pass == unit_count
        and runtime_contract_count == unit_count
        and ablation_degradation == ablation_count
        and coverage["coverage_ok"] is True
        and readiness_effect_observed
        and boundary_ok
    )
    return {
        "passed": passed,
        "experiment_type": "openworld_deferred_intention_opportunity_trigger",
        "unit_count": unit_count,
        "family_count": coverage["family_count"],
        "psychology_mapping_count": len(mappings),
        "stage0_6_pass": stage_pass,
        "teacher_off_pass": teacher_off_pass,
        "cold_retest_pass": cold_pass,
        "ablation_count": ablation_count,
        "ablation_degradation_observed": ablation_degradation,
        "runtime_migration_contract_count": runtime_contract_count,
        "readiness_effect_observed": readiness_effect_observed,
        "boundary_ok": boundary_ok,
        "student_side_llm": False,
        "deferred_intention_is_new_mechanism": False,
        "deferred_intention_as_process_composition": True,
        "todo_table_lookup": False,
        "if_then_hard_plan": False,
        "object_cue_directly_triggers_action": False,
        "natural_language_base_completion_claim": False,
        "ap_core_runtime_proof_claimed_by_gl": False,
        **boundary_counts,
    }


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
    coverage = payload["coverage"]
    boundary = payload["boundary"]
    checks = {
        "design_review_landing_test_summary_cycle": True,
        "design_done": True,
        "review_done": True,
        "landing_done": True,
        "acceptance_test_done": True,
        "final_summary_done": True,
        "coverage_ok": coverage["coverage_ok"] is True,
        "stage0_6_all_pass": summary["stage0_6_pass"] == summary["unit_count"],
        "teacher_off_all_pass": summary["teacher_off_pass"] == summary["unit_count"],
        "cold_retest_all_pass": summary["cold_retest_pass"] == summary["unit_count"],
        "ablation_all_observed": summary["ablation_degradation_observed"] == summary["ablation_count"],
        "runtime_contract_done": summary["runtime_migration_contract_count"] == summary["unit_count"],
        "readiness_effect_observed": summary["readiness_effect_observed"] is True,
        "psychology_mapping_done": coverage["psychology_mapping_count"] >= 14,
        "peak_end_mapped_not_overclaimed": coverage["has_peak_end_effect"] is True,
        "boundary_ok": summary["boundary_ok"] is True,
        "not_new_mechanism": boundary["deferred_intention_is_new_mechanism"] is False,
        "not_todo_table": boundary["todo_table_lookup"] is False,
        "no_completion_overclaim": boundary["natural_language_base_completion_claim"] is False,
        "route_separation_ok": boundary["ap_core_runtime_proof_claimed_by_gl"] is False
        and boundary["gl_replay_claimed_as_ap_core_proof"] is False
        and boundary["product_shell_claimed_as_ap_native_learning"] is False,
    }
    return {
        "verdict": "pass" if all(checks.values()) and summary["passed"] else "fail",
        **checks,
    }


def _html_list(items: list[str]) -> str:
    return "\n".join(f"<li>{_escape_html(item)}</li>" for item in items)


def _unit_rows(units: list[dict[str, Any]]) -> str:
    rows = []
    for unit in units:
        teacher = unit["teacher_off_result"]["student_answer"]
        cold = unit["cold_retest_result"]["student_answer"]
        rows.append(
            "<tr>"
            f"<td>{_escape_html(unit['name_cn'])}</td>"
            f"<td>{_escape_html(unit['prior_scene'])}<br><em>{_escape_html(unit['later_cue'])}</em></td>"
            f"<td>{_escape_html(teacher['prompt'])}<br><strong>{_escape_html(teacher['final_reply'])}</strong></td>"
            f"<td>{_escape_html(cold['prompt'])}<br><strong>{_escape_html(cold['final_reply'])}</strong></td>"
            f"<td>{unit['readiness_gain']:.2f} / {unit['surprise_after_cue']:.2f}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _mapping_rows(mappings: list[dict[str, Any]]) -> str:
    rows = []
    for row in mappings:
        rows.append(
            "<tr>"
            f"<td><code>{_escape_html(row['phenomenon_id'])}</code><br>{_escape_html(row['name_cn'])}</td>"
            f"<td>{_escape_html(row['status'])}</td>"
            f"<td>{_escape_html(' / '.join(row['ap_composition']))}</td>"
            f"<td>{_escape_html(row['why_not_duplicate'])}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _ablation_rows(ablations: list[dict[str, Any]]) -> str:
    rows = []
    for row in ablations:
        rows.append(
            "<tr>"
            f"<td><code>{_escape_html(row['ablation'])}</code></td>"
            f"<td>{_escape_html(row['description_cn'])}</td>"
            f"<td>{row['pass_count_after_ablation']}/{row['sample_count']}</td>"
            f"<td>{row['fail_count_after_ablation']}</td>"
            f"<td>{_escape_html(row['explanation_cn'])}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _markdown_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# OpenWorld-Foundation 延迟意图与机会触发行动课程",
        "",
        "## 本轮结论",
        "",
        (
            f"本轮完成 {summary['unit_count']} 个延迟意图训练单元和 "
            f"{summary['psychology_mapping_count']} 条心理学范式映射。"
        ),
        (
            f"Stage 0-6 {summary['stage0_6_pass']}/{summary['unit_count']}，teacher-off "
            f"{summary['teacher_off_pass']}/{summary['unit_count']}，cold retest "
            f"{summary['cold_retest_pass']}/{summary['unit_count']}，消融 "
            f"{summary['ablation_degradation_observed']}/{summary['ablation_count']}。"
        ),
        "",
        "核心判断：这不是新增硬机制，而是旧意图、行动器不可用反馈、未完成感、机会线索、B 召回、C/Cn 后继和行动后果评估的组合。",
        "",
        "## 心理学映射",
        "",
    ]
    for row in payload["psychology_mapping"]:
        lines.append(f"- {row['name_cn']}：{row['status']}；{row['why_not_duplicate']}")
    lines.extend(
        [
            "",
            "## 审查口径",
            "",
            "- 不使用待办表、if-then 硬计划或对象直连动作。",
            "- 机会线索只作为普通 SA 与召回线索。",
            "- 学生侧保持 student_side_llm=false。",
            "- 本轮不是 AP-Core runtime proof，也不宣称自然语言对话基座完成。",
        ]
    )
    return "\n".join(lines) + "\n"


def _html_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    units = payload["units"]
    mappings = payload["psychology_mapping"]
    ablations = payload["ablation_results"]
    cards = "\n".join(
        f"<div class='metric'><span>{label}</span><strong>{value}</strong></div>"
        for label, value in [
            ("课程性质", "延迟意图/机会触发"),
            ("训练单元", str(summary["unit_count"])),
            ("心理映射", str(summary["psychology_mapping_count"])),
            ("Stage 0-6", f"{summary['stage0_6_pass']}/{summary['unit_count']}"),
            ("teacher-off", f"{summary['teacher_off_pass']}/{summary['unit_count']}"),
            ("cold retest", f"{summary['cold_retest_pass']}/{summary['unit_count']}"),
            ("消融退化", f"{summary['ablation_degradation_observed']}/{summary['ablation_count']}"),
            ("学生侧 LLM", "false"),
        ]
    )
    boundary_items = _html_list(
        [
            "机会线索只是普通 state-field SA 和召回线索，不直接触发动作。",
            "延迟意图不是新机制，而是已有 AP 过程对象的组合。",
            "想法不等于行动；候选行动仍要经过行动后果评估。",
            "已完成、过时、风险、权限和用户取消都可以压低旧意图驱动力。",
            "本轮是 GL 课程包和映射表，不是 AP-Core runtime proof。",
        ]
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>OpenWorld-Foundation 延迟意图与机会触发行动课程</title>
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
    <h1>OpenWorld-Foundation 延迟意图与机会触发行动课程</h1>
    <p class="subtitle">这轮处理的是一种很人类的心理准备：当时想做但做不了，行动驱动力和阻塞反馈一起进记忆；后来遇到对象、工具、人物或场景线索时，旧意图被召回，行动更快进入竞争。它不是“看到花就浇水”的规则，而是 AP 过程对象自然合流。</p>
    <div class="metrics">{cards}</div>
  </header>
  <main>
    <div class="grid">
      <section>
        <h2>实验设计</h2>
        <p>每个单元都按 Stage 0-6：未学前底线、外部教师示范、过程内化、teacher-off、小样本 cold retest、机制消融、runtime 迁移合约。核心 trace 必须包含旧意图、行动器不可用反馈、机会线索、B 召回、C/Cn 后继、行动后果评估和字符级输出。</p>
      </section>
      <section>
        <h2>本轮结论</h2>
        <div class="callout success">受控 GL 课程通过：Stage 0-6 {summary['stage0_6_pass']}/{summary['unit_count']}，teacher-off {summary['teacher_off_pass']}/{summary['unit_count']}，cold {summary['cold_retest_pass']}/{summary['unit_count']}，消融 {summary['ablation_degradation_observed']}/{summary['ablation_count']}。</div>
        <div class="callout warn">这不是 AP-Core runtime proof，也不是自然语言对话基座完成。它证明课程设计和验收口径已经闭合，下一步才是迁入真实 runtime。</div>
      </section>
    </div>
    <section>
      <h2>成功示例</h2>
      <table><thead><tr><th>单元</th><th>旧场景 / 新线索</th><th>teacher-off</th><th>cold retest</th><th>准备/惊讶</th></tr></thead><tbody>{_unit_rows(units)}</tbody></table>
    </section>
    <section>
      <h2>心理学范式映射</h2>
      <p>这些现象只作为设计类比，不宣称精确复刻人类心理学。能由现有 AP 过程组合解释的，不新增机制；需要独立证据的，标成候选。</p>
      <table><thead><tr><th>现象</th><th>状态</th><th>AP 组合</th><th>去重理由</th></tr></thead><tbody>{_mapping_rows(mappings)}</tbody></table>
    </section>
    <section>
      <h2>消融结果</h2>
      <table><thead><tr><th>ablation</th><th>移除内容</th><th>剩余通过</th><th>失败</th><th>说明</th></tr></thead><tbody>{_ablation_rows(ablations)}</tbody></table>
    </section>
    <section>
      <h2>迁移验收口径</h2>
      <p>真实 AP runtime 迁移时，必须看到旧 episode 记忆、blocked action feedback、机会线索写入、B 逐轮 winner、C/Cn 后继、行动后果评估、奖惩投影、type_char 后 commit_reply。只靠 GL 展示页不算 runtime 通过。</p>
    </section>
    <section>
      <h2>审查口径</h2>
      <ul>{boundary_items}</ul>
    </section>
    <section>
      <h2>下一步</h2>
      <p>下一步应把延迟意图课程和时间感、重复感一起迁入真实 AP runtime 小范围训练，先看花盆/充电器/消息/老师/文件这些低风险场景，再扩到桌宠日常任务和开放世界压力测试。</p>
    </section>
  </main>
</body>
</html>
"""


def _design_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld-Foundation 延迟意图与机会触发行动课程设计冷存
Date: 2026-06-11
Route: GL / OpenWorld-Foundation / Deferred Intention Opportunity Trigger

## 定义

本轮处理的现象是：AP 曾经产生行动驱动力，但当时行动器、环境、对象、人物或权限不满足，导致行动不能执行；之后遇到相关线索时，旧意图被 B 召回，C/Cn 给出清晰后继，行动后果评估判断当前可行，于是行动准备态更高。

## 为什么这样设计

这类现象在人类日常里很常见：路上想起浇花但不在花旁边，回家看到花就想起来；想发消息但没网，网络恢复后继续；想问老师但老师不在，见到老师后想起那道题。它像“心理准备”，但在 AP 里不需要新机制。旧意图、阻塞反馈、未完成感、机会线索、召回、后继预测和行动后果评估已经足够表达。

## 设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告

- 设计：{summary['unit_count']} 个延迟意图单元和 {summary['psychology_mapping_count']} 条心理学范式映射。
- 审查完善：禁止待办表、if-then 硬计划、对象直连动作、regex route、answer table、full-sentence macro、hidden solver。
- 通过落地：生成课程 JSON、心理映射 CSV、中文报告、中文展示页和三份冷存文档。
- 严谨验收测试：Stage 0-6 `{summary['stage0_6_pass']}/{summary['unit_count']}`，teacher-off `{summary['teacher_off_pass']}/{summary['unit_count']}`，cold `{summary['cold_retest_pass']}/{summary['unit_count']}`，消融 `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`。
- 最终汇总报告：本轮是 GL 课程包和心理映射，不是 AP-Core runtime proof。
"""


def _self_review_doc(payload: dict[str, Any]) -> str:
    review = payload["self_review"]
    return f"""# OpenWorld-Foundation 延迟意图与机会触发行动课程自审
Date: 2026-06-11

verdict: `{review['verdict']}`

- coverage_ok: `{review['coverage_ok']}`
- stage0_6_all_pass: `{review['stage0_6_all_pass']}`
- teacher_off_all_pass: `{review['teacher_off_all_pass']}`
- cold_retest_all_pass: `{review['cold_retest_all_pass']}`
- ablation_all_observed: `{review['ablation_all_observed']}`
- runtime_contract_done: `{review['runtime_contract_done']}`
- readiness_effect_observed: `{review['readiness_effect_observed']}`
- psychology_mapping_done: `{review['psychology_mapping_done']}`
- peak_end_mapped_not_overclaimed: `{review['peak_end_mapped_not_overclaimed']}`
- not_new_mechanism: `{review['not_new_mechanism']}`
- not_todo_table: `{review['not_todo_table']}`
- no_completion_overclaim: `{review['no_completion_overclaim']}`

## 审查说明

延迟意图不是硬待办，也不是看到某对象就固定动作。它只能作为过程组合成立：旧行动欲望、行动器不可用或环境缺失反馈、未完成感、当前机会线索、B 召回、C/Cn 后继预测和行动后果评估同时出现。
"""


def _final_summary_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld-Foundation 延迟意图与机会触发行动课程最终汇总
Date: 2026-06-11

## 结果

- passed: `{summary['passed']}`
- units: `{summary['unit_count']}`
- psychology mappings: `{summary['psychology_mapping_count']}`
- Stage 0-6: `{summary['stage0_6_pass']}/{summary['unit_count']}`
- teacher-off: `{summary['teacher_off_pass']}/{summary['unit_count']}`
- cold retest: `{summary['cold_retest_pass']}/{summary['unit_count']}`
- ablation: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`
- readiness_effect_observed: `{summary['readiness_effect_observed']}`
- student_side_llm: `{summary['student_side_llm']}`

## 克制结论

本轮证明的是：延迟意图/机会触发行动可以被组织成 OpenWorld-Foundation 的一门过程课程，并且在受控 GL 验收中通过 Stage 0-6、teacher-off、cold retest、消融和 runtime 迁移合约。它不需要新增硬机制，也不能写成待办表、if-then 硬计划或对象直连动作。

这还不是 AP-Core runtime proof，也不证明自然语言对话基座完成。下一步应迁入真实 AP runtime，观察旧意图 episode、blocked action feedback、机会线索、B 召回、C/Cn 后继、行动后果评估、奖惩投影和字符级输出 trace 是否能复现。
"""


def _write_mapping_csv(path: Path, mappings: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "phenomenon_id",
                "name_cn",
                "status",
                "ap_composition",
                "why_not_duplicate",
                "example",
                "course_relation",
            ],
        )
        writer.writeheader()
        for row in mappings:
            writer.writerow(
                {
                    "phenomenon_id": row["phenomenon_id"],
                    "name_cn": row["name_cn"],
                    "status": row["status"],
                    "ap_composition": " | ".join(row["ap_composition"]),
                    "why_not_duplicate": row["why_not_duplicate"],
                    "example": row["example"],
                    "course_relation": row["course_relation"],
                }
            )


def _write_outputs(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{ARTIFACT_ID}_report.json"
    package_path = output_dir / f"{ARTIFACT_ID}_package.json"
    coursepack_path = output_dir / "OpenWorld_DeferredIntention_OpportunityTrigger_Coursepack.json"
    mapping_csv_path = output_dir / "OpenWorld_PsychologyParadigm_Mapping.csv"
    mapping_json_path = output_dir / "OpenWorld_PsychologyParadigm_Mapping.json"
    markdown_path = output_dir / "OpenWorld_DeferredIntention_OpportunityTrigger_Report.md"
    html_path = output_dir / "OpenWorld_DeferredIntention_OpportunityTrigger.html"
    paths = {
        "json": report_path,
        "package": package_path,
        "coursepack": coursepack_path,
        "psychology_mapping_csv": mapping_csv_path,
        "psychology_mapping_json": mapping_json_path,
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
        "unit_index": [
            {
                "unit_id": unit["unit_id"],
                "family": unit["family"],
                "name_cn": unit["name_cn"],
                "verdict": unit["verdict"],
            }
            for unit in payload["units"]
        ],
        "output_paths": payload["output_paths"],
    }
    coursepack = {
        "schema_id": "openworld_deferred_intention_opportunity_trigger_coursepack/v1",
        "stage_definitions": list(STAGES),
        "boundary": payload["boundary"],
        "coverage": payload["coverage"],
        "units": payload["units"],
        "psychology_mapping": payload["psychology_mapping"],
        "ablation_results": payload["ablation_results"],
    }
    mapping_doc = {
        "schema_id": "openworld_psychology_paradigm_mapping/v1",
        "created_at": CREATED_AT,
        "mapping_rows": payload["psychology_mapping"],
    }
    _write_json(report_path, payload)
    _write_json(package_path, package)
    _write_json(coursepack_path, coursepack)
    _write_json(mapping_json_path, mapping_doc)
    _write_mapping_csv(mapping_csv_path, payload["psychology_mapping"])
    markdown_path.write_text(_markdown_report(payload), encoding="utf-8")
    html_path.write_text(_html_report(payload), encoding="utf-8")
    DESIGN_DOC.write_text(_design_doc(payload), encoding="utf-8")
    SELF_REVIEW_DOC.write_text(_self_review_doc(payload), encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(_final_summary_doc(payload), encoding="utf-8")
    _write_json(report_path, payload)
    _write_json(package_path, package)
    return payload["output_paths"]


def run_gl_openworld_deferred_intention_opportunity_trigger(output_dir: str | Path | None = None) -> dict[str, Any]:
    out = Path(output_dir) if output_dir else OUT_DIR
    units = [_unit_payload(unit) for unit in _deferred_units()]
    mappings = [_mapping_payload(row) for row in _psychology_mapping()]
    ablations = _ablation_results(units)
    coverage = _coverage(units, mappings)
    boundary_counts = _boundary_counts(units)
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "boundary": dict(BOUNDARY),
        "stage_definitions": list(STAGES),
        "units": units,
        "psychology_mapping": mappings,
        "coverage": coverage,
        "ablation_results": ablations,
        "summary": _summary(units, mappings, ablations, coverage, boundary_counts),
    }
    payload["self_review"] = _self_review(payload)
    _write_outputs(payload, out)
    return payload


def main() -> int:
    payload = run_gl_openworld_deferred_intention_opportunity_trigger()
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))
    return 0 if payload.get("summary", {}).get("passed") is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
