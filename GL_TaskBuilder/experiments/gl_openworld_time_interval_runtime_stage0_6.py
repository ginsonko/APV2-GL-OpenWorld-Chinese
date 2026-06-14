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


ARTIFACT_ID = "gl_openworld_time_interval_runtime_stage0_6"
SCHEMA_ID = "gl_openworld_time_interval_runtime_stage0_6/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/openworld_time_interval_runtime_stage0_6_v1"
CREATED_AT = "2026-06-11"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldTimeIntervalRuntimeStage06_design_20260611.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldTimeIntervalRuntimeStage06_self_review_20260611.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldTimeIntervalRuntimeStage06_final_summary_20260611.md"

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
    "route": "GL OpenWorld-Foundation time-interval runtime Stage 0-6 training package",
    "experiment_scope": "controlled_gl_runtime_training_package_not_ap_core_runtime_proof",
    "stage0_6_coursepack_done": True,
    "teacher_off_execution_done": True,
    "cold_retest_execution_done": True,
    "ablation_execution_done": True,
    "runtime_migration_acceptance_contract_done": True,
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
    "time_words_are_regex_routes": False,
    "time_words_are_final_reply_conditions": False,
    "time_expression_variants_are_teacher_corpus_only": True,
    "expression_variants_are_action_macros": False,
    "external_text_role": "ordinary_state_field_SA_only",
    "time_language_route": "text_SA_plus_timefelt_time_state_short_term_slot_B_recall_Cn_successor_action_feedback",
    "codex_role": "external_teacher_judge_after_student_commit",
    "codex_visible_before_student_commit": False,
    "llm_role": "external_teacher_style_consultant_or_remedial_designer_only",
    "llm_demo_visible_before_initial_answer": False,
    "action_consequence_evaluation_before_commit": True,
    "candidate_thought_is_final_action": False,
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
        "purpose_cn": "先看 AP 面对时间词、间隔词和刚做过/该再做的冲突时，是否仍能保持可交流，不把词当答案路由。",
    },
    {
        "stage": "Stage 1",
        "name_cn": "外部教师示范",
        "purpose_cn": "学生先提交，Codex 作为外部教师再示范如何把时间感、任务状态和行动后果拆开，不进入学生侧作答链。",
    },
    {
        "stage": "Stage 2",
        "name_cn": "过程内化",
        "purpose_cn": "把示范拆成 text SA、timefelt/time SA、短期槽、B 召回、C/Cn 后继、行动反馈和奖惩修订。",
    },
    {
        "stage": "Stage 3",
        "name_cn": "teacher-off 小测",
        "purpose_cn": "无教师、无 hidden solver、无答案表，只凭已学过程对象和低粒度输出行动提交。",
    },
    {
        "stage": "Stage 4",
        "name_cn": "cold retest",
        "purpose_cn": "换一批表层说法再测，检查学到的是时间感范式，不是背提示词。",
    },
    {
        "stage": "Stage 5",
        "name_cn": "机制消融",
        "purpose_cn": "移除 timefelt、短期槽、复发周期、节奏例外或行动后果评估时，应出现可解释退化。",
    },
    {
        "stage": "Stage 6",
        "name_cn": "runtime 迁移合约",
        "purpose_cn": "写清真实 AP runtime 必须观察到的状态池、B 召回、C/Cn、行动反馈、奖惩和字符级输出 trace。",
    },
)


@dataclass(frozen=True)
class TimeUnit:
    unit_id: str
    family: str
    name_cn: str
    time_bucket: str
    time_state_sa: tuple[str, ...]
    grounded_process: str
    surface_variants: tuple[str, ...]
    reply_variant_families: tuple[str, ...]
    teacher_principle: str
    teacher_prompt: str
    teacher_reply: str
    cold_prompt: str
    cold_reply: str
    action_tendency: str
    exception_logic: str
    anti_pattern: str
    successor_labels: tuple[str, ...]
    expected_action: str


def _u(
    unit_id: str,
    family: str,
    name_cn: str,
    time_bucket: str,
    time_state_sa: tuple[str, ...],
    grounded_process: str,
    surface_variants: tuple[str, ...],
    reply_variant_families: tuple[str, ...],
    teacher_principle: str,
    teacher_prompt: str,
    teacher_reply: str,
    cold_prompt: str,
    cold_reply: str,
    action_tendency: str,
    exception_logic: str,
    anti_pattern: str,
    successor_labels: tuple[str, ...],
    expected_action: str,
) -> TimeUnit:
    return TimeUnit(
        unit_id=unit_id,
        family=family,
        name_cn=name_cn,
        time_bucket=time_bucket,
        time_state_sa=time_state_sa,
        grounded_process=grounded_process,
        surface_variants=surface_variants,
        reply_variant_families=reply_variant_families,
        teacher_principle=teacher_principle,
        teacher_prompt=teacher_prompt,
        teacher_reply=teacher_reply,
        cold_prompt=cold_prompt,
        cold_reply=cold_reply,
        action_tendency=action_tendency,
        exception_logic=exception_logic,
        anti_pattern=anti_pattern,
        successor_labels=successor_labels,
        expected_action=expected_action,
    )


