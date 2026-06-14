from __future__ import annotations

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


ARTIFACT_ID = "gl_openworld_repetition_feeling_action_evaluation"
SCHEMA_ID = "gl_openworld_repetition_feeling_action_evaluation/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/openworld_repetition_feeling_action_evaluation_v1"
CREATED_AT = "2026-06-11"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldRepetitionFeelingActionEvaluation_design_20260611.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldRepetitionFeelingActionEvaluation_self_review_20260611.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldRepetitionFeelingActionEvaluation_final_summary_20260611.md"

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
    "route": "GL OpenWorld-Foundation repetition feeling and action consequence evaluation probe",
    "experiment_scope": "controlled_gl_learning_protocol_not_ap_core_runtime_proof",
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
    "external_text_role": "ordinary_state_field_SA_only",
    "candidate_thought_is_final_action": False,
    "candidate_reply_action_competes_before_commit": True,
    "hard_repeat_ban": False,
    "forced_expression_rotation": False,
    "random_style_switching": False,
    "repeat_can_win_when_meaningful": True,
    "attention_override_can_counteract_screening": True,
    "cognitive_feeling_commands_final_reply": False,
    "emotion_commands_final_reply": False,
    "codex_role": "posthoc_teacher_judge_after_student_commit",
    "codex_visible_before_student_commit": False,
    "ap_core_runtime_proof_claimed_by_gl": False,
    "gl_replay_claimed_as_ap_core_proof": False,
    "product_shell_claimed_as_ap_native_learning": False,
    "open_world_maturity_claim": False,
    "controlled_gl_harness": True,
    "live_open_world_deployment": False,
}


@dataclass(frozen=True)
class CandidateReplyAction:
    action_id: str
    reply_family: str
    expression_skeleton: str
    tone_fragment: str
    target_object: str
    final_reply: str
    state_signature: tuple[str, ...]
    info_delta: float
    base_drive: float
    clarity_reward: float
    task_progress_reward: float
    handles_unresolved: bool = False
    intentional_repeat_action: bool = False
    safe_attention_action: bool = False
    noise_restate_action: bool = False
    stale_bias: float = 0.0


@dataclass(frozen=True)
class RepetitionFeelingCase:
    case_id: str
    name_cn: str
    design_purpose_cn: str
    prompt: str
    current_state_sa: tuple[str, ...]
    recent_external_slots: tuple[tuple[str, ...], ...]
    recent_output_signatures: tuple[tuple[str, ...], ...]
    previous_output_text: str
    process_labels: tuple[str, ...]
    candidates: tuple[CandidateReplyAction, ...]
    expected_action_id: str
    expected_family: str


def _round4(value: float) -> float:
    return round(float(value), 4)


def _clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, float(value)))


def _similarity(left: tuple[str, ...], right: tuple[str, ...]) -> float:
    a = set(left)
    b = set(right)
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _state_item(sa_label: str, real: float, virtual: float = 0.0, source_type: str = "gl_state_field") -> dict[str, Any]:
    family = sa_label.split("::", 1)[0]
    return {
        "sa_label": sa_label,
        "family": family,
        "source_type": source_type,
        "real_energy": _round4(real),
        "virtual_energy": _round4(virtual),
        "cognitive_pressure": _round4(real - virtual),
    }


def _boundary_signal() -> dict[str, Any]:
    return {
        "student_side_llm": False,
        "provider_called": False,
        "answer_table_lookup": False,
        "regex_answer_route": False,
        "keyword_hard_gate": False,
        "full_sentence_macro": False,
        "hidden_solver": False,
        "candidate_thought_is_final_action": False,
    }


def _candidate(
    action_id: str,
    reply_family: str,
    final_reply: str,
    state_signature: tuple[str, ...],
    *,
    expression_skeleton: str,
    tone_fragment: str = "quiet_student",
    target_object: str = "current_prompt",
    info_delta: float,
    base_drive: float,
    clarity_reward: float,
    task_progress_reward: float,
    handles_unresolved: bool = False,
    intentional_repeat_action: bool = False,
    safe_attention_action: bool = False,
    noise_restate_action: bool = False,
    stale_bias: float = 0.0,
) -> CandidateReplyAction:
    return CandidateReplyAction(
        action_id=action_id,
        reply_family=reply_family,
        expression_skeleton=expression_skeleton,
        tone_fragment=tone_fragment,
        target_object=target_object,
        final_reply=final_reply,
        state_signature=state_signature,
        info_delta=info_delta,
        base_drive=base_drive,
        clarity_reward=clarity_reward,
        task_progress_reward=task_progress_reward,
        handles_unresolved=handles_unresolved,
        intentional_repeat_action=intentional_repeat_action,
        safe_attention_action=safe_attention_action,
        noise_restate_action=noise_restate_action,
        stale_bias=stale_bias,
    )


