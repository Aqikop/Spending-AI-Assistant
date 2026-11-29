"""WP3 routes through the real app: cookie sessions, lookup exit, 503 and 404 bodies."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_labeling_service
from app.domain.errors import AIUnavailableError
from app.domain.models import PipelineContext
from app.main import create_app
from app.pipeline.chain import Handler
from app.repositories.crowd import CrowdRepo
from app.repositories.db import get_conn
from app.repositories.memory import MemoryRepo
from app.repositories.seed import SeedRepo
from app.repositories.transactions import TransactionRepo
from app.repositories.users import UserRepo
from app.services.labeling_service import LabelingService
from tests.unit.factories import make_txn


@pytest.fixture
def client(seeded: Path) -> Iterator[TestClient]:
    with TestClient(create_app()) as c:
        yield c


def post_txn(c: TestClient, txn_id: str, **kw: Any) -> Any:
    return c.post("/transactions", json=make_txn(txn_id, **kw).model_dump(mode="json"))


def test_first_request_sets_a_cookie_and_loads_the_demo_month(client: TestClient) -> None:
    r = client.get("/transactions")
    assert r.status_code == 200 and len(r.json()) == 63
    assert "session_id" in client.cookies
    sid = client.cookies["session_id"]
    client.get("/transactions")
    assert client.cookies["session_id"] == sid  # reused, not re-minted


def test_a_junk_cookie_is_replaced_not_used_as_a_key(client: TestClient, seeded: Path) -> None:
    r = client.get("/transactions", headers={"Cookie": "session_id=../../etc/passwd"})
    assert r.status_code == 200 and len(r.json()) == 63
    assert "passwd" not in r.headers["set-cookie"] and "session_id=" in r.headers["set-cookie"]
    with get_conn(seeded) as conn:
        ids = [row[0] for row in conn.execute("SELECT session_id FROM sessions")]
    assert len(ids) == 1 and "passwd" not in ids[0]


def test_two_browsers_never_see_each_other(seeded: Path) -> None:
    with TestClient(create_app()) as one, TestClient(create_app()) as two:
        assert post_txn(one, "T1", merchant_id="MM_COMTAM_99").status_code == 200
        assert len(one.get("/transactions").json()) == 64
        assert len(two.get("/transactions").json()) == 63


def test_merchant_transaction_is_labeled_by_lookup(client: TestClient) -> None:
    r = post_txn(client, "T1", merchant_id="MM_COMTAM_99")
    assert r.status_code == 200
    assert (r.json()["state"], r.json()["source"]) == ("AUTO_LABELED", "lookup")
    assert client.get("/transactions/T1").json()["bundle"] is None


def test_unlabelable_transaction_is_503_ai_required_and_not_saved(client: TestClient) -> None:
    r = post_txn(client, "T1")
    assert r.status_code == 503 and r.json()["code"] == "AI_REQUIRED"
    assert len(client.get("/transactions").json()) == 63


def test_engine_failure_is_503_ai_unavailable_and_not_saved(seeded: Path) -> None:
    class Down:
        def handle(self, ctx: PipelineContext) -> PipelineContext:
            raise AIUnavailableError("down")

    chain: list[Handler] = [Down()]
    app = create_app()
    app.dependency_overrides[get_labeling_service] = lambda: LabelingService(
        chain, TransactionRepo(seeded), MemoryRepo(seeded), CrowdRepo(seeded),
        UserRepo(seeded), SeedRepo(seeded))
    with TestClient(app) as c:
        r = post_txn(c, "T1")
        assert r.status_code == 503 and r.json() == {"code": "AI_UNAVAILABLE", "message": "down"}
        assert len(c.get("/transactions").json()) == 63


def test_unknown_ids_are_404(client: TestClient) -> None:
    assert client.get("/transactions/nope").status_code == 404
    assert client.post("/scenarios/nope/run").status_code == 404


def test_scenarios_summary_reset_and_profile(client: TestClient) -> None:
    assert len(client.get("/scenarios").json()) == 4
    assert sum(t["total"] for t in client.get("/summary").json()) == 5_410_000
    assert client.get("/profile").json()["monthly_income"] == 8_000_000
    put = client.put("/profile", json={"monthly_income": 9_000_000})
    assert put.json()["monthly_income"] == 9_000_000
    post_txn(client, "T1", merchant_id="MM_COMTAM_99")
    assert client.post("/reset").status_code == 200
    assert len(client.get("/transactions").json()) == 63
    assert client.get("/profile").json()["monthly_income"] == 8_000_000


def test_health_categories_and_vouchers(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok", "run_mode": "live"}
    assert "Food & Drink" in client.get("/categories").json()
    assert len(client.get("/vouchers").json()) == 8
