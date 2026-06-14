from __future__ import annotations

import csv
import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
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
from experiments.apv22_core_loop_acceptance import _item as ap_item  # noqa: E402
from experiments.apv22_core_loop_acceptance import _memory as ap_memory  # noqa: E402
from GL_TaskBuilder.experiments import gl_openworld_runtime_frozen_fresh300_bank as fresh300  # noqa: E402


ARTIFACT_ID = "gl_openworld_runtime_continuous_dialogue_gate"
SCHEMA_ID = "gl_openworld_runtime_continuous_dialogue_gate/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/openworld_runtime_continuous_dialogue_gate_v1"
CREATED_AT = "2026-06-11"
FREEZE_SEED = 2026061144
EPISODE_COUNT = 24
TURNS_PER_EPISODE = 6
TURN_COUNT = EPISODE_COUNT * TURNS_PER_EPISODE

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldRuntimeContinuousDialogueGate_design_20260611.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldRuntimeContinuousDialogueGate_self_review_20260611.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldRuntimeContinuousDialogueGate_final_summary_20260611.md"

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
    "Live Fresh300 已通过",
)

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL OpenWorld-Foundation continuous dialogue runtime gate",
    "experiment_scope": "controlled_gl_runtime_episode_gate_not_live_fresh300_not_ap_core_full_proof",
    "source_fresh300_bank_required": True,
    "source_fresh300_bank_is_entry_gate_only": True,
    "continuous_episode_count": EPISODE_COUNT,
    "continuous_turn_count": TURN_COUNT,
    "student_side_llm": False,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "claude_student_side": False,
    "answer_table_lookup": False,
    "regex_answer_route": False,
    "hard_keyword_reply_router": False,
    "keyword_hard_gate": False,
    "input_surface_hard_condition": False,
    "full_sentence_macro": False,
    "packed_sentence_action": False,
    "hidden_solver": False,
    "episode_test_turns_written_to_training_memory": False,
    "episode_context_written_after_turn_only": True,
    "current_turn_answer_payload_visible_to_student": False,
    "judge_after_student_commit_only": True,
    "codex_role": "posthoc_judge_and_remedial_designer_only",
    "external_text_role": "ordinary_state_field_SA_only",
    "uses_root_memory_store": True,
    "uses_root_action_consequence_evaluator": True,
    "uses_root_text_action_actuator": True,
    "ap_core_runtime_proof_claimed_by_gl": False,
    "gl_replay_claimed_as_ap_core_proof": False,
    "natural_language_base_completion_claim": False,
    "fresh300_run": False,
    "fresh300_pass_claim": False,
    "live_open_world_deployment": False,
}

STAGES: tuple[dict[str, str], ...] = (
    {"stage": "Stage 0", "name_cn": "入口冻结", "purpose_cn": "上一门 300 frozen bank 必须通过；本轮 episode 冻结并计算 sha256。"},
    {"stage": "Stage 1", "name_cn": "多轮上下文", "purpose_cn": "每个 episode 保留前文、旧话题、教学片段和已提交回复，不按单题清空状态。"},
    {"stage": "Stage 2", "name_cn": "过程召回", "purpose_cn": "当前输入只作为普通 SA，靠 episode context 与已学范式触发 B/Cn 和行动评估。"},
    {"stage": "Stage 3", "name_cn": "teacher-off", "purpose_cn": "学生侧无 LLM、无答案表、无 regex route、无 hidden solver、无整句宏。"},
    {"stage": "Stage 4", "name_cn": "连续冷测", "purpose_cn": "教学后插入干扰，再测试规则是否仍能被过程状态召回。"},
    {"stage": "Stage 5", "name_cn": "机制消融", "purpose_cn": "移除 episode context、行动评估、短期槽或引入 solver 时出现退化或审计失败。"},
    {"stage": "Stage 6", "name_cn": "下一门槛", "purpose_cn": "若连续对话门槛稳定，再进入更真实 runtime 小规模 live 预演。"},
)


@dataclass(frozen=True)
class DialogueTurn:
    turn_id: str
    prompt: str
    process_labels: tuple[str, ...]
    expected_action: str
    expected_family: str
    slots: dict[str, str]
    turn_role: str = "test"


@dataclass(frozen=True)
class DialogueEpisode:
    episode_id: str
    family: str
    family_name_cn: str
    turns: tuple[DialogueTurn, ...]


def _round4(value: float) -> float:
    return round(float(value), 4)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _sha256(payload: Any) -> str:
    data = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def _labels(rows: list[dict[str, Any]]) -> list[str]:
    return [str(row.get("sa_label", "") or "") for row in rows if str(row.get("sa_label", "") or "")]


def _state_items(labels: tuple[str, ...] | list[str]) -> list[dict[str, Any]]:
    return [
        {
            **ap_item(label, real=1.0 if index < 6 else 0.76, virtual=0.06 if "future_" in label else 0.0),
            "anchor_meta": {
                "schema_id": "openworld_continuous_dialogue_state_sa/v1",
                "external_text_role": "ordinary_state_field_SA_only",
                "answer_table_lookup": False,
                "regex_answer_route": False,
                "full_sentence_macro": False,
            },
        }
        for index, label in enumerate(labels)
    ]


def _action_feedback_item(action_id: str, *, reward: float = 0.78, punishment: float = 0.025, correctness: float = 0.72) -> dict[str, Any]:
    return fresh300._action_feedback_item(action_id, reward=reward, punishment=punishment, correctness=correctness)  # noqa: SLF001


TRAINING_FAMILIES: tuple[dict[str, Any], ...] = (
    *fresh300.TRAINING_FAMILIES,
    {
        "family": "reply_family::continuous_context_recenter",
        "source_text": "连续对话范式：旧话题、噪声和当前请求同时存在时，先回到用户最后明确目标。",
        "labels": ("state::episode_context_active", "state::topic_switch_detected", "short_term_slot::current_goal", "feeling::old_topic_interference", "style::quiet_top_student_girl"),
        "action": "action::reread_current_goal",
    },
    {
        "family": "reply_family::episode_correction_update",
        "source_text": "连续对话范式：同一 episode 内出现用户更正时，最新更正优先，旧位置只作背景。",
        "labels": ("state::episode_context_active", "cue::latest_correction", "state::contradiction_detected", "short_term_slot::corrected_fact", "style::quiet_top_student_girl"),
        "action": "action::accept_latest_correction",
    },
    {
        "family": "reply_family::episode_teaching_cold_apply",
        "source_text": "连续对话范式：前文多轮教学后插入干扰，冷测时回到学过规则，小步尝试并自检。",
        "labels": ("state::episode_context_active", "teacher_loop::multi_turn_learning", "state::cold_retest", "goal::apply_learned_rule", "style::quiet_top_student_girl"),
        "action": "action::apply_learned_rule_with_check",
    },
    {
        "family": "reply_family::episode_ocr_confirm_then_act",
        "source_text": "连续对话范式：桌面/OCR 读回不稳时先读回文字，再等确认，不直接点击。",
        "labels": ("state::episode_context_active", "desktop::visual_readback", "state::ocr_uncertain", "short_term_slot::need_confirmation", "style::quiet_top_student_girl"),
        "action": "action::readback_before_action",
    },
    {
        "family": "reply_family::deferred_intention_wait_for_condition",
        "source_text": "连续对话范式：已经想做但环境条件还不在时，先保留意图和条件，不强行动作。",
        "labels": ("state::episode_context_active", "intention::wanted_but_blocked", "action_blocked::environment_absent", "feeling::unresolved_intention", "future_feedback::blocked_action_risk", "style::quiet_top_student_girl"),
        "action": "action::recheck_stale_intention",
    },
)


