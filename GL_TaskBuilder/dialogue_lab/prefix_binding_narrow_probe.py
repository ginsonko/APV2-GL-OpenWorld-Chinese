#!/usr/bin/env python3
"""APV2.1 FreeDialogueLab prefix-binding narrow runtime probe.

This probe verifies that a persisted GL skill base can be rehydrated into the
real runtime and continue explicit charwise successor traces without answer
tables, regex routes, or student-side LLM calls.
"""

from __future__ import annotations

import json
import os
import shutil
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
    os.environ.get("APV21_PREFIX_PROBE_CLEAN_DB", "")
    or (ROOT / "outputs" / "apv21_paradigm_char_episode_import_probe" / "memory" / "apv21_dialogue_memory.sqlite3")
).resolve()
OUT_ROOT = ROOT / "outputs" / "apv21_prefix_binding_narrow_probe"
REPORTS_DIR = ROOT / "GL_TaskBuilder" / "dialogue_lab" / "reports"
RUN_ID = "apv21_free_dialogue_lab_local"
MAX_TICKS = 64
EMPTY_AFTER_COMMIT = 3

CASES = [
    {
        "label": "greeting",
        "input": "\u4f60\u597d",
        "target": "\u6211\u5728\u3002",
        "must_contain": ["\u6211\u5728"],
    },
    {
        "label": "identity",
        "input": "\u4f60\u662f\u8c01\uff1f",
        "target": "\u6211\u662f\u5c0fAP\uff0c\u8fd8\u5728\u5b66\u4e60\u3002",
        "must_contain": ["\u6211\u662f\u5c0fAP", "\u5b66\u4e60"],
    },
    {
        "label": "math_word_problem",
        "input": "3\u4e2a\u76d2\u5b50\uff0c\u6bcf\u4e2a\u76d2\u5b504\u9897\u7cd6\uff0c\u4e00\u5171\u6709\u591a\u5c11\u9897\uff1f",
        "target": "\u5148\u5217\u5f0f\uff1a3\u00d74=12\uff0c\u4e00\u5171\u670912\u9897\u7cd6\u3002",
        "must_contain": ["\u5148\u5217\u5f0f", "3\u00d74=12", "12\u9897\u7cd6"],
    },
]


def _fresh_db(label: str) -> Path:
    if not CLEAN_DB.exists():
        raise FileNotFoundError(f"clean db missing: {CLEAN_DB}")
    target_dir = OUT_ROOT / label / "memory"
    if target_dir.parent.exists():
        shutil.rmtree(target_dir.parent)
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / "apv21_dialogue_memory.sqlite3"
    shutil.copy2(CLEAN_DB, target)
    for suffix in ("-wal", "-shm"):
        src = Path(str(CLEAN_DB) + suffix)
        if src.exists():
            shutil.copy2(src, Path(str(target) + suffix))
    return target


def _runtime_config():
    cfg = runtime_config_for_profile("realtime", target_tick_ms=100)
    return replace(
        cfg,
        memory=replace(
            cfg.memory,
            recall_top_k=2,
            predict_top_k=2,
        ),
    )


def _attach_runtime(db_path: Path) -> tuple[APV21Runtime, dict[str, Any]]:
    persistence = SqliteMemoryPersistence(
        SqlitePersistenceConfig(
            path=db_path,
            run_id=RUN_ID,
            run_label="prefix_binding_narrow_probe",
            vector_dim=64,
            resident_hot_snapshots_per_kind=4096,
            warm_prefetch_limit=4096,
            store_expanded_item_rows=False,
            store_derived_index_rows=True,
            store_posting_token_rows=False,
            buffered_writes=True,
            buffered_flush_limit=256,
            forgetting_enabled=False,
            config={"owner": "prefix_binding_narrow_probe"},
        )
    )
    persistence.ensure_schema()
    runtime = APV21Runtime(config=_runtime_config())
    runtime.memory._persistence = persistence
    warm = runtime.memory.warm_load_from_persistence(limit_per_kind=4096, learn_relations_from_loaded=True)
    runtime.process_text_tick("", memory_bootstrap=True, trace_mode="summary")
    return runtime, warm


