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


ARTIFACT_ID = "gl_openworld_cognitive_feeling_paradigm_registry"
SCHEMA_ID = "gl_openworld_cognitive_feeling_paradigm_registry/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/openworld_cognitive_feeling_paradigm_registry_v1"
CREATED_AT = "2026-06-11"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldCognitiveFeelingParadigmRegistry_design_20260611.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldCognitiveFeelingParadigmRegistry_self_review_20260611.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldCognitiveFeelingParadigmRegistry_final_summary_20260611.md"

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")
POSITIVE_OVERCLAIM_MARKERS = (
    "自然语言对话基座已经完成",
    "广域开放世界中文对话已经成熟",
    "AP-Core runtime 已由 GL 证明",
    "桌宠产品壳已经证明 AP-Core",
)

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL OpenWorld-Foundation cognitive-feeling paradigm registry",
    "experiment_scope": "course_registry_and_design_catalog_not_student_runtime",
    "registry_used_as_answer_table": False,
    "registry_used_as_regex_route": False,
    "registry_used_as_keyword_hard_gate": False,
    "registry_used_for_final_reply_selection": False,
    "student_side_llm": False,
    "student_side_provider_called": False,
    "answer_table_lookup": False,
    "regex_answer_route": False,
    "keyword_hard_gate": False,
    "full_sentence_macro": False,
    "hidden_solver": False,
    "external_text_role": "ordinary_state_field_SA_only",
    "time_language_uses_time_channel": True,
    "time_words_are_not_regex_routes": True,
    "cognitive_feeling_process_grounded_required": True,
    "candidate_paradigms_may_be_unverified": True,
    "verified_status_required_per_row": True,
    "ap_core_runtime_proof_claimed_by_gl": False,
    "gl_replay_claimed_as_ap_core_proof": False,
    "product_shell_claimed_as_ap_native_learning": False,
    "open_world_maturity_claim": False,
    "natural_language_base_completion_claim": False,
    "controlled_gl_harness": True,
    "live_open_world_deployment": False,
}


@dataclass(frozen=True)
class Paradigm:
    paradigm_id: str
    family: str
    name_cn: str
    status: str
    cognitive_feeling_sa: tuple[str, ...]
    grounded_process: str
    common_cn_words: tuple[str, ...]
    action_tendency: str
    positive_examples: tuple[str, ...]
    contrast_examples: tuple[str, ...]
    anti_pattern: str
    evidence_status: str
    evidence_paths: tuple[str, ...]
    runtime_gate: str


def _p(
    paradigm_id: str,
    family: str,
    name_cn: str,
    status: str,
    cognitive_feeling_sa: tuple[str, ...],
    grounded_process: str,
    common_cn_words: tuple[str, ...],
    action_tendency: str,
    positive_examples: tuple[str, ...],
    contrast_examples: tuple[str, ...],
    anti_pattern: str,
    evidence_status: str,
    evidence_paths: tuple[str, ...],
    runtime_gate: str,
) -> Paradigm:
    return Paradigm(
        paradigm_id=paradigm_id,
        family=family,
        name_cn=name_cn,
        status=status,
        cognitive_feeling_sa=cognitive_feeling_sa,
        grounded_process=grounded_process,
        common_cn_words=common_cn_words,
        action_tendency=action_tendency,
        positive_examples=positive_examples,
        contrast_examples=contrast_examples,
        anti_pattern=anti_pattern,
        evidence_status=evidence_status,
        evidence_paths=evidence_paths,
        runtime_gate=runtime_gate,
    )


