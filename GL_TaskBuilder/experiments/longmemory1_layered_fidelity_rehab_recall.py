from __future__ import annotations

import json
from html import escape
from pathlib import Path

from PIL import Image, ImageDraw

from experiments.longrun0_public_evidence_report import _summary_font
from memory.layered_fidelity import LayeredFidelityMemory, LayeredMemoryConfig


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "longmemory1_layered_fidelity_rehab_recall"
DESIGN_DOC = ROOT / "docs" / "ColdSave_LongMemory1_layered_fidelity_rehab_recall_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_LongMemory1_layered_fidelity_rehab_recall_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_LongMemory1_layered_fidelity_rehab_recall_landing_report_20260603.md"


def _item(label: str, *, real: float = 1.0, family: str | None = None, source_type: str | None = None, meta: dict | None = None) -> dict:
    if family is None:
        if label.startswith("action_feedback::"):
            family = "action_feedback"
        elif label.startswith("action::"):
            family = "action"
        elif label.startswith("feeling::"):
            family = "cognitive_feeling"
        else:
            family = "text"
    if source_type is None:
        source_type = "action_feedback" if family == "action_feedback" else ("action_selection" if family == "action" else "external_text")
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


def _snapshot(memory_id: str, tick: int, labels: list[str], source_text: str) -> dict:
    return {
        "memory_id": memory_id,
        "tick_index": tick,
        "memory_kind": "state",
        "source_text": source_text,
        "items": [_item(label) for label in labels],
        "state_field_items": [_item(label) for label in labels],
        "focus_labels": [label for label in labels if label.startswith("action::") or label.startswith("feeling::")],
        "trace_payload": {
            "visible_steps": [
                "read current cue",
                "recall old process",
                "perform action sequence",
                "observe action_feedback",
                "store successor trace",
            ],
            "all_sa_policy": "action_feeling_feedback_are_first_class",
        },
    }


def _build_episode(output_root: Path) -> dict:
    memory = LayeredFidelityMemory(
        output_root / "cold_archive",
        config=LayeredMemoryConfig(hot_keep_ticks=50, hot_capacity=4, prototype_min_support=3),
    )
    lessons = []
    for idx in range(5):
        cue_id = f"swim_cue_{idx}"
        outcome_id = f"swim_success_{idx}"
        cue = _snapshot(
            cue_id,
            tick=idx * 2,
            labels=[
                "skill::swim_balance",
                "context::water",
                "action::coordinate_arms_legs",
                "feeling::body_balance_grasp",
                "feeling::breath_rhythm",
            ],
            source_text=f"old swim lesson {idx}: body balance and breath rhythm",
        )
        outcome = _snapshot(
            outcome_id,
            tick=idx * 2 + 1,
            labels=[
                "skill::swim_balance",
                "action_feedback::float_success",
                "signal::reward::safe_movement",
                "feeling::flow",
            ],
            source_text=f"old swim lesson {idx}: float success reward",
        )
        memory.add_snapshot(cue, successor_ids=[outcome_id], prototype_key="skill_proto::swim_balance_breath_kick")
        memory.add_snapshot(outcome, prototype_key="skill_proto::swim_balance_breath_kick")
        lessons.append({"cue": cue_id, "outcome": outcome_id})

    early_storage = memory.storage_summary()
    cooldown = memory.cool_down(current_tick=5_000)
    after_cool_storage = memory.storage_summary()

    ordinary_query = [
        _item("skill::swim_balance", real=1.2),
        _item("context::water", real=1.0),
    ]
    ordinary = memory.recall(ordinary_query, current_tick=5_000, top_k=3, mode="ordinary")

    control_only_query = [
        _item("feeling::rehabilitation_need", real=0.9),
        _item("action::replay_episode", real=0.8),
    ]
    control_only = memory.recall(control_only_query, current_tick=5_000, top_k=3, mode="rehab")

    rehab_query = [
        _item("skill::swim_balance", real=1.2),
        _item("context::water", real=1.0),
        _item("feeling::rehabilitation_need", real=0.9),
        _item("action::replay_episode", real=0.8),
    ]
    rehab = memory.recall(rehab_query, current_tick=5_000, top_k=3, mode="rehab")
    top_rehab = rehab[0] if rehab else {}
    successor_before_rewarm = memory.successors(str(top_rehab.get("memory_id", "") or ""), current_tick=5_000, rehydrate=True) if top_rehab else []
    rewarm = memory.rewarm(str(top_rehab.get("memory_id", "") or ""), current_tick=5_010) if top_rehab else {"rewarmed": False}
    after_rewarm = memory.recall(ordinary_query, current_tick=5_011, top_k=3, mode="ordinary")
    final_storage = memory.storage_summary()

    return {
        "lessons": lessons,
        "early_storage": early_storage,
        "cooldown": cooldown,
        "after_cool_storage": after_cool_storage,
        "ordinary_recall": ordinary,
        "control_only_recall": control_only,
        "rehab_recall": rehab,
        "successor_before_rewarm": successor_before_rewarm,
        "rewarm": rewarm,
        "after_rewarm_recall": after_rewarm,
        "final_storage": final_storage,
        "prototypes": memory.prototypes,
    }


