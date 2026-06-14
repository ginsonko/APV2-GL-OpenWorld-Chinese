from __future__ import annotations

import argparse
import base64
import importlib.util
import json
import mimetypes
import os
import re
import shutil
import sqlite3
import sys
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse


ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = ROOT.parent


def _prefer_current_repo() -> None:
    root_text = str(ROOT)
    parent_text = str(PROJECT_ROOT)
    sys.path[:] = [path for path in sys.path if path not in {root_text, parent_text}]
    sys.path.insert(0, root_text)
    if parent_text not in sys.path:
        sys.path.append(parent_text)
    loaded_core = sys.modules.get("core")
    loaded_file = str(getattr(loaded_core, "__file__", "") or "") if loaded_core is not None else ""
    if loaded_core is not None and not loaded_file.startswith(root_text):
        for name in [key for key in list(sys.modules) if key == "core" or key.startswith("core.")]:
            sys.modules.pop(name, None)


_prefer_current_repo()

from config.persistence import postgres_config_from_env  # noqa: E402
from config.performance_profiles import runtime_config_for_profile  # noqa: E402
from core.runtime.engine import APV21Runtime  # noqa: E402
from memory.persistence import JsonlMemoryPersistence, NullMemoryPersistence, PostgresMemoryPersistence, SqliteMemoryPersistence, SqlitePersistenceConfig  # noqa: E402
from observatory.reconstruct import reconstruct_tick_observatory  # noqa: E402
from observatory.render_model import build_inner_world_render_model  # noqa: E402
from GL_TaskBuilder.dialogue_lab.seed_free_dialogue_memory import seed_summary as dialogue_seed_summary  # noqa: E402


APP_SCHEMA = "apv21_free_dialogue_lab/v1"
DATA_DIR = ROOT / "outputs" / "apv21_free_dialogue_lab"
WEB_DIR = Path(__file__).resolve().parent / "web"
MAX_BODY_BYTES = 12_000_000
SESSION_ID_RE = re.compile(r"^[A-Za-z0-9_.-]{8,96}$")
DEFAULT_SESSION_TITLE = "自由对话测试"
MAX_SESSION_JSON_READ_BYTES = 24_000_000
SESSION_SUMMARY_HEAD_BYTES = 1_000_000
ALLOW_JSONL_FALLBACK_ENV = "APV21_DIALOGUE_ALLOW_JSONL_FALLBACK"
MEMORY_BACKEND_ENV = "APV21_DIALOGUE_MEMORY_BACKEND"
SQLITE_PATH_ENV = "APV21_SQLITE_PATH"
TARGET_TICK_MS = 100
MAX_SESSION_FRAMES = 200
MAX_PUBLIC_FRAMES = 200
MAX_RUNNING_PUBLIC_FRAMES = 4
MAX_FULL_RECONSTRUCT_FRAMES = 56
FULL_RECONSTRUCT_HEAD_FRAMES = 6
FULL_RECONSTRUCT_TAIL_FRAMES = 36
FULL_RECONSTRUCT_SAMPLE_STRIDE = 12
MAX_SESSION_LOGS = 320
MAX_PUBLIC_LOGS = 160
MAX_AUDIT_JSONL_BYTES = 1_500_000
MAX_AUDIT_JSONL_APPEND_FRAMES = 48
MAX_ASSET_BYTES = 48_000_000


@dataclass
class LabConfig:
    max_ticks: int = 200
    empty_ticks_after_commit: int = 20
    playback_interval_ms: int = 100
    warm_load_limit_per_kind: int = 4096
    trace_mode: str = "summary"
    performance_profile: str = "realtime"
    stop_on_commit: bool = True
    memory_persistence_enabled: bool = True
    image_input_enabled: bool = True
    memory_db_budget_gb: float = 10.0
    forgetting_enabled: bool = True

    def normalized(self) -> "LabConfig":
        self.max_ticks = _clamp_int(self.max_ticks, 1, 240)
        self.empty_ticks_after_commit = _clamp_int(self.empty_ticks_after_commit, 0, 80)
        self.playback_interval_ms = _clamp_int(self.playback_interval_ms, 50, 2000)
        self.warm_load_limit_per_kind = _clamp_int(self.warm_load_limit_per_kind, 1, 12400)
        self.memory_db_budget_gb = max(0.25, min(200.0, float(self.memory_db_budget_gb or 10.0)))
        self.trace_mode = "debug" if str(self.trace_mode).lower() == "debug" else "summary"
        profile = str(self.performance_profile or "balanced").strip().lower()
        self.performance_profile = profile if profile in {"realtime", "fast", "low", "balanced", "deep", "high"} else "realtime"
        self.stop_on_commit = bool(self.stop_on_commit)
        self.memory_persistence_enabled = bool(self.memory_persistence_enabled)
        self.image_input_enabled = bool(self.image_input_enabled)
        self.forgetting_enabled = bool(self.forgetting_enabled)
        return self


@dataclass
class DialogueSession:
    session_id: str
    title: str
    created_at: float
    updated_at: float
    config: LabConfig
    messages: list[dict[str, Any]] = field(default_factory=list)
    frames: list[dict[str, Any]] = field(default_factory=list)
    logs: list[dict[str, Any]] = field(default_factory=list)
    turns: list[dict[str, Any]] = field(default_factory=list)
    runtime: APV21Runtime | None = None
    runtime_signature: str = ""
    runtime_reload_pending: bool = False
    warm_load_trace: dict[str, Any] = field(default_factory=dict)
    running_turn_id: str = ""
    running_started_at: float = 0.0
    running_config: dict[str, Any] = field(default_factory=dict)
    running_error: str = ""
    running_phase: str = ""
    running_progress: dict[str, Any] = field(default_factory=dict)
    run_lock: threading.RLock = field(default_factory=threading.RLock, repr=False)


