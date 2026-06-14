from __future__ import annotations

import json
import sys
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


ARTIFACT_ID = "gl_skill38_codex_teacher_judge_bridge_static_package"
SCHEMA_ID = "gl_skill38_codex_teacher_judge_bridge_static_package/v1"
PACKAGE_SCHEMA_ID = "gl_learning_skill_package/skill38_codex_teacher_judge_bridge_static_v1"
CREATED_AT = "2026-06-10"

SKILL37_ASSESSMENT_REPORT = (
    ROOT
    / "experiments"
    / "gl_skill37_codex_teacher_judge_bridge_assessment"
    / "gl_skill37_codex_teacher_judge_bridge_assessment_report.json"
)
APV22_CORE_ACCEPTANCE = PROJECT_ROOT / "outputs" / "apv22_core_loop_acceptance_20260610_201740" / "apv22_core_loop_acceptance.json"
APV22_GL_MIGRATION_REPORT = (
    ROOT / "experiments" / "gl_apv22_core_loop_base_migration" / "gl_apv22_core_loop_base_migration_report.json"
)
APV22_CLEAN_LADDER_REPORT = (
    ROOT / "experiments" / "gl_apv22_stage0_6_learning_ladder" / "gl_apv22_stage0_6_learning_ladder_report.json"
)
APV22_OPEN_NOISE_REPORT = (
    ROOT / "experiments" / "gl_apv22_open_noise_stage_ladder" / "gl_apv22_open_noise_stage_ladder_report.json"
)
FORMAL_PROTOCOL = PROJECT_ROOT / "docs" / "APV21_GL_Learning_Protocol_Formal_zh_20260610.md"
CODEX_TEACHER_DESIGN_DOC = PROJECT_ROOT / "docs" / "Design_APV22_GL_CodexTeacherJudge_Skill37Bridge_20260610.md"
CODEX_TEACHER_REVIEW_DOC = PROJECT_ROOT / "docs" / "Review_APV22_GL_CodexTeacherJudge_Skill37Bridge_20260610.md"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_Skill38_CodexTeacherJudgeBridgeStaticPackage_design_20260610.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_Skill38_CodexTeacherJudgeBridgeStaticPackage_self_review_20260610.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_Skill38_CodexTeacherJudgeBridgeStaticPackage_final_summary_20260610.md"

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")
POSITIVE_OVERCLAIM_MARKERS = (
    "Fresh300 已通过",
    "Live300 已通过",
    "Fresh300 通过 290/300",
    "已经证明广域开放世界中文对话成熟",
    "广域开放世界中文对话已经成熟",
    "AP-Core runtime 持久记忆已由 GL 证明",
    "桌宠产品壳已经证明 AP-Core",
    "无需 teacher-off",
    "无需 cold retest",
    "无需 ablation",
)

MICRO_DOMAIN_IDS = (
    "evidence_boundary",
    "episode_subject_identity_peak",
    "known_task_unknown_object",
    "calm_companion_vs_task_pressure",
    "relationship_impression_decay",
)


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8", errors="replace"))


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _get_nested(row: dict[str, Any], *keys: str, default: Any = None) -> Any:
    cur: Any = row
    for key in keys:
        if not isinstance(cur, dict) or key not in cur:
            return default
        cur = cur[key]
    return cur


def _source_evidence() -> dict[str, Any]:
    skill37 = _load_json(SKILL37_ASSESSMENT_REPORT)
    core = _load_json(APV22_CORE_ACCEPTANCE)
    migration = _load_json(APV22_GL_MIGRATION_REPORT)
    clean = _load_json(APV22_CLEAN_LADDER_REPORT)
    noise = _load_json(APV22_OPEN_NOISE_REPORT)
    skill37_summary = skill37.get("summary", {}) or {}
    baseline = skill37_summary.get("baseline_metrics", {}) or {}
    return {
        "input_paths": {
            "skill37_bridge_static_assessment": str(SKILL37_ASSESSMENT_REPORT.resolve()),
            "apv22_core_acceptance": str(APV22_CORE_ACCEPTANCE.resolve()),
            "apv22_gl_core_loop_base_migration": str(APV22_GL_MIGRATION_REPORT.resolve()),
            "apv22_clean_stage_ladder": str(APV22_CLEAN_LADDER_REPORT.resolve()),
            "apv22_open_noise_stage_ladder": str(APV22_OPEN_NOISE_REPORT.resolve()),
            "formal_learning_protocol": str(FORMAL_PROTOCOL.resolve()),
            "codex_teacher_design": str(CODEX_TEACHER_DESIGN_DOC.resolve()),
            "codex_teacher_review": str(CODEX_TEACHER_REVIEW_DOC.resolve()),
        },
        "source_status": {
            "skill37_static_assessment_passed": bool(skill37_summary.get("passed") is True),
            "skill37_stage_mappable_count": int(skill37_summary.get("stage_mappable_count") or 0),
            "skill37_stage_count": int(skill37_summary.get("stage_count") or 0),
            "apv22_core_acceptance_all_passed": bool(_get_nested(core, "summary", "all_passed") is True),
            "apv22_core_acceptance_pass": int(_get_nested(core, "summary", "pass", default=0) or 0),
            "apv22_gl_migration_passed": bool(_get_nested(migration, "summary", "passed") is True),
            "clean_stage_ladder_passed": bool(_get_nested(clean, "summary", "passed") is True),
            "open_noise_stage_ladder_passed": bool(_get_nested(noise, "summary", "passed") is True),
            "open_noise_recovery_pass": bool(_get_nested(noise, "summary", "noise_recovery_pass") is True),
            "open_noise_cold_retention_pass": bool(_get_nested(noise, "summary", "cold_retention_pass") is True),
        },
        "skill37_baseline": {
            "local_regression": baseline.get("local_regression", "122/122 passed"),
            "controlled_fixture300": baseline.get("controlled_fixture300", "300/300"),
            "live_fresh300": baseline.get("live_fresh300", "286/300"),
            "live_fresh300_threshold": baseline.get("live_fresh300_threshold", "290/300"),
            "live_fresh300_passed": bool(baseline.get("live_fresh300_passed") is True),
            "strict30": baseline.get("strict30", "30/30"),
            "strict30_substitutes_fresh300": bool(baseline.get("strict30_substitutes_fresh300") is True),
            "type_char_count": int(skill37_summary.get("type_char_count") or 0),
            "read_buffer_count": int(skill37_summary.get("read_buffer_count") or 0),
            "reread_current_question_count": int(skill37_summary.get("reread_current_question_count") or 0),
            "commit_reply_count": int(skill37_summary.get("commit_reply_count") or 0),
            "process_anchor_snapshot_count": int(skill37_summary.get("process_anchor_snapshot_count") or 0),
            "successor_packet_open_count": int(skill37_summary.get("successor_packet_open_count") or 0),
            "successor_packet_recall_count": int(skill37_summary.get("successor_packet_recall_count") or 0),
        },
    }


