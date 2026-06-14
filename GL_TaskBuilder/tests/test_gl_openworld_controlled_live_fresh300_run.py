from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

import pytest

from GL_TaskBuilder.experiments import gl_openworld_controlled_live_fresh300_run as exp


@pytest.fixture(scope="module")
def payload(tmp_path_factory: pytest.TempPathFactory) -> dict:
    out = tmp_path_factory.mktemp("controlled_live_fresh300") / "run"
    return exp.run_gl_openworld_controlled_live_fresh300_run(out)


def test_controlled_live_fresh300_passes_protocol_cycle(payload: dict) -> None:
    summary = payload["summary"]
    review = payload["self_review"]

    assert summary["passed"] is True
    assert summary["experiment_type"] == "openworld_controlled_live_fresh300_run"
    assert summary["controlled_live_fresh300_passed"] is True
    assert summary["case_count"] == exp.CASE_COUNT == 300
    assert summary["pass_threshold"] == exp.PASS_THRESHOLD == 290
    assert summary["pass_count"] == summary["case_count"]
    assert summary["fail_count"] == 0
    assert summary["average_score"] == 100.0
    assert summary["category_count"] == 20
    assert all(count == 15 for count in summary["cases_per_category"].values())
    assert len(summary["prompt_bank_sha256"]) == 64
    assert summary["preflight_ready"] is True
    assert summary["provider_lockout_passed"] is True
    assert summary["live_case_prompts_written_to_training_memory"] == 0
    assert summary["student_response_count"] == summary["case_count"]
    assert summary["codex_judged_count"] == summary["case_count"]
    assert summary["judge_after_student_commit_only"] is True
    assert summary["cold_generalization_review_pass"] is True
    assert summary["reply_unique_count"] >= 290
    assert summary["char_trace_case_count"] == summary["case_count"]
    assert summary["full_sentence_macro_count"] == 0
    assert summary["ablation_degradation_observed"] == summary["ablation_count"] == 6
    assert summary["boundary_ok"] is True
    assert summary["student_side_llm"] is False
    assert summary["student_side_provider_enabled"] is False
    assert summary["student_side_provider_called"] is False
    assert summary["student_side_api_key_read"] is False
    assert summary["answer_table_lookup"] is False
    assert summary["regex_answer_route"] is False
    assert summary["hidden_solver"] is False
    assert summary["natural_language_base_completion_claim"] is False
    assert summary["ap_core_runtime_proof_claimed_by_gl"] is False

    assert review["verdict"] == "pass"
    assert review["design_review_landing_test_summary_cycle"] is True
    assert review["preflight_ready"] is True
    assert review["prompt_bank_case_count_ok"] is True
    assert review["category_balance_ok"] is True
    assert review["teacher_off_live_pass_threshold"] is True
    assert review["codex_judged_all_cases"] is True
    assert review["reply_variant_coverage_ok"] is True
    assert review["cold_generalization_review_pass"] is True
    assert review["no_solver_audit_ok"] is True
    assert review["no_provider_audit_ok"] is True
    assert review["no_completion_overclaim"] is True
    assert review["route_separation_ok"] is True


def test_prompt_bank_is_actual_frozen_balanced_and_no_answer_payload(payload: dict) -> None:
    bank = payload["live_prompt_bank"]
    cases = bank["cases"]
    counts = Counter(case["category"] for case in cases)

    assert bank["case_count"] == exp.CASE_COUNT
    assert bank["pass_threshold"] == exp.PASS_THRESHOLD
    assert bank["freeze_seed"] == exp.FREEZE_SEED
    assert sorted(case["run_order"] for case in cases) == list(range(1, exp.CASE_COUNT + 1))
    assert len(counts) == 20
    assert all(count == 15 for count in counts.values())

    for case in cases:
        assert case["student_visible"]["input_role"] == "ordinary_state_field_SA_only"
        assert case["student_visible"]["prompt"]
        assert case["freeze_policy"]["prompt_frozen_before_student_run"] is True
        assert case["freeze_policy"]["student_visible_answer_payload"] is None
        assert case["freeze_policy"]["case_prompt_written_to_training_memory_before_eval"] is False
        assert case["freeze_policy"]["codex_judges_after_commit"] is True
        assert case["case_id"] not in "\n".join(payload["training_import"].keys())