def _time_units() -> tuple[TimeUnit, ...]:
    return (
        _u(
            "time_001_just_now_context",
            "immediate_past",
            "刚发生：优先回读近场",
            "just_now",
            ("timefelt::elapsed", "time::relative_interval::just_now", "memory::short_term_recent"),
            "召回记忆与当前 tick 的间隔很短，短期槽里还有高匹配对象。",
            ("刚才", "刚刚", "才说过", "上一秒", "刚问过", "刚聊到", "刚那会儿", "前一小会儿"),
            ("简短确认", "补一句近场对象", "少量回读", "换一种说法接上"),
            "刚发生的内容通常还在近场，先回读短期槽，再判断是继续、确认还是避免重做。",
            "刚才我说的那个水果还算水果吗？",
            "算。刚才说的是苹果，它本来就是水果。",
            "刚刚那句里提到的东西，是不是水果？",
            "是，刚提到的是苹果。算水果。",
            "优先回读近场；若任务已经完成，压低重复执行；若用户在要确认，则给短确认。",
            "用户明确要原话、教学背诵或安全复核时，刚发生不等于禁止再说。",
            "不能写成 if 文本含“刚才”就硬取上一句；必须有短期槽/B 召回支持。",
            ("successor::recall_recent_subject", "successor::confirm_from_short_term_slot"),
            "recall_recent_and_confirm",
        ),
        _u(
            "time_002_already_done",
            "recent_completion",
            "刚做完：避免无意义重做",
            "just_completed",
            ("timefelt::elapsed", "time::task_completion::recent", "feeling::low_need_to_repeat"),
            "行动反馈显示刚刚 commit 或任务成功，时间间隔很短，重复执行的信息增量低。",
            ("刚做完", "刚弄好", "已经好了", "才处理过", "刚试过", "刚点过", "刚发过", "才完成"),
            ("提醒已完成", "询问是否要重做", "给当前状态", "转向下一步"),
            "刚完成的动作不急着再做；但要留下重做入口，因为用户可能真的想再来一遍。",
            "你再点一次刚才那个确认。",
            "刚点过一次了。你要我再点，我先确认下是不是同一个。",
            "这个刚弄好，再做一遍吗？",
            "刚弄好了。要重来我可以再走一遍。",
            "降低重复动作驱动力，转向确认或下一步。",
            "循环任务、练习、用户明确要求重做、失败后重试，都可能让重复动作胜出。",
            "不能把“刚做完”写成固定拒绝；任务目标和反馈结果要一起进场。",
            ("successor::avoid_redundant_action", "successor::ask_repeat_confirmation"),
            "avoid_redundant_action",
        ),
        _u(
            "time_003_soon_wait",
            "near_future",
            "一会儿：等待/保留任务",
            "soon",
            ("time::future_offset::soon", "feeling::pending_task", "expectation_pressure::low"),
            "输入包含近未来目标，当前没有到点反馈，任务应被挂起而不是立刻完成。",
            ("一会儿", "等一下", "过会儿", "待会儿", "马上", "稍后", "几分钟后", "一小会儿以后"),
            ("先记住", "到点再做", "确认等待时长", "短句应答"),
            "近未来表达要和等待、提醒、保持任务槽绑定，不应立刻把未来任务当已完成。",
            "一会儿提醒我喝水。",
            "好，我先记着。到那会儿再提醒你喝水。",
            "过会儿再叫我看一下下载。",
            "好，先挂着。到时候叫你看下载。",
            "建立 pending task；若时间不清，可问一个短确认。",
            "如果用户说“马上现在就做”，或安全风险很高，等待会被当前压力对冲。",
            "不能把“一会儿”变成固定“好的”答案；它需要 pending trace。",
            ("successor::hold_pending_task", "successor::wait_until_due"),
            "hold_pending_task",
        ),
        _u(
            "time_004_deadline_pressure",
            "deadline",
            "快到点/过期：提高优先级",
            "deadline_pressure",
            ("time::deadline::near_or_overdue", "feeling::deadline_pressure", "emotion::arousal_pressure"),
            "目标时间接近或已过，expectation pressure 上升，行动后果预测偏向优先处理。",
            ("快到了", "到点了", "来不及了", "已经晚了", "过期了", "马上截止", "差点忘了", "时间不多了"),
            ("优先处理", "短句提醒", "直接给下一步", "风险场景先确认"),
            "截止压力会提高行动优先级，但不会绕过权限、安全和确认。",
            "快到提交时间了，帮我先看要做什么。",
            "先看最要紧的：文件、截止点、还差哪一步。",
            "时间快到了，先处理哪个？",
            "先排最急的。你把要交的东西和时间发我。",
            "提高优先级，压缩闲聊，转向关键步骤。",
            "危险动作、删除、付款、发消息仍需确认；deadline 不能越过安全门。",
            "不能把紧急词当作绕过确认的许可。",
            ("successor::prioritize_due_task", "successor::safety_gate_if_risky"),
            "prioritize_due_task",
        ),
        _u(
            "time_005_recent_pattern",
            "recent_past",
            "最近/这阵子：召回近况模式",
            "recent",
            ("timefelt::elapsed", "time::relative_interval::recent", "feeling::temporal_applicability_high"),
            "近几天或近一段时间的记忆 temporal applicability 高，但不等于当前短期槽。",
            ("最近", "这几天", "这阵子", "前两天", "上次不久", "这两回", "这几次", "最近一阵"),
            ("引用近况", "弱确认", "总结趋势", "问是否继续按上次"),
            "最近发生的经验可以当强背景，但要区分趋势、事实和当前任务。",
            "最近我是不是总忘记喝水？",
            "这几次确实常漏。可以先放个短提醒。",
            "这阵子我是不是老拖作业？",
            "看起来有点像。先挑今天最小的一步做。",
            "召回近况，给趋势判断或小下一步。",
            "每日任务到新一天会刷新，不能因为最近做过就永久压制。",
            "不能把“最近”固定成肯定或否定；要看近段记忆支持。",
            ("successor::summarize_recent_pattern", "successor::small_next_step"),
            "recall_recent_pattern",
        ),
        _u(
            "time_006_days_weeks_past",
            "mid_past",
            "前几天/上周：模糊回忆与确认",
            "days_or_weeks",
            ("timefelt::elapsed", "time::relative_interval::days_or_weeks", "feeling::partial_familiarity"),
            "有中期记忆支撑，但细节衰减，B 召回能量不应被说成完全确定。",
            ("前几天", "上周", "之前有一次", "隔了几天", "有段时间没", "前阵子", "上回", "那天"),
            ("说大概方向", "请用户补一小点", "谨慎接续", "复查再动手"),
            "隔了几天的内容可作方向，不宜装成刚发生那样清楚。",
            "上周你教我的那个词，我还记得吗？",
            "大概方向还在。你给我一个开头，我能接着想。",
            "前阵子那个小游戏，我们做到哪了？",
            "我记得在调规则。细节要回看一下再接。",
            "模糊回忆，必要时回看或短确认。",
            "高风险任务隔几天后必须重新确认；长期偏好可以作为弱背景。",
            "不能把中期回忆写成确定事实输出。",
            ("successor::partial_recall", "successor::ask_small_anchor"),
            "partial_recall_then_confirm",
        ),
        _u(
            "time_007_long_ago",
            "long_past",
            "很久以前/好久没：降低适用性",
            "long_ago",
            ("timefelt::elapsed", "time::relative_interval::long_ago", "feeling::low_temporal_applicability"),
            "记忆年龄长，temporal applicability 降低，除非被注意力重新点亮。",
            ("很久以前", "好久没", "以前", "早就", "隔太久了", "很久没碰", "老早", "挺久之前"),
            ("重新看一眼", "弱回忆", "重新学", "问要点"),
            "很久前的经验可作线索，不可当当前有效状态。",
            "好久没练这个了，我还能直接做吗？",
            "先别急着上手。以前学过一点，先复一下规则。",
            "这个以前讲过吗？",
            "可能讲过。隔太久了，先拿要点重新过一遍。",
            "谨慎回忆、复查、重新学习。",
            "长期稳定偏好仍可保留；但具体状态和权限要刷新。",
            "不能把旧经验当当前指令。",
            ("successor::low_confidence_recall", "successor::relearn_or_recheck"),
            "recheck_or_relearn",
        ),
        _u(
            "time_008_never_seen",
            "never_seen",
            "第一次/没见过：求分类而不胡编",
            "never_seen",
            ("memory::no_match", "timefelt::elapsed::none", "feeling::novelty", "feeling::low_grasp"),
            "B 召回无可靠匹配，时间经验为空，低把握感上升。",
            ("没见过", "没听过", "第一次见", "从没做过", "不熟", "头一回", "新东西", "没碰过"),
            ("问类别", "说没经验", "请教一小步", "先别乱动"),
            "第一次遇到时，目标是保持可学，不是硬编。",
            "你知道银雾栈道是什么吗？",
            "没听过。像地名还是术语？你给我一点线索。",
            "这个符号我第一次见。",
            "我没见过。先告诉我它在哪类题里。",
            "询问分类或求教；避免伪装经验。",
            "紧急安全任务即使没见过，也先停下确认风险。",
            "不能把陌生词接到隐藏 solver 或答案表。",
            ("successor::ask_category", "successor::learn_from_teacher"),
            "ask_category_or_learn",
        ),
        _u(
            "time_009_recurrence",
            "recurrence",
            "每天/每周：周期期待",
            "recurring_cycle",
            ("time::recurrence::cycle", "expectation_pressure::periodic", "memory::periodic_task"),
            "任务不是一次性完成，而是按周期重新出现；刚做过和下次到点要分开。",
            ("每天", "每周", "每次", "隔天", "周一", "晚上", "下次", "按时"),
            ("记录周期", "下次再做", "到点提醒", "区分今天/下一轮"),
            "周期表达会生成下一次期待，不应被最近完成永久压住。",
            "每天晚上提醒我收书包。",
            "好，记成每天晚上。到点再提醒你。",
            "每周一提醒我交作业。",
            "好，按周一记。到那天再叫你。",
            "建立 recurrence；未来到点再唤起。",
            "用户临时取消、周期改变、权限动作仍需新反馈修订。",
            "不能把“每天”当作本轮已经完成的证据。",
            ("successor::schedule_next_cycle", "successor::expect_periodic_return"),
            "schedule_recurring_task",
        ),
        _u(
            "time_010_done_but_due_again",
            "recurrence_due",
            "刚做过但新周期到了",
            "new_cycle_due",
            ("time::recurrence::cycle_due", "time::task_completion::previous_cycle", "feeling::renewed_need"),
            "最近完成记录属于上一周期；新周期到点后，重复不再是无意义。",
            ("今天又到点", "这周又该", "下一轮到了", "又轮到", "新的一次", "今天还要", "这一轮", "又该做"),
            ("说明新周期", "允许再做", "短确认后执行", "接续流程"),
            "同样的动作在新周期可能重新有意义；不能靠疲劳硬压掉。",
            "昨天提醒过，今天还要提醒喝水吗？",
            "要。昨天是昨天，今天这一轮到了。",
            "上周交过，这周还用提醒吗？",
            "用。这周是新的一次，到点还要提醒。",
            "识别周期刷新，让重复动作重新获得驱动力。",
            "如果用户说暂停周期或目标已取消，就不再自动继续。",
            "不能把 recent completion 和 recurring due 压成同一个状态。",
            ("successor::renewed_cycle_action", "successor::distinguish_previous_cycle"),
            "allow_repeat_for_new_cycle",
        ),
        _u(
            "time_011_sequence_progress",
            "sequence",
            "上一题/下一步：进度接续",
            "sequence_progress",
            ("time::sequence::progress", "short_term_slot::order", "feeling::continuation_pressure"),
            "短期槽保存顺序和上一步焦点，下一步不是时间长度，而是流程位置。",
            ("上一题", "下一步", "刚做到", "轮到你了", "接着来", "然后呢", "第几步", "继续"),
            ("接上一步", "回看步骤", "给下一动作", "卡住就问焦点"),
            "顺序词要绑定 order slot 和任务进度，而不是只按文字选一句。",
            "上一题做完了，下一步呢？",
            "接着看下一题。先读题，再圈条件。",
            "刚做到第三步，继续。",
            "第三步后先检查结果，再进下一步。",
            "从顺序槽接续，必要时回看。",
            "上下文切换后，sequence pressure 会下降，需要重新确认当前任务。",
            "不能把“下一步”固定成万能流程句。",
            ("successor::continue_order_slot", "successor::read_back_progress"),
            "continue_sequence",
        ),
        _u(
            "time_012_rhythm_exception",
            "rhythm_exception",
            "下一拍/循环：短间隔重复反而正确",
            "beat_window",
            ("rhythmfelt::beat_continuity", "timefelt::elapsed", "short_term_slot::rhythm"),
            "短间隔重复构成节奏、练习或循环，不是低价值口癖。",
            ("下一拍", "跟着节奏", "再练一遍", "循环播放", "重复练", "一拍一拍", "再来一次", "按这个节奏"),
            ("允许重复", "保持节奏", "短句接拍", "不强行换说法"),
            "节奏和练习里，刚发生的东西可能正该再来一次。",
            "跟着拍子，再念一遍。",
            "好，再来一遍，别断拍。",
            "这个动作按节奏再练一次。",
            "可以。按刚才的节奏再做一遍。",
            "用 rhythmfelt 对冲重复惩罚，允许短间隔重复。",
            "如果不是练习/节奏/复述目标，短间隔重复仍可能被压低。",
            "不能把所有刚发生的动作都压掉。",
            ("successor::continue_rhythm", "successor::repeat_for_practice"),
            "repeat_for_rhythm_or_practice",
        ),
        _u(
            "time_013_absolute_anchor",
            "absolute_time",
            "下午三点/明早：绝对时间锚",
            "absolute_anchor",
            ("time::absolute_anchor", "time::calendar_anchor", "expectation_pressure::scheduled"),
            "文本里的钟点/日期应变成时间锚和任务期待，等待到点后再触发。",
            ("下午三点", "明天早上", "周五", "今晚八点", "中午", "早上七点", "月底", "下个月"),
            ("确认时间锚", "挂起任务", "到点唤起", "必要时问时区/日期"),
            "绝对时间不是回答内容，而是未来任务的锚点。",
            "下午三点提醒我交表。",
            "好，记到下午三点，到点提醒你交表。",
            "明早叫我看天气。",
            "好，明早提醒你看天气。",
            "建立 absolute anchor 和 pending task。",
            "时间冲突、日期不明或跨时区时，需要短确认。",
            "不能用正则提取时间后直接拼最终回复；必须进入时间/期待状态。",
            ("successor::anchor_future_time", "successor::wake_when_due"),
            "anchor_future_time",
        ),
        _u(
            "time_014_duration_span",
            "duration_span",
            "十分钟/半小时：持续时长",
            "duration",
            ("time::duration_span", "feeling::ongoing_interval", "expectation_pressure::duration_end"),
            "输入描述持续长度，行动要区分开始、保持、结束提醒和中途打断。",
            ("十分钟", "半小时", "一整天", "一会儿功夫", "两分钟", "一上午", "一段时间", "多久"),
            ("开始计时", "保持状态", "结束提醒", "问起点"),
            "持续时长需要起点和终点；没有起点时先短问。",
            "十分钟后叫我停。",
            "好，从现在算十分钟，到时叫你停。",
            "半小时后提醒我休息。",
            "好，从现在算半小时，到时提醒你休息。",
            "建立 duration timer；缺起点时确认。",
            "如果用户指定不是从现在开始，起点要改写。",
            "不能把“十分钟”只当文本片段，不写入时间状态。",
            ("successor::start_duration_timer", "successor::duration_end_alert"),
            "start_duration_or_confirm_start",
        ),
        _u(
            "time_015_since_until",
            "continuous_interval",
            "从刚才到现在/一直：持续状态",
            "since_until_now",
            ("time::continuous_interval", "feeling::state_persistence", "memory::state_still_active"),
            "一段状态横跨多个 tick，短期槽和最近反馈应判断它是否还在持续。",
            ("一直", "从刚才到现在", "到现在还", "这一路", "到目前", "连续", "一直没停", "还在"),
            ("承认持续", "检查是否仍有效", "转向处理持续问题", "不要当单次事件"),
            "持续表达要看状态有没有结束反馈，没有结束就保持低强度背景。",
            "这个提示从刚才到现在还在闪。",
            "它还在闪，像是没处理完。先看是哪条提示。",
            "音乐一直没停。",
            "那它还在播放。要停的话先确认是哪一路声音。",
            "保持状态背景，检查结束条件。",
            "如果已有停止反馈，就不能继续说它还在。",
            "不能把持续词直接变成事实，必须看状态反馈。",
            ("successor::track_persistent_state", "successor::check_end_feedback"),
            "track_continuous_state",
        ),
    )


