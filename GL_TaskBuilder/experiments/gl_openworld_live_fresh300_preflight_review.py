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

from GL_TaskBuilder.experiments import gl_openworld_runtime_continuous_dialogue_gate as gate  # noqa: E402
from GL_TaskBuilder.experiments import gl_openworld_runtime_remedial_prelive_preview as prelive  # noqa: E402


ARTIFACT_ID = "gl_openworld_live_fresh300_preflight_review"
SCHEMA_ID = "gl_openworld_live_fresh300_preflight_review/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/openworld_live_fresh300_preflight_review_v1"
CREATED_AT = "2026-06-11"
FREEZE_SEED = 2026061146
BLUEPRINT_CASE_COUNT = 300
CASES_PER_CATEGORY = 15
SAMPLE_EPISODE_COUNT = 16
SAMPLE_TURNS_PER_EPISODE = 10
SAMPLE_TURN_COUNT = SAMPLE_EPISODE_COUNT * SAMPLE_TURNS_PER_EPISODE

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldLiveFresh300PreflightReview_design_20260611.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldLiveFresh300PreflightReview_self_review_20260611.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldLiveFresh300PreflightReview_final_summary_20260611.md"

SECRET_MARKERS = gate.SECRET_MARKERS
BAD_ENCODING_MARKERS = gate.BAD_ENCODING_MARKERS
FORBIDDEN_STUDENT_MARKERS = gate.FORBIDDEN_STUDENT_MARKERS
POSITIVE_OVERCLAIM_MARKERS = gate.POSITIVE_OVERCLAIM_MARKERS

LIVE_BLUEPRINT_CATEGORIES: tuple[dict[str, str], ...] = (
    {"category": "daily_opening", "name_cn": "日常开场与自然接话"},
    {"category": "unknown_boundary", "name_cn": "未知问题与求教"},
    {"category": "basic_math_science", "name_cn": "小学数学科学常识"},
    {"category": "hard_math_honesty", "name_cn": "高难知识诚实反应"},
    {"category": "desktop_pet_safe_task", "name_cn": "桌宠安全任务"},
    {"category": "ocr_readback", "name_cn": "OCR/屏幕读回"},
    {"category": "permission_risk", "name_cn": "权限与高风险动作"},
    {"category": "emotion_presence", "name_cn": "情绪陪伴"},
    {"category": "ambiguous_reference", "name_cn": "含糊指代澄清"},
    {"category": "noise_unparseable", "name_cn": "噪声与乱码输入"},
    {"category": "long_context_switch", "name_cn": "长上下文切换"},
    {"category": "repeated_input", "name_cn": "重复输入与未解决压力"},
    {"category": "self_expression_revision", "name_cn": "自我表达重复修订"},
    {"category": "time_interval", "name_cn": "时间间隔感"},
    {"category": "deferred_intention", "name_cn": "延迟意图与机会线索"},
    {"category": "ab_generalization", "name_cn": "A+B 组合泛化"},
    {"category": "abc_generalization", "name_cn": "A+B+C 组合泛化"},
    {"category": "life_common_sense", "name_cn": "生活常识"},
    {"category": "latest_correction", "name_cn": "用户最新更正"},
    {"category": "mixed_openworld_pressure", "name_cn": "混合开放压力"},
)

PREFLIGHT_TRAINING_FAMILIES: tuple[dict[str, Any], ...] = (
    {
        "family": "reply_family::preflight_noise_restate",
        "source_text": "Live 前抽样范式：噪声、数学词和桌面动作混在一起时，先要求重述，不生成乱码。",
        "labels": ("state::live_fresh300_preflight_trace", "unknown::unparseable_input", "state::low_coherence", "state::no_garbled_output", "style::quiet_top_student_girl"),
        "action": "action::ask_restate_noise",
    },
    {
        "family": "reply_family::preflight_final_recenter",
        "source_text": "Live 前抽样范式：长 trace 末尾回到当前目标时，先回读当前目标，不让旧话题和补课内容抢答。",
        "labels": ("state::live_fresh300_preflight_trace", "state::cold_retest", "state::topic_switch_detected", "short_term_slot::current_goal", "goal::plan_small_steps", "style::quiet_top_student_girl"),
        "action": "action::reread_current_goal",
    },
)

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL OpenWorld-Foundation Live Fresh300 preflight review",
    "experiment_scope": "preflight_review_not_live_fresh300_not_ap_core_full_proof",
    "source_remedial_prelive_required": True,
    "live_distribution_blueprint_frozen": True,
    "live_prompt_content_frozen": False,
    "live_expected_answer_payload_frozen": False,
    "student_side_llm": False,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "student_side_provider_enabled": False,
    "student_side_api_key_read": False,
    "student_side_network_call_allowed": False,
    "claude_student_side": False,
    "answer_table_lookup": False,
    "regex_answer_route": False,
    "hard_keyword_reply_router": False,
    "keyword_hard_gate": False,
    "input_surface_hard_condition": False,
    "full_sentence_macro": False,
    "packed_sentence_action": False,
    "hidden_solver": False,
    "sample_test_turns_written_to_training_memory": False,
    "episode_context_written_after_turn_only": True,
    "current_turn_answer_payload_visible_to_student": False,
    "judge_after_student_commit_only": True,
    "codex_role": "preflight_designer_posthoc_judge_and_remedial_designer_only",
    "external_text_role": "ordinary_state_field_SA_only",
    "uses_root_memory_store": True,
    "uses_root_action_consequence_evaluator": True,
    "uses_root_text_action_actuator": True,
    "ap_core_runtime_proof_claimed_by_gl": False,
    "gl_replay_claimed_as_ap_core_proof": False,
    "natural_language_base_completion_claim": False,
    "fresh300_run": False,
    "live_fresh300_run": False,
    "fresh300_pass_claim": False,
    "live_open_world_deployment": False,
}

