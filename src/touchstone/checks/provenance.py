"""Has this poster ever actually paid anybody?

An amount on a label is not money. It is text, and anyone with write access to
the repository can type it. The only real evidence that a bounty pays is a
bounty that already paid.

So this check ignores the promise entirely and looks for the receipt: bounties
from the same poster that closed as rewarded. A poster with a hundred open
promises and no settled ones has told you exactly what they are.
"""

from __future__ import annotations

from .. import github
from ..github import GitHubUnavailable
from ..signals import Opportunity, Signal, Verdict

NAME = "provenance"

# Labels the platforms stamp once a bounty has actually been settled.
SETTLED_LABELS = ["💰 Rewarded", "bounty paid", "💸 Paid"]


def run(opportunity: Opportunity) -> Signal:
    repo_name = opportunity.raw.get("repo")
    if not repo_name:
        return Signal(NAME, Verdict.UNKNOWN, "No repository on the opportunity.")

    settled = 0
    evidence = []
    try:
        for label in SETTLED_LABELS:
            result = github.search_issues(f'repo:{repo_name} is:issue label:"{label}"')
            count = result.get("total_count", 0)
            if count:
                evidence.append(f'{count} issues labelled "{label}"')
            settled += count
        opened = github.search_issues(
            f"repo:{repo_name} is:open is:issue label:bounty"
        ).get("total_count", 0)
    except GitHubUnavailable as error:
        return Signal(
            NAME, Verdict.UNKNOWN, "Could not read the payment history.", [str(error)], 0.5
        )

    if settled == 0 and opened == 0:
        # Nothing to judge either way. Silence is not an accusation.
        return Signal(
            NAME,
            Verdict.UNKNOWN,
            "No bounty history either way in this repository.",
            confidence=0.4,
        )

    evidence.append(f"{settled} settled, {opened} still open")

    if settled == 0:
        return Signal(
            NAME,
            Verdict.SUSPECT,
            f"{repo_name} has promised {opened} bounties and settled none.",
            evidence,
        )

    if opened > settled * 8:
        return Signal(
            NAME,
            Verdict.SUSPECT,
            f"{repo_name} opens bounties far faster than it settles them.",
            evidence,
        )

    return Signal(
        NAME,
        Verdict.CLEAN,
        f"{repo_name} has settled {settled} bounties, so the money is real.",
        evidence,
    )
