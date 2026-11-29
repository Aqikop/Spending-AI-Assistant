"""RouterHandler: merchant_id, then MCC lookup."""

from __future__ import annotations

from app.domain.models import LabeledTransaction, PipelineContext
from app.domain.states import Source, State
from app.repositories.merchants import MerchantRepo


class RouterHandler:
    def __init__(self, merchants: MerchantRepo) -> None:
        self._merchants = merchants

    def handle(self, ctx: PipelineContext) -> PipelineContext:
        receiver = ctx.transaction.receiver
        category = None
        if receiver.merchant_id:
            category = self._merchants.lookup_merchant(receiver.merchant_id)
        if category is None and receiver.mcc:
            category = self._merchants.lookup_mcc(receiver.mcc)
        if category is not None:
            ctx.result = LabeledTransaction(
                transaction=ctx.transaction, state=State.AUTO_LABELED,
                category=category, source=Source.LOOKUP,
            )
        return ctx
