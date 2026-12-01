"""AI call for advice and voucher picks, through LLMGateway."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from app.config import get_settings
from app.domain.models import AdviceDraft, AdviceSummary, VoucherOut

if TYPE_CHECKING:
    from app.llm.gateway import LLMGateway


class AdviceGenerator(Protocol):
    def generate(self, summary: AdviceSummary, vouchers: list[VoucherOut]) -> AdviceDraft: ...


class LiveAdviceGenerator:
    def __init__(self, gateway: LLMGateway) -> None:
        self._gateway = gateway

    def generate(self, summary: AdviceSummary, vouchers: list[VoucherOut]) -> AdviceDraft:
        raise NotImplementedError("WP7, owner A")


class ReplayAdviceGenerator:
    def __init__(self, fixtures_path: Path) -> None:
        self._path = fixtures_path

    def generate(self, summary: AdviceSummary, vouchers: list[VoucherOut]) -> AdviceDraft:
        raise NotImplementedError("WP7, owner A")




def build_advice_generator(run_mode: str) -> AdviceGenerator:
    """Replay only until WP7; run_mode is ignored on purpose."""
    return ReplayAdviceGenerator(get_settings().RECORDED_DIR)