from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class SkillPackageRef:
    package_id: str
    route: str
    package_path: str
    schema_id: str
    policy: str
    sha256: str
    summary: dict[str, Any]
    source_report: str | None = None

    def as_trace(self) -> dict[str, Any]:
        return {
            "package_id": self.package_id,
            "route": self.route,
            "package_path": self.package_path,
            "schema_id": self.schema_id,
            "policy": self.policy,
            "sha256": self.sha256,
            "summary": dict(self.summary),
            "source_report": self.source_report,
        }


class SkillPackageManager:
    """Local GL package index for already generated AP/GL skill evidence.

    It only indexes package metadata and hashes. It does not execute solvers,
    rewrite packages, or infer new skills from package content.
    """

    def __init__(self, root: Path | None = None) -> None:
        self.root = root or ROOT
        self._packages: dict[str, SkillPackageRef] = {}

    def register_json_package(
        self,
        *,
        package_id: str,
        route: str,
        package_path: str | Path,
        source_report: str | None = None,
    ) -> SkillPackageRef:
        path = self._resolve(package_path)
        payload = json.loads(path.read_text(encoding="utf-8"))
        ref = SkillPackageRef(
            package_id=package_id,
            route=route,
            package_path=str(path.relative_to(self.root).as_posix() if path.is_relative_to(self.root) else path),
            schema_id=str(payload.get("schema_id") or ""),
            policy=str(payload.get("policy") or payload.get("schema_id") or ""),
            sha256=_sha256(path),
            summary=self._summarize_payload(payload),
            source_report=source_report,
        )
        self._packages[package_id] = ref
        return ref

    def get(self, package_id: str) -> SkillPackageRef:
        if package_id not in self._packages:
            raise KeyError(f"unknown skill package: {package_id}")
        return self._packages[package_id]

    def list_packages(self) -> list[SkillPackageRef]:
        return [self._packages[key] for key in sorted(self._packages)]

    def _resolve(self, path: str | Path) -> Path:
        candidate = Path(path)
        if not candidate.is_absolute():
            candidate = self.root / candidate
        return candidate.resolve()

    def _summarize_payload(self, payload: dict[str, Any]) -> dict[str, Any]:
        summary: dict[str, Any] = {}
        if "artifact_id" in payload:
            summary["artifact_id"] = payload.get("artifact_id")
        if "display_title" in payload:
            summary["display_title"] = payload.get("display_title")
        if "mastery_summary" in payload:
            mastery = payload.get("mastery_summary")
            summary["mastery_summary_keys"] = sorted(mastery.keys()) if isinstance(mastery, dict) else []
        event_counts = {
            key: len(value)
            for key, value in payload.items()
            if isinstance(value, list) and (key.endswith("_events") or "event" in key)
        }
        if event_counts:
            summary["event_counts"] = dict(sorted(event_counts.items())[:24])
            summary["total_indexed_events"] = sum(event_counts.values())
        source_packages = payload.get("source_packages")
        if isinstance(source_packages, dict):
            summary["source_package_keys"] = sorted(source_packages.keys())
        return summary


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def build_default_skill_package_manager(root: Path | None = None) -> SkillPackageManager:
    manager = SkillPackageManager(root=root)
    manager.register_json_package(
        package_id="gl.math24b.strict_vertical_word_problem.v24b",
        route="GL_TaskBuilder",
        package_path="experiments/math24b_strict_vertical_word_problem_audit/math24b_skill_experience_package_v24b.json",
        source_report="experiments/math24b_strict_vertical_word_problem_audit/APV21_Math24b_strict_vertical_word_problem_audit.md",
    )
    manager.register_json_package(
        package_id="gl.desktoptext14.long_screenshot_dryrun.v14",
        route="GL_TaskBuilder",
        package_path="experiments/desktoptext14_long_screenshot_like_dryrun_retention/desktoptext14_skill_experience_package_v14.json",
        source_report="experiments/desktoptext14_long_screenshot_like_dryrun_retention/APV21_DesktopText14_long_screenshot_like_dryrun_retention.md",
    )
    return manager