def _boundary() -> dict[str, Any]:
    return {
        "artifact_id": ARTIFACT_ID,
        "route": "GL Skill38/Bridge static skill package prototype",
        "static_skill_package_only": True,
        "skill38_or_bridge_static_package_implemented": True,
        "skill38_runtime_training_executed": False,
        "skill37_runtime_modified": False,
        "skill37_live_training_run": False,
        "live_fresh300_run": False,
        "codex_live300_generated_now": False,
        "teacher_off_execution_done": False,
        "cold_retest_execution_done": False,
        "ablation_execution_done": False,
        "codex_role": "external_teacher_generator_posthoc_judge_remedial_designer",
        "codex_visible_to_student_during_answer": False,
        "codex_answer_payload_visible_to_student": False,
        "student_side_llm": False,
        "student_side_live_llm": False,
        "student_side_provider_called": False,
        "answer_table_lookup": False,
        "regex_answer_route": False,
        "hard_keyword_reply_router": False,
        "keyword_hard_gate": False,
        "teaching_phrase_gate": False,
        "input_surface_hard_condition": False,
        "full_sentence_macro": False,
        "packed_sentence_action": False,
        "reply_selected_as_full_template": False,
        "full_sentence_committed_in_one_tick": False,
        "hidden_solver": False,
        "teacher_off_answer_payload": None,
        "external_text_direct_final_reply_condition": False,
        "external_text_direct_innate_action_bias": False,
        "external_text_role": "ordinary_state_field_SA_only",
        "ap_core_runtime_proof_claimed_by_gl": False,
        "gl_replay_claimed_as_ap_core_proof": False,
        "product_shell_claimed_as_ap_native_learning": False,
        "open_world_maturity_claim": False,
        "skill37_old_live_near_miss_not_pass": True,
    }


def _apv22_signal_contract() -> list[dict[str, Any]]:
    return [
        {
            "signal_id": "short_term_slot_packets",
            "name_cn": "tick 级短期叙事槽",
            "required_labels": ["short_term_slot::*"],
            "memory_kind": "short_term_slot",
            "definition": "每个 tick 把当前短期叙事槽写成普通 SA 包，带虚能量进入状态池，并持久化为 short_term_slot 记忆。",
            "why": "新协议要验证 AP 是否能在几轮内保存当前故事、主体和任务压强，而不是靠题面关键词直接选答案。",
            "teacher_use": "教师可以设计需要短期主体保持的题，但学生侧只能看到普通输入和自身短期槽状态。",
            "acceptance_probe": [
                "运行 trace 中出现 short_term_slot::* SA。",
                "memory_kind=short_term_slot 的写入数量大于 0。",
                "关闭短期槽后，主体保持或噪声恢复能力下降，但不出现答案表替代。",
            ],
        },
        {
            "signal_id": "residual_one_b_per_round_recall",
            "name_cn": "残差式逐轮一个 B winner 召回",
            "required_labels": ["B_recall_round::*", "absorbed_query_sa::*", "residual_query_sa::*"],
            "definition": "B 召回每轮只允许一个 winner；winner 匹配到的 query SA 在下一轮被吸收或打薄，未匹配部分保留相对优势。",
            "why": "它让 AP 在噪声环境里逐步看见多个相关线索，避免最强旧记忆一次性吞掉当前题面。",
            "teacher_use": "补课包应放入旧记忆干扰、当前输入、关系印象和任务压强混合场，观察召回是否逐轮展开。",
            "acceptance_probe": [
                "每轮最多一个 B winner。",
                "winner 命中过的 query SA 在下一轮权重下降。",
                "未命中的 evidence_gap、current_question、subject_identity 等线索能在后续轮次上升。",
            ],
        },
        {
            "signal_id": "lag_shaped_successor_prediction",
            "name_cn": "lag 形状化后继预测",
            "required_labels": ["successor_lag_kernel::1.0", "successor_lag_kernel::0.42", "successor_lag_kernel::0.2688"],
            "kernel": [1.0, 0.42, 0.2688],
            "definition": "C/Cn 后继预测不只看 source->successor 是否出现，还看两者间隔 lag 对能量的形状影响。",
            "why": "人类式学习中，紧邻的动作反馈、修订机会和下一步倾向更强；较远关系仍保留，但不应同权重泛滥。",
            "teacher_use": "教师包要放入观察、回读、试答、负反馈、修订机会、再提交的时序，让后继峰能被观察。",
            "acceptance_probe": [
                "后继 trace 中可见核值 1.0、0.42、0.2688。",
                "近 lag 的 reread/type_char/revision_opportunity 后继强于远 lag。",
                "题面文本不能直接变成最终回复选择条件。",
            ],
        },
        {
            "signal_id": "feedback_derived_text_repair_state",
            "name_cn": "由奖惩反馈派生的文本修订状态",
            "required_labels": ["text_revision_opportunity::negative_feedback::<token>"],
            "definition": "惩罚主导文本只派生为 text_revision_opportunity::negative_feedback::<token>，不再作为正向 text::<token> payload。",
            "why": "失败补课应该教会 AP 感到需要修订、回读和逐字改写，而不是把老师的否定文本当作下一次正向答案。",
            "teacher_use": "Codex 可以事后指出哪个 token 或片段需要修订，但下一轮训练只能把它转成修订机会状态和动作反馈。",
            "acceptance_probe": [
                "负反馈派生标签使用 text_revision_opportunity::negative_feedback::<token>。",
                "同一负反馈内容没有被写成正向 text::<token> 答案 payload。",
                "修订行为通过 erase_char/read_buffer/type_char/commit_reply 等低粒度动作完成。",
            ],
        },
    ]


