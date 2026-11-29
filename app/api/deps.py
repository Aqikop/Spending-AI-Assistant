"""get_session_id (cookie) and service providers."""

import re
from uuid import uuid4

from fastapi import Request, Response

from app.advice.generator import build_advice_generator
from app.config import get_settings
from app.pipeline.memory import UserMemoryHandler
from app.pipeline.router import RouterHandler
from app.repositories.crowd import CrowdRepo
from app.repositories.memory import MemoryRepo
from app.repositories.merchants import MerchantRepo
from app.repositories.seed import SeedRepo
from app.repositories.transactions import TransactionRepo
from app.repositories.users import UserRepo
from app.repositories.vouchers import VoucherRepo
from app.services.advice_service import AdviceService
from app.services.labeling_service import LabelingService

SESSION_COOKIE = "session_id"
_VALID_ID = re.compile(r"[0-9a-f]{32}")  # only ids we minted: a junk cookie never becomes a key


def get_session_id(request: Request, response: Response) -> str:
    """Read the cookie or mint a session, and make sure its demo month exists. Idempotent."""
    session_id = request.cookies.get(SESSION_COOKIE, "")
    if not _VALID_ID.fullmatch(session_id):
        session_id = uuid4().hex
        response.set_cookie(SESSION_COOKIE, session_id, httponly=True, samesite="lax")
    SeedRepo().ensure_session(session_id)
    return session_id


def get_labeling_service() -> LabelingService:
    memory = MemoryRepo()
    return LabelingService(
        handlers=[RouterHandler(MerchantRepo()), UserMemoryHandler(memory)],
        transactions=TransactionRepo(), memory=memory, crowd=CrowdRepo(), users=UserRepo(),
        seed=SeedRepo(),
    )


def get_advice_service() -> AdviceService:
    settings = get_settings()
    return AdviceService(
        TransactionRepo(), UserRepo(), VoucherRepo(),
        build_advice_generator(settings.run_mode), settings,
    )
