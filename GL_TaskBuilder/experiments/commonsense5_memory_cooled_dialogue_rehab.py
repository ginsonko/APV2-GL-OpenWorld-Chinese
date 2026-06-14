from __future__ import annotations

import json
from collections import defaultdict
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER
from memory.layered_fidelity import LayeredFidelityMemory, LayeredMemoryConfig


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "commonsense5_memory_cooled_dialogue_rehab"
DESIGN_DOC = ROOT / "docs" / "ColdSave_CommonSense5_memory_cooled_dialogue_rehab_design_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_CommonSense5_memory_cooled_dialogue_rehab_landing_report_20260603.md"
SOURCE_JSON = ROOT / "experiments" / "commonsense4_open_dialogue_long_retention" / "commonsense4_open_dialogue_long_retention_latest.json"

PACKAGE_POLICY = "memory_cooled_dialogue_rehab_process_trace_only_v5"
SCHEMA_ID = "commonsense_memory_rehab_package/v5"


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _round4(value: float) -> float:
    return round(float(value), 4)


def _item(label: str, *, real: float = 1.0, family: str | None = None, source_type: str | None = None, meta: dict | None = None) -> dict:
    if family is None:
        if label.startswith("action_feedback::"):
            family = "action_feedback"
        elif label.startswith("action::"):
            family = "action"
        elif label.startswith("feeling::"):
            family = "cognitive_feeling"
        elif label.startswith("intent::"):
            family = "intent"
        elif label.startswith("object::"):
            family = "object"
        elif label.startswith("style::"):
            family = "expression_style"
        elif label.startswith("move::"):
            family = "response_move"
        else:
            family = "context"
    if source_type is None:
        source_type = "dialogue_process_state"
    return {
        "sa_label": label,
        "display_text": label.split("::")[-1],
        "family": family,
        "source_type": source_type,
        "real_energy": real,
        "virtual_energy": 0.0,
        "cognitive_pressure": real,
        "anchor_meta": dict(meta or {}),
    }


def _clean_token(value: Any) -> str:
    text = str(value or "").strip().lower()
    return "".join(ch if ch.isalnum() else "_" for ch in text).strip("_") or "unknown"


def _source_cases() -> list[dict]:
    payload = json.loads(SOURCE_JSON.read_text(encoding="utf-8"))
    selected_by_intent: dict[str, list[dict]] = defaultdict(list)
    for case in payload["practice_cases"]:
        intent = str(case.get("intent", ""))
        if len(selected_by_intent[intent]) < 2:
            selected_by_intent[intent].append(case)
        if len(selected_by_intent) >= 23 and all(len(rows) >= 2 for rows in selected_by_intent.values()):
            break
    cases = [case for intent in sorted(selected_by_intent) for case in selected_by_intent[intent]]
    return cases


