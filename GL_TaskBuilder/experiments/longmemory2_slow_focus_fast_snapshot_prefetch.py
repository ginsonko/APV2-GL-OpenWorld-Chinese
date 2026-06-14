from __future__ import annotations

import json
from html import escape
from pathlib import Path

from PIL import Image, ImageDraw

from experiments.longrun0_public_evidence_report import _summary_font
from memory.layered_fidelity import LayeredFidelityMemory, LayeredMemoryConfig


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "longmemory2_slow_focus_fast_snapshot_prefetch"
DESIGN_DOC = ROOT / "docs" / "ColdSave_LongMemory2_slow_focus_fast_snapshot_prefetch_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_LongMemory2_slow_focus_fast_snapshot_prefetch_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_LongMemory2_slow_focus_fast_snapshot_prefetch_landing_report_20260603.md"


def _item(label: str, *, real: float = 1.0, family: str | None = None, source_type: str | None = None) -> dict:
    if family is None:
        if label.startswith("action_feedback::"):
            family = "action_feedback"
        elif label.startswith("action::"):
            family = "action"
        elif label.startswith("feeling::"):
            family = "cognitive_feeling"
        elif label.startswith("skill::"):
            family = "skill"
        elif label.startswith("context::"):
            family = "context"
        else:
            family = "text"
    if source_type is None:
        source_type = "action_feedback" if family == "action_feedback" else ("action_selection" if family == "action" else "state_field")
    return {
        "sa_label": label,
        "display_text": label.split("::")[-1],
        "family": family,
        "source_type": source_type,
        "real_energy": real,
        "virtual_energy": 0.0,
        "cognitive_pressure": real,
        "anchor_meta": {},
    }


def _snapshot(memory_id: str, tick: int, labels: list[str], source_text: str, *, focus_label: str) -> dict:
    return {
        "memory_id": memory_id,
        "tick_index": tick,
        "memory_kind": "state",
        "source_text": source_text,
        "items": [_item(label) for label in labels],
        "state_field_items": [_item(label) for label in labels],
        "focus_labels": [focus_label],
        "slow_focus_peak": {
            "focus_label": focus_label,
            "wave_peak_policy": "slow_focus_points_back_to_fast_state_snapshot",
        },
        "trace_payload": {
            "visible_steps": [
                "fast state field contains many SA",
                "attention selects one wave peak",
                "slow focus stores the peak label",
                "peak keeps origin memory id",
            ],
            "all_sa_policy": "action_feeling_feedback_are_first_class",
        },
    }


def _seed_memory(output_root: Path) -> LayeredFidelityMemory:
    memory = LayeredFidelityMemory(
        output_root / "cold_archive",
        config=LayeredMemoryConfig(hot_keep_ticks=40, hot_capacity=3, prototype_min_support=2),
    )
    for idx in range(4):
        cue_id = f"swim_balance_scene_{idx}"
        outcome_id = f"swim_balance_success_{idx}"
        cue = _snapshot(
            cue_id,
            tick=idx * 3,
            labels=[
                "skill::swim_balance",
                "context::water",
                "sensory::cool_water_pressure",
                "action::coordinate_arms_legs",
                "feeling::body_balance_grasp",
                "feeling::breath_rhythm",
            ],
            source_text=f"swim lesson {idx}: body balance focus in water",
            focus_label="feeling::body_balance_grasp",
        )
        outcome = _snapshot(
            outcome_id,
            tick=idx * 3 + 1,
            labels=[
                "skill::swim_balance",
                "action_feedback::float_success",
                "signal::reward::safe_movement",
                "feeling::flow",
            ],
            source_text=f"swim lesson {idx}: float success follows balance",
            focus_label="action_feedback::float_success",
        )
        memory.add_snapshot(cue, successor_ids=[outcome_id], prototype_key="skill_proto::swim_balance_focus_context")
        memory.add_slow_focus(
            {
                "focus_id": f"slow_focus_balance_{idx}",
                "origin_memory_id": cue_id,
                "focus_label": "feeling::body_balance_grasp",
                "labels": ["skill::swim_balance", "context::water", "feeling::breath_rhythm"],
                "focus_strength": 1.0,
            }
        )
        memory.add_snapshot(outcome, prototype_key="skill_proto::swim_balance_focus_context")
        memory.add_slow_focus(
            {
                "focus_id": f"slow_focus_float_success_{idx}",
                "origin_memory_id": outcome_id,
                "focus_label": "action_feedback::float_success",
                "labels": ["skill::swim_balance", "signal::reward::safe_movement"],
                "focus_strength": 0.9,
            }
        )
    return memory


