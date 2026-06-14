from __future__ import annotations

import base64
import json
import shutil
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = ROOT.parent
sys.path[:] = [path for path in sys.path if path not in {str(ROOT), str(PROJECT_ROOT)}]
sys.path.insert(0, str(ROOT))
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from GL_TaskBuilder.dialogue_lab.server import FreeDialogueLabApp
from observatory.server import generated_demo_audio_info
from observatory.render_model import build_inner_world_render_model

LAB_DIR = ROOT / "GL_TaskBuilder" / "dialogue_lab"
WEB_DIR = LAB_DIR / "web"
REPORT_DIR = LAB_DIR / "reports"
VALIDATION_DIR = ROOT / "outputs" / "apv21_free_dialogue_lab_validation"
BAD_MARKERS = ("???", "\ufffd", "鍙", "涓", "鐨", "璇", "鎴", "绗", "閸", "娑", "闁")
SECRET_MARKERS = ("sk-", "Authorization", "Bearer ", "api_key=", "api_key:")


def run_validation(*, data_dir: Path | None = None, reset: bool = True) -> dict:
    target_dir = data_dir or VALIDATION_DIR
    if reset and target_dir.exists():
        shutil.rmtree(target_dir)
    app = FreeDialogueLabApp(data_dir=target_dir)
    health = app.health()
    app.update_config({"max_ticks": 8, "empty_ticks_after_commit": 2, "playback_interval_ms": 100})
    session = app.new_session("验收会话")
    first = app.send_turn({"session_id": session["session_id"], "text": "你好，先测试自由对话。"})
    second = app.send_turn({"session_id": session["session_id"], "text": "我教你一个小设定：青团是桌上的植物。"})
    loaded = app.load_session(first["session"]["session_id"])
    report = app.export_report()
    memory = loaded.get("memory_persistence", {}) or {}
    perf_app = FreeDialogueLabApp(data_dir=target_dir / "perf_200")
    perf_app.update_config({"max_ticks": 200, "empty_ticks_after_commit": 20, "playback_interval_ms": 100, "performance_profile": "realtime"})
    perf_session = perf_app.new_session("200 tick 回放保留验收")
    perf_result = perf_app.send_turn({"session_id": perf_session["session_id"], "text": "请跑一次平台性能验收。"})
    perf_turn = perf_result.get("turn", {}) or {}
    perf_session_payload = perf_result.get("session", {}) or {}
    audio_empty_model = build_inner_world_render_model({"inner_world": {"inner_audio_reconstruction": {"events": []}}})
    audio_empty_playback = ((audio_empty_model.get("audio_panel", {}) or {}).get("playback", {}) or {})
    audio_wav_probe = _run_audio_wav_reconstruction_probe(target_dir / "audio_wav_probe")
    stop_probe = _run_stop_semantics_probe(app)
    files = [
        WEB_DIR / "index.html",
        WEB_DIR / "styles.css",
        WEB_DIR / "app.js",
        LAB_DIR / "server.py",
        REPORT_DIR / "OpenWorld_FreeDialogueLab_Report.html",
    ]
    combined = "\n".join(path.read_text(encoding="utf-8") for path in files if path.exists())
    checks = {
        "health_ok": bool(health.get("ok")),
        "config_persisted": (target_dir / "config.json").exists(),
        "session_persisted": bool(list((target_dir / "sessions").glob("*.json"))),
        "memory_backend_status_exposed": bool(memory.get("backend")),
        "memory_policy_uses_sqlite_default": "SQLite" in str((memory.get("dialogue_lab_policy", {}) or {}).get("preferred_backend", "")),
        "sqlite_default_long_memory_ready": memory.get("backend") == "sqlite_local" and bool(memory.get("long_run_ready")),
        "jsonl_not_default_long_memory": memory.get("backend") != "jsonl" or bool(memory.get("persistence_attach", {}).get("jsonl_fallback_allowed")),
        "turns_recorded": len(loaded.get("turns", [])) >= 2,
        "frames_recorded": len(loaded.get("frames", [])) > 0,
        "draft_readout_present": any("draft" in frame for frame in loaded.get("frames", [])),
        "thought_cloud_present": any(frame.get("thought_cloud") for frame in loaded.get("frames", [])),
        "short_term_readout_present": any(frame.get("short_term_slots") is not None for frame in loaded.get("frames", [])),
        "inner_visual_readout_present": any(frame.get("inner_visual") is not None for frame in loaded.get("frames", [])),
        "inner_audio_readout_present": any(frame.get("inner_audio") is not None for frame in loaded.get("frames", [])),
        "empty_audio_not_playable": audio_empty_playback.get("enabled") is False,
        "audio_wav_reconstruction_playable": bool(audio_wav_probe.get("passed")),
        "logs_present": len(loaded.get("logs", [])) > 0,
        "refresh_progress_tts_ui_present": all(text in combined for text in ("refreshBtn", "runProgressText", "runProgressBar", "ttsEnabled", "ttsStatus")),
        "sqlite_audit_size_ui_present": all(text in combined for text in ("持久化库规模", "SQLite 文件", "待写入缓冲")),
        "commit_after_empty_tick_ui_text_present": "当前回放到提交后的空 tick" in combined and "提交后提前结束" in combined,
        "thought_cloud_labels_chineseized": all(text in combined for text in ("稳定内部预测", "放宽听觉频段", "连贯感", "行动反馈")),
        "max_200_frames_retained_for_replay": 0 < len(perf_session_payload.get("frames", []) or []) <= 200,
        "max_tick_cap_obeyed": 0 < int(perf_turn.get("frame_count", 0) or 0) <= 200,
        "avg_runtime_under_100ms": float(((perf_turn.get("performance", {}) or {}).get("avg_runtime_ms", 999.0)) or 999.0) < 100.0,
        "audit_jsonl_bounded": int(((perf_session_payload.get("audit", {}) or {}).get("audit_jsonl_bytes", 99_999_999)) or 99_999_999) <= 1_500_000,
        "commit_stop_semantics": bool(stop_probe.get("passed")),
        "report_generated": Path(report["output_paths"]["html"]).exists(),
        "report_marks_long_run_readiness": "long_run_ready" in (report.get("summary", {}) or {}),
        "pgvector_optional_not_default_failure": "postgres_pgvector_memory_attached" not in dict((report.get("summary", {}) or {}).get("conditions", {}) or {})
        and "postgres_pgvector_memory_attached" in dict((report.get("summary", {}) or {}).get("optional_conditions", {}) or {}),
        "student_side_llm_false": report["boundary"]["student_side_llm"] is False,
        "no_solver_flags_false": not any(report["boundary"].get(key) for key in ("answer_table_lookup", "regex_answer_route", "full_sentence_macro", "hidden_solver", "calculator_macro")),
        "ui_chinese_readable": all(text in combined for text in ("自由对话测试台", "想法云", "短记忆", "画面", "音频", "验收清单")),
        "no_bad_encoding_markers": not any(marker in combined for marker in BAD_MARKERS),
        "no_secret_markers": not any(marker in combined for marker in SECRET_MARKERS),
    }
    payload = {
        "schema_id": "apv21_free_dialogue_lab_validation/v1",
        "passed": all(checks.values()),
        "checks": checks,
        "data_dir": str(target_dir),
        "report": report,
        "performance_probe": {
            "turn": perf_turn,
            "audit": perf_session_payload.get("audit", {}),
            "frame_window": perf_session_payload.get("frame_window", {}),
        },
        "audio_playback_probe": audio_empty_playback,
        "audio_wav_reconstruction_probe": audio_wav_probe,
        "stop_semantics_probe": stop_probe,
        "turn_summaries": loaded.get("turns", []),
    }
    out_path = REPORT_DIR / "free_dialogue_lab_validation.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def _run_audio_wav_reconstruction_probe(data_dir: Path) -> dict:
    if data_dir.exists():
        shutil.rmtree(data_dir)
    app = FreeDialogueLabApp(data_dir=data_dir)
    app.update_config({"max_ticks": 4, "empty_ticks_after_commit": 1, "playback_interval_ms": 100, "performance_profile": "realtime"})
    session = app.new_session("真实音频重建验收")
    demo = generated_demo_audio_info(phrase_index=0)
    wav_bytes = bytes(demo.get("wav_bytes", b"") or b"")
    data_url = "data:audio/wav;base64," + base64.b64encode(wav_bytes).decode("ascii")
    result = app.send_turn(
        {
            "session_id": session["session_id"],
            "text": "这是一段音频输入，请按真实状态池音频通道处理。",
            "audio_data_url": data_url,
        }
    )
    frames = list((result.get("session", {}) or {}).get("frames", []) or [])
    playable = []
    for frame in frames:
        audio = dict(frame.get("inner_audio", {}) or {})
        playback = dict(audio.get("playback", {}) or {})
        source = dict(playback.get("source", {}) or {})
        diagnostics = dict(playback.get("diagnostics", {}) or {})
        channels = list(source.get("numeric_channels_used", []) or diagnostics.get("numeric_channels_used", []) or [])
        row = {
            "tick_index": frame.get("tick_index"),
            "enabled": bool(playback.get("enabled")),
            "source_role": source.get("role"),
            "asset_id": source.get("asset_id"),
            "has_playback_url": bool(source.get("playback_url")),
            "bytes": int(source.get("bytes", 0) or 0),
            "waveform_payload_points": int(diagnostics.get("waveform_payload_points", 0) or 0),
            "waveform_coverage_ratio": float(diagnostics.get("waveform_coverage_ratio", 0.0) or 0.0),
            "numeric_channels_used": channels,
            "asset_shortcut_used": diagnostics.get("asset_shortcut_used"),
        }
        if row["enabled"]:
            playable.append(row)
    first = playable[0] if playable else {}
    checks = {
        "wav_input_present": len(wav_bytes) > 0,
        "playback_enabled": bool(first),
        "state_pool_synthesis": first.get("source_role") == "state_pool_synthesis",
        "no_asset_shortcut": first.get("asset_id") == "" and first.get("asset_shortcut_used") is False,
        "waveform_payload_sufficient": int(first.get("waveform_payload_points", 0) or 0) >= 64,
        "waveform_channel_used": "audio.focus.waveform_slice" in list(first.get("numeric_channels_used", []) or []),
        "audit_asset_bounded": int(((result.get("session", {}) or {}).get("audit", {}) or {}).get("asset_bytes", 0) or 0) <= 2_000_000,
    }
    return {
        "schema_id": "apv21_dialogue_lab_audio_wav_reconstruction_probe/v1",
        "passed": all(checks.values()),
        "checks": checks,
        "phrase": demo.get("phrase"),
        "generator": demo.get("generator"),
        "wav_bytes": len(wav_bytes),
        "playable_frames": playable[:4],
        "turn_performance": (result.get("turn", {}) or {}).get("performance", {}),
        "note": "input_wav_enters_audio_sensor;playback_is_state_pool_numeric_synthesis_not_raw_asset_shortcut",
    }


