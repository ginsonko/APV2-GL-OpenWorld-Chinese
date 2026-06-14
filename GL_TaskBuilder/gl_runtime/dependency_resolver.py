from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .action_registry import GLActionEntry, GLActionRegistry


@dataclass(frozen=True)
class DependencyAudit:
    missing_dependencies: list[dict[str, str]]
    external_dependencies: list[dict[str, str]]
    resolved_edges: list[dict[str, str]]
    cycle_paths: list[list[str]]

    @property
    def passed(self) -> bool:
        return not self.missing_dependencies and not self.cycle_paths

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema_id": "gl_dependency_audit/v0",
            "passed": self.passed,
            "missing_dependencies": list(self.missing_dependencies),
            "external_dependencies": list(self.external_dependencies),
            "resolved_edges": list(self.resolved_edges),
            "cycle_paths": [list(path) for path in self.cycle_paths],
        }


class GLDependencyResolver:
    """Resolve local GL action dependencies without executing actions."""

    def __init__(self, registry: GLActionRegistry) -> None:
        self.registry = registry
        self.actions = {entry.action_id: entry for entry in registry.list_actions()}
        self.aliases = self._build_aliases(registry.list_actions())

    def audit(self) -> DependencyAudit:
        missing: list[dict[str, str]] = []
        external: list[dict[str, str]] = []
        edges: list[dict[str, str]] = []
        graph: dict[str, list[str]] = {action_id: [] for action_id in self.actions}

        for entry in self.actions.values():
            for dep in entry.dependencies:
                dep_text = str(dep or "")
                if self._is_external_dependency(dep_text):
                    external.append({"action_id": entry.action_id, "dependency": dep_text, "reason": "declared conceptual/external GL dependency"})
                    continue
                target = self.resolve_dependency(dep_text)
                if target is None:
                    missing.append({"action_id": entry.action_id, "dependency": dep_text, "reason": "not found in local action registry or alias map"})
                    continue
                graph[entry.action_id].append(target.action_id)
                edges.append({"from": entry.action_id, "to": target.action_id, "raw_dependency": dep_text})

        return DependencyAudit(
            missing_dependencies=missing,
            external_dependencies=external,
            resolved_edges=edges,
            cycle_paths=self._find_cycles(graph),
        )

    def resolve_dependency(self, dependency: str) -> GLActionEntry | None:
        dep = str(dependency or "").strip()
        if not dep:
            return None
        action_id = self.aliases.get(dep)
        if action_id is None:
            return None
        return self.actions.get(action_id)

    def dependency_chain(self, action_id: str) -> dict[str, Any]:
        if action_id not in self.actions:
            raise KeyError(f"unknown action: {action_id}")
        seen: set[str] = set()
        ordered: list[str] = []
        external: list[str] = []
        missing: list[str] = []

        def visit(current: str) -> None:
            if current in seen:
                return
            seen.add(current)
            for dep in self.actions[current].dependencies:
                dep_text = str(dep or "")
                if self._is_external_dependency(dep_text):
                    external.append(dep_text)
                    continue
                resolved = self.resolve_dependency(dep_text)
                if resolved is None:
                    missing.append(dep_text)
                    continue
                visit(resolved.action_id)
            ordered.append(current)

        visit(action_id)
        return {
            "schema_id": "gl_dependency_chain/v0",
            "action_id": action_id,
            "ordered_action_ids": ordered,
            "external_dependencies": sorted(set(external)),
            "missing_dependencies": sorted(set(missing)),
        }

    def _build_aliases(self, entries: list[GLActionEntry]) -> dict[str, str]:
        aliases: dict[str, str] = {}
        for entry in entries:
            aliases[entry.action_id] = entry.action_id
            if entry.action_id.startswith("action::"):
                aliases[entry.action_id.removeprefix("action::")] = entry.action_id
            if entry.action_id.startswith("action::skill."):
                aliases[entry.action_id.removeprefix("action::")] = entry.action_id
        return aliases

    def _is_external_dependency(self, dependency: str) -> bool:
        dep = dependency.strip()
        return dep.startswith("GL::") or dep.startswith("external::") or dep.startswith("tool::")

    def _find_cycles(self, graph: dict[str, list[str]]) -> list[list[str]]:
        cycles: list[list[str]] = []
        visiting: set[str] = set()
        visited: set[str] = set()
        stack: list[str] = []

        def dfs(node: str) -> None:
            if node in visiting:
                if node in stack:
                    cycles.append(stack[stack.index(node) :] + [node])
                return
            if node in visited:
                return
            visiting.add(node)
            stack.append(node)
            for target in graph.get(node, []):
                dfs(target)
            stack.pop()
            visiting.remove(node)
            visited.add(node)

        for node in sorted(graph):
            dfs(node)
        unique: list[list[str]] = []
        seen_keys: set[tuple[str, ...]] = set()
        for cycle in cycles:
            key = tuple(cycle)
            if key not in seen_keys:
                seen_keys.add(key)
                unique.append(cycle)
        return unique
