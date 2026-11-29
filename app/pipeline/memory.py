"""UserMemoryHandler: a label this user saved for this receiver exits here, before any AI."""
 
from __future__ import annotations
 
from typing import TYPE_CHECKING
 
from app.domain.models import LabeledTransaction, PipelineContext
from app.domain.states import Source, State
 
if TYPE_CHECKING:
    from app.repositories.memory import MemoryRepo
 
 
class UserMemoryHandler:
    def __init__(self, memory: MemoryRepo) -> None:
        self._memory = memory
 
    def handle(self, ctx: PipelineContext) -> PipelineContext:
        receiver_id = ctx.transaction.receiver.receiver_id
        category = self._memory.get_label(ctx.session_id, receiver_id)
        if category is None:
            return ctx
        ctx.result = LabeledTransaction(
            transaction=ctx.transaction, state=State.AUTO_LABELED, category=category,
            source=Source.MEMORY,
        )
        return ctx