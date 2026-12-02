"""ReplayEngine: recorded answers for the 4 seeded scenarios, keyed by receiver_id.

Keyed by receiver_id, not transaction_id: LabelingService.run_scenario mints a fresh
transaction_id on every click (f"{txn.transaction_id}_{uuid4().hex[:8]}"), but the
scenario's receiver_id is stable. receiver_id always comes from the bundle (code side),
never from AI-facing text - same rule the tool and the guard already follow.
"""

from __future__ import annotations

from pathlib import Path

from app.domain.errors import AIRequiredError
from app.domain.models import Decision, EvidenceBundle


class ReplayEngine:
    """fixtures_path/<receiver_id>.json, written once by scripts/prewarm.py.
    Anything not recorded raises AIRequiredError - replay mode never guesses."""

    def __init__(self, fixtures_path: Path) -> None:
        self._dir = fixtures_path

    def decide(self, session_id: str, bundle: EvidenceBundle) -> Decision:
        receiver_id = bundle.transaction.receiver_id
        path = self._dir / f"{receiver_id}.json"

        if Path(receiver_id).name != receiver_id or "\\" in receiver_id:
            raise AIRequiredError(f"no recorded AI answer for receiver {receiver_id!r}")
        path = self._dir / f"{receiver_id}.json"
        
        if not path.is_file():
            raise AIRequiredError(
                f"no recorded AI answer for receiver {receiver_id!r}; "
                "run scripts/prewarm.py or use RUN_MODE=live"
            )
        decision = Decision.model_validate_json(path.read_text(encoding="utf-8"))
        # The recorded file has the original scenario transaction_id; this run's is fresh.
        return decision.model_copy(update={"transaction_id": bundle.transaction.transaction_id})