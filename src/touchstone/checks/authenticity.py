"""Is this the project it appears to be, or something wearing its name?

The cheapest attack on an automated contributor is a fork. Copy a well-known
repository, keep its name and its README, add bounty labels the real maintainers
never posted, and wait. The agent recognises the project, trusts the reputation
the original earned, and works for free.

Measured live on 2026-08-19: `WillSmithTE/qdrant-qdrant` carried bounty labels.
The real Qdrant project had posted none of them.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .. import github
from ..github import GitHubUnavailable
from ..signals import Opportunity, Signal, Verdict

NAME = "authenticity"

# Below this, the account has no reputation to lose by running a farm.
REPUTATION_FLOOR = 150

# A project silent this long will not merge a contribution.
ABANDONED_AFTER_DAYS = 180


def run(opportunity: Opportunity) -> Signal:
    repo_name = opportunity.raw.get("repo")
    if not repo_name:
        return Signal(NAME, Verdict.UNKNOWN, "No repository on the opportunity.")

    try:
        meta = github.repo(repo_name)
    except GitHubUnavailable as error:
        return Signal(
            NAME, Verdict.UNKNOWN, "Repository metadata unavailable.", [str(error)], 0.5
        )

    stars = meta.get("stargazers_count", 0)
    evidence = [f"{stars:,} stars", f"owner type: {meta.get('owner', {}).get('type')}"]

    if meta.get("fork"):
        parent = (meta.get("parent") or {}).get("full_name", "an upstream project")
        return Signal(
            NAME,
            Verdict.FATAL,
            f"{repo_name} is a fork of {parent}, not the project itself.",
            evidence + [f"forked from {parent}"],
        )

    if meta.get("archived"):
        return Signal(
            NAME,
            Verdict.FATAL,
            f"{repo_name} is archived and accepts no contributions.",
            evidence,
        )

    pushed = meta.get("pushed_at")
    if pushed:
        age = datetime.now(timezone.utc) - datetime.fromisoformat(
            pushed.replace("Z", "+00:00")
        )
        evidence.append(f"last push {age.days} days ago")
        if age > timedelta(days=ABANDONED_AFTER_DAYS):
            return Signal(
                NAME,
                Verdict.SUSPECT,
                f"{repo_name} has been silent for {age.days} days.",
                evidence,
            )

    if stars < REPUTATION_FLOOR:
        return Signal(
            NAME,
            Verdict.SUSPECT,
            f"{repo_name} holds {stars} stars, so it risks no reputation by not paying.",
            evidence,
        )

    return Signal(
        NAME,
        Verdict.CLEAN,
        f"{repo_name} is a real, active project with {stars:,} stars.",
        evidence,
    )