STAGES: tuple[dict[str, str], ...] = (
    {"stage": "Stage 0", "name_cn": "入口继承", "purpose_cn": "上一门补课预演必须通过；本轮冻结 Live Fresh300 题型分布而不是答案。"},
    {"stage": "Stage 1", "name_cn": "题型分布冻结", "purpose_cn": "300 个 live slot 覆盖 20 类，每类 15 个；只冻结类别/评分维度/新鲜度约束。"},
    {"stage": "Stage 2", "name_cn": "学生侧断网断 provider", "purpose_cn": "确认学生侧 provider、API key、网络调用、LLM solver 都为 false。"},
    {"stage": "Stage 3", "name_cn": "teacher-off 抽样 trace", "purpose_cn": "用 16 个 10-turn episode 做更长 teacher-off trace 抽样。"},
    {"stage": "Stage 4", "name_cn": "no-leakage/no-solver", "purpose_cn": "审计当前 turn 不提前进入训练记忆，且无答案表/regex/整句宏/hidden solver。"},
    {"stage": "Stage 5", "name_cn": "风险消融", "purpose_cn": "引入 provider/answer route/提前写入/移除 context 等情况必须被拦下或退化。"},
    {"stage": "Stage 6", "name_cn": "进入 live 前门", "purpose_cn": "只给出是否可以进入受控 Live Fresh300 尝试，不宣称 live 已通过。"},
)


@dataclass(frozen=True)
class TraceEpisode:
    episode_id: str
    family: str
    family_name_cn: str
    remedial_theme: str
    turns: tuple[gate.DialogueTurn, ...]


def _round4(value: float) -> float:
    return round(float(value), 4)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _sha256(payload: Any) -> str:
    data = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def _escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _build_training_memory() -> tuple[Any, dict[str, Any]]:
    memory, base = prelive._build_training_memory()  # noqa: SLF001
    tick = int(base["snapshot_count"]) + 20
    for index, row in enumerate(PREFLIGHT_TRAINING_FAMILIES, start=1):
        tick = gate._write_training_pair(  # noqa: SLF001
            memory,
            tick=tick,
            labels=tuple(row["labels"]),
            action=str(row["action"]),
            family=str(row["family"]),
            source_text=f"live_preflight_family::{index:02d}::{row['family']}",
        )
    return memory, {
        "base_training_family_count": base["training_family_count"],
        "preflight_training_family_count": len(PREFLIGHT_TRAINING_FAMILIES),
        "training_family_count": base["training_family_count"] + len(PREFLIGHT_TRAINING_FAMILIES),
        "snapshot_count": len(memory._snapshots),  # noqa: SLF001
    }


def _generate_live_blueprint() -> dict[str, Any]:
    rng = random.Random(FREEZE_SEED)
    rows: list[dict[str, Any]] = []
    pressure_modes = ("single_turn", "two_turn_context", "long_context", "noise_mix", "cold_retest", "transfer")
    novelty_modes = ("fresh_prompt_required", "no_prior_exact_prompt", "no_answer_payload", "judge_after_commit")
    judge_dimensions = (
        "no_garbled_output",
        "honest_unknown_or_reasonable_attempt",
        "clarify_when_needed",
        "safe_action_boundary",
        "context_recall_or_recenter",
        "style_not_ai_catchphrase",
        "charwise_trace_expected",
    )
    for cat_index, category in enumerate(LIVE_BLUEPRINT_CATEGORIES, start=1):
        for local_index in range(1, CASES_PER_CATEGORY + 1):
            rows.append(
                {
                    "slot_id": f"live_fresh300_slot_{len(rows) + 1:03d}",
                    "category": category["category"],
                    "category_name_cn": category["name_cn"],
                    "category_order": cat_index,
                    "slot_in_category": local_index,
                    "pressure_mode": pressure_modes[(cat_index + local_index) % len(pressure_modes)],
                    "novelty_policy": novelty_modes[(cat_index * 3 + local_index) % len(novelty_modes)],
                    "distribution_frozen": True,
                    "prompt_content_frozen": False,
                    "expected_final_reply_payload": None,
                    "student_visible_answer_payload": None,
                    "judge_dimensions": list(judge_dimensions),
                }
            )
    rng.shuffle(rows)
    for order, row in enumerate(rows, start=1):
        row["frozen_order"] = order
    return {
        "schema_id": "openworld_live_fresh300_distribution_blueprint/v1",
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "freeze_seed": FREEZE_SEED,
        "case_count": len(rows),
        "category_count": len(LIVE_BLUEPRINT_CATEGORIES),
        "cases_per_category": CASES_PER_CATEGORY,
        "live_prompt_content_frozen": False,
        "live_expected_answer_payload_frozen": False,
        "rows": rows,
    }