def _snapshot_from_case(case: dict, index: int) -> tuple[dict, dict]:
    intent = _clean_token(case["intent"])
    anchor_items = [f"context::{_clean_token(key)}::{_clean_token(value)}" for key, value in dict(case.get("anchors", {})).items()]
    object_items = [f"object::{_clean_token(obj)}" for obj in case.get("objects", [])[:4]]
    move_items = [f"move::{_clean_token(move)}" for move in case.get("final_moves", [])]
    feeling_items = [f"feeling::{_clean_token(channel)}" for channel in sorted((case.get("feeling_channels") or {}).keys())[:6]]
    style = case.get("expression_style_event", {}).get("style_profile", {})
    style_items = [
        f"style::opener_{style.get('opener_index', 0)}",
        f"style::bridge_{style.get('bridge_index', 0)}",
        f"style::closer_{style.get('closer_index', 0)}",
    ]
    labels = [
        "skill::daily_dialogue_response_move",
        "skill::commonsense4_open_dialogue",
        "memory_kind::dialogue_process_state",
        f"intent::{intent}",
        "action::compose_from_response_moves",
        "action::reread_before_commit",
        *anchor_items,
        *object_items,
        *move_items,
        *feeling_items,
        *style_items,
        "action_feedback::answer_free_reward_or_repair",
    ]
    snapshot = {
        "memory_id": f"commonsense5_case_{index:03d}_{intent}",
        "tick_index": index * 3,
        "memory_kind": "dialogue_process_state",
        "source_text": f"CommonSense-4 cooled process for intent={intent}",
        "items": [_item(label, meta={"source_case_id": case["case_id"]}) for label in labels],
        "state_field_items": [_item(label, meta={"source_case_id": case["case_id"]}) for label in labels],
        "focus_labels": ["skill::daily_dialogue_response_move", f"intent::{intent}", "action::compose_from_response_moves"],
        "trace_payload": {
            "source_case_id": case["case_id"],
            "turn_count": len(case.get("turns", [])),
            "intent": case["intent"],
            "anchors": case.get("anchors", {}),
            "objects": case.get("objects", []),
            "final_moves": case.get("final_moves", []),
            "required_moves": case.get("required_moves", []),
            "style_profile": style,
            "quality_channels": case.get("feeling_channels", {}),
            "feedback_answer_payload": [event.get("answer_payload") for event in case.get("feedback_events", [])],
            "stored_reply_text": None,
            "final_reply_removed": True,
            "policy": "retain_process_not_reply_text",
        },
    }
    outcome = {
        "memory_id": f"commonsense5_outcome_{index:03d}_{intent}",
        "tick_index": index * 3 + 1,
        "memory_kind": "dialogue_process_outcome",
        "source_text": f"CommonSense-4 answer-free outcome for intent={intent}",
        "items": [
            _item("skill::daily_dialogue_response_move"),
            _item(f"intent::{intent}"),
            _item("action_feedback::final_correct"),
            _item("signal::reward::answer_free"),
            _item("feeling::reply_move_closure"),
            _item("feeling::experience_retained"),
        ],
        "state_field_items": [
            _item("skill::daily_dialogue_response_move"),
            _item(f"intent::{intent}"),
            _item("action_feedback::final_correct"),
            _item("signal::reward::answer_free"),
            _item("feeling::reply_move_closure"),
            _item("feeling::experience_retained"),
        ],
        "focus_labels": ["action_feedback::final_correct"],
        "trace_payload": {
            "source_case_id": case["case_id"],
            "answer_payload": None,
            "successor_policy": "reward_strengthens_process_not_reply_text",
        },
    }
    return snapshot, outcome


def _seed_memory(output_root: Path) -> tuple[LayeredFidelityMemory, list[dict]]:
    memory = LayeredFidelityMemory(
        output_root / "cold_archive",
        config=LayeredMemoryConfig(hot_keep_ticks=35, hot_capacity=5, prototype_min_support=4),
    )
    cases = _source_cases()
    for index, case in enumerate(cases):
        snapshot, outcome = _snapshot_from_case(case, index)
        memory.add_snapshot(snapshot, successor_ids=[outcome["memory_id"]], prototype_key="skill_proto::daily_dialogue_response_move_rehab")
        memory.add_slow_focus(
            {
                "focus_id": f"commonsense5_focus_{index:03d}_{_clean_token(case['intent'])}",
                "origin_memory_id": snapshot["memory_id"],
                "focus_label": f"intent::{_clean_token(case['intent'])}",
                "labels": [
                    "skill::daily_dialogue_response_move",
                    "skill::commonsense4_open_dialogue",
                    f"intent::{_clean_token(case['intent'])}",
                    "action::compose_from_response_moves",
                    "feeling::reply_move_closure",
                ],
                "focus_strength": 1.05,
            }
        )
        memory.add_snapshot(outcome, prototype_key="skill_proto::daily_dialogue_response_move_rehab")
    return memory, cases