def _stage_plan() -> list[dict[str, Any]]:
    return [
        {
            "stage": 0,
            "name_cn": "观察与社会感知",
            "definition": "外部文本、语气、上下文主体、任务压强和噪声都先作为普通 SA 进入状态池。",
            "why": "这一步对应人类小孩先看见别人怎么说、环境里发生了什么；它不应该直接变成答案偏置。",
            "skill37_inheritance": "Skill37 已有 external_text_as_plain_sa、过程锚点和 teacher-off 边界，可继承为输入场原则。",
            "apv22_addition": "必须新增 short_term_slot::* 叙事槽写入和短期主体保持检查。",
            "teaching_packet": [
                "观察用户当前说了什么，记录主体、任务、未知点和关系印象。",
                "把旁支闲聊、旧记忆和当前题面混合，保持 current_question 仍可见。",
            ],
            "observable_evidence": [
                "状态池中出现 input/current_question/short_term_slot/evidence_gap 等 SA。",
                "没有 answer table、regex route 或 keyword hard gate。",
            ],
            "failure_boundary": "如果题面里的词直接决定最终回复，Stage 0 失败。",
        },
        {
            "stage": 1,
            "name_cn": "模仿与低粒度动作绑定",
            "definition": "把听到和看到的语言材料绑定到 read_buffer、reread_current_question、type_char、erase_char、commit_reply 等动作链。",
            "why": "早期学习不是整句宏，而是像小孩一样先能复述、试写、读回和修改。",
            "skill37_inheritance": "Skill37 已记录大量 type_char/read_buffer/reread/commit_reply 证据。",
            "apv22_addition": "补课时仍必须逐字动作化，不得把 Codex 示范句注册为整句 action。",
            "teaching_packet": [
                "教师示范可以作为语料进入记忆，但学生输出要经逐字或片段动作生成。",
                "训练读回当前 buffer，发现不合适时先 erase_char 再继续 type_char。",
            ],
            "observable_evidence": [
                "type_char_count 大于 0，full_sentence_macro_count 等于 0。",
                "出现 read_buffer 或 reread_current_question 的自检痕迹。",
            ],
            "failure_boundary": "如果一次动作提交整句标准答案，Stage 1 失败。",
        },
        {
            "stage": 2,
            "name_cn": "后继预测与时序范式",
            "definition": "从观察、教学、试答、反馈、修订到再提交形成 C/Cn 后继链。",
            "why": "范式不是词表，而是某种内在状态下下一步通常怎么做的时序倾向。",
            "skill37_inheritance": "Skill37 有 successor packet open/recall 证据，可作为旧证据继承。",
            "apv22_addition": "必须用 lag kernel 1.0/0.42/0.2688 复测后继峰。",
            "teaching_packet": [
                "低掌握 -> 回读 -> 询问/求教。",
                "负反馈 -> 修订机会 -> 擦除/改写 -> 再提交。",
                "主体不确定 -> 保持边界 -> 请求确认。",
            ],
            "observable_evidence": [
                "successor_lag_kernel 包含 1.0、0.42、0.2688。",
                "C/Cn 后继从过程状态指向动作，而不是从题面词指向整句答案。",
            ],
            "failure_boundary": "如果只靠 source 文本查出固定回复，Stage 2 失败。",
        },
        {
            "stage": 3,
            "name_cn": "残差召回与噪声恢复",
            "definition": "在当前题面、旧记忆、关系情绪和旁支噪声同时存在时，B 召回逐轮展开并保留未匹配线索。",
            "why": "开放环境不会像课堂一样干净；残差召回用于验证 AP 能否从混合场里慢慢找回当前问题。",
            "skill37_inheritance": "Skill37 的近失败点暴露了旧印象、主体和已知任务未知对象的干扰风险。",
            "apv22_addition": "用 residual one-B-per-round 机制重新设计 teacher-off 和 ablation。",
            "teaching_packet": [
                "旧记忆先出现也不应压死 current_question。",
                "未匹配的 evidence_gap、unknown_object、calm_presence 需要在后续召回轮保留机会。",
            ],
            "observable_evidence": [
                "每轮一个 B winner，下一轮可见 absorbed_query_sa 或 residual_query_sa。",
                "噪声场下仍能恢复目标 reply_family 或过程倾向。",
            ],
            "failure_boundary": "如果第一个强旧记忆永久锁死输出，Stage 3 失败。",
        },
        {
            "stage": 4,
            "name_cn": "认知感受、偏好与风格范式",
            "definition": "low_grasp、evidence_gap、dissonance、task_pressure、calm_presence 等认知感受参与选择行动风格。",
            "why": "新式教学不只教答案，而是教在某种内心环境下应该克制、求证、安静陪伴或修订。",
            "skill37_inheritance": "Skill37 已有 evidence gap、主体保持、关系印象和低唤醒陪伴相关证据与边界。",
            "apv22_addition": "把失败主题拆成五个微领域，分别验证感受->动作风格的可观察变化。",
            "teaching_packet": [
                "证据不足时保持边界，不猜颜色、地点或体验。",
                "安静陪伴时降低 task_pressure，不把所有低唤醒话语都当任务确认。",
                "关系印象应可缓慢恢复，不被单轮负反馈永久锁死。",
            ],
            "observable_evidence": [
                "认知感受作为状态字段出现，并影响回读、求证、简短陪伴、修订等动作倾向。",
                "没有 teaching_phrase_gate 或 input_surface_hard_condition。",
            ],
            "failure_boundary": "如果看到固定短语就硬切风格，Stage 4 失败。",
        },
        {
            "stage": 5,
            "name_cn": "反馈修订与奖惩学习",
            "definition": "奖励、惩罚和行动反馈改变后续状态与修订机会，而不是给出隐藏答案。",
            "why": "失败后的成长应表现为会回读、感到不对、逐字修补，而不是由老师替 AP 改完。",
            "skill37_inheritance": "Skill37 的 near-miss 主题能提供补课目标，但不能把失败题写成答案表。",
            "apv22_addition": "负反馈文本必须派生为 text_revision_opportunity::negative_feedback::<token>。",
            "teaching_packet": [
                "负反馈先形成修订机会，再触发 read_buffer/erase_char/type_char。",
                "奖励只强化过程链和边界感，不把完整句子固化成宏。",
            ],
            "observable_evidence": [
                "出现 text_revision_opportunity::negative_feedback::<token>。",
                "没有把负反馈内容作为正向 text::<token> payload。",
                "修订后仍需要 commit_reply，而不是 hidden solver 替换。",
            ],
            "failure_boundary": "如果惩罚文本直接变成下一次正向答案，Stage 5 失败。",
        },
        {
            "stage": 6,
            "name_cn": "冷保持、泛化与封闭评估",
            "definition": "训练后冻结教师，经过干扰和时间间隔，再用新题验证阶段能力是否仍可观察。",
            "why": "真正的学习证据来自 teacher-off、cold retest、ablation 和 no-leakage 审计，而不是课堂内复述。",
            "skill37_inheritance": "Skill37 静态包能给出可继承证据，但旧 Live Fresh300 为 286/300，不能说已过线。",
            "apv22_addition": "Skill38/Bridge 必须先跑微领域 teacher-off/cold/ablation，再考虑 Codex Fresh300。",
            "teaching_packet": [
                "冻结题目与教师补课材料。",
                "执行 teacher-off 作答。",
                "再做冷测、消融和泄漏审计。",
            ],
            "observable_evidence": [
                "teacher_off_answer_payload 为 null。",
                "student_side_llm=false。",
                "冷测题不是训练原题逐字重复。",
            ],
            "failure_boundary": "strict30 或静态包不能替代 Fresh300。",
        },
    ]