def _build_payload(output_dir: Path) -> dict:
    memory = _seed_memory(output_dir)
    early_storage = memory.storage_summary()
    cooldown = memory.cool_down(current_tick=5_000)
    after_cool_storage = memory.storage_summary()
    ordinary_query = [
        _item("feeling::body_balance_grasp", real=1.1),
        _item("skill::swim_balance", real=0.9),
    ]
    ordinary_focus = memory.recall_slow_focus_context(ordinary_query, current_tick=5_000, top_k=3, mode="ordinary")
    pressure_query = ordinary_query + [
        _item("feeling::context_needed", real=0.8),
        _item("feeling::successor_unclear", real=0.7),
    ]
    pressure_focus = memory.recall_slow_focus_context(pressure_query, current_tick=5_000, top_k=3, mode="rehab")
    wrong_query = [
        _item("skill::cooking_noodles", real=1.0),
        _item("feeling::context_needed", real=0.7),
    ]
    wrong_focus = memory.recall_slow_focus_context(wrong_query, current_tick=5_000, top_k=3, mode="rehab")
    top_pressure = pressure_focus[0] if pressure_focus else {}
    origin_memory_id = str(top_pressure.get("origin_memory_id", "") or "")
    successors = memory.successors(origin_memory_id, current_tick=5_000, rehydrate=True) if origin_memory_id else []
    summary = {
        "passed": False,
        "hot_after_cool": after_cool_storage["hot_count"],
        "warm_tickets": after_cool_storage["warm_ticket_count"],
        "cold_archives": after_cool_storage["cold_count"],
        "slow_focus_tickets": after_cool_storage["slow_focus_count"],
        "ordinary_prefetched": bool(ordinary_focus and ordinary_focus[0]["prefetched"]),
        "ordinary_promoted": bool(ordinary_focus and ordinary_focus[0]["promoted"]),
        "pressure_prefetched": bool(pressure_focus and pressure_focus[0]["prefetched"]),
        "pressure_promoted": bool(pressure_focus and pressure_focus[0]["promoted"]),
        "pressure_virtual_items": len(pressure_focus[0]["virtual_context_items"]) if pressure_focus else 0,
        "wrong_focus_hits": len(wrong_focus),
        "successor_count": len(successors),
        "next_step": "Math-25",
    }
    virtual_items = pressure_focus[0]["virtual_context_items"] if pressure_focus else []
    labels = {item.get("sa_label") for item in virtual_items}
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "cooldown_moves_origin_snapshots_to_cold": summary["hot_after_cool"] == 0 and summary["cold_archives"] >= 8,
        "slow_focus_tickets_survive": summary["slow_focus_tickets"] >= 8,
        "ordinary_focus_prefetches_cold_snapshot": summary["ordinary_prefetched"] is True,
        "ordinary_focus_does_not_promote_context": summary["ordinary_promoted"] is False,
        "pressure_focus_promotes_virtual_context": summary["pressure_prefetched"] is True and summary["pressure_promoted"] is True and summary["pressure_virtual_items"] >= 4,
        "virtual_context_is_not_real_input": bool(virtual_items) and all(float(item.get("real_energy", 1.0) or 0.0) == 0.0 for item in virtual_items),
        "all_sa_first_class_in_virtual_context": {"action::coordinate_arms_legs", "feeling::body_balance_grasp"}.issubset(labels),
        "wrong_focus_does_not_load_unrelated_snapshot": summary["wrong_focus_hits"] == 0,
        "successor_can_expand_after_pressure_prefetch": summary["successor_count"] >= 1,
    }
    summary["passed"] = all(pass_conditions.values())
    summary["pass_conditions"] = pass_conditions
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 LongMemory-2 慢焦点索引与快快照预取",
        "purpose": "验证慢系统注意焦点可作为快系统冷状态池快照的波峰索引: 普通召回只预取, 有上下文/复健压力时才提升低强度虚上下文。",
        "episode": {
            "early_storage": early_storage,
            "cooldown": cooldown,
            "after_cool_storage": after_cool_storage,
            "ordinary_focus": ordinary_focus,
            "pressure_focus": pressure_focus,
            "wrong_focus": wrong_focus,
            "successors": successors,
        },
        "summary": summary,
        "plain_explanation": {
            "beginner": "慢系统想起一个焦点时, 可以顺着焦点找到当时的快系统状态场快照; 普通时候只是预取, 真需要复健或上下文时才让旧场景变清晰。",
            "boundary": "预取不是注入。旧快照不会覆盖当前状态池; 被提升的也只是低强度 virtual_context_items。",
            "philosophy": "这保持了 all-SA 一等公民和时间适用性衰减, 也避免把慢系统焦点变成隐藏任务队列。",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    checks = "".join(f"<li class='{str(v).lower()}'>{escape(k)}: <b>{escape(str(v))}</b></li>" for k, v in summary["pass_conditions"].items())
    ordinary = payload["episode"]["ordinary_focus"][0] if payload["episode"]["ordinary_focus"] else {}
    pressure = payload["episode"]["pressure_focus"][0] if payload["episode"]["pressure_focus"] else {}
    virtual_items = "".join(f"<li>{escape(str(item.get('sa_label', '')))} real={item.get('real_energy')} virtual={item.get('virtual_energy')}</li>" for item in pressure.get("virtual_context_items", []))
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 LongMemory-2 慢焦点索引与快快照预取</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f7f8fb;color:#17202a}}header{{padding:34px 44px;background:#eef5fb;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(5,minmax(130px,1fr));gap:12px;margin-top:18px}}.metric,.panel{{background:white;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;color:#245f8f;font-size:24px;margin-top:8px}}.panel{{margin-bottom:18px}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 LongMemory-2 慢焦点索引与快快照预取</h1><p>{escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">慢焦点<b>{summary['slow_focus_tickets']}</b></div><div class="metric">普通提升<b>{summary['ordinary_promoted']}</b></div><div class="metric">压力提升<b>{summary['pressure_promoted']}</b></div><div class="metric">无关命中<b>{summary['wrong_focus_hits']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{escape(payload['plain_explanation']['beginner'])}</p><p>{escape(payload['plain_explanation']['boundary'])}</p><p>{escape(payload['plain_explanation']['philosophy'])}</p></section>
<section class="panel"><h2>普通慢焦点召回</h2><p>focus={escape(str(ordinary.get('focus_label', '')))} tier={escape(str(ordinary.get('tier', '')))} prefetched={escape(str(ordinary.get('prefetched', '')))} promoted={escape(str(ordinary.get('promoted', '')))}</p></section>
<section class="panel"><h2>上下文压力召回</h2><p>focus={escape(str(pressure.get('focus_label', '')))} tier={escape(str(pressure.get('tier', '')))} prefetched={escape(str(pressure.get('prefetched', '')))} promoted={escape(str(pressure.get('promoted', '')))}</p><ul>{virtual_items}</ul></section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 LongMemory-2 慢焦点索引与快快照预取",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- 冷却后 hot: {summary['hot_after_cool']}",
        f"- warm tickets: {summary['warm_tickets']}",
        f"- cold archives: {summary['cold_archives']}",
        f"- slow focus tickets: {summary['slow_focus_tickets']}",
        f"- ordinary prefetched/promoted: {summary['ordinary_prefetched']} / {summary['ordinary_promoted']}",
        f"- pressure prefetched/promoted: {summary['pressure_prefetched']} / {summary['pressure_promoted']}",
        f"- pressure virtual items: {summary['pressure_virtual_items']}",
        f"- wrong focus hits: {summary['wrong_focus_hits']}",
        "",
        "## 原理",
        "",
        payload["plain_explanation"]["beginner"],
        "",
        payload["plain_explanation"]["boundary"],
        "",
        "## 验收条件",
    ]
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", "LongMemory-2 通过后, 再推进 Math-25 一元一次方程/列方程前置积木。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f7f8fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#eef5fb")
    draw.text((42, 28), "APV2.1 LongMemory-2 慢焦点 -> 快快照", fill="#17202a", font=title_font)
    draw.text((46, 78), "slow focus wave peak index -> cold snapshot prefetch -> virtual context under pressure", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("slow focus tickets", str(summary["slow_focus_tickets"])),
        ("ordinary prefetched/promoted", f"{summary['ordinary_prefetched']} / {summary['ordinary_promoted']}"),
        ("pressure prefetched/promoted", f"{summary['pressure_prefetched']} / {summary['pressure_promoted']}"),
        ("wrong focus hits", str(summary["wrong_focus_hits"])),
        ("virtual items", str(summary["pressure_virtual_items"])),
    ]
    y = 160
    for key, value in rows:
        draw.rounded_rectangle((70, y, 1210, y + 58), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((92, y + 18), f"{key}: {value}", fill="#17202a", font=font)
        y += 72
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_longmemory2_slow_focus_fast_snapshot_prefetch(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "longmemory2_slow_focus_fast_snapshot_prefetch_latest.json",
        "html": output_root / "APV21_LongMemory2_slow_focus_fast_snapshot_prefetch.html",
        "markdown": output_root / "APV21_LongMemory2_slow_focus_fast_snapshot_prefetch.md",
        "summary_png": output_root / "APV21_LongMemory2_summary.png",
        "final_report": output_root / "LONGMEMORY2_FINAL_REPORT.md",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    markdown = _markdown(payload)
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    files["html"].write_text(_html(payload), encoding="utf-8")
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    FINAL_REPORT_DOC.write_text(markdown, encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    return payload


if __name__ == "__main__":
    print(json.dumps(run_longmemory2_slow_focus_fast_snapshot_prefetch()["summary"], ensure_ascii=False, indent=2))
