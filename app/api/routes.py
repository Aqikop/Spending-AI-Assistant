"""FastAPI routes. Thin: each handler calls one service method."""

from __future__ import annotations

import re
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_advice_service, get_labeling_service, get_merchant_repo, get_session_id
from app.config import get_settings
from app.domain.categories import Category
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
from app.services.errors import NotFoundError
from app.services.labeling_service import LabelingService

router = APIRouter()
SessionId = Annotated[str, Depends(get_session_id)]
Labeling = Annotated[LabelingService, Depends(get_labeling_service)]
Advice = Annotated[AdviceService, Depends(get_advice_service)]
Merchants = Annotated[MerchantRepo, Depends(get_merchant_repo)]

AI_ERRORS: dict[int | str, dict[str, Any]] = {503: {"model": ErrorOut}}


@router.get("/health")
def health() -> HealthOut:
    return HealthOut(status="ok", run_mode=get_settings().RUN_MODE)


@router.get("/categories")
def list_categories() -> list[str]:
    return [c.value for c in Category]


@router.get("/scenarios")
def list_scenarios(service: Labeling) -> list[ScenarioOut]:
    return service.list_scenarios()


@router.post("/scenarios/{scenario_id}/run", responses=AI_ERRORS)
def run_scenario(scenario_id: str, session_id: SessionId, service: Labeling) -> LabeledTransaction:
    try:
        return service.run_scenario(session_id, scenario_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/transactions", responses=AI_ERRORS)
def submit_transaction(body: TransactionIn, session_id: SessionId, service: Labeling) -> LabeledTransaction:
    return service.label_transaction(session_id, body)


@router.get("/transactions")
def list_transactions(session_id: SessionId, service: Labeling) -> list[LabeledTransaction]:
    return service.list_transactions(session_id)


@router.get("/transactions/{transaction_id}")
def get_transaction_detail(transaction_id: str, session_id: SessionId, service: Labeling) -> TransactionDetailOut:
    try:
        return service.get_transaction_detail(session_id, transaction_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/pending")
def list_pending(session_id: SessionId, service: Labeling) -> list[PendingItemOut]:
    return service.list_pending(session_id)


@router.post("/labels")
def submit_label(body: LabelIn, session_id: SessionId, service: Labeling) -> LabeledTransaction:
    try:
        return service.apply_user_label(session_id, body)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/summary")
def spending_summary(session_id: SessionId, service: Labeling) -> list[CategoryTotalOut]:
    return service.spending_summary(session_id)


@router.post("/aging/fast-forward")
def fast_forward_aging(body: AgingIn, session_id: SessionId, service: Labeling) -> list[LabeledTransaction]:
    return service.age_unclassified(session_id, body.days)


@router.post("/reset")
def reset_session(session_id: SessionId, service: Labeling) -> None:
    service.reset_session(session_id)


@router.post("/advice", responses=AI_ERRORS)
def request_advice(session_id: SessionId, service: Advice, month: str | None = None) -> AdviceOut:
    if month is not None and not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month):
        raise HTTPException(status_code=422, detail="month must be YYYY-MM")
    return service.get_advice(session_id, month=month)


@router.get("/vouchers")
def list_vouchers(service: Advice) -> list[VoucherOut]:
    return service.list_vouchers()


@router.get("/profile")
def get_profile(session_id: SessionId, service: Advice) -> ProfileOut:
    return service.get_profile(session_id)


@router.put("/profile")
def update_profile(body: ProfileIn, session_id: SessionId, service: Advice) -> ProfileOut:
    return service.update_profile(session_id, body)


@router.get("/merchants")
def list_merchants(repo: Merchants) -> list[MerchantOut]:
    return repo.list_merchants()


@router.get("/mcc")
def list_mcc(repo: Merchants) -> list[MccOut]:
    return repo.list_mcc()