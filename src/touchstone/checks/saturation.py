"""Does the poster mint bounties faster than anyone could ever pay them?

This is the check that catches the farm. A real maintainer funds a handful of
issues, because each one costs real money. A farm posts thousands, because each
one costs nothing and the payout was never the point.

Measured live on 2026-08-19: one repository three months old held 8,658 open
issues, 59 of them stamped $780 and tagged `AI agent friendly`. It had settled
none of them, ever. Seven open pull requests already targeted a single one of
those issues, which is seven contributors working for nothing.
"""

from __future__ import annotations

from .. import github
from ..github import GitHubUnavailable
from ..signals import Opportunity, Signal, Verdict

NAME = "saturation"

# A funded project rarely runs more than this many open bounties at once.
PLAUSIBLE_OPEN = 15

# Past this, the claimed liability exceeds what any unknown poster would carry.
IMPLAUSIBLE_OPEN = 60


def run(opportunity: Opportunity) -> Signal:
    repo_name = opportunity.raw.get("repo")
    if not repo_name:
        return Signal(NAME, Verdict.UNKNOWN, "No repository on the opportunity.")

    try:
        result = github.search_issues(f"repo:{repo_name} is:open is:issue label:bounty")
        total = result.get("total_count", 0)
        # The emoji convention the platforms stamp is a separate label.
        gem = github.search_issues(f'repo:{repo_name} is:open is:issue label:"💎 Bounty"')
        total = max(total, gem.get("total_count", 0))
    except GitHubUnavailable as error:
        return Signal(
            NAME, Verdict.UNKNOWN, "GitHub search did not answer.", [str(error)], 0.5
        )

    liability = total * (opportunity.amount or 0)
    evidence = [f"{total} open bounty-labelled issues in {repo_name}"]
    if liability:
        evidence.append(f"implied open liability: ${liability:,.0f}")

    if total >= IMPLAUSIBLE_OPEN:
        return Signal(
            NAME,
            Verdict.FATAL,
            f"{repo_name} holds {total} open bounties, which nobody intends to pay.",
            evidence,
        )

    if total > PLAUSIBLE_OPEN:
        return Signal(
            NAME,
            Verdict.SUSPECT,
            f"{repo_name} runs {total} open bounties at once, well above the norm.",
            evidence,
        )

    return Signal(
        NAME,
        Verdict.CLEAN,
        f"{repo_name} runs {total} open bounties, a plausible number.",
        evidence,
    )