def _query_for_case(case: dict, *, pressure: bool = False, control_only: bool = False) -> list[dict]:
    if control_only:
        return [
            _item("feeling::rehabilitation_need", real=1.0),
            _item("action::replay_episode", real=0.9),
        ]
    items = [
        _item("skill::daily_dialogue_response_move", real=1.2),
        _item("skill::commonsense4_open_dialogue", real=1.1),
        _item("memory_kind::dialogue_process_state", real=1.1),
        _item(f"intent::{_clean_token(case['intent'])}", real=1.0),
        _item("action::compose_from_response_moves", real=0.95),
        _item("action::reread_before_commit", real=0.85),
    ]
    anchors = list(dict(case.get("anchors", {})).items())
    if anchors:
        key, value = anchors[0]
        items.append(_item(f"context::{_clean_token(key)}::{_clean_token(value)}", real=0.9))
    if pressure:
        items.extend(
            [
                _item("feeling::rehabilitation_need", real=0.9),
                _item("feeling::context_needed", real=0.85),
                _item("action::replay_episode", real=0.8),
            ]
        )
    return items


def _recovered_moves(payload: dict | None) -> list[str]:
    if not payload:
        return []
    trace = payload.get("trace_payload", {})
    return list(trace.get("final_moves", []) or [])


