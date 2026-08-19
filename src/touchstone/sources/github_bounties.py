"""Ingest bounty-labelled GitHub issues as opportunities.

One adapter of several possible ones. The Opportunity shape is deliberately
source-agnostic, so an RFP inbox or a marketplace brief feed plugs in here
without touching a single check.
"""

from __future__ import annotations

from ..github import parse_amount, search_issues
from ..signals import Opportunity

NAME = "github-bounties"

QUERIES = [
    'label:"💎 Bounty" is:open is:issue',
    'label:"💰 Bounty" is:open is:issue',
    "label:bounty is:open is:issue",
]


def fetch(limit: int = 40, min_amount: float = 0.0) -> list[Opportunity]:
    """Pull open bounty-labelled issues, newest activity first."""
    seen: dict[str, Opportunity] = {}

    for query in QUERIES:
        result = search_issues(query)
        for item in result.get("items", []):
            url = item["html_url"]
            if url in seen:
                continue
            labels = [label["name"] for label in item.get("labels", [])]
            amount = parse_amount(labels)
            if amount is not None and amount < min_amount:
                continue
            seen[url] = Opportunity(
                title=item["title"],
                url=url,
                source=NAME,
                amount=amount,
                poster="/".join(item["repository_url"].split("/")[-2:]).split("/")[0],
                body=(item.get("body") or "")[:4000],
                raw={
                    "repo": "/".join(item["repository_url"].split("/")[-2:]),
                    "labels": labels,
                    "comments": item.get("comments", 0),
                    "assignee": (item.get("assignee") or {}).get("login"),
                    "updated_at": item.get("updated_at"),
                },
            )
            if len(seen) >= limit:
                return list(seen.values())

    return list(seen.values())