def _build_payload(output_root: Path) -> dict:
    episode = _build_episode(output_root)
    ordinary_loaded = any(row.get("rehydrated") for row in episode["ordinary_recall"])
    rehab_loaded = any(row.get("rehydrated") for row in episode["rehab_recall"])
    successor_payload_loaded = any(row.get("payload") for row in episode["successor_before_rewarm"])
    after_rewarm_top = episode["after_rewarm_recall"][0] if episode["after_rewarm_recall"] else {}
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "cooldown_moves_hot_to_cold": episode["cooldown"]["cold_count"] >= 5 and episode["after_cool_storage"]["hot_count"] == 0,
        "compression_saves_space": episode["after_cool_storage"]["compression_ratio"] < 0.82,
        "warm_ticket_survives_cooling": episode["after_cool_storage"]["warm_ticket_count"] >= 10,
        "ordinary_recall_finds_old_skill_without_full_load": bool(episode["ordinary_recall"]) and not ordinary_loaded,
        "control_rehab_cues_do_not_replace_content_anchor": not episode["control_only_recall"],
        "rehab_recall_rehydrates_cold_payload": rehab_loaded,
        "successor_rehydrates_for_c_recall": successor_payload_loaded,
        "prototype_distilled_from_repetition": bool(episode["prototypes"]) and next(iter(episode["prototypes"].values()))["support"] >= 3,
        "rewarm_restores_hot_access": episode["rewarm"].get("rewarmed") is True and after_rewarm_top.get("tier") == "hot",
        "all_sa_first_class_preserved": any("action::coordinate_arms_legs" in row.get("labels", []) and "feeling::breath_rhythm" in row.get("labels", []) for row in episode["ordinary_recall"]),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "pass_conditions": pass_conditions,
        "hot_after_cool": episode["after_cool_storage"]["hot_count"],
        "warm_tickets": episode["after_cool_storage"]["warm_ticket_count"],
        "cold_archives": episode["after_cool_storage"]["cold_count"],
        "prototype_count": episode["after_cool_storage"]["prototype_count"],
        "compression_ratio": episode["after_cool_storage"]["compression_ratio"],
        "ordinary_top_tier": episode["ordinary_recall"][0]["tier"] if episode["ordinary_recall"] else "",
        "control_only_hits": len(episode["control_only_recall"]),
        "rehab_top_tier": episode["rehab_recall"][0]["tier"] if episode["rehab_recall"] else "",
        "successor_count": len(episode["successor_before_rewarm"]),
        "next_step": "Math-25",
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 LongMemory-1 分层保真记忆与复健召回",
        "purpose": "验证冷层不是死备份: 旧经验冷却后仍可通过温票据召回, 在复健/回放压力下解压完整 trace 并恢复 successor。",
        "episode": episode,
        "summary": summary,
        "plain_explanation": {
            "beginner": "普通时候, AP 只想起轻量线索和技能手感; 真正需要复健时, 再把冷层完整旧经验解压出来回放。",
            "cold_recall": "冷层靠 warm ticket 被找到。ticket 保存 labels、family、tick、successor、prototype 和 compressed ref, 所以冷层不是白存。",
            "control_gate": "复健感受和回放行动只是解压门控, 不能替代内容锚点; 没有技能/场景/对象线索时, 不应凭空拉出冷档案。",
            "philosophy": "遗忘是适用性变弱, 不是删除。action、feeling、feedback SA 仍然在票据和冷层里保留。",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    checks = "".join(f"<li class='{str(v).lower()}'>{escape(k)}: <b>{escape(str(v))}</b></li>" for k, v in summary["pass_conditions"].items())
    ordinary = "".join(f"<li>{escape(row['memory_id'])} tier={escape(row['tier'])} score={row['score']} rehydrated={row['rehydrated']}</li>" for row in payload["episode"]["ordinary_recall"])
    rehab = "".join(f"<li>{escape(row['memory_id'])} tier={escape(row['tier'])} score={row['score']} rehydrated={row['rehydrated']}</li>" for row in payload["episode"]["rehab_recall"])
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 LongMemory-1 分层保真记忆与复健召回</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f6f8fb;color:#17202a}}header{{padding:34px 44px;background:#eef5f2;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(5,minmax(130px,1fr));gap:12px;margin-top:18px}}.metric,.panel{{background:white;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;color:#176b56;font-size:24px;margin-top:8px}}.panel{{margin-bottom:18px}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 LongMemory-1 分层保真记忆与复健召回</h1><p>{escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">温票据<b>{summary['warm_tickets']}</b></div><div class="metric">冷档案<b>{summary['cold_archives']}</b></div><div class="metric">压缩率<b>{summary['compression_ratio']}</b></div><div class="metric">原型<b>{summary['prototype_count']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{escape(payload['plain_explanation']['beginner'])}</p><p>{escape(payload['plain_explanation']['cold_recall'])}</p><p>{escape(payload['plain_explanation']['philosophy'])}</p></section>
<section class="panel"><h2>普通召回</h2><p>只命中温票据/原型, 不解压冷层。</p><ul>{ordinary}</ul></section>
<section class="panel"><h2>复健召回</h2><p>出现复健感受和回放行动后, 冷层被解压, 完整 trace 和 successor 可用。</p><p>{escape(payload['plain_explanation']['control_gate'])}</p><ul>{rehab}</ul></section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 LongMemory-1 分层保真记忆与复健召回",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- 冷却后 hot: {summary['hot_after_cool']}",
        f"- warm tickets: {summary['warm_tickets']}",
        f"- cold archives: {summary['cold_archives']}",
        f"- prototype count: {summary['prototype_count']}",
        f"- compression ratio: {summary['compression_ratio']}",
        f"- ordinary top tier: `{summary['ordinary_top_tier']}`",
        f"- rehab top tier: `{summary['rehab_top_tier']}`",
        "",
        "## 冷层如何召回",
        "",
        payload["plain_explanation"]["cold_recall"],
        "",
        "普通召回不解压冷层; 复健/回放/失败压力让温票据触发 cold archive rehydrate。",
        "",
        payload["plain_explanation"]["control_gate"],
        "",
        "## 验收条件",
    ]
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", "LongMemory-1 通过后, 再推进 Math-25 一元一次方程/列方程前置积木。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f6f8fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#eef5f2")
    draw.text((42, 28), "APV2.1 LongMemory-1 分层保真记忆", fill="#17202a", font=title_font)
    draw.text((46, 78), "hot full -> warm ticket -> cold lossless archive -> rehab rehydrate", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("warm tickets", str(summary["warm_tickets"])),
        ("cold archives", str(summary["cold_archives"])),
        ("compression ratio", str(summary["compression_ratio"])),
        ("ordinary tier", str(summary["ordinary_top_tier"])),
        ("rehab tier", str(summary["rehab_top_tier"])),
    ]
    y = 160
    for key, value in rows:
        draw.rounded_rectangle((70, y, 1210, y + 58), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((92, y + 18), f"{key}: {value}", fill="#17202a", font=font)
        y += 72
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_longmemory1_layered_fidelity_rehab_recall(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "longmemory1_layered_fidelity_rehab_recall_latest.json",
        "html": output_root / "APV21_LongMemory1_layered_fidelity_rehab_recall.html",
        "markdown": output_root / "APV21_LongMemory1_layered_fidelity_rehab_recall.md",
        "summary_png": output_root / "APV21_LongMemory1_summary.png",
        "final_report": output_root / "LONGMEMORY1_FINAL_REPORT.md",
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
    print(json.dumps(run_longmemory1_layered_fidelity_rehab_recall()["summary"], ensure_ascii=False, indent=2))