def _selected_actions(trace: dict[str, Any]) -> list[str]:
    rows = ((trace.get("action") or {}).get("selected_actions") or [])
    out: list[str] = []
    for row in rows:
        if isinstance(row, dict):
            action_id = row.get("action_id") or row.get("sa_label") or row.get("label")
            if action_id:
                out.append(str(action_id))
        elif row:
            out.append(str(row))
    return out


def _labels(rows: Any, limit: int = 4) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    if not isinstance(rows, list):
        return out
    for row in rows[:limit]:
        if not isinstance(row, dict):
            continue
        matches = []
        for match in list(row.get("weighted_label_matches") or row.get("label_matches") or [])[:3]:
            if isinstance(match, dict):
                label = match.get("label") or match.get("sa_label")
                if label:
                    matches.append(str(label))
            elif match:
                matches.append(str(match))
        out.append(
            {
                "memory_id": row.get("memory_id"),
                "score": row.get("score"),
                "matches": matches,
            }
        )
    return out


def _capture(trace: dict[str, Any]) -> dict[str, Any]:
    text = dict(trace.get("text_output") or {})
    fast = dict(trace.get("fast_system") or {})
    slow = dict(trace.get("slow_system") or {})
    events = [event for event in list(text.get("recent_events") or []) if isinstance(event, dict)]
    return {
        "tick": trace.get("tick_index"),
        "visible_text": text.get("visible_text"),
        "expected_token": text.get("expected_token"),
        "selected_actions": _selected_actions(trace),
        "recent_events": [
            {
                "type": event.get("event_type") or event.get("type"),
                "token": event.get("token"),
                "text": event.get("text") or event.get("committed_text"),
                "visible_text_before": event.get("visible_text_before"),
                "visible_text_after": event.get("visible_text_after"),
            }
            for event in events[-6:]
        ],
        "fast_bn": _labels(fast.get("bn")),
        "fast_cn": _labels(fast.get("cn")),
        "slow_bn": _labels(slow.get("bn_prime")),
        "slow_cn": _labels(slow.get("cn_prime")),
        "total_ms": (trace.get("performance") or {}).get("total_ms"),
        "expected_context": ((trace.get("action") or {}).get("planner_trace") or {}).get("expected_text"),
    }


def _run_case(case: dict[str, Any]) -> dict[str, Any]:
    db_path = _fresh_db(str(case["label"]))
    runtime, warm = _attach_runtime(db_path)
    frames: list[dict[str, Any]] = []
    committed = None
    commit_tick = None
    empty_after = 0
    for idx in range(MAX_TICKS):
        feed = str(case["input"]) if idx == 0 else ""
        trace = runtime.process_multimodal_tick(feed, trace_mode="full")
        snap = _capture(trace)
        frames.append(snap)
        for event in snap["recent_events"]:
            if "commit" in str(event.get("type", "")):
                committed = event.get("text") or event.get("token") or snap.get("visible_text")
                commit_tick = snap.get("tick")
        if committed is not None:
            empty_after += 1
            if empty_after >= EMPTY_AFTER_COMMIT:
                break
    flush = getattr(runtime.memory._persistence, "flush", None)
    if callable(flush):
        flush()
    close = getattr(runtime.memory._persistence, "close", None)
    if callable(close):
        close()
    committed_text = str(committed or "")
    must_contain = [str(token) for token in list(case.get("must_contain") or [])]
    passed = bool(committed_text.strip()) and all(token in committed_text for token in must_contain)
    return {
        "label": case["label"],
        "input": case["input"],
        "target": case["target"],
        "must_contain": must_contain,
        "committed": committed_text,
        "commit_tick": commit_tick,
        "ticks": len(frames),
        "avg_ms": round(sum(float(frame.get("total_ms") or 0.0) for frame in frames) / max(1, len(frames)), 3),
        "warm_loaded": warm.get("loaded"),
        "warm_indexed": warm.get("indexed"),
        "passed": passed,
        "frames": frames,
    }


