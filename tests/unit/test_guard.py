"""Policy guard: the AI proposes, code decides. Thresholds come from Settings defaults."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.config import Settings
from app.domain.categories import Category as C
from app.domain.models import (
    Alternative,
    AmountFeatures,
    CrowdStats,
    Decision,
    EvidenceBundle,
    PipelineContext,
    TimeFeatures,
    TransactionBlock,
)
from app.domain.states import Action, Confidence, Source, State
from app.pipeline.guard import (
    GuardHandler,
    apply_guard,
    has_informative_txn_clue,
    level_from_score,
    should_promote,
)
from app.repositories.crowd import CrowdRepo
from tests.unit.factories import make_txn

S = Settings(_env_file=None) # type: ignore[call-arg]  # pydantic-settings private kwarg, mypy plugin synthesizes __init__ from fields only

# Shapes of the seed's scenario receivers (data/seed/crowd_aggregates.json), shares rounded.
CLEAR = CrowdStats(distinct_senders=38, label_distribution={
    C.FOOD_DRINK: 0.7105, C.PERSONAL_TRANSFER: 0.1579, C.SHOPPING: 0.0526})
WEAK = CrowdStats(distinct_senders=6, label_distribution={
    C.PERSONAL_TRANSFER: 0.3333, C.FOOD_DRINK: 0.1667, C.SHOPPING: 0.1667})
CONFLICTING = CrowdStats(distinct_senders=30, label_distribution={
    C.FOOD_DRINK: 0.3333, C.SHOPPING: 0.3, C.PERSONAL_TRANSFER: 0.2667})


def crowd(senders: int, dist: dict[C, float]) -> CrowdStats:
    return CrowdStats(distinct_senders=senders, label_distribution=dist)


def dec(score: float, category: C | None = C.FOOD_DRINK) -> Decision:
    return Decision(transaction_id="T1", category=category, confidence_score=score)


# --- level_from_score ---

@pytest.mark.parametrize("score, level", [
    (0.80, Confidence.HIGH), (0.7999, Confidence.MEDIUM),
    (0.50, Confidence.MEDIUM), (0.4999, Confidence.LOW),
])
def test_score_cutoffs(score: float, level: Confidence) -> None:
    assert level_from_score(score, S) is level


# --- apply_guard: one test per rule ---

def test_clear_receiver_with_high_score_is_auto_labeled() -> None:
    out = apply_guard(dec(0.9), CLEAR, S)
    assert (out.confidence, out.action, out.category) == (
        Confidence.HIGH, Action.AUTO_LABELED, C.FOOD_DRINK)


def test_no_crowd_data_caps_at_low() -> None:
    out = apply_guard(dec(0.95), None, S)
    assert (out.confidence, out.action, out.category) == (
        Confidence.LOW, Action.UNCLASSIFIED, None)


def test_thin_crowd_data_is_low_even_when_the_ai_says_0_9() -> None:
    out = apply_guard(dec(0.9), WEAK, S)
    assert (out.confidence, out.category) == (Confidence.LOW, None)


def test_nine_senders_is_low_and_ten_is_not() -> None:
    nine = apply_guard(dec(0.9), crowd(9, {C.FOOD_DRINK: 0.8}), S)
    ten = apply_guard(dec(0.9), crowd(10, {C.FOOD_DRINK: 0.8}), S)
    assert nine.confidence is Confidence.LOW
    assert ten.confidence is Confidence.MEDIUM  # under 15 senders: capped at Medium, not Low


def test_conflict_caps_at_low_whatever_the_ai_says() -> None:
    out = apply_guard(dec(0.9), CONFLICTING, S)
    assert (out.confidence, out.action, out.category) == (
        Confidence.LOW, Action.UNCLASSIFIED, None)


def test_a_gap_of_exactly_the_margin_is_not_a_conflict() -> None:
    gap_015 = crowd(30, {C.FOOD_DRINK: 0.45, C.SHOPPING: 0.30})
    gap_010 = crowd(30, {C.FOOD_DRINK: 0.40, C.SHOPPING: 0.30})
    assert apply_guard(dec(0.9), gap_015, S).confidence is Confidence.MEDIUM
    assert apply_guard(dec(0.9), gap_010, S).confidence is Confidence.LOW


def test_a_single_category_is_not_a_conflict() -> None:
    out = apply_guard(dec(0.9), crowd(20, {C.FOOD_DRINK: 0.9}), S)
    assert out.confidence is Confidence.HIGH


def test_under_15_senders_caps_at_medium_and_keeps_the_category() -> None:
    out = apply_guard(dec(0.9), crowd(12, {C.FOOD_DRINK: 0.9}), S)
    assert (out.confidence, out.action, out.category) == (
        Confidence.MEDIUM, Action.SUGGESTED, C.FOOD_DRINK)


def test_agreement_is_read_from_the_crowd_not_from_the_ai() -> None:
    # The AI is sure of Shopping, but only 10% of senders said Shopping.
    out = apply_guard(dec(0.9, C.SHOPPING), crowd(20, {C.FOOD_DRINK: 0.8, C.SHOPPING: 0.1}), S)
    assert (out.confidence, out.action) == (Confidence.MEDIUM, Action.SUGGESTED)


def test_a_low_score_is_low_even_with_perfect_crowd_data() -> None:
    out = apply_guard(dec(0.3), CLEAR, S)
    assert (out.confidence, out.category) == (Confidence.LOW, None)


def test_a_medium_score_with_strong_crowd_data_is_suggested() -> None:
    out = apply_guard(dec(0.6), CLEAR, S)
    assert (out.confidence, out.action) == (Confidence.MEDIUM, Action.SUGGESTED)


def test_the_input_decision_is_not_changed() -> None:
    original = dec(0.9)
    apply_guard(original, WEAK, S)
    assert original.category is C.FOOD_DRINK and original.confidence is None


# --- should_promote: stats already include the tap ---

def test_promoted_with_enough_senders_and_agreement() -> None:
    assert should_promote(crowd(6, {C.FOOD_DRINK: 0.6667}), C.FOOD_DRINK, S)


@pytest.mark.parametrize("senders, share", [(5, 0.8), (3, 0.3333), (6, 0.5)])
def test_not_promoted_below_either_threshold(senders: int, share: float) -> None:
    assert not should_promote(crowd(senders, {C.FOOD_DRINK: share}), C.FOOD_DRINK, S)


def test_not_promoted_when_nobody_else_chose_that_category() -> None:
    assert not should_promote(crowd(20, {C.FOOD_DRINK: 0.9}), C.SHOPPING, S)


# --- GuardHandler: reads the crowd from the database by receiver_id ---

def ctx_for(receiver_id: str, decision: Decision) -> PipelineContext:
    bundle = EvidenceBundle(
        transaction=TransactionBlock(
            transaction_id="T1", amount=40000, channel="VIETQR_P2P",
            receiver_display_name="X", transfer_message_clean="", receiver_id=receiver_id),
        time_features=TimeFeatures(hour=12, weekday="Wednesday", is_meal_window=True),
        amount_features=AmountFeatures(),
        allowed_categories=[c.value for c in C],
    )
    return PipelineContext(
        session_id="s", transaction=make_txn(receiver_id=receiver_id),
        bundle=bundle, decision=decision)


@pytest.fixture
def handler(db: Path) -> GuardHandler:
    return GuardHandler(CrowdRepo(db), S)


def test_handler_labels_the_clear_receiver_in_place(handler: GuardHandler) -> None:
    ctx = ctx_for("BANK_970436_0123456789", dec(0.9))
    assert handler.handle(ctx) is ctx
    r = ctx.result
    assert r is not None and ctx.decision is not None
    assert (r.state, r.category, r.is_suggested, r.source) == (
        State.AUTO_LABELED, C.FOOD_DRINK, False, Source.AI)
    assert r.decision is ctx.decision and ctx.decision.confidence is Confidence.HIGH


def test_handler_leaves_the_conflicting_receiver_unclassified(handler: GuardHandler) -> None:
    ctx = ctx_for("BANK_970407_0988777666", dec(0.9))
    handler.handle(ctx)
    assert ctx.result is not None
    assert (ctx.result.state, ctx.result.category) == (State.UNCLASSIFIED, None)


def test_handler_treats_an_unknown_receiver_as_cold_start(handler: GuardHandler) -> None:
    ctx = ctx_for("BANK_970441_0911222333", dec(0.9))
    handler.handle(ctx)
    assert ctx.result is not None and ctx.result.state is State.UNCLASSIFIED


# --- Low keeps quick-pick buttons (the prompt tells the AI to leave them empty at 0.50+) ---

def _alt(category: C, score: float) -> Alternative:
    return Alternative(category=category, score=score)


def test_low_without_buttons_gets_the_ais_pick_and_alternatives() -> None:
    d = dec(0.85).model_copy(update={"alternatives": [
        _alt(C.PERSONAL_TRANSFER, 0.05), _alt(C.SHOPPING, 0.10)]})
    out = apply_guard(d, None, S)  # no crowd data: Low
    assert out.category is None
    assert out.suggested_buttons == [C.FOOD_DRINK, C.SHOPPING, C.PERSONAL_TRANSFER]


def test_low_buttons_fall_back_to_the_crowds_top_labels() -> None:
    out = apply_guard(dec(0.85, category=None), WEAK, S)  # 6 senders: Low
    assert out.suggested_buttons == [C.PERSONAL_TRANSFER, C.FOOD_DRINK, C.SHOPPING]


def test_low_buttons_have_no_repeats_and_at_most_three() -> None:
    d = dec(0.85).model_copy(update={"alternatives": [_alt(C.FOOD_DRINK, 0.9)]})
    out = apply_guard(d, CLEAR.model_copy(update={"distinct_senders": 5}), S)
    assert out.suggested_buttons == [C.FOOD_DRINK, C.PERSONAL_TRANSFER, C.SHOPPING]


def test_low_keeps_the_ais_own_buttons() -> None:
    d = dec(0.3, category=None).model_copy(update={"suggested_buttons": [C.SHOPPING]})
    assert apply_guard(d, None, S).suggested_buttons == [C.SHOPPING]


def test_low_with_nothing_to_suggest_stays_empty() -> None:
    assert apply_guard(dec(0.85, category=None), None, S).suggested_buttons == []


def test_high_and_medium_do_not_get_buttons() -> None:
    assert apply_guard(dec(0.9), CLEAR, S).suggested_buttons == []
    assert apply_guard(dec(0.6), CLEAR, S).suggested_buttons == []


def test_txn_clue_keeps_cold_start_and_conflict_at_suggested() -> None:
    for stats in (None, WEAK, CONFLICTING):
        out = apply_guard(dec(0.7, C.FOOD_DRINK), stats, S, has_txn_clue=True)
        assert (out.confidence, out.action, out.category) == (
            Confidence.MEDIUM, Action.SUGGESTED, C.FOOD_DRINK)


def test_has_informative_txn_clue_filters_generic_messages() -> None:
    for msg in ("", "ck", "chuyen tien", "Chuyển khoản"):
        c = ctx_for("R1", dec(0.7))
        assert c.bundle is not None
        bundle = c.bundle.model_copy(
            update={"transaction": c.bundle.transaction.model_copy(update={"transfer_message_clean": msg})}
        )
        assert not has_informative_txn_clue(bundle)

    c = ctx_for("R1", dec(0.7))
    assert c.bundle is not None
    bundle = c.bundle.model_copy(
        update={"transaction": c.bundle.transaction.model_copy(update={"transfer_message_clean": "pho bo"})}
    )
    assert has_informative_txn_clue(bundle)