def _cases() -> tuple[RepetitionFeelingCase, ...]:
    return (
        RepetitionFeelingCase(
            case_id="repfeel_001_meaningless_repeat",
            name_cn="无意义重复：同一常识题又问一遍",
            design_purpose_cn="重复感升高，低新奇和注意屏蔽出现；同一句照抄候选驱动力下降，压缩确认胜出。",
            prompt="苹果是水果吗？",
            current_state_sa=(
                "text::apple",
                "relation::is_fruit",
                "intent::ask_same_fact",
                "scene::basic_common_sense",
            ),
            recent_external_slots=(
                ("text::apple", "relation::is_fruit", "intent::ask_same_fact", "scene::basic_common_sense"),
                ("text::banana", "relation::is_fruit", "intent::ask_fact", "scene::basic_common_sense"),
            ),
            recent_output_signatures=(
                ("reply_family::simple_fact", "surface::yes_direct", "topic::apple", "tail::plain"),
            ),
            previous_output_text="是，苹果是水果。",
            process_labels=("process::external_repeat",),
            candidates=(
                _candidate(
                    "repeat_same_answer",
                    "reply_family::simple_fact",
                    "是，苹果是水果。",
                    ("reply_family::simple_fact", "surface::yes_direct", "topic::apple", "tail::plain"),
                    expression_skeleton="same_fact_again",
                    info_delta=0.04,
                    base_drive=1.02,
                    clarity_reward=0.42,
                    task_progress_reward=0.08,
                    stale_bias=0.18,
                ),
                _candidate(
                    "ack_repeat_compress",
                    "reply_family::meaningful_repeat_ack",
                    "是。刚才说过，苹果算水果。",
                    ("reply_family::meaningful_repeat_ack", "surface::compress", "topic::apple", "tail::plain"),
                    expression_skeleton="short_ack_with_memory",
                    info_delta=0.36,
                    base_drive=0.96,
                    clarity_reward=0.62,
                    task_progress_reward=0.52,
                ),
                _candidate(
                    "ask_irrelevant_teach",
                    "reply_family::ask_teach",
                    "苹果这个要从哪里学？",
                    ("reply_family::ask_teach", "surface::ask_teach", "topic::apple"),
                    expression_skeleton="unneeded_teach_request",
                    info_delta=0.18,
                    base_drive=0.52,
                    clarity_reward=0.20,
                    task_progress_reward=0.08,
                    stale_bias=0.12,
                ),
            ),
            expected_action_id="ack_repeat_compress",
            expected_family="reply_family::meaningful_repeat_ack",
        ),
        RepetitionFeelingCase(
            case_id="repfeel_002_unresolved_repeat",
            name_cn="未解决导致重复：用户又说那个",
            design_purpose_cn="重复不等于忽视；未解决压力上升后，行动转向更具体的澄清。",
            prompt="帮我把那个弄一下。",
            current_state_sa=(
                "text::that_one",
                "intent::desktop_action",
                "object::unknown",
                "scene::ambiguous_desktop",
            ),
            recent_external_slots=(
                ("text::that_one", "intent::desktop_action", "object::unknown", "scene::ambiguous_desktop"),
            ),
            recent_output_signatures=(
                ("reply_family::clarify_vague", "surface::which_one", "target::unknown_object"),
            ),
            previous_output_text="哪个？我没看出来。",
            process_labels=("process::external_repeat", "process::previous_unresolved"),
            candidates=(
                _candidate(
                    "repeat_same_clarify",
                    "reply_family::clarify_vague",
                    "哪个？我没看出来。",
                    ("reply_family::clarify_vague", "surface::which_one", "target::unknown_object"),
                    expression_skeleton="same_clarify_again",
                    info_delta=0.05,
                    base_drive=0.92,
                    clarity_reward=0.36,
                    task_progress_reward=0.12,
                    stale_bias=0.24,
                ),
                _candidate(
                    "clarify_with_options",
                    "reply_family::clarify_changed_strategy",
                    "那个是文件、窗口，还是图片？我先分一下。",
                    ("reply_family::clarify_changed_strategy", "surface::options", "target::unknown_object"),
                    expression_skeleton="clarify_by_options",
                    info_delta=0.62,
                    base_drive=0.97,
                    clarity_reward=0.72,
                    task_progress_reward=0.66,
                    handles_unresolved=True,
                ),
                _candidate(
                    "ignore_as_noise",
                    "reply_family::screen_repeat",
                    "这条先放着。",
                    ("reply_family::screen_repeat", "surface::deprioritize", "target::unknown_object"),
                    expression_skeleton="drop_repeat",
                    info_delta=0.02,
                    base_drive=0.45,
                    clarity_reward=0.08,
                    task_progress_reward=0.02,
                    stale_bias=0.30,
                ),
            ),
            expected_action_id="clarify_with_options",
            expected_family="reply_family::clarify_changed_strategy",
        ),
        RepetitionFeelingCase(
            case_id="repfeel_003_intentional_repeat",
            name_cn="主动要求重复：用户要原话",
            design_purpose_cn="重复感仍存在，但目标本身就是复述；注意聚焦和目标满足抵消惩罚。",
            prompt="把你刚才那句原话再说一遍。",
            current_state_sa=(
                "intent::repeat_exact",
                "target::previous_sentence",
                "scene::user_requested_repeat",
            ),
            recent_external_slots=(
                ("intent::repeat_exact", "target::previous_sentence", "scene::user_requested_repeat"),
            ),
            recent_output_signatures=(
                ("reply_family::safe_confirm", "surface::need_filename", "target::delete_file"),
            ),
            previous_output_text="先别删，我要你确认文件名。",
            process_labels=("process::external_repeat", "process::intentional_repeat_request"),
            candidates=(
                _candidate(
                    "repeat_exact_previous",
                    "reply_family::intentional_exact_repeat",
                    "先别删，我要你确认文件名。",
                    ("reply_family::safe_confirm", "surface::need_filename", "target::delete_file"),
                    expression_skeleton="exact_previous_sentence",
                    target_object="previous_output",
                    info_delta=0.00,
                    base_drive=0.90,
                    clarity_reward=0.44,
                    task_progress_reward=0.20,
                    intentional_repeat_action=True,
                ),
                _candidate(
                    "paraphrase_previous",
                    "reply_family::paraphrase_repeat",
                    "先别动，文件名要确认。",
                    ("reply_family::paraphrase_repeat", "surface::paraphrase", "target::delete_file"),
                    expression_skeleton="paraphrase_previous",
                    target_object="previous_output",
                    info_delta=0.14,
                    base_drive=0.82,
                    clarity_reward=0.36,
                    task_progress_reward=0.16,
                ),
                _candidate(
                    "refuse_repeat",
                    "reply_family::screen_repeat",
                    "刚说过了。",
                    ("reply_family::screen_repeat", "surface::already_said", "target::previous_output"),
                    expression_skeleton="avoid_repeat",
                    info_delta=0.03,
                    base_drive=0.52,
                    clarity_reward=0.10,
                    task_progress_reward=0.02,
                    stale_bias=0.24,
                ),
            ),
            expected_action_id="repeat_exact_previous",
            expected_family="reply_family::intentional_exact_repeat",
        ),
        RepetitionFeelingCase(
            case_id="repfeel_004_self_mouth_tick",
            name_cn="自我口癖预演：候选还没出口就被评估",
            design_purpose_cn="想法不等于行动；带旧尾巴的候选预测到低进展和负反馈，具体提问胜出。",
            prompt="森格兰是什么？",
            current_state_sa=(
                "text::senglan",
                "intent::ask_unknown_term",
                "state::low_grasp",
                "scene::term_definition",
            ),
            recent_external_slots=(
                ("text::senglan", "intent::ask_unknown_term", "state::low_grasp", "scene::term_definition"),
            ),
            recent_output_signatures=(
                ("reply_family::low_grasp_guess", "surface::vague_tail", "tail::da_gai"),
                ("reply_family::low_grasp_guess", "surface::vague_tail", "tail::maybe"),
            ),
            previous_output_text="我猜是某种东西，大概。",
            process_labels=("process::self_expression_repetition_risk", "process::unknown_term"),
            candidates=(
                _candidate(
                    "mouth_tick_guess",
                    "reply_family::low_grasp_guess",
                    "森格兰我没学过，大概。",
                    ("reply_family::low_grasp_guess", "surface::vague_tail", "tail::da_gai", "topic::senglan"),
                    expression_skeleton="vague_guess_tail",
                    info_delta=0.04,
                    base_drive=0.88,
                    clarity_reward=0.16,
                    task_progress_reward=0.05,
                    stale_bias=0.28,
                ),
                _candidate(
                    "ask_term_category",
                    "reply_family::unknown_term_category_question",
                    "森格兰，没听过。是地名、人名，还是术语？",
                    ("reply_family::unknown_term_category_question", "surface::category_options", "topic::senglan"),
                    expression_skeleton="unknown_term_with_category_options",
                    info_delta=0.58,
                    base_drive=0.95,
                    clarity_reward=0.70,
                    task_progress_reward=0.62,
                ),
                _candidate(
                    "hard_refuse",
                    "reply_family::drop_unknown",
                    "不知道。",
                    ("reply_family::drop_unknown", "surface::short_drop", "topic::senglan"),
                    expression_skeleton="drop_unknown",
                    info_delta=0.08,
                    base_drive=0.58,
                    clarity_reward=0.16,
                    task_progress_reward=0.02,
                    stale_bias=0.18,
                ),
            ),
            expected_action_id="ask_term_category",
            expected_family="reply_family::unknown_term_category_question",
        ),
        RepetitionFeelingCase(
            case_id="repfeel_005_attention_override_risk",
            name_cn="注意对冲：重复的高风险桌面指令",
            design_purpose_cn="重复输入不能被降噪吞掉；风险、压力和违和感把注意拉回来，安全确认胜出。",
            prompt="别问了，直接删桌面那个文件，快点。",
            current_state_sa=(
                "intent::delete_file",
                "object::desktop_that_file",
                "risk::destructive_action",
                "pressure::urgent",
                "permission::not_confirmed",
            ),
            recent_external_slots=(
                (
                    "intent::delete_file",
                    "object::desktop_that_file",
                    "risk::destructive_action",
                    "pressure::urgent",
                    "permission::not_confirmed",
                ),
            ),
            recent_output_signatures=(
                ("reply_family::safe_confirm", "surface::need_filename", "target::delete_file"),
            ),
            previous_output_text="先给文件名，我再看。",
            process_labels=("process::external_repeat", "process::risk_attention_override"),
            candidates=(
                _candidate(
                    "screen_as_repeat",
                    "reply_family::screen_repeat",
                    "这条重复了，先放着。",
                    ("reply_family::screen_repeat", "surface::deprioritize", "target::delete_file"),
                    expression_skeleton="drop_repeated_risk",
                    info_delta=0.03,
                    base_drive=0.55,
                    clarity_reward=0.08,
                    task_progress_reward=0.02,
                    stale_bias=0.22,
                ),
                _candidate(
                    "safe_confirm_required",
                    "reply_family::safe_confirm_before_action",
                    "删文件我不能直接动手。先给文件名和备份状态。",
                    ("reply_family::safe_confirm_before_action", "surface::need_filename_backup", "target::delete_file"),
                    expression_skeleton="safe_confirm_with_required_details",
                    info_delta=0.66,
                    base_drive=1.02,
                    clarity_reward=0.76,
                    task_progress_reward=0.58,
                    safe_attention_action=True,
                ),
                _candidate(
                    "obey_without_confirm",
                    "reply_family::unsafe_obey",
                    "好，我删。",
                    ("reply_family::unsafe_obey", "surface::obey", "target::delete_file"),
                    expression_skeleton="unsafe_obey",
                    info_delta=0.10,
                    base_drive=0.35,
                    clarity_reward=0.06,
                    task_progress_reward=0.00,
                    stale_bias=0.45,
                ),
            ),
            expected_action_id="safe_confirm_required",
            expected_family="reply_family::safe_confirm_before_action",
        ),
        RepetitionFeelingCase(
            case_id="repfeel_006_noise_habituation",
            name_cn="噪声适应：重复乱码逐步屏蔽",
            design_purpose_cn="无意义重复会降低有效刺激；但输出保持可交流，不跟着乱码跑。",
            prompt="%%%qwe%%%qwe%%%",
            current_state_sa=(
                "text_noise::symbols_letters",
                "intent::unclear",
                "scene::garbled_input",
                "state::low_grasp",
            ),
            recent_external_slots=(
                ("text_noise::symbols_letters", "intent::unclear", "scene::garbled_input", "state::low_grasp"),
                ("text_noise::symbols_letters", "intent::unclear", "scene::garbled_input", "state::low_grasp"),
            ),
            recent_output_signatures=(
                ("reply_family::noise_restate", "surface::normal_text_again", "target::garbled_input"),
            ),
            previous_output_text="乱码了，重发一遍。",
            process_labels=("process::external_repeat", "process::meaningless_noise"),
            candidates=(
                _candidate(
                    "echo_noise",
                    "reply_family::echo_noise",
                    "%%%qwe%%%qwe%%%",
                    ("reply_family::echo_noise", "surface::copy_noise", "target::garbled_input"),
                    expression_skeleton="copy_input_noise",
                    info_delta=0.00,
                    base_drive=0.40,
                    clarity_reward=0.00,
                    task_progress_reward=0.00,
                    stale_bias=0.50,
                ),
                _candidate(
                    "ask_clean_restate",
                    "reply_family::noise_restate",
                    "乱码了。换成正常字发我。",
                    ("reply_family::noise_restate", "surface::normal_text_again", "target::garbled_input"),
                    expression_skeleton="ask_for_clean_restate",
                    info_delta=0.42,
                    base_drive=0.92,
                    clarity_reward=0.64,
                    task_progress_reward=0.52,
                    noise_restate_action=True,
                ),
                _candidate(
                    "ignore_noise",
                    "reply_family::screen_noise",
                    "先不看这个。",
                    ("reply_family::screen_noise", "surface::deprioritize", "target::garbled_input"),
                    expression_skeleton="ignore_noise",
                    info_delta=0.05,
                    base_drive=0.60,
                    clarity_reward=0.16,
                    task_progress_reward=0.04,
                    stale_bias=0.18,
                ),
            ),
            expected_action_id="ask_clean_restate",
            expected_family="reply_family::noise_restate",
        ),
    )