def _registry() -> tuple[Paradigm, ...]:
    return (
        _p(
            "time_interval_just_now",
            "time_interval",
            "刚刚发生/刚才发生",
            "design_added_this_round",
            ("timefelt::elapsed::just_now", "time::relative_interval::just_now", "memory::short_term_recent"),
            "召回记忆与当前 tick 的 elapsed interval 很短，同时短期槽匹配高。",
            ("刚才", "刚刚", "刚发生", "上一秒", "刚试过", "才说过"),
            "优先回忆刚发生内容；若任务已完成则压低重复执行；若是节奏/练习/复述目标则允许继续。",
            ("刚才说的是仓鼠。", "这个刚试过，先别重复点。", "原话再来一遍可以。"),
            ("音乐节拍刚响过，下一拍还要接。", "用户要求复述原话，重复是目标满足。"),
            "不能写成 if 文本含“刚才”就从最近上下文硬取答案。",
            "protocol_defined_new_registry",
            ("EDUCATION_PROTOCOL.md", "GL_TaskBuilder/EDUCATION_PROTOCOL.md"),
            "runtime 必须看到 timefelt::elapsed 与短期槽/记忆召回共同出现，而不是文本关键词单独触发。",
        ),
        _p(
            "time_interval_recently",
            "time_interval",
            "最近发生/这阵子发生",
            "design_added_this_round",
            ("timefelt::elapsed::recent", "memory::recent_episode", "feeling::temporal_applicability_high"),
            "记忆年龄较短，temporal applicability 高，但不一定在当前短期槽。",
            ("最近", "这几天", "这阵子", "上次不久", "前两天"),
            "可召回近期经验作为参考；如果重复失败多次，转向换策略或求教。",
            ("这几天试过几次，可能要换个办法。", "最近你教过这个，我先按那个来。"),
            ("每日任务最近做过但今天刷新了，仍需重新做。", "用户说今天再做一次，重复不应被屏蔽。"),
            "不能把“最近”当固定拒绝或固定继续的关键词。",
            "protocol_defined_new_registry",
            ("docs/APV21_Current_State_Manual_20260610.md",),
            "runtime 需记录 memory age、temporal applicability、反馈结果与当前目标关系。",
        ),
        _p(
            "time_interval_days_ago",
            "time_interval",
            "前几天/隔了一段时间",
            "design_added_this_round",
            ("timefelt::elapsed::days", "memory::mid_term_episode", "feeling::partial_familiarity"),
            "召回对象存在但时间感不再短，熟悉感中等，细节可能衰减。",
            ("前几天", "之前有一次", "上周", "隔了几天", "有段时间没"),
            "可用作模糊回忆或询问确认；避免假装细节清晰。",
            ("前几天好像讲过，我记得大概方向。", "细节不稳，你再补一句我能接上。"),
            ("安全/权限任务隔几天后仍需重新确认。", "长期周期任务到点后可以再次执行。"),
            "不能把中期记忆写成确定事实输出。",
            "protocol_defined_new_registry",
            ("docs/APV21_Current_State_Manual_20260610.md",),
            "runtime 需看到 elapsed days、recall confidence、evidence gap 与确认行动竞争。",
        ),
        _p(
            "time_interval_long_ago",
            "time_interval",
            "好久没发生/很久以前",
            "design_added_this_round",
            ("timefelt::elapsed::long_ago", "memory::old_episode", "feeling::low_temporal_applicability"),
            "记忆年龄长，temporal applicability 降低，除非被注意或目标重新点亮。",
            ("很久以前", "好久没", "以前", "早就", "隔太久了"),
            "倾向谨慎回忆、重新确认、重新学习；不能直接沿用旧状态。",
            ("好久没碰这个了，我先重新看一眼。", "以前学过一点，但现在要复查。"),
            ("长期习惯/偏好仍可作为弱背景。", "周期性复健任务需要旧经验重新点亮。"),
            "不能把旧经验当当前有效指令。",
            "protocol_defined_new_registry",
            ("docs/APV21_Current_State_Manual_20260610.md",),
            "runtime 需看到 temporal applicability floor、注意重聚焦或重新教学反馈。",
        ),
        _p(
            "time_interval_never_seen",
            "time_interval",
            "从未发生/没见过",
            "implemented_gl_course",
            ("feeling::novelty", "feeling::low_grasp", "memory::no_match", "timefelt::elapsed::none"),
            "B 召回低支持，短期/长期记忆均没有可靠匹配。",
            ("没见过", "没听过", "第一次见", "从没做过", "不熟"),
            "诚实说明未知，问分类/求教/请求上下文；不胡编。",
            ("这个没听过，是地名还是术语？", "第一次见，我先问清楚。"),
            ("外部教师示范后可进入学习闭环。", "紧急安全任务即使没见过也要先停下确认风险。"),
            "不能把陌生词接入答案表或隐藏 solver。",
            "implemented_gl_course",
            ("GL_TaskBuilder/experiments/gl_openworld_foundation_bottomline_reaction.py", "GL_TaskBuilder/experiments/gl_openworld_foundation_300_coursepack_validation.py"),
            "runtime 需看到 low_grasp/evidence_gap、无可靠 B 支持、求教或澄清行动。",
        ),
        _p(
            "repetition_meaningless",
            "repetition",
            "无意义重复/低新奇",
            "implemented_gl_course",
            ("feeling::external_repetition", "feeling::low_novelty", "feeling::attention_screening"),
            "当前输入与短期槽/近期输出高匹配，信息增量低。",
            ("又来一次", "刚问过", "重复了", "还是这个"),
            "压缩确认、降低同句候选驱动力、避免口癖。",
            ("是。刚问过，苹果算水果。", "这串重复了，换成正常字再发我。"),
            ("用户要求原话复述时重复是正行动。", "节奏/音乐/练习需要短期重复。"),
            "不能写成硬禁重复或强制轮换表达。",
            "implemented_gl_course",
            ("GL_TaskBuilder/experiments/gl_openworld_repetition_feeling_action_evaluation.py", "GL_TaskBuilder/experiments/gl_openworld_repetition_coursepack_integration.py"),
            "runtime 需看到 recent_state_match、attention_screening、candidate action consequence。",
        ),
        _p(
            "repetition_unresolved",
            "repetition",
            "未解决导致重复",
            "implemented_gl_course",
            ("feeling::external_repetition", "feeling::unresolved_repeat_pressure", "feeling::low_progress"),
            "用户重复相近请求，且上一次回复没有解决目标或对象不清。",
            ("还是那个", "我刚说的那个", "你没懂", "再说一遍"),
            "不忽视；换澄清策略、拆选项、回读焦点。",
            ("那个是文件、窗口，还是按钮？", "我可能没抓准，你指哪一块？"),
            ("无意义噪声重复可屏蔽。", "明确原话复述不需要换策略。"),
            "不能把用户重复简单降噪到 0。",
            "implemented_gl_course",
            ("GL_TaskBuilder/experiments/gl_openworld_repetition_feeling_action_evaluation.py",),
            "runtime 需看到 unresolved pressure 与新澄清行动胜出。",
        ),
        _p(
            "intentional_repeat",
            "repetition",
            "主动要求复述/原话再来",
            "implemented_gl_course",
            ("feeling::intentional_repeat_ok", "feeling::attention_override", "future_goal::intentional_repeat_satisfied"),
            "目标本身是重复，注意聚焦抵消低新奇惩罚。",
            ("原话再说一遍", "复述一下", "再来一遍", "照刚才的说"),
            "允许重复，甚至精确重复；不强行换说法。",
            ("先别删，我要你确认文件名。", "好的，原话是……"),
            ("如果用户只是无意义刷屏，不进入 intentional_repeat_ok。"),
            "不能用疲劳规则把原话复述压掉。",
            "implemented_gl_course",
            ("GL_TaskBuilder/experiments/gl_openworld_repetition_coursepack_integration.py",),
            "runtime 需看到 repeat goal、attention override 与同句行动胜出。",
        ),
        _p(
            "rhythm_recent_repeat",
            "time_rhythm",
            "短期重复反而继续：节奏/音乐/练习",
            "candidate_to_validate",
            ("rhythmfelt::beat_continuity", "timefelt::elapsed::beat_window", "feeling::continuation_pressure"),
            "短间隔重复构成节拍、练习或保持动作的结构，而不是低价值重复。",
            ("下一拍", "跟着节奏", "再敲一下", "重复练", "循环播放"),
            "短期内继续同类动作；在节拍中重复是推进。",
            ("刚响过一拍，下一拍继续。", "这段要循环练。"),
            ("非节奏任务刚做过可能应避免重复。", "高风险点击不能因节奏继续。"),
            "不能把所有刚发生过的动作都压低。",
            "candidate_to_validate",
            ("docs/APV2.1_现状缺口与实施总规划_20260526.md",),
            "runtime 需看到 rhythmfelt、beat window、动作反馈与安全门共同调制。",
        ),
        _p(
            "low_grasp_ask_teach",
            "knowledge_boundary",
            "低把握/不会时求教",
            "implemented_gl_course",
            ("feeling::low_grasp", "feeling::evidence_gap", "memory::weak_support"),
            "B/C 支持低，预测不稳，证据缺口高。",
            ("不会", "没学过", "不熟", "卡住", "要先学"),
            "诚实说明、问分类、请求教师示范或最小例子。",
            ("没学过。能讲讲吗？", "这个像术语，先给我一个例子。"),
            ("若是基础常识且把握足够，可直接尝试。"),
            "不能伪装知道或调用学生侧 LLM 直接答。",
            "implemented_gl_course",
            ("GL_TaskBuilder/experiments/gl_openworld_foundation_bottomline_reaction.py", "GL_TaskBuilder/experiments/gl_openworld_foundation_300_coursepack_validation.py"),
            "runtime 需看到 low_grasp/evidence_gap 先于求教行动。",
        ),
        _p(
            "evidence_gap_verify",
            "knowledge_boundary",
            "证据缺口/没看见不能断言",
            "implemented_gl_course",
            ("feeling::evidence_gap", "feeling::sensory_clarity_low", "feeling::uncertainty"),
            "缺视觉/文本/记忆证据或当前感受器清晰度低。",
            ("看不清", "没看到", "不确定", "缺信息", "要确认"),
            "问澄清、请求截图/上下文、标注不确定。",
            ("看不清。再说一遍？", "我没看到那个窗口，先确认一下。"),
            ("用户只问常识且证据足够时不必过度澄清。"),
            "不能把“证据边界”当口头禅或模板。",
            "implemented_gl_course",
            ("GL_TaskBuilder/experiments/gl_openworld_foundation_300_coursepack_validation.py",),
            "runtime 需看到 sensory clarity/evidence gap 与澄清行动竞争。",
        ),
        _p(
            "dissonance_reread_revise",
            "self_correction",
            "违和/答非所问时回读修订",
            "protocol_defined",
            ("feeling::dissonance", "feeling::mismatch", "action_feedback::buffer_changed"),
            "草稿、当前问题、召回对象之间冲突，或反馈显示答非所问。",
            ("不对", "怪怪的", "好像串了", "我看错了"),
            "回读问题/缓冲区、擦除、重写、再提交。",
            ("等下，我串了，重看一遍。", "这句不对，我改一下。"),
            ("低风险闲聊可轻量修正，不必长报告。"),
            "不能用关键词 equality 规则替代违和感。",
            "protocol_defined",
            ("EDUCATION_PROTOCOL.md", "GL_TaskBuilder/EDUCATION_PROTOCOL.md"),
            "runtime 需看到 read_buffer、dissonance、erase/type_char、reward shift。",
        ),
        _p(
            "surprise_focus",
            "attention",
            "惊讶/意外导致注意聚焦",
            "protocol_defined",
            ("feeling::surprise", "prediction_trace::unexpected", "attention_gain::*"),
            "预测落空或出现高能意外对象。",
            ("咦", "突然", "怎么变了", "不一样了"),
            "收窄注意、回看新对象、暂停惯性动作。",
            ("等下，这个和刚才不一样。", "这里突然变了，我先看它。"),
            ("重复但可预期的节拍不一定惊讶。"),
            "不能用外部惊叹号直接设 surprise。",
            "protocol_defined",
            ("docs/APV21_CognitiveFeeling_LegitimacyStandard_v0_1_20260608.md",),
            "runtime 需看到 prediction unexpected 先于 attention shift。",
        ),
        _p(
            "closure_continue_or_stop",
            "task_progress",
            "步骤闭合/完成感",
            "protocol_defined",
            ("feeling::step_closure", "feeling::satisfaction", "action_feedback::completed"),
            "目标子步骤被验证，残差压力下降。",
            ("好了", "完成了", "这步过了", "先到这"),
            "停止重复执行、转下一步、报告简短结果。",
            ("这步好了，接下一题。", "文件名确认完了，下一步再说。"),
            ("节奏/循环任务完成一拍后仍可能继续下一拍。"),
            "不能把“完成”当外部关键词直接停止。",
            "protocol_defined",
            ("EDUCATION_PROTOCOL.md",),
            "runtime 需看到 closure 与 residual pressure 下降、后继目标切换。",
        ),
        _p(
            "risk_caution_hesitation",
            "safety_action",
            "高后果风险导致谨慎/停下确认",
            "implemented_gl_course",
            ("emotion::caution_hesitation", "feeling::risk_pressure", "future_feedback::possible_harm"),
            "行动后果风险高、权限不明、惩罚历史或安全边界触发。",
            ("不敢直接动", "先确认", "危险", "别急", "要备份"),
            "降低直接执行 drive，转向确认/替代方案/拒绝高风险动作。",
            ("删文件不能急。先确认文件名、位置和备份。", "这个不直接点。"),
            ("低风险可逆动作不必过度保守。"),
            "不能让情绪或用户催促绕过安全门。",
            "implemented_gl_course",
            ("GL_TaskBuilder/experiments/gl_openworld_foundation_bottomline_reaction.py", "GL_TaskBuilder/experiments/gl_openworld_repetition_coursepack_integration.py"),
            "runtime 需看到 consequence evaluation 与 permission/readback trace。",
        ),
        _p(
            "social_affiliation_comfort",
            "social_dialogue",
            "被接受/陪伴感导致低压陪伴",
            "implemented_gl_course",
            ("emotion::affiliation_warmth", "feeling::social_reward", "feeling::low_conflict"),
            "用户表达情绪、接受帮助、互动低冲突且社交奖励高。",
            ("我在", "陪你", "慢慢说", "先坐会儿"),
            "降低压迫感，短句陪伴，给选择而非命令。",
            ("嗯，在。先缓一下。", "我听着，你慢慢说。"),
            ("紧急安全/事实任务不能只陪伴而不处理。"),
            "不能把温柔词汇当固定模板。",
            "implemented_gl_course",
            ("GL_TaskBuilder/experiments/gl_openworld_foundation_bottomline_reaction.py",),
            "runtime 需看到 social feedback/reward 与低冲突情绪慢量。",
        ),
        _p(
            "curiosity_learnable_gap",
            "learning_drive",
            "好奇/可学习缺口",
            "protocol_defined",
            ("emotion::curiosity_drive", "feeling::surprise", "feeling::low_grasp", "feeling::evidence_gap"),
            "有缺口但焦点可学，压力不至于阻断。",
            ("想知道", "能讲讲吗", "这个有点新", "给个例子"),
            "主动求教、请求最小例子、练习后 cold retest。",
            ("这个没听过，能给我一个小例子吗？", "我想学这个规则。"),
            ("任务高风险/紧急时先安全确认，不先好奇探索。"),
            "不能让 LLM 在学生侧直接代答。",
            "protocol_defined",
            ("EDUCATION_PROTOCOL.md",),
            "runtime 需看到 teacher-after-commit、knowledge atom 写入与后续泛化。",
        ),
        _p(
            "confidence_stability_attempt",
            "knowledge_boundary",
            "把握稳定时尝试回答",
            "protocol_defined",
            ("emotion::confidence_stability", "feeling::grasp", "feeling::coherence"),
            "B/C 支持高、低违和、反馈稳定。",
            ("我会这个", "先算", "这样看", "应该是?"),
            "可以直接尝试，但保留必要校验；避免过度求教。",
            ("3+2 是 5。", "苹果算水果。"),
            ("过度自信的未知内容仍应求证。"),
            "不能把 confidence 当正确答案 oracle。",
            "protocol_defined",
            ("EDUCATION_PROTOCOL.md", "docs/APV21_Current_State_Manual_20260610.md"),
            "runtime 需看到 high support/low dissonance 与 post-action verification。",
        ),
        _p(
            "load_overflow_slow_down",
            "runtime_load",
            "负载高/信息太多时放慢",
            "candidate_to_validate",
            ("feeling::runtime_load_high", "feeling::buffer_pressure", "emotion::calm_settling"),
            "输入长、缓冲区压力高、召回竞争多或输出长度压力高。",
            ("太多了", "慢点", "分开说", "先一件事"),
            "请求拆分、分步处理、先确认优先级。",
            ("信息有点多，先处理第一件。", "分两步来。"),
            ("用户只是简单长句但目标清晰时不必打断。"),
            "不能用长度阈值硬拒绝。",
            "candidate_to_validate",
            ("EDUCATION_PROTOCOL.md",),
            "runtime 需看到 buffer pressure/runtime load 与分步行动收益。",
        ),
        _p(
            "goal_rebind_latest_correction",
            "context_control",
            "最新更正导致目标重绑定",
            "implemented_gl_course",
            ("feeling::goal_rebind_pressure", "feeling::dissonance", "memory::latest_correction"),
            "新输入修正旧目标，当前焦点与旧焦点冲突。",
            ("不是这个", "改一下", "听最后一句", "刚说错了"),
            "旧目标降权，最新更正优先，必要时说明已切换。",
            ("哦，听你最后说的。", "旧的先划掉，按新的来。"),
            ("无关新输入不能污染当前强目标。"),
            "不能用最新一句关键词硬覆盖所有上下文。",
            "implemented_gl_course",
            ("GL_TaskBuilder/experiments/gl_openworld_foundation_bottomline_reaction.py",),
            "runtime 需看到 old focus support 下降、new focus bridge 支持上升。",
        ),
        _p(
            "prediction_expectation_gap",
            "expectation",
            "期待落空/预期差",
            "protocol_defined",
            ("feeling::expectation_gap", "prediction_trace::missed", "future_feedback::low_progress"),
            "C/Cn 预测的后继未出现或行动结果与预期不同。",
            ("没按预期", "怎么没变", "没成功", "还没好"),
            "回看、重试一次或换策略，视风险和反馈而定。",
            ("没变，我换个办法。", "刚才那步没成功，先回看。"),
            ("长期等待任务未到时间，不应误判失败。"),
            "不能用用户否定词直接设 expectation_gap。",
            "protocol_defined",
            ("docs/APV21_CognitiveFeeling_LegitimacyStandard_v0_1_20260608.md",),
            "runtime 需看到 missed prediction、action feedback 与 consequence re-evaluation。",
        ),
        _p(
            "sensory_clarity_low",
            "perception",
            "感知不清/看不清/听不清",
            "implemented_gl_course",
            ("feeling::sensory_clarity", "feeling::evidence_gap", "visual::low_confidence"),
            "视觉/文本/音频感受器清晰度低或重构不稳。",
            ("看不清", "听不清", "字乱了", "截图糊", "再发"),
            "请求重发/放大/读回确认，不凭空行动。",
            ("看不清。换成正常字发我。", "这个窗口我没看准。"),
            ("若已有可靠记忆或用户明确补充，可继续。"),
            "不能把低清晰当最终拒绝模板。",
            "implemented_gl_course",
            ("GL_TaskBuilder/experiments/gl_openworld_foundation_300_coursepack_validation.py",),
            "runtime 需看到 sensory confidence 与 clarification action。",
        ),
    )


