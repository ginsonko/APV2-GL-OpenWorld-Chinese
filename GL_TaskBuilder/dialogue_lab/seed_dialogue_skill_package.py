from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sqlite3
import sys
import time
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from memory.persistence import SqliteMemoryPersistence, SqlitePersistenceConfig  # noqa: E402
from memory.store.memory_store import MemoryStore  # noqa: E402
from GL_TaskBuilder.dialogue_lab.seed_free_dialogue_memory import (  # noqa: E402
    DEFAULT_TARGET,
    TARGET_RUN_ID,
    TARGET_RUN_LABEL,
    _counts,
    _ensure_receipt_schema,
    _ensure_target_schema,
)


DEFAULT_PACKAGE = (
    ROOT
    / "GL_TaskBuilder"
    / "experiments"
    / "dailydialogueskill37_dynamic_llm_judged_humanlike_process_curriculum"
    / "dailydialogueskill37_dynamic_llm_judged_humanlike_process_curriculum_package_v37.json"
)


def _json(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _sha256(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _safe_token(text: str, *, limit: int = 96) -> str:
    clean = str(text or "").replace("\n", " ").replace("\r", " ").strip()
    clean = re.sub(r"\s+", " ", clean)
    return clean[:limit]


def _safe_tag(text: str) -> str:
    clean = re.sub(r"[^0-9A-Za-z_]+", "_", str(text or "").strip())
    clean = re.sub(r"_+", "_", clean).strip("_")
    return clean[:100] or "dialogue_skill_package"


def _load_package(path: Path) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("skill package must be a JSON object")
    memories = payload.get("memories")
    if not isinstance(memories, list) or not memories:
        raise ValueError("skill package has no memories list")
    return payload


def _item(
    label: str,
    display: str,
    *,
    family: str,
    source_type: str,
    real: float = 0.44,
    virtual: float = 0.16,
    pressure: float = 0.08,
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    row = {
        "sa_label": str(label or ""),
        "display_text": str(display or ""),
        "family": str(family or ""),
        "source_type": str(source_type or ""),
        "real_energy": float(real),
        "virtual_energy": float(virtual),
        "cognitive_pressure": float(pressure),
    }
    if meta:
        row["anchor_meta"] = dict(meta)
    return row


def _memory_terms(memory: dict[str, Any]) -> list[str]:
    values: list[str] = []
    for key in ("term", "keyword", "meaning", "category"):
        value = _safe_token(str(memory.get(key, "") or ""), limit=64)
        if value and value not in values:
            values.append(value)
    for unit in list(memory.get("units", []) or [])[:24]:
        value = _safe_token(str(unit or ""), limit=24)
        if value and value not in values:
            values.append(value)
    for token in list(memory.get("reply_tokens", []) or [])[:8]:
        value = _safe_token(str(token or ""), limit=24)
        if value and value not in values:
            values.append(value)
    return values


def _reply_variants(memory: dict[str, Any], *, limit: int = 2) -> list[str]:
    variants = []
    for value in list(memory.get("reply_variants", []) or []):
        clean = _safe_token(str(value or ""), limit=24)
        if clean and clean not in variants:
            variants.append(clean)
    if not variants:
        clean = _safe_token("".join(str(token or "") for token in list(memory.get("reply_tokens", []) or [])), limit=24)
        if clean:
            variants.append(clean)
    return variants[: max(1, int(limit))]


def _concept_items(memory: dict[str, Any], *, package_id: str, import_batch_id: str) -> list[dict[str, Any]]:
    memory_id = str(memory.get("memory_id", "") or "")
    category = _safe_token(str(memory.get("category", "") or "dialogue_memory"), limit=48)
    source = _safe_token(str(memory.get("source", "") or package_id), limit=64)
    items = [
        _item(
            f"dialogue_memory::{memory_id}",
            f"对话经验:{_safe_token(str(memory.get('term', '') or memory_id), limit=24)}",
            family="dialogue_skill_memory",
            source_type="skill_package_import",
            real=0.62,
            virtual=0.22,
            pressure=0.10,
            meta={
                "schema_id": "dialogue_skill_package_memory/v1",
                "package_id": package_id,
                "import_batch_id": import_batch_id,
                "source_memory_id": memory_id,
                "category": category,
                "source": source,
                "student_side_llm": bool(memory.get("student_side_llm", False)),
            },
        ),
        _item(
            f"dialogue_category::{category}",
            category,
            family="dialogue_category",
            source_type="skill_package_import",
            real=0.50,
            virtual=0.18,
            pressure=0.08,
        ),
    ]
    for value in _memory_terms(memory):
        items.append(
            _item(
                f"text::{value}",
                value,
                family="text",
                source_type="skill_package_memory_text",
                real=0.56,
                virtual=0.20,
                pressure=0.08,
                meta={
                    "schema_id": "dialogue_skill_package_text_unit/v1",
                    "package_id": package_id,
                    "source_memory_id": memory_id,
                    "category": category,
                },
            )
        )
    for variant in _reply_variants(memory):
        for index, char in enumerate([ch for ch in variant if ch]):
            items.append(
                _char_item(
                    char,
                    index=index,
                    variant=variant,
                    memory=memory,
                    package_id=package_id,
                    import_batch_id=import_batch_id,
                    source_type="skill_package_reply_char_overview",
                    real=max(0.28, 0.44 - min(index, 8) * 0.015),
                    virtual=max(0.14, 0.30 - min(index, 8) * 0.012),
                )
            )
    return items


def _char_item(
    char: str,
    *,
    index: int,
    variant: str,
    memory: dict[str, Any],
    package_id: str,
    import_batch_id: str,
    source_type: str,
    real: float = 0.55,
    virtual: float = 0.28,
) -> dict[str, Any]:
    memory_id = str(memory.get("memory_id", "") or "")
    category = _safe_token(str(memory.get("category", "") or "dialogue_memory"), limit=48)
    return _item(
        f"text::{char}",
        char,
        family="text",
        source_type=source_type,
        real=real,
        virtual=virtual,
        pressure=0.10,
        meta={
            "schema_id": "dialogue_skill_package_charwise_reply/v1",
            "package_id": package_id,
            "import_batch_id": import_batch_id,
            "source_memory_id": memory_id,
            "category": category,
            "source": "action::text_insert",
            "source_event_type": "insert",
            "self_generated": True,
            "token": char,
            "candidate_token": char,
            "expected_token": char,
            "current_glyph_index": int(index),
            "position": int(index),
            "cursor_before": int(index),
            "cursor_after": int(index) + 1,
            "visible_length": int(index),
            "current_glyph_role": "reply_variant_char",
            "prediction_payload_priority": "dialogue_skill_charwise_reply",
            "readout_pattern_id": "daily_dialogue_reply_variant",
            "readout_semantic_role": "reply_char_slot",
            "semantic_frame_role": "dialogue_reply",
            "variant_text": variant,
        },
    )


def _char_snapshot_items(
    *,
    char: str,
    index: int,
    variant: str,
    memory: dict[str, Any],
    package_id: str,
    import_batch_id: str,
) -> list[dict[str, Any]]:
    memory_id = str(memory.get("memory_id", "") or "")
    category = _safe_token(str(memory.get("category", "") or "dialogue_memory"), limit=48)
    context_terms = _memory_terms(memory)[:8]
    rows = [
        _item(
            f"dialogue_memory::{memory_id}",
            f"对话经验:{_safe_token(str(memory.get('term', '') or memory_id), limit=24)}",
            family="dialogue_skill_memory",
            source_type="skill_package_import",
            real=0.46,
            virtual=0.16,
            pressure=0.08,
        ),
        _item(
            f"dialogue_category::{category}",
            category,
            family="dialogue_category",
            source_type="skill_package_import",
            real=0.40,
            virtual=0.14,
            pressure=0.06,
        ),
        _item(
            "action::text_insert",
            "逐字写入",
            family="action",
            source_type="skill_package_action_trace",
            real=0.42,
            virtual=0.20,
            pressure=0.08,
            meta={
                "schema_id": "dialogue_skill_package_action_trace/v1",
                "source_memory_id": memory_id,
                "action_id": "action::text_insert",
                "action_param_kind": "text_insert",
                "token": char,
                "current_glyph_index": int(index),
            },
        ),
        _item(
            "action_feedback::text_insert",
            "逐字写入反馈",
            family="action_feedback",
            source_type="skill_package_action_feedback",
            real=0.36,
            virtual=0.14,
            pressure=0.06,
            meta={
                "schema_id": "dialogue_skill_package_feedback/v1",
                "feedback_outcome": "rewarded",
                "feedback_reward": 0.22,
                "feedback_correctness": 0.20,
                "feedback_reference_token": char,
                "target_token": char,
            },
        ),
        _char_item(
            char,
            index=index,
            variant=variant,
            memory=memory,
            package_id=package_id,
            import_batch_id=import_batch_id,
            source_type="skill_package_charwise_reply_trace",
            real=0.66,
            virtual=0.36,
        ),
    ]
    for value in context_terms:
        rows.append(
            _item(
                f"text::{value}",
                value,
                family="text",
                source_type="skill_package_context_text",
                real=0.32,
                virtual=0.12,
                pressure=0.05,
            )
        )
    return rows


def _commit_items(memory: dict[str, Any], *, variant: str, package_id: str, import_batch_id: str) -> list[dict[str, Any]]:
    memory_id = str(memory.get("memory_id", "") or "")
    category = _safe_token(str(memory.get("category", "") or "dialogue_memory"), limit=48)
    return [
        _item(
            f"dialogue_memory::{memory_id}",
            f"对话经验:{_safe_token(str(memory.get('term', '') or memory_id), limit=24)}",
            family="dialogue_skill_memory",
            source_type="skill_package_import",
            real=0.42,
            virtual=0.14,
            pressure=0.06,
        ),
        _item(
            f"dialogue_category::{category}",
            category,
            family="dialogue_category",
            source_type="skill_package_import",
            real=0.36,
            virtual=0.12,
            pressure=0.05,
        ),
        _item(
            "state::draft_complete",
            "草稿闭合",
            family="draft_state",
            source_type="skill_package_reply_closure",
            real=0.54,
            virtual=0.20,
            pressure=0.08,
            meta={
                "schema_id": "dialogue_skill_package_reply_closure/v1",
                "package_id": package_id,
                "import_batch_id": import_batch_id,
                "source_memory_id": memory_id,
                "variant_text": variant,
            },
        ),
        _item(
            "action::text_commit",
            "提交回复",
            family="action",
            source_type="skill_package_action_trace",
            real=0.50,
            virtual=0.24,
            pressure=0.08,
            meta={
                "schema_id": "dialogue_skill_package_commit_trace/v1",
                "action_id": "action::text_commit",
                "source_memory_id": memory_id,
                "variant_text": variant,
            },
        ),
        _item(
            "action_feedback::text_commit",
            "提交反馈",
            family="action_feedback",
            source_type="skill_package_action_feedback",
            real=0.40,
            virtual=0.16,
            pressure=0.05,
            meta={
                "schema_id": "dialogue_skill_package_feedback/v1",
                "feedback_outcome": "rewarded",
                "feedback_reward": 0.22,
                "feedback_correctness": 0.20,
            },
        ),
    ]


def _new_memory_store(persistence: SqliteMemoryPersistence) -> MemoryStore:
    return MemoryStore(
        recall_top_k=8,
        predict_top_k=6,
        prediction_energy_scale=0.72,
        max_snapshots_per_kind=80_000,
        vector_dim=64,
        candidate_limit=96,
        core_item_limit=1024,
        scoring_candidate_limit=128,
        relation_context_limit=8192,
        index_jobs_per_tick=0,
        online_enabled=True,
        persistence=persistence,
    )


def seed_skill_package(
    *,
    package_path: Path = DEFAULT_PACKAGE,
    target: Path = DEFAULT_TARGET,
    max_memories: int = 0,
    variants_per_memory: int = 1,
    dry_run: bool = False,
    force: bool = False,
    backup: bool = True,
) -> dict[str, Any]:
    package_path = Path(package_path).resolve()
    target = Path(target).resolve()
    package = _load_package(package_path)
    package_sha = _sha256(package_path)
    package_id = str(package.get("artifact_id", "") or package_path.stem)
    import_batch_id = f"dialogue_skill_package_seed::{_safe_tag(package_id)}::{package_sha[:12]}"
    memories = [dict(row) for row in list(package.get("memories", []) or []) if isinstance(row, dict)]
    if max_memories and max_memories > 0:
        memories = memories[: int(max_memories)]
    estimated_snapshots = 0
    for memory in memories:
        variants = _reply_variants(memory, limit=variants_per_memory)
        estimated_snapshots += 1
        estimated_snapshots += sum(len([ch for ch in variant if ch]) + 1 for variant in variants) * 2

    _ensure_target_schema(target)
    conn = sqlite3.connect(str(target))
    conn.row_factory = sqlite3.Row
    try:
        _ensure_receipt_schema(conn)
        before_counts = _counts(conn)
        receipt = conn.execute(
            "SELECT import_batch_id FROM ap_memory_import_receipts WHERE import_batch_id=?",
            (import_batch_id,),
        ).fetchone()
        if receipt and not force:
            return {
                "schema_id": "apv21_dialogue_skill_package_seed/v1",
                "ok": True,
                "skipped": True,
                "reason": "already_imported",
                "import_batch_id": import_batch_id,
                "package_path": str(package_path),
                "target": str(target),
                "target_counts": before_counts,
            }
        if dry_run:
            return {
                "schema_id": "apv21_dialogue_skill_package_seed/v1",
                "ok": True,
                "dry_run": True,
                "import_batch_id": import_batch_id,
                "package_path": str(package_path),
                "target": str(target),
                "package_sha256": package_sha,
                "memory_count": len(memories),
                "estimated_snapshot_count": estimated_snapshots,
                "target_counts_before": before_counts,
            }
    finally:
        conn.close()

    backup_path = ""
    if backup and target.exists():
        stamp = time.strftime("%Y%m%d_%H%M%S")
        backup_path = str(target.with_suffix(f".pre_skill_seed_{stamp}.sqlite3"))
        shutil.copy2(target, backup_path)

    persistence = SqliteMemoryPersistence(
        SqlitePersistenceConfig(
            path=target,
            run_id=TARGET_RUN_ID,
            run_label=TARGET_RUN_LABEL,
            vector_dim=64,
            resident_hot_snapshots_per_kind=2048,
            warm_prefetch_limit=2048,
            store_expanded_item_rows=True,
            store_derived_index_rows=True,
            buffered_writes=True,
            buffered_flush_limit=512,
            config={
                "owner": "GL_TaskBuilder.dialogue_lab.seed_dialogue_skill_package",
                "package_id": package_id,
                "import_batch_id": import_batch_id,
            },
        )
    )
    store = _new_memory_store(persistence)
    warm_load = store.warm_load_from_persistence(limit_per_kind=2048, process_indexes=False)
    tick = 1
    imported_memories = 0
    imported_snapshots = 0
    for memory in memories:
        concept = _concept_items(memory, package_id=package_id, import_batch_id=import_batch_id)
        focus_labels = [str(row.get("sa_label", "") or "") for row in concept[:12]]
        source_text = " ".join(
            _safe_token(str(memory.get(key, "") or ""), limit=80)
            for key in ("term", "keyword", "meaning", "category")
            if str(memory.get(key, "") or "")
        )
        store.write_snapshot(tick_index=tick, memory_kind="state", items=concept, focus_labels=focus_labels, source_text=source_text)
        tick += 1
        imported_snapshots += 1
        for variant in _reply_variants(memory, limit=variants_per_memory):
            chars = [ch for ch in variant if ch]
            for kind in ("state", "focus"):
                for index, char in enumerate(chars):
                    items = _char_snapshot_items(
                        char=char,
                        index=index,
                        variant=variant,
                        memory=memory,
                        package_id=package_id,
                        import_batch_id=import_batch_id,
                    )
                    store.write_snapshot(
                        tick_index=tick,
                        memory_kind=kind,
                        items=items,
                        focus_labels=[f"text::{char}", f"dialogue_memory::{memory.get('memory_id', '')}", "action::text_insert"],
                        source_text=source_text,
                    )
                    tick += 1
                    imported_snapshots += 1
                commit_items = _commit_items(memory, variant=variant, package_id=package_id, import_batch_id=import_batch_id)
                store.write_snapshot(
                    tick_index=tick,
                    memory_kind=kind,
                    items=commit_items,
                    focus_labels=["state::draft_complete", "action::text_commit", f"dialogue_memory::{memory.get('memory_id', '')}"],
                    source_text=source_text,
                )
                tick += 1
                imported_snapshots += 1
        imported_memories += 1
    flush_trace = persistence.flush()
    persistence.close()

    conn = sqlite3.connect(str(target))
    conn.row_factory = sqlite3.Row
    try:
        _ensure_receipt_schema(conn)
        after_counts = _counts(conn)
        imported_counts = {
            key: int(after_counts.get(key, 0) or 0) - int(before_counts.get(key, 0) or 0)
            for key in after_counts
        }
        conn.execute(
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
                str(package_path),
                package_sha,
                _safe_tag(package_id),
                _json({"package_memory_count": len(list(package.get("memories", []) or [])), "imported_memory_count": imported_memories}),
                _json(before_counts),
                _json(after_counts),
                _json(imported_counts),
                _json(
                    {
                        "schema_id": "apv21_dialogue_skill_package_seed_receipt/v1",
                        "package_schema_id": package.get("schema_id"),
                        "standard_teacher_protocol_version": package.get("standard_teacher_protocol_version"),
                        "target_run_id": TARGET_RUN_ID,
                        "snapshot_policy": "concept_state_plus_positioned_charwise_state_and_focus_traces",
                        "not_answer_table": True,
                        "not_full_sentence_action": True,
                        "student_side_llm": False,
                        "backup_path": backup_path,
                        "warm_load_before_import": warm_load,
                        "flush_trace": flush_trace,
                    }
                ),
            ),
        )
        conn.commit()
    finally:
        conn.close()
    return {
        "schema_id": "apv21_dialogue_skill_package_seed/v1",
        "ok": True,
        "dry_run": False,
        "skipped": False,
        "import_batch_id": import_batch_id,
        "package_path": str(package_path),
        "target": str(target),
        "package_sha256": package_sha,
        "memory_count": imported_memories,
        "snapshot_count": imported_snapshots,
        "backup_path": backup_path,
        "warm_load_before_import": warm_load,
        "flush_trace": flush_trace,
        "target_counts_before": before_counts,
        "target_counts_after": after_counts,
        "imported_counts": imported_counts,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed a GL DailyDialogue skill package into the open dialogue SQLite memory DB.")
    parser.add_argument("--package", default=str(DEFAULT_PACKAGE))
    parser.add_argument("--target", default=str(DEFAULT_TARGET))
    parser.add_argument("--max-memories", type=int, default=0)
    parser.add_argument("--variants-per-memory", type=int, default=1)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--no-backup", action="store_true")
    args = parser.parse_args()
    result = seed_skill_package(
        package_path=Path(args.package),
        target=Path(args.target),
        max_memories=int(args.max_memories),
        variants_per_memory=max(1, int(args.variants_per_memory)),
        dry_run=bool(args.dry_run),
        force=bool(args.force),
        backup=not bool(args.no_backup),
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