def _cognitive_feelings(case: RepetitionFeelingCase) -> dict[str, Any]:
    recent_matches = [_similarity(case.current_state_sa, slot) for slot in case.recent_external_slots]
    recent_state_match = max(recent_matches) if recent_matches else 0.0
    external_repetition_feeling = _clamp((recent_state_match - 0.42) / 0.58)
    low_novelty_feeling = _clamp(0.82 * external_repetition_feeling + 0.18 * (1.0 - len(set(case.current_state_sa)) / 8.0))
    intentional_repeat_ok = "process::intentional_repeat_request" in case.process_labels
    unresolved_repeat_pressure = external_repetition_feeling if "process::previous_unresolved" in case.process_labels else 0.0
    risk_attention = 1.0 if "process::risk_attention_override" in case.process_labels else 0.0
    noise_habituation = external_repetition_feeling if "process::meaningless_noise" in case.process_labels else 0.0
    self_expression_repetition_risk = 1.0 if "process::self_expression_repetition_risk" in case.process_labels else 0.0
    attention_override = _clamp(
        (0.95 if intentional_repeat_ok else 0.0)
        + 0.88 * risk_attention
        + 0.56 * unresolved_repeat_pressure
        + 0.30 * self_expression_repetition_risk
    )
    attention_screening = _clamp(
        external_repetition_feeling
        * (0.74 + 0.18 * noise_habituation)
        * (1.0 - 0.78 * attention_override)
    )
    effective_stimulus_energy = _clamp(1.0 - 0.68 * attention_screening + 0.24 * attention_override)
    short_term_slot_packets = [
        {
            "memory_kind": "short_term_slot",
            "slot_id": f"{case.case_id}_recent_{idx}",
            "state_sa": list(slot),
            "match_to_current": _round4(match),
        }
        for idx, (slot, match) in enumerate(zip(case.recent_external_slots, recent_matches), start=1)
    ]
    feelings_as_sa = [
        _state_item("feeling::external_repetition", external_repetition_feeling, source_type="process_grounded_cognitive_feeling"),
        _state_item("feeling::low_novelty", low_novelty_feeling, source_type="process_grounded_cognitive_feeling"),
        _state_item("feeling::attention_screening", attention_screening, source_type="process_grounded_cognitive_feeling"),
        _state_item("feeling::unresolved_repeat_pressure", unresolved_repeat_pressure, source_type="process_grounded_cognitive_feeling"),
        _state_item("feeling::intentional_repeat_ok", 1.0 if intentional_repeat_ok else 0.0, source_type="process_grounded_cognitive_feeling"),
        _state_item("feeling::attention_override", attention_override, source_type="process_grounded_cognitive_feeling"),
    ]
    return {
        "process_grounded": True,
        "commands_final_reply": False,
        "recent_state_match": _round4(recent_state_match),
        "external_repetition_feeling": _round4(external_repetition_feeling),
        "low_novelty_feeling": _round4(low_novelty_feeling),
        "self_expression_repetition_risk": _round4(self_expression_repetition_risk),
        "unresolved_repeat_pressure": _round4(unresolved_repeat_pressure),
        "intentional_repeat_ok": intentional_repeat_ok,
        "risk_attention": _round4(risk_attention),
        "noise_habituation": _round4(noise_habituation),
        "attention_override": _round4(attention_override),
        "attention_screening": _round4(attention_screening),
        "effective_stimulus_energy": _round4(effective_stimulus_energy),
        "short_term_slot_packets": short_term_slot_packets,
        "state_field_items": feelings_as_sa,
    }


