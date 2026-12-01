"""FastAPI routes. Thin: each handler calls one service or repository method."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.api.deps import (
    get_advice_service,
    get_labeling_service,
    get_merchant_repo,
    get_session_id,
)
from app.domain.models import (
    AdviceOut,
    AgingIn,
    CategoryTotalOut,
    ErrorOut,
    HealthOut,
    LabeledTransaction,
    LabelIn,
    MccOut,
    MerchantOut,
    PendingItemOut,
    ProfileIn,
    ProfileOut,
    ScenarioOut,
    TransactionDetailOut,
    TransactionIn,
    VoucherOut,
)
from app.repositories.merchants import MerchantRepo
from app.services.advice_service import AdviceService
from app.services.labeling_service import LabelingService

router = APIRouter()
SessionId = Annotated[str, Depends(get_session_id)]
Labeling = Annotated[LabelingService, Depends(get_labeling_service)]
Advice = Annotated[AdviceService, Depends(get_advice_service)]
Merchants = Annotated[MerchantRepo, Depends(get_merchant_repo)]

AI_ERRORS: dict[int | str, dict[str, Any]] = {503: {"model": ErrorOut}}


@router.get("/health")
def health() -> HealthOut: ...


@router.get("/categories")
def list_categories() -> list[str]: ...


@router.get("/merchants")
def list_merchants(repo: Merchants) -> list[MerchantOut]:
    """List all registered MoMo merchants from the shared database."""
    return repo.list_merchants()


@router.get("/mcc")
def list_mcc(repo: Merchants) -> list[MccOut]:
    """List all supported business types (MCC codes) from the shared database."""
    return repo.list_mcc()


@router.get("/scenarios")
def list_scenarios(service: Labeling) -> list[ScenarioOut]: ...


@router.post("/scenarios/{scenario_id}/run", responses=AI_ERRORS)
def run_scenario(
    scenario_id: str, session_id: SessionId, service: Labeling
) -> LabeledTransaction: ...


@router.post("/transactions", responses=AI_ERRORS)
def submit_transaction(
    body: TransactionIn, session_id: SessionId, service: Labeling
) -> LabeledTransaction: ...


@router.get("/transactions")
def list_transactions(session_id: SessionId, service: Labeling) -> list[LabeledTransaction]: ...


@router.get("/transactions/{transaction_id}")
def get_transaction_detail(
    transaction_id: str, session_id: SessionId, service: Labeling
) -> TransactionDetailOut: ...


@router.get("/pending")
def list_pending(session_id: SessionId, service: Labeling) -> list[PendingItemOut]: ...


@router.post("/labels")
def submit_label(
    body: LabelIn, session_id: SessionId, service: Labeling
) -> LabeledTransaction: ...


@router.get("/summary")
def spending_summary(session_id: SessionId, service: Labeling) -> list[CategoryTotalOut]: ...


@router.post("/aging/fast-forward")
def fast_forward_aging(
    body: AgingIn, session_id: SessionId, service: Labeling
) -> list[LabeledTransaction]: ...


@router.post("/reset")
def reset_session(session_id: SessionId, service: Labeling) -> None: ...


@router.post("/advice", responses=AI_ERRORS)
def request_advice(session_id: SessionId, service: Advice) -> AdviceOut: ...


@router.get("/vouchers")
def list_vouchers(service: Advice) -> list[VoucherOut]: ...


@router.get("/profile")
def get_profile(session_id: SessionId, service: Advice) -> ProfileOut: ...


@router.put("/profile")
def update_profile(
    body: ProfileIn, session_id: SessionId, service: Advice
) -> ProfileOut: ...