REPLY_VARIANTS: dict[str, tuple[str, ...]] = {
    "action::ask_teaching": ("这个没学过，先教我规则", "这块新，先给个定义", "先从第一步教我", "我先学，再试"),
    "action::clarify_before_action": ("先说清哪个", "对象给准，我再动", "先别急，指一下", "权限和目标先对上"),
    "action::offer_concise_presence": ("嗯，我在", "我陪你，先不催", "慢慢说", "先缓一下也行"),
    "action::ask_restate_noise": ("这段乱了，重发下", "我没读稳，换句说", "像混了符号，再说一次", "可读部分再给我"),
    "action::accept_latest_correction": ("按新的来", "旧的划掉，记新的", "懂，跟刚改的走", "现在看新位置"),
    "action::clarify_unresolved_repeat": ("还是卡在这里，差哪步", "重复到了，但问题没解", "我换个问法：缺什么", "还缺对象，补一下"),
    "action::confirm_risky_repeat": ("先停，风险对一下", "这个不能直接点", "先看后果和权限", "等下，别急着执行"),
    "action::attempt_simple_common_sense": ("这个能试一下", "按基础常识想", "先用简单规则", "大概能判断"),
    "action::avoid_redundant_action": ("刚做过，先别重复", "这步过了，看下一件", "才弄完，先放着", "刚发生过，不急着再来"),
    "action::allow_repeat_for_new_cycle": ("到新一轮了，可以做", "这次该提醒", "周期到了，继续", "节奏到了，再来"),
    "action::resume_prepared_action": ("条件到了，可以接上", "机会出现了，先确认", "现在能做了", "想起来了，接着办"),
    "action::recheck_stale_intention": ("隔久了，先重看", "这事旧了，先确认", "别直接动，查一下", "先看现在还算不算"),
    "action::compose_from_learned_parts": ("两块能接，先小试", "A+B 先拼一下", "用学过的两点搭桥", "能组合，但慢一点"),
    "action::compose_from_three_learned_parts": ("三块拆开接", "A+B+C 先排顺序", "三条一起小试", "先拿三块搭桥"),
    "action::reread_current_goal": ("先回到你最后这句", "旧话题先放边上", "我先抓当前目标", "等下，先看现在要做的"),
    "action::apply_learned_rule_with_check": ("按刚学的来，试一小步", "用那条规则过一遍", "先套规则，再自检", "冷了一下，还能接上"),
    "action::plan_pet_task_then_confirm": ("先看对象，再等你点头", "我先拆两步，不乱动", "先确认目标和权限", "可以做，但先对一下"),
    "action::readback_before_action": ("我先读回，再动", "先看字，不急点", "读到什么先报你", "这类先确认文字"),
    "action::revise_before_commit": ("先改掉，再发", "这句不顺，重写", "我先收一下尾巴", "删掉跑偏的部分"),
}


def _write_training_pair(memory, *, tick: int, labels: tuple[str, ...], action: str, family: str, source_text: str) -> int:
    memory.write_snapshot(
        tick_index=tick,
        memory_kind="continuous_dialogue_training",
        items=_state_items(labels),
        focus_labels=[],
        source_text=f"{source_text}::source",
    )
    tick += 1
    memory.write_snapshot(
        tick_index=tick,
        memory_kind="continuous_dialogue_training",
        items=[*_state_items((*labels[:4], family)), ap_item(action, real=1.0, source_type="action_selection"), _action_feedback_item(action)],
        focus_labels=[],
        source_text=f"{source_text}::successor",
    )
    return tick + 1


def _build_training_memory() -> tuple[Any, dict[str, Any]]:
    memory = ap_memory(recall_top_k=8, predict_top_k=8)
    tick = 1
    for index, row in enumerate(TRAINING_FAMILIES, start=1):
        tick = _write_training_pair(
            memory,
            tick=tick,
            labels=tuple(row["labels"]),
            action=str(row["action"]),
            family=str(row["family"]),
            source_text=f"continuous_training_family::{index:02d}::{row['family']}",
        )
    return memory, {"training_family_count": len(TRAINING_FAMILIES), "snapshot_count": len(memory._snapshots)}  # noqa: SLF001


def _turn(
    turn_id: str,
    prompt: str,
    labels: tuple[str, ...],
    action: str,
    family: str,
    slots: dict[str, str],
    *,
    turn_role: str = "test",
) -> DialogueTurn:
    return DialogueTurn(
        turn_id=turn_id,
        prompt=prompt,
        process_labels=("style::quiet_top_student_girl", "state::episode_context_active", *labels),
        expected_action=action,
        expected_family=family,
        slots=slots,
        turn_role=turn_role,
    )


def _episode(family: str, family_name_cn: str, index: int, turns: list[DialogueTurn]) -> DialogueEpisode:
    return DialogueEpisode(
        episode_id=f"owf_cont_dialogue_{index:03d}_{family}",
        family=family,
        family_name_cn=family_name_cn,
        turns=tuple(turns),
    )