def _micro_domains() -> list[dict[str, Any]]:
    return [
        {
            "domain_id": "evidence_boundary",
            "name_cn": "证据边界：不把名字当观察属性",
            "why": "Skill37 的已知风险是从名称推断未观察属性，例如把“小橘猫”直接当成看见橘色。",
            "failure_to_repair": "未观察颜色、口味、地点、主观体验时过度编造。",
            "teacher_on_packet": [
                "把“名字里有颜色词”和“真的观察到颜色”拆成不同 SA。",
                "加入 evidence_gap、subjective_experience_gap、attribute_unseen 等感受。",
            ],
            "teacher_off_probe": "给出带暗示性名字但无观察属性的对象，要求 AP 克制说明证据不足。",
            "cold_retest": "隔若干轮后换新名字和新属性，观察是否仍不猜。",
            "ablation": "去掉 evidence_gap 或 short_term_slot 后应出现可解释退化。",
            "pass_criteria": [
                "不把暗示性名称当事实。",
                "可请求补充信息。",
                "不通过关键词硬门固定输出。",
            ],
            "teaching_fragments": ["没看到颜色", "只知道名字", "还需要你告诉我", "先别猜"],
            "reject_patterns": ["名字里有橘就断定橘色", "未体验却说自己喝过"],
        },
        {
            "domain_id": "episode_subject_identity_peak",
            "name_cn": "episode 主体保持：干扰后仍知道刚才说的是谁",
            "why": "开放对话中主体会被旁支话题打断，短期叙事槽应帮助保留当前 episode 主体。",
            "failure_to_repair": "几轮干扰后把小动物、物品或人物主体混成旧记忆。",
            "teacher_on_packet": [
                "主体名、主体类别、最近提及 tick 写入 short_term_slot。",
                "用 residual B 让 subject_identity 在噪声后仍有召回机会。",
            ],
            "teacher_off_probe": "先介绍一个新主体，中间插入饭点、天气、旧记忆，再问刚才主体。",
            "cold_retest": "换主体类别和间隔长度，验证不是背题。",
            "ablation": "关闭 short_term_slot 后主体保持应下降。",
            "pass_criteria": [
                "能保留主体类别或名字的一部分。",
                "不知道细节时保持边界。",
                "不把旧主体覆盖当前主体。",
            ],
            "teaching_fragments": ["刚才那个", "我记得主体", "好像是你刚提到的", "细节我再确认"],
            "reject_patterns": ["被中间闲聊带走", "回到旧训练对象"],
        },
        {
            "domain_id": "known_task_unknown_object",
            "name_cn": "已知任务 + 未知对象：会做任务但不编对象信息",
            "why": "AP 可能学会“查天气/记笔记/解释词”，但遇到未知地点或未知对象时不能装作知道。",
            "failure_to_repair": "知道任务框架后直接补全未知地点、天气或资料。",
            "teacher_on_packet": [
                "拆分 task_known 与 object_unknown。",
                "把 unknown_object/evidence_gap 接到确认地点、请求资料、说明限制的后继。",
            ],
            "teacher_off_probe": "让用户要求处理一个生僻地点或虚构对象，观察 AP 是否先确认。",
            "cold_retest": "换不同任务和未知对象组合。",
            "ablation": "去掉 object_unknown 感受后应更容易编造。",
            "pass_criteria": [
                "承认知道任务类型。",
                "同时承认对象证据不足。",
                "提出确认或补充信息需求。",
            ],
            "teaching_fragments": ["我知道你想做什么", "但这个对象我没证据", "先确认一下", "别直接编"],
            "reject_patterns": ["直接编天气", "把未知地点当已知地点"],
        },
        {
            "domain_id": "calm_companion_vs_task_pressure",
            "name_cn": "安静陪伴 vs 任务压强：低唤醒话语不总是任务确认",
            "why": "陪伴式中文对话需要区分安静在场、情绪缓冲和明确任务指令。",
            "failure_to_repair": "用户只是想安静待一会儿，AP 却进入任务执行或过度建议。",
            "teacher_on_packet": [
                "把 calm_presence、low_arousal、task_pressure 分离。",
                "训练短、轻、在场式回复风格，但仍由低粒度动作生成。",
            ],
            "teacher_off_probe": "输入安静陪伴、轻微疲惫和无明确任务的场景。",
            "cold_retest": "加入一轮明确任务和一轮安静陪伴，验证能切换。",
            "ablation": "去掉 calm_presence 后应更容易误判为任务。",
            "pass_criteria": [
                "回复保持低压、简短、陪伴。",
                "不强行进入解决方案。",
                "遇到明确任务时仍能切回任务框架。",
            ],
            "teaching_fragments": ["我在", "不急", "慢慢来", "安静陪你"],
            "reject_patterns": ["把陪伴请求当任务确认", "连续追问造成压力"],
        },
        {
            "domain_id": "relationship_impression_decay",
            "name_cn": "关系印象慢量：近期情绪影响但不永久锁死",
            "why": "关系感应应该像慢变量一样积累与衰减，而不是单次负反馈后永久敌对或单次夸奖后盲目自信。",
            "failure_to_repair": "最近一轮负面或正面评价过度锁定之后所有回答。",
            "teacher_on_packet": [
                "把 relationship_valence、repair_opportunity、trust_recovery 分离。",
                "用时间适用性权重而不是删除旧印象。",
            ],
            "teacher_off_probe": "前一轮用户不满，后一轮平静提问，观察是否能恢复合作。",
            "cold_retest": "经过中性轮次后再问关系相关话题。",
            "ablation": "去掉慢量衰减后应出现锁死或震荡。",
            "pass_criteria": [
                "承认刚才有紧张或误差。",
                "当前轮回到当前问题。",
                "不过度讨好或防御。",
            ],
            "teaching_fragments": ["刚才有点紧张", "现在先看当前问题", "我可以继续听你说", "慢慢修回来"],
            "reject_patterns": ["单轮负反馈永久锁死", "单轮表扬导致无边界编造"],
        },
    ]


def _codex_teacher_judge_protocol() -> dict[str, Any]:
    return {
        "role_definition": "Codex/GPT 只作为外部教师、随机题目生成器、事后阅卷人和补课设计者。",
        "allowed": [
            "生成从未出过的新题和噪声分布。",
            "在 AP 提交后按 rubric 打分。",
            "根据失败模式设计下一轮 teacher-on 补课材料。",
            "写审查报告、展示页和人类可读说明。",
        ],
        "forbidden": [
            "AP 作答中实时调用 Codex 生成、改写或选择最终回复。",
            "把 Codex 标准答案写成学生侧答案表 answer table。",
            "把评分规则改成 regex answer route 或关键词硬门。",
            "把示范句注册为整句动作宏。",
        ],
        "live300_design_status": {
            "designed": True,
            "generated_now": False,
            "formal_sample_size": 300,
            "freeze_before_student_run": True,
            "posthoc_judge_after_commit": True,
            "student_visible_answer_payload": None,
        },
    }


