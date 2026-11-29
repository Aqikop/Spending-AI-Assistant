"""get_session_id (cookie) and service providers."""

from __future__ import annotations

from app.repositories.merchants import MerchantRepo


def get_merchant_repo() -> MerchantRepo:
    """Provide read-only MerchantRepo backed by the shared seed tables."""
    return MerchantRepo()
