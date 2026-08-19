"""The check registry.

Every check is a module exposing `NAME` and `run(opportunity) -> Signal`. A new
check is a new module and one line here, which is the whole extension story.

Order matters only for reading. Scoring is order-independent by construction,
because each signal carries its own weight.
"""

from __future__ import annotations

from types import ModuleType

from . import authenticity, contention, manipulation, provenance, saturation
from ..signals import Assessment, Opportunity, Signal, Verdict

REGISTRY: list[ModuleType] = [
    authenticity,
    saturation,
    provenance,
    contention,
    manipulation,
]


def names() -> list[str]:
    return [module.NAME for module in REGISTRY]


def assess(opportunity: Opportunity, only: list[str] | None = None) -> Assessment:
    """Run every check against one opportunity and collect what they found.

    A check that raises is recorded as UNKNOWN rather than allowed to abort the
    assessment. One broken probe must never make an opportunity look clean.
    """
    assessment = Assessment(opportunity=opportunity)
    for module in REGISTRY:
        if only and module.NAME not in only:
            continue
        try:
            assessment.signals.append(module.run(opportunity))
        except Exception as error:  # noqa: BLE001 - a check must never abort the run
            assessment.signals.append(
                Signal(
                    module.NAME,
                    Verdict.UNKNOWN,
                    "The check raised and could not conclude.",
                    [f"{type(error).__name__}: {error}"],
                    0.5,
                )
            )
    return assessment
