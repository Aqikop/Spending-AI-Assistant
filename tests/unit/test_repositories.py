"""Session isolation and reset."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from app.domain.categories import Category
from app.domain.models import (
    AmountFeatures,
    Decision,
    EvidenceBundle,
    LabeledTransaction,
    TimeFeatures,
    TransactionBlock,
    TransactionIn,
)
from app.domain.states import Confidence, Source, State
from app.repositories.crowd import CrowdRepo
from app.repositories.db import get_conn
from app.repositories.memory import MemoryRepo
from app.repositories.merchants import MerchantRepo
from app.repositories.scenarios import ScenarioRepo
from app.repositories.sessions import SessionRepo
from app.repositories.transactions import TransactionRepo
from app.repositories.users import UserRepo
from app.repositories.vouchers import VoucherRepo

DEMO_COUNT = 63
RENT_RECEIVER = "BANK_970422_0987000111"  # USER_LABELED Housing & Rent in the demo history
NGOC = "BANK_970422_0900555111"  # 5 senders, 3 Food & Drink, 1 Personal transfer, 1 unlabeled


def txn(tid: str, receiver_id: str = "BANK_NEW_1", ts: str = "2026-11-25T12:00:00+07:00") -> TransactionIn:
    return TransactionIn.model_validate({
        "transaction_id": tid, "timestamp": ts, "amount": 50000, "channel": "VIETQR_P2P",
        "sender": {"user_id": "USER_001"},
        "receiver": {"receiver_id": receiver_id, "display_name": "SOMEONE"},
    })


def lookup_item(t: TransactionIn) -> LabeledTransaction:
    return LabeledTransaction(transaction=t, state=State.AUTO_LABELED,
                              category=Category.FOOD_DRINK, source=Source.LOOKUP)


def test_new_session_gets_demo_data_and_is_created_once(db: Path) -> None:
    sessions = SessionRepo(db)
    assert sessions.ensure("s1") is True
    assert sessions.ensure("s1") is False
    assert len(TransactionRepo(db).list("s1")) == DEMO_COUNT
    assert MemoryRepo(db).get_label("s1", RENT_RECEIVER) is Category.HOUSING_RENT
    assert UserRepo(db).get_profile("s1").monthly_income == 8_000_000


def test_two_sessions_do_not_see_each_other(db: Path) -> None:
    sessions, txns, memory, users = SessionRepo(db), TransactionRepo(db), MemoryRepo(db), UserRepo(db)
    sessions.ensure("a")
    sessions.ensure("b")
    txns.save("a", lookup_item(txn("NEW_1")))
    memory.set_label("a", "BANK_NEW_1", Category.SHOPPING)
    users.set_monthly_income("a", 1)
    CrowdRepo(db).add_tap("a", NGOC, "USER_001", Category.FOOD_DRINK)

    assert txns.get("b", "NEW_1") is None
    assert len(txns.list("b")) == DEMO_COUNT
    assert memory.get_label("b", "BANK_NEW_1") is None
    assert users.get_profile("b").monthly_income == 8_000_000
    stats_b = CrowdRepo(db).get_stats("b", NGOC)
    assert stats_b is not None and stats_b.distinct_senders == 5


def test_reset_removes_everything_then_reloads_demo(db: Path) -> None:
    sessions, txns = SessionRepo(db), TransactionRepo(db)
    sessions.ensure("s")
    txns.save("s", lookup_item(txn("NEW_1")))
    MemoryRepo(db).set_label("s", "BANK_NEW_1", Category.SHOPPING)
    CrowdRepo(db).add_tap("s", NGOC, "USER_001", Category.FOOD_DRINK)

    sessions.delete("s")
    assert txns.list("s") == []
    assert MemoryRepo(db).get_label("s", "BANK_NEW_1") is None
    with pytest.raises(LookupError):
        UserRepo(db).get_profile("s")

    assert sessions.ensure("s") is True
    assert len(txns.list("s")) == DEMO_COUNT
    stats = CrowdRepo(db).get_stats("s", NGOC)
    assert stats is not None and stats.distinct_senders == 5


def test_per_repo_delete_session(db: Path) -> None:
    SessionRepo(db).ensure("s")
    for repo in (TransactionRepo(db), MemoryRepo(db), CrowdRepo(db), UserRepo(db)):
        repo.delete_session("s")
    assert TransactionRepo(db).list("s") == []
    assert MemoryRepo(db).get_label("s", RENT_RECEIVER) is None


def test_list_order_and_filters(db: Path) -> None:
    SessionRepo(db).ensure("s")
    repo = TransactionRepo(db)
    items = repo.list("s")
    stamps = [i.transaction.timestamp for i in items]
    assert stamps == sorted(stamps, reverse=True)
    unclassified = repo.list_unclassified("s")
    assert [i.transaction.transaction_id for i in unclassified] == [
        "TXN_20261112_000061", "TXN_20261120_000062", "TXN_20261124_000063"]
    assert len(repo.list_labeled("s")) == DEMO_COUNT - 3


def test_save_upserts_and_keeps_bundle_on_a_tap(db: Path) -> None:
    SessionRepo(db).ensure("s")
    repo = TransactionRepo(db)
    t = txn("NEW_AI")
    decision = Decision(transaction_id="NEW_AI", category=Category.FOOD_DRINK,
                        confidence_score=0.9, confidence=Confidence.HIGH)
    bundle = EvidenceBundle(
        transaction=TransactionBlock(transaction_id="NEW_AI", amount=50000, channel="VIETQR_P2P",
                                     receiver_display_name="SOMEONE", transfer_message_clean="",
                                     receiver_id="BANK_NEW_1"),
        time_features=TimeFeatures(hour=12, weekday="Wednesday", is_meal_window=True),
        amount_features=AmountFeatures(), allowed_categories=["Food & Drink"],
    )
    repo.save("s", LabeledTransaction(transaction=t, state=State.AUTO_LABELED,
              category=Category.FOOD_DRINK, source=Source.AI, decision=decision), bundle)
    repo.save("s", LabeledTransaction(transaction=t, state=State.USER_LABELED,
              category=Category.SHOPPING, source=Source.USER, decision=decision))

    got = repo.get("s", "NEW_AI")
    assert got is not None and got.state is State.USER_LABELED and got.decision is not None
    stored = repo.get_bundle("s", "NEW_AI")
    assert stored is not None and stored.transaction.receiver_id == "BANK_NEW_1"
    assert len(repo.list("s")) == DEMO_COUNT + 1


def test_ai_label_without_guard_level_is_refused(db: Path) -> None:
    SessionRepo(db).ensure("s")
    item = LabeledTransaction(
        transaction=txn("X"), state=State.AUTO_LABELED, category=Category.OTHER, source=Source.AI,
        decision=Decision(transaction_id="X", category=Category.OTHER, confidence_score=0.9))
    with pytest.raises(ValueError):
        TransactionRepo(db).save("s", item)


def test_timestamp_column_normalized_to_vn_time(db: Path) -> None:
    SessionRepo(db).ensure("s")
    repo = TransactionRepo(db)
    repo.save("s", lookup_item(txn("UTC_LATE", ts="2026-11-25T23:00:00+00:00")))  # 06:00 next day VN
    newest = repo.list("s")[0]
    assert newest.transaction.transaction_id == "UTC_LATE"
    assert newest.transaction.timestamp == datetime.fromisoformat("2026-11-25T23:00:00+00:00")


def test_crowd_stats_seed_plus_promoted_tap(db: Path) -> None:
    SessionRepo(db).ensure("s")
    crowd = CrowdRepo(db)
    before = crowd.get_stats("s", NGOC)
    assert before is not None
    assert before.distinct_senders == 5
    assert before.label_distribution[Category.FOOD_DRINK] == 0.6

    crowd.add_tap("s", NGOC, "USER_001", Category.FOOD_DRINK)
    crowd.add_tap("s", NGOC, "USER_001", Category.FOOD_DRINK)  # same sender counts once
    after = crowd.get_stats("s", NGOC)
    assert after is not None
    assert after.distinct_senders == 6
    assert after.label_distribution[Category.FOOD_DRINK] == pytest.approx(0.6667, abs=1e-4)


def test_crowd_cold_start(db: Path) -> None:
    SessionRepo(db).ensure("s")
    crowd = CrowdRepo(db)
    assert crowd.get_stats("s", "BANK_NOBODY") is None
    crowd.add_tap("s", "BANK_NOBODY", "USER_001", Category.SHOPPING)
    stats = crowd.get_stats("s", "BANK_NOBODY")
    assert stats is not None and stats.distinct_senders == 1 and stats.typical_amount_range is None


def test_save_needs_an_existing_session(db: Path) -> None:
    """FK enforcement (PRAGMA foreign_keys=ON in db.py): a session must exist first."""
    SessionRepo(db).ensure("a")
    item = TransactionRepo(db).list("a")[0]
    with pytest.raises(Exception, match="FOREIGN KEY"):
        TransactionRepo(db).save("nobody", item)


def test_saved_confidence_matches_the_hand_written_seed(db: Path) -> None:
    """Round-trip through save()/_confidence(): copying session "a"'s items into a fresh
    session must reproduce the same confidence column the seed itself was built with."""
    SessionRepo(db).ensure("a")
    repo = TransactionRepo(db)
    sql = "SELECT transaction_id, confidence FROM transactions WHERE session_id = ?"
    with get_conn(db) as conn:
        expected = {r[0]: r[1] for r in conn.execute(sql, ("a",))}

    SessionRepo(db).ensure("b")
    repo.delete_session("b")
    for item in repo.list("a"):
        repo.save("b", item)
    with get_conn(db) as conn:
        assert {r[0]: r[1] for r in conn.execute(sql, ("b",))} == expected


def test_seed_lookups(db: Path) -> None:
    merchants = MerchantRepo(db)
    assert merchants.lookup_merchant("MM_COMTAM_99") is Category.FOOD_DRINK
    assert merchants.lookup_merchant("MM_NOPE") is None
    assert merchants.lookup_mcc("5812") is Category.FOOD_DRINK
    assert merchants.lookup_mcc("0000") is None
    assert len(VoucherRepo(db).list_all()) == 8
    assert [s.scenario_id for s in ScenarioRepo(db).list_all()] == [
        "clear", "weak", "conflicting", "cold_start"]
    assert ScenarioRepo(db).get("nope") is None


def test_merchant_and_mcc_listing(db: Path) -> None:
    merchants = MerchantRepo(db)
    all_merchants = merchants.list_merchants()
    all_mcc = merchants.list_mcc()
    assert len(all_merchants) == 19
    assert len(all_mcc) == 15
    assert all(m.merchant_id and m.name for m in all_merchants)
    assert all(c.mcc and c.description for c in all_mcc)
