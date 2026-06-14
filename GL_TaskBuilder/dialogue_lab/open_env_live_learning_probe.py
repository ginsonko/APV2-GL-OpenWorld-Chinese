from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import sys
import time
from dataclasses import asdict
from html import escape as html_escape
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT_DIR = ROOT / "outputs" / "apv21_open_env_live_learning_probe"
REPORT_DIR = ROOT / "GL_TaskBuilder" / "dialogue_lab" / "reports"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from GL_TaskBuilder.dialogue_lab.free_dialogue_fresh300_training import run_teacher_guided_demo, run_turn_fast
from GL_TaskBuilder.dialogue_lab.server import FreeDialogueLabApp, LabConfig


FACT_PROMPT = "云朵夹是什么？"
FACT_TEACHING_TEXT = "我教你一个新设定：云朵夹是桌上的植物。请你先记住。"
FACT_TARGET_REPLY = "云朵夹是桌上的植物。"


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime())


def _set_isolated_env(sqlite_path: Path) -> dict[str, str | None]:
    keys = [
        "APV21_DIALOGUE_MEMORY_BACKEND",
        "APV21_SQLITE_PATH",
        "APV21_PG_DSN",
        "APV21_DIALOGUE_ALLOW_JSONL_FALLBACK",
    ]
    old = {key: os.environ.get(key) for key in keys}
    os.environ["APV21_DIALOGUE_MEMORY_BACKEND"] = "sqlite"
    os.environ["APV21_SQLITE_PATH"] = str(sqlite_path)
    os.environ.pop("APV21_PG_DSN", None)
    os.environ.pop("APV21_DIALOGUE_ALLOW_JSONL_FALLBACK", None)
    return old


def _restore_env(old: dict[str, str | None]) -> None:
    for key, value in old.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


def _session_obj(app: FreeDialogueLabApp, public_session: dict[str, Any]) -> Any:
    return app._sessions[str(public_session["session_id"])]


def _make_config() -> LabConfig:
    return LabConfig(
        max_ticks=80,
        empty_ticks_after_commit=8,
        playback_interval_ms=100,
        warm_load_limit_per_kind=4096,
        trace_mode="summary",
        performance_profile="realtime",
        stop_on_commit=True,
        memory_persistence_enabled=True,
        image_input_enabled=False,
        memory_db_budget_gb=1.0,
        forgetting_enabled=True,
    ).normalized()


def _db_counts(sqlite_path: Path) -> dict[str, Any]:
    if not sqlite_path.exists():
        return {"exists": False, "bytes": 0}
    tables = [
        "memory_snapshots",
        "memory_vectors",
        "memory_transitions",
        "memory_peak_fts",
        "memory_posting_tokens",
        "memory_snapshot_items",
        "memory_state_field_items",
        "memory_runtime_state",
    ]
    counts: dict[str, Any] = {"exists": True, "bytes": sqlite_path.stat().st_size}
    with sqlite3.connect(str(sqlite_path)) as conn:
        existing = {
            row[0]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        for table in tables:
            if table in existing:
                counts[table] = int(conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0])
            else:
                counts[table] = None
    return counts


def _score_fact_reply(reply: str) -> dict[str, Any]:
    text = str(reply or "")
    hits = [fragment for fragment in ["云朵夹", "植物", "桌上"] if fragment in text]
    passed = "云朵夹" in text and ("植物" in text or "桌上" in text)
    reasons = []
    if not passed:
        reasons.append("未同时说出对象和新设定")
    if len(text.strip()) <= 1:
        reasons.append("回复过短或为空")
    if any(bad in text for bad in ["你好你", "？你", "你你"]):
        reasons.append("出现尾部回环")
    return {
        "passed": bool(passed),
        "matched_fragments": hits,
        "reasons": reasons,
    }


