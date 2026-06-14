from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sqlite3
import sys
import time
import zlib
import struct
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
DEFAULT_TARGET = ROOT / "outputs" / "apv21_free_dialogue_lab" / "memory" / "apv21_dialogue_memory.sqlite3"
DEFAULT_SOURCE_CANDIDATES = [
    ROOT / "outputs" / "apv21_free_dialogue_fresh300_training_smoke8" / "memory" / "apv21_dialogue_memory.sqlite3",
    ROOT / "outputs" / "apv21_free_dialogue_fresh300_training_smoke7" / "memory" / "apv21_dialogue_memory.sqlite3",
    ROOT / "outputs" / "apv21_free_dialogue_fresh300_training" / "memory" / "apv21_dialogue_memory.sqlite3",
]

TARGET_RUN_ID = "apv21_free_dialogue_lab_local"
TARGET_RUN_LABEL = "free_dialogue_lab"

TABLES = [
    "ap_ticks",
    "memory_snapshots",
    "memory_snapshot_items",
    "memory_state_field_items",
    "memory_core_items",
    "memory_posting_tokens",
    "memory_peak_fts",
    "memory_vectors",
    "memory_numeric_features",
    "memory_relation_features",
    "memory_transitions",
    "memory_asset_refs",
    "memory_retention",
]

COPY_EXPANDED_DEBUG_ROWS = False


