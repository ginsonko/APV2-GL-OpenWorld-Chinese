"""Short-term-slot interoceptor probe for FreeDialogueLab.

This is a read/write-isolated diagnostic. It copies the clean native-action
skill DB into per-variant output folders, then compares the same bare Chinese
inputs with the short-term slot at baseline, disabled, and low-energy settings.

It does not add reply rules, answer tables, or keyword routes.
"""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import sys
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from config.performance_profiles import runtime_config_for_profile  # noqa: E402
from core.runtime.engine import APV21Runtime  # noqa: E402
from memory.persistence import SqliteMemoryPersistence, SqlitePersistenceConfig  # noqa: E402


CLEAN_DB = Path(
    os.environ.get("APV21_SLOT_PROBE_CLEAN_DB", "")
    or (ROOT / "outputs" / "apv21_paradigm_char_episode_import_probe" / "memory" / "apv21_dialogue_memory.sqlite3")
).resolve()
OUT_ROOT = ROOT / "outputs" / "apv21_short_term_slot_interoceptor_probe"
REPORTS_DIR = ROOT / "GL_TaskBuilder" / "dialogue_lab" / "reports"

INPUTS = [
    ("greeting", "\u4f60\u597d"),
    ("identity", "\u4f60\u662f\u8c01\uff1f"),
    ("math_word_problem", "3\u4e2a\u76d2\u5b50\uff0c\u6bcf\u4e2a\u76d2\u5b504\u9897\u7cd6\uff0c\u4e00\u5171\u6709\u591a\u5c11\u9897\uff1f"),
]

MAX_TICKS = 28
EMPTY_AFTER_COMMIT = 3


def _fresh_db(variant: str) -> Path:
    if not CLEAN_DB.exists():
        raise FileNotFoundError(f"clean db missing: {CLEAN_DB}")
    target_dir = OUT_ROOT / variant / "memory"
    if target_dir.exists():
        shutil.rmtree(target_dir.parent)
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / "apv21_dialogue_memory.sqlite3"
    shutil.copy2(CLEAN_DB, target)
    for suffix in ("-wal", "-shm"):
        src = Path(str(CLEAN_DB) + suffix)
        if src.exists():
            shutil.copy2(src, Path(str(target) + suffix))
    return target


def _runtime_config(variant: str):
    cfg = runtime_config_for_profile("realtime", target_tick_ms=100)
    if variant.startswith("fatigue_max"):
        cfg = replace(
            cfg,
            memory=replace(
                cfg.memory,
                temporal_fatigue_window_ticks=80,
                temporal_fatigue_strength=0.45,
            ),
        )
    if variant == "slot_disabled":
        return replace(cfg, short_term_slot=replace(cfg.short_term_slot, enabled=False))
    if variant == "slot_low_energy":
        return replace(
            cfg,
            short_term_slot=replace(
                cfg.short_term_slot,
                enabled=True,
                capacity=4,
                base_virtual_budget=0.08,
                item_max_virtual=0.018,
                summary_ratio=0.03,
                order_ratio=0.015,
                continuity_ratio=0.025,
                rhythm_ratio=0.0,
                working_memory_fill_limit=1,
                focus_merge_limit=2,
            ),
        )
    if variant == "fatigue_max_slot_disabled":
        return replace(cfg, short_term_slot=replace(cfg.short_term_slot, enabled=False))
    if variant == "fatigue_max_slot_low_energy":
        return replace(
            cfg,
            short_term_slot=replace(
                cfg.short_term_slot,
                enabled=True,
                capacity=4,
                base_virtual_budget=0.08,
                item_max_virtual=0.018,
                summary_ratio=0.03,
                order_ratio=0.015,
                continuity_ratio=0.025,
                rhythm_ratio=0.0,
                working_memory_fill_limit=1,
                focus_merge_limit=2,
            ),
        )
    if variant == "slot_default":
        return cfg
    raise ValueError(f"unknown variant: {variant}")


