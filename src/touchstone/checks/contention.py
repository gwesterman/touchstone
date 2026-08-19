"""Is somebody already three days into this?

A legitimate bounty that four people are racing is worth less than an unclaimed
one at half the price, because only the merged patch pays. This check is not
about fraud. It is about arriving second.
"""

from __future__ import annotations

from .. import github
from ..github import GitHubUnavailable, split_url
from ..signals import Opportunity, Signal, Verdict

NAME = "contention"

# Past this many comments, the conversation is a queue rather than a question.
CROWDED_COMMENTS = 8


def run(opportunity: Opportunity) -> Signal:
    evidence = []

    assignee = opportunity.raw.get("assignee")
    if assignee:
        return Signal(
            NAME,
            Verdict.FATAL,
            f"Already assigned to {assignee}, so the work is spoken for.",
            [f"assignee: {assignee}"],
        )

    comments = opportunity.raw.get("comments", 0)
    evidence.append(f"{comments} comments")

    linked_prs = 0
    try:
        repo_name, number = split_url(opportunity.url)
        for event in github.issue_timeline(repo_name, number):
            source = event.get("source") or {}
            issue = source.get("issue") or {}
            # GitHub marks a pull request by the presence of the key, and its
            # value is an empty object often enough that truthiness misreads it.
            if event.get("event") == "cross-referenced" and "pull_request" in issue:
                state = issue.get("state")
                if state == "open":
                    linked_prs += 1
    except (ValueError, GitHubUnavailable) as error:
        evidence.append(f"timeline unavailable: {error}")
        return Signal(
            NAME,
            Verdict.SUSPECT if comments > CROWDED_COMMENTS else Verdict.CLEAN,
            f"{comments} comments, and the timeline could not be read.",
            evidence,
            0.5,
        )

    if linked_prs:
        evidence.append(f"{linked_prs} open pull requests already reference it")
        return Signal(
            NAME,
            Verdict.FATAL,
            f"{linked_prs} open pull requests already target this issue.",
            evidence,
        )

    if comments > CROWDED_COMMENTS:
        return Signal(
            NAME,
            Verdict.SUSPECT,
            f"{comments} comments deep, so others got here first.",
            evidence,
        )

    return Signal(NAME, Verdict.CLEAN, "Unclaimed, with no competing work.", evidence)