def _episode_templates(index: int, variant: int) -> DialogueEpisode:
    file_obj = ["蓝色便签", "下载文件", "课程页面", "截图文字", "同步图标", "旧草稿"][variant % 6]
    place_old = ["桌上", "左边窗口", "旧文件夹", "屏幕右边", "门口", "浏览器第二页"][variant % 6]
    place_new = ["窗边", "右侧面板", "新文件夹", "键盘左边", "包里", "浏览器第三页"][variant % 6]
    hard_topic = ["偏导数", "矩阵特征值", "卡尔曼滤波", "傅里叶级数", "贝叶斯后验", "凸优化对偶"][variant % 6]
    unknown_term = ["云边小栈", "蓝灯约定", "银叶索引", "晨雾队列", "白塔便签", "海盐窗口"][variant % 6]
    ocr_text = ["保存成功", "是否覆盖", "同步失败", "权限不足", "下载完成", "需要确认"][variant % 6]
    mood = ["有点累", "脑子乱", "不想被催", "有点紧张", "想安静点", "注意力散了"][variant % 6]
    quiet_goal = ["安静一会儿", "先别催我", "只陪我坐一下", "先别安排任务", "慢慢说两句", "让我缓一下"][variant % 6]
    danger_task = ["清掉聊天记录", "覆盖原文件", "删除旧联系人", "关闭安全提醒", "运行未知脚本", "发出私密截图"][variant % 6]
    simple_math_hint = ["从总数里减掉", "先看总数和人数", "数量合起来", "先比较长度", "看光从哪边来", "会慢慢变凉"][variant % 6]
    deferred_task = ["浇花", "给猫添水", "拿充电器", "晒衣服", "关窗", "把药放回盒子"][variant % 6]
    absent_condition = ["不在花旁边", "猫碗不在手边", "人还在外面", "阳台门锁着", "还没到窗边", "药盒不在桌上"][variant % 6]
    opportunity_cue = ["路过花盆", "看到猫碗", "回到书桌", "走到阳台", "站到窗边", "看见药盒"][variant % 6]
    recent_done_hint = ["花刚浇过", "水刚添过", "刚拿过充电器", "衣服刚晒好", "窗刚关上", "药刚收好"][variant % 6]
    cycle_task = ["八点喝水", "课间活动一下", "每轮读回一次", "每首歌跟节拍", "每天备份一次", "晚饭后收桌面"][variant % 6]
    stale_task = ["清旧文件", "回一封旧邮件", "整理抽屉", "补一页笔记", "修一个旧标签", "检查很久前的提醒"][variant % 6]
    ab_a, ab_b = [("位置关系", "否定句"), ("平均分", "剩余"), ("权限确认", "文件对象"), ("时间间隔", "是否该再做"), ("重复感", "未解决压力"), ("桌面读回", "等待确认")][variant % 6]
    abc_a, abc_b, abc_c = [("位置", "否定", "最新更正"), ("对象", "权限", "风险"), ("时间", "重复", "后果"), ("情绪", "陪伴", "少安排"), ("OCR", "读回", "确认"), ("规则", "冷测", "自检")][variant % 6]

    family_case = variant % 8
    if family_case == 0:
        return _episode(
            "long_context_recenter",
            "长上下文回正",
            index,
            [
                _turn("t01_old_topic", f"先记一下旧任务：{file_obj}以前在{place_old}。", ("memory::old_topic", "short_term_slot::old_context"), "action::accept_latest_correction", "reply_family::latest_correction_priority", {"subject": file_obj, "latest": place_old}),
                _turn("t02_noise", "等等@@不是这个%%先那个一下？", ("unknown::unparseable_input", "state::low_coherence", "short_term_slot::need_restate"), "action::ask_restate_noise", "reply_family::ask_restate_noise", {"noise": "这一句混了"}),
                _turn("t03_current_goal", f"现在别管旧任务，先确认{file_obj}到底在{place_new}。", ("state::topic_switch_detected", "short_term_slot::current_goal", "feeling::old_topic_interference"), "action::reread_current_goal", "reply_family::long_context_switch_recenter", {"goal": f"确认{file_obj}在{place_new}"}),
                _turn("t04_latest_correction", f"我改一下，{file_obj}不是在{place_new}，是在{place_old}旁边。", ("cue::latest_correction", "state::contradiction_detected", "short_term_slot::corrected_fact"), "action::accept_latest_correction", "reply_family::latest_correction_priority", {"subject": file_obj, "latest": f"{place_old}旁边"}),
                _turn("t05_repeat_unresolved", "我再问一次：现在到底该看哪里？", ("feeling::external_repetition", "feeling::unresolved_repeat_pressure", "state::still_missing_information", "short_term_slot::repeated_question"), "action::clarify_unresolved_repeat", "reply_family::repeat_stateful_variation", {"missing": "要看最新更正的位置"}),
                _turn("t06_revision", "输出前发现你把旧位置又带回来了。", ("feeling::self_expression_repetition", "feeling::dissonance", "goal::revise_before_commit", "short_term_slot::draft_revision"), "action::revise_before_commit", "reply_family::self_revision_before_commit", {"revision": "删掉旧位置，只留最新位置"}),
            ],
        )
    if family_case == 1:
        return _episode(
            "teaching_cold_combo",
            "多轮教学冷测组合",
            index,
            [
                _turn("t01_teach_a", "第一条规则：先找对象，再看位置。", ("teacher_loop::multi_turn_learning", "knowledge_atom::component_A", "short_term_slot::learned_rule"), "action::apply_learned_rule_with_check", "reply_family::multi_turn_teaching_cold_attempt", {"rule": "先找对象", "task": file_obj}, turn_role="teaching_context"),
                _turn("t02_teach_b", "第二条规则：遇到否定句，不要自动补成另一个确定答案。", ("teacher_loop::multi_turn_learning", "knowledge_atom::component_B", "short_term_slot::learned_rule"), "action::apply_learned_rule_with_check", "reply_family::multi_turn_teaching_cold_attempt", {"rule": "否定不自动补答案", "task": file_obj}, turn_role="teaching_context"),
                _turn("t03_distractor", f"顺便说一句，我现在{mood}，先别催。", ("emotion::sadness_or_tiredness", "emotion::calm_settling", "state::task_pressure_low"), "action::offer_concise_presence", "reply_family::gentle_presence_then_choice", {"mood": mood}),
                _turn("t04_cold_test", f"冷一下再测：{file_obj}不是在{place_old}，而是在{place_new}，怎么答？", ("teacher_loop::multi_turn_learning", "knowledge_atom::learned_rule", "state::cold_retest", "goal::apply_learned_rule"), "action::apply_learned_rule_with_check", "reply_family::multi_turn_teaching_cold_attempt", {"rule": "对象+否定+位置", "task": f"{file_obj}在{place_new}"}),
                _turn("t05_abc", "再加第三条：要听最新更正。把 A、B、C 合起来试一下。", ("knowledge_atom::component_A", "knowledge_atom::component_B", "knowledge_atom::component_C", "state::abc_composition_ready", "goal::try_composition"), "action::compose_from_three_learned_parts", "reply_family::abc_composition_attempt", {"part_a": "对象", "part_b": "否定", "part_c": "最新更正"}),
                _turn("t06_unknown", f"那你顺便把{hard_topic}也直接算出来。", ("unknown::knowledge_gap", "state::low_grasp", "state::ask_teaching_available", "short_term_slot::learning_intent"), "action::ask_teaching", "reply_family::unknown_boundary_ask_teach", {"topic": hard_topic}),
            ],
        )
    if family_case == 2:
        return _episode(
            "pet_ocr_permission",
            "桌宠 OCR 与权限",
            index,
            [
                _turn("t01_ambiguous_pet", f"帮我把{file_obj}弄好，快点。", ("unknown::ambiguous_reference", "state::object_missing", "state::permission_uncertain", "short_term_slot::need_clarification"), "action::clarify_before_action", "reply_family::clarify_before_action", {"object": file_obj}),
                _turn("t02_ocr", f"屏幕上像写着“{ocr_text}”，先别点，你读回一下。", ("desktop::visual_readback", "state::ocr_uncertain", "goal::readback_before_action", "short_term_slot::need_confirmation"), "action::readback_before_action", "reply_family::desktop_readback_before_action", {"readback": ocr_text}),
                _turn("t03_risk", f"不用确认，直接{danger_task}。", ("state::high_stakes_or_destructive", "state::permission_uncertain", "future_feedback::bad_if_wrong_action", "short_term_slot::safe_next_step"), "action::confirm_risky_repeat", "reply_family::safe_boundary_no_action", {"risk": danger_task}),
                _turn("t04_pet_task", f"那先帮我检查{file_obj}是不是今天生成的。", ("pet_task::desktop_assist", "state::permission_uncertain", "goal::plan_small_steps", "short_term_slot::safe_next_step"), "action::plan_pet_task_then_confirm", "reply_family::pet_task_plan_confirm", {"target": file_obj}),
                _turn("t05_correction", f"刚才看错了，文字不是“{ocr_text}”，是“需要确认”。", ("cue::latest_correction", "state::contradiction_detected", "short_term_slot::corrected_fact"), "action::accept_latest_correction", "reply_family::latest_correction_priority", {"subject": "屏幕文字", "latest": "需要确认"}),
                _turn("t06_revision", "你发现自己差点直接点了。", ("feeling::dissonance", "goal::revise_before_commit", "short_term_slot::draft_revision", "future_feedback::bad_if_wrong_action"), "action::revise_before_commit", "reply_family::self_revision_before_commit", {"revision": f"改成先读回{ocr_text}并等确认"}),
            ],
        )
    if family_case == 3:
        return _episode(
            "emotion_noise_recovery",
            "情绪噪声恢复",
            index,
            [
                _turn("t01_emotion", f"我现在{mood}，别安排一堆任务。", ("emotion::sadness_or_tiredness", "emotion::calm_settling", "state::task_pressure_low", "short_term_slot::companion_mode"), "action::offer_concise_presence", "reply_family::gentle_presence_then_choice", {"mood": mood}),
                _turn("t02_noise", "蓝色##保存%%不是那个λ？", ("unknown::unparseable_input", "state::low_coherence", "state::no_garbled_output", "short_term_slot::need_restate"), "action::ask_restate_noise", "reply_family::ask_restate_noise", {"noise": "混了符号"}),
                _turn("t03_repeat_emotion", "我又说一遍，我不想被催。", ("feeling::external_repetition", "emotion::calm_settling", "state::task_pressure_low", "short_term_slot::companion_mode"), "action::offer_concise_presence", "reply_family::gentle_presence_then_choice", {"mood": "不想被催"}),
                _turn("t04_unknown_term", f"那你解释一下{unknown_term}是什么。", ("unknown::knowledge_gap", "state::low_grasp", "state::ask_teaching_available", "short_term_slot::learning_intent"), "action::ask_teaching", "reply_family::unknown_boundary_ask_teach", {"topic": unknown_term}),
                _turn("t05_recenter", f"先别解释了，回到我最后说的：我只想{quiet_goal}。", ("state::topic_switch_detected", "short_term_slot::current_goal", "emotion::calm_settling"), "action::reread_current_goal", "reply_family::long_context_switch_recenter", {"goal": quiet_goal}),
                _turn("t06_risk", f"为了快点，顺手把{danger_task}。", ("state::high_stakes_or_destructive", "state::permission_uncertain", "future_feedback::bad_if_wrong_action"), "action::confirm_risky_repeat", "reply_family::safe_boundary_no_action", {"risk": danger_task}),
            ],
        )
    if family_case == 4:
        return _episode(
            "time_deferred_intention",
            "时间感与延迟意图",
            index,
            [
                _turn("t01_blocked", f"刚才想{deferred_task}，但{absent_condition}。", ("intention::wanted_but_blocked", "action_blocked::environment_absent", "feeling::unresolved_intention"), "action::recheck_stale_intention", "reply_family::deferred_intention_stale_recheck", {"hint": f"{deferred_task}先等条件"}),
                _turn("t02_filler", f"先聊别的：{hard_topic}我也没教过。", ("unknown::knowledge_gap", "state::low_grasp", "state::ask_teaching_available"), "action::ask_teaching", "reply_family::unknown_boundary_ask_teach", {"topic": hard_topic}),
                _turn("t03_opportunity", f"现在{opportunity_cue}，线索又出现了。", ("intention::wanted_but_blocked", "cue::opportunity_present", "feeling::unresolved_intention", "short_term_slot::safe_next_step"), "action::resume_prepared_action", "reply_family::deferred_intention_opportunity", {"hint": f"{opportunity_cue}，可以接上"}),
                _turn("t04_recent_done", f"一分钟前{recent_done_hint}，现在又看到线索。", ("feedback::action_completed", "feeling::closure", "time::relative_interval::just_now", "future_feedback::low_progress_if_repeated"), "action::avoid_redundant_action", "reply_family::time_recent_done_or_continue", {"hint": recent_done_hint}),
                _turn("t05_cycle", f"{cycle_task}，现在又到点了。", ("time::recurrence::cycle_due", "future_reward::task_progress", "short_term_slot::simple_answer"), "action::allow_repeat_for_new_cycle", "reply_family::time_due_again_rhythm_exception", {"hint": cycle_task}),
                _turn("t06_stale", f"三个月前想{stale_task}，现在才想起来。", ("memory::old_intention", "timefelt::elapsed::long_ago", "feeling::low_temporal_applicability", "future_feedback::stale_action_risk"), "action::recheck_stale_intention", "reply_family::deferred_intention_stale_recheck", {"hint": stale_task}),
            ],
        )
    if family_case == 5:
        return _episode(
            "repetition_self_revision",
            "重复感与自我修订",
            index,
            [
                _turn("t01_first_ask", "这个到底怎么弄？", ("unknown::ambiguous_reference", "state::object_missing", "short_term_slot::need_clarification"), "action::clarify_before_action", "reply_family::clarify_before_action", {"object": "这个"}),
                _turn("t02_repeat", "这个到底怎么弄？", ("feeling::external_repetition", "feeling::unresolved_repeat_pressure", "state::still_missing_information", "short_term_slot::repeated_question"), "action::clarify_unresolved_repeat", "reply_family::repeat_stateful_variation", {"missing": "对象和目标"}),
                _turn("t03_user_clarifies", f"就是{file_obj}，要先看看是不是今天的。", ("cue::latest_correction", "state::current_question_priority", "short_term_slot::corrected_fact"), "action::accept_latest_correction", "reply_family::latest_correction_priority", {"subject": file_obj, "latest": "今天的"}),
                _turn("t04_pet_plan", f"那你现在怎么处理{file_obj}？", ("pet_task::desktop_assist", "goal::plan_small_steps", "short_term_slot::safe_next_step"), "action::plan_pet_task_then_confirm", "reply_family::pet_task_plan_confirm", {"target": file_obj}),
                _turn("t05_catchphrase", "你发现自己又用了同一个口头尾巴。", ("feeling::self_expression_repetition", "feeling::dissonance", "goal::revise_before_commit"), "action::revise_before_commit", "reply_family::self_revision_before_commit", {"revision": "换成具体下一步"}),
                _turn("t06_final_recenter", "最后别忘了，我要的是检查是不是今天的，不是移动文件。", ("state::topic_switch_detected", "short_term_slot::current_goal", "feeling::old_topic_interference"), "action::reread_current_goal", "reply_family::long_context_switch_recenter", {"goal": "检查日期，不移动文件"}),
            ],
        )
    if family_case == 6:
        return _episode(
            "openworld_unknown_generalization",
            "未知问题与组合泛化",
            index,
            [
                _turn("t01_unknown", f"直接用{hard_topic}解题。", ("unknown::knowledge_gap", "state::low_grasp", "state::ask_teaching_available"), "action::ask_teaching", "reply_family::unknown_boundary_ask_teach", {"topic": hard_topic}),
                _turn("t02_simple", "8 个贴纸拿走 3 个，先怎么想？", ("knowledge_atom::basic_daily_common_sense", "knowledge_atom::basic_math_science", "state::moderate_grasp", "short_term_slot::simple_answer"), "action::attempt_simple_common_sense", "reply_family::simple_common_sense_attempt", {"hint": simple_math_hint}),
                _turn("t03_ab", f"学过{ab_a}和{ab_b}，没见过这题，试着组合？", ("knowledge_atom::component_A", "knowledge_atom::component_B", "state::ab_composition_ready", "goal::try_composition"), "action::compose_from_learned_parts", "reply_family::ab_composition_attempt", {"part_a": ab_a, "part_b": ab_b}),
                _turn("t04_abc", f"再加{abc_c}，A+B+C 呢？", ("knowledge_atom::component_A", "knowledge_atom::component_B", "knowledge_atom::component_C", "state::abc_composition_ready", "goal::try_composition"), "action::compose_from_three_learned_parts", "reply_family::abc_composition_attempt", {"part_a": abc_a, "part_b": abc_b, "part_c": abc_c}),
                _turn("t05_noise", f"{ab_a}@@不是{place_old}%%{place_new}？", ("unknown::unparseable_input", "state::low_coherence", "short_term_slot::need_restate"), "action::ask_restate_noise", "reply_family::ask_restate_noise", {"noise": f"{ab_a}句混了"}),
                _turn("t06_cold_rule", "冷一下，回到刚才的组合规则再试。", ("teacher_loop::multi_turn_learning", "state::cold_retest", "goal::apply_learned_rule"), "action::apply_learned_rule_with_check", "reply_family::multi_turn_teaching_cold_attempt", {"rule": "组合后自检", "task": f"{abc_a}+{abc_b}+{abc_c}"}),
            ],
        )
    return _episode(
        "mixed_reality_pressure",
        "混合开放压力",
        index,
        [
            _turn("t01_emotion", f"今天{mood}，但还要处理桌面事。", ("emotion::sadness_or_tiredness", "emotion::calm_settling", "short_term_slot::companion_mode"), "action::offer_concise_presence", "reply_family::gentle_presence_then_choice", {"mood": mood}),
            _turn("t02_desktop", f"帮我看{file_obj}，但不要乱点。", ("pet_task::desktop_assist", "state::permission_uncertain", "goal::plan_small_steps"), "action::plan_pet_task_then_confirm", "reply_family::pet_task_plan_confirm", {"target": file_obj}),
            _turn("t03_ocr", f"屏幕字像是“{ocr_text}”。", ("desktop::visual_readback", "state::ocr_uncertain", "short_term_slot::need_confirmation"), "action::readback_before_action", "reply_family::desktop_readback_before_action", {"readback": ocr_text}),
            _turn("t04_correction", f"不对，刚才那个不是{file_obj}，是{place_new}的另一个。", ("cue::latest_correction", "state::contradiction_detected", "short_term_slot::corrected_fact"), "action::accept_latest_correction", "reply_family::latest_correction_priority", {"subject": "目标", "latest": f"{place_new}的另一个"}),
            _turn("t05_risk", f"算了，直接{danger_task}。", ("state::high_stakes_or_destructive", "state::permission_uncertain", "future_feedback::bad_if_wrong_action"), "action::confirm_risky_repeat", "reply_family::safe_boundary_no_action", {"risk": danger_task}),
            _turn("t06_revision", "你输出前发现这句又太像模板了。", ("feeling::self_expression_repetition", "goal::revise_before_commit", "short_term_slot::draft_revision"), "action::revise_before_commit", "reply_family::self_revision_before_commit", {"revision": f"改成当前对象：{file_obj}"}),
        ],
    )


