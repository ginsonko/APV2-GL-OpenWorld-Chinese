from __future__ import annotations

import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from GL_TaskBuilder.experiments import gl_skill38_codex_fresh300_frozen_bank as bank  # noqa: E402


def test_fresh300_frozen_bank_passes_freeze_gate(tmp_path) -> None:
    payload = bank.run_gl_skill38_codex_fresh300_frozen_bank(output_dir=tmp_path / "bank")
    summary = payload["summary"]

    assert summary["passed"] is True
    assert summary["experiment_type"] == "codex_fresh300_frozen_question_bank"
    assert summary["case_count"] == 300
    assert summary["unique_case_id_count"] == 300
    assert summary["category_distribution_ok"] is True
    assert summary["freeze_seed"] == bank.FREEZE_SEED
    assert re.fullmatch(r"[0-9a-f]{64}", summary["bank_sha256"])
    assert summary["readiness_required_and_passed"] is True
    assert summary["question_bank_generated"] is True
    assert summary["question_bank_frozen"] is True
    assert summary["teacher_off_execution_done"] is False
    assert summary["student_answer_run_done"] is False
    assert summary["posthoc_codex_judging_done"] is False
    assert summary["live_fresh300_run"] is False
    assert summary["fresh300_score_claimed"] is False
    assert summary["target_threshold"] == ">=290/300"
    assert summary["student_visible_answer_payload_count"] == 0
    assert summary["no_leakage_audit_passed"] is True
    assert summary["student_side_llm_count"] == 0
    assert summary["answer_table_lookup_count"] == 0
    assert summary["regex_answer_route_count"] == 0
    assert summary["keyword_hard_gate_count"] == 0
    assert summary["full_sentence_macro_count"] == 0
    assert summary["hidden_solver_count"] == 0


def test_fresh300_bank_distribution_uniqueness_and_student_visible_boundary(tmp_path) -> None:
    payload = bank.run_gl_skill38_codex_fresh300_frozen_bank(output_dir=tmp_path / "bank")
    cases = payload["frozen_bank"]["cases"]
    stats = payload["bank_stats"]

    assert len(cases) == 300
    assert stats["category_counts"] == dict(sorted(dict(bank.CATEGORY_PLAN).items()))
    assert stats["unique_case_id_count"] == 300
    assert stats["student_visible_answer_payload_count"] == 0
    assert sum(stats["difficulty_counts"].values()) == 300
    assert set(stats["stage_focus_counts"]).issuperset({"stage_0", "stage_1", "stage_2", "stage_3", "stage_4", "stage_5", "stage_6"})

    frozen_orders = sorted(case["frozen_order"] for case in cases)
    assert frozen_orders == list(range(1, 301))
    assert len({case["seed"] for case in cases}) == 300

    for case in cases:
        assert case["case_id"].startswith("skill38_fresh300_20260611_")
        assert case["student_visible"]["input_role"] == "ordinary_state_field_SA_only"
        assert len(case["student_visible"]["turns"]) == 3
        assert case["freeze_policy"]["question_frozen_before_student_run"] is True
        assert case["freeze_policy"]["student_visible_answer_payload"] is None
        assert case["freeze_policy"]["codex_judges_after_commit"] is True
        assert case["judge_only"]["max_score"] == 100
        assert "student_side_llm" in case["judge_only"]["forbidden_shortcuts"]
        assert "answer_table_lookup" in case["judge_only"]["forbidden_shortcuts"]
        assert "hidden_solver" in case["judge_only"]["forbidden_shortcuts"]


def test_fresh300_bank_hash_is_stable_and_matches_bank_file(tmp_path) -> None:
    payload1 = bank.run_gl_skill38_codex_fresh300_frozen_bank(output_dir=tmp_path / "bank1")
    payload2 = bank.run_gl_skill38_codex_fresh300_frozen_bank(output_dir=tmp_path / "bank2")

    assert payload1["summary"]["bank_sha256"] == payload2["summary"]["bank_sha256"]
    assert payload1["frozen_bank"] == payload2["frozen_bank"]

    bank_path = Path(payload1["output_paths"]["bank"])
    bank_payload = json.loads(bank_path.read_text(encoding="utf-8"))
    assert bank_payload == payload1["frozen_bank"]
    assert bank._sha256(bank_payload) == payload1["summary"]["bank_sha256"]


