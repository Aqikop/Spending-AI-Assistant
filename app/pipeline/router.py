"""RouterHandler: merchant_id, then MCC lookup. No match passes on."""
 
from __future__ import annotations
 
from typing import TYPE_CHECKING
 
from app.domain.models import LabeledTransaction, PipelineContext
from app.domain.states import Source, State
 
if TYPE_CHECKING:
    from app.repositories.merchants import MerchantRepo
 
 
class RouterHandler:
    def __init__(self, merchants: MerchantRepo) -> None:
        self._merchants = merchants
 
    def handle(self, ctx: PipelineContext) -> PipelineContext:
        receiver = ctx.transaction.receiver
        category = None
        if receiver.merchant_id:
            category = self._merchants.lookup_merchant(receiver.merchant_id)
        if category is None and receiver.mcc:  # unknown merchant_id still gets the MCC try
            category = self._merchants.lookup_mcc(receiver.mcc)
        if category is None:
            return ctx
        ctx.result = LabeledTransaction(
            transaction=ctx.transaction, state=State.AUTO_LABELED, category=category,
            source=Source.LOOKUP,
        )
        return ctx