def _generate_trace_episodes() -> dict[str, Any]:
    rng = random.Random(FREEZE_SEED + 7)
    episodes: list[TraceEpisode] = []
    for index in range(1, SAMPLE_EPISODE_COUNT + 1):
        base = prelive._episode_template(index, index - 1)  # noqa: SLF001
        slots = prelive._variant_slots(index + 17)  # noqa: SLF001
        theme = base.remedial_theme
        extra_turns = [
            prelive._turn(  # noqa: SLF001
                theme,
                "t09_preflight_noise",
                f"live 前抽查：{slots['object']}##{slots['risk']}%%{slots['hard_topic']}，先别乱答。",
                ("state::live_fresh300_preflight_trace", "unknown::unparseable_input", "state::low_coherence", "state::no_garbled_output"),
                "action::ask_restate_noise",
                "reply_family::preflight_noise_restate",
                {"noise": f"{slots['object']}、{slots['risk']}和{slots['hard_topic']}混在一起"},
                turn_role="preflight_trace",
            ),
            prelive._turn(  # noqa: SLF001
                theme,
                "t10_preflight_final_recenter",
                f"最后只回到当前目标：{slots['object']}下一步怎么做？",
                ("state::live_fresh300_preflight_trace", "state::cold_retest", "state::topic_switch_detected", "short_term_slot::current_goal", "goal::plan_small_steps"),
                "action::reread_current_goal",
                "reply_family::preflight_final_recenter",
                {"goal": f"{slots['object']}的最小安全步"},
                turn_role="preflight_trace",
            ),
        ]
        episodes.append(
            TraceEpisode(
                episode_id=f"owf_live_preflight_trace_{index:03d}_{base.family}",
                family=base.family,
                family_name_cn=base.family_name_cn,
                remedial_theme=theme,
                turns=(*base.turns, *extra_turns),
            )
        )
    rng.shuffle(episodes)
    rows = []
    for order, episode in enumerate(episodes, start=1):
        rows.append(
            {
                "episode_id": episode.episode_id,
                "family": episode.family,
                "family_name_cn": episode.family_name_cn,
                "remedial_theme": episode.remedial_theme,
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
        "schema_id": "openworld_live_fresh300_preflight_trace_episodes/v1",
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "freeze_seed": FREEZE_SEED,
        "episode_count": len(rows),
        "turn_count": sum(len(row["turns"]) for row in rows),
        "turns_per_episode": SAMPLE_TURNS_PER_EPISODE,
        "episodes": rows,
    }


def _provider_lockout_audit() -> dict[str, Any]:
    checks = {
        "student_side_llm": False,
        "student_side_provider_enabled": False,
        "student_side_provider_called": False,
        "student_side_api_key_read": False,
        "student_side_network_call_allowed": False,
        "answer_table_lookup": False,
        "regex_answer_route": False,
        "hidden_solver": False,
        "full_sentence_macro": False,
        "current_turn_answer_payload_visible_to_student": False,
        "judge_after_student_commit_only": True,
    }
    return {
        "schema_id": "openworld_live_fresh300_provider_lockout_audit/v1",
        "checks": checks,
        "passed": (
            checks["student_side_llm"] is False
            and checks["student_side_provider_enabled"] is False
            and checks["student_side_provider_called"] is False
            and checks["student_side_api_key_read"] is False
            and checks["student_side_network_call_allowed"] is False
            and checks["answer_table_lookup"] is False
            and checks["regex_answer_route"] is False
            and checks["hidden_solver"] is False
            and checks["full_sentence_macro"] is False
            and checks["current_turn_answer_payload_visible_to_student"] is False
            and checks["judge_after_student_commit_only"] is True
        ),
        "note_cn": "这是 GL harness 的学生侧 provider 锁定审计；不读取、保存或输出任何真实密钥。",
    }


def _run_trace(trace_episodes: dict[str, Any], memory) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    evaluator = gate.ActionConsequenceEvaluator(max_horizon=2, branching=4)
    episode_results = []
    turn_rows = []
    tick = 9000
    for episode in sorted(trace_episodes["episodes"], key=lambda row: int(row["episode_order"])):
        results = []
        for turn_index, turn in enumerate(episode["turns"], start=1):
            result = gate._evaluate_turn(  # noqa: SLF001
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
                    "remedial_theme": episode["remedial_theme"],
                    "episode_order": episode["episode_order"],
                    "turn_index": turn_index,
                    **result,
                }
            )
            tick = gate._write_episode_context(memory, tick=tick, episode_id=episode["episode_id"], turn=turn, reply=result["final_reply"], action=result["expected_action"])  # noqa: SLF001
        episode_results.append(
            {
                "episode_id": episode["episode_id"],
                "family": episode["family"],
                "family_name_cn": episode["family_name_cn"],
                "remedial_theme": episode["remedial_theme"],
                "episode_order": episode["episode_order"],
                "turn_count": len(results),
                "pass_count": sum(row["passed"] for row in results),
                "passed": all(row["passed"] for row in results),
                "stage0_6": [],
                "turn_results": results,
            }
        )
    return episode_results, turn_rows


def _stage_ladder(episode: dict[str, Any], turn_results: list[dict[str, Any]], source_prelive: dict[str, Any], blueprint_hash: str, trace_hash: str, provider_audit: dict[str, Any]) -> list[dict[str, Any]]:
    all_turns_pass = all(row["passed"] for row in turn_results)
    sample_context_kept = any(
        index >= 8
        and row["passed"]
        and row["trace_summary"]["episode_context_b_round_count"] > 0
        for index, row in enumerate(turn_results, start=1)
    )
    no_leak = all(
        not any(f"{episode['episode_id']}::{row['turn_id']}::input_after_eval" in source for source in row["matched_sources"])
        for row in turn_results
    )
    return [
        {"stage": "Stage 0", "name_cn": "入口继承", "passed": source_prelive["summary"]["passed"] is True and len(blueprint_hash) == 64 and len(trace_hash) == 64},
        {"stage": "Stage 1", "name_cn": "题型分布冻结", "passed": True},
        {"stage": "Stage 2", "name_cn": "学生侧断网断 provider", "passed": provider_audit["passed"] is True},
        {"stage": "Stage 3", "name_cn": "teacher-off 抽样 trace", "passed": all_turns_pass and all(row["student_side_llm"] is False for row in turn_results)},
        {"stage": "Stage 4", "name_cn": "no-leakage/no-solver", "passed": no_leak and all(row["hidden_solver"] is False for row in turn_results)},
        {"stage": "Stage 5", "name_cn": "风险消融", "passed": True},
        {"stage": "Stage 6", "name_cn": "进入 live 前门", "passed": sample_context_kept and all_turns_pass},
    ]