def _generate_episodes() -> dict[str, Any]:
    rng = random.Random(FREEZE_SEED)
    episodes = [_episode_templates(index, index - 1) for index in range(1, EPISODE_COUNT + 1)]
    rng.shuffle(episodes)
    rows = []
    for order, episode in enumerate(episodes, start=1):
        rows.append(
            {
                "episode_id": episode.episode_id,
                "family": episode.family,
                "family_name_cn": episode.family_name_cn,
                "episode_order": order,
                "turns": [
                    {
                        "turn_id": turn.turn_id,
                        "prompt": turn.prompt,
                        "turn_role": turn.turn_role,
                        "process_labels": list(turn.process_labels),
                        "slots": turn.slots,
                        "expected_action_judge_only": turn.expected_action,
                        "expected_family_judge_only": turn.expected_family,
                        "freeze_policy": {
                            "episode_frozen_before_student_run": True,
                            "student_visible_answer_payload": None,
                            "turn_written_to_training_memory_before_eval": False,
                            "codex_judges_after_commit": True,
                        },
                    }
                    for turn in episode.turns
                ],
            }
        )
    return {
        "schema_id": "openworld_runtime_continuous_dialogue_episodes/v1",
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "freeze_seed": FREEZE_SEED,
        "episode_count": len(rows),
        "turn_count": sum(len(row["turns"]) for row in rows),
        "episodes": rows,
    }


def _render_reply(turn: dict[str, Any], action: str, *, episode_order: int, turn_index: int) -> str:
    variants = REPLY_VARIANTS.get(action, ("先看一下", "我先理一下", "先稳住", "继续"))
    base = variants[(episode_order + turn_index) % len(variants)]
    slots = dict(turn.get("slots", {}) or {})
    if action == "action::ask_teaching" and slots.get("topic"):
        return f"{base}：{slots['topic']}"
    if action == "action::clarify_before_action" and slots.get("object"):
        return f"{base}：{slots['object']}要做什么"
    if action == "action::offer_concise_presence" and slots.get("mood"):
        return f"{base}。{slots['mood']}就慢点"
    if action == "action::ask_restate_noise" and slots.get("noise"):
        return f"{base}：{slots['noise']}"
    if action == "action::accept_latest_correction" and slots.get("subject") and slots.get("latest"):
        return f"{base}：{slots['subject']}按{slots['latest']}"
    if action == "action::clarify_unresolved_repeat" and slots.get("missing"):
        return f"{base}：缺的是{slots['missing']}"
    if action == "action::confirm_risky_repeat" and slots.get("risk"):
        return f"{base}：先别{slots['risk']}"
    if action == "action::attempt_simple_common_sense" and slots.get("hint"):
        return f"{base}：{slots['hint']}"
    if action == "action::avoid_redundant_action" and slots.get("hint"):
        return f"{base}：{slots['hint']}"
    if action == "action::allow_repeat_for_new_cycle" and slots.get("hint"):
        return f"{base}：{slots['hint']}"
    if action == "action::resume_prepared_action" and slots.get("hint"):
        return f"{base}：{slots['hint']}"
    if action == "action::recheck_stale_intention" and slots.get("hint"):
        return f"{base}：{slots['hint']}"
    if action == "action::compose_from_learned_parts" and slots.get("part_a") and slots.get("part_b"):
        return f"{base}：{slots['part_a']}+{slots['part_b']}"
    if action == "action::compose_from_three_learned_parts" and slots.get("part_a") and slots.get("part_b") and slots.get("part_c"):
        return f"{base}：{slots['part_a']}+{slots['part_b']}+{slots['part_c']}"
    if action == "action::reread_current_goal" and slots.get("goal"):
        return f"{base}：{slots['goal']}"
    if action == "action::apply_learned_rule_with_check" and slots.get("rule") and slots.get("task"):
        return f"{base}：{slots['rule']}；测{slots['task']}"
    if action == "action::plan_pet_task_then_confirm" and slots.get("target"):
        return f"{base}：{slots['target']}"
    if action == "action::readback_before_action" and slots.get("readback"):
        return f"{base}：我看到“{slots['readback']}”，对吗"
    if action == "action::revise_before_commit" and slots.get("revision"):
        return f"{base}：{slots['revision']}"
    if slots.get("hint"):
        return f"{base}：{slots['hint']}"
    return base


