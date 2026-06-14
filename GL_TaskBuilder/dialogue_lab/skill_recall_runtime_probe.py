#!/usr/bin/env python3
"""
GL FreeDialogueLab -- bare-text skill-recall runtime probe (2026-06-13).

Goal: feed 6-12 representative bare Chinese inputs through the REAL runtime
(same path the platform UI uses: FreeDialogueLabApp -> runtime.process_multimodal_tick)
backed by a CLEAN COPY of the default real platform DB, and capture per-tick
evidence to diagnose where free-dialogue behavior breaks.

NOT a fix. NO hardcoding. NO answer table. Read-only diagnosis + verdict.

Isolation: uses data_dir = outputs/apv21_free_dialogue_lab_skill_probe (a copy
of the default memory/ folded via sqlite backup API). Never touches the running
default DB.

Run:
  PYTHONIOENCODING=utf-8 python GL_TaskBuilder/dialogue_lab/skill_recall_runtime_probe.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "GL_TaskBuilder" / "dialogue_lab"))

from server import FreeDialogueLabApp  # noqa: E402

PROBE_DATA_DIR = ROOT / "outputs" / "apv21_free_dialogue_lab_skill_probe"
REPORTS_DIR = ROOT / "GL_TaskBuilder" / "dialogue_lab" / "reports"

# (label, list-of-input-turns). Multi-turn probes feed turns in order, each
# turn driven to commit-or-cap before the next, so taught-fact recall works.
PROBES = [
    ("greeting", ["你好"]),
    ("identity", ["你是谁？"]),
    ("emotion", ["我有点难过"]),
    ("addition_word_problem", ["3 个苹果又买 2 个，一共有几个？"]),
    ("division_how", ["12 除以 3 怎么算？"]),
    ("desktop_dryrun_safety", ["帮我看一下桌面上这个按钮能不能点，先别真的点"]),
    ("taught_fact", ["我教你一个设定：青团是桌上的植物。", "青团是什么？"]),
    ("noise_garbled", ["asdf;;；。。¥%……&"]),
    ("user_correction", ["不对，我刚才说错了，重新说，1 加 1 等于几？"]),
    ("legal_repeat", ["你好你好"]),
    ("tail_loop", ["你好你"]),
]

MAX_TICKS_PER_TURN = 60
EMPTY_TICKS_AFTER_COMMIT = 6


def _row_score(r):
    for k in ("score", "energy", "drive", "weight", "raw_score"):
        v = r.get(k)
        if isinstance(v, (int, float)):
            return round(float(v), 4)
    return None


def _row_match_labels(r, m=4):
    """Top matched SA labels inside a recalled memory snapshot row."""
    wm = r.get("weighted_label_matches") or r.get("label_matches") or []
    labels = []
    if isinstance(wm, list):
        for w in wm[:m]:
            if isinstance(w, dict):
                lb = w.get("label") or w.get("sa_label")
                if lb:
                    labels.append(str(lb)[:48])
            elif isinstance(w, str):
                labels.append(w[:48])
    return labels


def _top_labels(rows, n=6):
    """Extract top recall rows. A bn/cn row is a recalled memory snapshot whose
    semantics live in weighted_label_matches, not a single label field."""
    out = []
    if not isinstance(rows, list):
        return out
    for r in rows[:n]:
        if not isinstance(r, dict):
            out.append({"label": str(r)[:40]})
            continue
        single = (
            r.get("sa_label") or r.get("label") or r.get("predicted_label")
            or r.get("token") or r.get("action_id")
        )
        out.append({
            "mem": r.get("memory_id"),
            "kind": r.get("memory_kind"),
            "label": str(single)[:48] if single else None,
            "matches": _row_match_labels(r),
            "e": _row_score(r),
        })
    return out


def _domain_tags(bn_rows):
    """Collect skill/domain/process style labels recalled, looking inside each
    recalled memory's weighted_label_matches (where the semantics actually live)."""
    tags = set()
    if not isinstance(bn_rows, list):
        return []
    markers = (
        "dialogue_process", "operation", "math", "paradigm", "skill",
        "attention", "desktop", "safety", "unknown", "social",
        "quantity", "domain", "common_sense", "chinese", "visual",
        "arithmetic", "knowledge_gap", "revise", "goal",
    )
    for r in bn_rows:
        if not isinstance(r, dict):
            continue
        candidates = []
        for key in ("sa_label", "label", "source_domain", "family"):
            v = r.get(key)
            if isinstance(v, str) and v:
                candidates.append(v)
        for w in (r.get("weighted_label_matches") or []):
            if isinstance(w, dict):
                lb = w.get("label") or w.get("sa_label")
                if isinstance(lb, str):
                    candidates.append(lb)
        for v in candidates:
            if any(tok in v for tok in markers):
                tags.add(v[:60])
    return sorted(tags)


def _editor_competition(action_trace):
    """Pull the single_text_buffer_edit competition slice."""
    ct = action_trace.get("competition_trace", {}) if isinstance(action_trace, dict) else {}
    if not isinstance(ct, dict):
        return ct
    # competition_trace may be keyed by domain or be a list; capture broadly
    slice_ = {}
    for k, v in ct.items():
        ks = str(k)
        if "single_text_buffer_edit" in ks or "text" in ks.lower():
            slice_[ks] = v
    return slice_ or ct


