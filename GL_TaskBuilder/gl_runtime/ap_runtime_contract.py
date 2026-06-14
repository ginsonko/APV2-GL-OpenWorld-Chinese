from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class APObservationPacket:
    observation_id: str
    source: str
    text: str = ""
    numeric_features: dict[str, float] = field(default_factory=dict)
    context_refs: list[str] = field(default_factory=list)
    allowed_channels: list[str] = field(default_factory=lambda: ["text", "numeric_feature", "event_ref"])
    forbidden_payloads: list[str] = field(default_factory=lambda: ["semantic_sensor_label", "answer_key", "hidden_solver_hint"])

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema_id": "gl_ap_observation_packet/v0",
            "observation_id": self.observation_id,
            "source": self.source,
            "text": self.text,
            "numeric_features": dict(self.numeric_features),
            "context_refs": list(self.context_refs),
            "allowed_channels": list(self.allowed_channels),
            "forbidden_payloads": list(self.forbidden_payloads),
        }


@dataclass(frozen=True)
class APTickRunRequest:
    request_id: str
    max_ticks: int
    observation: APObservationPacket
    imported_skill_ids: list[str] = field(default_factory=list)
    low_grasp_threshold: float = 0.35

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema_id": "gl_ap_tick_run_request/v0",
            "request_id": self.request_id,
            "max_ticks": self.max_ticks,
            "observation": self.observation.as_dict(),
            "imported_skill_ids": list(self.imported_skill_ids),
            "low_grasp_threshold": self.low_grasp_threshold,
        }


@dataclass(frozen=True)
class APCommitPacket:
    commit_id: str
    request_id: str
    intent: str
    grasp_score: float
    text_draft: str
    requested_action_id: str | None = None
    needs_fairy_help: bool = False
    tick_count: int = 0
    audit_refs: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema_id": "gl_ap_commit_packet/v0",
            "commit_id": self.commit_id,
            "request_id": self.request_id,
            "intent": self.intent,
            "grasp_score": self.grasp_score,
            "text_draft": self.text_draft,
            "requested_action_id": self.requested_action_id,
            "needs_fairy_help": self.needs_fairy_help,
            "tick_count": self.tick_count,
            "audit_refs": list(self.audit_refs),
        }


class DeterministicAPRuntimeContractDemo:
    """Local AP adapter contract demo.

    This is not the real AP runtime. It produces deterministic packets so the
    product protocol can be tested before wiring live AP ticks.
    """

    def run(self, request: APTickRunRequest) -> dict[str, Any]:
        text = request.observation.text.lower()
        known_math = "math" in text or "add" in text or "加" in request.observation.text
        has_skills = bool(request.imported_skill_ids)
        grasp = 0.72 if known_math and has_skills else 0.22
        needs_help = grasp < request.low_grasp_threshold
        requested_action = "action::skill.math.vertical_add.v1" if known_math and has_skills else None
        commit = APCommitPacket(
            commit_id=f"ap-commit-{request.request_id}",
            request_id=request.request_id,
            intent="use_imported_skill" if requested_action else "ask_fairy_help",
            grasp_score=grasp,
            text_draft="I can try the imported vertical-add skill." if requested_action else "I am not sure; request Fairy help.",
            requested_action_id=requested_action,
            needs_fairy_help=needs_help,
            tick_count=min(request.max_ticks, 8),
            audit_refs=[request.observation.observation_id],
        )
        return {
            "schema_id": "gl_ap_runtime_contract_demo_result/v0",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "used_real_ap_runtime": False,
            "used_live_llm": False,
            "request": request.as_dict(),
            "commit": commit.as_dict(),
            "not_claiming": [
                "not real AP runtime execution",
                "not AP-Core proof",
                "not live LLM integration",
            ],
        }

