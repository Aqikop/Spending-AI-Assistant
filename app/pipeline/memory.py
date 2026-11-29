"""UserMemoryHandler: saved label for this receiver."""

from __future__ import annotations

from app.domain.models import LabeledTransaction, PipelineContext
from app.domain.states import Source, State
from app.repositories.memory import MemoryRepo


class UserMemoryHandler:
    def __init__(self, memory: MemoryRepo) -> None:
        self._memory = memory

    def handle(self, ctx: PipelineContext) -> PipelineContext:
        category = self._memory.get_label(ctx.session_id, ctx.transaction.receiver.receiver_id)
        if category is not None:
            ctx.result = LabeledTransaction(
                transaction=ctx.transaction, state=State.AUTO_LABELED,
                category=category, source=Source.MEMORY,
            )
        return ctx
