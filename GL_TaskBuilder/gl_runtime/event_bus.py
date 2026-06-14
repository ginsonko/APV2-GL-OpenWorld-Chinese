from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class GLProductEvent:
    event_id: str
    sequence: int
    event_type: str
    actor: str
    payload: dict[str, Any] = field(default_factory=dict)
    refs: list[str] = field(default_factory=list)
    boundary_flags: dict[str, Any] = field(default_factory=dict)
    created_at: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema_id": "gl_product_event/v0",
            "event_id": self.event_id,
            "sequence": self.sequence,
            "event_type": self.event_type,
            "actor": self.actor,
            "created_at": self.created_at,
            "payload": dict(self.payload),
            "refs": list(self.refs),
            "boundary_flags": dict(self.boundary_flags),
        }


class GLProductEventBus:
    """Append-only JSONL event bus for the GL product kernel.

    The product runtime should append to this log. The demo runner may create a
    fresh artifact file for reproducibility before instantiating the bus.
    """

    def __init__(self, log_path: str | Path | None = None) -> None:
        self.log_path = Path(log_path) if log_path is not None else None
        self._events: list[GLProductEvent] = []
        if self.log_path is not None:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            if self.log_path.exists():
                self._events = [self._event_from_dict(row) for row in self.replay_file(self.log_path)]

    def emit(
        self,
        *,
        event_type: str,
        actor: str,
        payload: dict[str, Any] | None = None,
        refs: list[str] | None = None,
        boundary_flags: dict[str, Any] | None = None,
    ) -> GLProductEvent:
        sequence = len(self._events) + 1
        event = GLProductEvent(
            event_id=f"gl-product-event-{sequence:06d}",
            sequence=sequence,
            event_type=event_type,
            actor=actor,
            created_at=datetime.now(timezone.utc).isoformat(),
            payload=dict(payload or {}),
            refs=list(refs or []),
            boundary_flags=dict(boundary_flags or {}),
        )
        self._events.append(event)
        if self.log_path is not None:
            with self.log_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(event.as_dict(), ensure_ascii=False, sort_keys=True) + "\n")
        return event

    def events(self) -> list[dict[str, Any]]:
        return [event.as_dict() for event in self._events]

    def summary(self) -> dict[str, Any]:
        counts: dict[str, int] = {}
        actors: dict[str, int] = {}
        for event in self._events:
            counts[event.event_type] = counts.get(event.event_type, 0) + 1
            actors[event.actor] = actors.get(event.actor, 0) + 1
        return {
            "schema_id": "gl_product_event_summary/v0",
            "event_count": len(self._events),
            "event_type_counts": dict(sorted(counts.items())),
            "actor_counts": dict(sorted(actors.items())),
            "append_only_log_path": str(self.log_path) if self.log_path is not None else None,
        }

    @staticmethod
    def replay_file(log_path: str | Path) -> list[dict[str, Any]]:
        path = Path(log_path)
        if not path.exists():
            return []
        rows: list[dict[str, Any]] = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
        return rows

    @staticmethod
    def _event_from_dict(payload: dict[str, Any]) -> GLProductEvent:
        return GLProductEvent(
            event_id=str(payload["event_id"]),
            sequence=int(payload["sequence"]),
            event_type=str(payload["event_type"]),
            actor=str(payload["actor"]),
            created_at=str(payload.get("created_at") or ""),
            payload=dict(payload.get("payload") or {}),
            refs=list(payload.get("refs") or []),
            boundary_flags=dict(payload.get("boundary_flags") or {}),
        )

