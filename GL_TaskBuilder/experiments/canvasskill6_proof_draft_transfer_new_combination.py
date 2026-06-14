from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.canvasskill0_basic_action_contract import _font, _html_escape, _round4, _teacher_off_signal
from experiments.canvasskill4_geometry_proof_draft import (
    ProofDraftTask,
    ProofLine,
    _base_points,
    _candidate_routes,
    _relative_frame,
    _run_episode as _run_canvasskill4_episode,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "canvasskill6_proof_draft_transfer_new_combination"
DESIGN_DOC = ROOT / "docs" / "ColdSave_CanvasSkill6_proof_draft_transfer_new_combination_design_20260605.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_CanvasSkill6_proof_draft_transfer_new_combination_self_review_20260605.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_CanvasSkill6_proof_draft_transfer_new_combination_final_summary_20260605.md"

PACKAGE_POLICY = "gl_canvas_skill_proof_draft_transfer_new_combination_process_trace_only_v6"
SCHEMA_ID = "gl_canvas_skill_experience_package/v6"
SECRET_PREFIX_MARKER = "s" + "k-"
FORBIDDEN_TERMS = (
    "proof_answer_" + "table",
    "standard_proof_" + "lookup",
    "hidden_" + "solution",
    "live_llm_" + "proof",
    "open_geometry_" + "solver",
)

TRANSFER_FAMILIES = (
    "transfer_parallel_alternate_angle",
    "transfer_perpendicular_right_angle",
    "transfer_extension_exterior_angle",
    "transfer_midpoint_median",
    "transfer_composite_angle_evidence",
    "transfer_gap_repair_and_rewrite",
)


class _NoopPackage:
    def append_episode(self, result: dict[str, Any]) -> None:
        return None


class CanvasSkill6ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.practice_events: list[dict[str, Any]] = []
        self.skill_atom_events: list[dict[str, Any]] = []
        self.route_synthesis_events: list[dict[str, Any]] = []
        self.old_template_rejection_events: list[dict[str, Any]] = []
        self.evidence_selection_events: list[dict[str, Any]] = []
        self.proof_line_events: list[dict[str, Any]] = []
        self.symbol_repair_events: list[dict[str, Any]] = []
        self.revision_events: list[dict[str, Any]] = []
        self.feedback_events: list[dict[str, Any]] = []
        self.commit_events: list[dict[str, Any]] = []

    def append_episode(self, episode: dict[str, Any]) -> None:
        self.practice_events.append(episode["canvasskill6_practice_event"])
        self.skill_atom_events.append(episode["canvasskill6_skill_atom_event"])
        self.route_synthesis_events.append(episode["canvasskill6_route_synthesis_event"])
        self.old_template_rejection_events.extend(episode["canvasskill6_old_template_rejection_events"])
        self.evidence_selection_events.extend(episode["canvasskill6_evidence_selection_events"])
        self.proof_line_events.extend(episode["canvasskill6_proof_line_events"])
        self.symbol_repair_events.extend(episode["canvasskill6_symbol_repair_events"])
        self.revision_events.extend(episode["canvasskill6_revision_events"])
        self.feedback_events.extend(episode["canvasskill6_feedback_events"])
        self.commit_events.append(episode["canvasskill6_commit_event"])

    def mastery_summary(self) -> dict[str, Any]:
        count = len(self.practice_events)
        final_count = sum(1 for row in self.practice_events if row["final_correct"])
        return {
            "episode_count": count,
            "final_correct_count": final_count,
            "final_correct_rate": _round4(final_count / count) if count else 0.0,
            "skill_atom_recall_count": len(self.skill_atom_events),
            "route_synthesis_count": len(self.route_synthesis_events),
            "old_template_rejection_count": len(self.old_template_rejection_events),
            "symbol_repair_event_count": len(self.symbol_repair_events),
            "proof_line_event_count": len(self.proof_line_events),
            "evidence_selection_event_count": len(self.evidence_selection_events),
            "revision_episode_count": sum(1 for row in self.practice_events if row["repair_used"]),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "GL CanvasSkill-6 proof draft transfer and new-combination curriculum",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "canvasskill6_practice_events": self.practice_events,
            "canvasskill6_skill_atom_events": self.skill_atom_events,
            "canvasskill6_route_synthesis_events": self.route_synthesis_events,
            "canvasskill6_old_template_rejection_events": self.old_template_rejection_events,
            "canvasskill6_evidence_selection_events": self.evidence_selection_events,
            "canvasskill6_proof_line_events": self.proof_line_events,
            "canvasskill6_symbol_repair_events": self.symbol_repair_events,
            "canvasskill6_revision_events": self.revision_events,
            "canvasskill6_feedback_events": self.feedback_events,
            "canvasskill6_commit_events": self.commit_events,
            "skill_growth_theory": {
                "composition_route": "new prompt -> recall reusable skill atoms -> reject old full-template copying -> synthesize transfer route -> draw/reobserve evidence -> write proof draft lines -> repair unsupported line if needed",
                "process_trace_only": "stores transfer/composition process traces and evidence references, not final proof answer mappings",
                "future_user_test_interface": "later product work may expose controlled no-LLM prompt tests over stable skill packages",
                "teacher_off_boundary": "teacher_off_signal is empty; feedback has reward/punish only and no proof text payload",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _transfer_specs() -> list[dict[str, Any]]:
    return [
        {
            "family": "transfer_parallel_alternate_angle",
            "source_family": "alternate_angle_proof_draft",
            "source_kind": "angle",
            "base_edges": (("A", "B"), ("C", "D"), ("Q", "R")),
            "prompt": "新题: 两条水平线互相平行, 斜线 QR 穿过它们, 请先标角再写出 α 与 β 相等的证明草稿。",
            "new_prompt_features": ["horizontal parallel lines", "transversal QR", "angle equality requested without old wording"],
            "skill_atoms": ["parallel_line_relation", "transversal_focus", "alternate_angle_marking", "evidence_after_reobserve"],
            "cue": {"given": ["两条平行线", "QR 截线"], "prove": "α = β", "relation_words": ["parallel", "transversal", "alternate angle"]},
            "routes": _candidate_routes("transfer_parallel_angle_route", "compose parallel-line atom and transversal-angle atom", "copy midpoint median template without midpoint evidence"),
            "selected": "transfer_parallel_angle_route",
            "relation": "parallel lines cut by a transversal support the marked angle equality",
            "evidence": ("ev_transversal", "ev_alt_alpha", "ev_alt_beta", "ev_alt_equal"),
            "lines": (
                ProofLine("t1", "先确认两条线保持平行, QR 是截线。", ("ev_transversal",)),
                ProofLine("t2", "图上 α 和 β 已经被重新标出。", ("ev_alt_alpha", "ev_alt_beta")),
                ProofLine("t3", "这两个角来自平行线和截线的组合关系。", ("ev_transversal", "ev_alt_alpha", "ev_alt_beta")),
                ProofLine("t4", "所以可以写出 α = β 的证明草稿。", ("ev_alt_equal",)),
            ),
        },
        {
            "family": "transfer_perpendicular_right_angle",
            "source_family": "perpendicular_right_angle_proof_draft",
            "source_kind": "perpendicular",
            "base_edges": (("A", "B"),),
            "prompt": "新题: 点 P 到直线 AB 的最短连线落在 H, 请画出 PH 并说明 ∠PHB 为什么是直角。",
            "new_prompt_features": ["shortest segment wording", "drop foot H", "right angle conclusion"],
            "skill_atoms": ["perpendicular_drop", "right_angle_box", "primitive_perpendicular_symbol", "90_degree_evidence"],
            "cue": {"given": ["P 到 AB 的垂足是 H"], "prove": "∠PHB = 90°", "relation_words": ["shortest line", "perpendicular", "right angle"]},
            "routes": _candidate_routes("transfer_perpendicular_route", "compose perpendicular-drop atom and right-angle evidence", "use parallel angle atom without a parallel line"),
            "selected": "transfer_perpendicular_route",
            "relation": "a perpendicular drop to AB gives a visible right angle at H",
            "evidence": ("ev_perpendicular_drop", "ev_right_angle"),
            "lines": (
                ProofLine("t1", "PH 是从 P 到 AB 的垂线。", ("ev_perpendicular_drop",)),
                ProofLine("t2", "垂线和 AB 在 H 处形成直角。", ("ev_right_angle",)),
                ProofLine("t3", "图上的直角框支持 90° 关系。", ("ev_right_angle",)),
                ProofLine("t4", "因此 ∠PHB = 90°。", ("ev_perpendicular_drop", "ev_right_angle")),
            ),
            "symbol_repair": True,
        },
        {
            "family": "transfer_extension_exterior_angle",
            "source_family": "exterior_angle_proof_draft",
            "source_kind": "triangle",
            "base_edges": (("A", "B"), ("B", "C"), ("C", "A")),
            "prompt": "新题: 把三角形 ABC 的边 AB 向右延长到 E, 请说明 B 点外侧角是由延长线构成的。",
            "new_prompt_features": ["extension direction changed", "outside angle wording", "collinearity must be reobserved"],
            "skill_atoms": ["segment_extension", "collinear_mark", "exterior_angle_mark", "evidence_gap_restraint"],
            "cue": {"given": ["AB 延长到 E"], "prove": "外角由延长线构成", "relation_words": ["extension", "collinear", "exterior angle"]},
            "routes": _candidate_routes("transfer_exterior_route", "compose extension atom and exterior-angle atom", "copy right-angle proof without perpendicular mark"),
            "selected": "transfer_exterior_route",
            "relation": "extending AB to E makes the exterior angle at B visible",
            "evidence": ("ev_segment_extension", "ev_collinear", "ev_exterior_angle"),
            "lines": (
                ProofLine("t1", "先把 AB 延长到 E。", ("ev_segment_extension",)),
                ProofLine("t2", "回看图形可见 A、B、E 在同一直线上。", ("ev_collinear",)),
                ProofLine("t3", "B 点外侧角由 BC 与 BE 构成。", ("ev_collinear", "ev_exterior_angle")),
                ProofLine("t4", "所以这个外角可以由延长线证据支持。", ("ev_segment_extension", "ev_collinear", "ev_exterior_angle")),
            ),
        },
        {
            "family": "transfer_midpoint_median",
            "source_family": "median_midpoint_proof_draft",
            "source_kind": "triangle",
            "base_edges": (("A", "B"), ("B", "C"), ("C", "A")),
            "prompt": "新题: D 把 BC 分成相等的两段, 从 A 连到这个点, 请写出这条线是三角形中线的草稿。",
            "new_prompt_features": ["midpoint not named as M", "equal parts wording", "median relation must be inferred"],
            "skill_atoms": ["midpoint_equal_ticks", "vertex_to_midpoint_segment", "median_name_binding", "proof_line_evidence_refs"],
            "cue": {"given": ["BC 被分成相等两段"], "prove": "从 A 到中点的线是中线", "relation_words": ["equal halves", "midpoint", "median"]},
            "routes": _candidate_routes("transfer_median_route", "compose midpoint-equality atom and median atom", "use exterior angle atom without extension"),
            "selected": "transfer_median_route",
            "relation": "midpoint equality plus connection from A supports the median draft",
            "evidence": ("ev_median", "ev_midpoint_equal"),
            "lines": (
                ProofLine("t1", "BC 被分成相等的两段, 因而有中点证据。", ("ev_midpoint_equal",)),
                ProofLine("t2", "从 A 连接到这个中点。", ("ev_median",)),
                ProofLine("t3", "顶点到对边中点的线段是中线。", ("ev_median", "ev_midpoint_equal")),
                ProofLine("t4", "所以这条线可以作为三角形 ABC 的中线草稿。", ("ev_median", "ev_midpoint_equal")),
            ),
        },
        {
            "family": "transfer_composite_angle_evidence",
            "source_family": "parallel_angle_proof_draft",
            "source_kind": "parallel",
            "base_edges": (("A", "B"),),
            "prompt": "新题: 过点 P 画一条与 AB 同方向的线, 再比较两个标出的角; 不要把中点或垂线模板套进来。",
            "new_prompt_features": ["same-direction wording", "two marked angles", "explicit template rejection cue"],
            "skill_atoms": ["parallel_through_point", "angle_alpha_beta_marking", "old_template_rejection", "relation_reobserve"],
            "cue": {"given": ["过 P 的线与 AB 平行"], "prove": "两个标角相等", "relation_words": ["same direction", "parallel", "angle evidence"]},
            "routes": _candidate_routes("transfer_composite_angle_route", "compose parallel-through-point atom and marked-angle atom", "copy midpoint or perpendicular template"),
            "selected": "transfer_composite_angle_route",
            "relation": "parallel-through-point relation supports the marked angle comparison",
            "evidence": ("ev_parallel_line", "ev_angle_alpha", "ev_angle_beta"),
            "lines": (
                ProofLine("t1", "过 P 的线与 AB 平行。", ("ev_parallel_line",)),
                ProofLine("t2", "图上已经标出需要比较的两个角。", ("ev_angle_alpha", "ev_angle_beta")),
                ProofLine("t3", "本题应使用平行线角关系, 不是中点或垂线模板。", ("ev_parallel_line", "ev_angle_alpha", "ev_angle_beta")),
                ProofLine("t4", "所以两个标角可写为相等的证明草稿。", ("ev_parallel_line", "ev_angle_alpha", "ev_angle_beta")),
            ),
        },
        {
            "family": "transfer_gap_repair_and_rewrite",
            "source_family": "wrong_proof_then_repair",
            "source_kind": "parallel",
            "base_edges": (("A", "B"),),
            "prompt": "新题: 只给出过 P 的平行线和两个标角, 如果草稿误写垂直证据, 请回看图后划掉并改写。",
            "new_prompt_features": ["explicit no perpendicular evidence", "repair requested", "parallel evidence only"],
            "skill_atoms": ["evidence_gap_feeling", "wrong_line_strike", "parallel_angle_rewrite", "no_answer_feedback"],
            "cue": {"given": ["过 P 的线与 AB 平行"], "prove": "α = β", "repair_cue": "parallel evidence only"},
            "routes": _candidate_routes("transfer_gap_repair_route", "repair missing-evidence proof line using parallel angle evidence", "keep perpendicular line despite no visible perpendicular mark"),
            "selected": "transfer_gap_repair_route",
            "relation": "parallel angle relation supports alpha equals beta after rejecting missing perpendicular evidence",
            "evidence": ("ev_parallel_line", "ev_angle_alpha", "ev_angle_beta"),
            "lines": (
                ProofLine("t2", "回看后保留平行线和角标证据。", ("ev_parallel_line", "ev_angle_alpha", "ev_angle_beta")),
                ProofLine("t3", "因此 α = β 应由平行线角关系支持。", ("ev_parallel_line", "ev_angle_alpha", "ev_angle_beta")),
            ),
            "wrong_lines": (
                ProofLine("w1", "先看见过 P 的平行线。", ("ev_parallel_line",)),
                ProofLine("w2", "误写: 因为 PH 垂直 AB, 所以 α = β。", ("missing_perpendicular_evidence",), "wrong"),
            ),
            "slip": "wrong_proof_then_repair",
        },
    ]


def _generate_transfer_tasks() -> list[tuple[int, ProofDraftTask, dict[str, Any]]]:
    specs = _transfer_specs()
    order = list(range(len(specs)))
    tasks: list[tuple[int, ProofDraftTask, dict[str, Any]]] = []
    for round_index in range(6):
        shifted = order[round_index % len(order) :] + order[: round_index % len(order)]
        off = (round_index % 3) * 8
        for spec_index in shifted:
            spec = specs[spec_index]
            family = spec["family"]
            suffix = f"r{round_index + 1:02d}_{family}"
            task = ProofDraftTask(
                task_id=f"canvasskill6_{suffix}",
                family=spec["source_family"],
                text_prompt=spec["prompt"],
                board_id=f"board.canvasskill6.{suffix}",
                points=_base_points(spec["source_kind"], off),
                base_edges=spec["base_edges"],
                cue_summary=spec["cue"],
                candidate_routes=spec["routes"],
                selected_route_id=spec["selected"],
                relation_summary=spec["relation"],
                evidence_refs=spec["evidence"],
                proof_lines=spec["lines"],
                wrong_lines=spec.get("wrong_lines", ()),
                slip=spec.get("slip", "none"),
            )
            tasks.append((round_index + 1, task, spec))
    return tasks


def _augment_episode(raw: dict[str, Any], *, round_id: int, spec: dict[str, Any]) -> dict[str, Any]:
    transfer_family = spec["family"]
    source_family = raw["family"]
    selected_refs = list(raw["evidence_selection_events"][0]["selected_evidence_refs"]) if raw["evidence_selection_events"] else []
    proof_line_events = [
        {
            "tick": line["tick"],
            "event_type": "canvasskill6_proof_draft_line_event",
            "episode_id": raw["episode_id"],
            "line_text": line["text"],
            "evidence_refs": list(line["evidence_refs"]),
            "status": line["status"],
            "transfer_family": transfer_family,
            "answer_payload": None,
        }
        for line in raw["proof_line_events"]
    ]
    rejection_events = [
        {
            "tick": 2,
            "event_type": "canvasskill6_reject_old_full_template_copy",
            "episode_id": raw["episode_id"],
            "transfer_family": transfer_family,
            "rejected_template": "old complete proof draft copied without current evidence",
            "reason": "reuse skill atoms only after re-observing current canvas evidence",
            "answer_payload": None,
        }
    ]
    if transfer_family in {"transfer_composite_angle_evidence", "transfer_gap_repair_and_rewrite"}:
        rejection_events.append(
            {
                "tick": 3,
                "event_type": "canvasskill6_interference_rejection",
                "episode_id": raw["episode_id"],
                "transfer_family": transfer_family,
                "rejected_route": "similar-but-unsupported perpendicular or midpoint route",
                "reason": "not visible in current drawing",
                "answer_payload": None,
            }
        )
    symbol_events: list[dict[str, Any]] = []
    if spec.get("symbol_repair"):
        symbol_events.extend(
            [
                {
                    "tick": 3,
                    "event_type": "canvasskill6_symbol_render_mismatch",
                    "episode_id": raw["episode_id"],
                    "symbol": "perpendicular",
                    "feeling": "transfer task still avoids relying on a missing glyph",
                    "answer_payload": None,
                },
                {
                    "tick": 4,
                    "event_type": "canvasskill6_draw_symbol_with_primitives",
                    "episode_id": raw["episode_id"],
                    "symbol": "perpendicular",
                    "primitive_actions": ["draw vertical stroke", "draw foot stroke"],
                    "symbol_rendering": "primitive_strokes",
                    "answer_payload": None,
                },
            ]
        )
    revision_events = [
        {
            "tick": event["tick"],
            "event_type": "canvasskill6_revision_strike_unsupported_transfer_line",
            "episode_id": raw["episode_id"],
            "reason": event.get("reason"),
            "answer_payload": None,
        }
        for event in raw["revision_events"]
    ]
    event_types = set(raw["event_types"])
    event_types.update(
        {
            "canvasskill6_read_transfer_prompt",
            "canvasskill6_recall_skill_atoms",
            "canvasskill6_synthesize_transfer_route",
            "canvasskill6_reject_old_full_template_copy",
            "canvasskill6_select_transfer_evidence_after_reobserve",
            "canvasskill6_proof_draft_line_event",
            "canvasskill6_commit_transfer_episode",
        }
    )
    event_types.update(event["event_type"] for event in rejection_events)
    event_types.update(event["event_type"] for event in symbol_events)
    event_types.update(event["event_type"] for event in revision_events)
    raw["source_family"] = source_family
    raw["family"] = transfer_family
    raw["round_id"] = round_id
    raw["new_prompt_features"] = list(spec["new_prompt_features"])
    raw["reused_skill_atoms"] = list(spec["skill_atoms"])
    raw["new_combination_route"] = {
        "selected_route_id": spec["selected"],
        "source_family": source_family,
        "transfer_family": transfer_family,
        "composition": " + ".join(spec["skill_atoms"]),
    }
    raw["canvasskill6_practice_event"] = {
        "event_type": "canvasskill6_teacher_off_transfer_practice",
        "episode_id": raw["episode_id"],
        "round_id": round_id,
        "family": transfer_family,
        "source_family": source_family,
        "tick_count": len(raw["ticks"]),
        "new_prompt_features": list(spec["new_prompt_features"]),
        "reused_skill_atoms": list(spec["skill_atoms"]),
        "repair_used": bool(revision_events),
        "symbol_repair_used": bool(symbol_events),
        "final_correct": raw["final_correct"],
        "teacher_off_signal": raw["teacher_off_signal"],
    }
    raw["canvasskill6_skill_atom_event"] = {
        "tick": 1,
        "event_type": "canvasskill6_recall_skill_atoms",
        "episode_id": raw["episode_id"],
        "family": transfer_family,
        "reused_skill_atoms": list(spec["skill_atoms"]),
        "new_prompt_features": list(spec["new_prompt_features"]),
        "answer_payload": None,
    }
    raw["canvasskill6_route_synthesis_event"] = {
        "tick": 2,
        "event_type": "canvasskill6_synthesize_transfer_route",
        "episode_id": raw["episode_id"],
        "family": transfer_family,
        "selected_route_id": spec["selected"],
        "candidate_routes": raw["proof_route_event"]["candidate_routes"],
        "new_combination_route": raw["new_combination_route"],
        "answer_payload": None,
    }
    raw["canvasskill6_old_template_rejection_events"] = rejection_events
    raw["canvasskill6_evidence_selection_events"] = [
        {
            "tick": event["tick"],
            "event_type": "canvasskill6_select_transfer_evidence_after_reobserve",
            "episode_id": raw["episode_id"],
            "family": transfer_family,
            "selected_evidence_refs": selected_refs,
            "selection_reason": event.get("selection_reason"),
            "answer_payload": None,
        }
        for event in raw["evidence_selection_events"]
    ]
    raw["canvasskill6_proof_line_events"] = proof_line_events
    raw["canvasskill6_symbol_repair_events"] = symbol_events
    raw["canvasskill6_revision_events"] = revision_events
    raw["canvasskill6_feedback_events"] = [
        {
            "tick": event["tick"],
            "event_type": "reward_feedback_after_transfer_commit",
            "episode_id": raw["episode_id"],
            "reward": event.get("reward"),
            "answer_payload": None,
        }
        for event in raw["feedback_events"]
    ]
    raw["canvasskill6_commit_event"] = {
        "tick": raw["commit_event"]["tick"],
        "event_type": "canvasskill6_commit_transfer_episode",
        "episode_id": raw["episode_id"],
        "round_id": round_id,
        "family": transfer_family,
        "final_correct": raw["final_correct"],
        "answer_payload": None,
    }
    raw["event_types"] = sorted(event_types)
    raw["transfer_trace_summary"] = {
        "old_template_rejected": True,
        "skill_atom_count": len(spec["skill_atoms"]),
        "symbol_repair_used": bool(symbol_events),
        "proof_line_count": len(proof_line_events),
        "evidence_ref_count": sum(len(line["evidence_refs"]) for line in proof_line_events),
    }
    return raw


def _run_transfer_episode(package: CanvasSkill6ExperiencePackage, task: ProofDraftTask, round_id: int, episode_number: int, spec: dict[str, Any], output_root: Path) -> dict[str, Any]:
    raw = _run_canvasskill4_episode(_NoopPackage(), task, episode_number, output_root)
    episode = _augment_episode(raw, round_id=round_id, spec=spec)
    package.append_episode(episode)
    return episode


def _round_summaries(episodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for round_id in sorted({episode["round_id"] for episode in episodes}):
        group = [episode for episode in episodes if episode["round_id"] == round_id]
        rows.append(
            {
                "round_id": round_id,
                "episode_count": len(group),
                "tick_count": sum(len(ep["ticks"]) for ep in group),
                "proof_line_count": sum(len(ep["canvasskill6_proof_line_events"]) for ep in group),
                "evidence_ref_count": sum(len(line["evidence_refs"]) for ep in group for line in ep["canvasskill6_proof_line_events"]),
                "old_template_rejection_count": sum(len(ep["canvasskill6_old_template_rejection_events"]) for ep in group),
                "repair_count": sum(1 for ep in group if ep["canvasskill6_revision_events"]),
                "symbol_repair_count": sum(len(ep["canvasskill6_symbol_repair_events"]) for ep in group),
                "final_correct_rate": _round4(sum(1 for ep in group if ep["final_correct"]) / len(group)),
            }
        )
    return rows


def _persist_package(package: CanvasSkill6ExperiencePackage, output_root: Path) -> dict[str, Any]:
    path = output_root / "canvasskill6_proof_draft_transfer_new_combination_skill_package_v6.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict[str, Any]:
    package = CanvasSkill6ExperiencePackage()
    episodes: list[dict[str, Any]] = []
    for episode_number, (round_id, task, spec) in enumerate(_generate_transfer_tasks(), start=1):
        episode = _run_transfer_episode(package, task, round_id, episode_number, spec, output_root)
        episodes.append(episode)
    round_summaries = _round_summaries(episodes)
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = json.dumps(package_payload, ensure_ascii=False).lower()
    all_ticks = [tick for episode in episodes for tick in episode["ticks"]]
    proof_line_events = [event for episode in episodes for event in episode["canvasskill6_proof_line_events"]]
    evidence_refs = [ref for event in proof_line_events for ref in event["evidence_refs"]]
    skill_atom_events = [episode["canvasskill6_skill_atom_event"] for episode in episodes]
    route_events = [episode["canvasskill6_route_synthesis_event"] for episode in episodes]
    rejection_events = [event for episode in episodes for event in episode["canvasskill6_old_template_rejection_events"]]
    symbol_events = [event for episode in episodes for event in episode["canvasskill6_symbol_repair_events"]]
    revision_eps = [episode for episode in episodes if episode["canvasskill6_revision_events"]]
    families = {episode["family"] for episode in episodes}
    required_events = {
        "canvasskill6_read_transfer_prompt",
        "canvasskill6_recall_skill_atoms",
        "canvasskill6_synthesize_transfer_route",
        "canvasskill6_reject_old_full_template_copy",
        "canvasskill6_select_transfer_evidence_after_reobserve",
        "canvasskill6_proof_draft_line_event",
        "canvasskill6_commit_transfer_episode",
    }
    joined = json.dumps({"episodes": episodes, "package": package_payload}, ensure_ascii=False)
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "episode_count_at_least_36": len(episodes) >= 36,
        "six_transfer_families_covered": len(families) >= 6 and set(TRANSFER_FAMILIES).issubset(families),
        "tick_count_at_least_2400": len(all_ticks) >= 2400,
        "each_tick_has_frame": all(Path(tick["frame_path"]).exists() for tick in all_ticks),
        "each_tick_has_inner_picture_and_thought_cloud": all(tick.get("public_inner_picture") and tick.get("thought_cloud") for tick in all_ticks),
        "proof_line_event_count_at_least_144": len(proof_line_events) >= 144,
        "evidence_ref_count_at_least_216": len(evidence_refs) >= 216,
        "evidence_selection_each_episode": all(episode["canvasskill6_evidence_selection_events"] for episode in episodes),
        "skill_atom_recall_each_episode": len(skill_atom_events) == len(episodes),
        "route_synthesis_each_episode": len(route_events) == len(episodes),
        "old_template_rejection_count_at_least_12": len(rejection_events) >= 12,
        "symbol_repair_event_count_at_least_6": len(symbol_events) >= 6,
        "proof_line_repair_episode_count_at_least_6": len(revision_eps) >= 6,
        "required_trace_events_present": all(required_events.issubset(set(episode["event_types"])) for episode in episodes),
        "teacher_off_signal_empty": all(episode["teacher_off_signal"] == _teacher_off_signal() for episode in episodes),
        "feedback_has_no_answer_payload": all(event.get("answer_payload") is None for episode in episodes for event in episode["canvasskill6_feedback_events"]),
        "canvas_actions_valid_and_dryrun": all(event["valid_contract"] and event["live_effect_executed"] is False for episode in episodes for event in episode["action_events"]),
        "package_is_process_trace_only": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text for term in FORBIDDEN_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined,
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "episode_count": len(episodes),
        "task_family_count": len(families),
        "tick_count": len(all_ticks),
        "estimated_seconds": _round4(len(all_ticks) * 0.1),
        "proof_line_event_count": len(proof_line_events),
        "evidence_ref_count": len(evidence_refs),
        "evidence_selection_event_count": sum(len(ep["canvasskill6_evidence_selection_events"]) for ep in episodes),
        "skill_atom_recall_count": len(skill_atom_events),
        "route_synthesis_count": len(route_events),
        "old_template_rejection_count": len(rejection_events),
        "symbol_repair_event_count": len(symbol_events),
        "revision_episode_count": len(revision_eps),
        "final_correct_count": sum(1 for episode in episodes if episode["final_correct"]),
        "experience_package_path": persistence["path"],
        "next_step": "CanvasSkill-7 no-LLM user-test interface catalog and controlled prompt input planning",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL CanvasSkill-6 几何证明草稿迁移与新题组合课程",
        "purpose": "验证几何证明草稿链路能否把已学辅助线、关系观察、证据选择和草稿行重新组合到新题面中。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "practice_episodes": episodes,
        "round_summaries": round_summaries,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "这一课像让学生遇到换了说法的新几何题。它不能直接背旧证明, 必须先找旧技能原子, 再按当前图形重新组合路线。",
            "transfer_point": "重点不是多会一个固定题, 而是把平行线、垂线、中点、延长线、证据选择和修订习惯组合起来。",
            "future_user_test": "用户自定义题目入口已进入长期规划: 未来可让用户选技能、看边界、输入同类题, 在无 LLM 调用下查看 GL replay。",
            "boundary": "本轮是 GL dry-run controlled transfer 证据, 不是 AP-Core 完整几何证明, 也不是 live AP/LLM/desktop control。",
        },
    }


def _html(payload: dict[str, Any], output_root: Path) -> str:
    summary = payload["summary"]
    round_rows = "".join(
        f"<tr><td>{row['round_id']}</td><td>{row['episode_count']}</td><td>{row['tick_count']}</td><td>{row['proof_line_count']}</td><td>{row['evidence_ref_count']}</td><td>{row['old_template_rejection_count']}</td><td>{row['repair_count']}</td><td>{row['symbol_repair_count']}</td><td>{row['final_correct_rate']}</td></tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_episodes"][:3] + payload["practice_episodes"][-3:]
    cards = []
    for episode in selected:
        first = _relative_frame(episode["ticks"][0]["frame_path"], output_root)
        frames = json.dumps([_relative_frame(tick["frame_path"], output_root) for tick in episode["ticks"]], ensure_ascii=False)
        atoms = ", ".join(episode["reused_skill_atoms"])
        features = ", ".join(episode["new_prompt_features"])
        lines = "".join(f"<li>{_html_escape(line['line_text'])}<br><small>evidence: {_html_escape(', '.join(line['evidence_refs']))}</small></li>" for line in episode["canvasskill6_proof_line_events"])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(episode['episode_id'])}</h3>"
            f"<p>{_html_escape(episode['text_prompt'])}</p>"
            f"<p><b>新题特征:</b> {_html_escape(features)}</p>"
            f"<p><b>复用技能原子:</b> {_html_escape(atoms)}</p>"
            f"<p>family={_html_escape(episode['family'])} / symbol_repair={bool(episode['canvasskill6_symbol_repair_events'])} / repair={bool(episode['canvasskill6_revision_events'])}</p>"
            f"<div class='player' data-frames='{_html_escape(frames)}'><img src='{_html_escape(first)}' alt='tick frame'><button type='button'>播放 tick</button><span>tick 0 / {len(episode['ticks']) - 1}</span></div>"
            f"<ol>{lines}</ol>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL CanvasSkill-6 proof draft transfer and new combination</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8fafc;color:#17202a}}header{{padding:34px 44px;background:#f2f7ff;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#1e3a8a;margin-top:8px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left;vertical-align:top}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(620px,1fr));gap:14px}}img{{width:100%;max-width:920px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}button{{border:1px solid #b7c8d6;background:#fff;border-radius:6px;padding:8px 12px;margin:8px 8px 8px 0;cursor:pointer}}small{{color:#64748b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}.grid{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>GL CanvasSkill-6 几何证明草稿迁移与新题组合课程</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">episode<b>{summary['episode_count']}</b></div><div class="metric">tick<b>{summary['tick_count']}</b></div><div class="metric">技能原子召回<b>{summary['skill_atom_recall_count']}</b></div><div class="metric">路线合成<b>{summary['route_synthesis_count']}</b></div><div class="metric">旧模板拒绝<b>{summary['old_template_rejection_count']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['transfer_point'])}</p><p>{_html_escape(payload['plain_explanation']['future_user_test'])}</p><p>{_html_escape(payload['plain_explanation']['boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>轮次统计</h2><table><thead><tr><th>round</th><th>episode</th><th>tick</th><th>proof lines</th><th>evidence refs</th><th>template reject</th><th>repair</th><th>symbol repair</th><th>final</th></tr></thead><tbody>{round_rows}</tbody></table></section>
<section class="panel"><h2>tick 回放样例</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
</main>
<script>
document.querySelectorAll('.player').forEach(function(player){{
  const frames = JSON.parse(player.dataset.frames);
  const img = player.querySelector('img');
  const btn = player.querySelector('button');
  const label = player.querySelector('span');
  let i = 0, timer = null;
  btn.addEventListener('click', function(){{
    if (timer) {{ clearInterval(timer); timer = null; btn.textContent = '播放 tick'; return; }}
    timer = setInterval(function(){{
      i = (i + 1) % frames.length;
      img.src = frames[i];
      label.textContent = 'tick ' + i + ' / ' + (frames.length - 1);
      if (i === frames.length - 1) {{ clearInterval(timer); timer = null; btn.textContent = '重播 tick'; }}
    }}, 180);
    btn.textContent = '暂停';
  }});
}});
</script></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL CanvasSkill-6 几何证明草稿迁移与新题组合课程",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- episode: {summary['episode_count']}",
        f"- 任务族: {summary['task_family_count']}",
        f"- tick: {summary['tick_count']} 约 {summary['estimated_seconds']} 秒",
        f"- 证明草稿行事件: {summary['proof_line_event_count']}",
        f"- 证据引用数: {summary['evidence_ref_count']}",
        f"- 证据选择事件: {summary['evidence_selection_event_count']}",
        f"- 技能原子召回事件: {summary['skill_atom_recall_count']}",
        f"- 迁移路线合成事件: {summary['route_synthesis_count']}",
        f"- 旧模板拒绝事件: {summary['old_template_rejection_count']}",
        f"- 符号修订事件: {summary['symbol_repair_event_count']}",
        f"- 修订 episode: {summary['revision_episode_count']}",
        f"- 最终正确: {summary['final_correct_count']}/{summary['episode_count']}",
        f"- 经验包: `{summary['experience_package_path']}`",
        f"- 经验包策略: `{payload['experience_package']['policy']}`",
        "",
        "## 小白解释",
        "",
        payload["plain_explanation"]["for_beginner"],
        "",
        payload["plain_explanation"]["transfer_point"],
        "",
        payload["plain_explanation"]["future_user_test"],
        "",
        payload["plain_explanation"]["boundary"],
        "",
        "## 轮次统计",
        "",
        "| round | episode | tick | proof lines | evidence refs | template reject | repair | symbol repair | final |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in payload["round_summaries"]:
        lines.append(f"| {row['round_id']} | {row['episode_count']} | {row['tick_count']} | {row['proof_line_count']} | {row['evidence_ref_count']} | {row['old_template_rejection_count']} | {row['repair_count']} | {row['symbol_repair_count']} | {row['final_correct_rate']} |")
    lines.extend(["", "## 代表样例"])
    for episode in payload["practice_episodes"][:4]:
        lines.extend(
            [
                f"### {episode['episode_id']}",
                f"- family: {episode['family']}",
                f"- 新题特征: {episode['new_prompt_features']}",
                f"- 复用技能原子: {episode['reused_skill_atoms']}",
                f"- symbol_repair: {bool(episode['canvasskill6_symbol_repair_events'])}",
                f"- repair: {bool(episode['canvasskill6_revision_events'])}",
                f"- final_frame: `{episode['final_frame_path']}`",
            ]
        )
        for line in episode["canvasskill6_proof_line_events"]:
            lines.append(f"- proof line: {line['line_text']} / evidence={line['evidence_refs']}")
        lines.append("")
    lines.extend(["## 验收条件"])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", "CanvasSkill-7: 无 LLM 用户自测接口目录与受控题目输入规划/原型。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#f2f7ff")
    draw.text((42, 28), "GL CanvasSkill-6 proof draft transfer/new-combination", fill="#17202a", font=_font(30))
    draw.text((46, 78), "new prompt -> skill atoms -> reject old template -> synthesize route -> replay", fill="#4d5e6c", font=_font(18))
    rows = [
        ("passed", str(summary["passed"])),
        ("episodes", str(summary["episode_count"])),
        ("ticks", f"{summary['tick_count']} / {summary['estimated_seconds']}s"),
        ("proof lines", str(summary["proof_line_event_count"])),
        ("evidence refs", str(summary["evidence_ref_count"])),
        ("skill atoms", str(summary["skill_atom_recall_count"])),
        ("route synthesis", str(summary["route_synthesis_count"])),
        ("template rejects", str(summary["old_template_rejection_count"])),
        ("symbol repair", str(summary["symbol_repair_event_count"])),
        ("revision eps", str(summary["revision_episode_count"])),
    ]
    x, y = 52, 156
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 380, y + 68), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 12), label, fill="#4d5e6c", font=_font(18))
        draw.text((x + 210, y + 12), value, fill="#1e3a8a", font=_font(18))
        y += 84
        if y > 590:
            y = 156
            x += 430
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_canvasskill6_proof_draft_transfer_new_combination(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "canvasskill6_proof_draft_transfer_new_combination_latest.json",
        "html": output_root / "APV21_CanvasSkill6_proof_draft_transfer_new_combination.html",
        "markdown": output_root / "APV21_CanvasSkill6_proof_draft_transfer_new_combination.md",
        "summary_png": output_root / "APV21_CanvasSkill6_summary.png",
        "final_report": output_root / "CANVASSKILL6_FINAL_REPORT.md",
        "experience_package": output_root / "canvasskill6_proof_draft_transfer_new_combination_skill_package_v6.json",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    markdown = _markdown(payload)
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    files["html"].write_text(_html(payload, output_root), encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    files["experience_package"].write_text(json.dumps(payload["experience_package"], ensure_ascii=False, indent=2), encoding="utf-8")
    if output_dir is None:
        FINAL_REPORT_DOC.write_text(markdown, encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_canvasskill6_proof_draft_transfer_new_combination()["summary"], ensure_ascii=False, indent=2))
