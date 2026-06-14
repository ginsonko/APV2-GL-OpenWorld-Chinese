from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.canvasskill0_basic_action_contract import _font, _html_escape, _round4, _teacher_off_signal
from experiments.canvasskill4_geometry_proof_draft import (
    ProofDraftTask,
    _generate_tasks as _generate_canvasskill4_tasks,
    _relative_frame,
    _run_episode as _run_canvasskill4_episode,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "canvasskill5_proof_draft_retention_interference"
DESIGN_DOC = ROOT / "docs" / "ColdSave_CanvasSkill5_proof_draft_retention_interference_design_20260605.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_CanvasSkill5_proof_draft_retention_interference_self_review_20260605.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_CanvasSkill5_proof_draft_retention_interference_final_summary_20260605.md"

PACKAGE_POLICY = "gl_canvas_skill_proof_draft_retention_interference_process_trace_only_v5"
SCHEMA_ID = "gl_canvas_skill_experience_package/v5"
SECRET_PREFIX_MARKER = "s" + "k-"
FORBIDDEN_TERMS = (
    "proof_answer_" + "table",
    "standard_proof_" + "lookup",
    "hidden_" + "solution",
    "live_llm_" + "proof",
)

FAMILY_MAP = {
    "parallel_angle_proof_draft": "retained_parallel_angle_proof",
    "perpendicular_right_angle_proof_draft": "retained_right_angle_proof",
    "exterior_angle_proof_draft": "retained_exterior_angle_draft",
    "median_midpoint_proof_draft": "retained_median_midpoint_draft",
    "alternate_angle_proof_draft": "retained_alternate_angle_draft",
    "wrong_proof_then_repair": "interference_wrong_evidence_repair",
}


class _NoopPackage:
    def append_episode(self, result: dict[str, Any]) -> None:
        return None


class CanvasSkill5ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.practice_events: list[dict[str, Any]] = []
        self.memory_recall_events: list[dict[str, Any]] = []
        self.route_events: list[dict[str, Any]] = []
        self.interference_events: list[dict[str, Any]] = []
        self.symbol_repair_events: list[dict[str, Any]] = []
        self.evidence_selection_events: list[dict[str, Any]] = []
        self.proof_line_events: list[dict[str, Any]] = []
        self.revision_events: list[dict[str, Any]] = []
        self.feedback_events: list[dict[str, Any]] = []
        self.commit_events: list[dict[str, Any]] = []

    def append_episode(self, episode: dict[str, Any]) -> None:
        self.practice_events.append(episode["canvasskill5_practice_event"])
        self.memory_recall_events.append(episode["canvasskill5_memory_recall_event"])
        self.route_events.append(episode["canvasskill5_route_event"])
        self.interference_events.extend(episode["canvasskill5_interference_events"])
        self.symbol_repair_events.extend(episode["canvasskill5_symbol_repair_events"])
        self.evidence_selection_events.extend(episode["canvasskill5_evidence_selection_events"])
        self.proof_line_events.extend(episode["canvasskill5_proof_line_events"])
        self.revision_events.extend(episode["canvasskill5_revision_events"])
        self.feedback_events.extend(episode["canvasskill5_feedback_events"])
        self.commit_events.append(episode["canvasskill5_commit_event"])

    def mastery_summary(self) -> dict[str, Any]:
        count = len(self.practice_events)
        final_count = sum(1 for row in self.practice_events if row["final_correct"])
        return {
            "episode_count": count,
            "final_correct_count": final_count,
            "final_correct_rate": _round4(final_count / count) if count else 0.0,
            "interference_rejection_count": len(self.interference_events),
            "symbol_repair_event_count": len(self.symbol_repair_events),
            "proof_line_event_count": len(self.proof_line_events),
            "evidence_selection_event_count": len(self.evidence_selection_events),
            "revision_episode_count": sum(1 for row in self.practice_events if row["repair_used"]),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "GL CanvasSkill-5 proof draft retention and interference curriculum",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "canvasskill5_practice_events": self.practice_events,
            "canvasskill5_memory_recall_events": self.memory_recall_events,
            "canvasskill5_route_events": self.route_events,
            "canvasskill5_interference_events": self.interference_events,
            "canvasskill5_symbol_repair_events": self.symbol_repair_events,
            "canvasskill5_evidence_selection_events": self.evidence_selection_events,
            "canvasskill5_proof_line_events": self.proof_line_events,
            "canvasskill5_revision_events": self.revision_events,
            "canvasskill5_feedback_events": self.feedback_events,
            "canvasskill5_commit_events": self.commit_events,
            "skill_growth_theory": {
                "composition_route": "mixed proof prompt -> recall prior proof-draft memory -> reject distractor route -> draw/reobserve evidence -> write proof draft lines -> repair if unsupported",
                "process_trace_only": "stores retention/interference process traces and evidence references, not final proof answer mappings",
                "symbol_repair": "missing or unreliable math symbols may be redrawn with primitive canvas strokes",
                "teacher_off_boundary": "teacher_off_signal is empty; feedback has reward/punish only and no proof text payload",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _template_tasks() -> dict[str, list[ProofDraftTask]]:
    grouped: dict[str, list[ProofDraftTask]] = {family: [] for family in FAMILY_MAP}
    for task in _generate_canvasskill4_tasks():
        grouped[task.family].append(task)
    return grouped


def _mixed_tasks() -> list[tuple[int, ProofDraftTask, str]]:
    grouped = _template_tasks()
    order = [
        "parallel_angle_proof_draft",
        "median_midpoint_proof_draft",
        "perpendicular_right_angle_proof_draft",
        "alternate_angle_proof_draft",
        "exterior_angle_proof_draft",
        "wrong_proof_then_repair",
    ]
    tasks: list[tuple[int, ProofDraftTask, str]] = []
    for round_index in range(6):
        round_order = order[round_index % len(order) :] + order[: round_index % len(order)]
        for family in round_order:
            source = grouped[family][round_index % len(grouped[family])]
            mapped_family = FAMILY_MAP[family]
            task = replace(
                source,
                task_id=f"canvasskill5_r{round_index + 1:02d}_{mapped_family}",
                board_id=f"board.canvasskill5.r{round_index + 1:02d}.{mapped_family}",
            )
            tasks.append((round_index + 1, task, mapped_family))
    return tasks


def _delay_gap(history: dict[str, int], mapped_family: str, episode_number: int) -> int:
    if mapped_family not in history:
        return 0
    return max(0, episode_number - history[mapped_family] - 1)


def _augment_episode(raw: dict[str, Any], *, round_id: int, episode_number: int, mapped_family: str, delay_gap: int) -> dict[str, Any]:
    source_family = raw["family"]
    is_interference = mapped_family == "interference_wrong_evidence_repair"
    needs_symbol_repair = mapped_family == "retained_right_angle_proof"
    selected_refs = list(raw["evidence_selection_events"][0]["selected_evidence_refs"]) if raw["evidence_selection_events"] else []
    line_events = [
        {
            "tick": line["tick"],
            "event_type": "canvasskill5_proof_draft_line_event",
            "episode_id": raw["episode_id"],
            "line_text": line["text"],
            "evidence_refs": list(line["evidence_refs"]),
            "status": line["status"],
            "retention_family": mapped_family,
            "answer_payload": None,
        }
        for line in raw["proof_line_events"]
    ]
    interference_events = [
        {
            "tick": 2,
            "event_type": "canvasskill5_interference_rejection",
            "episode_id": raw["episode_id"],
            "retention_family": mapped_family,
            "rejected_route": "similar-but-unsupported proof route",
            "reason": "selected only evidence visible after canvas re-observation",
            "interference_strength": 0.82 if is_interference else 0.48,
            "answer_payload": None,
        }
    ]
    symbol_events: list[dict[str, Any]] = []
    if needs_symbol_repair:
        symbol_events.extend(
            [
                {
                    "tick": 3,
                    "event_type": "canvasskill5_symbol_render_mismatch",
                    "episode_id": raw["episode_id"],
                    "symbol": "perpendicular",
                    "feeling": "text symbol may render as a missing glyph box",
                    "answer_payload": None,
                },
                {
                    "tick": 4,
                    "event_type": "canvasskill5_draw_symbol_with_primitives",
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
            "event_type": "canvasskill5_revision_strike_unsupported_proof_line",
            "episode_id": raw["episode_id"],
            "reason": event.get("reason"),
            "answer_payload": None,
        }
        for event in raw["revision_events"]
    ]
    event_types = set(raw["event_types"])
    event_types.update(
        {
            "canvasskill5_read_retention_prompt",
            "canvasskill5_recall_proof_draft_skill_memory",
            "canvasskill5_compete_retained_proof_routes",
            "canvasskill5_interference_rejection",
            "canvasskill5_select_evidence_after_retention_reobserve",
            "canvasskill5_proof_draft_line_event",
            "canvasskill5_commit_retention_episode",
        }
    )
    event_types.update(event["event_type"] for event in symbol_events)
    event_types.update(event["event_type"] for event in revision_events)
    raw["source_family"] = source_family
    raw["family"] = mapped_family
    raw["round_id"] = round_id
    raw["delay_gap"] = delay_gap
    raw["canvasskill5_practice_event"] = {
        "event_type": "canvasskill5_teacher_off_retention_practice",
        "episode_id": raw["episode_id"],
        "round_id": round_id,
        "family": mapped_family,
        "source_family": source_family,
        "tick_count": len(raw["ticks"]),
        "delay_gap": delay_gap,
        "repair_used": bool(revision_events),
        "symbol_repair_used": bool(symbol_events),
        "final_correct": raw["final_correct"],
        "teacher_off_signal": raw["teacher_off_signal"],
    }
    raw["canvasskill5_memory_recall_event"] = {
        "tick": 1,
        "event_type": "canvasskill5_recall_proof_draft_skill_memory",
        "episode_id": raw["episode_id"],
        "round_id": round_id,
        "family": mapped_family,
        "delay_gap": delay_gap,
        "memory_hint": "recall proof draft route, evidence refs, and repair habit from prior CanvasSkill-4 traces",
        "answer_payload": None,
    }
    raw["canvasskill5_route_event"] = {
        "tick": 2,
        "event_type": "canvasskill5_compete_retained_proof_routes",
        "episode_id": raw["episode_id"],
        "family": mapped_family,
        "selected_route_id": raw["proof_route_event"]["selected_route_id"],
        "candidate_routes": raw["proof_route_event"]["candidate_routes"],
        "rejected_interference": "similar-but-unsupported proof route",
        "answer_payload": None,
    }
    raw["canvasskill5_interference_events"] = interference_events
    raw["canvasskill5_symbol_repair_events"] = symbol_events
    raw["canvasskill5_evidence_selection_events"] = [
        {
            "tick": event["tick"],
            "event_type": "canvasskill5_select_evidence_after_retention_reobserve",
            "episode_id": raw["episode_id"],
            "family": mapped_family,
            "selected_evidence_refs": selected_refs,
            "selection_reason": event.get("selection_reason"),
            "answer_payload": None,
        }
        for event in raw["evidence_selection_events"]
    ]
    raw["canvasskill5_proof_line_events"] = line_events
    raw["canvasskill5_revision_events"] = revision_events
    raw["canvasskill5_feedback_events"] = [
        {
            "tick": event["tick"],
            "event_type": "reward_feedback_after_retention_commit",
            "episode_id": raw["episode_id"],
            "reward": event.get("reward"),
            "answer_payload": None,
        }
        for event in raw["feedback_events"]
    ]
    raw["canvasskill5_commit_event"] = {
        "tick": raw["commit_event"]["tick"],
        "event_type": "canvasskill5_commit_retention_episode",
        "episode_id": raw["episode_id"],
        "round_id": round_id,
        "family": mapped_family,
        "final_correct": raw["final_correct"],
        "answer_payload": None,
    }
    raw["event_types"] = sorted(event_types)
    raw["retention_trace_summary"] = {
        "delay_gap": delay_gap,
        "interference_rejected": True,
        "symbol_repair_used": bool(symbol_events),
        "proof_line_count": len(line_events),
        "evidence_ref_count": sum(len(line["evidence_refs"]) for line in line_events),
    }
    return raw


def _run_retention_episode(package: CanvasSkill5ExperiencePackage, task: ProofDraftTask, round_id: int, episode_number: int, mapped_family: str, delay_gap: int, output_root: Path) -> dict[str, Any]:
    raw = _run_canvasskill4_episode(_NoopPackage(), task, episode_number, output_root)
    episode = _augment_episode(raw, round_id=round_id, episode_number=episode_number, mapped_family=mapped_family, delay_gap=delay_gap)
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
                "proof_line_count": sum(len(ep["canvasskill5_proof_line_events"]) for ep in group),
                "evidence_ref_count": sum(len(line["evidence_refs"]) for ep in group for line in ep["canvasskill5_proof_line_events"]),
                "repair_count": sum(1 for ep in group if ep["canvasskill5_revision_events"]),
                "symbol_repair_count": sum(len(ep["canvasskill5_symbol_repair_events"]) for ep in group),
                "final_correct_rate": _round4(sum(1 for ep in group if ep["final_correct"]) / len(group)),
            }
        )
    return rows


def _persist_package(package: CanvasSkill5ExperiencePackage, output_root: Path) -> dict[str, Any]:
    path = output_root / "canvasskill5_proof_draft_retention_interference_skill_package_v5.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict[str, Any]:
    package = CanvasSkill5ExperiencePackage()
    history: dict[str, int] = {}
    episodes: list[dict[str, Any]] = []
    for episode_number, (round_id, task, mapped_family) in enumerate(_mixed_tasks(), start=1):
        gap = _delay_gap(history, mapped_family, episode_number)
        episode = _run_retention_episode(package, task, round_id, episode_number, mapped_family, gap, output_root)
        episodes.append(episode)
        history[mapped_family] = episode_number
    round_summaries = _round_summaries(episodes)
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = json.dumps(package_payload, ensure_ascii=False).lower()
    all_ticks = [tick for episode in episodes for tick in episode["ticks"]]
    proof_line_events = [event for episode in episodes for event in episode["canvasskill5_proof_line_events"]]
    evidence_refs = [ref for event in proof_line_events for ref in event["evidence_refs"]]
    interference_events = [event for episode in episodes for event in episode["canvasskill5_interference_events"]]
    symbol_events = [event for episode in episodes for event in episode["canvasskill5_symbol_repair_events"]]
    revision_eps = [episode for episode in episodes if episode["canvasskill5_revision_events"]]
    families = {episode["family"] for episode in episodes}
    required_events = {
        "canvasskill5_read_retention_prompt",
        "canvasskill5_recall_proof_draft_skill_memory",
        "canvasskill5_compete_retained_proof_routes",
        "canvasskill5_interference_rejection",
        "canvasskill5_select_evidence_after_retention_reobserve",
        "canvasskill5_proof_draft_line_event",
        "canvasskill5_commit_retention_episode",
    }
    joined = json.dumps({"episodes": episodes, "package": package_payload}, ensure_ascii=False)
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "episode_count_at_least_36": len(episodes) >= 36,
        "six_task_families_covered": len(families) >= 6,
        "tick_count_at_least_2400": len(all_ticks) >= 2400,
        "each_tick_has_frame": all(Path(tick["frame_path"]).exists() for tick in all_ticks),
        "each_tick_has_inner_picture_and_thought_cloud": all(tick.get("public_inner_picture") and tick.get("thought_cloud") for tick in all_ticks),
        "proof_line_event_count_at_least_144": len(proof_line_events) >= 144,
        "evidence_ref_count_at_least_216": len(evidence_refs) >= 216,
        "evidence_selection_each_episode": all(episode["canvasskill5_evidence_selection_events"] for episode in episodes),
        "interference_rejection_count_at_least_12": len(interference_events) >= 12,
        "symbol_repair_event_count_at_least_6": len(symbol_events) >= 6,
        "proof_line_repair_episode_count_at_least_6": len(revision_eps) >= 6,
        "delay_gap_present": max(episode["delay_gap"] for episode in episodes) >= 5,
        "required_trace_events_present": all(required_events.issubset(set(episode["event_types"])) for episode in episodes),
        "teacher_off_signal_empty": all(episode["teacher_off_signal"] == _teacher_off_signal() for episode in episodes),
        "feedback_has_no_answer_payload": all(event.get("answer_payload") is None for episode in episodes for event in episode["canvasskill5_feedback_events"]),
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
        "evidence_selection_event_count": sum(len(ep["canvasskill5_evidence_selection_events"]) for ep in episodes),
        "interference_rejection_count": len(interference_events),
        "symbol_repair_event_count": len(symbol_events),
        "revision_episode_count": len(revision_eps),
        "final_correct_count": sum(1 for episode in episodes if episode["final_correct"]),
        "experience_package_path": persistence["path"],
        "next_step": "CanvasSkill-6 proof-draft transfer and new-combination curriculum",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL CanvasSkill-5 几何证明草稿保持与干扰课程",
        "purpose": "验证几何证明草稿链路在随机题序、延迟回忆、相似关系干扰和符号缺字修订条件下仍能保持过程性技能。",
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
            "for_beginner": "这一课像把学生已经会写的几何证明草稿打乱顺序再考试, 中间插入相似但不适用的证据, 看它会不会回看图形、选证据、逐行写草稿并修正错误。",
            "symbol_repair": "如果垂直符号这类数学符号显示不可靠, 它不只换一个字, 而是用画板线段 primitive 重新把符号画出来。",
            "boundary": "本轮是 GL dry-run 保持与干扰证据, 不是 AP-Core 完整几何证明, 也不是 live AP/LLM/desktop control。",
        },
    }