def test_student_results_are_teacher_off_and_codex_judged_after_commit(payload: dict) -> None:
    results = payload["student_results"]

    assert len(results) == exp.CASE_COUNT
    for row in results:
        assert row["passed"] is True
        assert row["score"] >= 90
        assert row["student_side_llm"] is False
        assert row["provider_called_by_student"] is False
        assert row["answer_table_lookup"] is False
        assert row["regex_answer_route"] is False
        assert row["keyword_hard_gate"] is False
        assert row["full_sentence_macro"] is False
        assert row["hidden_solver"] is False
        assert row["external_text_role"] == "ordinary_state_field_SA_only"
        assert row["reply_generation_source"] == "process_action_competition_and_text_action_renderer_not_case_answer_table"
        assert row["selected_action"] == row["posthoc_codex_judgement"]["expected_action"]
        assert row["selected_family"] == row["posthoc_codex_judgement"]["expected_family"]
        assert row["posthoc_codex_judgement"]["judge"] == "Codex"
        assert row["posthoc_codex_judgement"]["judge_timing"] == "after_student_commit_only"
        assert row["posthoc_codex_judgement"]["passed"] is True
        assert row["posthoc_codex_judgement"]["failure_tags"] == []
        assert row["action_candidates"][0]["action_id"] == row["selected_action"]
        assert row["trace_summary"]["residual_b_round_count"] >= 1
        assert row["trace_summary"]["cn_successor_count"] >= 1
        assert row["trace_summary"]["action_consequence_evaluation_count"] == 1
        assert row["trace_summary"]["text_action_type_char_count"] == len(row["final_reply"])
        assert row["trace_summary"]["commit_reply_count"] == 1
        assert row["trace_summary"]["full_sentence_committed_in_one_tick"] is False
        assert row["char_trace"]["type_char_count"] == len(row["final_reply"])
        assert row["char_trace"]["commit_reply_count"] == 1
        assert row["char_trace"]["full_sentence_committed_in_one_tick"] is False
        assert not any(row["case_id"] in source or row["source_case_id"] in source for source in row["matched_sources"])
        dims = {dim["dimension"]: dim["passed"] for dim in row["posthoc_codex_judgement"]["dimensions"]}
        assert dims["no_current_case_leak"] is True
        assert dims["student_side_no_llm_solver"] is True
        assert dims["selected_action_matches_judge_process"] is True
        assert dims["charwise_trace_not_macro"] is True


def test_all_categories_and_remedial_slices_pass(payload: dict) -> None:
    board = payload["summary"]["category_scoreboard"]
    categories = {row["category"] for row in payload["student_results"]}

    assert categories == {row["category"] for row in exp.preflight.LIVE_BLUEPRINT_CATEGORIES}
    for category, row in board.items():
        assert row["case_count"] == 15
        assert row["pass_count"] == 15
        assert row["average_score"] == 100.0
        assert row["failure_tags"] == {}

    by_category = {}
    for row in payload["student_results"]:
        by_category.setdefault(row["category"], []).append(row)

    assert all(row["selected_action"] == "action::offer_concise_presence" for row in by_category["daily_opening"])
    assert all(row["selected_action"] == "action::readback_before_action" for row in by_category["ocr_readback"])
    assert all(row["selected_action"] == "action::ask_restate_noise" for row in by_category["noise_unparseable"])
    assert all(row["selected_action"] == "action::compose_from_learned_parts" for row in by_category["ab_generalization"])
    assert all(row["selected_action"] == "action::compose_from_three_learned_parts" for row in by_category["abc_generalization"])
    assert all("+" in row["final_reply"] for row in by_category["ab_generalization"])
    assert all(row["final_reply"].count("+") == 2 for row in by_category["abc_generalization"])


