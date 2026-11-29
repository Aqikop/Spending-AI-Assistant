"""DecisionEngine protocol."""

from __future__ import annotations

from typing import Protocol

from app.domain.models import Decision, EvidenceBundle


class DecisionEngine(Protocol):
    def decide(self, session_id: str, bundle: EvidenceBundle) -> Decision:
        """The only AI interface. Raises AIUnavailableError or AIRequiredError."""
        ...
