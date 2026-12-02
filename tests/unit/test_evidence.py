"""Evidence: pure feature functions, the bundle builder, the two handlers, and the full chain."""

from __future__ import annotations

import json
import statistics
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app.config import Settings
from app.domain.categories import Category, allowed_categories
from app.domain.errors import AIUnavailableError
from app.domain.models import (
    Decision,
    EvidenceBundle,
    PipelineContext,
    TransactionContext,
    TransactionIn,
)
from app.domain.states import Source, State
from app.pipeline.chain import build_chain
from app.pipeline.evidence import (
    DecisionHandler,
    EvidenceBundleBuilder,
    EvidenceHandler,
    amount_features,
    name_clues,
    strip_sender_name,
    time_features,
)
from app.repositories.crowd import CrowdRepo
from app.repositories.memory import MemoryRepo
from app.repositories.merchants import MerchantRepo
from app.repositories.meta import MetaRepo
from app.repositories.scenarios import ScenarioRepo
from app.repositories.sessions import SessionRepo
from app.repositories.transactions import TransactionRepo
from app.repositories.users import UserRepo
from app.services.labeling_service import LabelingService
from scripts.validate_seed import SEED_DIR
from tests.unit.factories import make_txn

VN = timezone(timedelta(hours=7))
CLEAR, COLD, RENT = "BANK_970436_0123456789", "BANK_970441_0911222333", "BANK_970422_0987000111"


class FakeEngine:
    def __init__(self, category: Category = Category.FOOD_DRINK, score: float = 0.92) -> None:
        self._category, self._score = category, score
        self.calls: list[tuple[str, EvidenceBundle]] = []

    def decide(self, session_id: str, bundle: EvidenceBundle) -> Decision:
        self.calls.append((session_id, bundle))
        return Decision(transaction_id=bundle.transaction.transaction_id,
                        category=self._category, confidence_score=self._score)


def txn_with(message: str = "", name: str = "X", receiver_id: str = "RCV_X",
             timestamp: str = "2026-11-25T12:00:00+07:00") -> TransactionIn:
    t = make_txn("T1", receiver_id=receiver_id, timestamp=timestamp)
    return t.model_copy(update={
        "context": TransactionContext(transfer_message=message),
        "receiver": t.receiver.model_copy(update={"display_name": name}),
    })


@pytest.fixture
def builder(db: Path) -> EvidenceBundleBuilder:
    SessionRepo(db).ensure("s")
    return EvidenceBundleBuilder(TransactionRepo(db), UserRepo(db))


# ---- strip_sender_name

@pytest.mark.parametrize("message, sender, expected", [
    ("TRAN MINH TRAC chuyen tien", "TRAN MINH TRAC", "chuyen tien"),
    ("tran minh trac   tien nha thang 10", "TRAN MINH TRAC", "tien nha thang 10"),
    ("chuyen tien TRAN MINH TRAC", "TRAN MINH TRAC", "chuyen tien"),
    ("TRAN MINH TRAC", "TRAN MINH TRAC", ""),
    ("chuyen tien", None, "chuyen tien"),
    ("chuyen tien", "", "chuyen tien"),
    ("NGUYEN VAN A chuyen tien", "TRAN MINH TRAC", "NGUYEN VAN A chuyen tien"),
])
def test_strip_sender_name(message: str, sender: str | None, expected: str) -> None:
    assert strip_sender_name(message, sender) == expected


# ---- time_features

def test_time_features_of_the_spec_example() -> None:
    t = time_features(datetime(2026, 11, 25, 12, 14, 30, tzinfo=VN))
    assert (t.hour, t.weekday, t.is_meal_window) == (12, "Wednesday", True)


@pytest.mark.parametrize("hour, meal", [
    (3, False), (6, True), (8, True), (9, False), (10, False), (11, True), (13, True),
    (14, False), (17, True), (19, True), (20, False), (23, False),
])
def test_meal_window(hour: int, meal: bool) -> None:
    assert time_features(datetime(2026, 11, 25, hour, 30, tzinfo=VN)).is_meal_window is meal