def _turn_summary(turn: dict[str, Any]) -> dict[str, Any]:
    return {
        "turn_id": turn.get("turn_id", ""),
        "input_text": turn.get("input_text", ""),
        "committed": bool(turn.get("committed")),
        "commit_text": turn.get("commit_text", ""),
        "frame_count": int(turn.get("frame_count", 0) or 0),
        "performance": turn.get("performance", {}),
    }


def _run_probe(data_dir: Path, *, reset: bool) -> dict[str, Any]:
    sqlite_path = data_dir / "memory" / "apv21_dialogue_memory.sqlite3"
    if reset and data_dir.exists():
        shutil.rmtree(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    env_old = _set_isolated_env(sqlite_path)
    config = _make_config()
    payload: dict[str, Any] = {
        "schema_id": "apv21_open_env_live_learning_probe/v1",
        "created_at": _now_iso(),
        "data_dir": str(data_dir),
        "sqlite_path": str(sqlite_path),
        "boundary": {
            "student_side_llm": False,
            "hidden_solver": False,
            "answer_table_lookup": False,
            "regex_answer_route": False,
            "teacher_on_only_for_protocol_demo": True,
            "formal_database_not_touched": True,
        },
        "config": asdict(config),
        "phases": [],
    }
    try:
        app = FreeDialogueLabApp(data_dir=data_dir)
        app.update_config(asdict(config))
        public = app.new_session("live-learning-probe")
        session = _session_obj(app, public)

        baseline = run_turn_fast(app, session, FACT_PROMPT, config=config)
        payload["phases"].append(
            {
                "name": "baseline_before_teaching",
                "description": "先问新设定，确认隔离库中没有现成答案。",
                "turn": _turn_summary(baseline),
                "score": _score_fact_reply(str(baseline.get("commit_text", "") or "")),
            }
        )

        plain_teach = run_turn_fast(app, session, FACT_TEACHING_TEXT, config=config)
        immediate_after_plain = run_turn_fast(app, session, FACT_PROMPT, config=config)
        payload["phases"].append(
            {
                "name": "plain_text_teaching_same_session",
                "description": "只用普通用户文本教一次，再在同一 session 追问。",
                "teaching_turn": _turn_summary(plain_teach),
                "probe_turn": _turn_summary(immediate_after_plain),
                "score": _score_fact_reply(str(immediate_after_plain.get("commit_text", "") or "")),
            }
        )

        protocol_demos = []
        for prompt in [
            FACT_PROMPT,
            "我刚才教你的云朵夹是什么？",
            "请短一点说云朵夹。",
        ]:
            protocol_demos.append(
                run_teacher_guided_demo(
                    app,
                    session,
                    category="fact_cloudclip",
                    prompt=prompt,
                    target=FACT_TARGET_REPLY,
                    config=config,
                )
            )
        after_protocol = run_turn_fast(app, session, FACT_PROMPT, config=config)
        if after_protocol.get("committed"):
            if _score_fact_reply(str(after_protocol.get("commit_text", "") or "")).get("passed"):
                app.submit_user_feedback(
                    {
                        "session_id": session.session_id,
                        "turn_id": after_protocol.get("turn_id"),
                        "feedback": "reward",
                        "reason": "现场教学后能按新设定回答，奖励该上下文中的回复路径。",
                    }
                )
            else:
                app.submit_user_feedback(
                    {
                        "session_id": session.session_id,
                        "turn_id": after_protocol.get("turn_id"),
                        "feedback": "punish",
                        "reason": "现场教学后仍未按新设定回答，惩罚该上下文中的错误回复路径。",
                    }
                )
        payload["phases"].append(
            {
                "name": "protocol_teaching_same_session",
                "description": "使用最新通用教学协议做低粒度逐字示范，再追问。",
                "demo_turns": [_turn_summary(row) | {"teacher_demo_success": bool(row.get("teacher_demo_success"))} for row in protocol_demos],
                "probe_turn": _turn_summary(after_protocol),
                "score": _score_fact_reply(str(after_protocol.get("commit_text", "") or "")),
            }
        )

        detach = getattr(app, "_detach_runtime", None)
        if callable(detach):
            detach(session)
        del app

        reloaded_app = FreeDialogueLabApp(data_dir=data_dir)
        reloaded_app.update_config(asdict(config))
        reloaded_public = reloaded_app.new_session("live-learning-probe-reloaded")
        reloaded_session = _session_obj(reloaded_app, reloaded_public)
        reloaded_probe = run_turn_fast(reloaded_app, reloaded_session, FACT_PROMPT, config=config)
        payload["phases"].append(
            {
                "name": "after_reload_persistent_recall",
                "description": "重新构造 FreeDialogueLabApp，读取同一个 SQLite 后追问。",
                "warm_load_trace": reloaded_session.warm_load_trace,
                "probe_turn": _turn_summary(reloaded_probe),
                "score": _score_fact_reply(str(reloaded_probe.get("commit_text", "") or "")),
            }
        )

        payload["db_counts"] = _db_counts(sqlite_path)
        phase_by_name = {row["name"]: row for row in payload["phases"]}
        payload["summary"] = {
            "plain_text_teaching_passed": bool(
                phase_by_name["plain_text_teaching_same_session"]["score"].get("passed")
            ),
            "protocol_teaching_same_session_passed": bool(
                phase_by_name["protocol_teaching_same_session"]["score"].get("passed")
            ),
            "persistent_reload_recall_passed": bool(
                phase_by_name["after_reload_persistent_recall"]["score"].get("passed")
            ),
            "teacher_demos_successful": sum(
                1
                for row in phase_by_name["protocol_teaching_same_session"]["demo_turns"]
                if row.get("teacher_demo_success")
            ),
            "teacher_demo_count": len(phase_by_name["protocol_teaching_same_session"]["demo_turns"]),
        }
        payload["summary"]["live_learning_closed_loop_passed"] = bool(
            payload["summary"]["protocol_teaching_same_session_passed"]
            and payload["summary"]["persistent_reload_recall_passed"]
        )
        return payload
    finally:
        _restore_env(env_old)


def _render_html(payload: dict[str, Any]) -> str:
    summary = dict(payload.get("summary", {}) or {})
    db = dict(payload.get("db_counts", {}) or {})

    def yes(value: Any) -> str:
        return "通过" if bool(value) else "未通过"

    phase_html = []
    for phase in list(payload.get("phases", []) or []):
        score = dict(phase.get("score", {}) or {})
        turn = dict(phase.get("probe_turn", phase.get("turn", {})) or {})
        demo_rows = ""
        if phase.get("demo_turns"):
            demo_rows = "<ul>" + "".join(
                f"<li>{html_escape(str(row.get('input_text','')))} -> {html_escape(str(row.get('commit_text','')))}"
                f"（{'成功' if row.get('teacher_demo_success') else '失败'}）</li>"
                for row in list(phase.get("demo_turns", []) or [])
            ) + "</ul>"
        phase_html.append(
            "<section>"
            f"<h2>{html_escape(str(phase.get('name','')))}</h2>"
            f"<p>{html_escape(str(phase.get('description','')))}</p>"
            f"{demo_rows}"
            f"<p><b>追问回复：</b>{html_escape(str(turn.get('commit_text','')))}</p>"
            f"<p><b>结论：</b>{yes(score.get('passed'))}；命中：{html_escape('、'.join(score.get('matched_fragments', []) or []))}</p>"
            f"<p><b>原因：</b>{html_escape('、'.join(score.get('reasons', []) or ['无']))}</p>"
            "</section>"
        )

    return f"""<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<title>APV2.1 开放环境实时学习探针</title>
<style>
body{{font-family:"Microsoft YaHei",Arial,sans-serif;background:#f6f7f9;color:#1f2937;margin:0;padding:24px;line-height:1.65}}
main{{max-width:1080px;margin:0 auto}}
section{{background:white;border:1px solid #d7dce3;border-radius:8px;padding:16px;margin:14px 0}}
h1,h2{{margin:0 0 10px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px}}
.metric{{background:#f0f4f8;border:1px solid #d6dee8;border-radius:6px;padding:12px}}
.metric b{{display:block;font-size:24px}}
code{{background:#eef2f7;padding:2px 5px;border-radius:4px}}
</style>
<main>
<h1>APV2.1 开放环境实时学习探针</h1>
<section>
<h2>总览</h2>
<div class="grid">
<div class="metric"><span>纯文本现场教学</span><b>{yes(summary.get('plain_text_teaching_passed'))}</b></div>
<div class="metric"><span>协议教学同会话召回</span><b>{yes(summary.get('protocol_teaching_same_session_passed'))}</b></div>
<div class="metric"><span>重载后持久化召回</span><b>{yes(summary.get('persistent_reload_recall_passed'))}</b></div>
<div class="metric"><span>闭环结论</span><b>{yes(summary.get('live_learning_closed_loop_passed'))}</b></div>
</div>
</section>
<section>
<h2>边界</h2>
<p>本探针使用隔离 SQLite 库，不触碰正式自由对话底座；无 student-side LLM、无 hidden solver、无答案表、无 regex 路由。教师逐字示范只用于 teacher-on 教学阶段，验收追问走普通开放 runtime。</p>
<p>路径：<code>{html_escape(str(payload.get('data_dir','')))}</code></p>
</section>
{''.join(phase_html)}
<section>
<h2>数据库</h2>
<p>SQLite 大小：{int(db.get('bytes',0) or 0)} bytes；snapshots：{db.get('memory_snapshots')}；vectors：{db.get('memory_vectors')}；transitions：{db.get('memory_transitions')}；posting tokens：{db.get('memory_posting_tokens')}。</p>
</section>
</main>
</html>
"""


def write_reports(payload: dict[str, Any]) -> dict[str, str]:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    out_dir = Path(str(payload.get("data_dir", DEFAULT_OUTPUT_DIR)))
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = REPORT_DIR / "APV21_OpenEnv_LiveLearningProbe_20260614.json"
    html_path = REPORT_DIR / "APV21_OpenEnv_LiveLearningProbe_20260614.html"
    cold_save_path = REPORT_DIR / "APV21_OpenEnv_LiveLearningProbe_ColdSave_20260614.md"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(_render_html(payload), encoding="utf-8")
    cold_save_path.write_text(
        "\n".join(
            [
                "# APV2.1 开放环境实时学习探针冷保存",
                "",
                f"- 时间：{payload.get('created_at')}",
                f"- 隔离目录：{payload.get('data_dir')}",
                f"- SQLite：{payload.get('sqlite_path')}",
                f"- 纯文本教学：{payload.get('summary', {}).get('plain_text_teaching_passed')}",
                f"- 协议教学同会话召回：{payload.get('summary', {}).get('protocol_teaching_same_session_passed')}",
                f"- 重载后召回：{payload.get('summary', {}).get('persistent_reload_recall_passed')}",
                f"- 闭环：{payload.get('summary', {}).get('live_learning_closed_loop_passed')}",
                "",
                "结论口径：纯文本教学、协议教学、持久化重载三者必须分开报告。若协议教学闭环通过，则可以考虑在当前开放环境按通用教学协议重训底座；若不通过，先修反馈/flush/warm-load/Bn-Cn 恢复链。",
            ]
        ),
        encoding="utf-8",
    )
    return {"json": str(json_path), "html": str(html_path), "cold_save": str(cold_save_path)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--reset", action="store_true")
    args = parser.parse_args()
    payload = _run_probe(args.data_dir.resolve(), reset=bool(args.reset))
    payload["output_paths"] = write_reports(payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
