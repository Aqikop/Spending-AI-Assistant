from __future__ import annotations

from datetime import date, timedelta

import pytest

from app.domain.categories import Category, allowed_categories
from app.domain.models import (
    AmountFeatures, CrowdStats, EvidenceBundle, TimeFeatures, TransactionBlock,
)
from app.llm.budget import DailyBudget
from app.llm.cache import ResponseCache, bundle_cache_key, tool_result_key


def make_bundle(receiver_id: str = "R1", message: str = "chuyen tien") -> EvidenceBundle:
    return EvidenceBundle(
        transaction=TransactionBlock(
            transaction_id="T1", amount=45000, channel="VIETQR_P2P", receiver_display_name="A",
            transfer_message_clean=message, receiver_id=receiver_id),
        time_features=TimeFeatures(hour=12, weekday="Wednesday", is_meal_window=True),
        amount_features=AmountFeatures(),
        allowed_categories=allowed_categories(),
    )


# ---- DailyBudget

def test_budget_allows_up_to_the_limit_then_refuses() -> None:
    b = DailyBudget(2)
    assert [b.try_consume() for _ in range(3)] == [True, True, False]
    assert b.remaining == 0


def test_budget_zero_limit_refuses_everything() -> None:
    assert DailyBudget(0).try_consume() is False


def test_budget_negative_limit_is_rejected() -> None:
    with pytest.raises(ValueError):
        DailyBudget(-1)


def test_budget_resets_on_a_new_day() -> None:
    today = [date(2026, 11, 30)]
    b = DailyBudget(1, today=lambda: today[0])
    assert b.try_consume() is True and b.try_consume() is False
    today[0] += timedelta(days=1)
    assert b.try_consume() is True


# ---- keys

def test_same_bundle_same_key() -> None:
    assert bundle_cache_key(make_bundle()) == bundle_cache_key(make_bundle())


def test_different_receiver_id_gives_different_key() -> None:
    assert bundle_cache_key(make_bundle("R1")) != bundle_cache_key(make_bundle("R2"))


def test_different_content_gives_different_key() -> None:
    assert bundle_cache_key(make_bundle(message="a")) != bundle_cache_key(make_bundle(message="b"))


def test_salt_changes_the_key() -> None:
    b = make_bundle()
    assert bundle_cache_key(b, "v1:gemini") != bundle_cache_key(b, "v2:gemini")


def test_tool_key_depends_on_stats() -> None:
    k = bundle_cache_key(make_bundle())
    s1 = CrowdStats(distinct_senders=10, label_distribution={Category.FOOD_DRINK: 0.7})
    s2 = CrowdStats(distinct_senders=11, label_distribution={Category.FOOD_DRINK: 0.7})
    assert tool_result_key(k, s1) == tool_result_key(k, s1)
    assert len({tool_result_key(k, s1), tool_result_key(k, s2), tool_result_key(k, None)}) == 3
    assert tool_result_key(k, None).startswith(k)


# ---- ResponseCache

def test_cache_miss_returns_none() -> None:
    assert ResponseCache().get("x") is None


def test_cache_round_trip_is_a_copy() -> None:
    c = ResponseCache()
    c.put("k", {"a": [1]})
    got = c.get("k")
    assert got == {"a": [1]}
    got["a"].append(2)  # type: ignore[index]
    assert c.get("k") == {"a": [1]}


def test_cache_evicts_the_least_recently_used() -> None:
    c = ResponseCache(max_entries=2)
    c.put("a", {"v": 1})
    c.put("b", {"v": 2})
    c.get("a")  # a is now newer than b
    c.put("c", {"v": 3})
    assert c.get("b") is None and c.get("a") == {"v": 1} and len(c) == 2


def test_cache_rejects_bad_size() -> None:
    with pytest.raises(ValueError):
        ResponseCache(max_entries=0)