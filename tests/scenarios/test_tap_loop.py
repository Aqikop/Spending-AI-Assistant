"""WP6: tap loop, pending list and aging, through LabelingService with the real guard.

The AI step is a fake that is never confident (score 0.3), so every P2P transaction comes
out UNCLASSIFIED and waits for a tap. Memory is in the chain, so a repeat receiver exits early.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.config import Settings
from app.domain.categories import Category
from app.domain.errors import AIUnavailableError
from app.domain.models import LabelIn, PipelineContext
from app.domain.states import Source, State
from app.pipeline.chain import Handler
from app.pipeline.guard import GuardHandler, stats_with_tap
from app.pipeline.memory import UserMemoryHandler
from app.repositories.crowd import CrowdRepo
from app.repositories.memory import MemoryRepo
from app.repositories.meta import MetaRepo
from app.repositories.scenarios import ScenarioRepo
from app.repositories.sessions import SessionRepo
from app.repositories.transactions import TransactionRepo
from app.repositories.users import UserRepo
from app.services.errors import NotFoundError
from app.services.labeling_service import LabelingService
from tests.scenarios.test_scenarios import FakeAI
from tests.unit.factories import make_txn

SEED_OLD = "TXN_20261112_000061"  # seed UNCLASSIFIED, Nov 12, receiver BANK_970422_0900555111
SEED_MID = "TXN_20261120_000062"  # Nov 20
SEED_NEW = "TXN_20261124_000063"  # Nov 24


class MustNotRun:
    def handle(self, ctx: PipelineContext) -> PipelineContext:
        raise AIUnavailableError("the AI must not be called")


def build(db: Path, ai: Handler | None = None) -> tuple[LabelingService, CrowdRepo]:
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    memory, crowd = MemoryRepo(db), CrowdRepo(db)
    chain: list[Handler] = [
        UserMemoryHandler(memory), ai or FakeAI(Category.FOOD_DRINK, 0.3),
        GuardHandler(crowd, settings)]
    SessionRepo(db).ensure("s")
    svc = LabelingService(
        chain, TransactionRepo(db), memory, crowd, UserRepo(db), SessionRepo(db),
        ScenarioRepo(db), MetaRepo(db), settings)
    return svc, crowd


def receiver_of(db: Path, scenario_id: str) -> str:
    scenario = ScenarioRepo(db).get(scenario_id)
    assert scenario is not None
    return scenario.transaction.receiver.receiver_id


def test_a_tap_labels_the_transaction_and_survives_a_reload(seeded: Path) -> None:
    svc, _ = build(seeded)
    out = svc.apply_user_label("s", LabelIn(transaction_id=SEED_OLD, category=Category.SHOPPING))

    assert (out.state, out.category, out.source, out.is_suggested) == (
        State.USER_LABELED, Category.SHOPPING, Source.USER, False)
    assert out in svc.list_transactions("s")
    assert SEED_OLD not in [p.labeled.transaction.transaction_id for p in svc.list_pending("s")]


def test_a_tap_goes_to_user_memory(seeded: Path) -> None:
    svc, _ = build(seeded)
    svc.apply_user_label("s", LabelIn(transaction_id=SEED_OLD, category=Category.SHOPPING))
    assert MemoryRepo(seeded).get_label("s", "BANK_970422_0900555111") is Category.SHOPPING


def test_the_same_receiver_again_exits_at_memory_without_the_ai(seeded: Path) -> None:
    svc, _ = build(seeded)
    svc.apply_user_label("s", LabelIn(transaction_id=SEED_OLD, category=Category.SHOPPING))
    svc, _ = build(seeded, ai=MustNotRun())

    again = svc.label_transaction("s", make_txn("T_AGAIN", receiver_id="BANK_970422_0900555111"))
    assert (again.source, again.category) == (Source.MEMORY, Category.SHOPPING)


def test_one_wrong_tap_does_not_reach_the_crowd(seeded: Path) -> None:
    svc, crowd = build(seeded)
    out = svc.run_scenario("s", "clear")  # 38 senders, mostly Food & Drink; AI unsure -> Low
    rid = out.transaction.receiver.receiver_id
    before = crowd.get_stats("s", rid)

    svc.apply_user_label(
        "s", LabelIn(transaction_id=out.transaction.transaction_id, category=Category.SHOPPING))
    assert crowd.get_stats("s", rid) == before


def test_a_tap_that_agrees_with_a_healthy_crowd_is_promoted(seeded: Path) -> None:
    svc, crowd = build(seeded)
    out = svc.run_scenario("s", "clear")
    rid = out.transaction.receiver.receiver_id
    before = crowd.get_stats("s", rid)
    assert before is not None

    svc.apply_user_label(
        "s", LabelIn(transaction_id=out.transaction.transaction_id, category=Category.FOOD_DRINK))
    after = crowd.get_stats("s", rid)
    assert after is not None and after.distinct_senders == before.distinct_senders + 1


def test_a_tap_on_a_receiver_with_no_crowd_data_is_not_promoted(seeded: Path) -> None:
    svc, crowd = build(seeded)
    out = svc.run_scenario("s", "cold_start")
    rid = out.transaction.receiver.receiver_id
    svc.apply_user_label(
        "s", LabelIn(transaction_id=out.transaction.transaction_id, category=Category.FOOD_DRINK))
    assert crowd.get_stats("s", rid) is None  # one sender is below PROMOTION_MIN_SENDERS


def test_tapping_an_unknown_transaction_is_not_found(seeded: Path) -> None:
    svc, _ = build(seeded)
    with pytest.raises(NotFoundError):
        svc.apply_user_label("s", LabelIn(transaction_id="nope", category=Category.SHOPPING))


def test_pending_lists_unclassified_items_with_the_best_known_receiver_first(seeded: Path) -> None:
    svc, _ = build(seeded)
    clear = svc.run_scenario("s", "clear")  # Low because the fake AI is unsure
    pending = svc.list_pending("s")

    assert {SEED_OLD, SEED_MID, SEED_NEW} <= {p.labeled.transaction.transaction_id for p in pending}
    counts = [p.receiver_sender_count for p in pending]
    assert counts == sorted(counts, reverse=True)
    assert pending[0].labeled.transaction.transaction_id == clear.transaction.transaction_id
    assert pending[0].receiver_sender_count == 38


def test_fast_forward_ages_only_items_that_waited_long_enough(seeded: Path) -> None:
    svc, _ = build(seeded)  # demo_today is Nov 25, items age after 7 days
    aged = svc.age_unclassified("s", 1)  # Nov 26: only the Nov 12 item has waited 7 days
    assert [a.transaction.transaction_id for a in aged] == [SEED_OLD]
    assert (aged[0].state, aged[0].category, aged[0].is_suggested) == (
        State.AUTO_LABELED, Category.OTHER, True)
    assert aged[0] in svc.list_transactions("s")
    assert SEED_OLD not in [p.labeled.transaction.transaction_id for p in svc.list_pending("s")]

    aged = svc.age_unclassified("s", 3)  # Nov 28: the Nov 20 item too, the Nov 24 one not yet
    assert [a.transaction.transaction_id for a in aged] == [SEED_MID]


def test_an_aged_item_can_still_be_tapped(seeded: Path) -> None:
    svc, _ = build(seeded)
    svc.age_unclassified("s", 1)
    out = svc.apply_user_label("s", LabelIn(transaction_id=SEED_OLD, category=Category.SHOPPING))
    assert (out.state, out.category) == (State.USER_LABELED, Category.SHOPPING)


def test_stats_with_tap_matches_what_the_repo_reads_after_a_real_tap(seeded: Path) -> None:
    svc, crowd = build(seeded)
    out = svc.run_scenario("s", "clear")
    rid = out.transaction.receiver.receiver_id
    predicted = stats_with_tap(crowd.get_stats("s", rid), Category.FOOD_DRINK)

    crowd.add_tap("s", rid, "SOMEONE_NEW", Category.FOOD_DRINK)
    assert predicted == crowd.get_stats("s", rid)


def test_stats_with_tap_on_no_data_is_one_sender_one_label() -> None:
    stats = stats_with_tap(None, Category.SHOPPING)
    assert stats.distinct_senders == 1 and stats.label_distribution == {Category.SHOPPING: 1.0}
