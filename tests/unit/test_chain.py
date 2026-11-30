"""Deterministic path: router (merchant, then MCC) and user memory, through run_chain."""
 
from __future__ import annotations
 
from pathlib import Path
 
import pytest
 
from app.config import Settings
from app.domain.categories import Category
from app.domain.models import PipelineContext, TransactionIn
from app.domain.states import Source, State
from app.pipeline.chain import ChainIncompleteError, Handler, build_chain, run_chain
from app.repositories.crowd import CrowdRepo
from app.repositories.memory import MemoryRepo
from app.repositories.merchants import MerchantRepo
from app.repositories.sessions import SessionRepo
from app.repositories.transactions import TransactionRepo
 
RENT_RECEIVER = "BANK_970422_0987000111"
 
 
def make_txn(merchant_id: str | None = None, mcc: str | None = None,
             receiver_id: str = "RCV_X") -> TransactionIn:
    channel = "MOMO_MERCHANT" if merchant_id else "VIETQR_MERCHANT" if mcc else "VIETQR_P2P"
    return TransactionIn.model_validate({
        "transaction_id": "T1", "timestamp": "2026-11-25T12:00:00+07:00", "amount": 40000,
        "channel": channel, "sender": {"user_id": "USER_001"},
        "receiver": {"receiver_id": receiver_id, "display_name": "X",
                     "merchant_id": merchant_id, "mcc": mcc},
    })
 
 
@pytest.fixture
def chain(db: Path) -> list[Handler]:
    SessionRepo(db).ensure("s")
    return build_chain(Settings(_env_file=None), None, None,  # type: ignore[call-arg]
                       MerchantRepo(db), MemoryRepo(db), CrowdRepo(db))
 
 
def run(t: TransactionIn, handlers: list[Handler]) -> tuple[State, Category | None, Source]:
    r = run_chain(PipelineContext(session_id="s", transaction=t), handlers)
    return r.state, r.category, r.source
 
 
def test_known_merchant_is_looked_up(chain: list[Handler]) -> None:
    assert run(make_txn(merchant_id="MM_COMTAM_99"), chain) == (
        State.AUTO_LABELED, Category.FOOD_DRINK, Source.LOOKUP)
 
 
def test_known_mcc_is_looked_up(chain: list[Handler]) -> None:
    assert run(make_txn(mcc="5812"), chain)[2] is Source.LOOKUP
 
 
def test_unknown_merchant_falls_back_to_mcc(chain: list[Handler]) -> None:
    assert run(make_txn(merchant_id="MM_NOPE", mcc="5812"), chain)[1] is Category.FOOD_DRINK
 
 
def test_saved_memory_exits_before_ai(chain: list[Handler]) -> None:
    assert run(make_txn(receiver_id=RENT_RECEIVER), chain) == (
        State.AUTO_LABELED, Category.HOUSING_RENT, Source.MEMORY)
 
 
def test_merchant_lookup_beats_memory(db: Path, chain: list[Handler]) -> None:
    MemoryRepo(db).set_label("s", "RCV_SHOP", Category.OTHER)
    t = make_txn(merchant_id="MM_COMTAM_99", receiver_id="RCV_SHOP")
    assert run(t, chain)[2] is Source.LOOKUP
 
 
def test_memory_is_per_session(db: Path, chain: list[Handler]) -> None:
    SessionRepo(db).delete("s")
    SessionRepo(db).ensure("s")  # fresh copy still has the demo memory
    MemoryRepo(db).delete_session("s")
    with pytest.raises(ChainIncompleteError):
        run(make_txn(receiver_id=RENT_RECEIVER), chain)
 
 
def test_unknown_p2p_reaches_end_of_m1_chain_and_nothing_is_saved(
    db: Path, chain: list[Handler]
) -> None:
    with pytest.raises(ChainIncompleteError):
        run(make_txn(receiver_id="BANK_NEVER_SEEN"), chain)
    assert TransactionRepo(db).get("s", "T1") is None