def _run_stop_semantics_probe(app: FreeDialogueLabApp) -> dict:
    class MemoryProbe:
        def persistence_summary(self) -> dict:
            return {
                "backend": "none",
                "enabled": False,
                "meaning": "scheduler_probe_no_memory",
            }

        def snapshot_by_id(self, _memory_id: str) -> dict | None:
            return None

        def successor_links(self, *_args, **_kwargs) -> list[dict]:
            return []

    class CommitAtRuntime:
        def __init__(self, commit_at: int) -> None:
            self.tick_index = -1
            self.commit_at = commit_at
            self.text_actuator = self
            self.memory = MemoryProbe()

        def process_multimodal_tick(self, *_args, **_kwargs) -> dict:
            self.tick_index += 1
            events = [{"event_type": "commit", "token": "平台停机语义探针"}] if self.tick_index == self.commit_at else []
            return {
                "tick_index": self.tick_index,
                "input": {"normalized_text": ""},
                "text_output": {"recent_events": events},
                "action": {"selected_actions": [], "candidates": []},
                "attention": {"selected_labels": []},
                "performance": {"total_ms": 0.01, "target_tick_ms": 100, "stages_ms": []},
            }

        def draft_state(self, **_kwargs) -> dict:
            return {"visible_text": "", "visible_length": 0, "cursor_index": 0, "last_event_tick": self.tick_index}

    session = app.new_session("提交后停机语义探针")
    internal_session = app._load_or_active(session["session_id"])
    internal_session.runtime = CommitAtRuntime(commit_at=5)
    turn = app.send_turn(
        {
            "session_id": internal_session.session_id,
            "text": "",
            "config_overrides": {"max_ticks": 50, "empty_ticks_after_commit": 7, "trace_mode": "summary"},
        }
    )["turn"]
    expected = 13
    return {
        "schema_id": "apv21_dialogue_lab_stop_semantics_probe/v1",
        "passed": int(turn.get("frame_count", 0) or 0) == expected and int(turn.get("frame_count", 0) or 0) <= 50,
        "expected_frame_count": expected,
        "actual_frame_count": int(turn.get("frame_count", 0) or 0),
        "commit_at_offset": 5,
        "empty_ticks_after_commit": 7,
        "max_ticks": 50,
        "note": "synthetic runtime validates lab scheduler only; not AP capability evidence",
    }


def main() -> int:
    payload = run_validation()
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
