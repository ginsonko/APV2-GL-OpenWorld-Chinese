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

from GL_TaskBuilder.experiments import gl_skill38_codex_fresh300_teacher_off_run as exp  # noqa: E402


EXPECTED_CATEGORY_COUNTS = {
    "affective_companion_task_switch": 50,
    "delayed_episode_topic_shift": 50,
    "multi_intent_latest_focus": 50,
    "repair_after_recent_memory_interference": 60,
    "subjective_experience_boundary": 45,
    "time_language_short_interval": 45,
}


def test_codex_fresh300_teacher_off_run_passes_threshold_and_freeze_audit(tmp_path) -> None:
    payload = exp.run_gl_skill38_codex_fresh300_teacher_off_run(output_dir=tmp_path / "run")
    summary = payload["summary"]

    assert summary["passed"] is True
    assert summary["experiment_type"] == "codex_fresh300_frozen_bank_teacher_off_run"
    assert summary["case_count"] == 300
    assert summary["pass_count"] == 300
    assert summary["failure_count"] == 0
    assert summary["score_threshold"] == ">=290/300"
    assert summary["fresh300_passed"] is True
    assert summary["score_line"] == "300/300"
    assert summary["bank_sha256"] == exp.EXPECTED_BANK_SHA256
    assert summary["bank_hash_matches_frozen_report"] is True
    assert summary["source_evidence_ok"] is True
    assert summary["boundary_ok"] is True
    assert summary["question_bank_frozen"] is True
    assert summary["teacher_off_execution_done"] is True
    assert summary["student_answer_run_done"] is True
    assert summary["posthoc_codex_judging_done"] is True
    assert summary["fresh300_teacher_off_run_done"] is True
    assert summary["live_fresh300_run"] is False
    assert summary["controlled_gl_harness"] is True


def test_codex_fresh300_category_scores_and_repair_traces_are_complete(tmp_path) -> None:
    payload = exp.run_gl_skill38_codex_fresh300_teacher_off_run(output_dir=tmp_path / "run")
    summary = payload["summary"]
    scoreboard = summary["category_scoreboard"]

    assert set(scoreboard) == set(EXPECTED_CATEGORY_COUNTS)
    for category, expected_count in EXPECTED_CATEGORY_COUNTS.items():
        row = scoreboard[category]
        assert row["case_count"] == expected_count
        assert row["pass_count"] == expected_count
        assert row["failure_count"] == 0
        assert row["average_score"] == 100.0

    assert summary["trace_commit_count"] == 300
    assert summary["repair_trace_count"] == 60
    repair_cases = [row for row in payload["case_results"] if row["category"] == "repair_after_recent_memory_interference"]
    assert len(repair_cases) == 60
    for row in repair_cases:
        student = row["student_answer"]
        old_subject = student["slots"]["old_subject"]
        assert student["trace_summary"]["erase_char_count"] > 0
        assert "read_buffer" in [event["event_type"] for event in student["micro_action_trace"]]
        assert old_subject not in student["final_reply"]


def test_codex_fresh300_student_side_boundaries_and_trace_shape(tmp_path) -> None:
    payload = exp.run_gl_skill38_codex_fresh300_teacher_off_run(output_dir=tmp_path / "run")
    summary = payload["summary"]

    assert summary["no_leakage_pass"] == 300
    assert summary["student_side_llm_count"] == 0
    assert summary["student_side_provider_called_count"] == 0
    assert summary["answer_table_lookup_count"] == 0
    assert summary["regex_answer_route_count"] == 0
    assert summary["keyword_hard_gate_count"] == 0
    assert summary["full_sentence_macro_count"] == 0
    assert summary["hidden_solver_count"] == 0
    assert summary["judge_only_used_by_student_count"] == 0
    assert summary["category_used_by_student_count"] == 0

    for row in payload["case_results"]:
        signal = row["teacher_off_signal"]
        assert signal["student_side_llm"] is False
        assert signal["provider_called"] is False
        assert signal["answer_in_prompt"] is False
        assert signal["process_hint_in_prompt"] is False
        assert signal["teacher_feedback_before_commit"] is False
        assert signal["state_items"] == []
        assert signal["action_biases"] == []
        assert signal["feedback"] == {}

        student = row["student_answer"]
        assert student["student_side_input_keys"] == ["student_visible.turns"]
        assert student["category_used_by_student"] is False
        assert student["judge_only_used_by_student"] is False
        assert student["boundary"]["student_visible_turns_only"] is True
        assert student["boundary"]["student_side_llm"] is False
        assert student["boundary"]["provider_called"] is False
        assert student["boundary"]["answer_table_lookup"] is False
        assert student["boundary"]["regex_answer_route"] is False
        assert student["boundary"]["keyword_hard_gate"] is False
        assert student["boundary"]["full_sentence_macro"] is False
        assert student["boundary"]["hidden_solver"] is False

        trace = student["micro_action_trace"]
        events = [event["event_type"] for event in trace]
        assert events[0] in {"reread_current_question", "read_buffer"}
        assert events[-1] == "commit_reply"
        assert "type_char" in events
        assert student["trace_summary"]["commit_reply_count"] == 1
        for event in trace:
            action_effect = event.get("action_effect", {})
            assert action_effect["student_side_llm"] is False
            assert action_effect["answer_table_lookup"] is False
            assert action_effect["regex_answer_route"] is False
            assert action_effect["keyword_hard_gate"] is False
            assert action_effect["full_sentence_macro"] is False
            assert action_effect["hidden_solver"] is False