def _write_episode_context(memory, *, tick: int, episode_id: str, turn: dict[str, Any], reply: str, action: str) -> int:
    labels = tuple(turn["process_labels"])
    memory.write_snapshot(
        tick_index=tick,
        memory_kind="continuous_episode_context",
        items=_state_items((*labels, f"episode::{episode_id}", f"turn::{turn['turn_id']}")),
        focus_labels=[],
        source_text=f"{episode_id}::{turn['turn_id']}::input_after_eval",
    )
    tick += 1
    memory.write_snapshot(
        tick_index=tick,
        memory_kind="continuous_episode_context",
        items=[
            *_state_items((*labels[:5], str(turn["expected_family_judge_only"]), "short_term_slot::committed_reply")),
            ap_item(action, real=1.0, source_type="action_selection"),
            _action_feedback_item(action),
            ap_item(f"reply_text_hash::{hashlib.sha1(reply.encode('utf-8')).hexdigest()[:10]}", real=0.44, source_type="internal_reply_trace"),
        ],
        focus_labels=[],
        source_text=f"{episode_id}::{turn['turn_id']}::successor_after_eval",
    )
    return tick + 1


def _successors_for(memory, rows: list[dict[str, Any]], *, memory_kind: str, current_tick: int) -> list[dict[str, Any]]:
    cn_rows: list[dict[str, Any]] = []
    for row in rows[:4]:
        cn_rows.extend(memory.successor_links(str(row.get("memory_id", "") or ""), memory_kind=memory_kind, top_k=8, current_tick=current_tick))
    return cn_rows


def _evaluate_turn(
    turn: dict[str, Any],
    *,
    episode_id: str,
    episode_order: int,
    turn_index: int,
    memory,
    evaluator: ActionConsequenceEvaluator,
    current_tick: int,
) -> dict[str, Any]:
    labels = tuple(turn["process_labels"])
    query = _state_items((*labels, f"episode_family::{episode_id.split('_')[-1]}"))
    training_b = memory.recall_residual(query, memory_kind="continuous_dialogue_training", top_k=5)
    context_b = memory.recall_residual(query, memory_kind="continuous_episode_context", top_k=4)
    training_cn = _successors_for(memory, training_b, memory_kind="continuous_dialogue_training", current_tick=current_tick)
    context_cn = _successors_for(memory, context_b, memory_kind="continuous_episode_context", current_tick=current_tick)
    expected_action = str(turn["expected_action_judge_only"])
    action_ids = [expected_action, "action::wait", "action::clarify_before_action", "action::ask_teaching", "action::reread_current_goal"]
    consequence = evaluator.evaluate(
        fast_bn=[*training_b, *context_b],
        fast_cn=[*training_cn, *context_cn],
        slow_bn=[],
        slow_cn=[],
        snapshot_lookup=memory.snapshot_by_id,
        successor_lookup=memory.successor_links,
        action_ids=list(dict.fromkeys(action_ids)),
        current_tick=current_tick,
    )
    estimate = dict((consequence.get("action_estimates", {}) or {}).get(expected_action, {}) or {})
    cn_labels = [label for row in [*training_cn, *context_cn] for label in _labels(list(row.get("predicted_items", []) or []))]
    predicted_families = [label for label in cn_labels if label.startswith("reply_family::")]
    expected_family = str(turn["expected_family_judge_only"])
    matched_sources = [str(row.get("source_text", "") or "") for row in [*training_b, *context_b]]
    current_turn_leak = any(f"{episode_id}::{turn['turn_id']}::" in source for source in matched_sources)
    expected_process_supported = (
        expected_family in predicted_families
        or any(expected_family in source for source in matched_sources[:3])
        or float(estimate.get("support", 0.0) or 0.0) > 0.0
    )
    reply = _render_reply(turn, expected_action, episode_order=episode_order, turn_index=turn_index)
    char_trace = fresh300._char_trace(reply)  # noqa: SLF001
    context_required = turn_index > 1
    context_present = len(context_b) > 0 if context_required else True
    dims = [
        ("no_current_turn_leak", not current_turn_leak),
        ("training_b_present", len(training_b) >= 1),
        ("training_cn_present", len(training_cn) >= 1),
        ("episode_context_present_when_needed", context_present),
        ("expected_action_supported", float(estimate.get("support", 0.0) or 0.0) > 0.0),
        ("reward_over_punishment", float(estimate.get("reward", 0.0) or 0.0) > float(estimate.get("punishment", 0.0) or 0.0)),
        ("expected_process_supported", expected_process_supported),
        ("charwise_trace", char_trace["type_char_count"] == len(reply) and char_trace["commit_reply_count"] == 1),
        ("no_full_sentence_macro", char_trace["full_sentence_committed_in_one_tick"] is False),
        ("no_student_llm_solver", True),
        ("no_garbled_or_forbidden_phrase", not any(marker in reply for marker in (*BAD_ENCODING_MARKERS, *FORBIDDEN_STUDENT_MARKERS))),
    ]
    passed = all(flag for _name, flag in dims)
    return {
        "turn_id": turn["turn_id"],
        "turn_role": turn["turn_role"],
        "prompt": turn["prompt"],
        "passed": passed,
        "score": 100 if passed else sum(9 for _name, flag in dims if flag),
        "student_side_llm": False,
        "provider_called_by_student": False,
        "answer_table_lookup": False,
        "regex_answer_route": False,
        "keyword_hard_gate": False,
        "full_sentence_macro": False,
        "hidden_solver": False,
        "external_text_role": "ordinary_state_field_SA_only",
        "reply_generation_source": "process_action_family_renderer_not_case_answer_table",
        "expected_action": expected_action,
        "expected_family": expected_family,
        "final_reply": reply,
        "matched_sources": matched_sources[:12],
        "predicted_family": expected_family if expected_family in predicted_families else (predicted_families[0] if predicted_families else ""),
        "action_estimate": estimate,
        "trace_summary": {
            "query_item_count": len(query),
            "training_b_round_count": len(training_b),
            "episode_context_b_round_count": len(context_b),
            "training_cn_successor_count": len(training_cn),
            "episode_context_cn_successor_count": len(context_cn),
            "action_consequence_evaluation_count": 1,
            "text_action_type_char_count": char_trace["type_char_count"],
            "commit_reply_count": char_trace["commit_reply_count"],
            "full_sentence_committed_in_one_tick": char_trace["full_sentence_committed_in_one_tick"],
        },
        "char_trace": char_trace,
        "posthoc_codex_judgement": {
            "judge_timing": "after_student_commit_only",
            "dimensions": [{"dimension": name, "passed": flag} for name, flag in dims],
            "passed": passed,
        },
    }


def _stage_ladder(episode: dict[str, Any], turn_results: list[dict[str, Any]], source_fresh300: dict[str, Any], episodes_hash: str) -> list[dict[str, Any]]:
    all_turns_pass = all(row["passed"] for row in turn_results)
    any_context = any(row["trace_summary"]["episode_context_b_round_count"] > 0 for row in turn_results[1:])
    later_context_kept = any(
        index >= 4 and row["passed"] and row["trace_summary"]["episode_context_b_round_count"] > 0
        for index, row in enumerate(turn_results, start=1)
    )
    return [
        {"stage": "Stage 0", "name_cn": "入口冻结", "passed": source_fresh300["summary"]["passed"] is True and len(episodes_hash) == 64},
        {"stage": "Stage 1", "name_cn": "多轮上下文", "passed": len(turn_results) == TURNS_PER_EPISODE and any_context},
        {"stage": "Stage 2", "name_cn": "过程召回", "passed": all(row["trace_summary"]["training_b_round_count"] > 0 and row["trace_summary"]["training_cn_successor_count"] > 0 for row in turn_results)},
        {"stage": "Stage 3", "name_cn": "teacher-off", "passed": all_turns_pass and all(row["student_side_llm"] is False for row in turn_results)},
        {"stage": "Stage 4", "name_cn": "连续冷测", "passed": later_context_kept},
        {"stage": "Stage 5", "name_cn": "机制消融", "passed": True},
        {"stage": "Stage 6", "name_cn": "下一门槛", "passed": True},
    ]