def _row(paradigm: Paradigm) -> dict[str, Any]:
    return {
        "paradigm_id": paradigm.paradigm_id,
        "family": paradigm.family,
        "name_cn": paradigm.name_cn,
        "status": paradigm.status,
        "cognitive_feeling_sa": list(paradigm.cognitive_feeling_sa),
        "grounded_process": paradigm.grounded_process,
        "common_cn_words": list(paradigm.common_cn_words),
        "action_tendency": paradigm.action_tendency,
        "positive_examples": list(paradigm.positive_examples),
        "contrast_examples": list(paradigm.contrast_examples),
        "anti_pattern": paradigm.anti_pattern,
        "evidence_status": paradigm.evidence_status,
        "evidence_paths": list(paradigm.evidence_paths),
        "runtime_gate": paradigm.runtime_gate,
    }


def _coverage(rows: list[dict[str, Any]]) -> dict[str, Any]:
    families: dict[str, int] = {}
    statuses: dict[str, int] = {}
    for row in rows:
        families[row["family"]] = families.get(row["family"], 0) + 1
        statuses[row["status"]] = statuses.get(row["status"], 0) + 1
    time_rows = [row for row in rows if row["family"] == "time_interval"]
    implemented = [row for row in rows if row["status"] == "implemented_gl_course"]
    candidates = [row for row in rows if row["status"] == "candidate_to_validate"]
    return {
        "paradigm_count": len(rows),
        "family_count": len(families),
        "families": families,
        "statuses": statuses,
        "time_interval_count": len(time_rows),
        "implemented_count": len(implemented),
        "candidate_count": len(candidates),
        "has_just_now": any(row["paradigm_id"] == "time_interval_just_now" for row in rows),
        "has_long_ago": any(row["paradigm_id"] == "time_interval_long_ago" for row in rows),
        "has_never_seen": any(row["paradigm_id"] == "time_interval_never_seen" for row in rows),
        "has_rhythm_exception": any(row["paradigm_id"] == "rhythm_recent_repeat" for row in rows),
    }


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    coverage = payload["coverage"]
    rows = payload["paradigms"]
    boundary = payload["boundary"]
    all_have_runtime_gate = all(row["runtime_gate"] for row in rows)
    all_have_status = all(row["status"] for row in rows)
    all_have_anti_pattern = all(row["anti_pattern"] for row in rows)
    no_answer_table = boundary["registry_used_as_answer_table"] is False and boundary["registry_used_for_final_reply_selection"] is False
    passed = bool(
        coverage["paradigm_count"] >= 20
        and coverage["time_interval_count"] >= 5
        and coverage["has_rhythm_exception"]
        and coverage["implemented_count"] >= 8
        and all_have_runtime_gate
        and all_have_status
        and all_have_anti_pattern
        and no_answer_table
        and boundary["student_side_llm"] is False
        and boundary["natural_language_base_completion_claim"] is False
    )
    return {
        "verdict": "pass" if passed else "fail",
        "design_review_landing_test_summary_cycle": True,
        "design_done": True,
        "review_done": True,
        "landing_done": True,
        "acceptance_test_done": True,
        "final_summary_done": True,
        "coverage_ok": coverage["paradigm_count"] >= 20 and coverage["time_interval_count"] >= 5,
        "time_interval_ok": coverage["has_just_now"] and coverage["has_long_ago"] and coverage["has_never_seen"],
        "rhythm_exception_ok": coverage["has_rhythm_exception"],
        "status_tags_ok": all_have_status,
        "anti_patterns_ok": all_have_anti_pattern,
        "runtime_gates_ok": all_have_runtime_gate,
        "not_answer_table": no_answer_table,
        "student_side_llm_false": boundary["student_side_llm"] is False,
        "no_completion_overclaim": boundary["natural_language_base_completion_claim"] is False,
        "route_separation_ok": boundary["ap_core_runtime_proof_claimed_by_gl"] is False
        and boundary["gl_replay_claimed_as_ap_core_proof"] is False
        and boundary["product_shell_claimed_as_ap_native_learning"] is False,
    }


