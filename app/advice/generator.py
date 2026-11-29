"""AI call for advice and voucher picks, through LLMGateway."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from app.domain.models import AdviceDraft, AdviceSummary, VoucherOut

if TYPE_CHECKING:
    from app.llm.gateway import LLMGateway


class AdviceGenerator(Protocol):
    def generate(self, summary: AdviceSummary, vouchers: list[VoucherOut]) -> AdviceDraft: ...


class LiveAdviceGenerator:
    def __init__(self, gateway: LLMGateway) -> None: ...

    def generate(self, summary: AdviceSummary, vouchers: list[VoucherOut]) -> AdviceDraft:
        """One call through the gateway, schema-checked, one retry on bad JSON, then AIUnavailableError."""
        raise NotImplementedError("WP7, owner A")


class ReplayAdviceGenerator:
    def __init__(self, fixtures_path: Path) -> None: ...

    def generate(self, summary: AdviceSummary, vouchers: list[VoucherOut]) -> AdviceDraft:
        """Stored first-load advice. Raises AIRequiredError for anything else."""
        raise NotImplementedError("WP7, owner A")


def build_advice_generator(run_mode: str) -> AdviceGenerator:
    """Stopgap, owner A: live mode returns LiveAdviceGenerator(gateway), replay this one."""
    return ReplayAdviceGenerator(Path("data/replay/advice.json"))