def _attach_runtime(db_path: Path, variant: str) -> tuple[APV21Runtime, dict[str, Any]]:
    adapter = SqliteMemoryPersistence(
        SqlitePersistenceConfig(
            path=db_path,
            run_id="apv21_free_dialogue_lab_local",
            run_label="short_term_slot_interoceptor_probe",
            vector_dim=64,
            resident_hot_snapshots_per_kind=4096,
            warm_prefetch_limit=4096,
            store_expanded_item_rows=False,
            store_derived_index_rows=True,
            store_posting_token_rows=False,
            buffered_writes=True,
            buffered_flush_limit=256,
            forgetting_enabled=False,
            config={"owner": "short_term_slot_interoceptor_probe"},
        )
    )
    adapter.ensure_schema()
    runtime = APV21Runtime(config=_runtime_config(variant))
    runtime.memory._persistence = adapter
    warm = runtime.memory.warm_load_from_persistence(limit_per_kind=4096, learn_relations_from_loaded=True)
    runtime.process_text_tick("", memory_bootstrap=True, trace_mode="summary")
    return runtime, warm


def _labels(rows: Any, limit: int = 5) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    if not isinstance(rows, list):
        return out
    for row in rows[:limit]:
        if not isinstance(row, dict):
            out.append({"raw": str(row)[:80]})
            continue
        matches = []
        for match in list(row.get("weighted_label_matches") or row.get("label_matches") or [])[:4]:
            if isinstance(match, dict):
                label = match.get("label") or match.get("sa_label")
                if label:
                    matches.append(str(label)[:70])
            elif isinstance(match, str):
                matches.append(match[:70])
        out.append(
            {
                "memory_id": row.get("memory_id"),
                "score": row.get("score"),
                "temporal": row.get("temporal_applicability"),
                "temporal_phase": row.get("temporal_applicability_phase"),
                "matches": matches,
            }
        )
    return out


def _selected_actions(trace: dict[str, Any]) -> list[str]:
    selected = ((trace.get("action") or {}).get("selected_actions") or [])
    labels = []
    for action in selected:
        if isinstance(action, dict):
            labels.append(str(action.get("action_id") or action.get("sa_label") or action.get("label") or "")[:80])
        else:
            labels.append(str(action)[:80])
    return [label for label in labels if label]


def _slot_mass(trace: dict[str, Any]) -> dict[str, Any]:
    slot = dict(trace.get("short_term_slot") or {})
    summary = dict(slot.get("slot_summary") or {})
    items = list(slot.get("items") or [])
    return {
        "enabled": slot.get("enabled"),
        "item_count": len(items),
        "slot_virtual_budget": summary.get("slot_virtual_budget"),
        "focus_count": summary.get("focus_count"),
        "labels": [str(item.get("sa_label", ""))[:90] for item in items[:6] if isinstance(item, dict)],
        "mass": round(sum(float((item or {}).get("real_energy", 0.0) or 0.0) + float((item or {}).get("virtual_energy", 0.0) or 0.0) for item in items if isinstance(item, dict)), 4),
    }


def _state_pool_family_counts(trace: dict[str, Any]) -> dict[str, int]:
    snapshot = (((trace.get("state_pool") or {}).get("snapshot") or {}))
    rows = snapshot.get("items") if isinstance(snapshot, dict) else []
    counts: dict[str, int] = {}
    if isinstance(rows, list):
        for row in rows:
            if not isinstance(row, dict):
                continue
            family = str(row.get("family") or row.get("source_type") or "unknown")
            counts[family] = counts.get(family, 0) + 1
    return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:8])


def _capture(trace: dict[str, Any]) -> dict[str, Any]:
    text = dict(trace.get("text_output") or {})
    fast = dict(trace.get("fast_system") or {})
    slow = dict(trace.get("slow_system") or {})
    return {
        "tick": trace.get("tick_index"),
        "visible_text": text.get("visible_text"),
        "expected_token": text.get("expected_token"),
        "recent_events": [
            {
                "type": event.get("event_type") or event.get("type"),
                "token": event.get("token"),
                "text": event.get("text") or event.get("committed_text"),
            }
            for event in list(text.get("recent_events") or [])[-5:]
            if isinstance(event, dict)
        ],
        "selected_actions": _selected_actions(trace),
        "fast_bn": _labels(fast.get("bn")),
        "slow_bn": _labels(slow.get("bn_prime")),
        "fast_cn": _labels(fast.get("cn"), limit=3),
        "slot": _slot_mass(trace),
        "state_pool_families": _state_pool_family_counts(trace),
        "total_ms": (trace.get("performance") or {}).get("total_ms"),
    }


