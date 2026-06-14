from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from audit_standard_teacher_protocol_maturity import (
    PROTOCOL_VERSION,
    ROOT,
    EXPERIMENTS,
    REPORTS,
    audit_file,
)


DEDUP_PROTOCOL_REL = "docs/ColdSave_GL_MemoryShardImportDedupProtocol_20260607.md"
MANIFEST_JSON = "domain_memory_bundle_manifest_20260607.json"
MANIFEST_MD = "domain_memory_bundle_manifest_20260607.md"
DRYRUN_JSON = "memory_entry_dedup_dryrun_20260607.json"
DRYRUN_MD = "memory_entry_dedup_dryrun_20260607.md"
INVENTORY_JSON = "standard_teacher_protocol_memory_shard_inventory_20260607.json"


VOLATILE_KEYS = {
    "created_at",
    "generated_at",
    "updated_at",
    "source_path",
    "absolute_path",
    "html_path",
    "image_data_url",
    "audio_data_url",
    "data_url",
    "base64",
    "png_base64",
    "mp3_base64",
    "wav_base64",
    "bytes",
    "display_only",
    "output_paths",
    "source_protocol",
    "source_plan",
}

PATHISH_KEYS = {
    "path",
    "rel_path",
    "html",
    "json",
    "markdown",
    "png",
    "wav",
    "mp3",
    "image_path",
    "scene_path",
    "frame_path",
    "html_player_path",
    "replay_json_path",
    "original_wav_rel_path",
    "route_wav_rel_paths",
}

MEMORY_SIGNAL_KEYS = {
    "case_id",
    "episode_id",
    "task_id",
    "event_type",
    "tick",
    "tick_index",
    "action_id",
    "action_effect",
    "cognitive_feelings",
    "teacher_off_signal",
    "final_correct",
    "reward",
    "punishment",
    "feedback_sa",
    "state_field_items",
    "slot_bindings",
    "slot_name",
    "relation",
    "expected",
    "final_output",
    "user_message",
    "prompt",
    "surface_text",
}

MEMORY_LIST_TERMS = (
    "case",
    "episode",
    "event",
    "tick",
    "probe",
    "session",
    "unit",
    "training",
    "practice",
    "feedback",
    "revision",
    "observation",
    "action",
    "focus",
    "slot",
    "binding",
    "proof",
    "frame",
    "row",
)

DISPLAY_LIST_TERMS = (
    "legend",
    "faq",
    "claim_card",
    "evidence_card",
    "philosophy_guardrail",
    "future",
    "not_claiming",
    "not_contains",
    "phase_order",
    "failure_note",
)

SEMANTIC_KEYS = {
    "event_type",
    "action_id",
    "stroke_role",
    "slot_name",
    "template_id",
    "relation",
    "relation_cue",
    "family",
    "kind",
    "symbol",
    "unit_symbol",
    "operator",
    "operation_schema",
    "intent",
    "expected_intent",
    "expected_relation",
    "selected_relation",
    "stage",
    "tag",
    "reward",
    "punishment",
    "final_correct",
    "teacher_off_signal",
    "low_confidence",
    "revision_happened",
    "successor_bias_probe",
    "unseen_combination",
}


