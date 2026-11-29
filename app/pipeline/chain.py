"""Handler protocol and run_chain. build_chain arrives with the AI step (owner A)."""

from __future__ import annotations

from typing import Protocol

from app.domain.errors import AIRequiredError
from app.domain.models import PipelineContext


class Handler(Protocol):
    def handle(self, ctx: PipelineContext) -> PipelineContext:
        """Set ctx.result to stop the chain, or return ctx to pass it on."""
        ...


def run_chain(ctx: PipelineContext, handlers: list[Handler]) -> PipelineContext:
    """Returns the final ctx, not only the result: the service also saves ctx.bundle."""
    for handler in handlers:
        ctx = handler.handle(ctx)
        if ctx.result is not None:
            return ctx
    # Until the AI handlers are added, a transaction that lookup and memory cannot label ends here.
    raise AIRequiredError("AI required: no merchant, MCC or saved label for this receiver")