class FreeDialogueLabApp:
    def __init__(self, *, data_dir: Path | str = DATA_DIR) -> None:
        self.data_dir = Path(data_dir).resolve()
        self.sessions_dir = self.data_dir / "sessions"
        self.assets_dir = self.data_dir / "assets"
        self.memory_dir = self.data_dir / "memory"
        self.config_path = self.data_dir / "config.json"
        self.index_path = self.sessions_dir / "index.json"
        self._lock = threading.RLock()
        self._active_session_id = ""
        self._sessions: dict[str, DialogueSession] = {}
        self.config = self._load_config()
        self._ensure_dirs()
        self._load_index()

    def health(self) -> dict[str, Any]:
        with self._lock:
            session = self._active_session()
            self._attach_runtime(session)
            return {
                "schema_id": APP_SCHEMA,
                "ok": True,
                "service": "APV2.1 Free Dialogue Lab",
                "active_session_id": session.session_id,
                "tick_index": None if session.runtime is None else session.runtime.tick_index,
                "memory_persistence": self._memory_summary(session),
                "data_dir": str(self.data_dir),
                "student_side_llm": False,
                "hidden_solver": False,
            }

    def get_config(self) -> dict[str, Any]:
        with self._lock:
            return {"schema_id": f"{APP_SCHEMA}.config", "config": asdict(self.config.normalized())}

    def update_config(self, patch: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            merged = asdict(self.config)
            for key, value in dict(patch or {}).items():
                if key in merged:
                    merged[key] = value
            self.config = LabConfig(**merged).normalized()
            self._write_json(self.config_path, asdict(self.config))
            session = self._active_session()
            session.config = self.config
            self._attach_runtime(session)
            self._save_session(session)
            return self.get_config()

    def list_sessions(self) -> dict[str, Any]:
        with self._lock:
            self._load_index()
            index_rows = self._index_rows_by_id()
            rows = []
            for session_path in sorted(self.sessions_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
                if session_path.name == "index.json":
                    continue
                summary = self._session_summary_from_path(session_path, index_rows.get(session_path.stem))
                if summary:
                    rows.append(summary)
            return {
                "schema_id": f"{APP_SCHEMA}.sessions",
                "active_session_id": self._active_session().session_id,
                "sessions": rows[:80],
            }

    def new_session(self, title: str | None = None) -> dict[str, Any]:
        with self._lock:
            session_id = _new_session_id()
            now = time.time()
            session = DialogueSession(
                session_id=session_id,
                title=str(title or DEFAULT_SESSION_TITLE).strip()[:80] or DEFAULT_SESSION_TITLE,
                created_at=now,
                updated_at=now,
                config=self.config,
            )
            self._attach_runtime(session)
            self._sessions[session_id] = session
            self._active_session_id = session_id
            self._save_session(session)
            self._write_index()
            return self._public_session(session, include_frames=True)

    def load_session(self, session_id: str) -> dict[str, Any]:
        with self._lock:
            session = self._load_session(session_id)
            self._attach_runtime(session)
            self._sessions[session.session_id] = session
            self._active_session_id = session.session_id
            self._write_index()
            return self._public_session(session, include_frames=True)

    def delete_session(self, session_id: str) -> dict[str, Any]:
        with self._lock:
            clean = _clean_session_id(session_id)
            if clean == self._active_session_id:
                self._active_session_id = ""
            self._sessions.pop(clean, None)
            path = self._session_path(clean)
            if path.exists():
                path.unlink()
            frame_path = self._full_frames_path(clean)
            if frame_path.exists():
                frame_path.unlink()
            self._write_index()
            if not self._active_session_id:
                self._active_session()
            return self.list_sessions()

    def clear_sessions(self) -> dict[str, Any]:
        with self._lock:
            self._sessions.clear()
            self._active_session_id = ""
            for path in list(self.sessions_dir.glob("*.json")) + list(self.sessions_dir.glob("*.frames.jsonl")):
                path.unlink()
            self._write_index()
            self._active_session()
            return self.list_sessions()

    def get_active_session(self) -> dict[str, Any]:
        with self._lock:
            session = self._active_session()
            self._attach_runtime(session)
            return self._public_session(session, include_frames=True)

    def get_active_status(self) -> dict[str, Any]:
        with self._lock:
            session = self._active_session()
            self._attach_runtime(session)
            frames = _strip_heavy_frames(session.frames[-MAX_RUNNING_PUBLIC_FRAMES:])
            memory_summary = self._memory_summary(session)
            return {
                "schema_id": f"{APP_SCHEMA}.status",
                "session_id": session.session_id,
                "updated_at": session.updated_at,
                "messages": session.messages[-20:],
                "turns": session.turns[-20:],
                "logs": session.logs[-80:],
                "frames": frames,
                "frame_window": {
                    "retained_total": len(session.frames),
                    "returned": len(frames),
                    "mode": "running_tail" if session.running_turn_id else "recent_tail",
                    "truncated": len(session.frames) > len(frames),
                },
                "running": {
                    "active": bool(session.running_turn_id),
                    "turn_id": session.running_turn_id,
                    "started_at": session.running_started_at,
                    "config": session.running_config,
                    "error": session.running_error,
                    "phase": session.running_phase or ("running" if session.running_turn_id else "idle"),
                    "progress": session.running_progress,
                },
                "audit": self._audit_summary(session, memory_summary=memory_summary),
                "memory_persistence": memory_summary,
                "boundary": self._boundary_flags(),
            }

    def send_turn(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            session, job = self._prepare_turn_locked(payload)
            turn_record = self._execute_turn_job(session, job, save_each_tick=False)
            return {
                "schema_id": f"{APP_SCHEMA}.turn_response",
                "session": self._public_session(session, include_frames=True),
                "turn": turn_record,
                "new_frames": _strip_heavy_frames(session.frames[-int(turn_record.get("frame_count", 0) or 0):]),
            }

    def start_turn(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            session, job = self._prepare_turn_locked(payload)
            if session.running_turn_id:
                raise ValueError(f"session_busy:{session.running_turn_id}")
            session.running_turn_id = str(job["turn_id"])
            session.running_started_at = time.time()
            session.running_config = asdict(job["config"])
            session.running_error = ""
            session.running_phase = "running"
            session.running_progress = {
                "phase": "running",
                "turn_id": job["turn_id"],
                "tick_offset": 0,
                "max_ticks": job["config"].max_ticks,
                "runtime_avg_ms": 0.0,
                "target_tick_ms": TARGET_TICK_MS,
            }
            session.logs.append(_log("info", "AP 后台 tick 已启动", turn_id=job["turn_id"], max_ticks=job["config"].max_ticks))
            self._save_session(session)
            self._write_index()
            thread = threading.Thread(target=self._run_turn_job_background, args=(session.session_id, job), daemon=True)
            thread.start()
            return {
                "schema_id": f"{APP_SCHEMA}.turn_started",
                "session": self._public_session(session, include_frames=True),
                "turn_id": job["turn_id"],
            }

    def _prepare_turn_locked(self, payload: dict[str, Any]) -> tuple[DialogueSession, dict[str, Any]]:
        session_id = str(payload.get("session_id", "") or self._active_session_id)
        session = self._load_or_active(session_id)
        if session.running_turn_id:
            raise ValueError(f"session_busy:{session.running_turn_id}")
        self._attach_runtime(session)
        text = str(payload.get("text", "") or "")
        image_bytes = _decode_data_url(payload.get("image_data_url")) if session.config.image_input_enabled else None
        image_meta = self._save_input_image(session, payload.get("image_data_url")) if image_bytes else {}
        audio_bytes = _decode_data_url(payload.get("audio_data_url"))
        audio_meta = self._save_input_audio(session, payload.get("audio_data_url")) if audio_bytes else {}
        process_state_items = _sanitize_process_state_items(payload.get("process_state_items"))
        overrides = payload.get("config_overrides") if isinstance(payload.get("config_overrides"), dict) else {}
        turn_config = _merged_config(session.config, overrides)
        turn_id = f"turn-{len(session.turns) + 1:04d}"
        now = time.time()
        user_message = {
            "role": "user",
            "turn_id": turn_id,
            "text": text,
            "created_at": now,
            "image": image_meta,
            "audio": audio_meta,
            "process_sidecar": {"item_count": len(process_state_items), "answer_payload": None, "expected_action": None} if process_state_items else {},
        }
        session.messages.append(user_message)
        session.logs.append(_log("info", "收到用户输入", turn_id=turn_id, text_preview=text[:80], has_image=bool(image_bytes), has_audio=bool(audio_bytes)))
        session.updated_at = time.time()
        return session, {
            "turn_id": turn_id,
            "text": text,
            "image_bytes": image_bytes,
            "image_meta": image_meta,
            "audio_bytes": audio_bytes,
            "audio_meta": audio_meta,
            "process_state_items": process_state_items,
            "config": turn_config,
            "start_tick": -1 if session.runtime is None else int(session.runtime.tick_index),
        }

    def _run_turn_job_background(self, session_id: str, job: dict[str, Any]) -> None:
        try:
            with self._lock:
                session = self._load_or_active(session_id)
            self._execute_turn_job(session, job, save_each_tick=True)
        except Exception as exc:
            with self._lock:
                try:
                    session = self._load_or_active(session_id)
                    session.running_error = str(exc)
                    session.running_turn_id = ""
                    session.logs.append(_log("error", "AP 后台 tick 异常停止", turn_id=job.get("turn_id"), error=str(exc)))
                    session.updated_at = time.time()
                    self._save_session(session)
                    self._write_index()
                except Exception:
                    pass

    def _execute_turn_job(self, session: DialogueSession, job: dict[str, Any], *, save_each_tick: bool) -> dict[str, Any]:
        with session.run_lock:
            turn_id = str(job["turn_id"])
            frames: list[dict[str, Any]] = []
            raw_records: list[dict[str, Any]] = []
            commit_text = ""
            committed = False
            turn_started = time.perf_counter()
            frame_start_index = len(session.frames)
            try:
                for frame, trace, event_commit, done in self._iter_turn_frames(
                    session,
                    text=str(job.get("text", "") or ""),
                    image_bytes=job.get("image_bytes"),
                    audio_bytes=job.get("audio_bytes"),
                    process_state_items=job.get("process_state_items", []),
                    turn_id=turn_id,
                    config=job["config"],
                ):
                    frames.append(frame)
                    raw_records.append({"frame": frame, "trace": trace})
                    if event_commit and not commit_text:
                        commit_text = event_commit
                    with self._lock:
                        session.frames.append(frame)
                        if len(session.frames) > MAX_SESSION_FRAMES:
                            overflow = len(session.frames) - MAX_SESSION_FRAMES
                            session.frames = session.frames[overflow:]
                            frame_start_index = max(0, frame_start_index - overflow)
                        session.logs.extend(_session_rollup_logs(frame, offset=len(frames)))
                        session.logs = session.logs[-MAX_SESSION_LOGS:]
                        session.running_phase = "running"
                        session.running_progress = _turn_progress(
                            phase="running",
                            turn_id=turn_id,
                            tick_offset=len(frames),
                            max_ticks=int(job["config"].max_ticks),
                            frames=frames,
                            started_at=session.running_started_at,
                        )
                        session.updated_at = time.time()
                        if save_each_tick and (len(frames) == 1 or done or len(frames) % 20 == 0):
                            self._save_session(session)
                    if done:
                        break
                committed = bool(commit_text)
                flush_trace = {}
                discard_trace = {}
                if session.runtime is not None:
                    persistence_adapter = getattr(getattr(session.runtime, "memory", None), "_persistence", None)
                    flusher = getattr(persistence_adapter, "flush", None)
                    discard_pending = getattr(persistence_adapter, "discard_pending", None)
                    if committed and callable(flusher):
                        flush_trace = dict(flusher() or {})
                        runtime_memory = getattr(session.runtime, "memory", None)
                        runtime_state_flusher = getattr(runtime_memory, "flush_runtime_state", None)
                        if callable(runtime_state_flusher):
                            runtime_state_trace = dict(runtime_state_flusher(reason="turn_complete") or {})
                            if runtime_state_trace.get("written"):
                                flush_trace["runtime_state"] = runtime_state_trace
                    elif not committed and callable(discard_pending):
                        discard_trace = dict(discard_pending(reason="free_dialogue_no_commit") or {})
                if flush_trace.get("flushed"):
                    with self._lock:
                        session.logs.append(
                            _log(
                                "debug",
                                "本轮记忆已批量写入本地持久化库",
                                turn_id=turn_id,
                                flushed=flush_trace.get("flushed"),
                                rows_written=flush_trace.get("rows_written"),
                                backend=flush_trace.get("backend"),
                            )
                        )
                if discard_trace.get("discarded"):
                    with self._lock:
                        session.logs.append(
                            _log(
                                "debug",
                                "未提交草稿未写入权威记忆库",
                                turn_id=turn_id,
                                discarded=discard_trace.get("discarded"),
                                reason=discard_trace.get("reason"),
                            )
                        )
                reconstruct_started = time.perf_counter()
                with self._lock:
                    session.running_phase = "reconstructing"
                    session.running_progress = _turn_progress(
                        phase="reconstructing",
                        turn_id=turn_id,
                        tick_offset=0,
                        max_ticks=len(raw_records),
                        frames=frames,
                        started_at=session.running_started_at,
                    )
                    session.updated_at = time.time()
                    if save_each_tick:
                        self._save_session(session)
                final_frames: list[dict[str, Any]] = []
                reconstruct_offsets = _reconstruct_offsets_for_turn(len(raw_records))
                for index, record in enumerate(raw_records):
                    base_frame = dict(record.get("frame", {}) or {})
                    trace = dict(record.get("trace", {}) or {})
                    if index in reconstruct_offsets:
                        full_frame = self._reconstruct_frame(session, base_frame=base_frame, trace=trace)
                    else:
                        full_frame = dict(base_frame)
                        perf = dict(full_frame.get("performance", {}) or {})
                        full_frame["performance"] = {
                            **perf,
                            "reconstruct_ms": 0.0,
                            "render_ms": 0.0,
                            "lab_total_ms": perf.get("lab_total_ms", perf.get("runtime_ms", 0.0)),
                            "target_tick_ms": TARGET_TICK_MS,
                            "audit_reconstructed": False,
                            "audit_reconstruct_skipped": True,
                        }
                        full_frame["logs"] = list(full_frame.get("logs", []) or [])[:4] + [
                            _log(
                                "debug",
                                "本帧保留轻量审计，完整内心重建留给关键帧",
                                tick=full_frame.get("tick_index"),
                                policy="keyframe_reconstruction",
                            )
                        ]
                    final_frames.append(full_frame)
                    with self._lock:
                        session.running_progress = _turn_progress(
                            phase="reconstructing",
                            turn_id=turn_id,
                            tick_offset=index + 1,
                            max_ticks=len(raw_records),
                            frames=final_frames or frames,
                            started_at=session.running_started_at,
                        )
                        if save_each_tick and ((index + 1) == len(raw_records) or (index + 1) % 32 == 0):
                            self._save_session(session)
                reconstruct_total_ms = (time.perf_counter() - reconstruct_started) * 1000.0
                with self._lock:
                    frames = final_frames
                    session.frames = session.frames[:frame_start_index] + final_frames
                    session.frames = session.frames[-MAX_SESSION_FRAMES:]
                    self._append_full_frames(session, final_frames)
                    if committed:
                        session.messages.append({"role": "ap", "turn_id": turn_id, "text": commit_text, "created_at": time.time(), "committed": True})
                        session.logs.append(_log("info", "AP 已提交回复", turn_id=turn_id, text_preview=commit_text[:80]))
                    else:
                        latest_draft = frames[-1]["draft"]["visible_text"] if frames else ""
                        session.logs.append(_log("warn", "AP 本轮未提交，保留草稿与审计轨迹", turn_id=turn_id, draft_preview=latest_draft[:80]))
                    turn_record = {
                        "turn_id": turn_id,
                        "input_text": str(job.get("text", "") or ""),
                        "image": job.get("image_meta", {}) or {},
                        "audio": job.get("audio_meta", {}) or {},
                        "process_state_item_count": len(list(job.get("process_state_items", []) or [])),
                        "process_sidecar_enabled": bool(job.get("process_state_items")),
                        "started_tick": int(job.get("start_tick", -1) or -1),
                        "ended_tick": -1 if session.runtime is None else int(session.runtime.tick_index),
                        "frame_count": len(frames),
                        "committed": committed,
                        "commit_text": commit_text,
                        "config": asdict(job["config"]),
                        "performance": _turn_performance_summary(frames, total_ms=(time.perf_counter() - turn_started) * 1000.0, audit_reconstruct_ms=reconstruct_total_ms),
                        "boundary": self._boundary_flags(),
                    }
                    session.turns.append(turn_record)
                    session.running_turn_id = ""
                    session.running_started_at = 0.0
                    session.running_config = {}
                    session.running_phase = "finished"
                    session.running_progress = _turn_progress(
                        phase="finished",
                        turn_id=turn_id,
                        tick_offset=len(frames),
                        max_ticks=len(frames),
                        frames=frames,
                        started_at=0.0,
                    )
                    session.updated_at = time.time()
                    session.logs = session.logs[-MAX_SESSION_LOGS:]
                    self._save_session(session)
                    self._write_index()
                    return turn_record
            except Exception:
                with self._lock:
                    session.running_turn_id = ""
                    session.running_started_at = 0.0
                    session.running_config = {}
                    session.running_phase = "error"
                    session.running_progress = {"phase": "error", "turn_id": turn_id}
                raise

    def run_examples(self) -> dict[str, Any]:
        examples = [
            "你好，今天先随便聊两句。",
            "我教你一个小设定：我桌上那盆植物叫小绿。",
            "隔一会儿如果我问小绿是谁，你要试着想起刚才那句话。",
            "噪声测试：@@@ 这句里有点乱 但我还是想让你抓住重点",
            "如果 3 个盒子里各有 4 颗糖，一共有多少颗？",
            "刚才我说错了，那盆植物其实叫青团。",
            "现在小绿，啊不，青团是谁？",
        ]
        session = self._active_session()
        outputs = []
        for text in examples:
            outputs.append(self.send_turn({"session_id": session.session_id, "text": text})["turn"])
        return {
            "schema_id": f"{APP_SCHEMA}.example_run",
            "session_id": session.session_id,
            "turns": outputs,
            "note": "examples_are_inputs_only;no_answer_payload_or_student_side_teacher",
        }

    def submit_user_feedback(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            session_id = str(payload.get("session_id", "") or self._active_session_id)
            session = self._load_or_active(session_id)
            if session.running_turn_id:
                raise ValueError(f"session_busy:{session.running_turn_id}")
            self._attach_runtime(session)
            if session.runtime is None:
                raise ValueError("runtime_not_attached")
            turn_id = str(payload.get("turn_id", "") or "")
            feedback_kind = str(payload.get("feedback", "") or payload.get("kind", "") or "").strip().lower()
            if feedback_kind not in {"reward", "punish"}:
                raise ValueError("feedback_must_be_reward_or_punish")
            reason = _safe_user_text(payload.get("reason"), limit=180)
            target_turn = None
            for row in reversed(session.turns):
                if not turn_id or str(row.get("turn_id", "") or "") == turn_id:
                    target_turn = row
                    turn_id = str(row.get("turn_id", "") or turn_id)
                    break
            if target_turn is None:
                raise ValueError("turn_not_found")
            target_reply = str(target_turn.get("commit_text", "") or "")
            reward = 0.42 if feedback_kind == "reward" else 0.0
            punishment = 0.52 if feedback_kind == "punish" else 0.0
            correctness = 0.36 if feedback_kind == "reward" else 0.0
            queue_trace = session.runtime.queue_external_feedback(
                reward=reward,
                punishment=punishment,
                correctness=correctness,
                confidence=1.0,
                source="free_dialogue_user_feedback_button",
                notes=[
                    "user_manual_feedback",
                    "ordinary_action_feedback_sa",
                    "not_keyword_rule",
                    "not_reply_blacklist",
                ],
                target_turn_id=turn_id,
                target_reply_preview=target_reply[:120],
                feedback_reason=reason,
                feedback_kind=feedback_kind,
                feedback_scope="contextual_memory_only",
                feedback_repair_intent="context_specific_user_feedback",
            )
            started = time.perf_counter()
            trace = session.runtime.process_multimodal_tick("", memory_bootstrap=False, trace_mode=session.config.trace_mode)
            runtime_ms = (time.perf_counter() - started) * 1000.0
            frame = self._build_light_frame(session, trace=trace, turn_id=f"{turn_id}-feedback", offset=0, runtime_ms=runtime_ms)
            session.frames.append(frame)
            if len(session.frames) > MAX_SESSION_FRAMES:
                session.frames = session.frames[-MAX_SESSION_FRAMES:]
            feedback_record = {
                "schema_id": f"{APP_SCHEMA}.user_feedback",
                "created_at": _iso_now(),
                "turn_id": turn_id,
                "feedback": feedback_kind,
                "reward": reward,
                "punishment": punishment,
                "correctness": correctness,
                "reason": reason,
                "target_reply_preview": target_reply[:120],
                "queue_trace": queue_trace,
                "feedback_tick": int(trace.get("tick_index", -1) or -1),
                "policy": "manual_feedback_is_written_as_ap_external_action_feedback_not_keyword_rule",
            }
            target_turn.setdefault("user_feedback", [])
            target_turn["user_feedback"].append(feedback_record)
            session.logs.append(
                _log(
                    "info",
                    "用户反馈已写入 AP 行动反馈",
                    turn_id=turn_id,
                    feedback=feedback_kind,
                    reason=reason[:80],
                )
            )
            flusher = getattr(getattr(session.runtime, "memory", None), "_persistence", None)
            flush_trace = {}
            if flusher is not None and callable(getattr(flusher, "flush", None)):
                flush_trace = dict(flusher.flush() or {})
            runtime_memory = getattr(session.runtime, "memory", None)
            runtime_state_flusher = getattr(runtime_memory, "flush_runtime_state", None)
            if callable(runtime_state_flusher):
                runtime_state_trace = dict(runtime_state_flusher(reason="user_feedback") or {})
                if runtime_state_trace.get("written"):
                    flush_trace["runtime_state"] = runtime_state_trace
            session.updated_at = time.time()
            self._save_session(session)
            self._write_index()
            return {
                "schema_id": f"{APP_SCHEMA}.user_feedback_response",
                "ok": True,
                "feedback": feedback_record,
                "flush_trace": flush_trace,
                "session": self._public_session(session, include_frames=True),
            }

    def export_report(self) -> dict[str, Any]:
        with self._lock:
            session = self._active_session()
            report_dir = ROOT / "GL_TaskBuilder" / "dialogue_lab" / "reports"
            report_dir.mkdir(parents=True, exist_ok=True)
            memory_summary = self._memory_summary(session)
            payload = {
                "schema_id": f"{APP_SCHEMA}.acceptance_report",
                "created_at": _iso_now(),
                "session": self._public_session(session, include_frames=False),
                "summary": self._acceptance_summary(session),
                "memory_persistence": memory_summary,
                "boundary": self._boundary_flags(),
                "paths": {
                    "data_dir": str(self.data_dir),
                    "jsonl_fallback_path": str(self._memory_path()),
                    "session_file": str(self._session_path(session.session_id)),
                    "full_frames_jsonl": str(self._full_frames_path(session.session_id)),
                },
            }
            json_path = report_dir / "free_dialogue_lab_report.json"
            html_path = report_dir / "OpenWorld_FreeDialogueLab_Report.html"
            self._write_json(json_path, payload)
            html_path.write_text(_render_report_html(payload), encoding="utf-8")
            return {**payload, "output_paths": {"json": str(json_path), "html": str(html_path)}}

    def _run_until_pause(
        self,
        session: DialogueSession,
        *,
        text: str,
        image_bytes: bytes | None,
        turn_id: str,
        config: LabConfig,
        audio_bytes: bytes | None = None,
        process_state_items: list[dict[str, Any]] | None = None,
    ) -> tuple[list[dict[str, Any]], str]:
        assert session.runtime is not None
        frames: list[dict[str, Any]] = []
        commit_text = ""
        for frame, _trace, event_commit, done in self._iter_turn_frames(
            session,
            text=text,
            image_bytes=image_bytes,
            audio_bytes=audio_bytes,
            process_state_items=process_state_items,
            turn_id=turn_id,
            config=config,
        ):
            frames.append(frame)
            if event_commit and not commit_text:
                commit_text = event_commit
            if done:
                break
        return frames, commit_text

    def _iter_turn_frames(
        self,
        session: DialogueSession,
        *,
        text: str,
        image_bytes: bytes | None,
        turn_id: str,
        config: LabConfig,
        audio_bytes: bytes | None = None,
        process_state_items: list[dict[str, Any]] | None = None,
    ):
        assert session.runtime is not None
        commit_text = ""
        post_commit_remaining = -1
        total_cap = int(config.max_ticks)
        for offset in range(total_cap):
            tick_text = text if offset == 0 else ""
            tick_image = image_bytes if offset == 0 else None
            tick_audio = audio_bytes if offset == 0 else None
            runtime_started = time.perf_counter()
            sidecar = _process_state_sidecar_intervention(process_state_items, turn_id=turn_id) if offset == 0 else None
            trace = session.runtime.process_multimodal_tick(
                tick_text,
                image_bytes=tick_image,
                audio_bytes=tick_audio,
                memory_bootstrap=(offset == 0),
                trace_mode=config.trace_mode,
                education_interventions=sidecar,
            )
            runtime_ms = (time.perf_counter() - runtime_started) * 1000.0
            frame = self._build_light_frame(session, trace=trace, turn_id=turn_id, offset=offset, runtime_ms=runtime_ms)
            if sidecar:
                sidecar_items = list((sidecar.get("state_items", []) or []))
                compact_sidecar = _compact_process_anchors(sidecar_items, limit=16)
                frame["process_sidecar"] = {
                    "enabled": True,
                    "item_count": len(sidecar_items),
                    "source": str(sidecar.get("source", "") or ""),
                    "teacher_kind": str(sidecar.get("teacher_kind", "") or ""),
                    "answer_payload": sidecar.get("answer_payload"),
                    "expected_action": sidecar.get("expected_action"),
                    "items": compact_sidecar,
                }
                frame["process_anchors"] = _compact_process_anchors(
                    [*list(frame.get("process_anchors", []) or []), *sidecar_items],
                    limit=24,
                )
            event_commit = _commit_from_trace(trace)
            done = False
            if event_commit and not commit_text:
                commit_text = event_commit
                post_commit_remaining = int(config.empty_ticks_after_commit)
                done = bool(config.stop_on_commit and post_commit_remaining <= 0)
            elif commit_text:
                post_commit_remaining -= 1
                done = post_commit_remaining <= 0
            if not commit_text and offset + 1 >= int(config.max_ticks):
                done = True
            yield frame, trace, event_commit, done
            if done:
                break

    def _build_light_frame(self, session: DialogueSession, *, trace: dict[str, Any], turn_id: str, offset: int, runtime_ms: float = 0.0) -> dict[str, Any]:
        assert session.runtime is not None
        draft = session.runtime.text_actuator.draft_state(current_tick=int(trace.get("tick_index", -1) or -1))
        lab_performance = {
            "runtime_ms": round(float(runtime_ms or 0.0), 4),
            "reconstruct_ms": 0.0,
            "render_ms": 0.0,
            "lab_total_ms": round(float(runtime_ms or 0.0), 4),
            "target_tick_ms": TARGET_TICK_MS,
            "audit_reconstructed": False,
        }
        frame = {
            "schema_id": f"{APP_SCHEMA}.frame",
            "turn_id": turn_id,
            "offset": int(offset),
            "tick_index": int(trace.get("tick_index", -1) or -1),
            "input_text": str((trace.get("input", {}) or {}).get("normalized_text", "") or ""),
            "draft": {
                "visible_text": str(draft.get("visible_text", "") or ""),
                "visible_length": int(draft.get("visible_length", 0) or 0),
                "cursor_index": int(draft.get("cursor_index", 0) or 0),
                "last_event_tick": int(draft.get("last_event_tick", -1) or -1),
                "recent_events": list((trace.get("text_output", {}) or {}).get("recent_events", []) or [])[:8],
            },
            "commit_text": _commit_from_trace(trace),
            "process_anchors": _process_anchors(trace),
            "selected_actions": _selected_actions(trace),
            "action_candidates": _action_candidates(trace),
            "thought_cloud": _light_thought_cloud(trace),
            "short_term_slots": _short_term_slots(trace, {}),
            "inner_visual": {},
            "inner_audio": {},
            "memory": {
                "fast_bn": _memory_rows(((trace.get("fast_system", {}) or {}).get("bn", []))),
                "fast_cn": _cn_rows(((trace.get("fast_system", {}) or {}).get("cn", []))),
                "slow_bn": _memory_rows(((trace.get("slow_system", {}) or {}).get("bn_prime", []))),
                "slow_cn": _cn_rows(((trace.get("slow_system", {}) or {}).get("cn_prime", []))),
            },
            "feelings": dict((trace.get("cognitive_feelings", {}) or {}).get("channels", {}) or {}),
            "focus": _focus_summary(
                {
                    "selected_labels": list((trace.get("attention", {}) or {}).get("selected_labels", []) or []),
                    "ranked_items": list(((trace.get("explainability", {}) or {}).get("focus", {}) or {}).get("ranked_items", []) or []),
                }
            ),
            "performance": lab_performance,
            "logs": _frame_logs(trace, {}, lab_performance),
        }
        return frame

    def _reconstruct_frame(self, session: DialogueSession, *, base_frame: dict[str, Any], trace: dict[str, Any]) -> dict[str, Any]:
        assert session.runtime is not None
        reconstruct_started = time.perf_counter()
        reconstruction = reconstruct_tick_observatory(
            trace,
            snapshot_lookup=session.runtime.memory.snapshot_by_id,
            successor_lookup=session.runtime.memory.successor_links,
        )
        reconstruct_ms = (time.perf_counter() - reconstruct_started) * 1000.0
        render_started = time.perf_counter()
        render_model = build_inner_world_render_model(reconstruction, inline_assets=True)
        render_ms = (time.perf_counter() - render_started) * 1000.0
        frame = dict(base_frame)
        lab_performance = {
            **dict(frame.get("performance", {}) or {}),
            "reconstruct_ms": round(reconstruct_ms, 4),
            "render_ms": round(render_ms, 4),
            "lab_total_ms": round(float((frame.get("performance", {}) or {}).get("runtime_ms", 0.0) or 0.0) + reconstruct_ms + render_ms, 4),
            "target_tick_ms": TARGET_TICK_MS,
            "audit_reconstructed": True,
        }
        frame.update(
            {
                "selected_actions": _selected_actions(trace),
                "action_candidates": _action_candidates(trace),
                "process_anchors": _process_anchors(trace),
                "thought_cloud": _thought_cloud(reconstruction),
                "short_term_slots": _short_term_slots(trace, reconstruction),
                "inner_visual": _inner_visual_summary(render_model, reconstruction),
                "inner_audio": self._inner_audio_summary_with_assets(session, frame, render_model, reconstruction),
                "memory": {
                    "fast_bn": _memory_rows(reconstruction.get("fast_system", {}).get("bn", [])),
                    "fast_cn": _cn_rows(reconstruction.get("fast_system", {}).get("cn", [])),
                    "slow_bn": _memory_rows(reconstruction.get("slow_system", {}).get("bn_prime", [])),
                    "slow_cn": _cn_rows(reconstruction.get("slow_system", {}).get("cn_prime", [])),
                },
                "feelings": dict((reconstruction.get("feelings", {}) or {}).get("cognitive", {}) or {}),
                "focus": dict(reconstruction.get("focus", {}) or {}),
                "performance": lab_performance,
                "logs": _frame_logs(trace, reconstruction, lab_performance),
            }
        )
        return frame

    def _inner_audio_summary_with_assets(self, session: DialogueSession, frame: dict[str, Any], render_model: dict[str, Any], reconstruction: dict[str, Any]) -> dict[str, Any]:
        audio = _inner_audio_summary(render_model, reconstruction)
        playback = dict(((render_model.get("audio_panel", {}) or {}).get("playback", {}) or {}))
        source = dict(playback.get("source", {}) or {})
        data_url = str(source.get("data_url", "") or "")
        if data_url.startswith("data:audio/wav;base64,"):
            try:
                raw = base64.b64decode(data_url.split(",", 1)[1], validate=False)
            except Exception:
                raw = b""
            if raw and len(raw) <= MAX_ASSET_BYTES:
                name = f"{session.session_id}_{str(frame.get('turn_id','turn'))}_{int(frame.get('tick_index', -1) or -1)}.wav"
                path = self.assets_dir / name
                path.write_bytes(raw)
                source.pop("data_url", None)
                source["playback_url"] = f"/assets/{name}"
                source["bytes"] = len(raw)
                source["playable"] = True
        audio["playback"] = {
            "enabled": bool(playback.get("enabled")) and bool(source.get("playback_url") or source.get("data_url")),
            "duration_ms": playback.get("duration_ms"),
            "source": source,
            "diagnostics": dict(((render_model.get("audio_panel", {}) or {}).get("reconstruction_diagnostics", {}) or {})),
            "mix": dict(((render_model.get("audio_panel", {}) or {}).get("audio_mix", {}) or {})),
        }
        return audio

    def _active_session(self) -> DialogueSession:
        if self._active_session_id:
            try:
                return self._load_or_active(self._active_session_id)
            except ValueError:
                self._active_session_id = ""
        rows = []
        if self.sessions_dir.exists():
            for session_path in self.sessions_dir.glob("*.json"):
                if session_path.name == "index.json" or session_path.name.endswith(".frames.jsonl"):
                    continue
                summary = self._session_summary_from_path(session_path, None)
                if summary:
                    rows.append(summary)
        rows.sort(key=lambda row: float(row.get("updated_at", 0.0) or 0.0), reverse=True)
        if rows:
            return self._load_session(str(rows[0]["session_id"]))
        session_id = _new_session_id()
        now = time.time()
        session = DialogueSession(
            session_id=session_id,
            title=DEFAULT_SESSION_TITLE,
            created_at=now,
            updated_at=now,
            config=self.config,
        )
        self._attach_runtime(session)
        self._sessions[session_id] = session
        self._active_session_id = session_id
        self._save_session(session)
        self._write_index()
        return session

    def _load_or_active(self, session_id: str) -> DialogueSession:
        clean = str(session_id or "").strip()
        if clean and clean in self._sessions:
            return self._sessions[clean]
        if clean:
            return self._load_session(clean)
        return self._active_session()

    def _attach_runtime(self, session: DialogueSession) -> None:
        desired_signature = self._runtime_signature(session.config)
        current_signature = str(session.runtime_signature or "")
        if session.runtime is not None and current_signature == desired_signature and not session.runtime_reload_pending:
            return
        if session.runtime is not None and session.running_turn_id:
            session.runtime_reload_pending = True
            session.warm_load_trace = dict(session.warm_load_trace or {})
            session.warm_load_trace.setdefault("schema_id", "apv21_warm_load/v1")
            session.warm_load_trace["runtime_reload_pending"] = True
            session.warm_load_trace["runtime_signature"] = current_signature or desired_signature
            session.warm_load_trace["runtime_reload_reason"] = "running_turn_in_progress"
            return
        if session.runtime is not None:
            self._detach_runtime(session)
        runtime = APV21Runtime(config=runtime_config_for_profile(session.config.performance_profile, target_tick_ms=TARGET_TICK_MS))
        if bool(session.config.memory_persistence_enabled):
            adapter, attach_report = self._build_memory_persistence()
            runtime.memory._persistence = adapter
            session.warm_load_trace = runtime.memory.warm_load_from_persistence(
                limit_per_kind=session.config.warm_load_limit_per_kind,
                learn_relations_from_loaded=True,
            )
            boundary_marker = getattr(runtime.memory, "mark_successor_boundary", None)
            if callable(boundary_marker):
                session.warm_load_trace["post_warm_load_successor_boundary"] = boundary_marker(reason="dialogue_runtime_attach_after_warm_load")
        else:
            attach_report = {
                "backend": "none",
                "attached": False,
                "fallback": False,
                "reason": "disabled_by_lab_config",
            }
            runtime.memory._persistence = NullMemoryPersistence()
            session.warm_load_trace = {"loaded": 0, "policy": "disabled_by_lab_config"}
        session.warm_load_trace["persistence_attach"] = attach_report
        runtime.process_text_tick("", memory_bootstrap=True, trace_mode="summary")
        boundary_marker = getattr(runtime.memory, "mark_successor_boundary", None)
        if callable(boundary_marker):
            session.warm_load_trace["post_bootstrap_successor_boundary"] = boundary_marker(reason="dialogue_runtime_attach_after_bootstrap_tick")
        flusher = getattr(runtime.memory._persistence, "flush", None)
        if callable(flusher):
            flusher()
        session.runtime = runtime
        session.runtime_signature = desired_signature
        session.runtime_reload_pending = False
        level = "info" if attach_report.get("backend") in {"postgresql_pgvector", "sqlite_local"} else "warn"
        session.logs.append(
            _log(
                level,
                "AP runtime 已挂载",
                warm_load=session.warm_load_trace,
                memory_backend=attach_report.get("backend"),
                memory_ready=attach_report.get("ready"),
                blockers=attach_report.get("blockers", []),
            )
        )

    def _detach_runtime(self, session: DialogueSession) -> None:
        runtime = session.runtime
        if runtime is None:
            return
        persistence_adapter = getattr(getattr(runtime, "memory", None), "_persistence", None)
        closer = getattr(persistence_adapter, "close", None)
        if callable(closer):
            try:
                closer()
            except Exception:
                pass
        session.runtime = None

    @staticmethod
    def _runtime_signature(config: LabConfig) -> str:
        return json.dumps(asdict(config.normalized()), ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    def _memory_path(self) -> Path:
        return self.memory_dir / "apv21_dialogue_memory.jsonl"

    def _sqlite_memory_path(self) -> Path:
        override = str(os.environ.get(SQLITE_PATH_ENV, "") or "").strip()
        if override:
            return Path(override).expanduser().resolve()
        return self.memory_dir / "apv21_dialogue_memory.sqlite3"

    def _legacy_jsonl_summary(self) -> dict[str, Any]:
        rows = []
        for path in sorted(self.memory_dir.glob("apv21_dialogue_memory.legacy_jsonl_fallback_*"), key=lambda p: p.stat().st_mtime if p.exists() else 0, reverse=True):
            try:
                rows.append({"path": str(path), "bytes": int(path.stat().st_size), "mtime": float(path.stat().st_mtime)})
            except OSError:
                continue
        return {
            "count": len(rows),
            "bytes": sum(int(row.get("bytes", 0) or 0) for row in rows),
            "files": rows[:5],
            "active": False,
            "note": "历史 JSONL fallback 已停用；仅保留作人工审计/迁移参考，不参与当前 AP 运行。",
        }

    def _memory_summary(self, session: DialogueSession) -> dict[str, Any]:
        if session.runtime is None:
            return {"attached": False}
        summary = session.runtime.memory.persistence_summary()
        attach_report = dict((session.warm_load_trace or {}).get("persistence_attach", {}) or {})
        summary["persistence_attach"] = attach_report
        summary["long_run_ready"] = str(summary.get("backend", "") or "") in {"sqlite_local", "postgresql_pgvector"} and bool(summary.get("enabled", False))
        summary.setdefault("dialogue_lab_policy", {})
        summary["dialogue_lab_policy"] = {
            "preferred_backend": "SQLite local embedded by default; PostgreSQL/pgvector optional for advanced deployments",
            "desktop_default_backend": "SQLite single local database file",
            "postgres_pgvector_role": "optional_large_scale_or_server_backend",
            "jsonl_default": "disabled_for_long_free_dialogue",
            "jsonl_fallback_env": ALLOW_JSONL_FALLBACK_ENV,
            "session_replay_files_are_not_ap_long_term_memory": True,
            "legacy_jsonl_fallback_active": False,
            **dict(summary.get("dialogue_lab_policy", {}) or {}),
        }
        summary["legacy_jsonl_fallback"] = self._legacy_jsonl_summary()
        if str(summary.get("backend", "") or "") == "sqlite_local":
            summary["trained_dialogue_seed"] = self._sqlite_training_seed_summary()
        return summary

    def _sqlite_training_seed_summary(self) -> dict[str, Any]:
        path = self._sqlite_memory_path()
        try:
            return dialogue_seed_summary(path)
        except (OSError, sqlite3.Error, ValueError, json.JSONDecodeError) as exc:
            return {
                "schema_id": "apv21_free_dialogue_memory_seed_summary/v1",
                "ready": False,
                "target": str(path),
                "error": str(exc),
            }

    def _build_memory_persistence(self) -> tuple[Any, dict[str, Any]]:
        requested_backend = str(os.environ.get(MEMORY_BACKEND_ENV, "") or "").strip().lower()
        cfg = postgres_config_from_env()
        psycopg_available = importlib.util.find_spec("psycopg") is not None
        sqlite_path = self._sqlite_memory_path()
        health = {
            "schema_id": "apv21_dialogue_memory_backend_health/lightweight",
            "checks": {
                "requested_backend": requested_backend or "auto",
                "dsn_configured": bool(cfg and str(cfg.dsn or "").strip()),
                "psycopg_available": bool(psycopg_available),
                "sqlite_available": True,
                "sqlite_path": str(sqlite_path),
            },
            "blockers": [],
            "hints": [],
        }
        wants_postgres = requested_backend in {"postgres", "pg", "pgvector", "postgresql_pgvector"} or (not requested_backend and cfg is not None)
        wants_jsonl = requested_backend == "jsonl"
        wants_none = requested_backend in {"none", "off", "disabled"}
        if wants_postgres and not health["checks"]["dsn_configured"]:
            health["blockers"].append("APV21_PG_DSN is not set")
            health["hints"].append("Set APV21_PG_DSN=postgresql://user:password@host:5432/dbname")
        if wants_postgres and not health["checks"]["psycopg_available"]:
            health["blockers"].append("psycopg is not installed")
            health["hints"].append("Install psycopg in the active Python environment")
        attach_report = {
            "schema_id": f"{APP_SCHEMA}.memory_persistence_attach/v1",
            "preferred_backend": "sqlite_local",
            "optional_advanced_backend": "postgresql_pgvector",
            "backend": "none",
            "attached": False,
            "ready": False,
            "fallback": False,
            "requested_backend": requested_backend or "auto",
            "jsonl_fallback_allowed": _env_truthy(ALLOW_JSONL_FALLBACK_ENV),
            "health": health,
            "blockers": list(health.get("blockers", []) or []),
            "hints": list(health.get("hints", []) or []),
        }
        if wants_none:
            attach_report["hints"].append(f"{MEMORY_BACKEND_ENV}=none disables authoritative AP memory persistence")
            return NullMemoryPersistence(), attach_report
        if wants_postgres and cfg is not None and psycopg_available:
            persistence = PostgresMemoryPersistence(cfg)
            try:
                persistence.ensure_schema()
                attach_report.update(
                    {
                        "backend": persistence.backend_name,
                        "attached": True,
                        "ready": True,
                        "run_id": persistence.run_id,
                        "resident_policy": persistence.summary().get("resident_policy", {}),
                    }
                )
                return persistence, attach_report
            except Exception as exc:
                try:
                    persistence.close()
                except Exception:
                    pass
                attach_report["blockers"].append(f"postgres_attach_failed:{exc}")
                attach_report["hints"].append("检查 APV21_PG_DSN、psycopg、PostgreSQL 服务和 pgvector/pg_trgm 扩展")
        if wants_jsonl and _env_truthy(ALLOW_JSONL_FALLBACK_ENV):
            persistence = JsonlMemoryPersistence(self._memory_path())
            attach_report.update(
                {
                    "backend": persistence.backend_name,
                    "attached": True,
                    "ready": False,
                    "fallback": True,
                    "path": str(self._memory_path()),
                    "warning": "jsonl_fallback_is_for_short_debug_only_not_large_scale_vector_memory",
                }
            )
            return persistence, attach_report
        if wants_jsonl:
            attach_report["blockers"].append(f"{MEMORY_BACKEND_ENV}=jsonl requires {ALLOW_JSONL_FALLBACK_ENV}=1")
            attach_report["hints"].append("JSONL is only a short debug fallback; use sqlite_local for desktop persistence")
            return NullMemoryPersistence(), attach_report
        sqlite = SqliteMemoryPersistence(
            SqlitePersistenceConfig(
                path=sqlite_path,
                run_id=str(os.environ.get("APV21_SQLITE_RUN_ID", "") or "apv21_free_dialogue_lab_local"),
                run_label=str(os.environ.get("APV21_SQLITE_RUN_LABEL", "") or "free_dialogue_lab"),
                vector_dim=64,
                resident_hot_snapshots_per_kind=max(8, int(self.config.warm_load_limit_per_kind or 4096)),
                warm_prefetch_limit=max(8, int(self.config.warm_load_limit_per_kind or 4096)),
                store_expanded_item_rows=False,
                store_derived_index_rows=True,
                store_posting_token_rows=False,
                buffered_writes=True,
                buffered_flush_limit=256,
                memory_db_budget_bytes=int(float(self.config.memory_db_budget_gb or 10.0) * 1024 * 1024 * 1024),
                forgetting_enabled=bool(self.config.forgetting_enabled),
                config={
                    "owner": "GL_TaskBuilder.dialogue_lab",
                    "memory_backend_env": MEMORY_BACKEND_ENV,
                    "sqlite_path_env": SQLITE_PATH_ENV,
                    "expanded_item_rows": "disabled_by_default_to_keep_desktop_database_small;session_replay_uses_compact_snapshots",
                    "derived_index_rows": "posting_tokens_vectors_transitions_enabled",
                    "retention_policy": "core_skill_facts_and_rewarded_paradigms_protected;ordinary_trace_memory_budget_managed",
                },
            )
        )
        try:
            sqlite.ensure_schema()
            attach_report.update(
                {
                    "backend": sqlite.backend_name,
                    "attached": True,
                    "ready": True,
                    "fallback": bool(wants_postgres and attach_report.get("blockers")),
                    "path": str(sqlite_path),
                    "run_id": sqlite.run_id,
                    "resident_policy": sqlite.summary().get("resident_policy", {}),
                    "hints": list(attach_report.get("hints", []) or [])
                    + ["SQLite is the desktop default: no Docker, WSL, server, or credentials required"],
                }
            )
            return sqlite, attach_report
        except Exception as exc:
            try:
                sqlite.close()
            except Exception:
                pass
            attach_report["blockers"].append(f"sqlite_attach_failed:{exc}")
            attach_report["hints"].append("Check local write permission for the dialogue_lab memory directory")
        attach_report["hints"].append(f"短程 UI 可继续审计；长程自然对话请配置 APV21_PG_DSN 和 psycopg，或显式设置 {ALLOW_JSONL_FALLBACK_ENV}=1 仅作短调试")
        return NullMemoryPersistence(), attach_report

    def _load_config(self) -> LabConfig:
        if not self.config_path.exists():
            return LabConfig().normalized()
        try:
            payload = json.loads(self.config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return LabConfig().normalized()
        if isinstance(payload, dict) and "config" in payload:
            payload = payload["config"]
        try:
            loaded = {key: payload[key] for key in asdict(LabConfig()).keys() if key in payload}
            if "performance_profile" not in loaded:
                loaded["performance_profile"] = "realtime"
            return LabConfig(**loaded).normalized()
        except Exception:
            return LabConfig().normalized()

    def _ensure_dirs(self) -> None:
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        self.assets_dir.mkdir(parents=True, exist_ok=True)
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        if not self.config_path.exists():
            self._write_json(self.config_path, asdict(self.config))

    def _load_index(self) -> None:
        if not self.index_path.exists():
            self._write_index()
            return
        try:
            payload = json.loads(self.index_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        active = str(payload.get("active_session_id", "") or "")
        if active:
            self._active_session_id = active

    def _index_rows_by_id(self) -> dict[str, dict[str, Any]]:
        if not self.index_path.exists():
            return {}
        try:
            payload = json.loads(self.index_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}
        rows = payload.get("sessions", []) if isinstance(payload, dict) else []
        return {
            str(row.get("session_id", "") or ""): dict(row)
            for row in rows
            if isinstance(row, dict) and row.get("session_id")
        }

    def _write_index(self) -> None:
        rows = []
        old_rows = self._index_rows_by_id()
        for path in self.sessions_dir.glob("*.json"):
            if path.name == "index.json" or path.name.endswith(".frames.jsonl"):
                continue
            summary = self._session_summary_from_path(path, old_rows.get(path.stem))
            if summary:
                rows.append(summary)
        rows.sort(key=lambda row: float(row.get("updated_at", 0.0) or 0.0), reverse=True)
        self._write_json(self.index_path, {"schema_id": f"{APP_SCHEMA}.session_index", "active_session_id": self._active_session_id, "sessions": rows[:80]})

    def _session_path(self, session_id: str) -> Path:
        return self.sessions_dir / f"{_clean_session_id(session_id)}.json"

    def _full_frames_path(self, session_id: str) -> Path:
        return self.sessions_dir / f"{_clean_session_id(session_id)}.frames.jsonl"

    def _load_session(self, session_id: str) -> DialogueSession:
        clean = _clean_session_id(session_id)
        path = self._session_path(clean)
        if not path.exists():
            raise ValueError(f"session_not_found:{clean}")
        if path.stat().st_size > MAX_SESSION_JSON_READ_BYTES:
            summary = self._session_summary_from_path(path, self._index_rows_by_id().get(clean)) or {}
            session = DialogueSession(
                session_id=clean,
                title=str(summary.get("title", DEFAULT_SESSION_TITLE) or DEFAULT_SESSION_TITLE),
                created_at=float(summary.get("created_at", time.time()) or time.time()),
                updated_at=float(summary.get("updated_at", time.time()) or time.time()),
                config=self.config,
                logs=[
                    _log(
                        "warn",
                        "旧会话文件过大，本次只载入摘要；可删除或清空后重新测试",
                        bytes=path.stat().st_size,
                        limit=MAX_SESSION_JSON_READ_BYTES,
                    )
                ],
            )
            self._sessions[clean] = session
            self._active_session_id = clean
            return session
        payload = json.loads(path.read_text(encoding="utf-8"))
        cfg = LabConfig(**{key: (payload.get("config", {}) or {}).get(key, getattr(self.config, key)) for key in asdict(LabConfig()).keys()}).normalized()
        session = DialogueSession(
            session_id=clean,
            title=str(payload.get("title", DEFAULT_SESSION_TITLE) or DEFAULT_SESSION_TITLE),
            created_at=float(payload.get("created_at", time.time()) or time.time()),
            updated_at=float(payload.get("updated_at", time.time()) or time.time()),
            config=cfg,
            messages=list(payload.get("messages", []) or []),
            frames=_strip_heavy_frames(list(payload.get("frames", []) or [])),
            logs=list(payload.get("logs", []) or []),
            turns=list(payload.get("turns", []) or []),
            runtime_signature=str(payload.get("runtime_signature", "") or ""),
            runtime_reload_pending=bool(payload.get("runtime_reload_pending", False)),
            warm_load_trace=dict(payload.get("warm_load_trace", {}) or {}),
            running_phase=str(payload.get("running_phase", "") or ""),
            running_progress=dict(payload.get("running_progress", {}) or {}),
        )
        if not session.running_turn_id and session.running_phase in {"running", "reconstructing"}:
            old_progress = dict(session.running_progress or {})
            session.running_phase = "interrupted"
            session.running_progress = {
                **old_progress,
                "phase": "interrupted",
                "interrupted": True,
                "note": "server_restarted_or_previous_background_job_missing",
            }
            session.logs.append(
                _log(
                    "warn",
                    "检测到上次后台运行已中断，已停止显示为正在运行",
                    turn_id=old_progress.get("turn_id"),
                    tick_offset=old_progress.get("tick_offset"),
                    max_ticks=old_progress.get("max_ticks"),
                )
            )
            session.logs = session.logs[-MAX_SESSION_LOGS:]
        self._sessions[clean] = session
        self._active_session_id = clean
        try:
            if path.stat().st_size > 2_000_000:
                session.logs.append(
                    _log(
                        "info",
                        "已把旧版大体积会话压缩为轻量回放格式",
                        previous_bytes=path.stat().st_size,
                        policy="session_json_keeps_public_replay_only;full_audit_jsonl_is_bounded_and_disposable",
                    )
                )
                session.logs = session.logs[-MAX_SESSION_LOGS:]
                self._save_session(session)
        except OSError:
            pass
        return session

    def _save_session(self, session: DialogueSession) -> None:
        frames = _strip_heavy_frames(session.frames[-MAX_SESSION_FRAMES:])
        payload = {
            "schema_id": f"{APP_SCHEMA}.session",
            "session_id": session.session_id,
            "title": session.title,
            "created_at": session.created_at,
            "updated_at": session.updated_at,
            "config": asdict(session.config.normalized()),
            "messages": session.messages[-500:],
            "frames": frames,
            "logs": session.logs[-MAX_SESSION_LOGS:],
            "turns": session.turns[-500:],
            "runtime_signature": session.runtime_signature,
            "runtime_reload_pending": session.runtime_reload_pending,
            "warm_load_trace": session.warm_load_trace,
            "running_phase": session.running_phase,
            "running_progress": session.running_progress,
        }
        self._write_compact_json(self._session_path(session.session_id), payload)

    def _session_summary_from_path(self, path: Path, fallback: dict[str, Any] | None) -> dict[str, Any] | None:
        try:
            size = path.stat().st_size
        except OSError:
            return fallback
        if size <= MAX_SESSION_JSON_READ_BYTES:
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                return fallback
            summary = _session_summary_from_payload(payload)
            summary["bytes"] = size
            return summary
        head = ""
        try:
            head = path.open("rb").read(SESSION_SUMMARY_HEAD_BYTES).decode("utf-8", "ignore")
        except OSError:
            pass
        summary = dict(fallback or {})
        summary.setdefault("session_id", path.stem)
        summary["session_id"] = _json_head_value(head, "session_id") or str(summary.get("session_id") or path.stem)
        summary["title"] = _json_head_value(head, "title") or str(summary.get("title") or DEFAULT_SESSION_TITLE)
        summary["created_at"] = _json_head_float(head, "created_at", float(summary.get("created_at", 0.0) or 0.0))
        summary["updated_at"] = _json_head_float(head, "updated_at", float(summary.get("updated_at", path.stat().st_mtime) or path.stat().st_mtime))
        summary["message_count"] = int(summary.get("message_count", 0) or 0)
        summary["turn_count"] = int(summary.get("turn_count", 0) or 0)
        summary["frame_count"] = int(summary.get("frame_count", 0) or 0)
        summary["bytes"] = size
        summary["oversized"] = True
        return summary

    def _append_full_frames(self, session: DialogueSession, frames: list[dict[str, Any]]) -> None:
        if not frames:
            return
        path = self._full_frames_path(session.session_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            if path.exists() and path.stat().st_size > MAX_AUDIT_JSONL_BYTES:
                path.write_text("", encoding="utf-8")
                session.logs.append(_log("warn", "审计 JSONL 已达到体积上限，已保留会话内最新回放帧并重置可删审计文件", limit_bytes=MAX_AUDIT_JSONL_BYTES))
        except OSError:
            pass
        rows = frames[-MAX_AUDIT_JSONL_APPEND_FRAMES:]
        compact_rows = [_audit_jsonl_frame(frame) for frame in rows]
        path.write_text(
            "\n".join(json.dumps(row, ensure_ascii=False, sort_keys=True) for row in compact_rows) + "\n",
            encoding="utf-8",
        )
        try:
            if path.stat().st_size > MAX_AUDIT_JSONL_BYTES:
                keep = compact_rows[-max(8, MAX_AUDIT_JSONL_APPEND_FRAMES // 2):]
                path.write_text(
                    "\n".join(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) for row in keep) + "\n",
                    encoding="utf-8",
                )
                session.logs.append(
                    _log(
                        "warn",
                        "审计 JSONL 已压缩到最近关键帧",
                        limit_bytes=MAX_AUDIT_JSONL_BYTES,
                        retained_frames=len(keep),
                    )
                )
        except OSError:
            pass

    def _save_input_image(self, session: DialogueSession, data_url: Any) -> dict[str, Any]:
        clean = str(data_url or "")
        if not clean.startswith("data:image/"):
            return {}
        header, _, payload = clean.partition(",")
        ext = "png"
        if "jpeg" in header or "jpg" in header:
            ext = "jpg"
        elif "webp" in header:
            ext = "webp"
        raw = _decode_data_url(clean)
        if raw is None:
            return {}
        name = f"{session.session_id}_{int(time.time()*1000)}.{ext}"
        path = self.assets_dir / name
        path.write_bytes(raw)
        return {"file": str(path), "bytes": len(raw), "mime": header[5:].split(";")[0]}

    def _save_input_audio(self, session: DialogueSession, data_url: Any) -> dict[str, Any]:
        clean = str(data_url or "")
        if not clean.startswith("data:audio/"):
            return {}
        header, _, _payload = clean.partition(",")
        mime = header[5:].split(";")[0]
        ext = "wav" if "wav" in mime or "wave" in mime else "audio"
        raw = _decode_data_url(clean)
        if raw is None:
            return {}
        name = f"{session.session_id}_{int(time.time()*1000)}.{ext}"
        path = self.assets_dir / name
        path.write_bytes(raw)
        return {"file": str(path), "bytes": len(raw), "mime": mime, "note": "外部音频输入；AP 内心音频仍从状态池数字通道重建"}

    def _public_session(self, session: DialogueSession, *, include_frames: bool) -> dict[str, Any]:
        memory_summary = self._memory_summary(session)
        payload = {
            "schema_id": f"{APP_SCHEMA}.public_session",
            "session_id": session.session_id,
            "title": session.title,
            "created_at": session.created_at,
            "updated_at": session.updated_at,
            "config": asdict(session.config.normalized()),
            "messages": session.messages,
            "turns": session.turns,
            "logs": session.logs[-MAX_PUBLIC_LOGS:],
            "warm_load_trace": session.warm_load_trace,
            "memory_persistence": memory_summary,
            "boundary": self._boundary_flags(),
            "running": {
                "active": bool(session.running_turn_id),
                "turn_id": session.running_turn_id,
                "started_at": session.running_started_at,
                "config": session.running_config,
                "error": session.running_error,
                "phase": session.running_phase or ("running" if session.running_turn_id else "idle"),
                "progress": session.running_progress,
            },
            "audit": self._audit_summary(session, memory_summary=memory_summary),
        }
        if include_frames:
            public_limit = MAX_RUNNING_PUBLIC_FRAMES if session.running_turn_id else MAX_PUBLIC_FRAMES
            payload["frames"] = _strip_heavy_frames(session.frames[-public_limit:])
            payload["frame_window"] = {
                "retained_total": len(session.frames),
                "returned": len(payload["frames"]),
                "mode": "running_tail" if session.running_turn_id else "recent_replay",
                "truncated": len(session.frames) > public_limit,
            }
        else:
            payload["frame_count"] = len(session.frames)
        return payload

    def _audit_summary(self, session: DialogueSession, *, memory_summary: dict[str, Any] | None = None) -> dict[str, Any]:
        frames = _strip_heavy_frames(list(session.frames or [])[-MAX_SESSION_FRAMES:])
        memory = memory_summary if memory_summary is not None else self._memory_summary(session)
        latest_turn = dict((session.turns or [])[-1]) if session.turns else {}
        latest_perf = dict(latest_turn.get("performance", {}) or {})
        latest_turn_id = str(latest_turn.get("turn_id", "") or "")
        performances = [dict(frame.get("performance", {}) or {}) for frame in frames if isinstance(frame, dict)]
        runtime_values = [float(perf.get("runtime_ms", 0.0) or 0.0) for perf in performances if perf.get("runtime_ms") is not None]
        lab_values = [float(perf.get("lab_total_ms", 0.0) or 0.0) for perf in performances if perf.get("lab_total_ms") is not None]
        rebuild_values_all = [
            float(perf.get("reconstruct_ms", 0.0) or 0.0) + float(perf.get("render_ms", 0.0) or 0.0)
            for perf in performances
        ]
        rebuild_values_full = [
            float(perf.get("reconstruct_ms", 0.0) or 0.0) + float(perf.get("render_ms", 0.0) or 0.0)
            for perf in performances
            if perf.get("audit_reconstructed") is True
        ]
        full_reconstruct_count = sum(1 for perf in performances if perf.get("audit_reconstructed") is True)
        light_replay_count = sum(1 for perf in performances if perf.get("audit_reconstruct_skipped") is True)
        latest_frames = [frame for frame in frames if not latest_turn_id or str(frame.get("turn_id", "") or "") == latest_turn_id]
        latest_frame_perf = [dict(frame.get("performance", {}) or {}) for frame in latest_frames if isinstance(frame, dict)]
        latest_lab_values = [float(perf.get("lab_total_ms", 0.0) or 0.0) for perf in latest_frame_perf if perf.get("lab_total_ms") is not None]
        latest_rebuild_values = [
            float(perf.get("reconstruct_ms", 0.0) or 0.0) + float(perf.get("render_ms", 0.0) or 0.0)
            for perf in latest_frame_perf
            if perf.get("audit_reconstructed") is True
        ]
        process_anchor_count = sum(len(list(frame.get("process_anchors", []) or [])) for frame in frames if isinstance(frame, dict))
        latest_process_anchor_count = sum(len(list(frame.get("process_anchors", []) or [])) for frame in latest_frames if isinstance(frame, dict))
        asset_bytes = 0
        try:
            asset_bytes = sum(path.stat().st_size for path in self.assets_dir.glob(f"{session.session_id}_*") if path.is_file())
        except OSError:
            asset_bytes = 0
        return {
            "schema_id": f"{APP_SCHEMA}.audit_summary/v1",
            "target_tick_ms": TARGET_TICK_MS,
            "avg_runtime_ms": _avg(runtime_values),
            "max_runtime_ms": round(max(runtime_values), 4) if runtime_values else 0.0,
            "avg_lab_total_ms": _avg(lab_values),
            "avg_audit_rebuild_ms": _avg(rebuild_values_full),
            "avg_audit_rebuild_ms_all_frames": _avg(rebuild_values_all),
            "full_reconstruct_frame_count": full_reconstruct_count,
            "light_replay_frame_count": light_replay_count,
            "reconstruction_policy": "keyframe_full_reconstruct_with_lightweight_all_tick_replay",
            "max_full_reconstruct_frames": MAX_FULL_RECONSTRUCT_FRAMES,
            "runtime_over_target_count": sum(1 for value in runtime_values if value > TARGET_TICK_MS),
            "frame_count_retained": len(frames),
            "latest_turn_total_ms": round(sum(latest_lab_values), 4) if latest_lab_values else float(latest_perf.get("total_ms", 0.0) or 0.0),
            "latest_turn_audit_reconstruct_ms": round(sum(latest_rebuild_values), 4) if latest_rebuild_values else float(latest_perf.get("audit_reconstruct_ms", 0.0) or 0.0),
            "latest_turn_frame_count": int(latest_turn.get("frame_count", 0) or 0),
            "process_anchor_count_retained": int(process_anchor_count),
            "latest_turn_process_anchor_count": int(latest_process_anchor_count),
            "session_json_bytes": _file_size(self._session_path(session.session_id)),
            "audit_jsonl_bytes": _file_size(self._full_frames_path(session.session_id)),
            "audit_jsonl_note": "仅用于审计回放，可删除，不是 AP 长期记忆",
            "asset_bytes": asset_bytes,
            "memory_jsonl_bytes": _file_size(self._memory_path()),
            "memory_jsonl_note": "JSONL 默认禁用；长期自由对话默认使用 SQLite 本地库，PostgreSQL/pgvector 仅作进阶后端",
            "legacy_jsonl_bytes": int((self._legacy_jsonl_summary() or {}).get("bytes", 0) or 0),
            "legacy_jsonl_note": "历史 fallback 文件已停用，不影响 AP 当前运行；可在确认无需迁移后人工清理。",
            "memory_backend": str((memory or {}).get("backend", "") or ""),
            "memory_long_run_ready": bool((memory or {}).get("long_run_ready")),
            "memory_database_bytes": int((memory or {}).get("database_bytes", 0) or 0),
            "memory_ap_table_bytes": int((memory or {}).get("ap_table_bytes", 0) or 0),
        }

    def _acceptance_summary(self, session: DialogueSession) -> dict[str, Any]:
        frames = session.frames
        latest = frames[-1] if frames else {}
        config_exists = self.config_path.exists()
        memory_summary = self._memory_summary(session)
        memory_backend = str(memory_summary.get("backend", "") or "")
        postgres_memory_attached = memory_backend == "postgresql_pgvector" and bool(memory_summary.get("enabled", False))
        sqlite_memory_attached = memory_backend == "sqlite_local" and bool(memory_summary.get("enabled", False))
        jsonl_debug_fallback = memory_backend == "jsonl" and bool(memory_summary.get("enabled", False))
        durable_memory_ready = sqlite_memory_attached or postgres_memory_attached or jsonl_debug_fallback
        session_exists = self._session_path(session.session_id).exists()
        conditions = {
            "frontend_shell_exists": (WEB_DIR / "index.html").exists() and (WEB_DIR / "app.js").exists(),
            "config_persisted": config_exists,
            "session_persisted": session_exists,
            "durable_memory_attached": durable_memory_ready,
            "sqlite_memory_attached": sqlite_memory_attached,
            "memory_persistence_available": durable_memory_ready,
            "jsonl_debug_fallback_not_default": not jsonl_debug_fallback or _env_truthy(ALLOW_JSONL_FALLBACK_ENV),
            "frames_recorded": len(frames) > 0,
            "draft_surface_visible": bool(latest.get("draft") is not None),
            "observatory_reconstruction_present": bool(latest.get("inner_visual") and latest.get("inner_audio")),
            "short_term_slots_present": bool(latest.get("short_term_slots") is not None),
            "logs_present": len(session.logs) > 0,
            "student_side_llm_false": True,
            "no_hidden_solver_flags": True,
        }
        optional_conditions = {
            "postgres_pgvector_memory_attached": postgres_memory_attached,
        }
        return {
            "passed": all(conditions.values()),
            "long_run_ready": bool(durable_memory_ready and not jsonl_debug_fallback),
            "long_run_blockers": [] if durable_memory_ready else list((memory_summary.get("persistence_attach", {}) or {}).get("blockers", []) or []),
            "conditions": conditions,
            "optional_conditions": optional_conditions,
            "message_count": len(session.messages),
            "turn_count": len(session.turns),
            "frame_count": len(frames),
            "latest_tick": latest.get("tick_index"),
            "committed_turns": sum(1 for turn in session.turns if turn.get("committed")),
            "uncommitted_turns": sum(1 for turn in session.turns if not turn.get("committed")),
        }

    def _boundary_flags(self) -> dict[str, Any]:
        return {
            "student_side_llm": False,
            "student_side_provider_called": False,
            "answer_table_lookup": False,
            "regex_answer_route": False,
            "keyword_hard_gate": False,
            "full_sentence_macro": False,
            "hidden_solver": False,
            "calculator_macro": False,
            "external_text_role": "ordinary_state_field_SA_only",
            "ui_role": "read_trace_and_send_user_input_only",
            "commit_policy": "only_text_commit_event_enters_chat_as_ap_reply",
        }

    @staticmethod
    def _write_json(path: Path, payload: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(path)

    @staticmethod
    def _write_compact_json(path: Path, payload: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        tmp.replace(path)


class LabRequestHandler(BaseHTTPRequestHandler):
    app: FreeDialogueLabApp

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        try:
            if parsed.path == "/api/health":
                return self._json(self.app.health())
            if parsed.path == "/api/config":
                return self._json(self.app.get_config())
            if parsed.path == "/api/sessions":
                return self._json(self.app.list_sessions())
            if parsed.path == "/api/session":
                return self._json(self.app.get_active_session())
            if parsed.path == "/api/session/status":
                return self._json(self.app.get_active_status())
            if parsed.path == "/api/report":
                return self._json(self.app.export_report())
            if parsed.path == "/report":
                report = self.app.export_report()
                html_path = Path((report.get("output_paths", {}) or {}).get("html", ""))
                if html_path.exists():
                    raw = html_path.read_bytes()
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(raw)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(raw)
                    return
                return self._json({"error": "report_html_not_found"}, status=HTTPStatus.NOT_FOUND)
            return self._serve_static(parsed.path)
        except Exception as exc:
            self._json({"error": str(exc)}, status=HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        try:
            payload = self._read_json()
            if parsed.path == "/api/config":
                return self._json(self.app.update_config(payload))
            if parsed.path == "/api/session/new":
                return self._json(self.app.new_session(payload.get("title")))
            if parsed.path == "/api/session/load":
                return self._json(self.app.load_session(str(payload.get("session_id", ""))))
            if parsed.path == "/api/dialogue/send":
                return self._json(self.app.send_turn(payload))
            if parsed.path == "/api/dialogue/start":
                return self._json(self.app.start_turn(payload))
            if parsed.path == "/api/dialogue/feedback":
                return self._json(self.app.submit_user_feedback(payload))
            if parsed.path == "/api/examples/run":
                return self._json(self.app.run_examples())
            self._json({"error": "not_found"}, status=HTTPStatus.NOT_FOUND)
        except Exception as exc:
            self._json({"error": str(exc)}, status=HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_DELETE(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        try:
            if parsed.path == "/api/sessions":
                return self._json(self.app.clear_sessions())
            if parsed.path == "/api/session":
                query = parse_qs(parsed.query)
                return self._json(self.app.delete_session(str((query.get("id") or [""])[0])))
            self._json({"error": "not_found"}, status=HTTPStatus.NOT_FOUND)
        except Exception as exc:
            self._json({"error": str(exc)}, status=HTTPStatus.INTERNAL_SERVER_ERROR)

    def log_message(self, format: str, *args: Any) -> None:
        sys.stdout.write("[dialogue-lab] " + (format % args) + "\n")

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length > MAX_BODY_BYTES:
            raise ValueError("request_body_too_large")
        raw = self.rfile.read(length) if length > 0 else b"{}"
        if not raw:
            return {}
        return json.loads(raw.decode("utf-8"))

    def _json(self, payload: dict[str, Any], *, status: HTTPStatus = HTTPStatus.OK) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(int(status))
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _serve_static(self, path: str) -> None:
        clean = unquote(path).lstrip("/") or "index.html"
        if clean == "app":
            clean = "index.html"
        base_dir = WEB_DIR
        if clean.startswith("assets/"):
            base_dir = self.app.assets_dir
            clean = clean.removeprefix("assets/")
        target = (base_dir / clean).resolve()
        if not str(target).startswith(str(base_dir.resolve())) or not target.exists() or target.is_dir():
            if base_dir == WEB_DIR:
                target = WEB_DIR / "index.html"
            else:
                self.send_response(HTTPStatus.NOT_FOUND)
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                return
        mime = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        raw = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", f"{mime}; charset=utf-8" if mime.startswith("text/") or mime in {"application/javascript"} else mime)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)


def create_server(*, host: str = "127.0.0.1", port: int = 8788, data_dir: Path | str = DATA_DIR) -> ThreadingHTTPServer:
    app = FreeDialogueLabApp(data_dir=data_dir)

    class Handler(LabRequestHandler):
        pass

    Handler.app = app
    server = ThreadingHTTPServer((host, int(port)), Handler)
    server.app = app  # type: ignore[attr-defined]
    return server


def _merged_config(base: LabConfig, overrides: dict[str, Any]) -> LabConfig:
    merged = asdict(base.normalized())
    for key, value in dict(overrides or {}).items():
        if key in merged:
            merged[key] = value
    return LabConfig(**merged).normalized()


def _turn_progress(*, phase: str, turn_id: str, tick_offset: int, max_ticks: int, frames: list[dict[str, Any]], started_at: float) -> dict[str, Any]:
    runtime_values = [float((frame.get("performance", {}) or {}).get("runtime_ms", 0.0) or 0.0) for frame in frames if isinstance(frame, dict)]
    return {
        "phase": phase,
        "turn_id": turn_id,
        "tick_offset": int(tick_offset),
        "max_ticks": max(0, int(max_ticks)),
        "runtime_avg_ms": _avg(runtime_values),
        "runtime_max_ms": round(max(runtime_values), 4) if runtime_values else 0.0,
        "target_tick_ms": TARGET_TICK_MS,
        "elapsed_ms": round((time.time() - float(started_at or time.time())) * 1000.0, 3) if started_at else 0.0,
    }


def _turn_performance_summary(frames: list[dict[str, Any]], *, total_ms: float, audit_reconstruct_ms: float) -> dict[str, Any]:
    perf_rows = [dict(frame.get("performance", {}) or {}) for frame in frames if isinstance(frame, dict)]
    runtime_values = [float(row.get("runtime_ms", 0.0) or 0.0) for row in perf_rows]
    lab_values = [float(row.get("lab_total_ms", 0.0) or 0.0) for row in perf_rows]
    return {
        "target_tick_ms": TARGET_TICK_MS,
        "total_ms": round(float(total_ms or 0.0), 4),
        "audit_reconstruct_ms": round(float(audit_reconstruct_ms or 0.0), 4),
        "avg_runtime_ms": _avg(runtime_values),
        "max_runtime_ms": round(max(runtime_values), 4) if runtime_values else 0.0,
        "avg_lab_total_ms": _avg(lab_values),
        "runtime_over_target_count": sum(1 for value in runtime_values if value > TARGET_TICK_MS),
        "full_reconstruct_frame_count": sum(1 for row in perf_rows if row.get("audit_reconstructed") is True),
        "light_replay_frame_count": sum(1 for row in perf_rows if row.get("audit_reconstruct_skipped") is True),
        "reconstruction_policy": "keyframe_full_reconstruct_with_lightweight_all_tick_replay",
    }


def _reconstruct_offsets_for_turn(frame_count: int) -> set[int]:
    count = max(0, int(frame_count or 0))
    if count <= MAX_FULL_RECONSTRUCT_FRAMES:
        return set(range(count))
    offsets: set[int] = set()
    offsets.update(range(min(FULL_RECONSTRUCT_HEAD_FRAMES, count)))
    tail_start = max(0, count - FULL_RECONSTRUCT_TAIL_FRAMES)
    offsets.update(range(tail_start, count))
    stride = max(1, int(FULL_RECONSTRUCT_SAMPLE_STRIDE))
    for idx in range(FULL_RECONSTRUCT_HEAD_FRAMES, tail_start, stride):
        offsets.add(idx)
    if len(offsets) > MAX_FULL_RECONSTRUCT_FRAMES:
        ordered = sorted(offsets)
        tail = [idx for idx in ordered if idx >= tail_start]
        head = [idx for idx in ordered if idx < FULL_RECONSTRUCT_HEAD_FRAMES]
        middle = [idx for idx in ordered if idx not in set(head) and idx not in set(tail)]
        keep_middle = max(0, MAX_FULL_RECONSTRUCT_FRAMES - len(head) - len(tail))
        offsets = set(head + middle[:keep_middle] + tail)
    return offsets


def _avg(values: list[float]) -> float:
    rows = [float(value) for value in values if isinstance(value, (int, float))]
    return round(sum(rows) / len(rows), 4) if rows else 0.0


def _file_size(path: Path) -> int:
    try:
        return int(path.stat().st_size)
    except OSError:
        return 0


def _strip_heavy_frames(frames: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    total = len(frames)
    current_keyframes = _reconstruct_offsets_for_turn(total) if total > MAX_FULL_RECONSTRUCT_FRAMES else set(range(total))
    for index, frame in enumerate(frames):
        perf = dict(frame.get("performance", {}) or {})
        if total > MAX_FULL_RECONSTRUCT_FRAMES and perf.get("audit_reconstructed") is True and index not in current_keyframes and not frame.get("commit_text"):
            runtime_ms = float(perf.get("runtime_ms", 0.0) or 0.0)
            perf["audit_reconstructed"] = False
            perf["audit_reconstruct_skipped"] = True
            perf["reconstruct_ms"] = 0.0
            perf["render_ms"] = 0.0
            perf["lab_total_ms"] = runtime_ms
            perf["legacy_replay_normalized"] = True
            perf["normalization_policy"] = "loaded_legacy_full_reconstruct_frames_as_current_keyframe_replay"
        keep_full = bool(perf.get("audit_reconstructed") is True or frame.get("commit_text"))
        row = {
            "schema_id": frame.get("schema_id"),
            "turn_id": frame.get("turn_id"),
            "offset": frame.get("offset"),
            "tick_index": frame.get("tick_index"),
            "input_text": frame.get("input_text"),
            "draft": frame.get("draft"),
            "commit_text": frame.get("commit_text"),
            "process_anchors": _compact_process_anchors(frame.get("process_anchors", []), limit=12 if keep_full else 8),
            "process_sidecar": _compact_process_sidecar(frame.get("process_sidecar", {}), limit=8 if keep_full else 4),
            "selected_actions": _compact_actions(frame.get("selected_actions", []), limit=6),
            "action_candidates": _compact_actions(frame.get("action_candidates", []), limit=6),
            "thought_cloud": _compact_thought_cloud(frame.get("thought_cloud", []), limit=14),
            "short_term_slots": _compact_short_term_slots(frame.get("short_term_slots", {}), limit=8 if keep_full else 5),
            "inner_visual": _compact_inner_visual(frame.get("inner_visual", {})),
            "inner_audio": _compact_inner_audio(frame.get("inner_audio", {})),
            "memory": _compact_memory(frame.get("memory", {}), limit=4 if keep_full else 2),
            "feelings": _compact_feelings(frame.get("feelings", {}), limit=14),
            "focus": _focus_summary(frame.get("focus", {})),
            "performance": perf,
            "logs": _compact_logs(frame.get("logs", []), limit=5 if keep_full else 2),
        }
        rows.append(row)
    return rows


def _audit_jsonl_frame(frame: dict[str, Any]) -> dict[str, Any]:
    compact = _strip_heavy_frames([frame])[0]
    compact["thought_cloud"] = list(compact.get("thought_cloud", []) or [])[:12]
    compact["process_anchors"] = _compact_process_anchors(compact.get("process_anchors", []), limit=8)
    compact["process_sidecar"] = _compact_process_sidecar(compact.get("process_sidecar", {}), limit=6)
    compact["action_candidates"] = list(compact.get("action_candidates", []) or [])[:6]
    compact["selected_actions"] = list(compact.get("selected_actions", []) or [])[:6]
    compact["short_term_slots"] = _compact_short_term_slots(compact.get("short_term_slots", {}), limit=6)
    compact["inner_visual"] = _compact_inner_visual(compact.get("inner_visual", {}), limit=6)
    compact["inner_audio"] = _compact_inner_audio_for_audit(compact.get("inner_audio", {}))
    compact["memory"] = _compact_memory(compact.get("memory", {}), limit=3)
    compact["feelings"] = _compact_feelings(compact.get("feelings", {}), limit=12)
    compact["focus"] = _bounded_json(compact.get("focus", {}), 2200)
    compact["logs"] = _compact_logs(compact.get("logs", []), limit=3)
    return compact


def _sanitize_process_state_items(value: Any) -> list[dict[str, Any]]:
    rows = []
    forbidden_prefixes = ("action::", "answer::", "expected::", "solution::", "reply_text::")
    forbidden_source_prefixes = ("answer", "expected", "solution", "reply_text")
    for source in list(value or [])[:64]:
        if not isinstance(source, dict):
            continue
        label = str(source.get("sa_label", "") or "")
        if not label or any(label.startswith(prefix) for prefix in forbidden_prefixes):
            continue
        meta = dict(source.get("anchor_meta", {}) or {})
        source_type = str(source.get("source_type", "") or "").strip()[:80]
        if not source_type or any(source_type.startswith(prefix) for prefix in forbidden_source_prefixes):
            source_type = "dialogue_lab_process_state_sidecar"
        clean = {
            "sa_label": label,
            "display_text": str(source.get("display_text", label) or label)[:120],
            "family": str(source.get("family", label.split("::", 1)[0] if "::" in label else "process") or "process")[:80],
            "source_type": source_type,
            "real_energy": float(source.get("real_energy", 1.0) or 0.0),
            "virtual_energy": float(source.get("virtual_energy", 0.0) or 0.0),
            "cognitive_pressure": float(source.get("cognitive_pressure", source.get("real_energy", 1.0)) or 0.0),
            "anchor_meta": {
                **meta,
                "schema_id": "dialogue_lab_process_state_sidecar/v1",
                "source": "free_dialogue_lab_platform_replay",
                "sidecar_transport_source_type": "dialogue_lab_process_state_sidecar",
                "answer_payload_visible": False,
                "expected_action_visible": False,
                "reply_text": "",
                "hard_reply_route": False,
                "regex_answer_route": False,
                "keyword_hard_gate": False,
                "full_sentence_macro": False,
                "policy": "process_state_sidecar_only_no_answer_no_expected_action",
            },
        }
        for numeric_key in ("query_weight", "attention_gain", "attention_weight", "focus_score", "attention_score"):
            if numeric_key in source:
                try:
                    clean[numeric_key] = float(source.get(numeric_key, 0.0) or 0.0)
                except (TypeError, ValueError):
                    pass
        rows.append(clean)
    return rows


def _process_state_sidecar_intervention(value: Any, *, turn_id: str) -> dict[str, Any] | None:
    items = _sanitize_process_state_items(value)
    if not items:
        return None
    return {
        "schema_id": "education_intervention/v1",
        "source": "free_dialogue_lab_process_state_sidecar",
        "teacher_kind": "teacher_off_process_state_sidecar",
        "turn_id": str(turn_id),
        "goal": "carry legal process-state SA through the open dialogue platform without answers or expected actions",
        "state_items": items,
        "action_biases": [],
        "feedback": {},
        "answer_payload": None,
        "expected_action": None,
        "notes": [
            "process_state_only",
            "no_answer_payload",
            "no_expected_action",
            "no_student_side_llm",
        ],
    }


def _process_anchors(trace: dict[str, Any]) -> list[dict[str, Any]]:
    rows = list(((trace.get("input", {}) or {}).get("process_anchors", []) or []))
    return _compact_process_anchors(rows, limit=16)


def _compact_process_sidecar(value: Any, *, limit: int) -> dict[str, Any]:
    if not isinstance(value, dict) or not value.get("enabled"):
        return {}
    return {
        "enabled": True,
        "item_count": int(value.get("item_count", 0) or 0),
        "source": str(value.get("source", "") or ""),
        "teacher_kind": str(value.get("teacher_kind", "") or ""),
        "answer_payload": value.get("answer_payload"),
        "expected_action": value.get("expected_action"),
        "items": _compact_process_anchors(value.get("items", []), limit=max(0, int(limit))),
    }


def _compact_process_anchors(value: Any, *, limit: int) -> list[dict[str, Any]]:
    rows = []
    for row in list(value or [])[: max(0, int(limit))]:
        if not isinstance(row, dict):
            continue
        meta = dict(row.get("anchor_meta", {}) or {})
        out = {
            "sa_label": str(row.get("sa_label", "") or ""),
            "display_text": str(row.get("display_text", "") or ""),
            "family": str(row.get("family", "") or ""),
            "source_type": str(row.get("source_type", "") or ""),
            "real_energy": row.get("real_energy", 0.0),
            "virtual_energy": row.get("virtual_energy", 0.0),
            "query_weight": row.get("query_weight", 0.0),
            "attention_gain": row.get("attention_gain", row.get("attention_weight", 0.0)),
            "cue_id": str(meta.get("cue_id", "") or ""),
            "answer_payload_visible": bool(meta.get("answer_payload_visible", False)),
            "category_label": bool(meta.get("category_label", False)),
            "hard_reply_route": bool(meta.get("hard_reply_route", False)),
        }
        rows.append(out)
    return rows


def _compact_actions(value: Any, *, limit: int) -> list[dict[str, Any]]:
    rows = []
    for row in list(value or [])[: max(0, int(limit))]:
        if not isinstance(row, dict):
            continue
        out = {
            "action_id": str(row.get("action_id", "") or ""),
            "drive": row.get("drive", row.get("score", row.get("effective_drive"))),
        }
        params = dict(row.get("params", {}) or {})
        if params:
            out["params"] = _bounded_json(params, 260)
        if row.get("threshold") is not None:
            out["threshold"] = row.get("threshold")
        if row.get("selected") is not None:
            out["selected"] = bool(row.get("selected"))
        result = dict(row.get("result", {}) or row.get("feedback", {}) or {})
        if result:
            out["result"] = _bounded_json(result, 220)
        rows.append(out)
    return rows


def _compact_thought_cloud(value: Any, *, limit: int) -> list[dict[str, Any]]:
    rows = []
    for row in list(value or [])[: max(0, int(limit))]:
        if not isinstance(row, dict):
            continue
        rows.append(
            {
                "label": str(row.get("label", "") or "")[:100],
                "text": str(row.get("text", "") or "")[:100],
                "energy": row.get("energy"),
                "virtual": row.get("virtual"),
                "source": str(row.get("source", "") or "")[:40],
            }
        )
    return rows


def _compact_short_term_slots(value: Any, *, limit: int = 8) -> dict[str, Any]:
    slot = value if isinstance(value, dict) else {}
    preview = list(slot.get("items_preview", []) or [])
    if not preview:
        preview = list(((slot.get("echo", {}) or {}).get("items_preview", [])) or [])
    rows = []
    for item in preview[: max(0, int(limit))]:
        if not isinstance(item, dict):
            continue
        rows.append(
            {
                "sa_label": str(item.get("sa_label", item.get("label", "")) or "")[:120],
                "display_text": str(item.get("display_text", item.get("target_label", "")) or "")[:120],
                "real_energy": item.get("real_energy"),
                "virtual_energy": item.get("virtual_energy"),
                "age_ticks": item.get("age_ticks"),
                "source_type": str(item.get("source_type", item.get("echo_kind", "")) or "")[:60],
            }
        )
    out: dict[str, Any] = {"items_preview": rows}
    echo = dict(slot.get("echo", {}) or {})
    if echo:
        out["echo"] = {
            "applied": bool(echo.get("applied")),
            "echo_count": echo.get("echo_count"),
        }
    memory = dict(slot.get("memory_trace", {}) or {})
    if memory:
        out["memory_trace"] = {
            "slot_count": memory.get("slot_count"),
            "retained_count": memory.get("retained_count"),
        }
    trace = dict(slot.get("slot_trace", {}) or {})
    if trace:
        out["slot_trace"] = {
            "capacity": trace.get("capacity"),
            "item_count": trace.get("item_count", len(rows)),
        }
    return out


def _compact_inner_visual(value: Any, *, limit: int = 10) -> dict[str, Any]:
    visual = value if isinstance(value, dict) else {}
    objects = []
    for obj in list(visual.get("objects", []) or [])[: max(0, int(limit))]:
        if not isinstance(obj, dict):
            continue
        objects.append(
            {
                "label": str(obj.get("label", obj.get("object_id", obj.get("description", ""))) or "")[:120],
                "x_pct": obj.get("x_pct", obj.get("center_x_pct")),
                "y_pct": obj.get("y_pct", obj.get("center_y_pct")),
                "confidence": obj.get("confidence"),
            }
        )
    return {
        "objects": objects,
        "focus_overlay": _bounded_json(visual.get("focus_overlay", {}), 360),
        "predicted_labels": [str(label)[:120] for label in list(visual.get("predicted_labels", []) or [])[:10]],
        "basis": str(visual.get("basis", "") or "")[:220],
    }


def _compact_inner_audio(value: Any) -> dict[str, Any]:
    audio = value if isinstance(value, dict) else {}
    playback = dict(audio.get("playback", {}) or {})
    source = dict(playback.get("source", {}) or {})
    # Public replay frames must keep the playable URL, but never carry bulky
    # inline base64 or raw waveform payloads. The saved WAV in /assets is a
    # bounded audit asset derived from state-pool numeric channels.
    if "data_url" in source and source.get("playback_url"):
        source.pop("data_url", None)
    elif isinstance(source.get("data_url"), str) and len(str(source.get("data_url"))) > 256:
        source["data_url"] = ""
        source["data_url_omitted"] = True
    compact_events = []
    for event in list(audio.get("events", []) or [])[:4]:
        if not isinstance(event, dict):
            continue
        feature_summary = dict(event.get("feature_summary", {}) or {})
        compact_events.append(
            {
                "source": str(event.get("source", "") or ""),
                "event_id": str(event.get("event_id", "") or ""),
                "opacity": event.get("opacity"),
                "feature_summary": {
                    "dominant_hz": feature_summary.get("dominant_hz"),
                    "spectral_centroid_hz": feature_summary.get("spectral_centroid_hz"),
                    "rms": feature_summary.get("rms"),
                    "onset_strength": feature_summary.get("onset_strength"),
                    "sample_rate": feature_summary.get("sample_rate"),
                    "speech_like_reconstruction": dict(feature_summary.get("speech_like_reconstruction", {}) or {}),
                },
                "current_bands": list(event.get("current_bands", []) or [])[:12],
                "primary_peaks": list(event.get("primary_peaks", []) or [])[:8],
                "payload_channels": sorted(
                    dict((event.get("reconstruction_payload", {}) or {}).get("channels", {}) or {}).keys()
                )[:16],
                "waveform_payload_points": len(
                    list((event.get("waveform_payload", {}) or {}).get("payload_values", []) or [])
                ),
            }
        )
    return {
        "events": compact_events,
        "spectrum_bands": list(audio.get("spectrum_bands", []) or [])[:18],
        "focus_band_overlay": dict(audio.get("focus_band_overlay", {}) or {}),
        "predicted_labels": list(audio.get("predicted_labels", []) or [])[:10],
        "basis": str(audio.get("basis", "") or "")[:220],
        "playback": {
            "enabled": bool(playback.get("enabled")) and bool(source.get("playback_url") or source.get("data_url")),
            "duration_ms": playback.get("duration_ms"),
            "source": source,
            "diagnostics": dict(playback.get("diagnostics", {}) or {}),
            "mix": dict(playback.get("mix", {}) or {}),
        },
    }


def _compact_inner_audio_for_audit(value: Any) -> dict[str, Any]:
    audio = _compact_inner_audio(value)
    playback = dict(audio.get("playback", {}) or {})
    source = dict(playback.get("source", {}) or {})
    source.pop("data_url", None)
    playback["source"] = source
    audio["playback"] = playback
    audio["events"] = list(audio.get("events", []) or [])[:3]
    audio["spectrum_bands"] = list(audio.get("spectrum_bands", []) or [])[:8]
    audio["predicted_labels"] = list(audio.get("predicted_labels", []) or [])[:8]
    return _bounded_json(audio, 1800)


def _compact_memory(value: Any, *, limit: int = 4) -> dict[str, Any]:
    memory = value if isinstance(value, dict) else {}
    return {
        "fast_bn": _compact_memory_rows(memory.get("fast_bn", []), limit=limit),
        "fast_cn": _compact_cn_rows(memory.get("fast_cn", []), limit=limit),
        "slow_bn": _compact_memory_rows(memory.get("slow_bn", []), limit=max(1, limit - 1)),
        "slow_cn": _compact_cn_rows(memory.get("slow_cn", []), limit=max(1, limit - 1)),
    }


def _compact_memory_rows(value: Any, *, limit: int) -> list[dict[str, Any]]:
    rows = []
    for row in list(value or [])[: max(0, int(limit))]:
        if not isinstance(row, dict):
            continue
        rows.append(
            {
                "memory_id": str(row.get("memory_id", "") or "")[:80],
                "memory_kind": str(row.get("memory_kind", "") or "")[:40],
                "source_text": str(row.get("source_text", "") or "")[:220],
                "score": row.get("score", row.get("bn_score")),
                "labels": [str(label)[:120] for label in list(row.get("labels", []) or [])[:6]],
            }
        )
    return rows


def _compact_cn_rows(value: Any, *, limit: int) -> list[dict[str, Any]]:
    rows = []
    for row in list(value or [])[: max(0, int(limit))]:
        if not isinstance(row, dict):
            continue
        rows.append(
            {
                "source_memory_id": str(row.get("source_memory_id", "") or "")[:80],
                "successor_memory_id": str(row.get("successor_memory_id", "") or "")[:80],
                "score": row.get("score"),
                "predicted_labels": [str(label)[:120] for label in list(row.get("predicted_labels", []) or [])[:8]],
            }
        )
    return rows


def _compact_feelings(value: Any, *, limit: int = 16) -> dict[str, Any]:
    feelings = value if isinstance(value, dict) else {}

    def weight(item: tuple[Any, Any]) -> float:
        try:
            return -abs(float(item[1] or 0.0))
        except (TypeError, ValueError):
            return 0.0

    rows = sorted(feelings.items(), key=weight)
    return {str(key)[:80]: val for key, val in rows[: max(0, int(limit))]}


def _compact_logs(value: Any, *, limit: int = 4) -> list[dict[str, Any]]:
    rows = []
    for log in list(value or [])[: max(0, int(limit))]:
        if not isinstance(log, dict):
            continue
        rows.append(
            {
                "at": str(log.get("at", "") or "")[:64],
                "level": str(log.get("level", "") or "")[:16],
                "message": str(log.get("message", "") or "")[:160],
                "details": _bounded_json(log.get("details", {}), 360),
            }
        )
    return rows


def _bounded_json(value: Any, max_chars: int) -> Any:
    try:
        raw = json.dumps(value, ensure_ascii=False, sort_keys=True)
    except (TypeError, ValueError):
        return {}
    if len(raw) <= max_chars:
        return value
    return {"truncated": True, "preview": raw[:max_chars]}


def _focus_summary(value: Any) -> dict[str, Any]:
    focus = value if isinstance(value, dict) else {}
    ranked = []
    for item in list(focus.get("ranked_items", []) or [])[:10]:
        if not isinstance(item, dict):
            continue
        ranked.append(
            {
                "sa_label": str(item.get("sa_label", "") or "")[:140],
                "display_text": str(item.get("display_text", "") or "")[:90],
                "score": item.get("score"),
                "real_energy": item.get("real_energy"),
                "virtual_energy": item.get("virtual_energy"),
            }
        )
    return {
        "selected_labels": [str(label)[:140] for label in list(focus.get("selected_labels", []) or [])[:16]],
        "reason": _bounded_json(focus.get("reason", {}), 1200),
        "ranked_items": ranked,
    }


def _session_summary_from_payload(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "session_id": str(payload.get("session_id", "") or ""),
        "title": str(payload.get("title", "") or "自由对话测试"),
        "created_at": float(payload.get("created_at", 0.0) or 0.0),
        "updated_at": float(payload.get("updated_at", 0.0) or 0.0),
        "message_count": len(payload.get("messages", []) or []),
        "turn_count": len(payload.get("turns", []) or []),
        "frame_count": len(payload.get("frames", []) or []),
    }


def _json_head_value(head: str, key: str) -> str:
    match = re.search(rf'"{re.escape(key)}"\s*:\s*"([^"]*)"', head)
    return match.group(1) if match else ""


def _json_head_float(head: str, key: str, default: float) -> float:
    match = re.search(rf'"{re.escape(key)}"\s*:\s*([0-9]+(?:\.[0-9]+)?)', head)
    if not match:
        return default
    try:
        return float(match.group(1))
    except ValueError:
        return default


def _commit_from_trace(trace: dict[str, Any]) -> str:
    for event in list(((trace.get("text_output", {}) or {}).get("recent_events", [])) or []):
        if isinstance(event, dict) and str(event.get("event_type", "") or "") == "commit":
            return str(event.get("token", "") or "")
    return ""


def _selected_actions(trace: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "action_id": str(row.get("action_id", "") or ""),
            "drive": row.get("drive"),
            "params": dict(row.get("params", {}) or {}),
            "result": dict(row.get("result", {}) or row.get("feedback", {}) or {}),
        }
        for row in list(((trace.get("action", {}) or {}).get("selected_actions", [])) or [])[:10]
        if isinstance(row, dict)
    ]


def _action_candidates(trace: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for row in list(((trace.get("action", {}) or {}).get("candidates", [])) or [])[:16]:
        if not isinstance(row, dict):
            continue
        rows.append(
            {
                "action_id": str(row.get("action_id", "") or ""),
                "drive": row.get("drive", row.get("score", row.get("effective_drive"))),
                "selected": bool(row.get("selected", False)),
                "params": dict(row.get("params", {}) or {}),
                "threshold": row.get("threshold"),
            }
        )
    rows.sort(key=lambda item: -float(item.get("drive", 0.0) or 0.0))
    return rows[:12]


def _light_thought_cloud(trace: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    state_items = list((((trace or {}).get("state_pool", {}) or {}).get("snapshot", {}) or {}).get("items", []) or [])
    ranked = list((((trace or {}).get("explainability", {}) or {}).get("focus", {}) or {}).get("ranked_items", []) or [])
    for source, items in (("state", state_items), ("focus", ranked)):
        for item in items[:16]:
            if not isinstance(item, dict):
                continue
            label = str(item.get("sa_label", "") or "")
            if not label:
                continue
            rows.append(
                {
                    "label": label,
                    "text": str(item.get("display_text", "") or label.split("::")[-1]),
                    "energy": float(item.get("real_energy", item.get("score", 0.0)) or 0.0),
                    "virtual": float(item.get("virtual_energy", 0.0) or 0.0),
                    "source": source,
                }
            )
    dedup: dict[str, dict[str, Any]] = {}
    for row in rows:
        old = dedup.get(row["label"])
        if old is None or (float(row["energy"]) + float(row["virtual"])) > (float(old["energy"]) + float(old.get("virtual", 0.0))):
            dedup[row["label"]] = row
    return sorted(dedup.values(), key=lambda row: -(float(row["energy"]) + float(row.get("virtual", 0.0))))[:22]


def _thought_cloud(reconstruction: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    top_state = list(((reconstruction.get("state_pool", {}) or {}).get("top_items", [])) or [])
    ranked = list(((reconstruction.get("focus", {}) or {}).get("ranked_items", [])) or [])
    for source, items in (("state", top_state), ("focus", ranked)):
        for item in items[:14]:
            if not isinstance(item, dict):
                continue
            label = str(item.get("sa_label", "") or "")
            if not label:
                continue
            rows.append(
                {
                    "label": label,
                    "text": str(item.get("display_text", "") or label.split("::")[-1]),
                    "energy": float(item.get("real_energy", item.get("score", 0.0)) or 0.0),
                    "virtual": float(item.get("virtual_energy", 0.0) or 0.0),
                    "source": source,
                }
            )
    dedup: dict[str, dict[str, Any]] = {}
    for row in rows:
        old = dedup.get(row["label"])
        if old is None or float(row["energy"]) > float(old["energy"]):
            dedup[row["label"]] = row
    return sorted(dedup.values(), key=lambda row: -float(row["energy"]))[:22]


def _short_term_slots(trace: dict[str, Any], reconstruction: dict[str, Any]) -> dict[str, Any]:
    slot = dict((trace.get("short_term_slot", {}) or {}))
    memory = dict((trace.get("short_term_memory", {}) or {}))
    echo = dict(((reconstruction.get("inner_world", {}) or {}).get("short_term_echo", {}) or {}))
    return {
        "slot_trace": slot,
        "memory_trace": memory,
        "echo": echo,
        "items_preview": list(slot.get("items", []) or slot.get("slot_items", []) or echo.get("items_preview", []) or [])[:18],
    }


def _inner_visual_summary(render_model: dict[str, Any], reconstruction: dict[str, Any]) -> dict[str, Any]:
    panel = dict(render_model.get("vision_panel", {}) or {})
    rec = dict(((reconstruction.get("inner_world", {}) or {}).get("inner_vision_reconstruction", {}) or {}))
    return {
        "objects": list(panel.get("objects", []) or rec.get("objects", []) or [])[:12],
        "layers": list(panel.get("layers", []) or []),
        "focus_overlay": dict(panel.get("focus_overlay", {}) or rec.get("focus_overlay", {}) or {}),
        "predicted_labels": list(panel.get("predicted_labels", []) or rec.get("predicted_labels", []) or [])[:18],
        "basis": str(rec.get("reconstruction_basis", "") or panel.get("reconstruction_source", "") or ""),
    }


def _inner_audio_summary(render_model: dict[str, Any], reconstruction: dict[str, Any]) -> dict[str, Any]:
    panel = dict(render_model.get("audio_panel", {}) or {})
    rec = dict(((reconstruction.get("inner_world", {}) or {}).get("inner_audio_reconstruction", {}) or {}))
    return {
        "events": list(rec.get("events", []) or [])[:12],
        "spectrum_bands": list(panel.get("spectrum_bands", []) or [])[:24],
        "focus_band_overlay": dict(panel.get("focus_band_overlay", {}) or rec.get("focus_band_overlay", {}) or {}),
        "predicted_labels": list(panel.get("predicted_labels", []) or rec.get("predicted_labels", []) or [])[:18],
        "basis": str(rec.get("reconstruction_basis", "") or panel.get("reconstruction_source", "") or ""),
    }


def _memory_rows(rows: Any) -> list[dict[str, Any]]:
    out = []
    for row in list(rows or [])[:8]:
        if not isinstance(row, dict):
            continue
        out.append(
            {
                "memory_id": str(row.get("memory_id", "") or ""),
                "memory_kind": str(row.get("memory_kind", "") or ""),
                "source_text": str(row.get("source_text", "") or ""),
                "score": float(row.get("bn_score", row.get("score", 0.0)) or 0.0),
                "labels": [str(item.get("sa_label", "") or "") for item in list(row.get("core_items", row.get("items", [])) or [])[:8] if isinstance(item, dict)],
            }
        )
    return out


def _cn_rows(rows: Any) -> list[dict[str, Any]]:
    out = []
    for row in list(rows or [])[:8]:
        if not isinstance(row, dict):
            continue
        out.append(
            {
                "source_memory_id": str(row.get("source_memory_id", "") or ""),
                "successor_memory_id": str(row.get("successor_memory_id", "") or ""),
                "score": float(row.get("score", 0.0) or 0.0),
                "predicted_labels": list(row.get("predicted_labels", []) or [])[:12],
            }
        )
    return out


def _frame_logs(trace: dict[str, Any], reconstruction: dict[str, Any], lab_performance: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    selected = [str(row.get("action_id", "") or "") for row in list(((trace.get("action", {}) or {}).get("selected_actions", [])) or []) if isinstance(row, dict)]
    logs = [
        _log(
            "debug",
            f"tick {trace.get('tick_index')} action: {', '.join(selected[:6]) or 'none'}",
            tick=trace.get("tick_index"),
        )
    ]
    commit = _commit_from_trace(trace)
    if commit:
        logs.append(_log("info", "检测到 text_commit", tick=trace.get("tick_index"), text_preview=commit[:80]))
    perf = dict(trace.get("performance", {}) or {})
    if perf:
        logs.append(
            _log(
                "debug",
                "tick 性能",
                total_ms=perf.get("total_ms"),
                target_ms=perf.get("target_tick_ms"),
                runtime_ms=(lab_performance or {}).get("runtime_ms"),
                reconstruct_ms=(lab_performance or {}).get("reconstruct_ms"),
                render_ms=(lab_performance or {}).get("render_ms"),
                lab_total_ms=(lab_performance or {}).get("lab_total_ms"),
            )
        )
    return logs


def _session_rollup_logs(frame: dict[str, Any], *, offset: int) -> list[dict[str, Any]]:
    logs: list[dict[str, Any]] = []
    perf = dict(frame.get("performance", {}) or {})
    runtime_ms = float(perf.get("runtime_ms", 0.0) or 0.0)
    tick = frame.get("tick_index")
    selected = [str(row.get("action_id", "") or "") for row in list(frame.get("selected_actions", []) or []) if isinstance(row, dict)]
    if frame.get("commit_text"):
        logs.append(_log("info", "检测到 text_commit", tick=tick, text_preview=str(frame.get("commit_text", ""))[:80]))
    if runtime_ms > TARGET_TICK_MS:
        logs.append(
            _log(
                "warn",
                "tick 超过目标耗时",
                tick=tick,
                runtime_ms=round(runtime_ms, 4),
                target_ms=TARGET_TICK_MS,
                selected_actions=", ".join(selected[:6]),
            )
        )
    elif int(offset) == 1 or int(offset) % 25 == 0:
        logs.append(
            _log(
                "debug",
                "tick 进度",
                tick=tick,
                offset=int(offset),
                runtime_ms=round(runtime_ms, 4),
                selected_actions=", ".join(selected[:4]),
            )
        )
    return logs


def _log(level: str, message: str, **details: Any) -> dict[str, Any]:
    return {"at": _iso_now(), "level": level, "message": message, "details": details}


def _decode_data_url(value: Any) -> bytes | None:
    clean = str(value or "")
    if not clean or "," not in clean:
        return None
    _, _, payload = clean.partition(",")
    try:
        return base64.b64decode(payload, validate=False)
    except Exception:
        return None


def _clean_session_id(session_id: str) -> str:
    clean = str(session_id or "").strip()
    if not SESSION_ID_RE.fullmatch(clean):
        raise ValueError("invalid_session_id")
    return clean


def _safe_user_text(value: Any, *, limit: int = 200) -> str:
    clean = str(value or "").replace("\r", " ").replace("\n", " ")
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean[: max(0, int(limit))]


def _new_session_id() -> str:
    return "dlg-" + uuid.uuid4().hex[:16]


def _clamp_int(value: Any, lo: int, hi: int) -> int:
    try:
        n = int(value)
    except (TypeError, ValueError):
        n = lo
    return max(lo, min(hi, n))


def _env_truthy(name: str) -> bool:
    return str(os.environ.get(name, "") or "").strip().lower() in {"1", "true", "yes", "on"}


def _iso_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime())


def _render_report_html(payload: dict[str, Any]) -> str:
    summary = dict(payload.get("summary", {}) or {})
    conditions = dict(summary.get("conditions", {}) or {})
    optional_conditions = dict(summary.get("optional_conditions", {}) or {})
    rows = "\n".join(
        f"<li class=\"{'ok' if value else 'bad'}\"><span>{_h(key)}</span><b>{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in conditions.items()
    )
    optional_rows = "\n".join(
        f"<li class=\"optional\"><span>{_h(key)}</span><b>{'ON' if value else 'OFF'}</b></li>"
        for key, value in optional_conditions.items()
    )
    boundary = "\n".join(f"<tr><td>{_h(k)}</td><td>{_h(v)}</td></tr>" for k, v in dict(payload.get("boundary", {}) or {}).items())
    memory = dict(payload.get("memory_persistence", {}) or {})
    attach = dict(memory.get("persistence_attach", {}) or {})
    blockers = "<br>".join(_h(item) for item in list(attach.get("blockers", []) or [])[:8]) or "无"
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>APV2.1 自由对话底座测试平台报告</title>
<style>
body{{margin:0;background:#f5f7f8;color:#182025;font-family:"Microsoft YaHei",Arial,sans-serif}}
main{{max-width:1120px;margin:0 auto;padding:28px}}
h1{{font-size:26px;margin:0 0 8px}}
.sub{{color:#5d6970;margin-bottom:22px}}
.grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:18px 0}}
.metric{{background:white;border:1px solid #dce3e6;border-radius:8px;padding:14px}}
.metric b{{display:block;font-size:24px;margin-top:6px}}
ul{{list-style:none;padding:0;display:grid;grid-template-columns:repeat(2,1fr);gap:8px}}
li{{display:flex;justify-content:space-between;gap:12px;background:white;border:1px solid #dce3e6;border-radius:8px;padding:10px}}
.ok b{{color:#087f5b}}.bad b{{color:#c92a2a}}.optional b{{color:#5d6970}}
table{{width:100%;border-collapse:collapse;background:white;border-radius:8px;overflow:hidden;border:1px solid #dce3e6}}
td{{padding:8px 10px;border-bottom:1px solid #edf1f2;font-size:13px}}
code{{background:#e8eef0;padding:2px 5px;border-radius:4px}}
</style>
</head>
<body><main>
<h1>APV2.1 自由对话底座测试平台报告</h1>
<div class="sub">半真实 runtime 试放工具；只展示真实 AP tick、draft、commit 与 observatory 重建，不替学生侧作答。</div>
<section class="grid">
<div class="metric">通过状态<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
<div class="metric">Turn<b>{summary.get('turn_count', 0)}</b></div>
<div class="metric">Frame<b>{summary.get('frame_count', 0)}</b></div>
<div class="metric">Committed<b>{summary.get('committed_turns', 0)}</b></div>
</section>
<h2>记忆持久化</h2>
<table>
<tr><td>当前后端</td><td>{_h(memory.get('backend', ''))}</td></tr>
<tr><td>长程 ready</td><td>{_h(summary.get('long_run_ready', False))}</td></tr>
<tr><td>策略</td><td>{_h((memory.get('dialogue_lab_policy', {}) or {}).get('preferred_backend', ''))}</td></tr>
<tr><td>阻断项</td><td>{blockers}</td></tr>
</table>
<h2>验收清单</h2><ul>{rows}</ul>
<h2>进阶可选项</h2><ul>{optional_rows or '<li class="optional"><span>无</span><b>OFF</b></li>'}</ul>
<h2>边界</h2><table>{boundary}</table>
<h2>路径</h2><p><code>{_h((payload.get('paths', {}) or {}).get('data_dir', ''))}</code></p>
</main></body></html>"""


def _h(value: Any) -> str:
    text = str(value)
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run APV2.1 Free Dialogue Lab.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8788)
    parser.add_argument("--data-dir", default=str(DATA_DIR))
    parser.add_argument("--reset", action="store_true", help="remove the dialogue lab data directory before launch")
    args = parser.parse_args(argv)
    data_dir = Path(args.data_dir)
    if args.reset and data_dir.exists():
        shutil.rmtree(data_dir)
    server = create_server(host=args.host, port=args.port, data_dir=data_dir)
    print(f"APV2.1 Free Dialogue Lab running at http://{args.host}:{args.port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
