"""ReplayEngine: recorded answers keyed by receiver_id. Never guesses."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.domain.categories import Category, allowed_categories
from app.domain.errors import AIRequiredError
from app.domain.models import (
    AmountFeatures,
    Decision,
    EvidenceBundle,
    TimeFeatures,
    ToolTraceEntry,
    TransactionBlock,
)
from app.engines.replay import ReplayEngine

RECEIVER = "BANK_970436_0123456789"


def bundle(receiver_id: str = RECEIVER, tid: str = "TXN_FRESH_1") -> EvidenceBundle:
    return EvidenceBundle(
        transaction=TransactionBlock(
            transaction_id=tid, amount=45000, channel="VIETQR_P2P", receiver_display_name="X",
            transfer_message_clean="", receiver_id=receiver_id),
        time_features=TimeFeatures(hour=12, weekday="Wednesday", is_meal_window=True),
        amount_features=AmountFeatures(), allowed_categories=allowed_categories(),
    )


@pytest.fixture
def fixtures(tmp_path: Path) -> Path:
    d = tmp_path / "decisions"
    d.mkdir()
    recorded = Decision(
        transaction_id="TXN_SCENARIO_CLEAR", category=Category.FOOD_DRINK, confidence_score=0.86,
        reason="38 senders, 71% Food & Drink.", used_tool=True,
        tool_trace=[ToolTraceEntry(tool="get_receiver_fingerprint", result_summary="38 senders found")])
    (d / f"{RECEIVER}.json").write_text(recorded.model_dump_json(), encoding="utf-8")
    return d


def test_returns_the_recorded_answer_with_this_runs_transaction_id(fixtures: Path) -> None:
    d = ReplayEngine(fixtures).decide("s", bundle())
    assert d.transaction_id == "TXN_FRESH_1"  # run_scenario mints a new id every click
    assert d.category is Category.FOOD_DRINK and d.confidence_score == 0.86
    assert d.used_tool is True and d.tool_trace[0].result_summary == "38 senders found"


def test_same_receiver_twice_gets_the_same_answer(fixtures: Path) -> None:
    engine = ReplayEngine(fixtures)
    a, b = engine.decide("s", bundle(tid="A")), engine.decide("s", bundle(tid="B"))
    assert (a.transaction_id, b.transaction_id) == ("A", "B")
    assert a.model_copy(update={"transaction_id": "x"}) == b.model_copy(update={"transaction_id": "x"})


def test_unrecorded_receiver_raises_ai_required(fixtures: Path) -> None:
    with pytest.raises(AIRequiredError):
        ReplayEngine(fixtures).decide("s", bundle("BANK_NEVER_RECORDED"))


def test_missing_fixtures_dir_raises_ai_required(tmp_path: Path) -> None:
    with pytest.raises(AIRequiredError):
        ReplayEngine(tmp_path / "nope").decide("s", bundle())


@pytest.mark.parametrize("evil", ["../secret", "..\\secret", "/etc/passwd", "a/b"])
def test_receiver_id_cannot_escape_the_fixtures_dir(fixtures: Path, evil: str) -> None:
    # receiver_id is user-typed in the custom form: it must be a plain file name, never a path.
    # The "\\" check is for Linux, where Path treats a backslash as a normal character.
    (fixtures.parent / "secret.json").write_text(
        Decision(transaction_id="x", category=Category.OTHER, confidence_score=0.9).model_dump_json(),
        encoding="utf-8")
    with pytest.raises(AIRequiredError):
        ReplayEngine(fixtures).decide("s", bundle(evil))