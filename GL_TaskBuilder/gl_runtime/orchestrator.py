from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .action_registry import GLActionRegistry
from .dependency_resolver import GLDependencyResolver


@dataclass(frozen=True)
class OrchestrationStep:
    step_id: str
    action_id: str
    payload: dict[str, Any]
    trace_mode: str = "compressed"


class GLLocalOrchestrator:
    """A tiny no-LLM orchestrator for local action sequencing."""

    def __init__(self, registry: GLActionRegistry) -> None:
        self.registry = registry
        self.resolver = GLDependencyResolver(registry)

    def run_plan(self, *, plan_id: str, steps: list[OrchestrationStep]) -> dict[str, Any]:
        dependency_audit = self.resolver.audit()
        step_results: list[dict[str, Any]] = []
        for index, step in enumerate(steps):
            chain = self.resolver.dependency_chain(step.action_id)
            result = self.registry.execute(step.action_id, step.payload, trace_mode=step.trace_mode)
            step_results.append(
                {
                    "step_index": index,
                    "step_id": step.step_id,
                    "action_id": step.action_id,
                    "dependency_chain": chain,
                    "execution_result": result,
                }
            )
        return {
            "schema_id": "gl_local_orchestration_result/v0",
            "plan_id": plan_id,
            "route": "GL_TaskBuilder",
            "not_ap_core_proof": True,
            "used_live_llm": False,
            "used_live_desktop_control": False,
            "used_external_solver": False,
            "dependency_audit": dependency_audit.as_dict(),
            "step_results": step_results,
            "summary": {
                "step_count": len(step_results),
                "dependency_audit_passed": dependency_audit.passed,
                "abstain_count": sum(1 for row in step_results if row["execution_result"]["abstained"]),
                "all_steps_no_live_llm": all(not row["execution_result"]["used_live_llm"] for row in step_results),
                "all_steps_no_live_desktop_control": all(not row["execution_result"]["used_live_desktop_control"] for row in step_results),
                "all_steps_no_external_solver": all(not row["execution_result"]["used_external_solver"] for row in step_results),
            },
            "allowed_claims": [
                "GL can run a local multi-action plan with dependency/evidence traces.",
                "The orchestrator sequences already registered local actions without live LLM or live desktop control.",
            ],
            "forbidden_claims": [
                "This is autonomous planning.",
                "This proves AP-Core abilities.",
                "This controls a real desktop or solves new math.",
            ],
        }