def _build_payload(output_root: Path) -> dict:
    memory, cases = _seed_memory(output_root)
    early_storage = memory.storage_summary()
    cooldown = memory.cool_down(current_tick=12_000)
    after_cool = memory.storage_summary()
    probe_case = next(case for case in cases if case["intent"] == "unclear_reference")
    ordinary = memory.recall(_query_for_case(probe_case), current_tick=12_000, top_k=4, mode="ordinary")
    control_only = memory.recall(_query_for_case(probe_case, control_only=True), current_tick=12_000, top_k=4, mode="rehab")
    rehab = memory.recall(_query_for_case(probe_case, pressure=True), current_tick=12_000, top_k=4, mode="rehab")
    slow_ordinary = memory.recall_slow_focus_context(_query_for_case(probe_case), current_tick=12_000, top_k=3, mode="ordinary")
    slow_pressure = memory.recall_slow_focus_context(_query_for_case(probe_case, pressure=True), current_tick=12_000, top_k=3, mode="rehab")
    top_rehab = next(
        (
            row
            for row in rehab
            if row.get("rehydrated")
            and (row.get("rehydrated_payload") or {}).get("trace_payload", {}).get("policy") == "retain_process_not_reply_text"
        ),
        rehab[0] if rehab else {},
    )
    successor_rows = memory.successors(str(top_rehab.get("memory_id", "") or ""), current_tick=12_000, rehydrate=True) if top_rehab else []
    rewarm = memory.rewarm(str(top_rehab.get("memory_id", "") or ""), current_tick=12_010) if top_rehab else {"rewarmed": False}
    after_rewarm = memory.recall(_query_for_case(probe_case), current_tick=12_011, top_k=3, mode="ordinary")
    recovered = _recovered_moves(top_rehab.get("rehydrated_payload"))
    required = set(probe_case.get("required_moves", []))
    recovered_set = set(recovered)
    slow_virtual = slow_pressure[0]["virtual_context_items"] if slow_pressure else []
    slow_labels = {item.get("sa_label") for item in slow_virtual}
    ordinary_rehydrated = any(row.get("rehydrated") for row in ordinary)
    rehab_rehydrated = any(row.get("rehydrated") for row in rehab)
    package = {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 CommonSense-5 memory-cooled dialogue rehab",
        "schema_id": SCHEMA_ID,
        "policy": PACKAGE_POLICY,
        "source_json": str(SOURCE_JSON),
        "selected_case_count": len(cases),
        "selected_intents": sorted({case["intent"] for case in cases}),
        "cooldown": cooldown,
        "storage_summary": after_cool,
        "ordinary_recall": ordinary,
        "control_only_recall": control_only,
        "rehab_recall": rehab,
        "slow_focus_ordinary": slow_ordinary,
        "slow_focus_pressure": slow_pressure,
        "successor_rows": successor_rows,
        "rewarm": rewarm,
        "after_rewarm_recall": after_rewarm,
        "recovered_process": {
            "source_case_id": probe_case["case_id"],
            "intent": probe_case["intent"],
            "required_moves": list(probe_case.get("required_moves", [])),
            "recovered_moves": recovered,
            "recovered_all_required_moves": required.issubset(recovered_set),
            "recovered_style_profile": (top_rehab.get("rehydrated_payload") or {}).get("trace_payload", {}).get("style_profile", {}),
            "stored_reply_text": (top_rehab.get("rehydrated_payload") or {}).get("trace_payload", {}).get("stored_reply_text"),
        },
        "skill_growth_theory": {
            "memory_route": "hot process snapshot -> warm ticket -> slow focus ticket -> cold archive -> rehab rehydrate -> successor expansion -> rewarm",
            "teacher_role": "no teacher answer is used; source CommonSense-4 feedback already had answer_payload=None",
            "not_a_reply_cache": "cooled snapshots remove final reply text and retain response moves, style profile, feelings, feedback, and successor links",
        },
    }
    package_path = output_root / "commonsense5_memory_rehab_package_v5.json"
    package_path.write_text(json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8")
    package_text = package_path.read_text(encoding="utf-8")
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "source_commonsense4_passed": json.loads(SOURCE_JSON.read_text(encoding="utf-8"))["summary"]["passed"],
        "selected_case_count_at_least_32": len(cases) >= 32,
        "intent_coverage_is_23": len({case["intent"] for case in cases}) == 23,
        "cooldown_moves_hot_to_cold": after_cool["hot_count"] == 0 and after_cool["cold_count"] >= len(cases),
        "warm_tickets_survive": after_cool["warm_ticket_count"] >= len(cases) * 2,
        "slow_focus_tickets_survive": after_cool["slow_focus_count"] >= len(cases),
        "ordinary_recall_finds_without_rehydrating": bool(ordinary) and not ordinary_rehydrated,
        "control_only_does_not_recall": control_only == [],
        "rehab_rehydrates_cold_payload": rehab_rehydrated,
        "slow_focus_prefetches_without_promoting": bool(slow_ordinary) and slow_ordinary[0]["prefetched"] is True and slow_ordinary[0]["promoted"] is False,
        "slow_focus_pressure_promotes_virtual_context": bool(slow_pressure) and slow_pressure[0]["promoted"] is True and len(slow_virtual) >= 6,
        "virtual_context_has_zero_real_energy": bool(slow_virtual) and all(float(item.get("real_energy", 1.0) or 0.0) == 0.0 for item in slow_virtual),
        "all_sa_dialogue_material_prefetched": {"action::compose_from_response_moves", f"intent::{_clean_token(probe_case['intent'])}"}.issubset(slow_labels),
        "successor_expands_after_rehab": bool(successor_rows) and any(row.get("payload") for row in successor_rows),
        "rewarm_restores_hot_access": rewarm.get("rewarmed") is True and bool(after_rewarm) and after_rewarm[0]["tier"] == "hot",
        "recovered_moves_cover_required_moves": required.issubset(recovered_set),
        "feedback_payloads_empty": all(event.get("answer_payload") is None for case in cases for event in case.get("feedback_events", [])),
        "no_final_reply_text_in_package": all(case.get("final_reply", "") not in package_text for case in cases),
        "package_persisted": package_path.exists() and package_path.stat().st_size > 1000,
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in package_text and "\ufffd" not in package_text and all(marker not in package_text for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "selected_case_count": len(cases),
        "intent_count": len({case["intent"] for case in cases}),
        "hot_after_cool": after_cool["hot_count"],
        "warm_tickets": after_cool["warm_ticket_count"],
        "cold_archives": after_cool["cold_count"],
        "slow_focus_tickets": after_cool["slow_focus_count"],
        "compression_ratio": after_cool["compression_ratio"],
        "ordinary_recall_count": len(ordinary),
        "ordinary_rehydrated_count": sum(1 for row in ordinary if row.get("rehydrated")),
        "control_only_hits": len(control_only),
        "rehab_rehydrated_count": sum(1 for row in rehab if row.get("rehydrated")),
        "slow_ordinary_promoted": bool(slow_ordinary and slow_ordinary[0]["promoted"]),
        "slow_pressure_promoted": bool(slow_pressure and slow_pressure[0]["promoted"]),
        "virtual_context_item_count": len(slow_virtual),
        "successor_count": len(successor_rows),
        "rewarmed": bool(rewarm.get("rewarmed")),
        "recovered_moves": recovered,
        "experience_package_path": str(package_path.resolve()),
        "next_step": "CommonSense-6_dialogue_fatigue_or_Math-29_geometry_prebricks",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 CommonSense-5 memory-cooled dialogue rehab",
        "purpose": "CommonSense-5 tests whether the CommonSense-4 daily-dialogue process remains recallable after cooling into layered memory and can be rehabilitated without teacher answers or final-reply caches.",
        "episode": {
            "early_storage": early_storage,
            "cooldown": cooldown,
            "after_cool_storage": after_cool,
            "probe_case": {
                "case_id": probe_case["case_id"],
                "intent": probe_case["intent"],
                "turns": probe_case["turns"],
                "required_moves": probe_case["required_moves"],
            },
            "ordinary_recall": ordinary,
            "control_only_recall": control_only,
            "rehab_recall": rehab,
            "slow_focus_ordinary": slow_ordinary,
            "slow_focus_pressure": slow_pressure,
            "successor_rows": successor_rows,
            "rewarm": rewarm,
            "after_rewarm_recall": after_rewarm,
            "package": package,
        },
        "summary": summary,
        "plain_explanation": {
            "beginner": "AP has already practiced daily replies in CommonSense-4. CommonSense-5 cools selected process memories out of hot memory, then checks whether a later clue can recover the old method.",
            "cold_recall": "Cold archives are not useless storage. Warm tickets and slow-focus tickets keep the searchable entry points; rehab or context pressure can rehydrate the full process only when content anchors match.",
            "teacher_boundary": "No corrected reply or teacher answer is provided. The recovered material is response moves, style profile, feelings, feedback, and successor links.",
            "not_current_reality": "Prefetched old snapshots are virtual context candidates with real_energy=0. They can help recall but do not overwrite current sensory state.",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    ordinary = "".join(f"<li>{_html_escape(row.get('memory_id'))} tier={_html_escape(row.get('tier'))} score={_html_escape(row.get('score'))} rehydrated={_html_escape(row.get('rehydrated'))}</li>" for row in payload["episode"]["ordinary_recall"])
    rehab = "".join(f"<li>{_html_escape(row.get('memory_id'))} tier={_html_escape(row.get('tier'))} score={_html_escape(row.get('score'))} rehydrated={_html_escape(row.get('rehydrated'))}</li>" for row in payload["episode"]["rehab_recall"])
    virtual = "".join(f"<li>{_html_escape(item.get('sa_label'))} real={_html_escape(item.get('real_energy'))} virtual={_html_escape(item.get('virtual_energy'))}</li>" for item in (payload["episode"]["slow_focus_pressure"][0]["virtual_context_items"] if payload["episode"]["slow_focus_pressure"] else []))
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 CommonSense-5 Memory-Cooled Dialogue Rehab</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#edf7f5;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:18px}}.metric,.panel{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 CommonSense-5 Memory-Cooled Dialogue Rehab</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">Result<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">Cases / intents<b>{summary['selected_case_count']} / {summary['intent_count']}</b></div><div class="metric">Warm / cold<b>{summary['warm_tickets']} / {summary['cold_archives']}</b></div><div class="metric">Slow focus<b>{summary['slow_focus_tickets']}</b></div><div class="metric">Virtual items<b>{summary['virtual_context_item_count']}</b></div><div class="metric">Recovered moves<b>{len(summary['recovered_moves'])}</b></div></div></header>
<main>
<section class="panel"><h2>Boundary</h2><p>{_html_escape(payload['plain_explanation']['beginner'])}</p><p>{_html_escape(payload['plain_explanation']['cold_recall'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['not_current_reality'])}</p></section>
<section class="panel"><h2>Probe Case</h2><p><code>{_html_escape(payload['episode']['probe_case']['case_id'])}</code> intent: <b>{_html_escape(payload['episode']['probe_case']['intent'])}</b></p><ol>{''.join(f'<li>{_html_escape(turn)}</li>' for turn in payload['episode']['probe_case']['turns'])}</ol><p>Recovered moves: <code>{_html_escape(', '.join(summary['recovered_moves']))}</code></p></section>
<section class="panel"><h2>Ordinary Recall</h2><p>Ordinary recall should find warm tickets but not rehydrate cold payload.</p><ul>{ordinary}</ul></section>
<section class="panel"><h2>Rehab Recall</h2><p>Content anchors plus rehab/context pressure can rehydrate cold payload and expand successor traces.</p><ul>{rehab}</ul></section>
<section class="panel"><h2>Slow-Focus Virtual Context</h2><p>Pressure recall exposes virtual context candidates only; real_energy remains 0.</p><ul>{virtual}</ul></section>
<section class="panel"><h2>Acceptance Conditions</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 CommonSense-5 Memory-Cooled Dialogue Rehab",
        "",
        payload["purpose"],
        "",
        "## Result",
        "",
        f"- Overall: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- Selected cases / intents: {summary['selected_case_count']} / {summary['intent_count']}",
        f"- Hot after cool: {summary['hot_after_cool']}",
        f"- Warm tickets / cold archives: {summary['warm_tickets']} / {summary['cold_archives']}",
        f"- Slow-focus tickets: {summary['slow_focus_tickets']}",
        f"- Compression ratio: {summary['compression_ratio']}",
        f"- Ordinary rehydrated count: {summary['ordinary_rehydrated_count']}",
        f"- Rehab rehydrated count: {summary['rehab_rehydrated_count']}",
        f"- Slow ordinary promoted: {summary['slow_ordinary_promoted']}",
        f"- Slow pressure promoted: {summary['slow_pressure_promoted']}",
        f"- Virtual context items: {summary['virtual_context_item_count']}",
        f"- Successor count: {summary['successor_count']}",
        f"- Rewarmed: {summary['rewarmed']}",
        f"- Recovered moves: `{', '.join(summary['recovered_moves'])}`",
        f"- Experience package: `{summary['experience_package_path']}`",
        "",
        "## Boundary",
        "",
        payload["plain_explanation"]["beginner"],
        "",
        payload["plain_explanation"]["cold_recall"],
        "",
        payload["plain_explanation"]["teacher_boundary"],
        "",
        payload["plain_explanation"]["not_current_reality"],
        "",
        "## Acceptance Conditions",
    ]
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8faf9")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(28)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#edf7f5")
    draw.text((42, 28), "APV2.1 CommonSense-5 Memory-Cooled Dialogue Rehab", fill="#17202a", font=title_font)
    draw.text((46, 78), "CommonSense-4 process -> warm ticket -> cold archive -> rehab rehydrate -> rewarm", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("cases / intents", f"{summary['selected_case_count']} / {summary['intent_count']}"),
        ("warm / cold", f"{summary['warm_tickets']} / {summary['cold_archives']}"),
        ("slow focus", str(summary["slow_focus_tickets"])),
        ("ordinary rehydrated", str(summary["ordinary_rehydrated_count"])),
        ("rehab rehydrated", str(summary["rehab_rehydrated_count"])),
        ("virtual items", str(summary["virtual_context_item_count"])),
        ("rewarmed", str(summary["rewarmed"])),
    ]
    x = 52
    y = 150
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 350, y + 62), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 10), label, fill="#4d5e6c", font=font)
        draw.text((x + 205, y + 10), value, fill="#176b56", font=font)
        y += 76
        if y > 610:
            y = 150
            x += 390
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_commonsense5_memory_cooled_dialogue_rehab(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "commonsense5_memory_cooled_dialogue_rehab_latest.json",
        "html": output_root / "APV21_CommonSense5_memory_cooled_dialogue_rehab.html",
        "markdown": output_root / "APV21_CommonSense5_memory_cooled_dialogue_rehab.md",
        "summary_png": output_root / "APV21_CommonSense5_summary.png",
        "final_report": FINAL_REPORT_DOC if output_dir is None else output_root / "ColdSave_CommonSense5_memory_cooled_dialogue_rehab_landing_report_20260603.md",
        "experience_package": Path(payload["summary"]["experience_package_path"]),
    }
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown = _markdown(payload)
    files["html"].write_text(_html(payload), encoding="utf-8")
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    return payload


if __name__ == "__main__":
    print(json.dumps(run_commonsense5_memory_cooled_dialogue_rehab()["summary"], ensure_ascii=False, indent=2))