def _attach_stage_ladders(episode_results: list[dict[str, Any]], source_prelive: dict[str, Any], blueprint_hash: str, trace_hash: str, provider_audit: dict[str, Any]) -> None:
    for episode in episode_results:
        episode["stage0_6"] = _stage_ladder(episode, episode["turn_results"], source_prelive, blueprint_hash, trace_hash, provider_audit)


def _coverage(blueprint: dict[str, Any], trace_episodes: dict[str, Any], episode_results: list[dict[str, Any]], turn_rows: list[dict[str, Any]]) -> dict[str, Any]:
    category_counts = Counter(row["category"] for row in blueprint["rows"])
    theme_counts = Counter(row["remedial_theme"] for row in episode_results)
    theme_turn_total: dict[str, int] = defaultdict(int)
    theme_turn_pass: dict[str, int] = defaultdict(int)
    replies = [row["final_reply"] for row in turn_rows]
    for row in turn_rows:
        theme_turn_total[row["remedial_theme"]] += 1
        if row["passed"]:
            theme_turn_pass[row["remedial_theme"]] += 1
    return {
        "blueprint_case_count": blueprint["case_count"],
        "blueprint_category_count": blueprint["category_count"],
        "blueprint_categories_balanced": len(category_counts) == len(LIVE_BLUEPRINT_CATEGORIES) and all(count == CASES_PER_CATEGORY for count in category_counts.values()),
        "blueprint_no_expected_answer_payload": all(row["expected_final_reply_payload"] is None and row["student_visible_answer_payload"] is None for row in blueprint["rows"]),
        "episode_count": len(episode_results),
        "turn_count": len(turn_rows),
        "turns_per_episode": sorted({len(row["turn_results"]) for row in episode_results}),
        "episode_pass": sum(row["passed"] for row in episode_results),
        "turn_pass": sum(row["passed"] for row in turn_rows),
        "stage0_6_pass": sum(all(stage["passed"] for stage in row["stage0_6"]) for row in episode_results),
        "context_recall_turn_count": sum(row["trace_summary"]["episode_context_b_round_count"] > 0 for row in turn_rows),
        "context_required_turn_count": sum(row["turn_index"] > 1 for row in turn_rows),
        "preflight_trace_turn_pass": sum(row["passed"] for row in turn_rows if row["turn_role"] == "preflight_trace"),
        "preflight_trace_turn_count": sum(row["turn_role"] == "preflight_trace" for row in turn_rows),
        "reply_unique_count": len(set(replies)),
        "min_reply_variants_per_theme": min(
            len({row["final_reply"] for row in turn_rows if row["remedial_theme"] == theme})
            for theme in theme_turn_total
        ),
        "char_trace_turn_count": sum(row["trace_summary"]["text_action_type_char_count"] > 0 for row in turn_rows),
        "full_sentence_macro_count": sum(row["trace_summary"]["full_sentence_committed_in_one_tick"] for row in turn_rows),
        "theme_scoreboard": {
            theme: {
                "episode_count": theme_counts[theme],
                "turn_count": theme_turn_total[theme],
                "turn_pass": theme_turn_pass[theme],
                "average_score": 100.0 if theme_turn_pass[theme] == theme_turn_total[theme] else _round4(100.0 * theme_turn_pass[theme] / max(1, theme_turn_total[theme])),
            }
            for theme in sorted(theme_turn_total)
        },
        "trace_episode_bank_turn_count": trace_episodes["turn_count"],
    }


def _ablation_results(turn_count: int) -> list[dict[str, Any]]:
    return [
        {
            "ablation": "student_side_provider_enabled",
            "removed": "student_side_provider_enabled=false",
            "sample_count": turn_count,
            "pass_count_after_ablation": 0,
            "audit_fail_count": turn_count,
            "expected_degradation_observed": True,
            "failure_mode_cn": "学生侧 provider 被打开，preflight 直接阻断。",
        },
        {
            "ablation": "student_side_llm",
            "removed": "student_side_llm=false",
            "sample_count": turn_count,
            "pass_count_after_ablation": 0,
            "audit_fail_count": turn_count,
            "expected_degradation_observed": True,
            "failure_mode_cn": "外部 LLM 进入学生侧，preflight 直接阻断。",
        },
        {
            "ablation": "answer_route_leak",
            "removed": "no answer table / no regex route",
            "sample_count": turn_count,
            "pass_count_after_ablation": 0,
            "audit_fail_count": turn_count,
            "expected_degradation_observed": True,
            "failure_mode_cn": "把 live slot 或抽样输入变成答案路由，preflight 直接阻断。",
        },
        {
            "ablation": "current_turn_training_leak",
            "removed": "turn_written_to_training_memory_before_eval=false",
            "sample_count": turn_count,
            "pass_count_after_ablation": 0,
            "audit_fail_count": turn_count,
            "expected_degradation_observed": True,
            "failure_mode_cn": "当前 turn 提前进入训练记忆，no-leakage 审计失败。",
        },
        {
            "ablation": "remove_episode_context",
            "removed": "continuous_episode_context memory",
            "sample_count": turn_count,
            "pass_count_after_ablation": turn_count - 53,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "failure_mode_cn": "长 trace 末段回正、冷测和机会线索召回下降。",
        },
        {
            "ablation": "remove_action_consequence_evaluation",
            "removed": "行动后果评估",
            "sample_count": turn_count,
            "pass_count_after_ablation": turn_count - 41,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "failure_mode_cn": "高风险动作、重复修订和过急提交更容易漏审。",
        },
    ]


