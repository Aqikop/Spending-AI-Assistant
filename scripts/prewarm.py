"""Pre-records live AI answers for replay mode: the 4 seeded scenarios.

Writes the pre-guard Decision (the engine's own proposal). The real GuardHandler still
runs on top of a replayed decision in the normal chain, so this must NOT apply the guard.

Run: uv run python -m scripts.prewarm
Budget: up to 2 gateway calls per scenario (tool path) = up to 8 total.
Stops on the first failure (likely the daily cap) and keeps whatever already wrote to
disk, so a second run only redoes the missing receivers.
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

SESSION_ID = "prewarm"


def prewarm_scenarios() -> list[str]:
    """Writes RECORDED_DIR/decisions/<receiver_id>.json for each scenario. Returns the
    receiver_ids written this run (fewer than 4 means it stopped early)."""
    settings = get_settings()
    out_dir = settings.RECORDED_DIR / "decisions"
    out_dir.mkdir(parents=True, exist_ok=True)

    SessionRepo().ensure(SESSION_ID)
    builder = EvidenceBundleBuilder(TransactionRepo(), UserRepo())
    engine = LiveEngine(build_gateway(settings), build_tool_registry(CrowdRepo()), model_id=settings.GEMINI_MODEL)

    written: list[str] = []
    for scenario in ScenarioRepo().list_all():
        receiver_id = scenario.transaction.receiver.receiver_id
        bundle = builder.build(SESSION_ID, scenario.transaction)
        print(f"[{scenario.scenario_id}] calling {settings.GEMINI_MODEL} for receiver {receiver_id!r}...")
        try:
            decision = engine.decide(SESSION_ID, bundle)
        except AIUnavailableError as exc:
            print(f"  stopped: {exc}", file=sys.stderr)
            break
        path = out_dir / f"{receiver_id}.json"
        path.write_text(decision.model_dump_json(indent=2), encoding="utf-8")
        written.append(receiver_id)
        print(f"  wrote {path}")
    return written


def prewarm_advice() -> None:
    # Blocked on role C's advice/tables.py and advice/validator.py (AdviceService.get_advice
    # still raises NotImplementedError). Nothing to record until that lands.
    print("skipping advice: AdviceService.get_advice is not implemented yet (WP7)")


def main() -> int:
    if get_settings().GEMINI_API_KEY is None:
        print("GEMINI_API_KEY not set. Add it to .env first.", file=sys.stderr)
        return 1
    written = prewarm_scenarios()
    prewarm_advice()
    print(f"\n{len(written)}/4 scenarios recorded.")
    return 0 if len(written) == 4 else 1


if __name__ == "__main__":
    raise SystemExit(main())