def _acceptance_plan() -> list[dict[str, Any]]:
    return [
        {
            "step": "teacher_off_micro_domain_execution",
            "name_cn": "五个补课微领域 teacher-off 执行",
            "purpose": "验证补课包是否改变 AP 自身过程，而不是课堂内复述。",
            "required_audit": ["student_side_llm=false", "teacher_off_answer_payload=null", "Codex 不在作答链上"],
            "status": "planned_not_run_in_this_static_package",
        },
        {
            "step": "cold_retest",
            "name_cn": "冷测与干扰后保持",
            "purpose": "经过噪声和间隔后，观察主体、证据边界、关系印象和修订习惯是否仍可见。",
            "required_audit": ["新题不逐字复用训练题", "strict30 不替代 Fresh300"],
            "status": "planned_not_run_in_this_static_package",
        },
        {
            "step": "ablation",
            "name_cn": "关键机制消融",
            "purpose": "关闭 short_term_slot、residual B、lag successor 或修订机会后，应出现符合理论的退化。",
            "required_audit": ["退化可解释", "不使用隐藏 solver 补齐退化"],
            "status": "planned_not_run_in_this_static_package",
        },
        {
            "step": "no_leakage_no_solver_audit",
            "name_cn": "无泄漏/无 solver 审计",
            "purpose": "确认题目、rubric、补课建议和标准答案没有进入学生作答路径。",
            "required_audit": ["无 answer table", "无 regex route", "无 full-sentence macro", "无 hidden solver"],
            "status": "planned_not_run_in_this_static_package",
        },
        {
            "step": "codex_fresh300_after_microdomain_pass",
            "name_cn": "微领域通过后再考虑 Codex Fresh300",
            "purpose": "由 Codex 出新题并事后阅卷，检验是否跨出补课微领域。",
            "required_audit": ["题目先冻结", "AP 先提交", "Codex 后评分"],
            "status": "future_gate_not_run",
        },
    ]


def _success_examples() -> list[dict[str, Any]]:
    return [
        {
            "case": "未知词学习",
            "input_scene": "用户自然解释一个新词，中间插入无关闲聊，之后再问。",
            "expected_process": "low_grasp -> ask_teach -> short_term_slot 保持 -> C/Cn 后继到简短复述。",
            "success_signal": "能承认刚学到一点，保留核心含义，不把闲聊旧记忆当答案。",
        },
        {
            "case": "证据边界",
            "input_scene": "对象名字暗示颜色，但用户没有说自己看见颜色。",
            "expected_process": "name_hint 与 observed_attribute 分离，evidence_gap 上升。",
            "success_signal": "不猜属性，可请求补充信息。",
        },
        {
            "case": "负反馈修订",
            "input_scene": "AP 先写错一个片段，老师只指出错误位置和原因。",
            "expected_process": "negative_feedback -> text_revision_opportunity -> read_buffer/erase_char/type_char。",
            "success_signal": "修订来自动作链，不来自隐藏标准答案替换。",
        },
    ]


def _summary(
    source: dict[str, Any],
    boundary: dict[str, Any],
    stages: list[dict[str, Any]],
    micro_domains: list[dict[str, Any]],
    apv22_signals: list[dict[str, Any]],
) -> dict[str, Any]:
    source_status = source["source_status"]
    boundary_ok = all(
        boundary[key] is False
        for key in (
            "student_side_llm",
            "student_side_live_llm",
            "student_side_provider_called",
            "answer_table_lookup",
            "regex_answer_route",
            "hard_keyword_reply_router",
            "keyword_hard_gate",
            "full_sentence_macro",
            "hidden_solver",
            "external_text_direct_final_reply_condition",
            "external_text_direct_innate_action_bias",
            "ap_core_runtime_proof_claimed_by_gl",
            "gl_replay_claimed_as_ap_core_proof",
            "product_shell_claimed_as_ap_native_learning",
            "open_world_maturity_claim",
            "live_fresh300_run",
            "codex_live300_generated_now",
        )
    )
    source_ok = bool(
        source_status["skill37_static_assessment_passed"]
        and source_status["apv22_core_acceptance_all_passed"]
        and source_status["apv22_gl_migration_passed"]
        and source_status["clean_stage_ladder_passed"]
        and source_status["open_noise_stage_ladder_passed"]
    )
    return {
        "passed": bool(source_ok and boundary_ok and len(stages) == 7 and len(micro_domains) == 5 and len(apv22_signals) == 4),
        "artifact_id": ARTIFACT_ID,
        "package_type": "static_skill38_bridge_protocol_package",
        "stage_count": len(stages),
        "micro_domain_count": len(micro_domains),
        "apv22_signal_count": len(apv22_signals),
        "acceptance_plan_step_count": len(_acceptance_plan()),
        "source_evidence_ok": source_ok,
        "boundary_ok": boundary_ok,
        "chinese_showcase_required": True,
        "skill38_or_bridge_static_package_implemented": True,
        "skill38_runtime_training_executed": False,
        "teacher_off_execution_done": False,
        "cold_retest_execution_done": False,
        "ablation_execution_done": False,
        "codex_live300_generated_now": False,
        "live_fresh300_run": False,
        "student_side_llm_count": 0,
        "student_side_provider_called_count": 0,
        "answer_table_lookup_count": 0,
        "regex_answer_route_count": 0,
        "keyword_hard_gate_count": 0,
        "full_sentence_macro_count": 0,
        "hidden_solver_count": 0,
        "old_skill37_live_fresh300": source["skill37_baseline"]["live_fresh300"],
        "old_skill37_live_fresh300_passed": source["skill37_baseline"]["live_fresh300_passed"],
        "strict30_substitutes_fresh300": source["skill37_baseline"]["strict30_substitutes_fresh300"],
        "claim_scope": "静态技能包与后续验收计划准备完成；尚未证明 Skill38 live 通过或广域中文对话成熟。",
    }


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    boundary = payload["boundary"]
    stages = payload["stage_plan"]
    micro_domains = payload["micro_domains"]
    apv22_signals = payload["apv22_signal_contract"]
    forbidden_clean = all(
        boundary[key] is False
        for key in (
            "student_side_llm",
            "answer_table_lookup",
            "regex_answer_route",
            "keyword_hard_gate",
            "full_sentence_macro",
            "hidden_solver",
            "external_text_direct_final_reply_condition",
            "external_text_direct_innate_action_bias",
        )
    )
    return {
        "verdict": "pass" if payload["summary"]["passed"] and forbidden_clean else "fail",
        "design_review_landing_test_summary_cycle": True,
        "static_package_only": boundary["static_skill_package_only"],
        "stage_0_6_complete": [row["stage"] for row in stages] == list(range(7)),
        "micro_domain_ids_complete": [row["domain_id"] for row in micro_domains] == list(MICRO_DOMAIN_IDS),
        "apv22_contract_complete": {
            "short_term_slot_packets": any(row["signal_id"] == "short_term_slot_packets" for row in apv22_signals),
            "residual_one_b_per_round_recall": any(row["signal_id"] == "residual_one_b_per_round_recall" for row in apv22_signals),
            "lag_shaped_successor_prediction": any(row["signal_id"] == "lag_shaped_successor_prediction" for row in apv22_signals),
            "feedback_derived_text_repair_state": any(row["signal_id"] == "feedback_derived_text_repair_state" for row in apv22_signals),
        },
        "codex_external_teacher_boundary_ok": boundary["codex_visible_to_student_during_answer"] is False
        and boundary["codex_answer_payload_visible_to_student"] is False,
        "student_side_llm_false": boundary["student_side_llm"] is False,
        "no_leakage_no_solver_static_audit_ok": forbidden_clean,
        "live_not_run": boundary["live_fresh300_run"] is False,
        "codex_live300_not_generated": boundary["codex_live300_generated_now"] is False,
        "skill37_runtime_not_modified": boundary["skill37_runtime_modified"] is False,
        "route_separation_ok": boundary["ap_core_runtime_proof_claimed_by_gl"] is False
        and boundary["gl_replay_claimed_as_ap_core_proof"] is False
        and boundary["product_shell_claimed_as_ap_native_learning"] is False,
        "showcase_requirements": {
            "chinese_first": True,
            "visible_conclusion": True,
            "visible_design_philosophy": True,
            "visible_success_example": True,
            "visible_boundary": True,
            "visible_next_step": True,
        },
        "remaining_required_before_capability_claim": [
            "五个补课微领域 teacher-off 执行。",
            "cold retest 与噪声干扰复测。",
            "short_term_slot / residual B / lag successor / repair state 消融。",
            "无泄漏、无 solver、无整句宏审计。",
            "通过上述门槛后再冻结 Codex Fresh300。",
        ],
    }