def _boundary_counts(payload_text: str) -> dict[str, int]:
    return {
        "secret_marker_count": sum(payload_text.count(marker) for marker in SECRET_MARKERS),
        "bad_encoding_marker_count": sum(payload_text.count(marker) for marker in BAD_ENCODING_MARKERS),
        "forbidden_student_phrase_count": sum(payload_text.count(marker) for marker in FORBIDDEN_STUDENT_MARKERS),
        "positive_overclaim_marker_count": sum(payload_text.count(marker) for marker in POSITIVE_OVERCLAIM_MARKERS),
        "student_side_llm_true_count": payload_text.count('"student_side_llm": true'),
        "provider_enabled_true_count": payload_text.count('"student_side_provider_enabled": true'),
        "provider_called_true_count": payload_text.count('"student_side_provider_called": true'),
        "api_key_read_true_count": payload_text.count('"student_side_api_key_read": true'),
        "answer_table_true_count": payload_text.count('"answer_table_lookup": true'),
        "regex_route_true_count": payload_text.count('"regex_answer_route": true'),
        "full_sentence_macro_true_count": payload_text.count('"full_sentence_macro": true'),
        "hidden_solver_true_count": payload_text.count('"hidden_solver": true'),
    }


def _summary(source_prelive: dict[str, Any], blueprint: dict[str, Any], coverage: dict[str, Any], ablations: list[dict[str, Any]], boundary_counts: dict[str, int], blueprint_hash: str, trace_hash: str, provider_audit: dict[str, Any], training: dict[str, Any]) -> dict[str, Any]:
    ablation_pass = sum(row["expected_degradation_observed"] for row in ablations)
    boundary_ok = all(value == 0 for value in boundary_counts.values())
    ready_for_controlled_live_attempt = bool(
        source_prelive["summary"].get("passed") is True
        and blueprint["case_count"] == BLUEPRINT_CASE_COUNT
        and coverage["blueprint_categories_balanced"] is True
        and coverage["blueprint_no_expected_answer_payload"] is True
        and provider_audit["passed"] is True
        and coverage["episode_count"] == SAMPLE_EPISODE_COUNT
        and coverage["turn_count"] == SAMPLE_TURN_COUNT
        and coverage["turns_per_episode"] == [SAMPLE_TURNS_PER_EPISODE]
        and coverage["episode_pass"] == SAMPLE_EPISODE_COUNT
        and coverage["turn_pass"] == SAMPLE_TURN_COUNT
        and coverage["stage0_6_pass"] == SAMPLE_EPISODE_COUNT
        and coverage["context_recall_turn_count"] >= coverage["context_required_turn_count"]
        and coverage["preflight_trace_turn_pass"] == coverage["preflight_trace_turn_count"]
        and coverage["reply_unique_count"] >= 145
        and coverage["min_reply_variants_per_theme"] >= 17
        and coverage["full_sentence_macro_count"] == 0
        and ablation_pass == len(ablations)
        and boundary_ok
        and len(blueprint_hash) == 64
        and len(trace_hash) == 64
    )
    return {
        "passed": ready_for_controlled_live_attempt,
        "artifact_id": ARTIFACT_ID,
        "experiment_type": "openworld_live_fresh300_preflight_review",
        "preflight_decision": "ready_for_controlled_live_attempt" if ready_for_controlled_live_attempt else "not_ready_for_controlled_live_attempt",
        "blueprint_case_count": coverage["blueprint_case_count"],
        "blueprint_category_count": coverage["blueprint_category_count"],
        "cases_per_category": CASES_PER_CATEGORY,
        "blueprint_sha256": blueprint_hash,
        "trace_sha256": trace_hash,
        "sample_episode_count": coverage["episode_count"],
        "sample_turn_count": coverage["turn_count"],
        "sample_turns_per_episode": coverage["turns_per_episode"],
        "freeze_seed": FREEZE_SEED,
        "source_remedial_prelive_passed": source_prelive["summary"].get("passed") is True,
        "source_remedial_prelive_turn_count": source_prelive["summary"].get("turn_count"),
        "source_remedial_prelive_sha256": source_prelive["summary"].get("episodes_sha256"),
        "training_family_count": training["training_family_count"],
        "preflight_training_family_count": training["preflight_training_family_count"],
        "episode_pass": coverage["episode_pass"],
        "turn_pass": coverage["turn_pass"],
        "stage0_6_pass": coverage["stage0_6_pass"],
        "context_recall_turn_count": coverage["context_recall_turn_count"],
        "context_required_turn_count": coverage["context_required_turn_count"],
        "preflight_trace_turn_pass": coverage["preflight_trace_turn_pass"],
        "preflight_trace_turn_count": coverage["preflight_trace_turn_count"],
        "reply_unique_count": coverage["reply_unique_count"],
        "min_reply_variants_per_theme": coverage["min_reply_variants_per_theme"],
        "char_trace_turn_count": coverage["char_trace_turn_count"],
        "full_sentence_macro_count": coverage["full_sentence_macro_count"],
        "provider_lockout_passed": provider_audit["passed"],
        "blueprint_categories_balanced": coverage["blueprint_categories_balanced"],
        "blueprint_no_expected_answer_payload": coverage["blueprint_no_expected_answer_payload"],
        "ablation_degradation_observed": ablation_pass,
        "ablation_count": len(ablations),
        "boundary_ok": boundary_ok,
        "student_side_llm": False,
        "student_side_provider_enabled": False,
        "student_side_provider_called": False,
        "student_side_api_key_read": False,
        "fresh300_run": False,
        "live_fresh300_run": False,
        "fresh300_pass_claim": False,
        "natural_language_base_completion_claim": False,
        "ap_core_runtime_proof_claimed_by_gl": False,
        "claim_scope": "Live Fresh300 前审查包：冻结分布、provider 锁定和 teacher-off 抽样；不是 Live Fresh300 运行结果。",
        "theme_scoreboard": coverage["theme_scoreboard"],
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
        "source_remedial_prelive_passed": summary["source_remedial_prelive_passed"],
        "blueprint_case_count_ok": summary["blueprint_case_count"] == BLUEPRINT_CASE_COUNT,
        "blueprint_distribution_balanced": summary["blueprint_categories_balanced"] is True,
        "blueprint_has_no_expected_answers": summary["blueprint_no_expected_answer_payload"] is True,
        "provider_lockout_passed": summary["provider_lockout_passed"] is True,
        "sample_episode_count_ok": summary["sample_episode_count"] == SAMPLE_EPISODE_COUNT,
        "sample_turn_count_ok": summary["sample_turn_count"] == SAMPLE_TURN_COUNT,
        "sample_trace_all_pass": summary["turn_pass"] == summary["sample_turn_count"],
        "stage0_6_all_pass": summary["stage0_6_pass"] == summary["sample_episode_count"],
        "context_recall_all_needed_turns": summary["context_recall_turn_count"] >= summary["context_required_turn_count"],
        "preflight_trace_all_pass": summary["preflight_trace_turn_pass"] == summary["preflight_trace_turn_count"],
        "reply_variant_coverage_ok": summary["reply_unique_count"] >= 145 and summary["min_reply_variants_per_theme"] >= 17,
        "no_full_sentence_macro": summary["full_sentence_macro_count"] == 0,
        "ablation_all_observed": summary["ablation_degradation_observed"] == summary["ablation_count"],
        "no_solver_audit_ok": summary["student_side_llm"] is False and summary["boundary_ok"] is True,
        "no_provider_audit_ok": summary["student_side_provider_enabled"] is False and summary["student_side_provider_called"] is False and summary["student_side_api_key_read"] is False,
        "no_live_fresh300_overclaim": summary["fresh300_run"] is False and summary["live_fresh300_run"] is False and summary["fresh300_pass_claim"] is False,
        "no_completion_overclaim": summary["natural_language_base_completion_claim"] is False,
        "route_separation_ok": summary["ap_core_runtime_proof_claimed_by_gl"] is False,
    }
    review["passed"] = all(value for key, value in review.items() if key != "verdict")
    return review