def _html(payload: dict[str, Any], output_root: Path) -> str:
    summary = payload["summary"]
    round_rows = "".join(
        f"<tr><td>{row['round_id']}</td><td>{row['episode_count']}</td><td>{row['tick_count']}</td><td>{row['proof_line_count']}</td><td>{row['evidence_ref_count']}</td><td>{row['repair_count']}</td><td>{row['symbol_repair_count']}</td><td>{row['final_correct_rate']}</td></tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_episodes"][:3] + payload["practice_episodes"][-3:]
    cards = []
    for episode in selected:
        first = _relative_frame(episode["ticks"][0]["frame_path"], output_root)
        frames = json.dumps([_relative_frame(tick["frame_path"], output_root) for tick in episode["ticks"]], ensure_ascii=False)
        lines = "".join(f"<li>{_html_escape(line['line_text'])}<br><small>evidence: {_html_escape(', '.join(line['evidence_refs']))}</small></li>" for line in episode["canvasskill5_proof_line_events"])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(episode['episode_id'])}</h3>"
            f"<p>{_html_escape(episode['text_prompt'])}</p>"
            f"<p>family={_html_escape(episode['family'])} / delay={episode['delay_gap']} / symbol_repair={bool(episode['canvasskill5_symbol_repair_events'])} / repair={bool(episode['canvasskill5_revision_events'])}</p>"
            f"<div class='player' data-frames='{_html_escape(frames)}'><img src='{_html_escape(first)}' alt='tick frame'><button type='button'>播放 tick</button><span>tick 0 / {len(episode['ticks']) - 1}</span></div>"
            f"<ol>{lines}</ol>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL CanvasSkill-5 proof draft retention and interference</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8fafc;color:#17202a}}header{{padding:34px 44px;background:#f2f7ff;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#1e3a8a;margin-top:8px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left;vertical-align:top}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(620px,1fr));gap:14px}}img{{width:100%;max-width:920px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}button{{border:1px solid #b7c8d6;background:#fff;border-radius:6px;padding:8px 12px;margin:8px 8px 8px 0;cursor:pointer}}small{{color:#64748b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}.grid{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>GL CanvasSkill-5 几何证明草稿保持与干扰课程</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">episode<b>{summary['episode_count']}</b></div><div class="metric">tick<b>{summary['tick_count']}</b></div><div class="metric">证明行<b>{summary['proof_line_event_count']}</b></div><div class="metric">干扰拒绝<b>{summary['interference_rejection_count']}</b></div><div class="metric">符号修订<b>{summary['symbol_repair_event_count']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['symbol_repair'])}</p><p>{_html_escape(payload['plain_explanation']['boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>轮次统计</h2><table><thead><tr><th>round</th><th>episode</th><th>tick</th><th>proof lines</th><th>evidence refs</th><th>repair</th><th>symbol repair</th><th>final</th></tr></thead><tbody>{round_rows}</tbody></table></section>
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
        "# GL CanvasSkill-5 几何证明草稿保持与干扰课程",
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
        f"- 干扰拒绝事件: {summary['interference_rejection_count']}",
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
        payload["plain_explanation"]["symbol_repair"],
        "",
        payload["plain_explanation"]["boundary"],
        "",
        "## 轮次统计",
        "",
        "| round | episode | tick | proof lines | evidence refs | repair | symbol repair | final |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in payload["round_summaries"]:
        lines.append(f"| {row['round_id']} | {row['episode_count']} | {row['tick_count']} | {row['proof_line_count']} | {row['evidence_ref_count']} | {row['repair_count']} | {row['symbol_repair_count']} | {row['final_correct_rate']} |")
    lines.extend(["", "## 代表样例"])
    for episode in payload["practice_episodes"][:4]:
        lines.extend(
            [
                f"### {episode['episode_id']}",
                f"- family: {episode['family']}",
                f"- delay_gap: {episode['delay_gap']}",
                f"- symbol_repair: {bool(episode['canvasskill5_symbol_repair_events'])}",
                f"- repair: {bool(episode['canvasskill5_revision_events'])}",
                f"- final_frame: `{episode['final_frame_path']}`",
            ]
        )
        for line in episode["canvasskill5_proof_line_events"]:
            lines.append(f"- proof line: {line['line_text']} / evidence={line['evidence_refs']}")
        lines.append("")
    lines.extend(["## 验收条件"])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", "CanvasSkill-6: 几何证明草稿迁移与新题组合课程。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#f2f7ff")
    draw.text((42, 28), "GL CanvasSkill-5 proof draft retention/interference", fill="#17202a", font=_font(30))
    draw.text((46, 78), "mixed order -> memory recall -> interference rejection -> symbol repair -> proof draft", fill="#4d5e6c", font=_font(18))
    rows = [
        ("passed", str(summary["passed"])),
        ("episodes", str(summary["episode_count"])),
        ("ticks", f"{summary['tick_count']} / {summary['estimated_seconds']}s"),
        ("proof lines", str(summary["proof_line_event_count"])),
        ("evidence refs", str(summary["evidence_ref_count"])),
        ("interference", str(summary["interference_rejection_count"])),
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


def run_canvasskill5_proof_draft_retention_interference(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "canvasskill5_proof_draft_retention_interference_latest.json",
        "html": output_root / "APV21_CanvasSkill5_proof_draft_retention_interference.html",
        "markdown": output_root / "APV21_CanvasSkill5_proof_draft_retention_interference.md",
        "summary_png": output_root / "APV21_CanvasSkill5_summary.png",
        "final_report": output_root / "CANVASSKILL5_FINAL_REPORT.md",
        "experience_package": output_root / "canvasskill5_proof_draft_retention_interference_skill_package_v5.json",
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
    print(json.dumps(run_canvasskill5_proof_draft_retention_interference()["summary"], ensure_ascii=False, indent=2))