def _html(report: dict[str, Any]) -> str:
    def esc(value: object) -> str:
        text = str(value if value is not None else "")
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
        )

    rows = []
    for case in report["cases"]:
        cls = "ok" if case["passed"] else "bad"
        rows.append(
            "<tr>"
            f"<td>{esc(case['label'])}</td>"
            f"<td>{esc(case['input'])}</td>"
            f"<td>{esc(case['committed'])}</td>"
            f"<td class='{cls}'>{'通过' if case['passed'] else '未通过'}</td>"
            f"<td>{esc(case['ticks'])}</td>"
            f"<td>{esc(case['avg_ms'])}</td>"
            "</tr>"
        )
    cards = []
    for case in report["cases"]:
        trail = []
        for frame in case["frames"][-8:]:
            trail.append(
                f"<li>tick {esc(frame.get('tick'))}: 草稿 {esc(frame.get('visible_text'))} / 期望 {esc(frame.get('expected_token'))} / 行动 {esc(', '.join(frame.get('selected_actions') or []))}</li>"
            )
        cards.append(
            "<section class='card'>"
            f"<h2>{esc(case['label'])}</h2>"
            f"<p>输入：{esc(case['input'])}</p>"
            f"<p>提交：<b>{esc(case['committed'])}</b></p>"
            f"<p>目标锚点：{esc('、'.join(case['must_contain']))}</p>"
            f"<ul>{''.join(trail)}</ul>"
            "</section>"
        )
    passed = sum(1 for case in report["cases"] if case["passed"])
    total = len(report["cases"])
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<title>APV2.1 自由对话前缀绑定窄验收</title>
<style>
body{{font-family:Arial,'Microsoft YaHei',sans-serif;margin:0;background:#f6f7f9;color:#17202a}}
header{{padding:28px 36px;background:#17202a;color:#fff}}
main{{padding:24px 36px;max-width:1180px;margin:auto}}
.metric{{display:inline-block;margin:8px 14px 0 0;padding:10px 14px;background:#fff;color:#17202a;border-radius:6px}}
table{{width:100%;border-collapse:collapse;background:#fff;border-radius:6px;overflow:hidden}}
th,td{{padding:10px;border-bottom:1px solid #e5e8ef;text-align:left;vertical-align:top}}
.ok{{color:#137333;font-weight:700}}.bad{{color:#b3261e;font-weight:700}}
.card{{background:#fff;border:1px solid #e1e5ee;border-radius:6px;padding:16px;margin:16px 0}}
code{{background:#edf1f7;padding:2px 5px;border-radius:4px}}
li{{margin:6px 0}}
</style>
</head>
<body>
<header>
<h1>APV2.1 自由对话前缀绑定窄验收</h1>
<p>循环：设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告。此页只声明窄验收结果，不声明 Fresh300 已通过。</p>
<div class="metric">通过 <b>{passed}/{total}</b></div>
<div class="metric">底座快照 <b>{esc(report.get('warm_loaded'))}</b></div>
<div class="metric">数据库 <b>{esc(report.get('db_bytes'))} bytes</b></div>
</header>
<main>
<section class="card">
<h2>修复说明</h2>
<p>本轮没有添加关键词回复、答案表或整句宏。修复点是：完整保留草稿表面；持久化运行投影保留逐字 trace 的 <code>variant_text</code>、<code>previous_prefix</code>、trace hash；让 Bn/Cn 后继在同字符分叉处继续绑定当前草稿前缀。</p>
</section>
<table><thead><tr><th>case</th><th>输入</th><th>AP 提交</th><th>结果</th><th>ticks</th><th>avg ms</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
{''.join(cards)}
</main>
</body>
</html>
"""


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
    started_at = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    cases = [_run_case(case) for case in CASES]
    report = {
        "schema_id": "apv21_prefix_binding_narrow_probe/v1",
        "created_at": started_at,
        "clean_db": str(CLEAN_DB),
        "db_bytes": _db_size(CLEAN_DB),
        "warm_loaded": cases[0].get("warm_loaded") if cases else None,
        "policy": "isolated sqlite copies; real APV21Runtime; no answer routes; no regex; no student-side LLM",
        "cases": cases,
    }
    json_path = REPORTS_DIR / "APV21_PrefixBinding_NarrowProbe_20260614.json"
    html_path = REPORTS_DIR / "APV21_PrefixBinding_NarrowProbe_20260614.html"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(_html(report), encoding="utf-8")
    for case in cases:
        print(f"{case['label']}: passed={case['passed']} commit={case['committed']!r} ticks={case['ticks']} avg_ms={case['avg_ms']}")
    print(f"WROTE {json_path}")
    print(f"WROTE {html_path}")
    return 0 if all(case["passed"] for case in cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