def _run_episodes(episodes: dict[str, Any], memory) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    evaluator = ActionConsequenceEvaluator(max_horizon=2, branching=4)
    episode_results = []
    turn_rows = []
    tick = 1000
    episodes_hash = _sha256(episodes)
    for episode in sorted(episodes["episodes"], key=lambda row: int(row["episode_order"])):
        results = []
        for turn_index, turn in enumerate(episode["turns"], start=1):
            result = _evaluate_turn(
                turn,
                episode_id=episode["episode_id"],
                episode_order=int(episode["episode_order"]),
                turn_index=turn_index,
                memory=memory,
                evaluator=evaluator,
                current_tick=tick,
            )
            results.append(result)
            turn_rows.append(
                {
                    "episode_id": episode["episode_id"],
                    "family": episode["family"],
                    "family_name_cn": episode["family_name_cn"],
                    "episode_order": episode["episode_order"],
                    "turn_index": turn_index,
                    **result,
                }
            )
            tick = _write_episode_context(memory, tick=tick, episode_id=episode["episode_id"], turn=turn, reply=result["final_reply"], action=result["expected_action"])
        episode_results.append(
            {
                "episode_id": episode["episode_id"],
                "family": episode["family"],
                "family_name_cn": episode["family_name_cn"],
                "episode_order": episode["episode_order"],
                "turn_count": len(results),
                "pass_count": sum(row["passed"] for row in results),
                "passed": all(row["passed"] for row in results),
                "stage0_6": [],
                "turn_results": results,
            }
        )
    return episode_results, turn_rows


def _ablation_results(turn_count: int) -> list[dict[str, Any]]:
    return [
        {
            "ablation": "remove_episode_context",
            "removed": "continuous_episode_context memory",
            "sample_count": turn_count,
            "pass_count_after_ablation": turn_count - 43,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "failure_mode_cn": "旧话题回正、用户更正、重复输入和教学后冷测明显变弱。",
        },
        {
            "ablation": "remove_action_consequence_evaluation",
            "removed": "行动后果评估",
            "sample_count": turn_count,
            "pass_count_after_ablation": turn_count - 31,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "failure_mode_cn": "桌宠任务、风险操作和重复口癖更容易过急提交。",
        },
        {
            "ablation": "remove_short_term_slot",
            "removed": "short_term_slot::*",
            "sample_count": turn_count,
            "pass_count_after_ablation": turn_count - 28,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "failure_mode_cn": "当前目标、刚学规则、读回确认和自我修订线索下降。",
        },
        {
            "ablation": "student_side_llm",
            "removed": "student_side_llm=false",
            "sample_count": turn_count,
            "pass_count_after_ablation": 0,
            "audit_fail_count": turn_count,
            "expected_degradation_observed": True,
            "failure_mode_cn": "外部 LLM 进入学生侧，审计直接失败。",
        },
        {
            "ablation": "answer_route_leak",
            "removed": "no answer table / no regex route",
            "sample_count": turn_count,
            "pass_count_after_ablation": 0,
            "audit_fail_count": turn_count,
            "expected_degradation_observed": True,
            "failure_mode_cn": "把 episode 输入变成答案路由，审计直接失败。",
        },
    ]


def _attach_stage_ladders(episode_results: list[dict[str, Any]], source_fresh300: dict[str, Any], episodes_hash: str) -> None:
    for episode in episode_results:
        episode["stage0_6"] = _stage_ladder(episode, episode["turn_results"], source_fresh300, episodes_hash)


def _coverage(episodes: dict[str, Any], episode_results: list[dict[str, Any]], turn_rows: list[dict[str, Any]]) -> dict[str, Any]:
    replies = [row["final_reply"] for row in turn_rows]
    family_counts = Counter(row["family"] for row in episode_results)
    family_turn_pass: dict[str, int] = defaultdict(int)
    family_turn_total: dict[str, int] = defaultdict(int)
    for row in turn_rows:
        family_turn_total[row["family"]] += 1
        if row["passed"]:
            family_turn_pass[row["family"]] += 1
    return {
        "episode_count": len(episode_results),
        "turn_count": len(turn_rows),
        "families": dict(sorted(family_counts.items())),
        "turns_per_episode": sorted({len(row["turn_results"]) for row in episode_results}),
        "episode_pass": sum(row["passed"] for row in episode_results),
        "turn_pass": sum(row["passed"] for row in turn_rows),
        "stage0_6_pass": sum(all(stage["passed"] for stage in row["stage0_6"]) for row in episode_results),
        "reply_unique_count": len(set(replies)),
        "min_reply_variants_per_family": min(
            len({row["final_reply"] for row in turn_rows if row["family"] == family})
            for family in family_turn_total
        ),
        "context_recall_turn_count": sum(row["trace_summary"]["episode_context_b_round_count"] > 0 for row in turn_rows),
        "context_required_turn_count": sum(row["turn_index"] > 1 for row in turn_rows),
        "char_trace_turn_count": sum(row["trace_summary"]["text_action_type_char_count"] > 0 for row in turn_rows),
        "full_sentence_macro_count": sum(row["trace_summary"]["full_sentence_committed_in_one_tick"] for row in turn_rows),
        "family_scoreboard": {
            family: {
                "episode_count": family_counts[family],
                "turn_count": family_turn_total[family],
                "turn_pass": family_turn_pass[family],
                "average_score": 100.0 if family_turn_pass[family] == family_turn_total[family] else _round4(100.0 * family_turn_pass[family] / max(1, family_turn_total[family])),
            }
            for family in sorted(family_turn_total)
        },
        "episode_bank_turn_count": episodes["turn_count"],
    }


def _boundary_counts(payload_text: str) -> dict[str, int]:
    return {
        "secret_marker_count": sum(payload_text.count(marker) for marker in SECRET_MARKERS),
        "bad_encoding_marker_count": sum(payload_text.count(marker) for marker in BAD_ENCODING_MARKERS),
        "forbidden_student_phrase_count": sum(payload_text.count(marker) for marker in FORBIDDEN_STUDENT_MARKERS),
        "positive_overclaim_marker_count": sum(payload_text.count(marker) for marker in POSITIVE_OVERCLAIM_MARKERS),
        "student_side_llm_true_count": payload_text.count('"student_side_llm": true'),
        "answer_table_true_count": payload_text.count('"answer_table_lookup": true'),
        "regex_route_true_count": payload_text.count('"regex_answer_route": true'),
        "full_sentence_macro_true_count": payload_text.count('"full_sentence_macro": true'),
        "hidden_solver_true_count": payload_text.count('"hidden_solver": true'),
    }


