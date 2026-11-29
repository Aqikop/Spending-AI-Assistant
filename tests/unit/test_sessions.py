"""SeedRepo: create, reset, scenarios and the demo clock."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from app.domain.categories import Category
from app.repositories.db import get_conn, init_schema
from app.repositories.memory import MemoryRepo
from app.repositories.seed import SeedRepo
from app.repositories.transactions import TransactionRepo
from app.repositories.users import UserRepo
from scripts.seed import SEED_DIR


def test_ensure_session_loads_the_demo_month_once(seeded: Path) -> None:
    seed, users = SeedRepo(seeded), UserRepo(seeded)
    seed.ensure_session("a")
    users.set_monthly_income("a", 1)
    seed.ensure_session("a")  # must not reload and wipe the edit
    assert len(TransactionRepo(seeded).list("a")) == 63
    assert users.get_profile("a").monthly_income == 1


def test_reset_restores_the_demo_month_for_that_session_only(seeded: Path) -> None:
    seed, txns, memory, users = (
        SeedRepo(seeded), TransactionRepo(seeded), MemoryRepo(seeded), UserRepo(seeded)
    )
    seed.ensure_session("a")
    seed.ensure_session("b")
    extra = txns.list("a")[0]
    new_id = extra.transaction.transaction_id + "_X"
    txns.save("a", extra.model_copy(update={
        "transaction": extra.transaction.model_copy(update={"transaction_id": new_id})}))
    memory.set_label("a", "R_NEW", Category.TRANSPORT)
    users.set_monthly_income("a", 1)
    memory.set_label("b", "R_B", Category.TRANSPORT)

    seed.reset_session("a")

    assert len(txns.list("a")) == 63 and txns.get("a", new_id) is None
    assert memory.get_label("a", "R_NEW") is None
    assert users.get_profile("a").monthly_income == 8_000_000
    with get_conn(seeded) as conn:
        assert conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 2
    assert memory.get_label("b", "R_B") is Category.TRANSPORT  # b was not reset


def test_reset_of_a_session_that_does_not_exist_creates_it(seeded: Path) -> None:
    SeedRepo(seeded).reset_session("fresh")
    assert len(TransactionRepo(seeded).list("fresh")) == 63


def test_unseeded_database_fails_clearly_and_leaves_no_session(tmp_path: Path) -> None:
    empty = tmp_path / "empty.db"
    with get_conn(empty) as conn:
        init_schema(conn)
    with pytest.raises(RuntimeError, match="scripts.seed"):
        SeedRepo(empty).ensure_session("a")
    with get_conn(empty) as conn:
        assert conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 0


def test_scenarios_in_seed_order_and_the_demo_clock(seeded: Path) -> None:
    seed = SeedRepo(seeded)
    expected = [s["scenario_id"] for s in json.loads(
        (SEED_DIR / "scenarios.json").read_text(encoding="utf-8"))]
    assert [s.scenario_id for s in seed.list_scenarios()] == expected and len(expected) == 4
    assert seed.get_scenario(expected[0]) is not None and seed.get_scenario("nope") is None
    assert seed.demo_today() == date(2026, 11, 25)