def _json(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _loads(payload: Any, fallback: Any) -> Any:
    if isinstance(payload, (dict, list)):
        return payload
    if isinstance(payload, (bytes, bytearray)):
        payload = payload.decode("utf-8", errors="replace")
    if isinstance(payload, str):
        try:
            return json.loads(payload)
        except json.JSONDecodeError:
            return fallback
    return fallback


def _loads_blob(blob: Any, codec: Any, fallback: Any) -> Any:
    if blob in (None, b"", ""):
        return fallback
    data = bytes(blob) if isinstance(blob, (bytes, bytearray, memoryview)) else bytes(str(blob), "utf-8")
    clean_codec = str(codec or "").strip().lower()
    try:
        if clean_codec == "zlib":
            data = zlib.decompress(data)
        elif clean_codec in {"", "none", "plain"}:
            pass
        else:
            return fallback
    except zlib.error:
        return fallback
    return _loads(data, fallback)


def _encode_blob(payload: Any) -> tuple[bytes, str, int, int]:
    raw = _json(payload).encode("utf-8")
    compressed = zlib.compress(raw, 6)
    if len(compressed) < len(raw):
        return compressed, "zlib", len(raw), len(compressed)
    return raw, "plain", len(raw), len(raw)


def _feature_preview_blob_payload(payload: Any) -> dict[str, Any]:
    source = payload if isinstance(payload, dict) else {}
    if source.get("schema_id") == "apv21_sqlite_feature_preview_blob/v1":
        return source
    features = dict(source.get("features", {}) or {}) if isinstance(source.get("features", {}), dict) else {}
    if not features and isinstance(source.get("feature_preview", {}), dict):
        return source
    preview = {
        "schema_id": "apv21_sqlite_feature_preview/v2",
        "counts": {
            "labels": len(list(features.get("labels", []) or [])),
            "displays": len(list(features.get("displays", []) or [])),
            "bigrams": len(list(features.get("bigrams", []) or [])),
            "sequence_bigrams": len(list(features.get("sequence_bigrams", []) or [])),
            "focus_labels": len(list(features.get("focus_labels", []) or [])),
            "relation_tokens": len(list(features.get("relation_tokens", []) or [])),
        },
        "top_labels": list(features.get("labels", []) or [])[:4],
        "top_focus": list(features.get("focus_labels", []) or [])[:4],
        "energy_mass": float(source.get("energy_mass", 0.0) or 0.0),
        "full_stored": False,
        "source": "snapshot_blob",
        "policy": "preview_only;rebuild_from_full_snapshot_blob",
    }
    return {
        "schema_id": "apv21_sqlite_feature_preview_blob/v1",
        "feature_preview": preview,
        "storage_policy": {
            "full_feature_payload_stored": False,
            "full_feature_payload_rebuildable_from": "snapshot_blob",
            "reason": "features/postings/vectors/relations_are_derived_working_indexes",
        },
    }


def _encode_vector_blob(values: Any) -> tuple[bytes, str, int, int, int]:
    if not isinstance(values, list):
        return b"", "", 0, 0, 0
    fixed = [float(value or 0.0) for value in values]
    try:
        blob = struct.pack("<" + "e" * len(fixed), *fixed)
        return blob, "float16-le", len(fixed) * 4, len(blob), len(fixed)
    except (struct.error, OverflowError):
        blob = struct.pack("<" + "f" * len(fixed), *fixed)
        return blob, "float32-le", len(fixed) * 4, len(blob), len(fixed)


def _sha256(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _safe_tag(text: str) -> str:
    clean = re.sub(r"[^0-9A-Za-z_]+", "_", str(text or "").strip())
    clean = re.sub(r"_+", "_", clean).strip("_")
    return clean[:80] or "free_dialogue_seed"


def _table_exists(conn: sqlite3.Connection, table: str) -> bool:
    row = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone()
    return bool(row)


def _column_exists(conn: sqlite3.Connection, table: str, column: str) -> bool:
    if not _table_exists(conn, table):
        return False
    return str(column) in {str(row["name"]) for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}


def _counts(conn: sqlite3.Connection) -> dict[str, int]:
    counts: dict[str, int] = {}
    for table in ["ap_runs", *TABLES, "ap_memory_import_receipts"]:
        if not _table_exists(conn, table):
            counts[table] = 0
            continue
        counts[table] = int(conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0] or 0)
    return counts


def _ensure_target_schema(path: Path) -> None:
    from memory.persistence import SqliteMemoryPersistence, SqlitePersistenceConfig

    path.parent.mkdir(parents=True, exist_ok=True)
    store = SqliteMemoryPersistence(
        SqlitePersistenceConfig(
            path=path,
            run_id=TARGET_RUN_ID,
            run_label=TARGET_RUN_LABEL,
            vector_dim=64,
            store_expanded_item_rows=COPY_EXPANDED_DEBUG_ROWS,
            store_derived_index_rows=True,
        )
    )
    store.ensure_schema()
    store.close()


def _ensure_receipt_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS ap_memory_import_receipts (
            import_batch_id TEXT PRIMARY KEY,
            source_path TEXT NOT NULL,
            source_sha256 TEXT NOT NULL,
            source_tag TEXT NOT NULL,
            imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            source_counts_json TEXT NOT NULL DEFAULT '{}',
            target_counts_before_json TEXT NOT NULL DEFAULT '{}',
            target_counts_after_json TEXT NOT NULL DEFAULT '{}',
            imported_counts_json TEXT NOT NULL DEFAULT '{}',
            notes_json TEXT NOT NULL DEFAULT '{}'
        )
        """
    )


def _first_run_id(conn: sqlite3.Connection) -> str:
    if not _table_exists(conn, "ap_runs"):
        return TARGET_RUN_ID
    row = conn.execute("SELECT run_id FROM ap_runs ORDER BY started_at DESC, run_id DESC LIMIT 1").fetchone()
    return str(row[0]) if row and str(row[0] or "") else TARGET_RUN_ID


def _max_tick(conn: sqlite3.Connection) -> int:
    values = []
    for table in ("ap_ticks", "memory_snapshots"):
        if _table_exists(conn, table):
            row = conn.execute(f"SELECT max(tick_index) FROM {table} WHERE run_id=?", (TARGET_RUN_ID,)).fetchone()
            if row and row[0] is not None:
                values.append(int(row[0]))
    return max(values) if values else -1


def _shift_item_tick(payload: Any, tick_offset: int) -> Any:
    if not isinstance(payload, dict):
        return payload
    clean = dict(payload)
    if "tick_index" in clean:
        try:
            clean["tick_index"] = int(clean.get("tick_index", 0) or 0) + int(tick_offset)
        except (TypeError, ValueError):
            pass
    meta = clean.get("anchor_meta")
    if isinstance(meta, dict):
        meta_clean = dict(meta)
        for key in ("tick_index", "started_tick", "ended_tick", "source_tick", "last_tick_index"):
            if key in meta_clean:
                try:
                    meta_clean[key] = int(meta_clean.get(key, 0) or 0) + int(tick_offset)
                except (TypeError, ValueError):
                    pass
        clean["anchor_meta"] = meta_clean
    return clean


def _remap_snapshot_payload(payload: Any, *, new_memory_id: str, tick_offset: int) -> dict:
    snapshot = _loads(payload, {})
    if not isinstance(snapshot, dict):
        return {}
    snapshot = dict(snapshot)
    snapshot["memory_id"] = new_memory_id
    try:
        snapshot["tick_index"] = int(snapshot.get("tick_index", 0) or 0) + int(tick_offset)
    except (TypeError, ValueError):
        pass
    for key in (
        "items",
        "state_field_items",
        "anchor_items",
        "core_items",
        "prediction_payload_items",
        "action_feedback_items",
    ):
        if isinstance(snapshot.get(key), list):
            snapshot[key] = [_shift_item_tick(item, tick_offset) for item in snapshot[key]]
    return snapshot


def _remap_snapshot_json(payload: Any, *, new_memory_id: str, tick_offset: int) -> str:
    snapshot = _remap_snapshot_payload(payload, new_memory_id=new_memory_id, tick_offset=tick_offset)
    return _json(snapshot) if snapshot else "{}"


def _remap_payload_json(payload: Any, tick_offset: int) -> str:
    value = _loads(payload, {})
    return _json(_shift_item_tick(value, tick_offset))


def _insert_row(conn: sqlite3.Connection, table: str, columns: list[str], values: list[Any]) -> int:
    placeholders = ",".join("?" for _ in columns)
    column_sql = ",".join(columns)
    conn.execute(f"INSERT OR IGNORE INTO {table}({column_sql}) VALUES ({placeholders})", tuple(values))
    return int(conn.total_changes)


def seed_memory(
    *,
    source: Path,
    target: Path = DEFAULT_TARGET,
    dry_run: bool = False,
    force: bool = False,
    backup: bool = True,
) -> dict[str, Any]:
    source = Path(source).resolve()
    target = Path(target).resolve()
    if not source.exists():
        raise FileNotFoundError(f"source sqlite not found: {source}")
    source_sha = _sha256(source)
    source_tag = _safe_tag(f"{source.parent.parent.name}_{source_sha[:12]}")
    import_batch_id = f"free_dialogue_sqlite_seed::{source_tag}"

    _ensure_target_schema(target)
    src = sqlite3.connect(str(source))
    dst = sqlite3.connect(str(target))
    src.row_factory = sqlite3.Row
    dst.row_factory = sqlite3.Row
    try:
        _ensure_receipt_schema(dst)
        source_counts = _counts(src)
        before_counts = _counts(dst)
        source_run_id = _first_run_id(src)
        receipt = dst.execute(
            "SELECT import_batch_id FROM ap_memory_import_receipts WHERE import_batch_id=?",
            (import_batch_id,),
        ).fetchone()
        if receipt and not force:
            return {
                "schema_id": "apv21_free_dialogue_memory_seed/v1",
                "ok": True,
                "skipped": True,
                "reason": "already_imported",
                "import_batch_id": import_batch_id,
                "source": str(source),
                "target": str(target),
                "source_counts": source_counts,
                "target_counts": before_counts,
            }
        tick_offset = _max_tick(dst) + 1
        memory_id_map: dict[str, str] = {}
        for row in src.execute(
            "SELECT memory_id FROM memory_snapshots WHERE run_id=? ORDER BY tick_index ASC, memory_id ASC",
            (source_run_id,),
        ):
            old_id = str(row["memory_id"])
            memory_id_map[old_id] = f"{source_tag}::{old_id}"

        if dry_run:
            return {
                "schema_id": "apv21_free_dialogue_memory_seed/v1",
                "ok": True,
                "dry_run": True,
                "import_batch_id": import_batch_id,
                "source": str(source),
                "target": str(target),
                "source_sha256": source_sha,
                "source_run_id": source_run_id,
                "target_run_id": TARGET_RUN_ID,
                "tick_offset": tick_offset,
                "source_counts": source_counts,
                "target_counts_before": before_counts,
                "candidate_snapshot_count": len(memory_id_map),
            }

        backup_path = ""
        if backup and target.exists():
            stamp = time.strftime("%Y%m%d_%H%M%S")
            backup_path = str(target.with_suffix(f".pre_seed_{stamp}.sqlite3"))
            shutil.copy2(target, backup_path)

        imported = {table: 0 for table in TABLES}
        dst.execute(
            "INSERT OR IGNORE INTO ap_runs(run_id, run_label, config_json) VALUES (?, ?, ?)",
            (
                TARGET_RUN_ID,
                TARGET_RUN_LABEL,
                _json(
                    {
                        "schema": "apv21_free_dialogue_seed_target/v1",
                        "seed_import_batch_id": import_batch_id,
                        "source_path": str(source),
                    }
                ),
            ),
        )
        for row in src.execute("SELECT * FROM ap_ticks WHERE run_id=? ORDER BY tick_index ASC", (source_run_id,)):
            before = dst.total_changes
            dst.execute(
                "INSERT OR IGNORE INTO ap_ticks(run_id, tick_index, runtime_trace_json) VALUES (?, ?, ?)",
                (
                    TARGET_RUN_ID,
                    int(row["tick_index"]) + tick_offset,
                    str(row["runtime_trace_json"] if "runtime_trace_json" in row.keys() else "{}"),
                ),
            )
            imported["ap_ticks"] += max(0, dst.total_changes - before)

        for row in src.execute("SELECT * FROM memory_snapshots WHERE run_id=? ORDER BY tick_index ASC, memory_id ASC", (source_run_id,)):
            old_id = str(row["memory_id"])
            new_id = memory_id_map[old_id]
            before = dst.total_changes
            source_has_snapshot_blob = _column_exists(src, "memory_snapshots", "snapshot_blob")
            source_has_feature_blob = _column_exists(src, "memory_snapshots", "feature_summary_blob")
            snapshot_source = (
                _loads_blob(row["snapshot_blob"], row["snapshot_codec"], {})
                if source_has_snapshot_blob
                else {}
            )
            if not snapshot_source:
                snapshot_source = _loads(row["snapshot_json"], {})
            remapped_snapshot = _remap_snapshot_payload(snapshot_source, new_memory_id=new_id, tick_offset=tick_offset)
            snapshot_blob, snapshot_codec, snapshot_raw_bytes, snapshot_stored_bytes = _encode_blob(remapped_snapshot)
            feature_source = (
                _loads_blob(row["feature_summary_blob"], row["feature_summary_codec"], {})
                if source_has_feature_blob
                else {}
            )
            if not feature_source:
                feature_source = _loads(row["feature_summary_json"], {})
            feature_blob_payload = _feature_preview_blob_payload(feature_source)
            feature_summary_preview = dict(feature_blob_payload.get("feature_preview", {}) or feature_blob_payload)
            feature_blob, feature_codec, feature_raw_bytes, feature_stored_bytes = b"", "", 0, 0
            dst.execute(
                """
                INSERT OR IGNORE INTO memory_snapshots(
                    run_id, memory_id, tick_index, memory_kind, source_text,
                    focus_labels_json, item_count, state_field_item_count, core_item_count,
                    energy_mass, snapshot_json, feature_summary_json,
                    snapshot_blob, snapshot_codec, snapshot_raw_bytes, snapshot_stored_bytes,
                    feature_summary_blob, feature_summary_codec, feature_summary_raw_bytes, feature_summary_stored_bytes,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """,
                (
                    TARGET_RUN_ID,
                    new_id,
                    int(row["tick_index"]) + tick_offset,
                    str(row["memory_kind"] or ""),
                    str(row["source_text"] or ""),
                    str(row["focus_labels_json"] or "[]"),
                    int(row["item_count"] or 0),
                    int(row["state_field_item_count"] or 0),
                    int(row["core_item_count"] or 0),
                    float(row["energy_mass"] or 0.0),
                    _remap_snapshot_json(row["snapshot_json"], new_memory_id=new_id, tick_offset=tick_offset),
                    _json(feature_summary_preview),
                    snapshot_blob,
                    snapshot_codec,
                    snapshot_raw_bytes,
                    snapshot_stored_bytes,
                    feature_blob,
                    feature_codec,
                    feature_raw_bytes,
                    feature_stored_bytes,
                ),
            )
            imported["memory_snapshots"] += max(0, dst.total_changes - before)

        if COPY_EXPANDED_DEBUG_ROWS and _table_exists(src, "memory_snapshot_items"):
            for row in src.execute("SELECT * FROM memory_snapshot_items WHERE run_id=?", (source_run_id,)):
                old_id = str(row["memory_id"])
                new_id = memory_id_map.get(old_id)
                if not new_id:
                    continue
                before = dst.total_changes
                dst.execute(
                    """
                    INSERT OR IGNORE INTO memory_snapshot_items(
                        run_id, memory_id, item_index, tick_index, memory_kind,
                        sa_label, display_text, family, source_type, real_energy,
                        virtual_energy, cognitive_pressure, payload_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        TARGET_RUN_ID,
                        new_id,
                        int(row["item_index"] or 0),
                        int(row["tick_index"] or 0) + tick_offset,
                        str(row["memory_kind"] or ""),
                        str(row["sa_label"] or ""),
                        str(row["display_text"] or ""),
                        str(row["family"] or ""),
                        str(row["source_type"] or ""),
                        float(row["real_energy"] or 0.0),
                        float(row["virtual_energy"] or 0.0),
                        float(row["cognitive_pressure"] or 0.0),
                        _remap_payload_json(row["payload_json"], tick_offset),
                    ),
                )
                imported["memory_snapshot_items"] += max(0, dst.total_changes - before)

        for table, index_col in (("memory_state_field_items", "state_field_index"), ("memory_core_items", "core_index")):
            if not COPY_EXPANDED_DEBUG_ROWS:
                continue
            if not _table_exists(src, table):
                continue
            for row in src.execute(f"SELECT * FROM {table} WHERE run_id=?", (source_run_id,)):
                old_id = str(row["memory_id"])
                new_id = memory_id_map.get(old_id)
                if not new_id:
                    continue
                before = dst.total_changes
                dst.execute(
                    f"INSERT OR IGNORE INTO {table}(run_id, memory_id, {index_col}, sa_label, payload_json) VALUES (?, ?, ?, ?, ?)",
                    (
                        TARGET_RUN_ID,
                        new_id,
                        int(row[index_col] or 0),
                        str(row["sa_label"] or ""),
                        _remap_payload_json(row["payload_json"], tick_offset),
                    ),
                )
                imported[table] += max(0, dst.total_changes - before)

        if _table_exists(src, "memory_posting_tokens"):
            for row in src.execute("SELECT * FROM memory_posting_tokens WHERE run_id=?", (source_run_id,)):
                old_id = str(row["memory_id"])
                new_id = memory_id_map.get(old_id)
                if not new_id:
                    continue
                before = dst.total_changes
                dst.execute(
                    "INSERT OR IGNORE INTO memory_posting_tokens(run_id, memory_id, memory_kind, token_field, token, weight) VALUES (?, ?, ?, ?, ?, ?)",
                    (TARGET_RUN_ID, new_id, str(row["memory_kind"] or ""), str(row["token_field"] or ""), str(row["token"] or ""), float(row["weight"] or 1.0)),
                )
                imported["memory_posting_tokens"] += max(0, dst.total_changes - before)

        if _table_exists(src, "memory_peak_fts"):
            for row in src.execute("SELECT * FROM memory_peak_fts WHERE run_id=?", (source_run_id,)):
                old_id = str(row["memory_id"])
                new_id = memory_id_map.get(old_id)
                if not new_id:
                    continue
                before = dst.total_changes
                dst.execute(
                    "INSERT INTO memory_peak_fts(run_id, memory_id, memory_kind, peak_tokens) VALUES (?, ?, ?, ?)",
                    (TARGET_RUN_ID, new_id, str(row["memory_kind"] or ""), str(row["peak_tokens"] or "")),
                )
                imported["memory_peak_fts"] += max(0, dst.total_changes - before)

        if _table_exists(src, "memory_retention"):
            source_has_last_updated = _column_exists(src, "memory_retention", "last_updated_at")
            for row in src.execute("SELECT * FROM memory_retention WHERE run_id=?", (source_run_id,)):
                old_id = str(row["memory_id"])
                new_id = memory_id_map.get(old_id)
                if not new_id:
                    continue
                before = dst.total_changes
                dst.execute(
                    """
                    INSERT OR IGNORE INTO memory_retention(
                        run_id, memory_id, memory_kind, memory_tier, importance_score,
                        forget_protected, retention_reason, source_domain,
                        last_recalled_at, recall_count, last_updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        TARGET_RUN_ID,
                        new_id,
                        str(row["memory_kind"] or ""),
                        str(row["memory_tier"] or "hot"),
                        float(row["importance_score"] or 0.0),
                        int(row["forget_protected"] or 0),
                        str(row["retention_reason"] or ""),
                        str(row["source_domain"] or ""),
                        float(row["last_recalled_at"] or 0.0),
                        int(row["recall_count"] or 0),
                        float(row["last_updated_at"] or 0.0) if source_has_last_updated else time.time(),
                    ),
                )
                imported["memory_retention"] += max(0, dst.total_changes - before)

        if _table_exists(src, "memory_vectors"):
            source_has_vector_blob = _column_exists(src, "memory_vectors", "vector_blob")
            for row in src.execute("SELECT * FROM memory_vectors WHERE run_id=?", (source_run_id,)):
                old_id = str(row["memory_id"])
                new_id = memory_id_map.get(old_id)
                if not new_id:
                    continue
                vector_json = str(row["vector_json"] or "[]")
                vector_meta = _loads(row["vector_meta_json"], {})
                vector_blob = bytes(row["vector_blob"]) if source_has_vector_blob and row["vector_blob"] not in (None, b"", "") else b""
                vector_codec = str(row["vector_codec"] or "") if source_has_vector_blob else ""
                vector_dim = int(row["vector_dim"] or 0) if source_has_vector_blob else 0
                vector_raw_bytes = int(row["vector_raw_bytes"] or 0) if source_has_vector_blob else 0
                vector_stored_bytes = int(row["vector_stored_bytes"] or 0) if source_has_vector_blob else 0
                if not vector_blob:
                    parsed_vector = _loads(vector_json, [])
                    if isinstance(parsed_vector, list):
                        vector_blob, vector_codec, vector_raw_bytes, vector_stored_bytes, vector_dim = _encode_vector_blob(parsed_vector)
                        if vector_blob:
                            vector_json = _json(
                                {
                                    "d": vector_dim,
                                    "s": "blob",
                                    "c": vector_codec,
                                    "p": [round(float(value or 0.0), 4) for value in parsed_vector[:6]],
                                }
                            )
                            vector_meta = {
                                **dict(vector_meta or {}),
                                "dim": vector_dim,
                                "codec": vector_codec,
                                "raw": vector_raw_bytes,
                                "stored": vector_stored_bytes,
                                "loss": "float16" if vector_codec == "float16-le" else "none_or_json",
                                "source": "snapshot_blob.vector_spaces",
                            }
                before = dst.total_changes
                dst.execute(
                    """
                    INSERT OR IGNORE INTO memory_vectors(
                        run_id, memory_id, memory_kind, vector_space,
                        vector_json, vector_meta_json, vector_blob, vector_codec,
                        vector_dim, vector_raw_bytes, vector_stored_bytes
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        TARGET_RUN_ID,
                        new_id,
                        str(row["memory_kind"] or ""),
                        str(row["vector_space"] or ""),
                        vector_json,
                        _json(vector_meta),
                        vector_blob,
                        vector_codec,
                        vector_dim,
                        vector_raw_bytes,
                        vector_stored_bytes,
                    ),
                )
                imported["memory_vectors"] += max(0, dst.total_changes - before)

        if _table_exists(src, "memory_numeric_features"):
            for row in src.execute("SELECT * FROM memory_numeric_features WHERE run_id=?", (source_run_id,)):
                old_id = str(row["memory_id"])
                new_id = memory_id_map.get(old_id)
                if not new_id:
                    continue
                before = dst.total_changes
                dst.execute(
                    "INSERT OR IGNORE INTO memory_numeric_features(run_id, memory_id, memory_kind, channel, values_json, feature_meta_json) VALUES (?, ?, ?, ?, ?, ?)",
                    (TARGET_RUN_ID, new_id, str(row["memory_kind"] or ""), str(row["channel"] or ""), str(row["values_json"] or "[]"), str(row["feature_meta_json"] or "{}")),
                )
                imported["memory_numeric_features"] += max(0, dst.total_changes - before)

        if _table_exists(src, "memory_relation_features"):
            for row in src.execute("SELECT * FROM memory_relation_features WHERE run_id=?", (source_run_id,)):
                old_id = str(row["memory_id"])
                new_id = memory_id_map.get(old_id)
                if not new_id:
                    continue
                before = dst.total_changes
                dst.execute(
                    "INSERT OR IGNORE INTO memory_relation_features(run_id, memory_id, memory_kind, relation_token, relation_type, weight, payload_json) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (TARGET_RUN_ID, new_id, str(row["memory_kind"] or ""), str(row["relation_token"] or ""), str(row["relation_type"] or ""), float(row["weight"] or 0.0), str(row["payload_json"] or "{}")),
                )
                imported["memory_relation_features"] += max(0, dst.total_changes - before)

        if _table_exists(src, "memory_transitions"):
            for row in src.execute("SELECT * FROM memory_transitions WHERE run_id=?", (source_run_id,)):
                source_id = memory_id_map.get(str(row["source_memory_id"]))
                successor_id = memory_id_map.get(str(row["successor_memory_id"]))
                if not source_id or not successor_id:
                    continue
                before = dst.total_changes
                dst.execute(
                    """
                    INSERT OR IGNORE INTO memory_transitions(
                        run_id, memory_kind, source_memory_id, successor_memory_id,
                        observed_count, last_tick_index, transition_meta_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        TARGET_RUN_ID,
                        str(row["memory_kind"] or ""),
                        source_id,
                        successor_id,
                        int(row["observed_count"] or 1),
                        int(row["last_tick_index"] or 0) + tick_offset,
                        str(row["transition_meta_json"] or "{}"),
                    ),
                )
                imported["memory_transitions"] += max(0, dst.total_changes - before)

        if _table_exists(src, "memory_asset_refs"):
            for row in src.execute("SELECT * FROM memory_asset_refs WHERE run_id=?", (source_run_id,)):
                old_id = str(row["memory_id"])
                new_id = memory_id_map.get(old_id)
                if not new_id:
                    continue
                before = dst.total_changes
                dst.execute(
                    "INSERT OR IGNORE INTO memory_asset_refs(run_id, memory_id, asset_id, modality, uri, sha256, payload_json) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (TARGET_RUN_ID, new_id, str(row["asset_id"] or ""), str(row["modality"] or ""), str(row["uri"] or ""), str(row["sha256"] or ""), str(row["payload_json"] or "{}")),
                )
                imported["memory_asset_refs"] += max(0, dst.total_changes - before)

        after_counts = _counts(dst)
        dst.execute(
            """
            INSERT OR REPLACE INTO ap_memory_import_receipts(
                import_batch_id, source_path, source_sha256, source_tag,
                source_counts_json, target_counts_before_json, target_counts_after_json,
                imported_counts_json, notes_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                import_batch_id,
                str(source),
                source_sha,
                source_tag,
                _json(source_counts),
                _json(before_counts),
                _json(after_counts),
                _json(imported),
                _json(
                    {
                        "schema_id": "apv21_free_dialogue_memory_seed_receipt/v1",
                        "source_run_id": source_run_id,
                        "target_run_id": TARGET_RUN_ID,
                        "tick_offset": tick_offset,
                        "memory_id_policy": "prefix_source_tag_and_preserve_source_order",
                        "backup_path": backup_path,
                        "meaning": "trained free-dialogue runtime memory merged into open dialogue lab persistent memory",
                    }
                ),
            ),
        )
        dst.commit()
        return {
            "schema_id": "apv21_free_dialogue_memory_seed/v1",
            "ok": True,
            "dry_run": False,
            "skipped": False,
            "import_batch_id": import_batch_id,
            "source": str(source),
            "target": str(target),
            "source_sha256": source_sha,
            "source_run_id": source_run_id,
            "target_run_id": TARGET_RUN_ID,
            "tick_offset": tick_offset,
            "backup_path": backup_path,
            "source_counts": source_counts,
            "target_counts_before": before_counts,
            "target_counts_after": after_counts,
            "imported_counts": imported,
        }
    finally:
        src.close()
        dst.close()


def default_source() -> Path:
    for path in DEFAULT_SOURCE_CANDIDATES:
        if path.exists():
            return path
    raise FileNotFoundError("no default free dialogue training sqlite seed found")


def seed_summary(target: Path = DEFAULT_TARGET) -> dict[str, Any]:
    target = Path(target).resolve()
    if not target.exists():
        return {"schema_id": "apv21_free_dialogue_memory_seed_summary/v1", "ready": False, "target": str(target), "reason": "missing_target"}
    conn = sqlite3.connect(str(target))
    conn.row_factory = sqlite3.Row
    try:
        receipts = []
        if _table_exists(conn, "ap_memory_import_receipts"):
            for row in conn.execute(
                """
                SELECT import_batch_id, source_path, source_sha256, source_tag, imported_at,
                       imported_counts_json, notes_json
                FROM ap_memory_import_receipts
                ORDER BY imported_at DESC
                LIMIT 8
                """
            ):
                receipts.append(
                    {
                        "import_batch_id": str(row["import_batch_id"] or ""),
                        "source_path": str(row["source_path"] or ""),
                        "source_sha256": str(row["source_sha256"] or ""),
                        "source_tag": str(row["source_tag"] or ""),
                        "imported_at": str(row["imported_at"] or ""),
                        "imported_counts": _loads(row["imported_counts_json"], {}),
                        "notes": _loads(row["notes_json"], {}),
                    }
                )
        counts = _counts(conn)
        indexed_ready = (
            (counts.get("memory_peak_fts", 0) > 0 or counts.get("memory_posting_tokens", 0) > 0)
            and counts.get("memory_transitions", 0) > 0
            and counts.get("memory_vectors", 0) > 0
        )
        return {
            "schema_id": "apv21_free_dialogue_memory_seed_summary/v1",
            "ready": bool(receipts and indexed_ready),
            "target": str(target),
            "counts": counts,
            "receipt_count": len(receipts),
            "latest_receipts": receipts,
            "indexed_ready": indexed_ready,
            "meaning": "open dialogue lab should warm-load from this persistent DB; receipts prove trained memory was seeded",
        }
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed trained free-dialogue SQLite memories into the open dialogue lab DB.")
    parser.add_argument("--source", default="", help="source training sqlite; defaults to latest local free-dialogue training smoke DB")
    parser.add_argument("--target", default=str(DEFAULT_TARGET), help="target dialogue lab sqlite")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true", help="rewrite receipt and retry deterministic INSERT OR IGNORE import")
    parser.add_argument("--no-backup", action="store_true")
    parser.add_argument("--summary", action="store_true", help="print target seed summary and exit")
    args = parser.parse_args()

    target = Path(args.target)
    if args.summary:
        print(json.dumps(seed_summary(target), ensure_ascii=False, indent=2))
        return 0
    source = Path(args.source) if args.source else default_source()
    result = seed_memory(source=source, target=target, dry_run=bool(args.dry_run), force=bool(args.force), backup=not bool(args.no_backup))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
