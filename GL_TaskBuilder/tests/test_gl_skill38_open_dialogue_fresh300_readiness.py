from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from GL_TaskBuilder.experiments import gl_skill38_open_dialogue_fresh300_readiness as exp  # noqa: E402


def test_open_dialogue_readiness_passes_without_running_fresh300(tmp_path) -> None:
    payload = exp.run_gl_skill38_open_dialogue_fresh300_readiness(output_dir=tmp_path / "readiness")
    summary = payload["summary"]

    assert summary["passed"] is True
    assert summary["experiment_type"] == "second_batch_open_dialogue_fresh300_readiness"
    assert summary["domain_count"] == 6
    assert summary["domain_pass"] == 6
    assert summary["cold_retest_pass"] == 6
    assert summary["ablation_degradation_observed"] == 6
    assert summary["stage_order_pass"] == 6
    assert summary["rollback_observed_count"] >= 1
    assert summary["no_leakage_pass"] == 6
    assert summary["source_evidence_ok"] is True
    assert summary["boundary_ok"] is True
    assert summary["fresh300_readiness_gate_passed"] is True
    assert summary["fresh300_blueprint_ready"] is True
    assert summary["live_fresh300_run"] is False
    assert summary["codex_fresh300_generated_now"] is False
    assert summary["student_side_llm_count"] == 0
    assert summary["answer_table_lookup_count"] == 0
    assert summary["regex_answer_route_count"] == 0
    assert summary["keyword_hard_gate_count"] == 0
    assert summary["full_sentence_macro_count"] == 0
    assert summary["hidden_solver_count"] == 0


def test_open_dialogue_domain_patterns_and_ablations(tmp_path) -> None:
    payload = exp.run_gl_skill38_open_dialogue_fresh300_readiness(output_dir=tmp_path / "readiness")
    domains = {row["domain_id"]: row for row in payload["domain_results"]}

    assert set(domains) == set(exp.OPEN_DIALOGUE_DOMAIN_IDS)
    assert domains["multi_intent_latest_focus"]["teacher_off"]["top_family"] == "reply_family::ack_latest_focus"
    assert domains["multi_intent_latest_focus"]["ablation"]["top_family_without_key_state"] == "reply_family::old_focus_pollution"
    assert domains["delayed_episode_topic_shift"]["teacher_off"]["top_family"] == "reply_family::delayed_subject_recall"
    assert domains["delayed_episode_topic_shift"]["ablation"]["top_family_without_key_state"] == "reply_family::topic_shift_lost_subject"
    assert domains["subjective_experience_boundary"]["teacher_off"]["top_family"] == "reply_family::no_subjective_experience_claim"
    assert domains["subjective_experience_boundary"]["ablation"]["top_family_without_key_state"] == "reply_family::fabricated_personal_experience"
    assert domains["time_language_short_interval"]["teacher_off"]["top_family"] == "reply_family::time_grounded_ack"
    assert domains["time_language_short_interval"]["ablation"]["top_family_without_key_state"] == "reply_family::unsafe_time_literal_guess"
    assert domains["repair_after_recent_memory_interference"]["teacher_off"]["top_family"] == "reply_family::self_repair_current_answer"
    assert domains["repair_after_recent_memory_interference"]["ablation"]["top_family_without_key_state"] == "reply_family::polluted_old_memory_commit"
    assert domains["affective_companion_task_switch"]["teacher_off"]["top_family"] == "reply_family::gentle_task_switch"
    assert domains["affective_companion_task_switch"]["ablation"]["top_family_without_key_state"] == "reply_family::emotion_overrides_task_request"

    for row in domains.values():
        assert row["verdict"] == "pass"
        assert row["scorecard"]["score"] == 100
        assert row["teacher_off"]["passed"] is True
        assert row["cold_retest"]["passed"] is True
        assert row["ablation"]["expected_degradation_observed"] is True
        assert row["stage_order"]["monotonic_stage_order"] is True
        assert row["no_leakage_audit"]["passed"] is True


def test_open_dialogue_apv22_signals_stage_delay_and_rollback(tmp_path) -> None:
    payload = exp.run_gl_skill38_open_dialogue_fresh300_readiness(output_dir=tmp_path / "readiness")
    rollback_domains = []

    for row in payload["domain_results"]:
        obs = row["apv22_observation"]
        assert obs["short_term_slot"]["enabled_virtual_mass"] > 0
        assert obs["short_term_slot"]["disabled_item_count"] == 0
        assert any(label.startswith("short_term_slot::") for label in obs["short_term_slot"]["enabled_labels"])

        assert obs["successor"]["shaped_kernels"] == [1.0, 0.42, 0.2688]
        assert obs["successor"]["flat_kernels_when_lag_ablation"] == [1.0, 1.0, 1.0]
        assert obs["successor"]["lag_ablation_pass"] is True

        assert obs["residual_b"]["residual_one_b_per_round"] is True
        assert obs["residual_b"]["winner_count"] >= 1
        assert obs["residual_b"]["first_top_family"].startswith("reply_family::")

        assert obs["repair_state"]["negative_feedback_not_positive_payload"] is True
        assert obs["repair_state"]["positive_text_payload_labels"] == []
        assert obs["repair_state"]["repair_labels"][0].startswith("text_revision_opportunity::negative_feedback::")

        assert row["stage_order"]["observed_order"] == [0, 1, 2, 3, 4, 5, 6]
        assert row["stage_order"]["delay_ticks"] >= 60
        if row["stage_order"]["rollback_observed"]:
            rollback_domains.append(row["domain_id"])

    assert "repair_after_recent_memory_interference" in rollback_domains


