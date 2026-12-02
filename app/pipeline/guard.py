"""Policy guard: the AI proposes, code decides.

Level = the score's level, then lowered by caps read from the database (never from the AI):
no crowd data, thin crowd data (< MIN_SENDERS_ASK) and conflict cap at Low; fewer than
MIN_SENDERS_HIGH senders or agreement below MIN_AGREEMENT_HIGH cap at Medium.
Low forces category = None. A Low result keeps quick-pick buttons where it can: if the AI gave none
(it is told to leave them empty when its score is 0.50 or more), they are rebuilt from its own
category and alternatives, then from the crowd's top labels.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from app.domain.models import CrowdStats, Decision, LabeledTransaction, PipelineContext
from app.domain.states import Action, Confidence, Source, action_to_state

if TYPE_CHECKING:
    from app.config import Settings
    from app.domain.categories import Category
    from app.repositories.crowd import CrowdRepo

_ACTION = {
    Confidence.HIGH: Action.AUTO_LABELED,
    Confidence.MEDIUM: Action.SUGGESTED,
    Confidence.LOW: Action.UNCLASSIFIED,
}


def level_from_score(score: float, settings: Settings) -> Confidence:
    if score >= settings.SCORE_HIGH:
        return Confidence.HIGH
    if score >= settings.SCORE_MEDIUM:
        return Confidence.MEDIUM
    return Confidence.LOW


def _is_conflict(crowd: CrowdStats, settings: Settings) -> bool:
    """Top two shares less than CONFLICT_MARGIN apart. Rounded: shares are stored to 4 places."""
    top = sorted(crowd.label_distribution.values(), reverse=True)[:2]
    return len(top) == 2 and round(top[0] - top[1], 4) < settings.CONFLICT_MARGIN


_MAX_BUTTONS = 3  # the tap prompt shows at most this many candidates


def _fallback_buttons(decision: Decision, crowd: CrowdStats | None) -> list[Category]:
    """Candidates for a Low result the AI left without buttons: its pick, its alternatives by
    score, then the crowd's labels by share. Never invents a category, so it can be empty."""
    ranked = sorted(decision.alternatives, key=lambda a: -a.score)
    picks = [decision.category] if decision.category else []
    picks += [a.category for a in ranked]
    if crowd is not None:
        picks += sorted(crowd.label_distribution, key=lambda c: -crowd.label_distribution[c])
    return list(dict.fromkeys(picks))[:_MAX_BUTTONS]  # drops repeats, keeps order


def apply_guard(decision: Decision, crowd: CrowdStats | None, settings: Settings) -> Decision:
    """Return a copy with confidence and action set, and the category cleared on Low."""
    level = level_from_score(decision.confidence_score, settings)
    if (
        crowd is None
        or crowd.distinct_senders < settings.MIN_SENDERS_ASK
        or _is_conflict(crowd, settings)
    ):
        level = Confidence.LOW
    elif level is Confidence.HIGH:
        shares = crowd.label_distribution
        agreement = shares.get(decision.category, 0.0) if decision.category else 0.0
        if (
            crowd.distinct_senders < settings.MIN_SENDERS_HIGH
            or agreement < settings.MIN_AGREEMENT_HIGH
        ):
            level = Confidence.MEDIUM
    category = None if level is Confidence.LOW else decision.category
    update: dict[str, object] = {
        "confidence": level, "action": _ACTION[level], "category": category}
    if level is Confidence.LOW and not decision.suggested_buttons:
        update["suggested_buttons"] = _fallback_buttons(decision, crowd)
    return decision.model_copy(update=update)


def should_promote(stats: CrowdStats, category: Category, settings: Settings) -> bool:
    """stats already include the user's tap. Promote only if that category is still healthy."""
    return (
        stats.distinct_senders >= settings.PROMOTION_MIN_SENDERS
        and stats.label_distribution.get(category, 0.0) >= settings.PROMOTION_MIN_AGREEMENT
    )


def stats_with_tap(stats: CrowdStats | None, category: Category) -> CrowdStats:
    """What the crowd data would be with one more sender who chose `category`. Writes nothing.

    Counts are recovered from the stored shares (count / senders), then shares are redone the
    way CrowdRepo.get_stats does it, to 4 places.
    """
    if stats is None:
        return CrowdStats(distinct_senders=1, label_distribution={category: 1.0})
    old = stats.distinct_senders
    counts = {c: round(share * old) for c, share in stats.label_distribution.items()}
    counts[category] = counts.get(category, 0) + 1
    new = old + 1
    shares = {c: round(n / new, 4) for c, n in sorted(counts.items(), key=lambda x: -x[1])}
    return stats.model_copy(update={"distinct_senders": new, "label_distribution": shares})


class GuardHandler:
    """Last handler for AI decisions. Always sets ctx.result, so the chain always ends here."""

    def __init__(self, crowd: CrowdRepo, settings: Settings) -> None:
        self._crowd = crowd
        self._settings = settings

    def handle(self, ctx: PipelineContext) -> PipelineContext:
        if ctx.bundle is None or ctx.decision is None:
            raise RuntimeError("GuardHandler ran before the evidence and decision handlers")
        stats = self._crowd.get_stats(ctx.session_id, ctx.bundle.transaction.receiver_id)
        decision = apply_guard(ctx.decision, stats, self._settings)
        assert decision.action is not None  # apply_guard always sets it
        state, is_suggested = action_to_state(decision.action)
        ctx.decision = decision
        ctx.result = LabeledTransaction(
            transaction=ctx.transaction, state=state, category=decision.category,
            is_suggested=is_suggested, source=Source.AI, decision=decision,
        )
        return ctx
