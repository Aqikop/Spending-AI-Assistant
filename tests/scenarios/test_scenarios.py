"""Clear, weak, conflicting, cold start. Must pass in replay mode.

The AI step is a fake with a hand-written answer, so these tests check the guard and the
service, not the model. Every answer is confident: the three that are not clear must still
come out unclassified because the crowd data says so.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.config import Settings
from app.domain.categories import Category, allowed_categories
from app.domain.models import (
    AmountFeatures,
    Decision,
    EvidenceBundle,
    PipelineContext,
    TimeFeatures,
    TransactionBlock,
)
from app.domain.states import Confidence, Source, State
from app.pipeline.chain import Handler
from app.pipeline.guard import GuardHandler
from app.repositories.crowd import CrowdRepo
from app.repositories.memory import MemoryRepo
from app.repositories.meta import MetaRepo
from app.repositories.scenarios import ScenarioRepo
from app.repositories.sessions import SessionRepo
from app.repositories.transactions import TransactionRepo
from app.repositories.users import UserRepo
from app.services.labeling_service import LabelingService


class FakeAI:
    """Stands in for the evidence and decision handlers: fills bundle and decision, no result."""

    def __init__(self, category: Category, score: float) -> None:
        self._category, self._score = category, score

    def handle(self, ctx: PipelineContext) -> PipelineContext:
        t = ctx.transaction
        ctx.bundle = EvidenceBundle(
            transaction=TransactionBlock(
                transaction_id=t.transaction_id, amount=t.amount, channel=t.channel,
                receiver_display_name=t.receiver.display_name, transfer_message_clean="",
                receiver_id=t.receiver.receiver_id),
            time_features=TimeFeatures(hour=12, weekday="Wednesday", is_meal_window=True),
            amount_features=AmountFeatures(),
            allowed_categories=allowed_categories(),
        )
        ctx.decision = Decision(
            transaction_id=t.transaction_id, category=self._category,
            confidence_score=self._score)
        return ctx


def service(db: Path, ai: Handler) -> LabelingService:
    crowd = CrowdRepo(db)
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    guard = GuardHandler(crowd, settings)
    SessionRepo(db).ensure("s")
    return LabelingService(
        [ai, guard], TransactionRepo(db), MemoryRepo(db), crowd, UserRepo(db),
        SessionRepo(db), ScenarioRepo(db), MetaRepo(db), settings)


@pytest.mark.parametrize("scenario_id, score, state, category, confidence", [
    ("clear", 0.92, State.AUTO_LABELED, Category.FOOD_DRINK, Confidence.HIGH),
    ("weak", 0.85, State.UNCLASSIFIED, None, Confidence.LOW),
    ("conflicting", 0.88, State.UNCLASSIFIED, None, Confidence.LOW),
    ("cold_start", 0.90, State.UNCLASSIFIED, None, Confidence.LOW),
])
def test_scenario_outcome(
    db: Path, scenario_id: str, score: float, state: State,
    category: Category | None, confidence: Confidence,
) -> None:
    svc = service(db, FakeAI(Category.FOOD_DRINK, score))
    out = svc.run_scenario("s", scenario_id)

    assert (out.state, out.category, out.source) == (state, category, Source.AI)
    assert out.decision is not None and out.decision.confidence is confidence
    stored = svc.get_transaction_detail("s", out.transaction.transaction_id)
    assert stored.labeled == out and stored.bundle is not None  # the side panel has its evidence