def capture_tick(tr):
    fs = tr.get("fast_system", {}) or {}
    ss = tr.get("slow_system", {}) or {}
    act = tr.get("action", {}) or {}
    txt = tr.get("text_output", {}) or {}
    sel = act.get("selected_actions", []) or []
    sel_ids = [
        (a.get("action_id") or a.get("sa_label") or a.get("label") or str(a))
        if isinstance(a, dict) else str(a)
        for a in sel
    ]
    # commit_ready presence in state pool
    sp = (tr.get("state_pool", {}) or {}).get("snapshot", {}) or {}
    sp_items = sp.get("items", []) if isinstance(sp, dict) else []
    commit_ready = None
    for it in sp_items if isinstance(sp_items, list) else []:
        if isinstance(it, dict) and "commit_ready" in str(it.get("sa_label", "")):
            commit_ready = {
                "label": it.get("sa_label"),
                "real": it.get("real_energy"),
                "virtual": it.get("virtual_energy"),
            }
            break
    return {
        "tick": tr.get("tick_index"),
        "fast_bn": _top_labels(fs.get("bn")),
        "fast_cn": _top_labels(fs.get("cn")),
        "slow_bn": _top_labels(ss.get("bn_prime")),
        "slow_cn": _top_labels(ss.get("cn_prime")),
        "recalled_domains": _domain_tags(fs.get("bn")) + _domain_tags(ss.get("bn_prime")),
        "selected_actions": sel_ids,
        "expected_token": txt.get("expected_token"),
        "visible_text": txt.get("visible_text"),
        "recent_events": [
            (e.get("event_type") or e.get("type") or str(e)) if isinstance(e, dict) else str(e)
            for e in (txt.get("recent_events") or [])
        ][-6:],
        "revision_events": txt.get("revision_events"),
        "commit_ready": commit_ready,
        "editor_competition": _editor_competition(act),
    }


def run_turn(rt, text):
    ticks = []
    committed_text = None
    empty_after = 0
    # first tick injects the user text; subsequent ticks run empty
    for i in range(MAX_TICKS_PER_TURN):
        feed = text if i == 0 else ""
        tr = rt.process_multimodal_tick(feed, trace_mode="full")
        snap = capture_tick(tr)
        ticks.append(snap)
        txt = tr.get("text_output", {}) or {}
        # detect commit
        for e in (txt.get("recent_events") or []):
            et = (e.get("event_type") or e.get("type") or "") if isinstance(e, dict) else ""
            if "commit" in str(et):
                committed_text = e.get("text") or e.get("committed_text") or txt.get("visible_text")
        if committed_text is not None:
            empty_after += 1
            if empty_after >= EMPTY_TICKS_AFTER_COMMIT:
                break
    return ticks, committed_text


def verdict_for(turns_ticks, committed_text):
    """Coarse diagnostic bucket per probe philosophy."""
    all_ticks = [t for turn in turns_ticks for t in turn]
    any_recall = any(t["recalled_domains"] for t in all_ticks)
    any_text_action = any(
        any("text_" in str(a) for a in t["selected_actions"]) for t in all_ticks
    )
    committed = bool(committed_text and str(committed_text).strip())
    # crude quality check on committed text
    bad_fragment = False
    if committed:
        c = str(committed_text).strip()
        if len(c) <= 2 or c[0] in "。，、.!?；;：:":
            bad_fragment = True

    if not any_recall:
        return "RECALL_MISS"
    if any_recall and not any_text_action:
        return "RECALLED_BUT_ACTION_FAIL"
    if committed and bad_fragment:
        return "ACTION_OK_BUT_PARAM_WRONG_OR_COMMIT_TOO_EARLY"
    if not committed:
        return "RECALLED_ACTION_OK_BUT_NO_COMMIT"
    return "OK_LOOKS_REASONABLE"


def main():
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    app = FreeDialogueLabApp(data_dir=str(PROBE_DATA_DIR))
    results = []
    for label, turns in PROBES:
        sess = app.new_session(f"probe::{label}")
        sid = sess["session_id"]
        loaded = app.load_session(sid)
        warm = loaded.get("warm_load_trace", {}) or {}
        rt = app._sessions[sid].runtime
        turns_ticks = []
        committed_text = None
        for turn_text in turns:
            ticks, ct = run_turn(rt, turn_text)
            turns_ticks.append(ticks)
            if ct is not None:
                committed_text = ct
        v = verdict_for(turns_ticks, committed_text)
        results.append({
            "label": label,
            "inputs": turns,
            "warm_loaded": warm.get("loaded"),
            "committed_text": committed_text,
            "verdict": v,
            "turns_ticks": turns_ticks,
        })
        print(f"[{label}] warm_loaded={warm.get('loaded')} verdict={v} commit={committed_text!r}")

    out_json = REPORTS_DIR / "skill_recall_runtime_probe_20260613.json"
    out_json.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print("WROTE", out_json)

    # human-readable summary
    lines = ["# Skill Recall Runtime Probe -- summary 2026-06-13", ""]
    for r in results:
        lines.append(f"## {r['label']}  verdict={r['verdict']}")
        lines.append(f"- inputs: {r['inputs']}")
        lines.append(f"- warm_loaded: {r['warm_loaded']}")
        lines.append(f"- committed_text: {r['committed_text']!r}")
        # show first turn's first 3 ticks recall + first commit-ready tick
        first = r["turns_ticks"][0] if r["turns_ticks"] else []
        for t in first[:3]:
            lines.append(f"  - tick {t['tick']}: recall={t['recalled_domains']} "
                         f"sel={t['selected_actions']} exp_tok={t['expected_token']!r} "
                         f"vis={t['visible_text']!r}")
        lines.append("")
    out_md = REPORTS_DIR / "skill_recall_runtime_probe_20260613.md"
    out_md.write_text("\n".join(lines), encoding="utf-8")
    print("WROTE", out_md)


if __name__ == "__main__":
    sys.exit(main())