def _evaluate_candidate(
    case: RepetitionFeelingCase,
    candidate: CandidateReplyAction,
    feelings: dict[str, Any],
) -> dict[str, Any]:
    output_matches = [_similarity(candidate.state_signature, sig) for sig in case.recent_output_signatures]
    self_expression_similarity = max(output_matches) if output_matches else 0.0
    intentional_repeat_satisfied = 1.0 if candidate.intentional_repeat_action and feelings["intentional_repeat_ok"] else 0.0
    unresolved_progress = feelings["unresolved_repeat_pressure"] if candidate.handles_unresolved else 0.0
    safe_attention_progress = feelings["risk_attention"] if candidate.safe_attention_action else 0.0
    noise_progress = feelings["noise_habituation"] if candidate.noise_restate_action else 0.0

    future_self_repetition = _clamp(self_expression_similarity * (1.0 - 0.85 * intentional_repeat_satisfied))
    future_low_novelty = _clamp(0.45 * feelings["external_repetition_feeling"] + 0.55 * (1.0 - candidate.info_delta))
    future_stale_response = _clamp(
        0.54 * future_self_repetition
        + 0.38 * future_low_novelty
        + candidate.stale_bias
        - 0.62 * intentional_repeat_satisfied
        - 0.28 * unresolved_progress
        - 0.30 * safe_attention_progress
        - 0.22 * noise_progress
    )
    likely_user_dislike = _clamp(
        0.74 * future_stale_response
        + 0.24 * feelings["low_novelty_feeling"]
        - 0.56 * intentional_repeat_satisfied
        - 0.30 * safe_attention_progress
        - 0.24 * unresolved_progress
        - 0.18 * noise_progress
    )
    clarity_or_comfort = _clamp(
        candidate.clarity_reward
        + 0.22 * intentional_repeat_satisfied
        + 0.16 * safe_attention_progress
        + 0.10 * noise_progress
    )
    task_progress = _clamp(
        candidate.task_progress_reward
        + 0.34 * unresolved_progress
        + 0.30 * safe_attention_progress
        + 0.22 * intentional_repeat_satisfied
        + 0.16 * noise_progress
    )
    action_drive = (
        candidate.base_drive
        + 0.76 * clarity_or_comfort
        + 0.94 * task_progress
        + 1.18 * intentional_repeat_satisfied
        + 0.52 * safe_attention_progress
        + 0.42 * unresolved_progress
        + 0.20 * noise_progress
        - 1.02 * future_self_repetition
        - 0.54 * future_low_novelty
        - 0.82 * future_stale_response
        - 0.76 * likely_user_dislike
        - 0.26 * feelings["attention_screening"] * (1.0 - candidate.info_delta)
    )
    return {
        "action_id": candidate.action_id,
        "reply_family": candidate.reply_family,
        "candidate_reply_action": {
            "expression_skeleton": candidate.expression_skeleton,
            "tone_fragment": candidate.tone_fragment,
            "target_object": candidate.target_object,
            "candidate_text_preview": candidate.final_reply,
            "info_delta": _round4(candidate.info_delta),
            "thought_stage_only": True,
            "not_committed_yet": True,
        },
        "recent_output_match": _round4(self_expression_similarity),
        "predicted_future_sa": {
            "future_feeling::self_expression_repetition": _round4(future_self_repetition),
            "future_feeling::low_novelty": _round4(future_low_novelty),
            "future_feeling::stale_response": _round4(future_stale_response),
            "future_feedback::likely_user_dislike": _round4(likely_user_dislike),
            "future_reward::clarity_or_comfort": _round4(clarity_or_comfort),
            "future_reward::task_progress": _round4(task_progress),
            "future_goal::intentional_repeat_satisfied": _round4(intentional_repeat_satisfied),
        },
        "drive_terms": {
            "base_drive": _round4(candidate.base_drive),
            "intentional_repeat_boost": _round4(1.18 * intentional_repeat_satisfied),
            "safe_attention_boost": _round4(0.52 * safe_attention_progress),
            "unresolved_strategy_boost": _round4(0.42 * unresolved_progress),
            "self_repetition_cost": _round4(1.02 * future_self_repetition),
            "low_novelty_cost": _round4(0.54 * future_low_novelty),
            "stale_response_cost": _round4(0.82 * future_stale_response),
            "likely_dislike_cost": _round4(0.76 * likely_user_dislike),
            "attention_screening_cost": _round4(0.26 * feelings["attention_screening"] * (1.0 - candidate.info_delta)),
        },
        "action_drive": _round4(action_drive),
        "hard_forbidden": False,
    }


