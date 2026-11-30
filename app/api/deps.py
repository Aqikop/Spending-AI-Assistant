"""get_session_id (cookie) and service providers."""

from __future__ import annotations

from fastapi import Request, Response

from app.repositories.merchants import MerchantRepo
from app.services.advice_service import AdviceService
from app.services.labeling_service import LabelingService


def get_session_id(request: Request, response: Response) -> str: ...
def get_labeling_service() -> LabelingService: ...
def get_advice_service() -> AdviceService: ...


def get_merchant_repo() -> MerchantRepo:
    """Provide read-only MerchantRepo backed by the shared seed tables."""
    return MerchantRepo()