def _run_turn(runtime: APV21Runtime, text: str) -> dict[str, Any]:
    frames = []
    committed = None
    empty_after = 0
    for index in range(MAX_TICKS):
        feed = text if index == 0 else ""
        trace = runtime.process_multimodal_tick(feed, trace_mode="full")
        snap = _capture(trace)
        frames.append(snap)
        for event in snap["recent_events"]:
            if "commit" in str(event.get("type", "")):
                committed = event.get("text") or event.get("token") or snap.get("visible_text")
        if committed is not None:
            empty_after += 1
            if empty_after >= EMPTY_AFTER_COMMIT:
                break
    return {
        "input": text,
        "committed": committed,
        "ticks": len(frames),
        "avg_ms": round(sum(float(frame.get("total_ms") or 0.0) for frame in frames) / max(1, len(frames)), 3),
        "frames": frames,
    }


def _db_size(path: Path) -> int:
    total = 0
    for suffix in ("", "-wal", "-shm"):
        p = Path(str(path) + suffix)
        if p.exists():
            total += p.stat().st_size
    return total


def main() -> int:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    for variant in ("slot_default", "slot_disabled", "slot_low_energy", "fatigue_max_slot_disabled", "fatigue_max_slot_low_energy"):
        db_path = _fresh_db(variant)
        runtime, warm = _attach_runtime(db_path, variant)
        variant_rows = {
            "variant": variant,
            "warm_loaded": warm.get("loaded"),
            "warm_indexed": warm.get("indexed"),
            "db_path": str(db_path),
            "db_bytes_before": _db_size(db_path),
            "turns": [],
        }
        for label, text in INPUTS:
            turn = _run_turn(runtime, text)
            turn["label"] = label
            variant_rows["turns"].append(turn)
            print(f"{variant} {label}: commit={turn['committed']!r} ticks={turn['ticks']} avg_ms={turn['avg_ms']}")
        flush = getattr(runtime.memory._persistence, "flush", None)
        if callable(flush):
            flush()
        close = getattr(runtime.memory._persistence, "close", None)
        if callable(close):
            close()
        variant_rows["db_bytes_after"] = _db_size(db_path)
        results.append(variant_rows)

    report = {
        "schema_id": "apv21_short_term_slot_interoceptor_probe/v1",
        "started_at": started,
        "clean_db": str(CLEAN_DB),
        "policy": "isolated copies; no keyword routes; compare AP-native short-term-slot energy only",
        "variants": results,
    }
    out_json = REPORTS_DIR / "APV21_ShortTermSlot_InteroceptorProbe_20260614.json"
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# APV2.1 短期记忆槽内感受器探针",
        "",
        f"- 干净底座: `{CLEAN_DB}`",
        "- 探针方式: 复制隔离库，对比默认/关闭/低能量短期槽；不加入回复规则。",
        "",
    ]
    for variant_row in results:
        lines.append(f"## {variant_row.get('variant')}")
        lines.append(f"- warm_loaded: {variant_row.get('warm_loaded')}  DB: {variant_row.get('db_bytes_before')} -> {variant_row.get('db_bytes_after')} bytes")
        for turn in variant_row["turns"]:
            lines.append(f"- {turn['label']} 输入 `{turn['input']}` -> 提交 `{turn['committed']}` ticks={turn['ticks']} avg_ms={turn['avg_ms']}")
            for frame in turn["frames"][:4]:
                lines.append(
                    f"  - tick {frame['tick']} vis={frame['visible_text']!r} exp={frame['expected_token']!r} "
                    f"slot_mass={frame['slot']['mass']} slot_items={frame['slot']['item_count']} "
                    f"actions={frame['selected_actions'][:3]} bn={frame['fast_bn'][:2]}"
                )
        lines.append("")
    out_md = REPORTS_DIR / "APV21_ShortTermSlot_InteroceptorProbe_20260614.md"
    out_md.write_text("\n".join(lines), encoding="utf-8")
    print("WROTE", out_json)
    print("WROTE", out_md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
