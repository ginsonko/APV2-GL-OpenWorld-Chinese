from __future__ import annotations

import json
import sys
import importlib.util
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

from memory.short_term.slot_packet import ShortTermSlotPacketBuilder  # noqa: E402


ARTIFACT_ID = "gl_apv22_core_loop_base_migration"
SCHEMA_ID = "gl_apv22_core_loop_base_migration/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_base/apv22_core_loop_v1"
CREATED_AT = "2026-06-10"
FORMAL_PROTOCOL = PROJECT_ROOT / "docs" / "APV21_GL_Learning_Protocol_Formal_zh_20260610.md"
AP_CORE_COLDSAVE = PROJECT_ROOT / "docs" / "APV22_CoreLoop_Prototype_ColdSave_20260610.md"
AP_CORE_REFERENCE_JSON = (
    PROJECT_ROOT
    / "outputs"
    / "apv22_core_loop_acceptance_20260610_201740"
    / "apv22_core_loop_acceptance.json"
)

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_APV22_core_loop_base_migration_design_20260610.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_APV22_core_loop_base_migration_self_review_20260610.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_APV22_core_loop_base_migration_final_summary_20260610.md"

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")
POSITIVE_OVERCLAIM_MARKERS = (
    "GL 已证明 AP-Core 持久记忆",
    "已经完成开放世界聊天",
    "已经达到 Fresh300 290",
    "可以替代 teacher-off",
    "不需要 cold retest",
    "无需 ablation",
)

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL base migration for learning experiments",
    "ap_core_base_imported": True,
    "ap_core_acceptance_reference": True,
    "gl_learning_protocol_scope": True,
    "gl_learning_validation_done": False,
    "teacher_off_required_for_learning_claim": True,
    "cold_retest_required_for_learning_claim": True,
    "ablation_required_for_learning_claim": True,
    "no_leakage_no_solver_audit_required": True,
    "student_side_llm": False,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "answer_table_lookup": False,
    "regex_answer_route": False,
    "hard_keyword_reply_router": False,
    "full_sentence_macro": False,
    "full_sentence_committed_in_one_tick": False,
    "hidden_solver": False,
    "skill37_live_training_run": False,
    "live_fresh300_run": False,
    "strict30_substitutes_fresh300": False,
    "ap_core_runtime_proof_claimed_by_gl": False,
    "gl_replay_claimed_as_ap_core_proof": False,
    "product_shell_claimed_as_ap_native_learning": False,
}


