"""get_session_id (cookie) and service providers."""

import re
from uuid import uuid4

from fastapi import Request, Response

from app.advice.generator import build_advice_generator
from app.config import get_settings
from app.pipeline.chain import build_chain
from app.repositories.crowd import CrowdRepo
from app.repositories.memory import MemoryRepo
from app.repositories.merchants import MerchantRepo
from app.repositories.meta import MetaRepo
from app.repositories.scenarios import ScenarioRepo
from app.repositories.sessions import SessionRepo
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
    SessionRepo().ensure(session_id)
    return session_id


def get_labeling_service() -> LabelingService:
    memory, crowd = MemoryRepo(), CrowdRepo()
    handlers = build_chain(get_settings(), None, None, MerchantRepo(), memory, crowd)
    return LabelingService(
        handlers, TransactionRepo(), memory, crowd, UserRepo(), SessionRepo(), ScenarioRepo(),
        MetaRepo(),
    )


def get_advice_service() -> AdviceService:
    settings = get_settings()
    return AdviceService(
        TransactionRepo(), UserRepo(), VoucherRepo(),
        build_advice_generator(settings.RUN_MODE), settings,
    )

def get_merchant_repo() -> MerchantRepo:
     return MerchantRepo()

