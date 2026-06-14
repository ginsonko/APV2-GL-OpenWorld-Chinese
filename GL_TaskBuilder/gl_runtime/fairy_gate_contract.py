from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class FairyGateRequest:
    request_id: str
    user_text: str
    ap_commit: dict[str, Any]
    policy_context: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema_id": "gl_fairy_gate_request/v0",
            "request_id": self.request_id,
            "user_text": self.user_text,
            "ap_commit": dict(self.ap_commit),
            "policy_context": dict(self.policy_context),
        }


class DeterministicFairyGateContractDemo:
    """Local Fairy gate contract demo.

    It simulates gate decisions without calling an LLM. The goal is to test the
    shape of AP commit -> Fairy decision -> event/audit before live providers.
    """

    def decide(self, request: FairyGateRequest) -> dict[str, Any]:
        commit = request.ap_commit
        needs_help = bool(commit.get("needs_fairy_help"))
        requested_action_id = commit.get("requested_action_id")
        if needs_help:
            decision_type = "teach_or_translate"
            user_visible_text = "Fairy would help explain or teach this skill later."
            reward_signal = "neutral"
        elif requested_action_id:
            decision_type = "allow_action"
            user_visible_text = "Fairy allows AP to use the imported skill."
            reward_signal = "reward"
        else:
            decision_type = "observe_only"
            user_visible_text = "Fairy keeps observing."
            reward_signal = "neutral"
        return {
            "schema_id": "gl_fairy_gate_decision/v0",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "request": request.as_dict(),
            "decision_type": decision_type,
            "allowed_action_id": requested_action_id if decision_type == "allow_action" else None,
            "reward_signal": reward_signal,
            "user_visible_text": user_visible_text,
            "fairy_generated": True,
            "used_live_llm": False,
            "can_issue_education_intervention": needs_help,
            "not_claiming": [
                "not live LLM integration",
                "not final Fairy persona implementation",
                "not autonomous desktop control",
            ],
        }