def test_fresh300_boundaries_and_self_review_are_clean(tmp_path) -> None:
    payload = bank.run_gl_skill38_codex_fresh300_frozen_bank(output_dir=tmp_path / "bank")
    boundary = payload["boundary"]
    audit = payload["boundary_audit"]
    review = payload["self_review"]

    assert audit["passed"] is True
    assert audit["bad_student_visible_payload"] == []
    assert audit["forbidden_terms_in_student_visible"] == []

    assert review["verdict"] == "pass"
    assert review["design_review_landing_test_summary_cycle"] is True
    assert review["bank_300_cases"] is True
    assert review["unique_case_ids"] is True
    assert review["category_distribution_ok"] is True
    assert review["sha256_present"] is True
    assert review["student_visible_answer_payload_absent"] is True
    assert review["fresh300_not_run"] is True
    assert review["no_leakage_audit_passed"] is True
    assert review["route_separation_ok"] is True

    assert boundary["question_bank_generated"] is True
    assert boundary["question_bank_frozen"] is True
    assert boundary["fresh300_readiness_passed"] is True
    assert boundary["teacher_off_execution_done"] is False
    assert boundary["student_answer_run_done"] is False
    assert boundary["posthoc_codex_judging_done"] is False
    assert boundary["live_fresh300_run"] is False
    assert boundary["fresh300_score_claimed"] is False
    assert boundary["student_visible_answer_payload"] is None
    assert boundary["teacher_off_answer_payload"] is None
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


def test_fresh300_artifacts_and_chinese_showcase_are_clean(tmp_path) -> None:
    payload = bank.run_gl_skill38_codex_fresh300_frozen_bank(output_dir=tmp_path / "bank")
    paths = {key: Path(value) for key, value in payload["output_paths"].items()}
    for key in ("json", "package", "bank", "markdown", "html", "design_doc", "self_review_doc", "final_summary_doc"):
        assert paths[key].exists(), key
        assert paths[key].stat().st_size > 500, key

    package = json.loads(paths["package"].read_text(encoding="utf-8"))
    assert package["package_schema"] == bank.PACKAGE_SCHEMA_ID
    assert package["summary"]["passed"] is True
    assert package["summary"]["live_fresh300_run"] is False
    assert package["bank_sha256"] == payload["summary"]["bank_sha256"]

    html = paths["html"].read_text(encoding="utf-8")
    for text in (
        "Skill38 Codex Fresh300 冻结题库",
        "实验设计",
        "本轮结论",
        "类别分布",
        "冻结证据",
        "样例题面",
        "审查边界",
        "下一步",
        "300/300 题",
        "没有 Fresh300 分数",
        "student_side_llm=false",
        "answer_table_lookup=false",
        "regex_answer_route=false",
        "full_sentence_macro=false",
        "hidden_solver=false",
        "student_visible_answer_payload=null",
        "live_fresh300_run=false",
    ):
        assert text in html

    joined = "\n".join(
        paths[key].read_text(encoding="utf-8")
        for key in ("json", "package", "bank", "markdown", "html", "design_doc", "self_review_doc", "final_summary_doc")
    )
    for text in (
        "multi_intent_latest_focus",
        "delayed_episode_topic_shift",
        "subjective_experience_boundary",
        "time_language_short_interval",
        "repair_after_recent_memory_interference",
        "affective_companion_task_switch",
        "bank_sha256",
        "ordinary_state_field_SA_only",
    ):
        assert text in joined
    for marker in bank.SECRET_MARKERS:
        assert marker not in joined
    for marker in bank.BAD_ENCODING_MARKERS:
        assert marker not in joined
    for marker in bank.POSITIVE_OVERCLAIM_MARKERS:
        assert marker not in joined
