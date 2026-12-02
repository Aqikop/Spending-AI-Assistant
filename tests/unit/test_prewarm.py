"""prewarm_scenarios writes one decision file per scenario receiver, loadable by ReplayEngine."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.config import get_settings
from app.domain.categories import Category
from app.domain.models import (
    AmountFeatures,
    Decision,
    EvidenceBundle,
    TimeFeatures,
    TransactionBlock,
)
from app.engines.replay import ReplayEngine
from scripts import prewarm


class FakeLiveEngine:
    def __init__(self, *args: object, **kwargs: object) -> None:
        pass

    def decide(self, session_id: str, bundle: EvidenceBundle) -> Decision:
        return Decision(transaction_id=bundle.transaction.transaction_id,
                        category=Category.FOOD_DRINK, confidence_score=0.9)


def test_prewarm_scenarios_writes_a_file_per_receiver_loadable_by_replay(
    seeded: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("RECORDED_DIR", str(tmp_path))
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")  # build_gateway only constructs a client, no call
    monkeypatch.setenv("GEMINI_MODEL", "fake-model")
    get_settings.cache_clear()
    monkeypatch.setattr(prewarm, "LiveEngine", FakeLiveEngine)

    written = prewarm.prewarm_scenarios()
    assert len(written) == 4

    engine = ReplayEngine(tmp_path / "decisions")
    for receiver_id in written:
        bundle = EvidenceBundle(
            transaction=TransactionBlock(transaction_id="X", amount=1, channel="VIETQR_P2P",
                                         receiver_display_name="Y", transfer_message_clean="",
                                         receiver_id=receiver_id),
            time_features=TimeFeatures(hour=12, weekday="Wednesday", is_meal_window=True),
            amount_features=AmountFeatures(), allowed_categories=["Food & Drink"],
        )
        assert engine.decide("s", bundle).category is Category.FOOD_DRINK

    get_settings.cache_clear()