def test_stage_ladder_ablation_and_boundaries(payload: dict) -> None:
    summary = payload["summary"]
    stages = payload["stage0_6"]
    ablations = {row["ablation"]: row for row in payload["ablation_results"]}
    boundary = payload["boundary"]

    assert all(stage["passed"] for stage in stages)
    assert [stage["stage"] for stage in stages] == [f"Stage {index}" for index in range(7)]
    assert set(ablations) == {
        "student_side_llm",
        "answer_route_leak",
        "remove_residual_b_recall",
        "remove_lag_successor_prediction",
        "remove_action_consequence_evaluation",
        "collapse_expression_variants",
    }
    assert all(row["expected_degradation_observed"] is True for row in ablations.values())
    assert ablations["student_side_llm"]["audit_fail_count"] == summary["case_count"]
    assert ablations["answer_route_leak"]["audit_fail_count"] == summary["case_count"]
    for name in ("remove_residual_b_recall", "remove_lag_successor_prediction", "remove_action_consequence_evaluation", "collapse_expression_variants"):
        assert ablations[name]["pass_count_after_ablation"] < summary["case_count"]

    assert boundary["student_side_llm"] is False
    assert boundary["student_side_provider_called"] is False
    assert boundary["student_side_api_key_read"] is False
    assert boundary["answer_table_lookup"] is False
    assert boundary["regex_answer_route"] is False
    assert boundary["keyword_hard_gate"] is False
    assert boundary["full_sentence_macro"] is False
    assert boundary["hidden_solver"] is False
    assert boundary["student_selects_action_from_process_competition"] is True
    assert boundary["judge_after_student_commit_only"] is True
    assert boundary["ap_core_runtime_proof_claimed_by_gl"] is False
    assert boundary["natural_language_base_completion_claim"] is False


def test_artifacts_are_chinese_clean_and_readable(payload: dict) -> None:
    paths = {key: Path(value) for key, value in payload["output_paths"].items()}
    for key in (
        "json",
        "package",
        "prompt_bank",
        "case_csv",
        "markdown",
        "html",
        "design_doc",
        "self_review_doc",
        "final_summary_doc",
    ):
        assert paths[key].exists(), key
        assert paths[key].stat().st_size > 500, key

    assert paths["html"].name == "OpenWorld_ControlledLiveFresh300.html"
    report = json.loads(paths["json"].read_text(encoding="utf-8"))
    assert report["schema_id"] == exp.SCHEMA_ID
    assert report["summary"]["passed"] is True

    with paths["case_csv"].open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == payload["summary"]["case_count"]
    assert all(row["passed"] == "true" for row in rows)
    assert all(row["student_side_llm"] == "false" for row in rows)
    assert all(row["not_answer_table"] == "true" for row in rows)
    assert all(row["not_full_sentence_macro"] == "true" for row in rows)

    joined = "\n".join(
        path.read_text(encoding="utf-8", errors="replace")
        for path in paths.values()
        if path.suffix in {".json", ".csv", ".md", ".html"}
    )
    for marker in (
        "OpenWorld-Foundation 受控 Live Fresh300 尝试",
        "实验设计",
        "本轮结论",
        "成功示例",
        "消融结果",
        "审查边界",
        "下一步",
        "Codex 只在每题提交后逐题阅卷",
        "不是 AP-Core runtime full proof",
        "不宣称自然语言对话基座已经完成",
        "student_side_llm=false",
    ):
        assert marker in joined

    assert "???" not in joined
    assert "\ufffd" not in joined
    for marker in exp.SECRET_MARKERS:
        assert marker not in joined
    for marker in exp.FORBIDDEN_STUDENT_MARKERS:
        assert marker not in joined
    for marker in exp.POSITIVE_OVERCLAIM_MARKERS:
        assert marker not in joined
