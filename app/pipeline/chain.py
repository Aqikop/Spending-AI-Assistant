"""Handler protocol, build_chain, run_chain.
 
Order: Router -> User memory -> Evidence -> Decision -> Guard. Each handler either sets
ctx.result (the chain stops) or returns ctx unchanged for the next one.
"""
 
from __future__ import annotations
 
from typing import TYPE_CHECKING, Protocol
 
from app.domain.models import LabeledTransaction, PipelineContext
from app.pipeline.memory import UserMemoryHandler
from app.pipeline.router import RouterHandler
 
if TYPE_CHECKING:
    from app.config import Settings
    from app.engines.base import DecisionEngine
    from app.repositories.crowd import CrowdRepo
    from app.repositories.memory import MemoryRepo
    from app.repositories.merchants import MerchantRepo
 
 
class Handler(Protocol):
    def handle(self, ctx: PipelineContext) -> PipelineContext:
        """Set ctx.result to stop the chain, or return ctx to pass it on."""
        ...
 
 
class ChainIncompleteError(RuntimeError):
    """No handler produced a result. In a complete chain the guard always does, so this is a
    wiring bug. Until M2 adds the AI handlers it is also what a P2P transaction hits."""
 
 
def build_chain(
    settings: Settings,
    engine: DecisionEngine | None,
    builder: object | None,
    merchants: MerchantRepo,
    memory: MemoryRepo,
    crowd: CrowdRepo,
) -> list[Handler]:
    """M1: deterministic handlers only. engine, builder, crowd and settings are taken now so
    callers do not change when M2 appends the rest:
        EvidenceHandler(builder), DecisionHandler(engine), GuardHandler(crowd, settings)
    TODO(M2): type builder as EvidenceBundleBuilder and drop the Nones."""
    return [RouterHandler(merchants), UserMemoryHandler(memory)]
 
 
def run_chain(ctx: PipelineContext, handlers: list[Handler]) -> LabeledTransaction:
    """Run handlers in order until one sets ctx.result. Saves nothing: the caller saves the
    result, so an AI error raised mid-chain leaves the database untouched (rule 10)."""
    for handler in handlers:
        ctx = handler.handle(ctx)
        if ctx.result is not None:
            return ctx.result
    raise ChainIncompleteError(f"{ctx.transaction.transaction_id}: no handler labeled it")