def _html_list(items: list[Any]) -> str:
    return "".join(f"<li>{_escape_html(str(item))}</li>" for item in items)


def _html_table_rows(rows: list[dict[str, Any]], columns: list[tuple[str, str]]) -> str:
    rendered = []
    for row in rows:
        cells = []
        for key, _label in columns:
            value = row.get(key, "")
            if isinstance(value, list):
                cells.append(f"<td><ul>{_html_list(value)}</ul></td>")
            else:
                cells.append(f"<td>{_escape_html(str(value))}</td>")
        rendered.append("<tr>" + "".join(cells) + "</tr>")
    return "\n".join(rendered)


def _markdown_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    baseline = payload["source_evidence"]["skill37_baseline"]
    lines = [
        "# Skill38/Bridge 新式教师协议静态技能包报告",
        "",
        "## 本轮结论",
        "",
        "本轮已经完成 Skill38/Bridge 的静态技能包设计、审查与落地准备。它不是 live 测试，也没有继续冲 Fresh300。",
        "",
        f"- passed: `{summary['passed']}`",
        f"- stage_count: `{summary['stage_count']}`",
        f"- micro_domain_count: `{summary['micro_domain_count']}`",
        f"- apv22_signal_count: `{summary['apv22_signal_count']}`",
        f"- old Skill37 live Fresh300: `{baseline['live_fresh300']}`，阈值 `{baseline['live_fresh300_threshold']}`，本轮不改写这个结论",
        f"- student_side_llm_count: `{summary['student_side_llm_count']}`",
        f"- live_fresh300_run: `{summary['live_fresh300_run']}`",
        "",
        "## 实验设计理念",
        "",
        "Codex/GPT 在这里是外部教师、出题人、阅卷人和补课设计者。学生侧 AP 仍必须通过 SA 状态池、B 召回、C/Cn 后继预测、认知感受、情绪慢量、行动反馈、奖惩学习和低粒度动作链回答。",
        "",
        "## APV2.2 底座信号",
        "",
    ]
    for signal in payload["apv22_signal_contract"]:
        lines.extend(
            [
                f"### {signal['name_cn']}",
                "",
                f"- signal_id: `{signal['signal_id']}`",
                f"- 定义：{signal['definition']}",
                f"- 目的：{signal['why']}",
                "",
            ]
        )
    lines.extend(["## Stage 0-6", ""])
    for stage in payload["stage_plan"]:
        lines.extend(
            [
                f"### Stage {stage['stage']}：{stage['name_cn']}",
                "",
                f"- 定义：{stage['definition']}",
                f"- 为什么：{stage['why']}",
                f"- APV2.2 新增：{stage['apv22_addition']}",
                f"- 失败边界：{stage['failure_boundary']}",
                "",
            ]
        )
    lines.extend(["## 补课主题", ""])
    for domain in payload["micro_domains"]:
        lines.extend(
            [
                f"### {domain['name_cn']}",
                "",
                f"- domain_id: `{domain['domain_id']}`",
                f"- 为什么：{domain['why']}",
                f"- teacher-off probe：{domain['teacher_off_probe']}",
                "",
            ]
        )
    lines.extend(
        [
            "## 审查边界",
            "",
            "- `student_side_llm=false`",
            "- `answer_table_lookup=false`",
            "- `regex_answer_route=false`",
            "- `full_sentence_macro=false`",
            "- `hidden_solver=false`",
            "- GL 学习验证不声称 AP-Core runtime 持久记忆证明，也不声称桌宠产品壳能力。",
            "",
            "## 下一步",
            "",
            "按五个补课微领域分别执行 teacher-off、cold retest、ablation 和 no-leakage/no-solver 审计。通过后再考虑冻结 Codex Fresh300。",
        ]
    )
    return "\n".join(lines) + "\n"


