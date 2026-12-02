"""One real Gemini call, nothing else. Run this before prewarm to catch an API or schema
problem on a single call instead of burning quota on all four scenarios.

Run: uv run python -m scripts.smoke_live
Needs: GEMINI_API_KEY and GEMINI_MODEL set in .env (RUN_MODE is not read here).
Costs up to 2 gateway calls (call 2 only if the model asks for the tool).
"""

from __future__ import annotations

import sys

from app.config import get_settings
from app.domain.errors import AIUnavailableError
from app.engines.factory import build_gateway
from app.engines.live import LiveEngine
from app.engines.tools import build_tool_registry
from app.pipeline.evidence import EvidenceBundleBuilder
from app.repositories.crowd import CrowdRepo
from app.repositories.scenarios import ScenarioRepo
from app.repositories.sessions import SessionRepo
from app.repositories.transactions import TransactionRepo
from app.repositories.users import UserRepo

SESSION_ID = "smoke-test"


def main() -> int:
    settings = get_settings()
    if settings.GEMINI_API_KEY is None:
        print("GEMINI_API_KEY not set. Add it to .env first.", file=sys.stderr)
        return 1

    SessionRepo().ensure(SESSION_ID)
    scenario = ScenarioRepo().get("clear")
    if scenario is None:
        print("seed data missing the 'clear' scenario. Run `python -m scripts.seed` first.", file=sys.stderr)
        return 1

    bundle = EvidenceBundleBuilder(TransactionRepo(), UserRepo()).build(SESSION_ID, scenario.transaction)
    engine = LiveEngine(build_gateway(settings), build_tool_registry(CrowdRepo()), model_id=settings.GEMINI_MODEL)

    print(f"Calling {settings.GEMINI_MODEL} for receiver {scenario.transaction.receiver.receiver_id!r}...")
    try:
        decision = engine.decide(SESSION_ID, bundle)
    except AIUnavailableError as exc:
        print(f"AIUnavailableError: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001 - first live call, show the raw SDK error as-is
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    print(decision.model_dump_json(indent=2))
    print(f"\nused_tool={decision.used_tool}  category={decision.category}  score={decision.confidence_score}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())