def test_time_is_read_in_vietnam_time() -> None:
    t = time_features(datetime.fromisoformat("2026-11-25T23:00:00+00:00"))  # 06:00 next day in VN
    assert (t.hour, t.weekday) == (6, "Thursday")


def test_naive_timestamp_counts_as_vietnam_time() -> None:
    assert time_features(datetime(2026, 11, 25, 12, 0)).hour == 12


# ---- amount_features

@pytest.mark.parametrize("amount, median, expected", [
    (45000, 50000, 0.9), (100000, 30000, 3.33), (45000, 0, None), (45000, None, None),
])
def test_amount_vs_user_median(amount: int, median: float | None, expected: float | None) -> None:
    assert amount_features(amount, median).vs_user_median == expected


# ---- name_clues

def test_personal_names_have_no_clue() -> None:
    assert name_clues("NGUYEN THI HOA") == []
    assert name_clues("NGUYEN MINH QUAN") == []  # Quan is a given name, not "eatery"


@pytest.mark.parametrize("name, words", [
    ("CUA HANG THUC PHAM HOA", ["CUA HANG"]),
    ("NGUYEN VAN A HKD", ["HKD"]),
    ("CÔNG TY TNHH ABC", ["CONG TY", "TNHH"]),  # accents are ignored
    ("Tạp Hóa Bảy Ba", ["TAP HOA"]),
])
def test_business_words_are_found(name: str, words: list[str]) -> None:
    clues = name_clues(name)
    assert len(clues) == len(words) and all(any(w in c for c in clues) for w in words)


def test_a_word_inside_another_word_is_not_a_clue() -> None:
    assert name_clues("HKDAT NGUYEN") == []


# ---- EvidenceBundleBuilder

def test_bundle_has_clean_message_ids_and_allowed_categories(builder: EvidenceBundleBuilder) -> None:
    b = builder.build("s", txn_with("TRAN MINH TRAC chuyen tien", receiver_id=CLEAR))
    assert b.transaction.transfer_message_clean == "chuyen tien"
    assert b.transaction.receiver_id == CLEAR and b.allowed_categories == allowed_categories()
    assert "TRAN MINH TRAC" not in b.model_dump_json()  # the sender's name never reaches the AI


def test_bundle_carries_name_clues_and_time(builder: EvidenceBundleBuilder) -> None:
    b = builder.build("s", txn_with(name="CUA HANG ABC"))
    assert "CUA HANG" in b.name_clues[0] and b.time_features.is_meal_window is True


def test_amount_is_compared_with_the_users_median(db: Path, builder: EvidenceBundleBuilder) -> None:
    median = statistics.median(i.transaction.amount for i in TransactionRepo(db).list("s"))
    assert builder.build("s", txn_with()).amount_features.vs_user_median == round(40000 / median, 2)


@pytest.mark.parametrize("month", ["2026-10", "2026-11"])
def test_top_categories_are_that_months_biggest_spend(builder: EvidenceBundleBuilder, month: str) -> None:
    rows = json.loads((SEED_DIR / "demo_transactions.json").read_text(encoding="utf-8"))
    spent: Counter[str] = Counter()
    for r in rows:
        if r["category"] and r["transaction"]["timestamp"].startswith(month):
            spent[r["category"]] += r["transaction"]["amount"]
    expected = [c for c, _ in sorted(spent.items(), key=lambda kv: (-kv[1], kv[0]))[:3]]
    b = builder.build("s", txn_with(timestamp=f"{month}-15T12:00:00+07:00"))
    assert b.user_context.top_categories_this_month == [Category(c) for c in expected]


def test_no_history_means_no_median_and_no_top_categories(db: Path, builder: EvidenceBundleBuilder) -> None:
    TransactionRepo(db).delete_session("s")
    b = builder.build("s", txn_with())
    assert b.amount_features.vs_user_median is None and b.user_context.top_categories_this_month == []


# ---- handlers

