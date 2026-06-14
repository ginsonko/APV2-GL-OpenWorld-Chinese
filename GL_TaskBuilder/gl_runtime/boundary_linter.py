from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class BoundaryFinding:
    path: str
    severity: str
    pattern: str
    line_number: int
    excerpt: str
    recommendation: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "severity": self.severity,
            "pattern": self.pattern,
            "line_number": self.line_number,
            "excerpt": self.excerpt,
            "recommendation": self.recommendation,
        }


class GLBoundaryLinter:
    """Text linter for GL/AP-Core boundary claims in reports and packages."""

    HIGH_RISK_PATTERNS = [
        ("pure AP proof", "GL report should not claim pure AP proof unless it is in AP_Core_Proof and explicitly audited."),
        ("AP-Core proof", "Check whether this file is a GL engineering report or an AP-Core proof report."),
        ("complete elementary math", "Avoid claiming complete elementary math from GL demos."),
        ("real desktop control is solved", "Current desktop packages are dry-run unless a live-control audit exists."),
        ("open-world screen understanding is solved", "Current VisualText/DesktopText packages are synthetic/screenshot-like unless sensor audit exists."),
    ]
    MEDIUM_RISK_PATTERNS = [
        ("not AP-Core proof", "Boundary disclaimer is present; verify it remains clear."),
        ("not live desktop control", "Boundary disclaimer is present; verify it remains clear."),
        ("not live LLM", "Boundary disclaimer is present; verify it remains clear."),
        ("not hidden solver", "Boundary disclaimer is present; verify it remains clear."),
    ]

    def __init__(self, root: Path | None = None) -> None:
        self.root = root or ROOT

    def lint_paths(self, paths: list[str | Path]) -> dict[str, Any]:
        findings: list[BoundaryFinding] = []
        scanned = 0
        for path_like in paths:
            path = self._resolve(path_like)
            if not path.exists() or path.is_dir():
                continue
            scanned += 1
            findings.extend(self._lint_file(path))
        high = [row for row in findings if row.severity == "high"]
        medium = [row for row in findings if row.severity == "medium"]
        return {
            "schema_id": "gl_boundary_lint_report/v0",
            "scanned_file_count": scanned,
            "finding_count": len(findings),
            "high_risk_count": len(high),
            "medium_note_count": len(medium),
            "passed": len(high) == 0,
            "findings": [row.as_dict() for row in findings],
            "not_claiming": [
                "linter findings are review hints, not automatic proof",
                "linter does not rewrite reports",
            ],
        }

    def lint_default_scope(self) -> dict[str, Any]:
        paths = [
            "README.md",
            "EXPERIMENT_INDEX.md",
            "docs/GL_MinRuntime0_Design_20260603.md",
            "docs/GL_MinRuntime1_2_LocalFoundation_Design_20260603.md",
            "docs/GL_StrongestNurturingSystem_FeasibilityPlan_20260603.md",
            "docs/ColdSave_GL_StrongestNurturingSystem_PlanningReport_20260603.md",
            "docs/GL_ProductKernel0_Design_20260603.md",
            "docs/ColdSave_GL_ProductKernel0_LandingReport_20260603.md",
            "docs/GL_ProductKernel1_AdapterContracts_Design_20260604.md",
            "docs/ColdSave_GL_ProductKernel1_AdapterContracts_LandingReport_20260604.md",
            "docs/GL_ProductKernel2_DefaultAssetCatalog_Design_20260604.md",
            "docs/ColdSave_GL_ProductKernel2_DefaultAssetCatalog_LandingReport_20260604.md",
            "docs/GL_ProductKernel3_GameSkeleton_Design_20260604.md",
            "docs/ColdSave_GL_ProductKernel3_GameSkeleton_LandingReport_20260604.md",
            "docs/ColdSave_GL_MinRuntime0_LandingReport_20260603.md",
            "docs/ColdSave_GL_MinRuntime1_2_LocalFoundation_LandingReport_20260603.md",
            "outputs/GL_MinRuntime0_Demo_20260603.md",
            "outputs/gl_minruntime0_demo_20260603.json",
            "outputs/gl_minruntime2_orchestration_demo_20260603.json",
        ]
        return self.lint_paths(paths)

    def _lint_file(self, path: Path) -> list[BoundaryFinding]:
        text = path.read_text(encoding="utf-8", errors="ignore")
        findings: list[BoundaryFinding] = []
        skipped_json_field_depth: int | None = None
        for line_number, line in enumerate(text.splitlines(), start=1):
            lowered = line.lower()
            stripped = lowered.strip()
            if skipped_json_field_depth is not None:
                skipped_json_field_depth += stripped.count("[") - stripped.count("]")
                if skipped_json_field_depth <= 0:
                    skipped_json_field_depth = None
                continue
            if any(f'"{field}"' in stripped for field in ("forbidden_claims", "forbidden_tools", "not_claiming")):
                if "[" in stripped and "]" not in stripped:
                    skipped_json_field_depth = stripped.count("[") - stripped.count("]")
                continue
            for pattern, recommendation in self.HIGH_RISK_PATTERNS:
                if pattern.lower() in lowered and not self._is_disclaimer_line(lowered):
                    findings.append(self._finding(path, "high", pattern, line_number, line, recommendation))
            for pattern, recommendation in self.MEDIUM_RISK_PATTERNS:
                if pattern.lower() in lowered:
                    findings.append(self._finding(path, "medium", pattern, line_number, line, recommendation))
        return findings

    def _is_disclaimer_line(self, lowered: str) -> bool:
        return (
            "not " in lowered
            or "不是" in lowered
            or "不能宣称" in lowered
            or "forbidden" in lowered
            or "not_claiming" in lowered
            or "forbidden_claims" in lowered
            or "forbidden_tools" in lowered
            or "could confuse" in lowered
            or "boundary linter" in lowered
            or "linter" in lowered
            or "review hint" in lowered
            or "禁用" in lowered
            or "禁止" in lowered
        )

    def _finding(self, path: Path, severity: str, pattern: str, line_number: int, line: str, recommendation: str) -> BoundaryFinding:
        rel = path.relative_to(self.root).as_posix() if path.is_relative_to(self.root) else str(path)
        return BoundaryFinding(
            path=rel,
            severity=severity,
            pattern=pattern,
            line_number=line_number,
            excerpt=line.strip()[:240],
            recommendation=recommendation,
        )

    def _resolve(self, path: str | Path) -> Path:
        candidate = Path(path)
        if not candidate.is_absolute():
            candidate = self.root / candidate
        return candidate.resolve()


def write_lint_report(report: dict[str, Any], output_path: str | Path) -> dict[str, Any]:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path), "passed": bool(report.get("passed")), "finding_count": int(report.get("finding_count", 0) or 0)}
