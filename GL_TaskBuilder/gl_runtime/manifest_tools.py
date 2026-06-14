from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def canonical_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    """Return a stable subset of a GL action manifest for diffing."""

    actions = {
        str(row.get("action_id")): {
            "action_id": str(row.get("action_id")),
            "title": row.get("title"),
            "route": row.get("route"),
            "action_kind": row.get("action_kind"),
            "status": row.get("status"),
            "dependencies": sorted(str(dep) for dep in row.get("dependencies", []) or []),
            "package_refs": sorted(str(ref) for ref in row.get("package_refs", []) or []),
            "evidence_refs": sorted(str(ref) for ref in row.get("evidence_refs", []) or []),
            "forbidden_claims": sorted(str(ref) for ref in row.get("forbidden_claims", []) or []),
            "forbidden_tools": sorted(str(ref) for ref in row.get("forbidden_tools", []) or []),
        }
        for row in manifest.get("actions", []) or []
        if row.get("action_id")
    }
    packages = {
        str(row.get("package_id")): {
            "package_id": str(row.get("package_id")),
            "route": row.get("route"),
            "schema_id": row.get("schema_id"),
            "policy": row.get("policy"),
            "sha256": row.get("sha256"),
            "source_report": row.get("source_report"),
        }
        for row in manifest.get("packages", []) or []
        if row.get("package_id")
    }
    return {"actions": actions, "packages": packages}


def diff_manifests(previous: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    prev = canonical_manifest(previous)
    cur = canonical_manifest(current)
    action_diff = _diff_mapping(prev["actions"], cur["actions"])
    package_diff = _diff_mapping(prev["packages"], cur["packages"])
    return {
        "schema_id": "gl_manifest_diff/v0",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "actions": action_diff,
        "packages": package_diff,
        "summary": {
            "actions_added": len(action_diff["added"]),
            "actions_removed": len(action_diff["removed"]),
            "actions_changed": len(action_diff["changed"]),
            "packages_added": len(package_diff["added"]),
            "packages_removed": len(package_diff["removed"]),
            "packages_changed": len(package_diff["changed"]),
            "has_changes": any(
                [
                    action_diff["added"],
                    action_diff["removed"],
                    action_diff["changed"],
                    package_diff["added"],
                    package_diff["removed"],
                    package_diff["changed"],
                ]
            ),
        },
    }


def save_manifest_snapshot(manifest: dict[str, Any], snapshot_path: str | Path) -> dict[str, Any]:
    path = Path(snapshot_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_id": "gl_action_registry_manifest_snapshot/v0",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "canonical": canonical_manifest(manifest),
        "raw_manifest": manifest,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path), "action_count": len(payload["canonical"]["actions"]), "package_count": len(payload["canonical"]["packages"])}


def write_changelog(diff: dict[str, Any], output_path: str | Path) -> dict[str, Any]:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# GL Action Registry Changelog", "", f"created_at: {diff.get('created_at', '')}", "", "## Summary", ""]
    for key, value in diff.get("summary", {}).items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## Actions", ""])
    _append_diff_lines(lines, diff.get("actions", {}))
    lines.extend(["", "## Packages", ""])
    _append_diff_lines(lines, diff.get("packages", {}))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"path": str(path), "has_changes": bool(diff.get("summary", {}).get("has_changes"))}


def _diff_mapping(previous: dict[str, dict[str, Any]], current: dict[str, dict[str, Any]]) -> dict[str, Any]:
    prev_keys = set(previous)
    cur_keys = set(current)
    added = sorted(cur_keys - prev_keys)
    removed = sorted(prev_keys - cur_keys)
    changed: list[dict[str, Any]] = []
    for key in sorted(prev_keys & cur_keys):
        before = previous[key]
        after = current[key]
        field_changes = {
            field: {"before": before.get(field), "after": after.get(field)}
            for field in sorted(set(before) | set(after))
            if before.get(field) != after.get(field)
        }
        if field_changes:
            changed.append({"id": key, "fields": field_changes})
    return {"added": added, "removed": removed, "changed": changed}


def _append_diff_lines(lines: list[str], diff: dict[str, Any]) -> None:
    for label in ("added", "removed"):
        rows = diff.get(label, []) or []
        lines.append(f"### {label}")
        if rows:
            lines.extend(f"- {row}" for row in rows)
        else:
            lines.append("- none")
        lines.append("")
    lines.append("### changed")
    changed = diff.get("changed", []) or []
    if not changed:
        lines.append("- none")
        return
    for row in changed:
        fields = ", ".join(sorted(row.get("fields", {}).keys()))
        lines.append(f"- {row.get('id')}: {fields}")