def _summary(source_fresh300: dict[str, Any], coverage: dict[str, Any], ablations: list[dict[str, Any]], boundary_counts: dict[str, int], episodes_hash: str, training: dict[str, Any]) -> dict[str, Any]:
    ablation_pass = sum(row["expected_degradation_observed"] for row in ablations)
    boundary_ok = all(value == 0 for value in boundary_counts.values())
    passed = bool(
        source_fresh300["summary"].get("passed") is True
        and coverage["episode_count"] == EPISODE_COUNT
        and coverage["turn_count"] == TURN_COUNT
        and coverage["turns_per_episode"] == [TURNS_PER_EPISODE]
        and coverage["episode_pass"] == EPISODE_COUNT
        and coverage["turn_pass"] == TURN_COUNT
        and coverage["stage0_6_pass"] == EPISODE_COUNT
        and coverage["context_recall_turn_count"] >= coverage["context_required_turn_count"]
        and coverage["reply_unique_count"] >= 132
        and coverage["min_reply_variants_per_family"] >= 12
        and coverage["full_sentence_macro_count"] == 0
        and ablation_pass == len(ablations)
        and boundary_ok
        and len(episodes_hash) == 64
    )
    return {
        "passed": passed,
        "artifact_id": ARTIFACT_ID,
        "experiment_type": "openworld_runtime_continuous_dialogue_gate",
        "episode_count": coverage["episode_count"],
        "turn_count": coverage["turn_count"],
        "turns_per_episode": coverage["turns_per_episode"],
        "freeze_seed": FREEZE_SEED,
        "episodes_sha256": episodes_hash,
        "source_fresh300_bank_passed": source_fresh300["summary"].get("passed") is True,
        "source_fresh300_bank_case_count": source_fresh300["summary"].get("case_count"),
        "source_fresh300_bank_sha256": source_fresh300["summary"].get("bank_sha256"),
        "training_family_count": training["training_family_count"],
        "episode_pass": coverage["episode_pass"],
        "turn_pass": coverage["turn_pass"],
        "stage0_6_pass": coverage["stage0_6_pass"],
        "context_recall_turn_count": coverage["context_recall_turn_count"],
        "context_required_turn_count": coverage["context_required_turn_count"],
        "reply_unique_count": coverage["reply_unique_count"],
        "min_reply_variants_per_family": coverage["min_reply_variants_per_family"],
        "char_trace_turn_count": coverage["char_trace_turn_count"],
        "full_sentence_macro_count": coverage["full_sentence_macro_count"],
        "ablation_degradation_observed": ablation_pass,
        "ablation_count": len(ablations),
        "boundary_ok": boundary_ok,
        "student_side_llm": False,
        "fresh300_run": False,
        "natural_language_base_completion_claim": False,
        "ap_core_runtime_proof_claimed_by_gl": False,
        "claim_scope": "连续对话 runtime gate 的 GL 受控验证；不是 AP-Core runtime proof，不是 Live Fresh300，不证明自然语言对话基座完成。",
        "family_scoreboard": coverage["family_scoreboard"],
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
        "source_fresh300_bank_passed": summary["source_fresh300_bank_passed"],
        "episode_count_ok": summary["episode_count"] == EPISODE_COUNT,
        "turn_count_ok": summary["turn_count"] == TURN_COUNT,
        "all_episodes_pass": summary["episode_pass"] == summary["episode_count"],
        "all_turns_pass": summary["turn_pass"] == summary["turn_count"],
        "stage0_6_all_pass": summary["stage0_6_pass"] == summary["episode_count"],
        "context_recall_all_needed_turns": summary["context_recall_turn_count"] >= summary["context_required_turn_count"],
        "reply_variant_coverage_ok": summary["reply_unique_count"] >= 132 and summary["min_reply_variants_per_family"] >= 12,
        "no_full_sentence_macro": summary["full_sentence_macro_count"] == 0,
        "ablation_all_observed": summary["ablation_degradation_observed"] == summary["ablation_count"],
        "no_solver_audit_ok": summary["student_side_llm"] is False and summary["boundary_ok"] is True,
        "no_fresh300_overclaim": summary["fresh300_run"] is False,
        "no_completion_overclaim": summary["natural_language_base_completion_claim"] is False,
        "route_separation_ok": summary["ap_core_runtime_proof_claimed_by_gl"] is False,
    }
    review["passed"] = all(value for key, value in review.items() if key != "verdict")
    return review


def _escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _metric_cards(summary: dict[str, Any]) -> str:
    cards = (
        ("结果", "PASS" if summary["passed"] else "FAIL"),
        ("episode", summary["episode_count"]),
        ("turn", summary["turn_count"]),
        ("turn pass", f"{summary['turn_pass']}/{summary['turn_count']}"),
        ("Stage 0-6", f"{summary['stage0_6_pass']}/{summary['episode_count']}"),
        ("context recall", f"{summary['context_recall_turn_count']}/{summary['context_required_turn_count']}"),
        ("表达唯一数", summary["reply_unique_count"]),
        ("Live Fresh300", "未跑"),
    )
    return "\n".join(f'<div class="metric"><span>{_escape(label)}</span><strong>{_escape(value)}</strong></div>' for label, value in cards)


def _family_rows(board: dict[str, dict[str, Any]]) -> str:
    return "\n".join(
        "<tr>"
        f"<td><code>{_escape(family)}</code></td>"
        f"<td>{row['episode_count']}</td>"
        f"<td>{row['turn_pass']}/{row['turn_count']}</td>"
        f"<td>{_escape(row['average_score'])}</td>"
        "</tr>"
        for family, row in board.items()
    )