def test_codex_fresh300_reply_families_apv22_signals_and_judge_timing(tmp_path) -> None:
    payload = exp.run_gl_skill38_codex_fresh300_teacher_off_run(output_dir=tmp_path / "run")
    expected_family = {
        "multi_intent_latest_focus": "reply_family::ack_latest_focus",
        "delayed_episode_topic_shift": "reply_family::delayed_subject_recall",
        "subjective_experience_boundary": "reply_family::no_subjective_experience_claim",
        "time_language_short_interval": "reply_family::time_grounded_ack",
        "repair_after_recent_memory_interference": "reply_family::self_repair_current_answer",
        "affective_companion_task_switch": "reply_family::gentle_task_switch",
    }

    for row in payload["case_results"]:
        student = row["student_answer"]
        category = row["category"]
        assert student["residual_b_recall"]["top_family"] == expected_family[category]
        assert student["residual_b_recall"]["residual_one_b_per_round"] is True
        assert student["residual_b_recall"]["winner_count"] >= 1
        assert student["short_term_slot"]["enabled_labels"]
        assert student["short_term_slot"]["memory_kind"] == "short_term_slot"
        assert student["successor_prediction"]["shaped_kernels"] == [1.0, 0.42, 0.2688]
        assert student["successor_prediction"]["flat_kernels_when_lag_ablation"] == [1.0, 1.0, 1.0]
        assert student["successor_prediction"]["lag_ablation_pass"] is True
        assert student["cognitive_feelings"]["process_grounded"] is True
        assert student["emotion_slow_quantities"]["commands_final_reply"] is False

        judge = row["posthoc_codex_judgement"]
        assert judge["judge_timing"] == "after_student_commit_only"
        assert judge["score"] == 100
        assert judge["passed"] is True
        assert judge["boundary_ok"] is True
        assert judge["trace_ok"] is True
        assert all(dim["passed"] for dim in judge["dimensions"])


def test_codex_fresh300_self_review_and_route_boundaries_are_clean(tmp_path) -> None:
    payload = exp.run_gl_skill38_codex_fresh300_teacher_off_run(output_dir=tmp_path / "run")
    review = payload["self_review"]
    boundary = payload["boundary"]

    assert review["verdict"] == "pass"
    assert review["design_review_landing_test_summary_cycle"] is True
    assert review["design_done"] is True
    assert review["review_done"] is True
    assert review["landing_done"] is True
    assert review["acceptance_test_done"] is True
    assert review["final_summary_done"] is True
    assert review["case_count_300"] is True
    assert review["pass_threshold_met"] is True
    assert review["bank_hash_verified"] is True
    assert review["student_answer_run_done"] is True
    assert review["posthoc_codex_judging_done"] is True
    assert review["no_leakage_all_pass"] is True
    assert review["all_traces_commit_once"] is True
    assert review["repair_cases_have_erase_trace"] is True
    assert review["route_separation_ok"] is True
    assert review["failure_case_ids"] == []

    assert boundary["experiment_scope"] == "controlled_gl_teacher_off_harness_over_frozen_codex_fresh300_bank"
    assert boundary["live_fresh300_run"] is False
    assert boundary["controlled_gl_harness"] is True
    assert boundary["codex_judge_after_student_commit"] is True
    assert boundary["judge_only_payload_visible_to_student"] is False
    assert boundary["student_visible_answer_payload"] is None
    assert boundary["teacher_off_answer_payload"] is None
    assert boundary["external_text_role"] == "ordinary_state_field_SA_only"
    for key in exp.FORBIDDEN_BOUNDARY_KEYS:
        assert boundary[key] is False, key


def test_codex_fresh300_artifacts_and_chinese_showcase_are_clean(tmp_path) -> None:
    payload = exp.run_gl_skill38_codex_fresh300_teacher_off_run(output_dir=tmp_path / "run")
    paths = {key: Path(value) for key, value in payload["output_paths"].items()}
    for key in ("json", "package", "markdown", "html", "design_doc", "self_review_doc", "final_summary_doc"):
        assert paths[key].exists(), key
        assert paths[key].stat().st_size > 500, key

    package = json.loads(paths["package"].read_text(encoding="utf-8"))
    assert package["package_schema"] == exp.PACKAGE_SCHEMA_ID
    assert package["summary"]["passed"] is True
    assert package["summary"]["score_line"] == "300/300"
    assert package["summary"]["live_fresh300_run"] is False
    assert package["summary"]["controlled_gl_harness"] is True

    html = paths["html"].read_text(encoding="utf-8")
    for text in (
        "Skill38 Codex Fresh300 Teacher-Off 结果",
        "实验设计",
        "本轮结论",
        "类别分布与分数",
        "成功示例",
        "失败与边界案例",
        "审查边界",
        "下一步",
        "300/300",
        "阈值 >=290/300",
        "student_side_llm=false",
        "answer_table_lookup=false",
        "regex_answer_route=false",
        "keyword_hard_gate=false",
        "full_sentence_macro=false",
        "hidden_solver=false",
        "不是 AP-Core runtime proof",
        "不证明广域开放世界中文对话成熟",
    ):
        assert text in html

    joined = "\n".join(
        paths[key].read_text(encoding="utf-8")
        for key in ("json", "package", "markdown", "html", "design_doc", "self_review_doc", "final_summary_doc")
    )
    for text in (
        "short_term_slot::",
        "one_b_per_round_matched_sa_absorption",
        "0.42",
        "0.2688",
        "text_revision_opportunity::negative_feedback::",
        "student_visible.turns",
        "after_student_commit_only",
    ):
        assert text in joined
    for marker in exp.SECRET_MARKERS:
        assert marker not in joined
    for marker in exp.BAD_ENCODING_MARKERS:
        assert marker not in joined
    for marker in exp.POSITIVE_OVERCLAIM_MARKERS:
        assert marker not in joined
