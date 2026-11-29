"""All thresholds and env vars. Keys listed in tech stack section 9.

shortcut: only run_mode exists, enough for /health and the services. Owner A adds the rest
(thresholds, providers, caps) with their stated reasons.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Settings:
    run_mode: str  # "live" or "replay"


@lru_cache
def get_settings() -> Settings:
    return Settings(run_mode=os.environ.get("RUN_MODE", "live"))