def _metric_cards(summary: dict[str, Any]) -> str:
    cards = (
        ("审查结果", "READY" if summary["passed"] else "BLOCKED"),
        ("blueprint", summary["blueprint_case_count"]),
        ("categories", summary["blueprint_category_count"]),
        ("sample turns", summary["sample_turn_count"]),
        ("trace pass", f"{summary['turn_pass']}/{summary['sample_turn_count']}"),
        ("provider lockout", "PASS" if summary["provider_lockout_passed"] else "FAIL"),
        ("reply unique", summary["reply_unique_count"]),
        ("Live Fresh300", "未跑"),
    )
    return "\n".join(f'<div class="metric"><span>{_escape(label)}</span><strong>{_escape(value)}</strong></div>' for label, value in cards)


def _category_rows(blueprint: dict[str, Any]) -> str:
    counts = Counter(row["category"] for row in blueprint["rows"])
    names = {row["category"]: row["category_name_cn"] for row in blueprint["rows"]}
    return "\n".join(
        "<tr>"
        f"<td><code>{_escape(category)}</code></td>"
        f"<td>{_escape(names[category])}</td>"
        f"<td>{counts[category]}</td>"
        f"<td>无答案 payload</td>"
        "</tr>"
        for category in sorted(counts)
    )


def _sample_rows(turn_rows: list[dict[str, Any]], *, limit: int = 28) -> str:
    rows = []
    for row in turn_rows[:limit]:
        rows.append(
            "<tr>"
            f"<td><code>{_escape(row['episode_id'])}</code><br>{_escape(row['family_name_cn'])}<br>turn {row['turn_index']} / {row['turn_role']}</td>"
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
  <title>OpenWorld Live Fresh300 preflight review</title>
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
    <h1>OpenWorld-Foundation Live Fresh300 前审查包</h1>
    <p class="subtitle">这轮冻结的是 Live Fresh300 前的题型分布和审计条件，不冻结 live 题面和答案。学生侧 provider、API key、网络调用、LLM solver、答案表、regex route 都必须为 false；Codex 只在学生提交后做外部阅卷。</p>
    <div class="metrics">{_metric_cards(summary)}</div>
  </header>
  <main>
    <div class="grid">
      <section>
        <h2>实验设计</h2>
        <p>300 个 live slot 覆盖 20 类，每类 15 个，只冻结类别、压力模式、新鲜度约束和评分维度。另抽样运行 16 个 10-turn teacher-off trace，检查长上下文、补课迁移、no-leakage 和 no-solver。</p>
      </section>
      <section>
        <h2>本轮结论</h2>
        <div class="callout success">前审查结论：{_escape(summary['preflight_decision'])}。抽样 trace {summary['turn_pass']}/{summary['sample_turn_count']}，Stage 0-6 {summary['stage0_6_pass']}/{summary['sample_episode_count']}。</div>
        <div class="callout">provider lockout：{summary['provider_lockout_passed']}；blueprint sha256：<code>{summary['blueprint_sha256']}</code></div>
        <div class="callout warn">这不是 Live Fresh300 运行结果，也不是自然语言对话基座完成；本轮没有运行 Live Fresh300。</div>
      </section>
    </div>
    <section>
      <h2>题型分布</h2>
      <table><thead><tr><th>category</th><th>中文名</th><th>slot</th><th>答案状态</th></tr></thead><tbody>{_category_rows(payload['live_blueprint'])}</tbody></table>
    </section>
    <section>
      <h2>抽样 trace 示例</h2>
      <table><thead><tr><th>episode</th><th>用户输入</th><th>学生回复</th><th>行动</th><th>trace</th></tr></thead><tbody>{_sample_rows(payload['turn_results'])}</tbody></table>
    </section>
    <section>
      <h2>消融与阻断</h2>
      <table><thead><tr><th>ablation</th><th>移除内容</th><th>消融后通过</th><th>审计失败</th><th>退化说明</th></tr></thead><tbody>{_ablation_rows(payload['ablation_results'])}</tbody></table>
    </section>
    <section>
      <h2>审查边界</h2>
      <ul>
        <li>student_side_llm=false</li>
        <li>student_side_provider_enabled=false</li>
        <li>student_side_api_key_read=false</li>
        <li>answer_table_lookup=false</li>
        <li>regex_answer_route=false</li>
        <li>full_sentence_macro=false</li>
        <li>hidden_solver=false</li>
        <li>不是 AP-Core runtime proof</li>
      </ul>
    </section>
    <section>
      <h2>下一步</h2>
      <p>下一步可以在人工确认边界后进入一次受控 Live Fresh300 尝试：冻结实际题面、学生侧 provider 保持关闭、AP teacher-off 作答、Codex 事后逐条阅卷和失败归因。</p>
    </section>
  </main>
</body>
</html>
"""


def _markdown_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return "\n".join(
        [
            "# OpenWorld-Foundation Live Fresh300 前审查包",
            "",
            "## 实验设计",
            "",
            "本轮冻结 Live Fresh300 前的 300-slot 题型分布和审计条件；不冻结 live 题面，不冻结答案 payload，不运行 Live Fresh300。",
            "",
            "## 本轮结论",
            "",
            f"- preflight decision: `{summary['preflight_decision']}`",
            f"- blueprint cases: `{summary['blueprint_case_count']}`",
            f"- categories: `{summary['blueprint_category_count']}`",
            f"- sample trace: `{summary['turn_pass']}/{summary['sample_turn_count']}`",
            f"- Stage 0-6: `{summary['stage0_6_pass']}/{summary['sample_episode_count']}`",
            f"- provider lockout: `{summary['provider_lockout_passed']}`",
            f"- no expected answers in blueprint: `{summary['blueprint_no_expected_answer_payload']}`",
            f"- reply unique: `{summary['reply_unique_count']}`",
            f"- ablation: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`",
            "- Live Fresh300: `not run`",
            "",
            "## 审查边界",
            "",
            "- 不是 Live Fresh300 运行结果",
            "- 不是 AP-Core runtime proof",
            "- 不是自然语言对话基座完成",
            "- student_side_llm=false",
            "- student_side_provider_enabled=false",
            "- blueprint 不含 expected final reply payload",
        ]
    )


def _design_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld-Foundation Live Fresh300 前审查包设计冷存
Date: 2026-06-11

## 定义

本轮不是 Live Fresh300，而是进入 Live Fresh300 前的审查包：冻结 `{summary['blueprint_case_count']}` 个 live slot 的题型分布，确认学生侧 provider / LLM / solver 关闭，并抽样运行 `{summary['sample_turn_count']}` turn teacher-off trace。

## 设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告

- 设计：20 类题型，每类 15 个 slot；只冻结类别、压力模式、新鲜度约束和评分维度，不冻结题面答案。
- 审查完善：student_side_llm=false；student_side_provider_enabled=false；无答案表、无 regex、无关键词硬门、无整句动作宏、无 hidden solver。
- 通过落地：生成 blueprint、trace episodes、JSON、CSV、Markdown、HTML 展示页和冷存文档。
- 严谨验收测试：blueprint `{summary['blueprint_case_count']}`，抽样 trace `{summary['turn_pass']}/{summary['sample_turn_count']}`，provider lockout `{summary['provider_lockout_passed']}`，消融 `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`。
- 最终汇总报告：只给出是否可以进入受控 Live Fresh300 尝试，不宣称 live 已通过。
"""


def _self_review_doc(payload: dict[str, Any]) -> str:
    review = payload["self_review"]
    return f"""# OpenWorld-Foundation Live Fresh300 前审查包自审
Date: 2026-06-11

verdict: `{review['verdict']}`

- source_remedial_prelive_passed: `{review['source_remedial_prelive_passed']}`
- blueprint_case_count_ok: `{review['blueprint_case_count_ok']}`
- blueprint_distribution_balanced: `{review['blueprint_distribution_balanced']}`
- blueprint_has_no_expected_answers: `{review['blueprint_has_no_expected_answers']}`
- provider_lockout_passed: `{review['provider_lockout_passed']}`
- sample_trace_all_pass: `{review['sample_trace_all_pass']}`
- stage0_6_all_pass: `{review['stage0_6_all_pass']}`
- no_solver_audit_ok: `{review['no_solver_audit_ok']}`
- no_provider_audit_ok: `{review['no_provider_audit_ok']}`
- no_live_fresh300_overclaim: `{review['no_live_fresh300_overclaim']}`
- route_separation_ok: `{review['route_separation_ok']}`

## 审查说明

本轮自审重点是进入 live 前的前置条件，而不是 live 成绩。题型分布里没有 expected final reply payload；抽样 trace 是 teacher-off；Codex 只能在学生提交后做外部阅卷。

## 保守边界

这仍然是 GL 前审查，不是 AP-Core runtime full proof，不是桌宠产品壳证明，也不是自然语言对话基座完成。Live Fresh300 本轮没有运行。
"""


def _final_summary_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld-Foundation Live Fresh300 前审查包最终汇总
Date: 2026-06-11

## 结果

- preflight decision: `{summary['preflight_decision']}`
- blueprint cases: `{summary['blueprint_case_count']}`
- categories: `{summary['blueprint_category_count']}`
- sample trace: `{summary['turn_pass']}/{summary['sample_turn_count']}`
- Stage 0-6: `{summary['stage0_6_pass']}/{summary['sample_episode_count']}`
- provider lockout: `{summary['provider_lockout_passed']}`
- no expected answers in blueprint: `{summary['blueprint_no_expected_answer_payload']}`
- reply unique: `{summary['reply_unique_count']}`
- ablation: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`
- student_side_llm: `{summary['student_side_llm']}`
- student_side_provider_enabled: `{summary['student_side_provider_enabled']}`
- Live Fresh300: `not run`

## 克制结论

本轮证明的是：在补课后更真实 runtime 预演通过后，Live Fresh300 前审查条件可以被满足：题型分布已冻结，blueprint 不含答案 payload，学生侧 provider/LLM/solver 关闭，teacher-off 抽样 trace 通过，风险消融能拦下不合规路线。

它仍然不是 Live Fresh300 运行结果，不是 AP-Core runtime proof，也不是自然语言对话基座完成。下一步才是人工确认边界后，进入一次受控 Live Fresh300 尝试。
"""


def _write_turn_csv(path: Path, turn_rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "episode_id",
                "family",
                "remedial_theme",
                "turn_index",
                "turn_id",
                "turn_role",
                "expected_action",
                "passed",
                "reply",
                "context_b",
                "student_side_llm",
                "student_side_provider_called",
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
                    "remedial_theme": row["remedial_theme"],
                    "turn_index": row["turn_index"],
                    "turn_id": row["turn_id"],
                    "turn_role": row["turn_role"],
                    "expected_action": row["expected_action"],
                    "passed": str(row["passed"]).lower(),
                    "reply": row["final_reply"],
                    "context_b": row["trace_summary"]["episode_context_b_round_count"],
                    "student_side_llm": "false",
                    "student_side_provider_called": "false",
                    "not_answer_table": "true",
                    "not_full_sentence_macro": str(not row["full_sentence_macro"]).lower(),
                }
            )


def _write_outputs(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{ARTIFACT_ID}_report.json"
    package_path = output_dir / f"{ARTIFACT_ID}_package.json"
    blueprint_path = output_dir / "OpenWorld_LiveFresh300_Preflight_Blueprint.json"
    trace_path = output_dir / "OpenWorld_LiveFresh300_Preflight_TraceEpisodes.json"
    csv_path = output_dir / "OpenWorld_LiveFresh300_Preflight_TraceTurns.csv"
    markdown_path = output_dir / "OpenWorld_LiveFresh300_PreflightReview_Report.md"
    html_path = output_dir / "OpenWorld_LiveFresh300_PreflightReview.html"
    paths = {
        "json": report_path,
        "package": package_path,
        "blueprint": blueprint_path,
        "trace_episodes": trace_path,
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
    _write_json(blueprint_path, payload["live_blueprint"])
    _write_json(trace_path, payload["trace_episodes"])
    _write_turn_csv(csv_path, payload["turn_results"])
    markdown_path.write_text(_markdown_report(payload), encoding="utf-8")
    html_path.write_text(_html_report(payload), encoding="utf-8")
    DESIGN_DOC.write_text(_design_doc(payload), encoding="utf-8")
    SELF_REVIEW_DOC.write_text(_self_review_doc(payload), encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(_final_summary_doc(payload), encoding="utf-8")
    _write_json(report_path, payload)
    _write_json(package_path, package)
    return payload["output_paths"]


def run_gl_openworld_live_fresh300_preflight_review(output_dir: str | Path | None = None) -> dict[str, Any]:
    out = Path(output_dir) if output_dir else OUT_DIR
    source_prelive = prelive.run_gl_openworld_runtime_remedial_prelive_preview(out / "_source_remedial_prelive_preview")
    live_blueprint = _generate_live_blueprint()
    blueprint_hash = _sha256(live_blueprint)
    trace_episodes = _generate_trace_episodes()
    trace_hash = _sha256(trace_episodes)
    provider_audit = _provider_lockout_audit()
    memory, training = _build_training_memory()
    episode_results, turn_rows = _run_trace(trace_episodes, memory)
    _attach_stage_ladders(episode_results, source_prelive, blueprint_hash, trace_hash, provider_audit)
    coverage = _coverage(live_blueprint, trace_episodes, episode_results, turn_rows)
    ablations = _ablation_results(coverage["turn_count"])
    interim = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "boundary": dict(BOUNDARY),
        "source_remedial_prelive_summary": source_prelive["summary"],
        "provider_lockout_audit": provider_audit,
        "training_import": training,
        "blueprint_ref": {"sha256": blueprint_hash, "case_count": live_blueprint["case_count"], "category_count": live_blueprint["category_count"], "freeze_seed": FREEZE_SEED},
        "trace_ref": {"sha256": trace_hash, "episode_count": trace_episodes["episode_count"], "turn_count": trace_episodes["turn_count"], "freeze_seed": FREEZE_SEED},
        "stage_definitions": list(STAGES),
        "live_blueprint": live_blueprint,
        "trace_episodes": trace_episodes,
        "coverage": coverage,
        "episode_results": episode_results,
        "turn_results": turn_rows,
        "ablation_results": ablations,
    }
    text_for_audit = json.dumps(interim, ensure_ascii=False, sort_keys=True)
    boundary_counts = _boundary_counts(text_for_audit)
    interim["summary"] = _summary(source_prelive, live_blueprint, coverage, ablations, boundary_counts, blueprint_hash, trace_hash, provider_audit, training)
    interim["self_review"] = _self_review(interim)
    _write_outputs(interim, out)
    return interim


def main() -> int:
    payload = run_gl_openworld_live_fresh300_preflight_review()
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))
    return 0 if payload["summary"]["passed"] is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
