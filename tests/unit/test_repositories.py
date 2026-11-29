"""Session isolation and reset, plus what each repository returns. Two sessions: "a" and "b"."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.domain.categories import Category
from app.domain.models import (
    AmountFeatures,
    EvidenceBundle,
    TimeFeatures,
    TransactionBlock,
)
from app.repositories.crowd import CrowdRepo
from app.repositories.db import get_conn
from app.repositories.memory import MemoryRepo
from app.repositories.merchants import MerchantRepo
from app.repositories.transactions import TransactionRepo
from app.repositories.users import UserRepo
from app.repositories.vouchers import VoucherRepo
from scripts.seed import seed_database
from tests.unit.test_seed import new_session

CLEAR = "BANK_970436_0123456789"  # 38 senders, 71% Food & Drink
COLD_START = "BANK_970441_0911222333"  # no crowd row


@pytest.fixture
def db(tmp_path: Path) -> Path:
    path = tmp_path / "t.db"
    seed_database(db_path=path)
    with get_conn(path) as conn:
        new_session(conn, "a")
        new_session(conn, "b")
    return path


def test_demo_history_is_split_into_labeled_and_unclassified(db: Path) -> None:
    repo = TransactionRepo(db)
    assert len(repo.list("a")) == 63
    assert len(repo.list_labeled("a")) == 60
    assert len(repo.list_unclassified("a")) == 3
    times = [i.transaction.timestamp for i in repo.list("a")]
    assert times == sorted(times, reverse=True)  # newest first


def test_save_and_get_round_trip_with_bundle(db: Path) -> None:
    repo = TransactionRepo(db)
    ai_row = next(i for i in repo.list("a") if i.decision)
    t = ai_row.transaction
    new = ai_row.model_copy(
        update={"transaction": t.model_copy(update={"transaction_id": "TXN_NEW"})}
    )
    bundle = EvidenceBundle(
        transaction=TransactionBlock(
            transaction_id="TXN_NEW", amount=t.amount, channel=t.channel,
            receiver_display_name=t.receiver.display_name, transfer_message_clean="",
            receiver_id=t.receiver.receiver_id,
        ),
        time_features=TimeFeatures(hour=12, weekday="Mon", is_meal_window=True),
        amount_features=AmountFeatures(),
        allowed_categories=["Food & Drink"],
    )
    repo.save("a", new, bundle)
    assert repo.get("a", "TXN_NEW") == new
    assert repo.get_bundle("a", "TXN_NEW") == bundle  # receiver_id survives the JSON
    assert repo.get_bundle("a", ai_row.transaction.transaction_id) is None  # demo rows: no bundle
    assert repo.get("b", "TXN_NEW") is None


def test_saved_confidence_matches_the_hand_written_seed(db: Path) -> None:
    repo = TransactionRepo(db)
    sql = "SELECT transaction_id, confidence FROM transactions WHERE session_id = ?"
    with get_conn(db) as conn:
        expected = {r[0]: r[1] for r in conn.execute(sql, ("a",))}
    items = repo.list("a")
    repo.delete_session("b")
    for item in items:
        repo.save("b", item)
    with get_conn(db) as conn:
        assert {r[0]: r[1] for r in conn.execute(sql, ("b",))} == expected


def test_save_needs_an_existing_session(db: Path) -> None:
    item = TransactionRepo(db).list("a")[0]
    with pytest.raises(Exception, match="FOREIGN KEY"):
        TransactionRepo(db).save("nobody", item)


def test_sessions_never_see_each_others_data(db: Path) -> None:
    memory, crowd, users = MemoryRepo(db), CrowdRepo(db), UserRepo(db)
    memory.set_label("a", "R1", Category.FOOD_DRINK)
    crowd.add_tap("a", CLEAR, "USER_001", Category.FOOD_DRINK)
    users.set_monthly_income("a", 1)
    assert memory.get_label("b", "R1") is None
    stats_b = crowd.get_stats("b", CLEAR)
    assert stats_b is not None and stats_b.distinct_senders == 38
    assert users.get_profile("b").monthly_income == 8_000_000


def test_delete_session_removes_only_that_session(db: Path) -> None:
    repos = (TransactionRepo(db), MemoryRepo(db), CrowdRepo(db), UserRepo(db))
    MemoryRepo(db).set_label("a", "R1", Category.FOOD_DRINK)
    CrowdRepo(db).add_tap("a", CLEAR, "USER_001", Category.FOOD_DRINK)
    for repo in repos:
        repo.delete_session("a")
    with get_conn(db) as conn:
        for table in ("transactions", "user_memory", "crowd_overlay", "profiles"):
            sql = f"SELECT COUNT(*) FROM {table} WHERE session_id = ?"
            assert conn.execute(sql, ("a",)).fetchone()[0] == 0
    assert len(TransactionRepo(db).list("b")) == 63
    assert UserRepo(db).get_profile("b").display_name
    with get_conn(db) as conn:  # b keeps the 3 memory rows copied from the demo history
        sql = "SELECT COUNT(*) FROM user_memory WHERE session_id = 'b'"
        assert conn.execute(sql).fetchone()[0] == 3


def test_memory_holds_the_user_labeled_receivers_and_replaces(db: Path) -> None:
    memory = MemoryRepo(db)
    receiver = next(
        i.transaction.receiver.receiver_id
        for i in TransactionRepo(db).list("a") if i.source.value == "user"
    )
    assert memory.get_label("a", receiver) is not None
    memory.set_label("a", receiver, Category.TRANSPORT)
    assert memory.get_label("a", receiver) is Category.TRANSPORT


def test_crowd_stats_are_seed_plus_this_sessions_taps(db: Path) -> None:
    crowd = CrowdRepo(db)
    base = crowd.get_stats("a", CLEAR)
    assert base is not None and base.distinct_senders == 38
    assert base.label_distribution[Category.FOOD_DRINK] == pytest.approx(0.71, abs=0.01)
    assert sum(base.label_distribution.values()) <= 1.0 + 1e-9  # the rest is unlabeled

    crowd.add_tap("a", CLEAR, "USER_001", Category.FOOD_DRINK)
    crowd.add_tap("a", CLEAR, "USER_001", Category.FOOD_DRINK)  # same sender: replaces
    after = crowd.get_stats("a", CLEAR)
    assert after is not None and after.distinct_senders == 39
    assert after.label_distribution[Category.FOOD_DRINK] == pytest.approx(28 / 39, abs=0.01)

    crowd.delete_session("a")
    assert crowd.get_stats("a", CLEAR) == base


def test_receiver_nobody_has_paid_has_no_stats(db: Path) -> None:
    assert CrowdRepo(db).get_stats("a", COLD_START) is None


def test_profile_edit_and_unknown_session(db: Path) -> None:
    users = UserRepo(db)
    assert users.set_monthly_income("a", 9_000_000).monthly_income == 9_000_000
    with pytest.raises(KeyError):
        users.get_profile("nobody")
    with pytest.raises(KeyError):
        users.set_monthly_income("nobody", 1)


def test_merchant_and_mcc_lookup(db: Path) -> None:
    merchants = MerchantRepo(db)
    assert merchants.lookup_merchant("MM_COMTAM_99") is Category.FOOD_DRINK
    assert merchants.lookup_mcc("5812") is Category.FOOD_DRINK
    assert merchants.lookup_merchant("nope") is None
    assert merchants.lookup_mcc("0000") is None


def test_merchant_and_mcc_listing(db: Path) -> None:
    merchants = MerchantRepo(db)
    all_merchants = merchants.list_merchants()
    all_mcc = merchants.list_mcc()
    assert len(all_merchants) == 19
    assert len(all_mcc) == 15
    assert all(m.merchant_id and m.name for m in all_merchants)
    assert all(c.mcc and c.description for c in all_mcc)


def test_vouchers_list(db: Path) -> None:
    vouchers = VoucherRepo(db).list_all()
    assert len(vouchers) == 8
    assert all(v.voucher_id and v.title for v in vouchers)
