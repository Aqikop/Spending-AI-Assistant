"""FastAPI routes. Thin: each handler delegates directly to one repo or service."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_merchant_repo
from app.domain.models import MccOut, MerchantOut
from app.repositories.merchants import MerchantRepo

router = APIRouter()
Merchants = Annotated[MerchantRepo, Depends(get_merchant_repo)]


@router.get("/merchants")
def list_merchants(repo: Merchants) -> list[MerchantOut]:
    """List all registered MoMo merchants from the shared database."""
    return repo.list_merchants()


@router.get("/mcc")
def list_mcc(repo: Merchants) -> list[MccOut]:
    """List all supported business types (MCC codes) from the shared database."""
    return repo.list_mcc()