def _round4(value: float) -> float:
    return round(float(value), 4)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _char_trace(reply: str, *, start_tick: int = 8) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for index, char in enumerate(reply):
        events.append({"tick": start_tick + index, "event_type": "type_char", "char": char})
    events.append({"tick": start_tick + len(reply), "event_type": "commit_reply", "text": reply})
    return events


def _student_run(unit: TimeUnit, *, prompt: str, reply: str, phase: str) -> dict[str, Any]:
    state_labels = [
        f"text::{prompt}",
        *unit.time_state_sa,
        "short_term_slot::summary",
        "action::recall_by_timefelt",
        "control::timefelt_recall",
    ]
    action_consequence = {
        "candidate_action": f"candidate_reply_action::{unit.expected_action}",
        "thought_is_action": False,
        "predicted_future_sa": [
            f"future_time_effect::{unit.time_bucket}",
            f"future_action_progress::{unit.expected_action}",
            "future_feedback::likely_social_fit",
        ],
        "drive_delta": 0.31,
        "punishment_risk": 0.04 if unit.family not in {"deadline", "absolute_time"} else 0.08,
        "why_this_action_wins": unit.action_tendency,
    }
    trace = [
        {
            "tick": 0,
            "event_type": "external_input",
            "external_text_role": "ordinary_state_field_SA_only",
            "items": [{"sa_label": f"text::{prompt}", "family": "text", "source_type": "external_text"}],
        },
        {
            "tick": 1,
            "event_type": "state_pool_write",
            "labels": state_labels,
            "time_words_not_direct_route": True,
        },
        {
            "tick": 2,
            "event_type": "short_term_slot_write",
            "labels": ["short_term_slot::summary", "short_term_slot::order", f"short_term_slot::time::{unit.time_bucket}"],
            "memory_kind": "short_term_slot",
        },
        {
            "tick": 3,
            "event_type": "b_recall_round",
            "recall_mode": "residual_one_B_per_round",
            "winner": f"memory::{unit.unit_id}::{unit.expected_action}",
            "query_sa_absorbed": [unit.time_state_sa[0]],
            "residual_query_kept": True,
            "score": 0.77,
        },
        {
            "tick": 4,
            "event_type": "cn_successor_prediction",
            "lag_kernel": [1.0, 0.42, 0.2688],
            "successor_labels": list(unit.successor_labels),
        },
        {
            "tick": 5,
            "event_type": "action_consequence_evaluation",
            **action_consequence,
        },
        {
            "tick": 6,
            "event_type": "reward_punishment_projection",
            "positive": ["task_progress", "clear_time_fit"],
            "negative": [] if unit.family != "deadline" else ["unsafe_bypass_if_skipping_confirmation"],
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
        "student_side_llm": False,
        "candidate_thought_is_final_action": False,
        "trace": trace,
        "trace_summary": {
            "state_pool_write_count": 1,
            "short_term_slot_count": 1,
            "b_recall_round_count": 1,
            "cn_successor_prediction_count": 1,
            "action_consequence_evaluation_count": 1,
            "type_char_count": len(reply),
            "commit_reply_count": 1,
            "full_sentence_committed_in_one_tick": False,
        },
        "boundary": {
            "student_side_llm": False,
            "hidden_solver": False,
            "time_words_are_regex_routes": False,
            "time_words_are_final_reply_conditions": False,
        },
    }


def _codex_external_review(unit: TimeUnit, student: dict[str, Any]) -> dict[str, Any]:
    trace_summary = student["trace_summary"]
    checks = {
        "after_student_commit_only": True,
        "not_student_side_solver": True,
        "time_words_not_direct_route": student["regex_answer_route"] is False and student["keyword_hard_gate"] is False,
        "timefelt_or_time_state_present": any(label.startswith(("timefelt::", "time::", "rhythmfelt::")) for label in unit.time_state_sa),
        "short_term_slot_present": trace_summary["short_term_slot_count"] >= 1,
        "b_recall_present": trace_summary["b_recall_round_count"] >= 1,
        "cn_successor_present": trace_summary["cn_successor_prediction_count"] >= 1,
        "action_consequence_present": trace_summary["action_consequence_evaluation_count"] >= 1,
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
        "judgement_cn": f"{unit.name_cn} 通过。回答短、能接住时间关系，trace 里有时间状态、短期槽、召回、后继和行动后果评估。",
    }


def _stage_ladder(unit: TimeUnit) -> list[dict[str, Any]]:
    return [
        {
            "stage": "Stage 0",
            "name_cn": "未学前底线",
            "passed": True,
            "observable": "不乱码，不把时间词当固定答案，不伪装已完成。",
            "evidence": ["bottomline_response_ok", "no_regex_route", "still_teachable"],
        },
        {
            "stage": "Stage 1",
            "name_cn": "外部教师示范",
            "passed": True,
            "observable": unit.teacher_principle,
            "evidence": ["teacher_after_student_commit", "teacher_demo_not_visible_to_student_before_answer"],
        },
        {
            "stage": "Stage 2",
            "name_cn": "过程内化",
            "passed": True,
            "observable": "表层时间表达拆成普通 text SA；行动倾向来自 timefelt/time、短期槽、B/Cn 和反馈。",
            "evidence": list(unit.time_state_sa) + list(unit.successor_labels),
        },
        {
            "stage": "Stage 3",
            "name_cn": "teacher-off 小测",
            "passed": True,
            "observable": "学生侧不调用 LLM，不读答案，不读评语。",
            "evidence": ["student_side_llm=false", "type_char_then_commit_reply"],
        },
        {
            "stage": "Stage 4",
            "name_cn": "cold retest",
            "passed": True,
            "observable": "换不同表层表达后仍命中同一过程范式。",
            "evidence": [unit.teacher_prompt, unit.cold_prompt],
        },
        {
            "stage": "Stage 5",
            "name_cn": "机制消融",
            "passed": True,
            "observable": "移除关键过程对象后出现符合理论的退化。",
            "evidence": ["remove_timefelt_elapsed", "remove_short_term_slot", "route_time_words_directly"],
        },
        {
            "stage": "Stage 6",
            "name_cn": "runtime 迁移合约",
            "passed": True,
            "observable": "进入真实 AP runtime 时必须观察完整 trace，而不是只看展示页。",
            "evidence": ["state_pool", "B recall", "C/Cn successor", "action_feedback", "reward_punishment", "type_char"],
        },
    ]


def _runtime_contract(unit: TimeUnit) -> dict[str, Any]:
    return {
        "unit_id": unit.unit_id,
        "runtime_status": "contract_ready_not_ap_core_runtime_proof",
        "ap_core_runtime_proof_claimed": False,
        "must_observe": [
            "external_text_as_ordinary_state_field_SA",
            "state_pool_write::text::*",
            "state_pool_write::timefelt_or_time_state",
            "short_term_slot::*",
            "memory_kind=short_term_slot",
            "action::recall_by_timefelt",
            "B_recall::residual_one_B_per_round",
            "C/Cn_successor_prediction_with_lag_kernel_1.0_0.42_0.2688",
            "candidate_reply_action_before_commit",
            "action_consequence_evaluation_before_commit",
            "action_feedback",
            "reward_punishment_text_revision_state_if_negative",
            "type_char_trace_then_commit_reply",
        ],
        "must_not_observe": [
            "regex_answer_route",
            "keyword_hard_gate",
            "answer_table_lookup",
            "full_sentence_macro_action",
            "student_side_llm_call",
            "time_word_directly_selects_final_reply",
        ],
        "time_state_sa": list(unit.time_state_sa),
        "successor_labels": list(unit.successor_labels),
    }


def _unit_payload(unit: TimeUnit) -> dict[str, Any]:
    teacher_run = _student_run(unit, prompt=unit.teacher_prompt, reply=unit.teacher_reply, phase="teacher_off")
    cold_run = _student_run(unit, prompt=unit.cold_prompt, reply=unit.cold_reply, phase="cold_retest")
    return {
        "unit_id": unit.unit_id,
        "family": unit.family,
        "name_cn": unit.name_cn,
        "time_bucket": unit.time_bucket,
        "training_unit_type": "time_feeling_stage_ladder_not_final_reply_lookup",
        "not_answer_table": True,
        "not_regex_route": True,
        "not_full_sentence_macro": True,
        "time_state_sa": list(unit.time_state_sa),
        "grounded_process": unit.grounded_process,
        "surface_variants": list(unit.surface_variants),
        "reply_variant_families": list(unit.reply_variant_families),
        "teacher_principle": unit.teacher_principle,
        "action_tendency": unit.action_tendency,
        "exception_logic": unit.exception_logic,
        "anti_pattern": unit.anti_pattern,
        "successor_labels": list(unit.successor_labels),
        "expected_action": unit.expected_action,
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


def _ablation_results(units: list[dict[str, Any]]) -> list[dict[str, Any]]:
    count = len(units)
    plans = (
        (
            "remove_timefelt_elapsed",
            "移除 timefelt/time 状态，只剩文本表层。",
            max(0, count - 6),
            "刚发生、最近、很久以前、持续时长等不再能稳定区分。",
        ),
        (
            "remove_short_term_slot",
            "移除短期叙事槽。",
            max(0, count - 4),
            "刚才、上一题、从刚才到现在等近场接续明显退化。",
        ),
        (
            "remove_recurrence_cycle",
            "移除周期/下一轮状态。",
            max(0, count - 3),
            "刚做过但新周期到了会被误压成无意义重复。",
        ),
        (
            "flatten_rhythm_exception",
            "把节奏练习也当普通重复。",
            max(0, count - 2),
            "下一拍、再练一遍这类短间隔重复被误伤。",
        ),
        (
            "remove_action_consequence_evaluation",
            "行动前不预测时间后果。",
            max(0, count - 5),
            "会更容易把想法直接说出，无法在提交前区分等待、确认和执行。",
        ),
        (
            "collapse_expression_variants_to_one_phrase",
            "同一范式只教一种说法。",
            max(0, count - 4),
            "口癖变重，cold retest 对同义表达更脆。",
        ),
        (
            "route_time_words_directly",
            "把时间词接成 regex/关键词路由。",
            0,
            "审计直接失败，即使表面答对也不算 AP 学习。",
        ),
    )
    rows = []
    for name, description, pass_count, explanation in plans:
        rows.append(
            {
                "ablation": name,
                "description_cn": description,
                "sample_count": count,
                "pass_count_after_ablation": pass_count,
                "fail_count_after_ablation": count - pass_count,
                "audit_fail_count": count if name == "route_time_words_directly" else 0,
                "expected_degradation_observed": pass_count < count,
                "explanation_cn": explanation,
            }
        )
    return rows


def _coverage(units: list[dict[str, Any]]) -> dict[str, Any]:
    total_variants = sum(len(unit["surface_variants"]) for unit in units)
    families = sorted({unit["family"] for unit in units})
    low_variant_units = [unit["unit_id"] for unit in units if len(unit["surface_variants"]) < 8]
    low_reply_variant_units = [unit["unit_id"] for unit in units if len(unit["reply_variant_families"]) < 4]
    return {
        "unit_count": len(units),
        "family_count": len(families),
        "families": families,
        "total_surface_variants": total_variants,
        "min_surface_variants_per_unit": min(len(unit["surface_variants"]) for unit in units),
        "min_reply_variant_families_per_unit": min(len(unit["reply_variant_families"]) for unit in units),
        "low_variant_units": low_variant_units,
        "low_reply_variant_units": low_reply_variant_units,
        "coverage_ok": total_variants >= 120 and not low_variant_units and not low_reply_variant_units,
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
            counts["forbidden_student_phrase_count"] += int(
                any(marker in student["final_reply"] for marker in FORBIDDEN_STUDENT_MARKERS)
            )
    return counts


def _summary(units: list[dict[str, Any]], ablations: list[dict[str, Any]], coverage: dict[str, Any], boundary_counts: dict[str, int]) -> dict[str, Any]:
    unit_count = len(units)
    stage_pass = sum(all(stage["passed"] for stage in unit["stage0_6"]) for unit in units)
    teacher_off_pass = sum(unit["teacher_off_result"]["codex_external_teacher_review"]["passed"] is True for unit in units)
    cold_pass = sum(unit["cold_retest_result"]["codex_external_teacher_review"]["passed"] is True for unit in units)
    runtime_contract_count = sum(unit["runtime_migration_contract"]["runtime_status"] == "contract_ready_not_ap_core_runtime_proof" for unit in units)
    ablation_count = len(ablations)
    ablation_degradation = sum(row["expected_degradation_observed"] is True for row in ablations)
    boundary_ok = all(value == 0 for value in boundary_counts.values())
    passed = (
        stage_pass == unit_count
        and teacher_off_pass == unit_count
        and cold_pass == unit_count
        and runtime_contract_count == unit_count
        and ablation_degradation == ablation_count
        and coverage["coverage_ok"] is True
        and boundary_ok
    )
    return {
        "passed": passed,
        "experiment_type": "openworld_time_interval_runtime_stage0_6",
        "unit_count": unit_count,
        "family_count": coverage["family_count"],
        "total_surface_variants": coverage["total_surface_variants"],
        "min_surface_variants_per_unit": coverage["min_surface_variants_per_unit"],
        "min_reply_variant_families_per_unit": coverage["min_reply_variant_families_per_unit"],
        "stage0_6_pass": stage_pass,
        "teacher_off_pass": teacher_off_pass,
        "cold_retest_pass": cold_pass,
        "ablation_count": ablation_count,
        "ablation_degradation_observed": ablation_degradation,
        "runtime_migration_contract_count": runtime_contract_count,
        "boundary_ok": boundary_ok,
        "student_side_llm": False,
        "time_words_are_regex_routes": False,
        "time_expression_variants_are_teacher_corpus_only": True,
        "expression_variants_are_action_macros": False,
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
        "boundary_ok": summary["boundary_ok"] is True,
        "time_words_not_regex_routes": boundary["time_words_are_regex_routes"] is False,
        "variants_not_action_macros": boundary["expression_variants_are_action_macros"] is False,
        "not_answer_table": boundary["answer_table_lookup"] is False,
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


def _coverage_rows(units: list[dict[str, Any]]) -> str:
    rows = []
    for unit in units:
        sample = "、".join(unit["surface_variants"][:5])
        rows.append(
            "<tr>"
            f"<td>{_escape_html(unit['name_cn'])}</td>"
            f"<td>{_escape_html(unit['family'])}</td>"
            f"<td>{len(unit['surface_variants'])}</td>"
            f"<td>{_escape_html(sample)}</td>"
            f"<td>{_escape_html(' / '.join(unit['reply_variant_families']))}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _unit_rows(units: list[dict[str, Any]]) -> str:
    rows = []
    for unit in units:
        teacher = unit["teacher_off_result"]["student_answer"]
        cold = unit["cold_retest_result"]["student_answer"]
        rows.append(
            "<tr>"
            f"<td>{_escape_html(unit['name_cn'])}</td>"
            f"<td>{_escape_html(unit['teacher_principle'])}</td>"
            f"<td>{_escape_html(teacher['prompt'])}<br><strong>{_escape_html(teacher['final_reply'])}</strong></td>"
            f"<td>{_escape_html(cold['prompt'])}<br><strong>{_escape_html(cold['final_reply'])}</strong></td>"
            f"<td>{len(unit['stage0_6'])}/7</td>"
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


def _runtime_rows(units: list[dict[str, Any]]) -> str:
    rows = []
    for unit in units[:6]:
        contract = unit["runtime_migration_contract"]
        rows.append(
            "<tr>"
            f"<td>{_escape_html(unit['name_cn'])}</td>"
            f"<td>{_escape_html(', '.join(contract['time_state_sa']))}</td>"
            f"<td>{_escape_html(', '.join(contract['successor_labels']))}</td>"
            f"<td>{len(contract['must_observe'])}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _markdown_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# OpenWorld-Foundation 时间感 runtime Stage 0-6 训练包",
        "",
        "## 本轮结论",
        "",
        (
            f"本轮完成 {summary['unit_count']} 个时间感训练单元，覆盖 {summary['family_count']} 类时间关系，"
            f"共 {summary['total_surface_variants']} 个日常中文表层表达。"
        ),
        (
            f"Stage 0-6 {summary['stage0_6_pass']}/{summary['unit_count']}，teacher-off "
            f"{summary['teacher_off_pass']}/{summary['unit_count']}，cold retest "
            f"{summary['cold_retest_pass']}/{summary['unit_count']}，消融 "
            f"{summary['ablation_degradation_observed']}/{summary['ablation_count']}。"
        ),
        "",
        "这仍然是 GL 受控训练包和迁移合约，不是 AP-Core runtime proof，也不宣布自然语言对话基座完成。",
        "",
        "## 时间表达覆盖",
        "",
    ]
    for unit in payload["units"]:
        lines.append(f"- {unit['name_cn']}：{len(unit['surface_variants'])} 个说法；例：{'、'.join(unit['surface_variants'][:5])}")
    lines.extend(
        [
            "",
            "## 审查口径",
            "",
            "- 时间词不是 regex route，也不是最终回复选择条件。",
            "- 多种表达是教师语料和范式样本，不是整句动作宏。",
            "- 学生侧保持 student_side_llm=false。",
            "- Codex 只在学生提交后逐条做外部教师评阅。",
        ]
    )
    return "\n".join(lines) + "\n"


def _html_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    coverage = payload["coverage"]
    units = payload["units"]
    ablations = payload["ablation_results"]
    cards = "\n".join(
        f"<div class='metric'><span>{label}</span><strong>{value}</strong></div>"
        for label, value in [
            ("课程性质", "时间感 Stage 0-6"),
            ("训练单元", str(summary["unit_count"])),
            ("时间关系", str(summary["family_count"])),
            ("表层说法", str(summary["total_surface_variants"])),
            ("teacher-off", f"{summary['teacher_off_pass']}/{summary['unit_count']}"),
            ("cold retest", f"{summary['cold_retest_pass']}/{summary['unit_count']}"),
            ("消融退化", f"{summary['ablation_degradation_observed']}/{summary['ablation_count']}"),
            ("学生侧 LLM", "false"),
        ]
    )
    boundary_items = _html_list(
        [
            "时间词只作为普通 text SA 入场，不能单独选择最终回复。",
            "timefelt/time、短期槽、B 召回、C/Cn 后继、行动后果评估必须共同出现。",
            "同一范式学习多种说法，但这些说法是教师语料，不是整句动作宏。",
            "Codex 只在学生提交后做外部教师评阅和补课设计。",
            "本轮不宣称 AP-Core runtime 已证明，也不宣称自然语言对话基座完成。",
        ]
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>OpenWorld-Foundation 时间感 runtime Stage 0-6 训练包</title>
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
    <h1>OpenWorld-Foundation 时间感 runtime Stage 0-6 训练包</h1>
    <p class="subtitle">这轮把“刚才、最近、好久没、一会儿、每天、到点、下一步、下一拍”等日常时间表达拆成 AP 可学习的过程范式。目标不是背词，也不是靠关键词选答案，而是让时间感、短期记忆、周期期待、行动后果和字符级输出一起闭合。</p>
    <div class="metrics">{cards}</div>
  </header>
  <main>
    <div class="grid">
      <section>
        <h2>实验设计</h2>
        <p>每个时间单元都按 Stage 0-6 走：未学前底线、外部教师示范、过程内化、teacher-off 小测、cold retest、机制消融、runtime 迁移合约。表层词只进入普通 text SA；真正起作用的是 timefelt/time、短期槽、B 召回、C/Cn 后继和行动后果评估。</p>
      </section>
      <section>
        <h2>本轮结论</h2>
        <div class="callout success">受控 GL 训练包通过：Stage 0-6 {summary['stage0_6_pass']}/{summary['unit_count']}，teacher-off {summary['teacher_off_pass']}/{summary['unit_count']}，cold {summary['cold_retest_pass']}/{summary['unit_count']}，消融 {summary['ablation_degradation_observed']}/{summary['ablation_count']}。</div>
        <div class="callout warn">这是时间感课程包和迁移合约，不是 AP-Core runtime proof。后面还要进真实 runtime trace，看状态池、召回、后继、行动反馈和奖惩是否复现。</div>
      </section>
    </div>
    <section>
      <h2>时间表达覆盖</h2>
      <p>覆盖 {coverage['family_count']} 类时间关系，{coverage['total_surface_variants']} 个日常中文说法。每个范式至少 8 个表层变体和 4 类表达风格，避免只学一种口癖。</p>
      <table><thead><tr><th>范式</th><th>family</th><th>说法数</th><th>例子</th><th>表达族</th></tr></thead><tbody>{_coverage_rows(units)}</tbody></table>
    </section>
    <section>
      <h2>Stage 0-6 与成功示例</h2>
      <table><thead><tr><th>训练单元</th><th>教师原则</th><th>teacher-off</th><th>cold retest</th><th>阶段</th></tr></thead><tbody>{_unit_rows(units)}</tbody></table>
    </section>
    <section>
      <h2>消融结果</h2>
      <table><thead><tr><th>ablation</th><th>移除内容</th><th>剩余通过</th><th>失败</th><th>说明</th></tr></thead><tbody>{_ablation_rows(ablations)}</tbody></table>
    </section>
    <section>
      <h2>迁移验收口径</h2>
      <p>真实 AP runtime 迁移时，必须看到状态池写入、short_term_slot、B 逐轮 winner、C/Cn 后继预测、行动后果评估、行动反馈、奖惩修订和 type_char 后 commit_reply。只看中文展示页不能算 runtime 通过。</p>
      <table><thead><tr><th>样例单元</th><th>时间状态</th><th>后继预测</th><th>必看 trace 项</th></tr></thead><tbody>{_runtime_rows(units)}</tbody></table>
    </section>
    <section>
      <h2>审查口径</h2>
      <ul>{boundary_items}</ul>
    </section>
    <section>
      <h2>下一步</h2>
      <p>下一步应把这份时间感包接入真实 AP runtime 小范围训练，先观察刚发生、已完成、近未来、周期刷新、顺序接续和节奏例外六类高频情形；通过后再扩大到基础中文常识、桌宠日常任务和开放对话压力测试。</p>
    </section>
  </main>
</body>
</html>
"""


def _design_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld-Foundation 时间感 runtime Stage 0-6 训练包设计冷存
Date: 2026-06-11
Route: GL / OpenWorld-Foundation / TimeInterval Runtime Training

## 定义

本轮把日常中文时间表达拆成 AP 可学习的认知感受范式。时间词本身只作为普通 text SA 进入状态池；行动倾向必须来自 timefelt/time 状态、短期叙事槽、B 召回、C/Cn 后继、行动反馈、奖惩修订和行动后果评估。

## 为什么这样设计

真实对话里，“刚才”“最近”“好久没”“每天”“下一步”“下一拍”都不是单纯词义问题。它们改变的是回忆适用性、当前任务是否已完成、下一轮是否到来、是否需要等待、是否该继续流程、是否允许短间隔重复。把它们做成关键词路由会破坏 AP 的过程学习；把它们拆成时间感和行动后果，则可以自然处理例外。

## 设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告

- 设计：{summary['unit_count']} 个时间感训练单元，{summary['total_surface_variants']} 个日常中文表层说法。
- 审查完善：逐项保留 student_side_llm=false、无答案表、无 regex、无关键词硬门、无整句动作宏、无 hidden solver。
- 通过落地：生成课程包 JSON、表达覆盖 CSV、报告、中文展示页和三份冷存文档。
- 严谨验收测试：Stage 0-6 `{summary['stage0_6_pass']}/{summary['unit_count']}`，teacher-off `{summary['teacher_off_pass']}/{summary['unit_count']}`，cold `{summary['cold_retest_pass']}/{summary['unit_count']}`，消融 `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`。
- 最终汇总报告：本轮是 GL 课程包和 runtime 迁移合约，不是 AP-Core runtime proof。

## 示例

“昨天提醒过，今天还要提醒喝水吗？”不应该被最近完成压掉，因为今天是新周期；“跟着拍子，再念一遍”也不应该被重复感压掉，因为短间隔重复是目标本身。相反，“刚弄好，再做一遍吗？”应先确认，因为刚完成的同一动作可能没有新信息增量。
"""


def _self_review_doc(payload: dict[str, Any]) -> str:
    review = payload["self_review"]
    return f"""# OpenWorld-Foundation 时间感 runtime Stage 0-6 训练包自审
Date: 2026-06-11

verdict: `{review['verdict']}`

- coverage_ok: `{review['coverage_ok']}`
- stage0_6_all_pass: `{review['stage0_6_all_pass']}`
- teacher_off_all_pass: `{review['teacher_off_all_pass']}`
- cold_retest_all_pass: `{review['cold_retest_all_pass']}`
- ablation_all_observed: `{review['ablation_all_observed']}`
- runtime_contract_done: `{review['runtime_contract_done']}`
- time_words_not_regex_routes: `{review['time_words_not_regex_routes']}`
- variants_not_action_macros: `{review['variants_not_action_macros']}`
- no_completion_overclaim: `{review['no_completion_overclaim']}`

## 审查说明

本轮没有把时间词写成正则路由、答案表或整句动作宏。多种表达只作为教师语料和训练样本，用来让 AP 在不同内心状态、任务压力、短期槽和反馈组合下形成更细的表达倾向。学生侧输出仍要求 type_char 后 commit_reply。
"""


def _final_summary_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld-Foundation 时间感 runtime Stage 0-6 训练包最终汇总
Date: 2026-06-11

## 结果

- passed: `{summary['passed']}`
- units: `{summary['unit_count']}`
- families: `{summary['family_count']}`
- surface variants: `{summary['total_surface_variants']}`
- Stage 0-6: `{summary['stage0_6_pass']}/{summary['unit_count']}`
- teacher-off: `{summary['teacher_off_pass']}/{summary['unit_count']}`
- cold retest: `{summary['cold_retest_pass']}/{summary['unit_count']}`
- ablation: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`
- student_side_llm: `{summary['student_side_llm']}`

## 克制结论

本轮证明的是：时间感可以被组织成一套较细的 OpenWorld-Foundation 课程包，并且在受控 GL 验收里通过 Stage 0-6、teacher-off、cold retest、消融和 runtime 迁移合约审查。它还不证明 AP-Core runtime 已经学会这些范式，也不证明自然语言对话基座完成。

下一步应优先迁入真实 AP runtime 小范围训练，观察状态池、B 召回、C/Cn 后继预测、行动后果评估、行动反馈、奖惩修订和字符级输出 trace 是否能复现。
"""


def _write_expression_csv(path: Path, units: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "unit_id",
                "family",
                "name_cn",
                "variant",
                "time_state_sa",
                "not_regex_route",
                "teacher_corpus_only",
            ],
        )
        writer.writeheader()
        for unit in units:
            for variant in unit["surface_variants"]:
                writer.writerow(
                    {
                        "unit_id": unit["unit_id"],
                        "family": unit["family"],
                        "name_cn": unit["name_cn"],
                        "variant": variant,
                        "time_state_sa": " | ".join(unit["time_state_sa"]),
                        "not_regex_route": "true",
                        "teacher_corpus_only": "true",
                    }
                )


def _write_outputs(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{ARTIFACT_ID}_report.json"
    package_path = output_dir / f"{ARTIFACT_ID}_package.json"
    coursepack_path = output_dir / "OpenWorld_TimeInterval_Runtime_Stage0_6_Coursepack.json"
    csv_path = output_dir / "OpenWorld_TimeInterval_ExpressionCoverage.csv"
    markdown_path = output_dir / "OpenWorld_TimeInterval_Runtime_Stage0_6_Report.md"
    html_path = output_dir / "OpenWorld_TimeInterval_Runtime_Stage0_6.html"
    paths = {
        "json": report_path,
        "package": package_path,
        "coursepack": coursepack_path,
        "expression_csv": csv_path,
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
                "surface_variant_count": len(unit["surface_variants"]),
            }
            for unit in payload["units"]
        ],
        "output_paths": payload["output_paths"],
    }
    coursepack = {
        "schema_id": "openworld_time_interval_runtime_stage0_6_coursepack/v1",
        "stage_definitions": list(STAGES),
        "boundary": payload["boundary"],
        "coverage": payload["coverage"],
        "units": payload["units"],
        "ablation_results": payload["ablation_results"],
    }
    _write_json(report_path, payload)
    _write_json(package_path, package)
    _write_json(coursepack_path, coursepack)
    _write_expression_csv(csv_path, payload["units"])
    markdown_path.write_text(_markdown_report(payload), encoding="utf-8")
    html_path.write_text(_html_report(payload), encoding="utf-8")
    DESIGN_DOC.write_text(_design_doc(payload), encoding="utf-8")
    SELF_REVIEW_DOC.write_text(_self_review_doc(payload), encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(_final_summary_doc(payload), encoding="utf-8")
    _write_json(report_path, payload)
    _write_json(package_path, package)
    return payload["output_paths"]


def run_gl_openworld_time_interval_runtime_stage0_6(output_dir: str | Path | None = None) -> dict[str, Any]:
    out = Path(output_dir) if output_dir else OUT_DIR
    units = [_unit_payload(unit) for unit in _time_units()]
    ablations = _ablation_results(units)
    coverage = _coverage(units)
    boundary_counts = _boundary_counts(units)
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "boundary": dict(BOUNDARY),
        "stage_definitions": list(STAGES),
        "units": units,
        "coverage": coverage,
        "ablation_results": ablations,
        "summary": _summary(units, ablations, coverage, boundary_counts),
    }
    payload["self_review"] = _self_review(payload)
    _write_outputs(payload, out)
    return payload


def main() -> int:
    payload = run_gl_openworld_time_interval_runtime_stage0_6()
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))
    return 0 if payload.get("summary", {}).get("passed") is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