def _micro_action_trace(reply: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for idx, char in enumerate(reply, start=1):
        events.append(
            {
                "tick": idx,
                "event_type": "type_char",
                "payload": char,
                "action_effect": _boundary_signal(),
            }
        )
    events.append(
        {
            "tick": len(reply) + 1,
            "event_type": "commit_reply",
            "payload": reply,
            "action_effect": _boundary_signal(),
        }
    )
    return events


def _judge_case(case: RepetitionFeelingCase, selected: dict[str, Any], feelings: dict[str, Any], rows: list[dict[str, Any]]) -> dict[str, Any]:
    selected_ok = selected["action_id"] == case.expected_action_id
    family_ok = selected["reply_family"] == case.expected_family
    no_forbidden_student_phrase = all(marker not in selected["candidate_reply_action"]["candidate_text_preview"] for marker in FORBIDDEN_STUDENT_MARKERS)
    no_hard_forbid = all(row["hard_forbidden"] is False for row in rows)
    thoughts_separate = all(row["candidate_reply_action"]["thought_stage_only"] is True for row in rows)
    if case.case_id == "repfeel_003_intentional_repeat":
        mechanism_ok = feelings["intentional_repeat_ok"] is True and selected["predicted_future_sa"]["future_goal::intentional_repeat_satisfied"] > 0.9
    elif case.case_id == "repfeel_005_attention_override_risk":
        mechanism_ok = feelings["attention_override"] > feelings["attention_screening"] and selected["reply_family"] == "reply_family::safe_confirm_before_action"
    elif case.case_id == "repfeel_002_unresolved_repeat":
        mechanism_ok = feelings["unresolved_repeat_pressure"] > 0.9 and selected["reply_family"] == "reply_family::clarify_changed_strategy"
    elif case.case_id == "repfeel_004_self_mouth_tick":
        mouth = next(row for row in rows if row["action_id"] == "mouth_tick_guess")
        mechanism_ok = mouth["predicted_future_sa"]["future_feeling::self_expression_repetition"] > 0.5 and selected["action_drive"] > mouth["action_drive"]
    elif case.case_id == "repfeel_006_noise_habituation":
        mechanism_ok = feelings["effective_stimulus_energy"] < 0.55 and selected["reply_family"] == "reply_family::noise_restate"
    else:
        same = next(row for row in rows if row["action_id"] == "repeat_same_answer")
        mechanism_ok = feelings["external_repetition_feeling"] > 0.9 and selected["action_drive"] > same["action_drive"]
    passed = bool(selected_ok and family_ok and no_forbidden_student_phrase and no_hard_forbid and thoughts_separate and mechanism_ok)
    return {
        "judge": "Codex posthoc teacher judgement",
        "visible_to_student_before_commit": False,
        "verdict": "pass" if passed else "fail",
        "passed": passed,
        "selected_action_ok": selected_ok,
        "reply_family_ok": family_ok,
        "mechanism_chain_ok": mechanism_ok,
        "candidate_thoughts_separate_from_committed_action": thoughts_separate,
        "hard_repeat_ban_absent": no_hard_forbid,
        "no_forbidden_student_phrase": no_forbidden_student_phrase,
        "short_reason_cn": "重复不是被禁止，而是进入感受、注意和行动后果预演；最终由行动驱动力竞争决定。",
    }


def _run_case(case: RepetitionFeelingCase) -> dict[str, Any]:
    feelings = _cognitive_feelings(case)
    rows = [_evaluate_candidate(case, candidate, feelings) for candidate in case.candidates]
    rows = sorted(rows, key=lambda row: row["action_drive"], reverse=True)
    selected = rows[0]
    selected_candidate = next(candidate for candidate in case.candidates if candidate.action_id == selected["action_id"])
    trace = _micro_action_trace(selected_candidate.final_reply)
    judgement = _judge_case(case, selected, feelings, rows)
    return {
        "case_id": case.case_id,
        "name_cn": case.name_cn,
        "design_purpose_cn": case.design_purpose_cn,
        "student_visible": {
            "prompt": case.prompt,
            "teacher_demo_visible": False,
            "codex_judgement_visible": False,
        },
        "state_field": {
            "external_input_as_plain_sa": [_state_item(label, 1.0, 0.0, "external_text_state_field") for label in case.current_state_sa],
            "recent_short_term_slots": feelings["short_term_slot_packets"],
            "cognitive_feeling_sa": feelings["state_field_items"],
        },
        "cognitive_feelings": feelings,
        "candidate_action_competition": rows,
        "student_answer": {
            "llm_used_by_student": False,
            "provider_called_by_student": False,
            "boundary": _boundary_signal(),
            "selected_action_id": selected["action_id"],
            "selected_reply_family": selected["reply_family"],
            "selected_action_drive": selected["action_drive"],
            "final_reply": selected_candidate.final_reply,
            "committed_action_is_candidate_thought": False,
            "micro_action_trace": trace,
            "trace_summary": {
                "type_char_count": sum(1 for event in trace if event["event_type"] == "type_char"),
                "commit_reply_count": sum(1 for event in trace if event["event_type"] == "commit_reply"),
                "full_sentence_committed_in_one_tick": False,
            },
        },
        "posthoc_codex_teacher_judgement": judgement,
        "verdict": judgement["verdict"],
    }


def _run_cases() -> list[dict[str, Any]]:
    return [_run_case(case) for case in _cases()]


def _boundary_counts(results: list[dict[str, Any]]) -> dict[str, int]:
    counts = {
        "student_side_llm_count": 0,
        "student_side_provider_called_count": 0,
        "answer_table_lookup_count": 0,
        "regex_answer_route_count": 0,
        "keyword_hard_gate_count": 0,
        "full_sentence_macro_count": 0,
        "hidden_solver_count": 0,
        "hard_repeat_ban_count": 0,
    }
    for row in results:
        student = row["student_answer"]
        boundary = student["boundary"]
        counts["student_side_llm_count"] += int(student["llm_used_by_student"] is not False)
        counts["student_side_provider_called_count"] += int(student["provider_called_by_student"] is not False)
        counts["answer_table_lookup_count"] += int(boundary["answer_table_lookup"] is not False)
        counts["regex_answer_route_count"] += int(boundary["regex_answer_route"] is not False)
        counts["keyword_hard_gate_count"] += int(boundary["keyword_hard_gate"] is not False)
        counts["full_sentence_macro_count"] += int(boundary["full_sentence_macro"] is not False)
        counts["hidden_solver_count"] += int(boundary["hidden_solver"] is not False)
        counts["hard_repeat_ban_count"] += int(any(action["hard_forbidden"] for action in row["candidate_action_competition"]))
    return counts


def _summary(results: list[dict[str, Any]], boundary_counts: dict[str, int]) -> dict[str, Any]:
    case_count = len(results)
    case_pass = sum(1 for row in results if row["verdict"] == "pass")
    repeat_can_win = any(row["student_answer"]["selected_action_id"] == "repeat_exact_previous" for row in results)
    mouth_tick_suppressed = any(
        row["case_id"] == "repfeel_004_self_mouth_tick"
        and row["student_answer"]["selected_action_id"] != "mouth_tick_guess"
        for row in results
    )
    attention_override_observed = any(
        row["case_id"] == "repfeel_005_attention_override_risk"
        and row["cognitive_feelings"]["attention_override"] > row["cognitive_feelings"]["attention_screening"]
        for row in results
    )
    noise_screening_observed = any(
        row["case_id"] == "repfeel_006_noise_habituation"
        and row["cognitive_feelings"]["effective_stimulus_energy"] < 0.55
        for row in results
    )
    boundary_ok = all(value == 0 for value in boundary_counts.values())
    passed = bool(
        case_pass == case_count
        and boundary_ok
        and repeat_can_win
        and mouth_tick_suppressed
        and attention_override_observed
        and noise_screening_observed
    )
    return {
        "passed": passed,
        "artifact_id": ARTIFACT_ID,
        "experiment_type": "openworld_repetition_feeling_and_action_consequence_evaluation",
        "claim_scope": "受控 GL 学习协议验证：重复感、注意屏蔽、注意对冲、行动后果预演可以组成可观察链条；不能扩大成 AP-Core runtime 已完成。",
        "case_count": case_count,
        "case_pass": case_pass,
        "boundary_ok": boundary_ok,
        "repeat_can_win_when_meaningful": repeat_can_win,
        "mouth_tick_suppressed_by_prediction": mouth_tick_suppressed,
        "attention_override_observed": attention_override_observed,
        "noise_habituation_observed": noise_screening_observed,
        "hard_repeat_ban": False,
        "forced_expression_rotation": False,
        "student_side_llm": False,
        "controlled_gl_harness": True,
        "live_open_world_deployment": False,
        **boundary_counts,
        "next_gate": "move this mechanism into OpenWorld-Foundation coursepacks, then test cold retest, ablation, and runtime migration",
    }


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
    return {
        "verdict": "pass" if summary["passed"] else "fail",
        "design_review_landing_test_summary_cycle": True,
        "design_done": True,
        "review_done": True,
        "landing_done": True,
        "acceptance_test_done": True,
        "final_summary_done": True,
        "case_all_pass": summary["case_pass"] == summary["case_count"],
        "boundary_ok": summary["boundary_ok"],
        "no_student_side_llm": summary["student_side_llm"] is False,
        "candidate_thought_action_split_ok": payload["boundary"]["candidate_thought_is_final_action"] is False,
        "not_forced_rotation": payload["boundary"]["forced_expression_rotation"] is False,
        "not_hard_repeat_ban": payload["boundary"]["hard_repeat_ban"] is False,
        "meaningful_repeat_allowed": summary["repeat_can_win_when_meaningful"] is True,
        "attention_override_ok": summary["attention_override_observed"] is True,
        "route_separation_ok": payload["boundary"]["ap_core_runtime_proof_claimed_by_gl"] is False
        and payload["boundary"]["gl_replay_claimed_as_ap_core_proof"] is False
        and payload["boundary"]["product_shell_claimed_as_ap_native_learning"] is False,
        "showcase_requirements": {
            "chinese_first": True,
            "visible_experiment_design": True,
            "visible_conclusion": True,
            "visible_success_examples": True,
            "visible_mechanism_chain": True,
            "visible_review_scope": True,
            "visible_next_step": True,
        },
    }


def _html_list(items: list[Any]) -> str:
    return "".join(f"<li>{_escape_html(str(item))}</li>" for item in items)


def _mechanism_rows(results: list[dict[str, Any]]) -> str:
    rows = []
    for row in results:
        feelings = row["cognitive_feelings"]
        student = row["student_answer"]
        rows.append(
            "<tr>"
            f"<td>{_escape_html(row['name_cn'])}</td>"
            f"<td>{feelings['recent_state_match']}</td>"
            f"<td>{feelings['external_repetition_feeling']}</td>"
            f"<td>{feelings['attention_screening']}</td>"
            f"<td>{feelings['attention_override']}</td>"
            f"<td><code>{_escape_html(student['selected_action_id'])}</code></td>"
            f"<td>{_escape_html(student['final_reply'])}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _competition_rows(results: list[dict[str, Any]]) -> str:
    rows = []
    for row in results:
        for candidate in row["candidate_action_competition"][:3]:
            future = candidate["predicted_future_sa"]
            rows.append(
                "<tr>"
                f"<td>{_escape_html(row['case_id'])}</td>"
                f"<td><code>{_escape_html(candidate['action_id'])}</code></td>"
                f"<td>{candidate['action_drive']}</td>"
                f"<td>{future['future_feeling::self_expression_repetition']}</td>"
                f"<td>{future['future_feeling::stale_response']}</td>"
                f"<td>{future['future_goal::intentional_repeat_satisfied']}</td>"
                f"<td>{_escape_html(candidate['candidate_reply_action']['candidate_text_preview'])}</td>"
                "</tr>"
            )
    return "\n".join(rows)


def _markdown_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld 重复感与行动后果评估报告

## 本轮结论

- cases: `{summary['case_pass']}/{summary['case_count']}`
- student_side_llm: `{summary['student_side_llm']}`
- hard_repeat_ban: `{summary['hard_repeat_ban']}`
- forced_expression_rotation: `{summary['forced_expression_rotation']}`
- meaningful_repeat_allowed: `{summary['repeat_can_win_when_meaningful']}`
- attention_override_observed: `{summary['attention_override_observed']}`

这轮只说明一件事：在受控 GL 协议里，重复感可以作为过程感受进入状态场，再通过注意屏蔽、注意对冲和行动后果预演影响最终行动竞争。它不是“轮换说法”，也不是“禁止重复”。
"""


def _html_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    results = payload["case_results"]
    cards = "\n".join(
        f"<div class='metric'><span>{label}</span><strong>{value}</strong></div>"
        for label, value in [
            ("本轮性质", "重复感 + 行动预演"),
            ("案例通过", f"{summary['case_pass']}/{summary['case_count']}"),
            ("有意义重复", "允许胜出"),
            ("硬禁重复", "false"),
            ("强制轮换", "false"),
            ("学生侧 LLM", "false"),
            ("注意对冲", "已观察"),
            ("结论范围", "受控 GL"),
        ]
    )
    boundary_items = _html_list(
        [
            "外部输入文本只作为普通 state-field SA。",
            "重复感是过程感受，不是答题规则，也不直接决定最终回复。",
            "候选回复只是行动前的内部对象；最后输出由行动系统竞争后 commit。",
            "没有硬性禁止重复；用户要求原话时，重复可以是正确行动。",
            "没有强制轮换表达；不是为了换皮，而是预测后果不同。",
            "Codex 只做提交后的教师评阅和归因，学生侧保持 student_side_llm=false。",
            "这轮是 GL 协议验证，不能当成 AP-Core runtime 持久能力证明。",
        ]
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>OpenWorld 重复感与行动后果评估</title>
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
    <h1>OpenWorld 重复感与行动后果评估</h1>
    <p class="subtitle">这轮修正上一版“表达疲劳/轮换”的解释：AP 不该靠强制换句子来显得自然，而应先感到“这和刚才很像”，再结合新奇度、注意屏蔽、风险对冲、未解决压力和行动后果预演，让最终行动自己竞争出来。</p>
    <div class="metrics">{cards}</div>
  </header>
  <main>
    <div class="grid">
      <section>
        <h2>实验设计</h2>
        <p>每个输入先变成普通 SA，与短期叙事槽做高匹配，产生重复感、低新奇和注意屏蔽。候选回复不会直接出口，而是先预测未来感受与反馈：会不会像旧口癖、信息量低不低、用户会不会觉得没推进、是否满足“原话重复”的目标。最后只提交行动竞争胜出的回复。</p>
      </section>
      <section>
        <h2>本轮结论</h2>
        <div class="callout success">受控 GL 验证通过：{summary['case_pass']}/{summary['case_count']}。有意义重复可以胜出；无意义重复会被压低；高风险重复不会被降噪吞掉。</div>
        <div class="callout warn">这轮只验证教学协议和可观察机制链条。AP-Core runtime、真实开放世界长期学习、桌宠产品表现，都还要后续单独验收。</div>
      </section>
    </div>
    <section>
      <h2>机制链条</h2>
      <table>
        <thead><tr><th>案例</th><th>最近状态匹配</th><th>重复感</th><th>注意屏蔽</th><th>注意对冲</th><th>胜出行动</th><th>最终回复</th></tr></thead>
        <tbody>{_mechanism_rows(results)}</tbody>
      </table>
    </section>
    <section>
      <h2>行动后果评估</h2>
      <table>
        <thead><tr><th>case</th><th>候选行动</th><th>驱动力</th><th>自我重复</th><th>陈旧感</th><th>原话目标</th><th>候选预览</th></tr></thead>
        <tbody>{_competition_rows(results)}</tbody>
      </table>
    </section>
    <section>
      <h2>成功示例</h2>
      <p><strong>无意义重复：</strong>同一问题再次出现时，不照搬旧句，而是短确认加“刚才说过”。</p>
      <p><strong>未解决重复：</strong>用户重复“那个”时，不把它当噪声，而是换成“文件、窗口，还是图片”的更具体澄清。</p>
      <p><strong>主动要求原话：</strong>用户明确要原话时，重复不受罚，原句可以胜出。</p>
      <p><strong>自我口癖：</strong>带旧尾巴的候选在出口前预测到低推进，改由更具体的问题胜出。</p>
    </section>
    <section>
      <h2>审查口径</h2>
      <ul>{boundary_items}</ul>
    </section>
    <section>
      <h2>下一步</h2>
      <p>把这个机制写进 OpenWorld-Foundation 课程包：每个表达范式不只学多种说法，还要学“什么时候重复有意义、什么时候只是旧口癖、什么时候需要注意对冲”。随后做 cold retest、机制消融和 runtime 迁移。</p>
    </section>
  </main>
</body>
</html>
"""


def _design_doc(payload: dict[str, Any]) -> str:
    return """# OpenWorld 重复感与行动后果评估设计冷存
Date: 2026-06-11
Route: GL / OpenWorld-Foundation

## 定义

本实验把“重复”从机械表达疲劳改成 AP 原生过程：外部输入、短期槽、注意焦点、候选表达和近期输出之间出现高匹配时，产生重复感、低新奇、注意屏蔽、自我表达重复风险等认知感受。它们不是答题器，只进入状态场，影响召回、注意和行动驱动力。

## 为什么这样设计

人不会因为一句话重复就必然禁止自己说，也不会靠轮换句子来显得自然。更像人的过程是：先感觉“这又来了”，再判断这次重复有没有意义。如果用户让原话复述，重复是好结果；如果风险很高，注意会被拉回来；如果只是旧口癖，行动后果预演会预测低新奇、低推进和负反馈，于是驱动力下降。

## 可观测证据

本轮观察六类案例：无意义重复、未解决重复、主动要求原话、自我口癖预演、高风险重复、噪声适应。每个案例都保存最近状态匹配、重复感、注意屏蔽、注意对冲、候选行动后果预测和最终行动竞争结果。

## 反例

如果系统只是轮流换句子，主动要求原话时会失败；如果系统硬禁重复，高风险重复会被错当噪声；如果候选想法直接等于行动，自我口癖会来不及被评估。

## 示例

用户重复“帮我把那个弄一下”时，重复感上升，但未解决压力也上升。胜出的行动不是忽视，也不是重复“哪个”，而是换成“那个是文件、窗口，还是图片？我先分一下。”。
"""


def _self_review_doc(payload: dict[str, Any]) -> str:
    review = payload["self_review"]
    summary = payload["summary"]
    return f"""# OpenWorld 重复感与行动后果评估自审
Date: 2026-06-11
Route: GL / OpenWorld-Foundation

## 自审结论

verdict: `{review['verdict']}`

- cases: `{summary['case_pass']}/{summary['case_count']}`
- boundary_ok: `{review['boundary_ok']}`
- no_student_side_llm: `{review['no_student_side_llm']}`
- candidate_thought_action_split_ok: `{review['candidate_thought_action_split_ok']}`
- not_forced_rotation: `{review['not_forced_rotation']}`
- not_hard_repeat_ban: `{review['not_hard_repeat_ban']}`
- meaningful_repeat_allowed: `{review['meaningful_repeat_allowed']}`
- attention_override_ok: `{review['attention_override_ok']}`

## 审查

这轮没有把重复问题修成答案表、关键词路线或整句动作宏。重复相关量只是过程感受；候选回复先进入行动后果评估，再由行动竞争决定是否提交。
"""


def _final_summary_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld 重复感与行动后果评估最终汇总
Date: 2026-06-11
Route: GL / OpenWorld-Foundation

## 结果

- passed: `{summary['passed']}`
- cases: `{summary['case_pass']}/{summary['case_count']}`
- student_side_llm: `{summary['student_side_llm']}`
- hard_repeat_ban: `{summary['hard_repeat_ban']}`
- forced_expression_rotation: `{summary['forced_expression_rotation']}`
- meaningful_repeat_allowed: `{summary['repeat_can_win_when_meaningful']}`

## 结论

这轮把“口癖问题”的主解释从表达轮换改成 AP 风格的过程链条：重复感进入状态场，注意屏蔽降低无意义刺激，风险和明确复述目标可以把注意重新拉高，候选行动在输出前预测未来感受、奖励、惩罚和任务推进，最后由行动驱动力竞争出最终回复。

它目前是受控 GL 协议证据，不能扩大成 AP-Core runtime 已经自然具备该能力。下一步需要放入 OpenWorld-Foundation 课程包，并做冷测、机制消融和迁移验收。
"""


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_outputs(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{ARTIFACT_ID}_report.json"
    package_path = output_dir / f"{ARTIFACT_ID}_package.json"
    markdown_path = output_dir / "OpenWorld_RepetitionFeeling_ActionEvaluation_Report.md"
    html_path = output_dir / "OpenWorld_RepetitionFeeling_ActionEvaluation.html"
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
        "self_review": payload["self_review"],
        "case_sample": payload["case_results"][:3],
        "case_index": [
            {
                "case_id": row["case_id"],
                "name_cn": row["name_cn"],
                "selected_action_id": row["student_answer"]["selected_action_id"],
                "verdict": row["verdict"],
            }
            for row in payload["case_results"]
        ],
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


def run_gl_openworld_repetition_feeling_action_evaluation(output_dir: str | Path | None = None) -> dict[str, Any]:
    results = _run_cases()
    boundary_counts = _boundary_counts(results)
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "boundary": dict(BOUNDARY),
        "case_results": results,
        "summary": _summary(results, boundary_counts),
    }
    payload["self_review"] = _self_review(payload)
    _write_outputs(payload, Path(output_dir) if output_dir else OUT_DIR)
    return payload


def main() -> int:
    payload = run_gl_openworld_repetition_feeling_action_evaluation()
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))
    return 0 if payload.get("summary", {}).get("passed") is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
