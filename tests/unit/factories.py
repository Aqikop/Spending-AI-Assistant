from __future__ import annotations

from datetime import datetime

from app.domain.models import Receiver, Sender, TransactionIn


def make_txn(
    txn_id: str,
    receiver_id: str = "BANK_970000_0000000001",
    merchant_id: str | None = None,
    mcc: str | None = None,
    timestamp: str = "2026-11-25T10:00:00+07:00",
) -> TransactionIn:
    return TransactionIn(
        transaction_id=txn_id,
        timestamp=datetime.fromisoformat(timestamp),
        amount=50_000,
        channel="MOMO_MERCHANT",
        sender=Sender(user_id="USER_001"),
        receiver=Receiver(
            receiver_id=receiver_id, display_name="SOMEONE", merchant_id=merchant_id, mcc=mcc
        ),
    )