def _safe_load_json(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    return data if isinstance(data, dict) else None


def _hash_json(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _scan_paths() -> list[Path]:
    return sorted(
        path
        for path in EXPERIMENTS.rglob("*.json")
        if ("package" in path.name.lower() or "latest" in path.name.lower())
        and "_tmp" not in str(path).lower()
    )


def _load_inventory_items() -> list[dict[str, Any]] | None:
    path = REPORTS / INVENTORY_JSON
    if not path.exists():
        return None
    data = _safe_load_json(path)
    if not data:
        return None
    items = data.get("items")
    if not isinstance(items, list):
        return None
    usable: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        rel = item.get("relative_path")
        if not isinstance(rel, str):
            continue
        if not (ROOT / rel).exists():
            continue
        usable.append(item)
    return usable


def _basename_or_marker(value: str) -> str:
    if value.startswith("data:"):
        return "<data-url-omitted>"
    normalized = value.replace("\\", "/")
    if "/" in normalized and len(normalized) > 80:
        return f"<path:{normalized.rsplit('/', 1)[-1]}>"
    return value


def _canonicalize(value: Any, key_hint: str = "") -> Any:
    key_l = key_hint.lower()
    if key_l in VOLATILE_KEYS:
        return "<omitted>"
    if isinstance(value, dict):
        result: dict[str, Any] = {}
        for key, item in sorted(value.items(), key=lambda pair: str(pair[0])):
            key_s = str(key)
            key_l = key_s.lower()
            if key_l in VOLATILE_KEYS:
                continue
            if any(path_key == key_l or key_l.endswith(path_key) for path_key in PATHISH_KEYS):
                if isinstance(item, str):
                    result[key_s] = _basename_or_marker(item)
                else:
                    result[key_s] = _canonicalize(item, key_s)
                continue
            result[key_s] = _canonicalize(item, key_s)
        return result
    if isinstance(value, list):
        return [_canonicalize(item, key_hint) for item in value]
    if isinstance(value, str):
        return _basename_or_marker(value)
    return value


def _normalize_text_for_semantic(value: str) -> str:
    value = value.replace("\\", "/")
    if value.startswith("data:"):
        return "<data-url>"
    if "/" in value and len(value) > 60:
        value = value.rsplit("/", 1)[-1]
    value = re.sub(r"\b\d+(\.\d+)?\b", "<num>", value)
    value = re.sub(r"\bcase[_:\-]?[a-z0-9_\-]+\b", "<case>", value, flags=re.IGNORECASE)
    value = re.sub(r"\s+", " ", value).strip()
    return value[:240]


def _semantic_projection(item: dict[str, Any]) -> dict[str, Any]:
    projected: dict[str, Any] = {}
    for key, value in item.items():
        key_s = str(key)
        key_l = key_s.lower()
        if key_l in SEMANTIC_KEYS:
            if isinstance(value, str):
                projected[key_s] = _normalize_text_for_semantic(value)
            elif isinstance(value, (int, float, bool)) or value is None:
                projected[key_s] = value
            elif isinstance(value, list):
                projected[key_s] = _canonicalize(value, key_s)
            elif isinstance(value, dict):
                projected[key_s] = _canonicalize(value, key_s)
    return projected


def _is_memory_list_item(list_path: str, item: Any) -> bool:
    if not isinstance(item, dict):
        return False
    path_l = list_path.lower()
    keys = {str(key).lower() for key in item}
    if any(term in path_l for term in DISPLAY_LIST_TERMS) and not (keys & MEMORY_SIGNAL_KEYS):
        return False
    if keys & MEMORY_SIGNAL_KEYS:
        return True
    if any(term in path_l for term in MEMORY_LIST_TERMS):
        return True
    return False


def _category(list_path: str, item: dict[str, Any]) -> str:
    path_l = list_path.lower()
    keys = {str(key).lower() for key in item}
    event_type = str(item.get("event_type", "")).lower()
    if "tick_replay" in path_l or "tick" in keys or "tick_index" in keys:
        return "tick_replay_event"
    if "feedback" in path_l or "reward" in keys or "punishment" in keys or "feedback" in event_type:
        return "action_feedback_event"
    if "revision" in path_l or "revision" in event_type:
        return "revision_event"
    if "observation" in path_l or "readback" in path_l or "focus" in path_l or "observe" in event_type:
        return "observation_event"
    if "action" in path_l or "action_id" in keys or "action" in event_type:
        return "action_event"
    if "slot" in path_l or "binding" in path_l or "proof" in path_l:
        return "relation_slot_event"
    if "case" in path_l or "episode" in path_l or "session" in path_l or "probe" in path_l:
        return "practice_case_episode"
    if "unit" in path_l or "block" in path_l or "digit" in path_l:
        return "concept_unit_memory"
    return "generic_memory_event"


def _entry_label(item: dict[str, Any]) -> str:
    for key in (
        "case_id",
        "episode_id",
        "session_id",
        "task_id",
        "unit_symbol",
        "symbol",
        "event_type",
        "action_id",
        "stage",
    ):
        value = item.get(key)
        if isinstance(value, str) and value:
            return value[:120]
        if isinstance(value, (int, float)):
            return f"{key}:{value}"
    return "unlabeled"


def _walk_lists(value: Any, path: str = ""):
    if isinstance(value, dict):
        for key, item in value.items():
            key_s = str(key)
            next_path = f"{path}.{key_s}" if path else key_s
            yield from _walk_lists(item, next_path)
    elif isinstance(value, list):
        yield path, value
        for idx, item in enumerate(value):
            if isinstance(item, (dict, list)):
                yield from _walk_lists(item, f"{path}[{idx}]")


def _extract_entries(path: Path, shard: dict[str, Any], data: dict[str, Any]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    seen_in_file: set[tuple[str, str]] = set()
    for list_path, values in _walk_lists(data):
        for idx, item in enumerate(values):
            if not _is_memory_list_item(list_path, item):
                continue
            assert isinstance(item, dict)
            category = _category(list_path, item)
            canonical_item = _canonicalize(item)
            canonical_payload = {
                "family": shard["family"],
                "category": category,
                "item": canonical_item,
            }
            canonical_hash = _hash_json(canonical_payload)
            local_key = (list_path, canonical_hash)
            if local_key in seen_in_file:
                continue
            seen_in_file.add(local_key)
            semantic_payload = {
                "family": shard["family"],
                "category": category,
                "semantic": _semantic_projection(item),
            }
            semantic_hash = _hash_json(semantic_payload)
            entries.append(
                {
                    "canonical_memory_hash": canonical_hash,
                    "semantic_memory_group_hash": semantic_hash,
                    "category": category,
                    "source_list_path": list_path,
                    "source_index": idx,
                    "entry_label": _entry_label(item),
                    "artifact_id": shard["artifact_id"],
                    "family": shard["family"],
                    "relative_path": shard["relative_path"],
                    "source_file_sha256": shard["file_sha256"],
                    "source_canonical_package_hash": shard["canonical_package_hash"],
                }
            )
    return entries


def _limited_sources(entries: list[dict[str, Any]], limit: int = 8) -> list[dict[str, Any]]:
    result = []
    for entry in entries[:limit]:
        result.append(
            {
                "artifact_id": entry["artifact_id"],
                "relative_path": entry["relative_path"],
                "source_list_path": entry["source_list_path"],
                "entry_label": entry["entry_label"],
                "category": entry["category"],
            }
        )
    return result


def _build_manifest(shards: list[dict[str, Any]], timestamp: str) -> dict[str, Any]:
    by_family: defaultdict[str, list[dict[str, Any]]] = defaultdict(list)
    for shard in shards:
        by_family[shard["family"]].append(shard)

    bundles = []
    for family, family_shards in sorted(by_family.items()):
        family_shards = sorted(family_shards, key=lambda item: item["relative_path"])
        bundles.append(
            {
                "domain_bundle_id": f"{family}_domain_memory_bundle_20260607",
                "family": family,
                "scoring_subject": "domain_memory_bundle_after_dedup_before_runtime_import",
                "runtime_maturity_scored": False,
                "intended_import_target": "ap_persistent_vector_memory_database",
                "dedup_policy": {
                    "file_level": "merge identical file_sha256 and preserve source paths",
                    "entry_level": "import one entry per canonical_memory_hash",
                    "semantic_level": "report semantic_memory_group_hash candidates but do not auto-delete distinct practice episodes",
                    "practice_repetition_policy": "keep distinct episodes; never use repeated packaging alone as extra skill maturity",
                },
                "source_shard_count": len(family_shards),
                "unique_file_sha256_count": len({item["file_sha256"] for item in family_shards}),
                "unique_canonical_package_hash_count": len({item["canonical_package_hash"] for item in family_shards}),
                "source_shards": [
                    {
                        "artifact_id": item["artifact_id"],
                        "relative_path": item["relative_path"],
                        "file_sha256": item["file_sha256"],
                        "canonical_package_hash": item["canonical_package_hash"],
                        "package_evidence_score_0_100": item["package_evidence_score_0_100"],
                        "import_readiness_level": item["import_readiness_level"],
                        "case_count_estimate": item["case_count_estimate"],
                        "tick_count_estimate": item["tick_count_estimate"],
                    }
                    for item in family_shards
                ],
                "import_preconditions": [
                    "run memory_entry_dedup_dryrun before AP DB import",
                    "preserve source paths for audit",
                    "write import receipt after AP DB import",
                    "score runtime maturity only after teacher-off tests against the imported DB",
                ],
            }
        )
    return {
        "schema_id": "gl_domain_memory_bundle_manifest/v1",
        "protocol_version": PROTOCOL_VERSION,
        "generated_at_utc": timestamp,
        "dedup_protocol": DEDUP_PROTOCOL_REL,
        "bundle_count": len(bundles),
        "source_shard_count": len(shards),
        "bundles": bundles,
    }


def _summarize_family(family: str, shards: list[dict[str, Any]], entries: list[dict[str, Any]]) -> dict[str, Any]:
    by_hash: defaultdict[str, list[dict[str, Any]]] = defaultdict(list)
    by_semantic: defaultdict[str, list[dict[str, Any]]] = defaultdict(list)
    category_counts: Counter[str] = Counter()
    list_path_counts: Counter[str] = Counter()
    for entry in entries:
        by_hash[entry["canonical_memory_hash"]].append(entry)
        by_semantic[entry["semantic_memory_group_hash"]].append(entry)
        category_counts[entry["category"]] += 1
        list_path_counts[entry["source_list_path"]] += 1

    duplicate_groups = [
        (memory_hash, group)
        for memory_hash, group in by_hash.items()
        if len({item["relative_path"] for item in group}) > 1 or len(group) > 1
    ]
    duplicate_groups.sort(key=lambda pair: len(pair[1]), reverse=True)

    semantic_groups = []
    for semantic_hash, group in by_semantic.items():
        canonical_count = len({item["canonical_memory_hash"] for item in group})
        if canonical_count > 1:
            semantic_groups.append((semantic_hash, group, canonical_count))
    semantic_groups.sort(key=lambda pair: (pair[2], len(pair[1])), reverse=True)

    exact_duplicate_entry_count = sum(len(group) - 1 for _, group in duplicate_groups)
    unique_entry_count = len(by_hash)
    candidate_count = len(entries)
    dedup_ratio = round(exact_duplicate_entry_count / candidate_count, 4) if candidate_count else 0.0
    distinct_case_or_episode_labels = {
        item["entry_label"]
        for item in entries
        if item["category"] in {"practice_case_episode", "tick_replay_event", "action_event"}
        and item["entry_label"] != "unlabeled"
    }

    return {
        "domain_bundle_id": f"{family}_domain_memory_bundle_20260607",
        "family": family,
        "source_shard_count": len(shards),
        "candidate_memory_entry_count": candidate_count,
        "unique_canonical_memory_entry_count": unique_entry_count,
        "exact_duplicate_entry_count": exact_duplicate_entry_count,
        "exact_duplicate_group_count": len(duplicate_groups),
        "semantic_near_duplicate_group_count": len(semantic_groups),
        "distinct_case_or_episode_label_estimate": len(distinct_case_or_episode_labels),
        "dedup_ratio": dedup_ratio,
        "category_counts": dict(category_counts.most_common()),
        "top_source_list_paths": dict(list_path_counts.most_common(12)),
        "import_recommendation": (
            "entry-dedup-required"
            if exact_duplicate_entry_count > 0
            else "no-exact-entry-duplicates-found-still-run-dedup-before-import"
        ),
        "runtime_memory_database_score_0_100": None,
        "runtime_maturity_level": "not-imported-not-tested",
        "exact_duplicate_samples": [
            {
                "canonical_memory_hash": memory_hash,
                "duplicate_count": len(group),
                "source_count": len({item["relative_path"] for item in group}),
                "sources": _limited_sources(group),
            }
            for memory_hash, group in duplicate_groups[:10]
        ],
        "semantic_near_duplicate_samples": [
            {
                "semantic_memory_group_hash": semantic_hash,
                "candidate_count": len(group),
                "canonical_variant_count": canonical_count,
                "sources": _limited_sources(group),
                "merge_policy": "review-only; keep distinct practice episodes unless confirmed as packaging duplicate",
            }
            for semantic_hash, group, canonical_count in semantic_groups[:10]
        ],
    }


def _build_dryrun(shards: list[dict[str, Any]], timestamp: str) -> dict[str, Any]:
    by_family: defaultdict[str, list[dict[str, Any]]] = defaultdict(list)
    entries_by_family: defaultdict[str, list[dict[str, Any]]] = defaultdict(list)
    failed_parse: list[str] = []

    for shard in shards:
        by_family[shard["family"]].append(shard)
        path = ROOT / shard["relative_path"]
        data = _safe_load_json(path)
        if data is None:
            failed_parse.append(shard["relative_path"])
            continue
        entries_by_family[shard["family"]].extend(_extract_entries(path, shard, data))

    family_reports = [
        _summarize_family(family, family_shards, entries_by_family.get(family, []))
        for family, family_shards in sorted(by_family.items())
    ]
    total_candidates = sum(report["candidate_memory_entry_count"] for report in family_reports)
    total_unique = sum(report["unique_canonical_memory_entry_count"] for report in family_reports)
    total_duplicates = sum(report["exact_duplicate_entry_count"] for report in family_reports)
    return {
        "schema_id": "gl_memory_entry_dedup_dryrun/v1",
        "protocol_version": PROTOCOL_VERSION,
        "generated_at_utc": timestamp,
        "dedup_protocol": DEDUP_PROTOCOL_REL,
        "runtime_import_performed": False,
        "runtime_maturity_scored": False,
        "source_shard_count": len(shards),
        "candidate_memory_entry_count": total_candidates,
        "unique_canonical_memory_entry_count": total_unique,
        "exact_duplicate_entry_count": total_duplicates,
        "dedup_ratio": round(total_duplicates / total_candidates, 4) if total_candidates else 0.0,
        "failed_parse_files": failed_parse,
        "family_reports": family_reports,
        "import_rule_summary": [
            "Import only one entry per canonical_memory_hash.",
            "Preserve all source paths and package lineage in the import receipt.",
            "Semantic near-duplicate groups are review cues, not automatic deletion.",
            "Distinct practice episodes should remain distinct memory entries after exact dedup.",
            "Runtime maturity score remains unavailable until these entries are imported into AP persistent vector memory DB and tested teacher-off.",
        ],
    }


def _write_manifest_md(manifest: dict[str, Any], manifest_json_name: str, dryrun_md_name: str) -> str:
    lines = [
        "# GL 领域记忆大包 Manifest 2026-06-07",
        "",
        "## 设计结论",
        "",
        "- 单个 JSON 仍然只是 `memory_shard_json`，不是正式技能成熟度主体。",
        "- 本 manifest 把同一领域的 memory shards 组成 `domain_memory_bundle` 候选。",
        "- 所有大包的目标导入位置都是 AP 持久化向量记忆数据库；导入前必须先跑条目级去重干跑。",
        "- 正式成熟度仍要等去重导入后，针对统一记忆库做 teacher-off / no-leakage 测试。",
        "",
        "## 大包清单",
        "",
        "| 领域大包 | shard 数 | 唯一文件 hash | 唯一包 hash | 最高证据 shard | 导入目标 |",
        "| --- | ---: | ---: | ---: | --- | --- |",
    ]
    for bundle in manifest["bundles"]:
        best = max(bundle["source_shards"], key=lambda item: item["package_evidence_score_0_100"])
        lines.append(
            "| {domain_bundle_id} | {source_shard_count} | {unique_file_sha256_count} | "
            "{unique_canonical_package_hash_count} | `{artifact}` ({score}) | {target} |".format(
                domain_bundle_id=bundle["domain_bundle_id"],
                source_shard_count=bundle["source_shard_count"],
                unique_file_sha256_count=bundle["unique_file_sha256_count"],
                unique_canonical_package_hash_count=bundle["unique_canonical_package_hash_count"],
                artifact=best["artifact_id"],
                score=best["package_evidence_score_0_100"],
                target=bundle["intended_import_target"],
            )
        )
    lines.extend(
        [
            "",
            "## 验收说明",
            "",
            "- 该文件不修改任何技能包，也不写入 AP 记忆库。",
            f"- JSON 明细见 `reports/{manifest_json_name}`。",
            f"- 条目级去重干跑见 `reports/{dryrun_md_name}`。",
        ]
    )
    return "\n".join(lines) + "\n"


def _write_dryrun_md(dryrun: dict[str, Any], dryrun_json_name: str) -> str:
    lines = [
        "# GL 记忆条目级去重 Dry-Run 报告 2026-06-07",
        "",
        "## 设计",
        "",
        "本轮把 JSON 记忆包拆成候选记忆条目，按 `canonical_memory_hash` 做精确去重干跑；按 `semantic_memory_group_hash` 只提示近似合并候选，不自动删除真实练习 episode。",
        "",
        "## 审查完善",
        "",
        "- 精确重复：同一条候选记忆被多个包携带，导入时只写一次，并保留全部来源路径。",
        "- 真实练习：同题型但参数、反馈、修订、延迟保持、用户输入不同的 episode 不能删掉。",
        "- 语义近似：只作为人工复核线索，不作为自动扣除熟练度或删除的依据。",
        "",
        "## 总览",
        "",
        f"- 扫描 source shards: `{dryrun['source_shard_count']}`",
        f"- 候选记忆条目: `{dryrun['candidate_memory_entry_count']}`",
        f"- 精确去重后唯一条目: `{dryrun['unique_canonical_memory_entry_count']}`",
        f"- 精确重复条目: `{dryrun['exact_duplicate_entry_count']}`",
        f"- 去重比例: `{dryrun['dedup_ratio']}`",
        f"- 真实导入已执行: `{dryrun['runtime_import_performed']}`",
        "",
        "## 分领域结果",
        "",
        "| 领域大包 | shard 数 | 候选条目 | 唯一条目 | 精确重复 | 语义近似组 | 建议 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for report in dryrun["family_reports"]:
        lines.append(
            "| {domain_bundle_id} | {source_shard_count} | {candidate_memory_entry_count} | "
            "{unique_canonical_memory_entry_count} | {exact_duplicate_entry_count} | "
            "{semantic_near_duplicate_group_count} | {import_recommendation} |".format(**report)
        )
    lines.extend(["", "## 高重复样例", ""])
    for report in sorted(dryrun["family_reports"], key=lambda item: item["exact_duplicate_entry_count"], reverse=True)[:8]:
        lines.append(f"### {report['domain_bundle_id']}")
        if not report["exact_duplicate_samples"]:
            lines.append("- 未发现跨来源精确重复样例。")
            continue
        for sample in report["exact_duplicate_samples"][:3]:
            first = sample["sources"][0] if sample["sources"] else {}
            lines.append(
                "- hash `{hash}` 重复 `{count}` 次，来源 `{source_count}` 个；示例 `{artifact}` / `{label}` / `{path}`".format(
                    hash=sample["canonical_memory_hash"][:16],
                    count=sample["duplicate_count"],
                    source_count=sample["source_count"],
                    artifact=first.get("artifact_id", ""),
                    label=first.get("entry_label", ""),
                    path=first.get("source_list_path", ""),
                )
            )
    lines.extend(
        [
            "",
            "## 验收测试",
            "",
            "- 本脚本只读 JSON，不调用 LLM/provider，不写 AP 记忆库。",
            "- 输出显示哪些条目会被精确去重，哪些只是语义近似复核候选。",
            "- 导入 AP 真实向量库前，必须用该报告生成 import receipt，并在导入后重跑 teacher-off 测试。",
            "",
            f"JSON 明细见 `reports/{dryrun_json_name}`。",
        ]
    )
    return "\n".join(lines) + "\n"


def _output_names(family_filter: set[str]) -> tuple[str, str, str, str]:
    if not family_filter:
        return MANIFEST_JSON, MANIFEST_MD, DRYRUN_JSON, DRYRUN_MD
    suffix = "_".join(sorted(re.sub(r"[^a-z0-9]+", "_", family) for family in family_filter))
    return (
        f"domain_memory_bundle_manifest_20260607_{suffix}.json",
        f"domain_memory_bundle_manifest_20260607_{suffix}.md",
        f"memory_entry_dedup_dryrun_20260607_{suffix}.json",
        f"memory_entry_dedup_dryrun_20260607_{suffix}.md",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build GL domain memory bundle manifest and entry-level dedup dry-run reports.")
    parser.add_argument(
        "--families",
        default="",
        help="Optional comma-separated family filter, for example: multimodalchinese,canvasskill",
    )
    args = parser.parse_args(argv)
    family_filter = {part.strip().lower() for part in args.families.split(",") if part.strip()}

    REPORTS.mkdir(parents=True, exist_ok=True)
    shards: list[dict[str, Any]] = []
    failed: list[str] = []
    inventory_items = _load_inventory_items()
    if inventory_items is not None:
        for item in inventory_items:
            if family_filter and item["family"] not in family_filter:
                continue
            shards.append(item)
    else:
        for path in _scan_paths():
            item = audit_file(path)
            if item is None:
                failed.append(str(path.relative_to(ROOT)).replace("\\", "/"))
                continue
            if family_filter and item["family"] not in family_filter:
                continue
            shards.append(item)

    timestamp = datetime.now(timezone.utc).isoformat()
    manifest = _build_manifest(shards, timestamp)
    manifest["failed_inventory_files"] = failed
    dryrun = _build_dryrun(shards, timestamp)
    dryrun["failed_inventory_files"] = failed

    manifest_json_name, manifest_md_name, dryrun_json_name, dryrun_md_name = _output_names(family_filter)
    manifest_json_path = REPORTS / manifest_json_name
    manifest_md_path = REPORTS / manifest_md_name
    dryrun_json_path = REPORTS / dryrun_json_name
    dryrun_md_path = REPORTS / dryrun_md_name

    manifest_json_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest_md_path.write_text(_write_manifest_md(manifest, manifest_json_name, dryrun_md_name), encoding="utf-8")
    dryrun_json_path.write_text(json.dumps(dryrun, ensure_ascii=False, indent=2), encoding="utf-8")
    dryrun_md_path.write_text(_write_dryrun_md(dryrun, dryrun_json_name), encoding="utf-8")

    print(
        "bundles={bundles} shards={shards} candidates={candidates} unique={unique} duplicates={duplicates}".format(
            bundles=manifest["bundle_count"],
            shards=len(shards),
            candidates=dryrun["candidate_memory_entry_count"],
            unique=dryrun["unique_canonical_memory_entry_count"],
            duplicates=dryrun["exact_duplicate_entry_count"],
        )
    )
    print(f"manifest={manifest_json_path}")
    print(f"dedup_dryrun={dryrun_json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