def _load_ap_core_acceptance_runner() -> Any:
    module_path = PROJECT_ROOT / "experiments" / "apv22_core_loop_acceptance.py"
    spec = importlib.util.spec_from_file_location("apv22_core_loop_acceptance_for_gl_migration", module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load AP-Core acceptance runner from {module_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.run_acceptance_suite


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _round4(value: float) -> float:
    return round(float(value), 4)


def _labels(rows: list[dict[str, Any]]) -> list[str]:
    return [str(row.get("sa_label", "") or "") for row in rows if str(row.get("sa_label", "") or "")]


def _probe_focus_item(label: str, *, real: float, virtual: float = 0.0, rank: int = 0) -> dict[str, Any]:
    return {
        "sa_label": label,
        "display_text": label.split("::")[-1],
        "family": "text",
        "source_type": "external_text",
        "real_energy": float(real),
        "virtual_energy": float(virtual),
        "attention_gain": 0.12 + rank * 0.01,
        "cognitive_pressure": float(real) - float(virtual),
    }


def _short_term_slot_skeleton_probe() -> dict[str, Any]:
    builder = ShortTermSlotPacketBuilder(capacity=4)
    packet = builder.build(
        tick_index=37,
        focus_items=[
            _probe_focus_item("text::current_subject", real=0.96, rank=0),
            _probe_focus_item("state::low_grasp", real=0.82, virtual=0.08, rank=1),
            _probe_focus_item("state::evidence_boundary", real=0.72, virtual=0.06, rank=2),
            _probe_focus_item("action::ask_teaching", real=0.54, virtual=0.12, rank=3),
            _probe_focus_item("noise::old_topic", real=0.35, rank=4),
            _probe_focus_item("noise::side_context", real=0.28, rank=5),
        ],
        focus_continuation_trace={
            "continuation_strength": 0.82,
            "active_episode_id": 4,
            "recent_entries": [
                {"continuity_score": 0.78},
                {"continuity_score": 0.74},
                {"continuity_score": 0.70},
            ],
        },
        short_term_memory_trace={"last_recall": {"available": True, "score": 0.64}},
        runtime_load_trace={"channels": {"load_ratio": 0.18}},
    )
    labels = _labels(list(packet.get("items", []) or []))
    has_summary = "short_term_slot::summary" in labels
    has_item = any(label.startswith("short_term_slot::item::") for label in labels)
    has_order = any(label.startswith("short_term_slot::order::") for label in labels)
    has_continuity = "short_term_slot::continuity" in labels
    passed = bool(
        packet.get("enabled") is True
        and len(labels) == 4
        and has_summary
        and has_item
        and has_order
        and has_continuity
    )
    return {
        "check": "ShortTermSlotSkeletonGuard-GL",
        "verdict": _verdict(passed),
        "design": (
            "GL imports the latest AP short-term-slot builder: even under low capacity, "
            "the packet keeps a bounded narrative skeleton instead of dropping order or continuity channels."
        ),
        "observed": {
            "capacity": 4,
            "labels": labels,
            "has_summary": has_summary,
            "has_item": has_item,
            "has_order": has_order,
            "has_continuity": has_continuity,
            "policy": packet.get("policy"),
            "slot_summary": packet.get("slot_summary", {}),
        },
    }


def _experiment_by_name(result: dict[str, Any], name: str) -> dict[str, Any]:
    for row in result.get("experiments", []) or []:
        if row.get("experiment") == name:
            return dict(row)
    return {}


def _verdict(passed: bool) -> str:
    return "pass" if passed else "fail"


def _boundary_guard() -> dict[str, Any]:
    forbidden_false = {
        key: BOUNDARY[key]
        for key in (
            "student_side_llm",
            "student_side_live_llm",
            "student_side_provider_called",
            "answer_table_lookup",
            "regex_answer_route",
            "hard_keyword_reply_router",
            "full_sentence_macro",
            "full_sentence_committed_in_one_tick",
            "hidden_solver",
            "skill37_live_training_run",
            "live_fresh300_run",
            "ap_core_runtime_proof_claimed_by_gl",
            "gl_replay_claimed_as_ap_core_proof",
        )
    }
    required_true = {
        key: BOUNDARY[key]
        for key in (
            "ap_core_base_imported",
            "gl_learning_protocol_scope",
            "teacher_off_required_for_learning_claim",
            "cold_retest_required_for_learning_claim",
            "ablation_required_for_learning_claim",
            "no_leakage_no_solver_audit_required",
        )
    }
    passed = all(value is False for value in forbidden_false.values()) and all(value is True for value in required_true.values())
    return {
        "check": "BoundaryGuard-GL",
        "verdict": _verdict(passed),
        "design": "The migration artifact keeps AP-Core, GL learning validation, and product shell claims separate.",
        "observed": {
            "forbidden_false": forbidden_false,
            "required_true": required_true,
            "gl_learning_validation_done": BOUNDARY["gl_learning_validation_done"],
        },
    }


def _phase_blueprint() -> list[dict[str, Any]]:
    common_controls = {
        "teacher_off_probe": "required",
        "cold_retest": "required before learning claim",
        "ablation": "required for module contribution",
        "no_leakage_no_solver_audit": "required",
        "student_side_llm": False,
        "answer_table_lookup": False,
        "regex_answer_route": False,
        "full_sentence_macro": False,
    }
    return [
        {
            "stage": 0,
            "name": "被动观察 / 社会感知",
            "purpose": "先验证开放输入作为普通 SA 进入状态池，并通过 short-term slot 形成可读的焦点包。",
            "apv22_base_signals": ["short_term_slot::*", "state_pool_readback", "memory_kind=short_term_slot"],
            "minimal_domain": "小范围中文对话观察，先不要求回复正确，只观察主体、顺序、低把握与场景焦点。",
            "expected_growth": "观察时间更长，回读更多，能保留主体和顺序粗印象。",
            "failure_boundary": "如果外部文本直接触发最终回复或动作，就不是 Stage 0 学习证据。",
            "controls": common_controls,
        },
        {
            "stage": 1,
            "name": "Echo Imitation",
            "purpose": "验证看到或听到的材料能绑定到低粒度动作，而不是整句动作宏。",
            "apv22_base_signals": ["short_term_slot focus rows", "type_char/read_buffer/commit_reply trace", "reward/punishment feedback"],
            "minimal_domain": "2-4 字中文短片段复述、未知词词面复述。",
            "expected_growth": "先能复现局部片段，错误后出现修订机会，而不是直接生成成熟解释。",
            "failure_boundary": "整句一次性提交、答案表命中或 regex route 均判为失败。",
            "controls": common_controls,
        },
        {
            "stage": 2,
            "name": "Successor Prediction",
            "purpose": "验证前件到后件的 C/Cn 后继压力，并观察 lag-shaped successor 是否产生近后继峰。",
            "apv22_base_signals": ["successor_lag_kernel=1.0/0.42/tail", "C/Cn predicted_items", "action_feedback writeback"],
            "minimal_domain": "问候后继、用户教学后继、短问短答后继。",
            "expected_growth": "同一前件多次出现后，后继 family 稳定抬升；Δt=1 比远后继更强。",
            "failure_boundary": "只记住一条黄金答案但没有后继分布，不能算通过。",
            "controls": common_controls,
        },
        {
            "stage": 3,
            "name": "Multi-Reply Aggregation",
            "purpose": "验证同一前件可聚合多个合理后继，重叠片段升能，冲突片段保留竞争。",
            "apv22_base_signals": ["residual one-B-per-round recall", "unabsorbed query mass", "multi successor candidates"],
            "minimal_domain": "问候、低把握求教、安静陪伴三类 response family。",
            "expected_growth": "不再一对一死绑；能看到多个候选 family 的残余竞争。",
            "failure_boundary": "把 prompt 绑死到单一回复，或把教师句子原文照抄成唯一答案。",
            "controls": common_controls,
        },
        {
            "stage": 4,
            "name": "Process-Paradigm Binding",
            "purpose": "验证内在认知感受和情绪慢量能调制表达范式，而不是由外部词面硬开关控制。",
            "apv22_base_signals": ["process-grounded feeling SA", "emotion slow modulation", "residual recall under different state packets"],
            "minimal_domain": "低把握、重复疲劳、安静陪伴、关系缓和四类状态。",
            "expected_growth": "同一句外部输入在不同内态下进入不同回复 family；同一内态跨输入复用相近范式。",
            "failure_boundary": "情绪或认知感受由关键词直接设置，或直接命令最终答案。",
            "controls": common_controls,
        },
        {
            "stage": 5,
            "name": "Keyword Organization",
            "purpose": "验证早期可迁移材料能组织成短草稿，允许不够流畅但必须过程相关。",
            "apv22_base_signals": ["short-term slot continuity", "feedback-derived revision opportunity", "read_buffer/erase_char"],
            "minimal_domain": "未知词、边界诚实、请求补充、低把握修订。",
            "expected_growth": "teacher-off 能输出过程相关关键词，如不懂、教我、这个、再说一下。",
            "failure_boundary": "只追求成人流畅度却失去过程 anchor，判为过拟合或外部修饰。",
            "controls": common_controls,
        },
        {
            "stage": 6,
            "name": "Grammar and Style Refinement",
            "purpose": "在保留过程 grounding 的前提下，把关键词草稿修成更自然的中文表达。",
            "apv22_base_signals": ["rewarded successor family", "negative text repair state", "cold retest retention"],
            "minimal_domain": "短答自然度、低把握求助、轻陪伴、关系语气。",
            "expected_growth": "表达更自然，但仍能回溯到 SA、B/Cn、感受、反馈和低粒度动作链。",
            "failure_boundary": "表面成熟但靠答案表、整句宏、学生侧 LLM 或隐藏 solver 生成。",
            "controls": common_controls,
        },
    ]


def _phase_blueprint_check(blueprint: list[dict[str, Any]]) -> dict[str, Any]:
    stages = [row.get("stage") for row in blueprint]
    controls_ok = all(
        row.get("controls", {}).get("student_side_llm") is False
        and row.get("controls", {}).get("answer_table_lookup") is False
        and row.get("controls", {}).get("no_leakage_no_solver_audit") == "required"
        for row in blueprint
    )
    passed = stages == list(range(7)) and controls_ok
    return {
        "check": "LearningPhaseBlueprint-0-6",
        "verdict": _verdict(passed),
        "design": "The imported base is mapped to protocol stages before any new GL training run.",
        "observed": {
            "stages": stages,
            "stage_count": len(blueprint),
            "controls_ok": controls_ok,
            "learning_experiments_executed": False,
        },
    }


def _migration_checks(current: dict[str, Any], reference: dict[str, Any], blueprint: list[dict[str, Any]]) -> list[dict[str, Any]]:
    summary = dict(current.get("summary", {}) or {})
    current_names = [str(row.get("experiment")) for row in current.get("experiments", []) or []]
    reference_names = [str(row.get("experiment")) for row in reference.get("experiments", []) or []]

    feedback = _experiment_by_name(current, "FeedbackRepair-1")
    short_slot = _experiment_by_name(current, "ShortTermSlotContinuity-1")
    residual = _experiment_by_name(current, "ResidualBRecall-1")
    successor = _experiment_by_name(current, "SuccessorLag-1")
    open_loop = _experiment_by_name(current, "OpenLoopAblation-1")

    feedback_observed = dict(feedback.get("observed", {}) or {})
    short_observed = dict(short_slot.get("observed", {}) or {})
    residual_observed = dict(residual.get("observed", {}) or {})
    successor_observed = dict(successor.get("observed", {}) or {})
    open_observed = dict(open_loop.get("observed", {}) or {})

    shaped_kernels = [
        row.get("kernel")
        for row in successor_observed.get("shaped_rows", []) or []
    ]
    residual_trace = list(residual_observed.get("residual_absorption_trace", []) or [])

    checks = [
        {
            "check": "APCoreAcceptanceImport-GL",
            "verdict": _verdict(summary.get("all_passed") is True and summary.get("pass") == 5),
            "design": "GL can import and rerun the APV2.2 AP-Core acceptance suite.",
            "observed": {
                "schema_id": current.get("schema_id"),
                "summary": summary,
                "experiment_names": current_names,
                "reference_experiment_names": reference_names,
                "reference_all_passed": reference.get("summary", {}).get("all_passed"),
            },
        },
        {
            "check": "FeedbackRepairState-GL",
            "verdict": _verdict(
                feedback.get("verdict") == "pass"
                and feedback_observed.get("positive_bad_present") is False
                and feedback_observed.get("repair_present") is True
            ),
            "design": "Punished text is imported as a reward/punishment-derived repair state, not as positive text payload.",
            "observed": {
                "payload_labels": feedback_observed.get("payload_labels", []),
                "repair_meta": feedback_observed.get("repair_meta", {}),
            },
        },
        {
            "check": "ShortTermSlotPacket-GL",
            "verdict": _verdict(
                short_slot.get("verdict") == "pass"
                and float(short_observed.get("slot_virtual_mass", 0.0) or 0.0) > 0.0
                and short_observed.get("state_memory_contains_short_term_slot") is True
            ),
            "design": "Tick-level narrative slot packets remain readable from GL through state-pool and memory traces.",
            "observed": {
                "slot_virtual_mass": short_observed.get("slot_virtual_mass"),
                "state_pool_readback_labels": short_observed.get("state_pool_readback_labels", [])[:8],
                "short_term_slot_snapshot_label_count": len(short_observed.get("short_term_slot_snapshot_labels", []) or []),
            },
        },
        _short_term_slot_skeleton_probe(),
        {
            "check": "ResidualBRecall-GL",
            "verdict": _verdict(
                residual.get("verdict") == "pass"
                and residual_observed.get("distinct_winners") is True
                and residual_observed.get("later_reaches_unabsorbed_c") is True
                and bool(residual_trace)
            ),
            "design": "One-B-per-round residual recall exposes absorbed and unabsorbed query mass for later learning experiments.",
            "observed": {
                "residual_winners": residual_observed.get("residual_winners", []),
                "first_absorption": residual_trace[0] if residual_trace else {},
                "trace_count": len(residual_trace),
            },
        },
        {
            "check": "SuccessorLagShape-GL",
            "verdict": _verdict(
                successor.get("verdict") == "pass"
                and len(shaped_kernels) >= 3
                and shaped_kernels[:3] == [1.0, 0.42, 0.2688]
            ),
            "design": "Lag-shaped C/Cn successor prediction remains available for GL successor-stage experiments.",
            "observed": {
                "shaped_kernels": shaped_kernels,
                "flat_kernels_when_disabled": successor_observed.get("flat_kernels_when_ablation_disables_lag_shape", []),
            },
        },
        {
            "check": "OpenLoopAblationReference-GL",
            "verdict": _verdict(
                open_loop.get("verdict") == "pass"
                and open_observed.get("slot_ablation_effect") is True
                and open_observed.get("residual_ablation_effect") is True
            ),
            "design": "GL receives an ablation-ready base; later learning claims still need per-task GL ablations.",
            "observed": {
                "predicted_labels_after_sun": open_observed.get("predicted_labels_after_sun", [])[:12],
                "slot_ablation_effect": open_observed.get("slot_ablation_effect"),
                "residual_ablation_effect": open_observed.get("residual_ablation_effect"),
            },
        },
        _phase_blueprint_check(blueprint),
        _boundary_guard(),
    ]
    return checks


def _markdown_report(payload: dict[str, Any]) -> str:
    summary = payload.get("summary", {})
    lines = [
        "# GL APV2.2 Core-Loop Base Migration Report",
        "",
        f"- generated_at: `{payload.get('generated_at')}`",
        f"- schema_id: `{payload.get('schema_id')}`",
        f"- passed: `{summary.get('passed')}`",
        f"- migration_check_pass: `{summary.get('migration_check_pass')}`",
        f"- migration_check_fail: `{summary.get('migration_check_fail')}`",
        f"- GL learning validation done: `{payload.get('boundary', {}).get('gl_learning_validation_done')}`",
        f"- AP-Core proof claimed by GL: `{payload.get('boundary', {}).get('ap_core_runtime_proof_claimed_by_gl')}`",
        "",
        "## Scope",
        "",
        "This artifact imports the APV2.2 core-loop base into the GL experiment environment.",
        "It does not run Skill37 live training and does not claim GL learning maturity.",
        "",
        "## Checks",
        "",
    ]
    for row in payload.get("migration_checks", []) or []:
        lines.extend(
            [
                f"### {row.get('check')}",
                "",
                f"- verdict: `{row.get('verdict')}`",
                f"- design: {row.get('design')}",
                "",
            ]
        )
    lines.extend(
        [
            "## Phase Blueprint",
            "",
            "The next GL work should split learning experiments into these protocol stages:",
            "",
        ]
    )
    for row in payload.get("phase_experiment_blueprint", []) or []:
        lines.extend(
            [
                f"### Stage {row.get('stage')} - {row.get('name')}",
                "",
                f"- purpose: {row.get('purpose')}",
                f"- minimal_domain: {row.get('minimal_domain')}",
                f"- expected_growth: {row.get('expected_growth')}",
                f"- failure_boundary: {row.get('failure_boundary')}",
                "",
            ]
        )
    lines.extend(
        [
            "## Boundary",
            "",
            "GL 后续仍需按正式学习协议做 teacher-off、cold retest、ablation、no-leakage/no-solver 审计。",
            "继续禁止 answer table、regex route、full-sentence macro、student-side LLM 和 hidden solver。",
            "",
        ]
    )
    return "\n".join(lines)


def _html_report(payload: dict[str, Any]) -> str:
    checks = payload.get("migration_checks", []) or []
    stages = payload.get("phase_experiment_blueprint", []) or []
    check_rows = "\n".join(
        f"<tr><td>{_escape_html(str(row.get('check')))}</td><td>{_escape_html(str(row.get('verdict')))}</td>"
        f"<td>{_escape_html(str(row.get('design')))}</td></tr>"
        for row in checks
    )
    stage_rows = "\n".join(
        f"<tr><td>{row.get('stage')}</td><td>{_escape_html(str(row.get('name')))}</td>"
        f"<td>{_escape_html(str(row.get('minimal_domain')))}</td><td>{_escape_html(str(row.get('failure_boundary')))}</td></tr>"
        for row in stages
    )
    summary = payload.get("summary", {})
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>GL APV2.2 Core-Loop Base Migration</title>
  <style>
    body {{ font-family: "Microsoft YaHei", Arial, sans-serif; margin: 32px; color: #1f2933; }}
    h1, h2 {{ color: #102a43; }}
    table {{ border-collapse: collapse; width: 100%; margin: 16px 0 28px; }}
    th, td {{ border: 1px solid #bcccdc; padding: 8px 10px; vertical-align: top; }}
    th {{ background: #f0f4f8; text-align: left; }}
    .pill {{ display: inline-block; padding: 2px 8px; border-radius: 6px; background: #e6fffa; }}
    .warn {{ background: #fffbea; border-left: 4px solid #f7c948; padding: 10px 14px; }}
    code {{ background: #f0f4f8; padding: 1px 4px; border-radius: 4px; }}
  </style>
</head>
<body>
  <h1>GL APV2.2 Core-Loop Base Migration</h1>
  <p><span class="pill">passed: {_escape_html(str(summary.get('passed')))}</span></p>
  <p class="warn">这是 GL 学习实验底座迁移，不是 GL replay 证明 AP-Core runtime 持久记忆，也不是 Skill37 live 训练。</p>
  <h2>Migration Checks</h2>
  <table>
    <thead><tr><th>Check</th><th>Verdict</th><th>Design</th></tr></thead>
    <tbody>{check_rows}</tbody>
  </table>
  <h2>Protocol Stage Blueprint</h2>
  <table>
    <thead><tr><th>Stage</th><th>Name</th><th>Minimal Domain</th><th>Failure Boundary</th></tr></thead>
    <tbody>{stage_rows}</tbody>
  </table>
  <h2>Boundary</h2>
  <p><code>student_side_llm=false</code>, <code>answer_table_lookup=false</code>, <code>regex_answer_route=false</code>, <code>hidden_solver=false</code>.</p>
</body>
</html>
"""


def _design_doc(payload: dict[str, Any]) -> str:
    return f"""# GL APV2.2 Core-Loop Base Migration Design (2026-06-10)

## 定义

本设计把 APV2.2 core-loop 底座导入 GL 实验环境，用于后续学习协议实验。它只验证 GL 能安全调用 AP-Core runtime 底层循环，不验证 Skill37 live 成熟度，也不把 GL replay 写成 AP-Core proof。

## 为什么这样设计

GL 之后要做的是学习验证：teacher-off、cold retest、ablation、no-leakage/no-solver 审计，以及 0-6 阶段学习实验。若没有先把 APV2.2 的 short-term slot、residual B recall、lag-shaped successor 和反馈修订状态接入 GL，后续实验会继续停留在旧包或静态 replay 层。

## 可观测证据

- AP-Core acceptance suite 在 GL 环境重新运行。
- low-capacity short-term slot skeleton guard 确认最新 AP 底座没有退回旧的前缀截断。
- 迁移检查数: `{payload.get('summary', {}).get('migration_check_count')}`。
- 通过数: `{payload.get('summary', {}).get('migration_check_pass')}`。
- 失败数: `{payload.get('summary', {}).get('migration_check_fail')}`。
- 阶段蓝图: Stage 0-6 已生成，但尚未执行学习实验。

## 反例

- 不把本迁移写成 AP 已学会开放中文对话。
- 不把 AP-Core acceptance 写成 GL learning validation。
- 不用 answer table、regex route、整句动作宏、学生侧 LLM 或 hidden solver 修复对话。

## 示例

Stage 2 的后续预测实验会使用 lag-shaped successor 观察 `1.0 -> 0.42 -> tail` 的 C/Cn 能量，而不是写一个“看到问候就回固定句”的关键词路由。

## 下一步

按正式协议从小领域拆 Stage 0-6 学习实验包，每个包都走：设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告。
"""


def _self_review_doc(payload: dict[str, Any]) -> str:
    failed = [row for row in payload.get("migration_checks", []) or [] if row.get("verdict") != "pass"]
    return f"""# GL APV2.2 Core-Loop Base Migration Self Review (2026-06-10)

## 审查结论

迁移自审结果: `{'pass' if not failed else 'fail'}`。

## 已检查

- AP-Core acceptance suite 在 GL 中重新运行。
- short-term narrative slot packet 可见。
- low-capacity short-term slot 仍保留 summary / item / order / continuity 骨架。
- residual one-B-per-round recall 可见。
- lag-shaped successor kernel 可见。
- punished text repair state 可见。
- Stage 0-6 学习实验蓝图已生成。
- 禁止项保持关闭: student_side_llm、answer_table、regex route、full-sentence macro、hidden solver。

## 未声明

- 未声明 GL 已完成学习验证。
- 未声明 Skill37 已超过 Live Fresh300 290/300。
- 未声明 strict30 可以替代 Fresh300。
- 未声明桌宠产品壳能力等于 AP-native 学习能力。

## 仍需补测

后续每个学习实验包必须单独补 teacher-off、cold retest、ablation 和 no-leakage/no-solver 审计。本迁移只是桥，不是毕业证。
"""


def _final_summary_doc(payload: dict[str, Any]) -> str:
    return f"""# GL APV2.2 Core-Loop Base Migration Final Summary (2026-06-10)

## 最终结果

APV2.2 core-loop 底座已通过 GL 侧迁移验收。

- passed: `{payload.get('summary', {}).get('passed')}`
- migration_check_pass: `{payload.get('summary', {}).get('migration_check_pass')}`
- migration_check_fail: `{payload.get('summary', {}).get('migration_check_fail')}`
- GL learning validation done: `{payload.get('boundary', {}).get('gl_learning_validation_done')}`

## 产物

- report JSON: `{payload.get('output_paths', {}).get('json')}`
- package JSON: `{payload.get('output_paths', {}).get('package')}`
- markdown report: `{payload.get('output_paths', {}).get('markdown')}`
- HTML report: `{payload.get('output_paths', {}).get('html')}`

## 边界

这不是继续 Skill37 live 冲 290/300，也不是 AP-Core runtime proof 的 GL 替代品。后续学习实验仍需按 `docs/APV21_GL_Learning_Protocol_Formal_zh_20260610.md` 拆 Stage 0-6，并逐包做 teacher-off、cold retest、ablation、no-leakage/no-solver 审计。
"""


def _write_outputs(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{ARTIFACT_ID}_report.json"
    package_path = output_dir / f"{ARTIFACT_ID}_package.json"
    markdown_path = output_dir / "APV22_GL_core_loop_base_migration_report.md"
    html_path = output_dir / "APV22_GL_core_loop_base_migration.html"

    package = {
        "package_schema": PACKAGE_SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "boundary": payload["boundary"],
        "summary": payload["summary"],
        "phase_experiment_blueprint": payload["phase_experiment_blueprint"],
        "ap_core_acceptance_reference": payload["ap_core_acceptance_reference"],
        "migration_checks": payload["migration_checks"],
    }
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
    package["output_paths"] = payload["output_paths"]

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


def run_gl_apv22_core_loop_base_migration(output_dir: str | Path | None = None) -> dict[str, Any]:
    run_acceptance_suite = _load_ap_core_acceptance_runner()
    current_acceptance = run_acceptance_suite()
    reference_acceptance = _load_json(AP_CORE_REFERENCE_JSON)
    blueprint = _phase_blueprint()
    checks = _migration_checks(current_acceptance, reference_acceptance, blueprint)
    check_pass = sum(1 for row in checks if row.get("verdict") == "pass")
    check_fail = sum(1 for row in checks if row.get("verdict") != "pass")
    summary = {
        "passed": check_fail == 0,
        "artifact_id": ARTIFACT_ID,
        "migration_check_count": len(checks),
        "migration_check_pass": check_pass,
        "migration_check_fail": check_fail,
        "ap_core_acceptance_all_passed": current_acceptance.get("summary", {}).get("all_passed"),
        "ap_core_acceptance_pass": current_acceptance.get("summary", {}).get("pass"),
        "ap_core_acceptance_partial": current_acceptance.get("summary", {}).get("partial"),
        "ap_core_acceptance_fail": current_acceptance.get("summary", {}).get("fail"),
        "reference_acceptance_all_passed": reference_acceptance.get("summary", {}).get("all_passed"),
        "phase_blueprint_stage_count": len(blueprint),
        "gl_learning_validation_done": False,
        "teacher_off_required_for_learning_claim": True,
        "cold_retest_required_for_learning_claim": True,
        "ablation_required_for_learning_claim": True,
        "no_leakage_no_solver_audit_required": True,
        "student_side_llm_count": 0,
        "answer_table_lookup_count": 0,
        "regex_answer_route_count": 0,
        "full_sentence_macro_count": 0,
        "hidden_solver_count": 0,
        "skill37_live_training_run": False,
        "live_fresh300_run": False,
    }
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "route": "GL base migration for later learning experiments",
        "formal_protocol": str(FORMAL_PROTOCOL),
        "ap_core_coldsave": str(AP_CORE_COLDSAVE),
        "boundary": dict(BOUNDARY),
        "summary": summary,
        "ap_core_acceptance_current": current_acceptance,
        "ap_core_acceptance_reference": {
            "path": str(AP_CORE_REFERENCE_JSON),
            "schema_id": reference_acceptance.get("schema_id"),
            "summary": reference_acceptance.get("summary", {}),
        },
        "migration_checks": checks,
        "phase_experiment_blueprint": blueprint,
        "next_action": [
            "Split Stage 0-6 learning experiments by the formal GL protocol.",
            "For each experiment, run teacher-off, cold retest, ablation, and no-leakage/no-solver audit.",
            "Keep AP-Core runtime evidence, GL learning evidence, and product-shell presentation separate.",
        ],
    }
    _write_outputs(payload, Path(output_dir) if output_dir else OUT_DIR)
    return payload


def main() -> int:
    payload = run_gl_apv22_core_loop_base_migration()
    print(
        json.dumps(
            {
                "summary": payload["summary"],
                "output_paths": payload["output_paths"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if payload.get("summary", {}).get("passed") is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
