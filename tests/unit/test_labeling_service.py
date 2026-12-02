"""LabelingService with the lookup and memory handlers, plus fakes for the error paths."""

from __future__ import annotations

import json
from collections import Counter
from datetime import date
from pathlib import Path

import pytest

from app.config import get_settings
from app.domain.categories import Category
from app.domain.errors import AIUnavailableError
from app.domain.models import LabeledTransaction, PipelineContext
from app.domain.states import Source, State
from app.pipeline.chain import ChainIncompleteError, Handler, build_chain
from app.repositories.crowd import CrowdRepo
from app.repositories.memory import MemoryRepo
from app.repositories.merchants import MerchantRepo
from app.repositories.meta import MetaRepo
from app.repositories.scenarios import ScenarioRepo
from app.repositories.sessions import SessionRepo
from app.repositories.transactions import TransactionRepo
from app.repositories.users import UserRepo
from app.services.errors import NotFoundError
from app.services.labeling_service import LabelingService
from scripts.validate_seed import SEED_DIR
from tests.unit.factories import make_txn


class Raises:
    def handle(self, ctx: PipelineContext) -> PipelineContext:
        raise AIUnavailableError("down")


class LabelsEverythingTransport:
    def handle(self, ctx: PipelineContext) -> PipelineContext:
        ctx.result = LabeledTransaction(
            transaction=ctx.transaction, state=State.AUTO_LABELED,
            category=Category.TRANSPORT, source=Source.LOOKUP,
        )
        return ctx


def build(db: Path, handlers: list[Handler] | None = None) -> LabelingService:
    memory, crowd = MemoryRepo(db), CrowdRepo(db)
    chain = handlers if handlers is not None else build_chain(
        get_settings(), None, None, MerchantRepo(db), memory, crowd)
    SessionRepo(db).ensure("a")
    SessionRepo(db).ensure("b")
    return LabelingService(
        chain, TransactionRepo(db), memory, crowd, UserRepo(db),
        SessionRepo(db), ScenarioRepo(db), MetaRepo(db), get_settings())


def test_merchant_id_is_a_lookup_exit_and_is_saved(seeded: Path) -> None:
    service = build(seeded)
    out = service.label_transaction("a", make_txn("T1", merchant_id="MM_COMTAM_99"))
    assert (out.state, out.category, out.source) == (
        State.AUTO_LABELED, Category.FOOD_DRINK, Source.LOOKUP)
    assert out in service.list_transactions("a")
    assert out not in service.list_transactions("b")  # other sessions never see it


def test_mcc_is_used_when_the_merchant_is_unknown(seeded: Path) -> None:
    out = build(seeded).label_transaction("a", make_txn("T1", merchant_id="nope", mcc="5812"))
    assert out.category is Category.FOOD_DRINK and out.source is Source.LOOKUP


def test_saved_label_exits_at_memory(seeded: Path) -> None:
    service = build(seeded)
    receiver = next(
        i.transaction.receiver.receiver_id
        for i in service.list_transactions("a") if i.source is Source.USER)
    out = service.label_transaction("a", make_txn("T1", receiver_id=receiver))
    assert out.source is Source.MEMORY and out.state is State.AUTO_LABELED
    assert out.category is MemoryRepo(seeded).get_label("a", receiver)


def test_no_lookup_and_no_memory_ends_the_m1_chain_and_nothing_is_saved(seeded: Path) -> None:
    service = build(seeded)
    with pytest.raises(ChainIncompleteError):  # becomes the AI handlers' job in M2
        service.label_transaction("a", make_txn("T1"))
    assert len(service.list_transactions("a")) == 63


def test_an_engine_error_saves_nothing(seeded: Path) -> None:
    service = build(seeded, [Raises()])
    with pytest.raises(AIUnavailableError):
        service.label_transaction("a", make_txn("T1"))
    assert len(service.list_transactions("a")) == 63


def test_detail_has_no_bundle_for_a_lookup_exit_and_404s_for_unknown(seeded: Path) -> None:
    service = build(seeded)
    service.label_transaction("a", make_txn("T1", merchant_id="MM_COMTAM_99"))
    detail = service.get_transaction_detail("a", "T1")
    assert detail.labeled.transaction.transaction_id == "T1" and detail.bundle is None
    with pytest.raises(NotFoundError):
        service.get_transaction_detail("a", "nope")
    with pytest.raises(NotFoundError):
        service.get_transaction_detail("b", "T1")


def test_scenario_runs_get_a_fresh_id_each_time(seeded: Path) -> None:
    service = build(seeded, [LabelsEverythingTransport()])
    scenario = service.list_scenarios()[0]
    first = service.run_scenario("a", scenario.scenario_id)
    second = service.run_scenario("a", scenario.scenario_id)
    ids = {first.transaction.transaction_id, second.transaction.transaction_id}
    assert len(ids) == 2 and scenario.transaction.transaction_id not in ids
    assert len(service.list_transactions("a")) == 65
    with pytest.raises(NotFoundError):
        service.run_scenario("a", "nope")


def test_summary_is_this_month_by_category_and_skips_unclassified(seeded: Path) -> None:
    service = build(seeded)
    rows = json.loads((SEED_DIR / "demo_transactions.json").read_text(encoding="utf-8"))
    expected: Counter[str] = Counter()
    for r in rows:
        if r["category"] and r["transaction"]["timestamp"].startswith("2026-11"):
            expected[r["category"]] += r["transaction"]["amount"]
    assert sum(expected.values()) == 5_410_000  # the 3 unclassified are not in it

    got = service.spending_summary("a")
    assert {t.category.value: t.total for t in got} == dict(expected)
    assert [t.total for t in got] == sorted((t.total for t in got), reverse=True)

    # December is another month, so it must not change November's totals.
    service.label_transaction(
        "a", make_txn("T1", merchant_id="MM_COMTAM_99", timestamp="2026-12-02T10:00:00+07:00"))
    assert service.spending_summary("a") == got


def test_demo_today_is_the_fixed_clock(seeded: Path) -> None:
    assert MetaRepo(seeded).demo_today() == date(2026, 11, 25)


def test_reset_session_restores_the_demo_month(seeded: Path) -> None:
    service = build(seeded)
    service.label_transaction("a", make_txn("T1", merchant_id="MM_COMTAM_99"))
    service.reset_session("a")
    assert len(service.list_transactions("a")) == 63