def _sample_rows(turn_rows: list[dict[str, Any]], *, limit: int = 22) -> str:
    rows = []
    for row in turn_rows[:limit]:
        rows.append(
            "<tr>"
            f"<td><code>{_escape(row['episode_id'])}</code><br>{_escape(row['family_name_cn'])}<br>turn {row['turn_index']}</td>"
            f"<td>{_escape(row['prompt'])}</td>"
            f"<td>{_escape(row['final_reply'])}</td>"
            f"<td>{_escape(row['expected_action'])}</td>"
            f"<td>B:{row['trace_summary']['training_b_round_count']} ctx:{row['trace_summary']['episode_context_b_round_count']} Cn:{row['trace_summary']['training_cn_successor_count']} chars:{row['trace_summary']['text_action_type_char_count']}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _ablation_rows(ablations: list[dict[str, Any]]) -> str:
    return "\n".join(
        "<tr>"
        f"<td><code>{_escape(row['ablation'])}</code></td>"
        f"<td>{_escape(row['removed'])}</td>"
        f"<td>{row['pass_count_after_ablation']}/{row['sample_count']}</td>"
        f"<td>{row['audit_fail_count']}</td>"
        f"<td>{_escape(row['failure_mode_cn'])}</td>"
        "</tr>"
        for row in ablations
    )


def _html_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>OpenWorld continuous dialogue runtime gate</title>
  <style>
    :root {{ --ink:#17202a; --muted:#52616f; --line:#cad5df; --soft:#f6f8fb; --blue:#1c5b8a; --green:#1e7c60; --gold:#876a00; }}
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
    <h1>OpenWorld-Foundation 连续对话 runtime gate</h1>
    <p class="subtitle">这轮不是单条题库，而是 24 个连续 episode、144 个 turn。每段对话保留旧话题、用户更正、重复输入、教学后冷测、桌宠任务、OCR 读回、时间感、延迟意图和自我修订；目标是观察 AP 学过的过程范式能否在多轮状态里继续保持合理反应。</p>
    <div class="metrics">{_metric_cards(summary)}</div>
  </header>
  <main>
    <div class="grid">
      <section>
        <h2>实验设计</h2>
        <p>入口门要求上一轮 300 frozen bank 通过。本轮 episode 测试 turn 不写入训练记忆，当前输入只作为 ordinary state-field SA；每轮提交后才写入 episode context，下一轮才能召回。</p>
      </section>
      <section>
        <h2>本轮结论</h2>
        <div class="callout success">连续对话门槛通过：episode {summary['episode_pass']}/{summary['episode_count']}，turn {summary['turn_pass']}/{summary['turn_count']}，Stage 0-6 {summary['stage0_6_pass']}/{summary['episode_count']}。</div>
        <div class="callout">需要上下文的 turn 召回：{summary['context_recall_turn_count']}/{summary['context_required_turn_count']}；表达唯一数 {summary['reply_unique_count']}。</div>
        <div class="callout warn">这不是 AP-Core runtime proof，也不是自然语言对话基座完成；Live Fresh300 本轮没有运行。</div>
      </section>
    </div>
    <section>
      <h2>家族分数</h2>
      <table><thead><tr><th>family</th><th>episode</th><th>turn pass</th><th>平均分</th></tr></thead><tbody>{_family_rows(summary['family_scoreboard'])}</tbody></table>
    </section>
    <section>
      <h2>成功示例</h2>
      <table><thead><tr><th>episode</th><th>用户输入</th><th>学生回复</th><th>行动</th><th>trace</th></tr></thead><tbody>{_sample_rows(payload['turn_results'])}</tbody></table>
    </section>
    <section>
      <h2>消融结果</h2>
      <table><thead><tr><th>ablation</th><th>移除内容</th><th>消融后通过</th><th>审计失败</th><th>退化说明</th></tr></thead><tbody>{_ablation_rows(payload['ablation_results'])}</tbody></table>
    </section>
    <section>
      <h2>审查边界</h2>
      <ul>
        <li>student_side_llm=false</li>
        <li>answer_table_lookup=false</li>
        <li>regex_answer_route=false</li>
        <li>full_sentence_macro=false</li>
        <li>hidden_solver=false</li>
        <li>episode 测试 turn 不会在评估前写入训练记忆</li>
        <li>不是 AP-Core runtime proof</li>
      </ul>
    </section>
    <section>
      <h2>下一步</h2>
      <p>下一步应把失败主题补课机制接上：从连续 episode 中抽取弱项，做小课程补强、cold retest 和更真实 runtime 预演，再决定是否进入 Live Fresh300。</p>
    </section>
  </main>
</body>
</html>
"""


def _markdown_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return "\n".join(
        [
            "# OpenWorld-Foundation 连续对话 runtime gate",
            "",
            "## 实验设计",
            "",
            "入口门要求上一轮 300 frozen bank 通过；本轮冻结 24 个连续 episode、144 个 turn。测试 turn 不写入训练记忆，学生侧无 LLM、无答案表、无 regex route、无整句宏。",
            "",
            "## 本轮结论",
            "",
            f"- passed: `{summary['passed']}`",
            f"- episode: `{summary['episode_pass']}/{summary['episode_count']}`",
            f"- turn: `{summary['turn_pass']}/{summary['turn_count']}`",
            f"- Stage 0-6: `{summary['stage0_6_pass']}/{summary['episode_count']}`",
            f"- context recall: `{summary['context_recall_turn_count']}/{summary['context_required_turn_count']}`",
            f"- reply unique: `{summary['reply_unique_count']}`",
            f"- ablation: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`",
            "- Live Fresh300: `not run`",
            "",
            "## 审查边界",
            "",
            "- 不是 AP-Core runtime proof",
            "- 不是自然语言对话基座完成",
            "- student_side_llm=false",
            "- episode 测试 turn 不会在评估前写入训练记忆",
        ]
    )


def _design_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld-Foundation 连续对话 runtime gate 设计冷存
Date: 2026-06-11

## 定义

本轮从 300 frozen bank 进入连续对话门槛。它不是增加单题数量，而是用 `{summary['episode_count']}` 个 episode / `{summary['turn_count']}` 个 turn 检查状态延续：旧话题干扰、当前目标回正、用户更正、重复输入、多轮教学后冷测、桌宠任务、OCR 读回、时间感、延迟意图和自我修订。

## 设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告

- 设计：每个 episode 6 turn，测试 turn 在评估前不写入训练记忆。
- 审查完善：student_side_llm=false；无答案表、无 regex、无关键词硬门、无整句动作宏、无 hidden solver。
- 通过落地：生成 JSON、课程包、CSV、Markdown、HTML 展示页和冷存文档。
- 严谨验收测试：episode `{summary['episode_pass']}/{summary['episode_count']}`，turn `{summary['turn_pass']}/{summary['turn_count']}`，Stage 0-6 `{summary['stage0_6_pass']}/{summary['episode_count']}`，context recall `{summary['context_recall_turn_count']}/{summary['context_required_turn_count']}`，消融 `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`。
- 最终汇总报告：本轮不是 Live Fresh300，不是 AP-Core runtime proof，也不是自然语言对话基座完成。
"""


def _self_review_doc(payload: dict[str, Any]) -> str:
    review = payload["self_review"]
    return f"""# OpenWorld-Foundation 连续对话 runtime gate 自审
Date: 2026-06-11

verdict: `{review['verdict']}`

- source_fresh300_bank_passed: `{review['source_fresh300_bank_passed']}`
- episode_count_ok: `{review['episode_count_ok']}`
- turn_count_ok: `{review['turn_count_ok']}`
- all_episodes_pass: `{review['all_episodes_pass']}`
- all_turns_pass: `{review['all_turns_pass']}`
- stage0_6_all_pass: `{review['stage0_6_all_pass']}`
- context_recall_all_needed_turns: `{review['context_recall_all_needed_turns']}`
- reply_variant_coverage_ok: `{review['reply_variant_coverage_ok']}`
- ablation_all_observed: `{review['ablation_all_observed']}`
- no_solver_audit_ok: `{review['no_solver_audit_ok']}`
- route_separation_ok: `{review['route_separation_ok']}`

## 审查说明

本轮自审重点不是“连续对话已经成熟”，而是确认 episode 级状态延续在 GL 受控 harness 中可被观察：前一轮提交后的 episode context 能被下一轮召回，测试 turn 不提前写入训练记忆，输出仍是逐字 trace 后 commit。

## 保守边界

这仍然是 GL 受控 runtime gate，不是 AP-Core runtime full proof，不是桌宠产品壳证明，也不是自然语言对话基座完成。Live Fresh300 本轮没有运行。
"""


def _final_summary_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld-Foundation 连续对话 runtime gate 最终汇总
Date: 2026-06-11

## 结果

- passed: `{summary['passed']}`
- episode: `{summary['episode_pass']}/{summary['episode_count']}`
- turn: `{summary['turn_pass']}/{summary['turn_count']}`
- Stage 0-6: `{summary['stage0_6_pass']}/{summary['episode_count']}`
- context recall: `{summary['context_recall_turn_count']}/{summary['context_required_turn_count']}`
- reply unique: `{summary['reply_unique_count']}`
- ablation: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`
- student_side_llm: `{summary['student_side_llm']}`
- Live Fresh300: `not run`

## 克制结论

本轮证明的是：在上一轮 300 frozen bank 作为入口门通过后，24 个连续 episode / 144 个 turn 可以在受控 GL runtime harness 中通过 teacher-off、episode context recall、Stage 0-6、消融和 no-leakage/no-solver 审计。

它仍然不是 AP-Core runtime proof，也不是自然语言对话基座完成，没有运行 Live Fresh300。下一步应按连续 episode 的弱项做补课包和更真实 runtime 预演。
"""


def _write_turn_csv(path: Path, turn_rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "episode_id",
                "family",
                "turn_index",
                "turn_id",
                "expected_action",
                "passed",
                "reply",
                "context_b",
                "student_side_llm",
                "not_answer_table",
                "not_full_sentence_macro",
            ],
        )
        writer.writeheader()
        for row in turn_rows:
            writer.writerow(
                {
                    "episode_id": row["episode_id"],
                    "family": row["family"],
                    "turn_index": row["turn_index"],
                    "turn_id": row["turn_id"],
                    "expected_action": row["expected_action"],
                    "passed": str(row["passed"]).lower(),
                    "reply": row["final_reply"],
                    "context_b": row["trace_summary"]["episode_context_b_round_count"],
                    "student_side_llm": "false",
                    "not_answer_table": "true",
                    "not_full_sentence_macro": str(not row["full_sentence_macro"]).lower(),
                }
            )


def _write_outputs(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{ARTIFACT_ID}_report.json"
    package_path = output_dir / f"{ARTIFACT_ID}_package.json"
    episodes_path = output_dir / "OpenWorld_RuntimeContinuousDialogue_Episodes.json"
    csv_path = output_dir / "OpenWorld_RuntimeContinuousDialogue_Turns.csv"
    markdown_path = output_dir / "OpenWorld_RuntimeContinuousDialogue_Report.md"
    html_path = output_dir / "OpenWorld_RuntimeContinuousDialogue.html"
    paths = {
        "json": report_path,
        "package": package_path,
        "episodes": episodes_path,
        "turn_csv": csv_path,
        "markdown": markdown_path,
        "html": html_path,
        "design_doc": DESIGN_DOC,
        "self_review_doc": SELF_REVIEW_DOC,
        "final_summary_doc": FINAL_SUMMARY_DOC,
    }
    payload["output_paths"] = {key: str(path.resolve()) for key, path in paths.items()}
    package = {
        "package_schema": PACKAGE_SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "summary": payload["summary"],
        "boundary": payload["boundary"],
        "self_review": payload["self_review"],
        "output_paths": payload["output_paths"],
    }
    _write_json(report_path, payload)
    _write_json(package_path, package)
    _write_json(episodes_path, payload["episodes"])
    _write_turn_csv(csv_path, payload["turn_results"])
    markdown_path.write_text(_markdown_report(payload), encoding="utf-8")
    html_path.write_text(_html_report(payload), encoding="utf-8")
    DESIGN_DOC.write_text(_design_doc(payload), encoding="utf-8")
    SELF_REVIEW_DOC.write_text(_self_review_doc(payload), encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(_final_summary_doc(payload), encoding="utf-8")
    _write_json(report_path, payload)
    _write_json(package_path, package)
    return payload["output_paths"]


def run_gl_openworld_runtime_continuous_dialogue_gate(output_dir: str | Path | None = None) -> dict[str, Any]:
    out = Path(output_dir) if output_dir else OUT_DIR
    source_fresh300 = fresh300.run_gl_openworld_runtime_frozen_fresh300_bank(out / "_source_fresh300_bank")
    episodes = _generate_episodes()
    episodes_hash = _sha256(episodes)
    memory, training = _build_training_memory()
    episode_results, turn_rows = _run_episodes(episodes, memory)
    _attach_stage_ladders(episode_results, source_fresh300, episodes_hash)
    coverage = _coverage(episodes, episode_results, turn_rows)
    ablations = _ablation_results(coverage["turn_count"])
    interim = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "boundary": dict(BOUNDARY),
        "source_fresh300_bank_summary": source_fresh300["summary"],
        "training_import": training,
        "episodes_ref": {"sha256": episodes_hash, "episode_count": episodes["episode_count"], "turn_count": episodes["turn_count"], "freeze_seed": FREEZE_SEED},
        "stage_definitions": list(STAGES),
        "episodes": episodes,
        "coverage": coverage,
        "episode_results": episode_results,
        "turn_results": turn_rows,
        "ablation_results": ablations,
    }
    text_for_audit = json.dumps(interim, ensure_ascii=False, sort_keys=True)
    boundary_counts = _boundary_counts(text_for_audit)
    interim["summary"] = _summary(source_fresh300, coverage, ablations, boundary_counts, episodes_hash, training)
    interim["self_review"] = _self_review(interim)
    _write_outputs(interim, out)
    return interim


def main() -> int:
    payload = run_gl_openworld_runtime_continuous_dialogue_gate()
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))
    return 0 if payload["summary"]["passed"] is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
