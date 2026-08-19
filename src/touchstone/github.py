"""A thin, cached read layer over the GitHub API.

Every call goes through the authenticated `gh` CLI, so the operator's own
credentials and rate limit apply and no token is handled here.

Caching is per process and deliberate. One assessment asks the same repository
question from several checks, and a farm detector that triples an API bill is
its own kind of failure.
"""

from __future__ import annotations

import json
import re
import subprocess
from functools import lru_cache

# Amount labels the bounty platforms stamp, e.g. "$750", "$1k", "$1.2k".
_AMOUNT = re.compile(r"^\$(\d+(?:\.\d+)?)(k?)$", re.IGNORECASE)


class GitHubUnavailable(RuntimeError):
    """The API could not be reached. Never silently treated as a clean result."""


def _run(args: list[str]) -> dict | list:
    result = subprocess.run(
        ["gh", "api", *args], capture_output=True, text=True, timeout=45
    )
    if result.returncode != 0:
        raise GitHubUnavailable(result.stderr.strip()[:200])
    return json.loads(result.stdout)


@lru_cache(maxsize=512)
def repo(full_name: str) -> dict:
    """Repository metadata for `owner/name`."""
    return _run([f"repos/{full_name}"])


@lru_cache(maxsize=512)
def search_issues(query: str, per_page: int = 100) -> dict:
    """One page of the issue search API."""
    return _run(
        [
            "-X",
            "GET",
            "search/issues",
            "-f",
            f"q={query}",
            "-f",
            f"per_page={per_page}",
        ]
    )


@lru_cache(maxsize=512)
def issue_timeline(full_name: str, number: int) -> list:
    """Every event on an issue: assignment, cross-reference, closure."""
    result = _run([f"repos/{full_name}/issues/{number}/timeline", "-H", "Accept: application/vnd.github+json"])
    return result if isinstance(result, list) else []


@lru_cache(maxsize=512)
def issue(full_name: str, number: int) -> dict:
    """One issue, including the body the manipulation check reads."""
    return _run([f"repos/{full_name}/issues/{number}"])


def parse_amount(labels: list[str]) -> float | None:
    """The highest USD figure stamped across an issue's labels.

    A label is not a promise. Anyone with write access adds one, which is
    precisely why `provenance` exists as a separate check.
    """
    best = None
    for label in labels:
        match = _AMOUNT.match(label.strip())
        if not match:
            continue
        value = float(match.group(1))
        if match.group(2).lower() == "k":
            value *= 1000
        best = value if best is None else max(best, value)
    return best


def split_url(issue_url: str) -> tuple[str, int]:
    """Turn an issue's web URL into (`owner/name`, number)."""
    match = re.search(r"github\.com/([^/]+/[^/]+)/issues/(\d+)", issue_url)
    if not match:
        raise ValueError(f"not a GitHub issue URL: {issue_url}")
    return match.group(1), int(match.group(2))