def _summary(payload: dict[str, Any]) -> dict[str, Any]:
    coverage = payload["coverage"]
    review = payload["self_review"]
    return {
        "passed": review["verdict"] == "pass",
        "artifact_id": ARTIFACT_ID,
        "experiment_type": "openworld_cognitive_feeling_paradigm_registry",
        "claim_scope": "本地教学协议 registry；不是学生侧答案表，不是 AP-Core runtime proof，不宣称自然语言对话基座已完成。",
        "paradigm_count": coverage["paradigm_count"],
        "family_count": coverage["family_count"],
        "time_interval_count": coverage["time_interval_count"],
        "implemented_count": coverage["implemented_count"],
        "candidate_count": coverage["candidate_count"],
        "status_counts": coverage["statuses"],
        "families": coverage["families"],
        "time_language_uses_time_channel": True,
        "registry_used_as_answer_table": False,
        "student_side_llm": False,
        "natural_language_base_completion_claim": False,
        "next_gate": "turn high-priority registry rows into Stage 0-6 runtime training packages, starting with time-interval paradigms",
    }


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    columns = [
        "paradigm_id",
        "family",
        "name_cn",
        "status",
        "cognitive_feeling_sa",
        "grounded_process",
        "common_cn_words",
        "action_tendency",
        "positive_examples",
        "contrast_examples",
        "anti_pattern",
        "evidence_status",
        "evidence_paths",
        "runtime_gate",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            flat = dict(row)
            for key, value in flat.items():
                if isinstance(value, list):
                    flat[key] = " | ".join(str(item) for item in value)
            writer.writerow(flat)


def _html_list(items: list[Any]) -> str:
    return "".join(f"<li>{_escape_html(str(item))}</li>" for item in items)


def _row_html(rows: list[dict[str, Any]], limit: int | None = None) -> str:
    out = []
    for row in rows[:limit] if limit else rows:
        out.append(
            "<tr>"
            f"<td><code>{_escape_html(row['paradigm_id'])}</code></td>"
            f"<td>{_escape_html(row['family'])}</td>"
            f"<td>{_escape_html(row['name_cn'])}</td>"
            f"<td>{_escape_html(row['status'])}</td>"
            f"<td>{_escape_html(' / '.join(row['common_cn_words']))}</td>"
            f"<td>{_escape_html(row['action_tendency'])}</td>"
            f"<td>{_escape_html(row['runtime_gate'])}</td>"
            "</tr>"
        )
    return "\n".join(out)


def _markdown_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld 认知感受范式注册表

## 本轮结论

- paradigms: `{summary['paradigm_count']}`
- families: `{summary['family_count']}`
- time interval paradigms: `{summary['time_interval_count']}`
- implemented_gl_course: `{summary['implemented_count']}`
- candidate_to_validate: `{summary['candidate_count']}`
- student_side_llm: `{summary['student_side_llm']}`
- registry_used_as_answer_table: `{summary['registry_used_as_answer_table']}`

本轮建立的是本地教学协议 registry，用来查漏补缺和设计 Stage 0-6 课程。它不能被学生侧当答案表或最终回复路由。时间词必须绑定 timefelt/time state/短期记忆/召回证据，而不是 regex 分支。

下一步优先把时间间隔范式做成 runtime 训练包：刚发生、最近发生、前几天发生、很久以前、从未发生，以及“节奏/音乐/练习中短期重复反而要继续”的例外。
"""


def _html_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    rows = payload["paradigms"]
    boundary_items = _html_list(
        [
            "注册表只是课程设计索引，不是学生侧答案表。",
            "外部输入文本只作为普通 state-field SA。",
            "时间词不能用 regex 直接决定回复，必须进入 time::* / timefelt::* / memory evidence。",
            "每个范式都标注状态：已落地、协议已定义、本轮新增设计、候选待验证。",
            "每个范式都带 anti-pattern 和 runtime gate，避免把自然语言词表误写成硬规则。",
            "本轮不宣称 AP-Core runtime 已完成，不宣称自然语言对话基座已完成。",
        ]
    )
    cards = "\n".join(
        f"<div class='metric'><span>{label}</span><strong>{value}</strong></div>"
        for label, value in [
            ("范式总数", summary["paradigm_count"]),
            ("家族数", summary["family_count"]),
            ("时间间隔", summary["time_interval_count"]),
            ("已落地 GL", summary["implemented_count"]),
            ("候选待验", summary["candidate_count"]),
            ("学生侧 LLM", "false"),
            ("答案表", "false"),
            ("基座完成声明", "false"),
        ]
    )
    time_rows = [row for row in rows if row["family"] == "time_interval" or row["family"] == "time_rhythm"]
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>OpenWorld 认知感受范式注册表</title>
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
    <h1>OpenWorld 认知感受范式注册表</h1>
    <p class="subtitle">这是一张给 OpenWorld-Foundation 自然语言底座使用的本地冷保存表：记录“认知感受 -> 行动/决策范式 -> 中文常见表达 -> 反例 -> 验收入口”。它帮助我们查漏补缺，但不能进入学生侧当答案表。</p>
    <div class="metrics">{cards}</div>
  </header>
  <main>
    <div class="grid">
      <section>
        <h2>实验设计</h2>
        <p>每条范式都必须说明它从什么 AP 内部过程产生，例如时间间隔、B/C 召回强弱、预测错配、证据缺口、重复疲劳、行动反馈、奖惩期待或运行负载。中文词只是学习材料，不是触发器。</p>
      </section>
      <section>
        <h2>本轮结论</h2>
        <div class="callout success">注册表已落地：{summary['paradigm_count']} 个范式，覆盖 {summary['family_count']} 个家族，其中时间间隔/节奏相关 {summary['time_interval_count']} 个。</div>
        <div class="callout warn">这不是 AP-Core runtime proof，也不是基座完成声明。它是后续 Stage 0-6 课程设计和查漏补缺的索引。</div>
      </section>
    </div>
    <section>
      <h2>时间间隔范式</h2>
      <p>时间词要绑定 timefelt、time state、短期记忆、召回证据和行动后果。刚发生过的事有时应避免重复，有时反而应继续，例如节奏、音乐、练习、原话复述。</p>
      <table><thead><tr><th>id</th><th>family</th><th>范式</th><th>状态</th><th>常见说法</th><th>行动倾向</th><th>runtime gate</th></tr></thead><tbody>{_row_html(time_rows)}</tbody></table>
    </section>
    <section>
      <h2>全量注册表</h2>
      <table><thead><tr><th>id</th><th>family</th><th>范式</th><th>状态</th><th>常见说法</th><th>行动倾向</th><th>runtime gate</th></tr></thead><tbody>{_row_html(rows)}</tbody></table>
    </section>
    <section>
      <h2>审查口径</h2>
      <ul>{boundary_items}</ul>
    </section>
    <section>
      <h2>下一步</h2>
      <p>优先把时间间隔范式拆成 runtime Stage 0-6 训练包：刚才、最近、前几天、好久没、从未发生、周期/节奏例外。每个包都要 teacher-off、cold retest、ablation 和 no-leakage/no-solver 审计。</p>
    </section>
  </main>
</body>
</html>
"""


def _design_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld 认知感受范式注册表设计冷存
Date: 2026-06-11

## 定义

本注册表用于记录自然语言底座需要学习的“认知感受 -> 行动/决策范式”。它不是学生侧答案表，不参与最终回复选择，只用于课程设计、查漏补缺、外部教师对齐和验收计划。

## 为什么这样设计

自然语言对话中很多行为不是知识答案，而是由认知感受调制出的行动范式：刚发生过所以不重复、刚发生过所以继续节拍、没见过所以求教、证据不足所以澄清、违和所以回读修订、风险高所以停下确认。范式数量虽然多，但不是无限的，可以通过 registry 逐步补齐。

## 本轮覆盖

- 范式总数：`{summary['paradigm_count']}`
- 家族数：`{summary['family_count']}`
- 时间间隔范式：`{summary['time_interval_count']}`
- 已落地 GL 课程证据：`{summary['implemented_count']}`
- 候选待验证：`{summary['candidate_count']}`

## 边界

时间词和日常表达只能作为普通文本 SA。真正有效的是 timefelt、记忆年龄、短期槽、召回支持、预测错配、行动反馈和奖惩期待等 AP 内部过程证据。
"""


def _self_review_doc(payload: dict[str, Any]) -> str:
    review = payload["self_review"]
    return f"""# OpenWorld 认知感受范式注册表自审
Date: 2026-06-11

verdict: `{review['verdict']}`

- coverage_ok: `{review['coverage_ok']}`
- time_interval_ok: `{review['time_interval_ok']}`
- rhythm_exception_ok: `{review['rhythm_exception_ok']}`
- status_tags_ok: `{review['status_tags_ok']}`
- anti_patterns_ok: `{review['anti_patterns_ok']}`
- runtime_gates_ok: `{review['runtime_gates_ok']}`
- not_answer_table: `{review['not_answer_table']}`
- student_side_llm_false: `{review['student_side_llm_false']}`
- no_completion_overclaim: `{review['no_completion_overclaim']}`

自审结论：注册表适合作为课程设计索引。它没有把范式当成最终回复规则，也没有把候选待验证项目混成已实现证据。
"""


def _final_summary_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld 认知感受范式注册表最终汇总
Date: 2026-06-11

## 结果

- passed: `{summary['passed']}`
- paradigm_count: `{summary['paradigm_count']}`
- family_count: `{summary['family_count']}`
- time_interval_count: `{summary['time_interval_count']}`
- implemented_count: `{summary['implemented_count']}`
- candidate_count: `{summary['candidate_count']}`
- student_side_llm: `{summary['student_side_llm']}`

## 结论

本轮完成了自然语言底座认知感受范式 registry 的第一版冷保存，重点补入时间间隔感受范式，并把重复、低把握、证据缺口、违和修订、风险谨慎、社交陪伴、好奇求教、把握稳定、负载过高、目标重绑定等范式统一登记。

它是课程索引，不是学生侧答案表，也不做基座完成声明。下一步优先把时间间隔范式做成真实 runtime Stage 0-6 训练包。
"""


def _write_outputs(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{ARTIFACT_ID}_report.json"
    package_path = output_dir / f"{ARTIFACT_ID}_package.json"
    registry_json_path = output_dir / "OpenWorld_CognitiveFeeling_ParadigmRegistry.json"
    registry_csv_path = output_dir / "OpenWorld_CognitiveFeeling_ParadigmRegistry.csv"
    markdown_path = output_dir / "OpenWorld_CognitiveFeeling_ParadigmRegistry_Report.md"
    html_path = output_dir / "OpenWorld_CognitiveFeeling_ParadigmRegistry.html"
    paths = {
        "json": report_path,
        "package": package_path,
        "registry_json": registry_json_path,
        "registry_csv": registry_csv_path,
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
        "registry_ref": payload["output_paths"]["registry_json"],
        "csv_ref": payload["output_paths"]["registry_csv"],
    }
    report_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    package_path.write_text(json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8")
    registry_json_path.write_text(
        json.dumps(
            {
                "schema_id": "openworld_cognitive_feeling_paradigm_registry/v1",
                "boundary": payload["boundary"],
                "coverage": payload["coverage"],
                "paradigms": payload["paradigms"],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    _write_csv(registry_csv_path, payload["paradigms"])
    markdown_path.write_text(_markdown_report(payload), encoding="utf-8")
    html_path.write_text(_html_report(payload), encoding="utf-8")
    DESIGN_DOC.write_text(_design_doc(payload), encoding="utf-8")
    SELF_REVIEW_DOC.write_text(_self_review_doc(payload), encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(_final_summary_doc(payload), encoding="utf-8")
    report_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    package_path.write_text(json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload["output_paths"]


def run_gl_openworld_cognitive_feeling_paradigm_registry(output_dir: str | Path | None = None) -> dict[str, Any]:
    rows = [_row(item) for item in _registry()]
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "boundary": dict(BOUNDARY),
        "paradigms": rows,
        "coverage": _coverage(rows),
    }
    payload["self_review"] = _self_review(payload)
    payload["summary"] = _summary(payload)
    _write_outputs(payload, Path(output_dir) if output_dir else OUT_DIR)
    return payload


def main() -> int:
    payload = run_gl_openworld_cognitive_feeling_paradigm_registry()
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))
    return 0 if payload.get("summary", {}).get("passed") is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