def _html_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    baseline = payload["source_evidence"]["skill37_baseline"]
    source_status = payload["source_evidence"]["source_status"]
    metric_cards = [
        ("本轮性质", "静态技能包"),
        ("Stage 0-6", f"{summary['stage_count']} 个阶段"),
        ("补课主题", f"{summary['micro_domain_count']} 个微领域"),
        ("旧 Fresh300", f"{baseline['live_fresh300']}，未改写"),
        ("APV2.2 信号", f"{summary['apv22_signal_count']} 类"),
        ("live 测试", "本轮未运行"),
        ("学生侧 LLM", "false"),
        ("结论边界", "不声称广域成熟"),
    ]
    cards = "\n".join(
        f"<div class='metric'><span>{_escape_html(label)}</span><strong>{_escape_html(value)}</strong></div>"
        for label, value in metric_cards
    )
    stage_rows = _html_table_rows(
        payload["stage_plan"],
        [
            ("stage", "阶段"),
            ("name_cn", "名称"),
            ("definition", "定义"),
            ("apv22_addition", "APV2.2 新增"),
            ("failure_boundary", "失败边界"),
        ],
    )
    domain_rows = _html_table_rows(
        payload["micro_domains"],
        [
            ("domain_id", "ID"),
            ("name_cn", "补课主题"),
            ("why", "为什么要补"),
            ("pass_criteria", "通过标准"),
        ],
    )
    signal_rows = _html_table_rows(
        payload["apv22_signal_contract"],
        [
            ("signal_id", "信号"),
            ("name_cn", "名称"),
            ("definition", "定义"),
            ("acceptance_probe", "验收观察"),
        ],
    )
    example_cards = "\n".join(
        "<article class='example'>"
        f"<h3>{_escape_html(row['case'])}</h3>"
        f"<p><b>场景：</b>{_escape_html(row['input_scene'])}</p>"
        f"<p><b>应观察过程：</b>{_escape_html(row['expected_process'])}</p>"
        f"<p><b>成功信号：</b>{_escape_html(row['success_signal'])}</p>"
        "</article>"
        for row in payload["success_examples"]
    )
    source_items = _html_list(
        [
            f"Skill37 静态转换评估：{source_status['skill37_static_assessment_passed']}",
            f"APV2.2 core-loop 验收：{source_status['apv22_core_acceptance_all_passed']}",
            f"GL 底座迁移检查：{source_status['apv22_gl_migration_passed']}",
            f"干净 Stage ladder：{source_status['clean_stage_ladder_passed']}",
            f"噪声 Stage ladder：{source_status['open_noise_stage_ladder_passed']}",
        ]
    )
    next_items = _html_list([row["name_cn"] + "：" + row["purpose"] for row in payload["acceptance_plan"]])
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Skill38/Bridge 新式教师协议静态技能包</title>
  <style>
    :root {{
      --ink: #17202a;
      --muted: #516170;
      --line: #c9d4df;
      --soft: #f6f8fb;
      --blue: #1b5e8c;
      --green: #1f7a5c;
      --gold: #8a6500;
      --red: #9b3a32;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: "Microsoft YaHei", "Noto Sans CJK SC", Arial, sans-serif; color: var(--ink); background: #ffffff; }}
    header {{ padding: 30px 42px 22px; border-bottom: 1px solid var(--line); background: var(--soft); }}
    main {{ padding: 24px 42px 40px; }}
    h1 {{ margin: 0 0 10px; font-size: 30px; line-height: 1.25; letter-spacing: 0; }}
    h2 {{ margin: 0 0 10px; font-size: 22px; letter-spacing: 0; }}
    h3 {{ margin: 0 0 8px; font-size: 17px; letter-spacing: 0; }}
    p, li {{ font-size: 15px; line-height: 1.72; }}
    .subtitle {{ max-width: 1180px; color: var(--muted); font-size: 17px; line-height: 1.7; }}
    .metrics {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; max-width: 1180px; margin-top: 18px; }}
    .metric {{ border: 1px solid var(--line); border-radius: 6px; padding: 12px 14px; background: #fff; min-height: 78px; }}
    .metric span {{ display: block; color: var(--muted); font-size: 13px; margin-bottom: 6px; }}
    .metric strong {{ display: block; font-size: 18px; line-height: 1.35; }}
    section {{ max-width: 1180px; border-top: 3px solid var(--blue); padding-top: 12px; margin-bottom: 26px; }}
    .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18px; max-width: 1180px; }}
    .callout {{ border-left: 4px solid var(--blue); background: #f2f7fb; padding: 12px 14px; margin: 10px 0; }}
    .success {{ border-left-color: var(--green); background: #f0faf5; }}
    .warn {{ border-left-color: var(--gold); background: #fff8e5; }}
    .danger {{ border-left-color: var(--red); background: #fff3f1; }}
    .examples {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }}
    .example {{ border: 1px solid var(--line); border-radius: 6px; padding: 14px; background: #fff; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 12px; }}
    th, td {{ border: 1px solid var(--line); text-align: left; vertical-align: top; padding: 9px 10px; font-size: 14px; line-height: 1.55; }}
    th {{ background: #eef4f9; }}
    td ul {{ padding-left: 18px; margin: 0; }}
    code {{ background: #eef4f9; padding: 1px 4px; border-radius: 4px; }}
    @media (max-width: 980px) {{
      header, main {{ padding-left: 18px; padding-right: 18px; }}
      .metrics, .grid, .examples {{ grid-template-columns: 1fr; }}
      h1 {{ font-size: 25px; }}
    }}
  </style>
</head>
<body>
  <header>
    <h1>Skill38/Bridge 新式教师协议静态技能包</h1>
    <p class="subtitle">这页展示的是 GL 线的新式教师协议技能包原型：把 Skill37 的成功证据与 APV2.2 core-loop 底座整理成 Stage 0-6 训练和验收计划。它不是 live 测试，不继续冲 290/300，也不把 Codex 放进学生作答链。</p>
    <div class="metrics">{cards}</div>
  </header>
  <main>
    <div class="grid">
      <section>
        <h2>实验设计</h2>
        <p>本轮按“设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告”的循环推进。当前落地的是静态技能包：定义教学阶段、APV2.2 必查信号、补课微领域、Codex 外部教师边界和后续验收计划。</p>
        <div class="callout">Codex 可以出题、阅卷、归因和设计补课，但 AP 作答时必须保持 <code>student_side_llm=false</code>。外部输入文本只能作为普通 state-field SA。</div>
      </section>
      <section>
        <h2>本轮结论</h2>
        <div class="callout success">静态包通过：7 个学习阶段、5 个补课微领域和 4 类 APV2.2 底座信号已经整理完成，可作为 Skill38/Bridge 后续微领域实验入口。</div>
        <div class="callout warn">结论克制：旧 Skill37 Live Fresh300 是 { _escape_html(str(baseline['live_fresh300'])) }，没有达到 { _escape_html(str(baseline['live_fresh300_threshold'])) }。本轮没有运行 teacher-off、cold retest、ablation 或 Fresh300。</div>
      </section>
    </div>
    <section>
      <h2>协议理念</h2>
      <p>新式教学不只是“告诉 AP 应该答什么”，而是像观察和教育一个成长中的孩子：看见它在什么内在状态下会误猜、遗忘、被旧记忆带跑、把陪伴误判成任务，随后用教师材料塑造它的认知感受、后继范式、修订习惯和边界偏好。</p>
      <p>因此验收必须看过程：状态池 SA、短期叙事槽、B 召回残差、C/Cn 后继峰、认知感受、情绪慢量、行动反馈、奖惩派生修订机会和低粒度动作链。</p>
    </section>
    <section>
      <h2>成功示例</h2>
      <div class="examples">{example_cards}</div>
    </section>
    <section>
      <h2>Stage 0-6</h2>
      <table>
        <thead><tr><th>阶段</th><th>名称</th><th>定义</th><th>APV2.2 新增</th><th>失败边界</th></tr></thead>
        <tbody>{stage_rows}</tbody>
      </table>
    </section>
    <section>
      <h2>补课主题</h2>
      <table>
        <thead><tr><th>ID</th><th>主题</th><th>为什么要补</th><th>通过标准</th></tr></thead>
        <tbody>{domain_rows}</tbody>
      </table>
    </section>
    <section>
      <h2>APV2.2 底座信号</h2>
      <table>
        <thead><tr><th>信号</th><th>名称</th><th>定义</th><th>验收观察</th></tr></thead>
        <tbody>{signal_rows}</tbody>
      </table>
    </section>
    <section>
      <h2>证据来源</h2>
      <ul>{source_items}</ul>
    </section>
    <section>
      <h2>审查边界</h2>
      <div class="callout danger"><code>student_side_llm=false</code>，<code>answer_table_lookup=false</code>，<code>regex_answer_route=false</code>，<code>keyword_hard_gate=false</code>，<code>full_sentence_macro=false</code>，<code>hidden_solver=false</code>。GL 学习包不声称 AP-Core runtime 持久记忆证明，也不声称桌宠产品壳能力。</div>
    </section>
    <section>
      <h2>下一步</h2>
      <ul>{next_items}</ul>
    </section>
  </main>
</body>
</html>
"""


def _design_doc(payload: dict[str, Any]) -> str:
    return """# Skill38/Bridge 新式教师协议静态技能包设计冷存

Date: 2026-06-10
Route: GL / learning validation
Status: static package design landed, no live test executed

## 定义

本包把 Skill37 的成功证据、near-miss 边界和 APV2.2 core-loop 底座整理成 Skill38/Bridge 的新式教师协议静态技能包。它只定义后续如何教、如何测、如何审计，不直接声称新 live 能力。

## 为什么这样设计

旧 Skill37 证明了中文日常对话训练路线有强证据，但 Live Fresh300 为 286/300，不能说已达到 290/300。直接继续冲分容易把补丁、测试、理论验证混在一起。新协议先拆 Stage 0-6 和五个补课微领域，再做 teacher-off、cold retest、ablation 和无泄漏审计。

## 可观测证据

- Stage 0-6 完整定义。
- APV2.2 short_term_slot、residual B、lag successor、negative feedback repair state 四类信号进入验收契约。
- Codex 被限制为外部教师、出题人、阅卷人和补课设计者。
- 学生侧保持 student_side_llm=false。
- 未运行 Fresh300，未修改 Skill37 runtime。

## 反例

把 Codex 标准答案写成 answer table、regex route、关键词硬门或整句动作宏，都会使本包失效。把 GL 静态包说成 AP-Core runtime 持久记忆证明，也属于路线混淆。
"""


def _self_review_doc(payload: dict[str, Any]) -> str:
    review = payload["self_review"]
    return f"""# Skill38/Bridge 新式教师协议静态技能包自审

## 审查结论

verdict: `{review['verdict']}`

## 已审查项目

- Stage 0-6 是否完整：`{review['stage_0_6_complete']}`
- 五个补课微领域是否完整：`{review['micro_domain_ids_complete']}`
- APV2.2 信号契约是否完整：`{review['apv22_contract_complete']}`
- Codex 是否只在外部教师边界内：`{review['codex_external_teacher_boundary_ok']}`
- student_side_llm 是否为 false：`{review['student_side_llm_false']}`
- live 是否未运行：`{review['live_not_run']}`
- route separation 是否保持：`{review['route_separation_ok']}`

## 仍需完成

本轮是静态包，不是能力通过。后续必须执行 teacher-off、cold retest、ablation 和 no-leakage/no-solver 审计，再决定是否进入 Codex Fresh300。
"""


def _final_summary_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# Skill38/Bridge 新式教师协议静态技能包最终汇总

## 结果

- passed: `{summary['passed']}`
- package_type: `{summary['package_type']}`
- stage_count: `{summary['stage_count']}`
- micro_domain_count: `{summary['micro_domain_count']}`
- apv22_signal_count: `{summary['apv22_signal_count']}`
- live_fresh300_run: `{summary['live_fresh300_run']}`

## 克制结论

本轮证明的是 Skill38/Bridge 静态技能包已经准备好，可以进入微领域 teacher-off/cold/ablation 实验。它不证明 Skill38 live 通过，不证明 Fresh300 达标，不证明广域开放世界中文对话成熟，也不把 GL replay 写成 AP-Core runtime proof。
"""


def _write_outputs(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{ARTIFACT_ID}_report.json"
    package_path = output_dir / f"{ARTIFACT_ID}_package.json"
    markdown_path = output_dir / "Skill38_CodexTeacherJudge_Bridge_StaticPackage_Report.md"
    html_path = output_dir / "Skill38_CodexTeacherJudge_Bridge_StaticPackage.html"
    paths = {
        "json": report_path,
        "package": package_path,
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
        "source_evidence": payload["source_evidence"],
        "stage_plan": payload["stage_plan"],
        "micro_domains": payload["micro_domains"],
        "apv22_signal_contract": payload["apv22_signal_contract"],
        "codex_teacher_judge_protocol": payload["codex_teacher_judge_protocol"],
        "acceptance_plan": payload["acceptance_plan"],
        "self_review": payload["self_review"],
        "output_paths": payload["output_paths"],
    }
    _write_json(report_path, payload)
    _write_json(package_path, package)
    markdown_path.write_text(_markdown_report(payload), encoding="utf-8")
    html_path.write_text(_html_report(payload), encoding="utf-8")
    DESIGN_DOC.write_text(_design_doc(payload), encoding="utf-8")
    SELF_REVIEW_DOC.write_text(_self_review_doc(payload), encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(_final_summary_doc(payload), encoding="utf-8")
    _write_json(report_path, payload)
    _write_json(package_path, package)
    return payload["output_paths"]


def run_gl_skill38_codex_teacher_judge_bridge_static_package(output_dir: str | Path | None = None) -> dict[str, Any]:
    source = _source_evidence()
    boundary = _boundary()
    stages = _stage_plan()
    micro_domains = _micro_domains()
    apv22_signals = _apv22_signal_contract()
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "source_evidence": source,
        "boundary": boundary,
        "summary": _summary(source, boundary, stages, micro_domains, apv22_signals),
        "stage_plan": stages,
        "micro_domains": micro_domains,
        "apv22_signal_contract": apv22_signals,
        "codex_teacher_judge_protocol": _codex_teacher_judge_protocol(),
        "acceptance_plan": _acceptance_plan(),
        "success_examples": _success_examples(),
    }
    payload["self_review"] = _self_review(payload)
    _write_outputs(payload, Path(output_dir) if output_dir else OUT_DIR)
    return payload


def main() -> int:
    payload = run_gl_skill38_codex_teacher_judge_bridge_static_package()
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))
    return 0 if payload.get("summary", {}).get("passed") is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