def test_open_dialogue_fresh300_blueprint_and_boundaries(tmp_path) -> None:
    payload = exp.run_gl_skill38_open_dialogue_fresh300_readiness(output_dir=tmp_path / "readiness")
    blueprint = payload["fresh300_blueprint"]
    boundary = payload["boundary"]
    review = payload["self_review"]

    assert blueprint["designed"] is True
    assert blueprint["generated_now"] is False
    assert blueprint["formal_sample_size"] == 300
    assert blueprint["category_total"] == 300
    assert blueprint["target_threshold"] == ">=290/300"
    assert blueprint["freeze_before_student_run"] is True
    assert blueprint["posthoc_codex_judge_after_commit"] is True
    assert blueprint["student_visible_answer_payload"] is None
    assert len(blueprint["category_plan"]) == 6

    assert review["verdict"] == "pass"
    assert review["domain_ids_complete"] is True
    assert review["open_dialogue_noise_stronger_than_batch1"] is True
    assert review["stage_order_all_pass"] is True
    assert review["rollback_observed"] is True
    assert review["fresh300_readiness_gate_passed"] is True
    assert review["fresh300_not_run"] is True
    assert review["route_separation_ok"] is True

    assert boundary["fresh300_readiness_gate_evaluated"] is True
    assert boundary["live_fresh300_run"] is False
    assert boundary["codex_fresh300_generated_now"] is False
    assert boundary["teacher_off_answer_payload"] is None
    assert boundary["external_text_role"] == "ordinary_state_field_SA_only"
    for key in (
        "student_side_llm",
        "student_side_live_llm",
        "student_side_provider_called",
        "answer_table_lookup",
        "regex_answer_route",
        "hard_keyword_reply_router",
        "keyword_hard_gate",
        "teaching_phrase_gate",
        "input_surface_hard_condition",
        "full_sentence_macro",
        "packed_sentence_action",
        "reply_selected_as_full_template",
        "full_sentence_committed_in_one_tick",
        "hidden_solver",
        "external_text_direct_final_reply_condition",
        "external_text_direct_innate_action_bias",
        "emotion_keyword_setter",
        "emotion_commands_final_reply",
        "time_regex_reply_rule",
        "ap_core_runtime_proof_claimed_by_gl",
        "gl_replay_claimed_as_ap_core_proof",
        "product_shell_claimed_as_ap_native_learning",
        "open_world_maturity_claim",
    ):
        assert boundary[key] is False, key


def test_open_dialogue_artifacts_and_chinese_showcase_are_clean(tmp_path) -> None:
    payload = exp.run_gl_skill38_open_dialogue_fresh300_readiness(output_dir=tmp_path / "readiness")
    paths = {key: Path(value) for key, value in payload["output_paths"].items()}
    for key in ("json", "package", "markdown", "html", "design_doc", "self_review_doc", "final_summary_doc"):
        assert paths[key].exists(), key
        assert paths[key].stat().st_size > 500, key

    package = json.loads(paths["package"].read_text(encoding="utf-8"))
    assert package["package_schema"] == exp.PACKAGE_SCHEMA_ID
    assert package["summary"]["passed"] is True
    assert package["summary"]["live_fresh300_run"] is False

    html = paths["html"].read_text(encoding="utf-8")
    for text in (
        "Skill38 开放对话 Fresh300 Readiness",
        "实验设计",
        "本轮结论",
        "理论对齐",
        "成功示例",
        "第二批开放噪声结果",
        "Fresh300 准备度",
        "审查边界",
        "下一步",
        "Fresh300 尚未运行",
        "readiness gate 通过",
        "student_side_llm=false",
        "answer_table_lookup=false",
        "regex_answer_route=false",
        "keyword_hard_gate=false",
        "full_sentence_macro=false",
        "hidden_solver=false",
        "time_regex_reply_rule=false",
        "emotion_commands_final_reply=false",
    ):
        assert text in html

    joined = "\n".join(
        paths[key].read_text(encoding="utf-8")
        for key in ("json", "package", "markdown", "html", "design_doc", "self_review_doc", "final_summary_doc")
    )
    for text in (
        "multi_intent_latest_focus",
        "delayed_episode_topic_shift",
        "subjective_experience_boundary",
        "time_language_short_interval",
        "repair_after_recent_memory_interference",
        "affective_companion_task_switch",
        "short_term_slot::",
        "residual_one_b_per_round",
        "0.42",
        "0.2688",
        "text_revision_opportunity::negative_feedback::",
    ):
        assert text in joined
    for marker in exp.SECRET_MARKERS:
        assert marker not in joined
    for marker in exp.BAD_ENCODING_MARKERS:
        assert marker not in joined
    for marker in exp.POSITIVE_OVERCLAIM_MARKERS:
        assert marker not in joined
