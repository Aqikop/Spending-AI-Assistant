"""Shared test builder for a transaction. Channel follows what the receiver carries."""

from __future__ import annotations

from app.domain.models import TransactionIn


def make_txn(
    transaction_id: str = "T1",
    *,
    merchant_id: str | None = None,
    mcc: str | None = None,
    receiver_id: str = "RCV_X",
    timestamp: str = "2026-11-25T12:00:00+07:00",
    amount: int = 40000,
) -> TransactionIn:
    channel = "MOMO_MERCHANT" if merchant_id else "VIETQR_MERCHANT" if mcc else "VIETQR_P2P"
    return TransactionIn.model_validate({
        "transaction_id": transaction_id, "timestamp": timestamp, "amount": amount,
        "channel": channel, "sender": {"user_id": "USER_001"},
        "receiver": {"receiver_id": receiver_id, "display_name": "X",
                     "merchant_id": merchant_id, "mcc": mcc},
    })