def test_evidence_handler_fills_the_bundle_and_leaves_the_result_empty(builder: EvidenceBundleBuilder) -> None:
    ctx = PipelineContext(session_id="s", transaction=txn_with())
    assert EvidenceHandler(builder).handle(ctx) is ctx
    assert ctx.bundle is not None and ctx.result is None


def test_decision_handler_calls_the_engine_with_the_bundle(builder: EvidenceBundleBuilder) -> None:
    engine = FakeEngine()
    ctx = PipelineContext(session_id="s", transaction=txn_with())
    EvidenceHandler(builder).handle(ctx)
    DecisionHandler(engine).handle(ctx)
    assert ctx.decision is not None and ctx.decision.category is Category.FOOD_DRINK
    assert engine.calls == [("s", ctx.bundle)] and ctx.result is None


def test_decision_handler_before_evidence_is_a_wiring_bug() -> None:
    with pytest.raises(RuntimeError):
        DecisionHandler(FakeEngine()).handle(PipelineContext(session_id="s", transaction=txn_with()))


def test_engine_errors_pass_through(builder: EvidenceBundleBuilder) -> None:
    class Down:
        def decide(self, session_id: str, bundle: EvidenceBundle) -> Decision:
            raise AIUnavailableError("down")

    ctx = PipelineContext(session_id="s", transaction=txn_with())
    EvidenceHandler(builder).handle(ctx)
    with pytest.raises(AIUnavailableError):
        DecisionHandler(Down()).handle(ctx)


# ---- the full chain: real builder, real guard, real repos, fake engine

def service(db: Path, engine: FakeEngine) -> LabelingService:
    memory, crowd, txns = MemoryRepo(db), CrowdRepo(db), TransactionRepo(db)
    SessionRepo(db).ensure("s")
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    chain = build_chain(settings, engine, EvidenceBundleBuilder(txns, UserRepo(db)),
                        MerchantRepo(db), memory, crowd)
    return LabelingService(chain, txns, memory, crowd, UserRepo(db), SessionRepo(db),
                           ScenarioRepo(db), MetaRepo(db), settings)


def test_chain_without_engine_stays_deterministic(db: Path) -> None:
    chain = build_chain(Settings(_env_file=None), None, None,  # type: ignore[call-arg]
                        MerchantRepo(db), MemoryRepo(db), CrowdRepo(db))
    assert [type(h).__name__ for h in chain] == ["RouterHandler", "UserMemoryHandler"]


def test_chain_with_engine_has_all_five_handlers_in_order(db: Path) -> None:
    chain = build_chain(Settings(_env_file=None), FakeEngine(),  # type: ignore[call-arg]
                        EvidenceBundleBuilder(TransactionRepo(db), UserRepo(db)),
                        MerchantRepo(db), MemoryRepo(db), CrowdRepo(db))
    assert [type(h).__name__ for h in chain] == [
        "RouterHandler", "UserMemoryHandler", "EvidenceHandler", "DecisionHandler", "GuardHandler"]


def test_clear_receiver_is_auto_labeled_and_the_bundle_is_stored(db: Path) -> None:
    svc = service(db, FakeEngine())
    out = svc.label_transaction("s", make_txn("T1", receiver_id=CLEAR))
    assert (out.state, out.category, out.source) == (State.AUTO_LABELED, Category.FOOD_DRINK, Source.AI)
    detail = svc.get_transaction_detail("s", "T1")
    assert detail.bundle is not None and detail.bundle.transaction.receiver_id == CLEAR


def test_cold_start_receiver_stays_unclassified_even_when_the_ai_is_sure(db: Path) -> None:
    out = service(db, FakeEngine(score=0.95)).label_transaction("s", make_txn("T1", receiver_id=COLD))
    assert (out.state, out.category) == (State.UNCLASSIFIED, None)


def test_saved_memory_exits_before_the_ai_is_called(db: Path) -> None:
    engine = FakeEngine()
    out = service(db, engine).label_transaction("s", make_txn("T1", receiver_id=RENT))
    assert out.source is Source.MEMORY and engine.calls == []