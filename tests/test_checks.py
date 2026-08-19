"""Each check must reach the right verdict from a known repository shape.

The GitHub layer is stubbed, so these run offline and deterministically. What is
under test is the judgment, not the transport.
"""

import pytest

from touchstone import github
from touchstone.checks import authenticity, contention, provenance, saturation
from touchstone.signals import Opportunity, Verdict


@pytest.fixture(autouse=True)
def clear_caches():
    github.repo.cache_clear()
    github.search_issues.cache_clear()
    github.issue_timeline.cache_clear()
    yield


def opp(repo="acme/widget", **raw):
    return Opportunity(
        title="t",
        url="https://github.com/acme/widget/issues/1",
        source="test",
        amount=raw.pop("amount", None),
        raw={"repo": repo, **raw},
    )


# --- authenticity ---------------------------------------------------------


def test_a_fork_is_fatal_however_many_stars_it_has(monkeypatch):
    monkeypatch.setattr(
        github,
        "repo",
        lambda name: {
            "fork": True,
            "parent": {"full_name": "qdrant/qdrant"},
            "stargazers_count": 20000,
            "pushed_at": "2026-08-18T00:00:00Z",
        },
    )
    signal = authenticity.run(opp())
    assert signal.verdict is Verdict.FATAL
    assert "qdrant/qdrant" in signal.summary


def test_an_archived_project_is_fatal(monkeypatch):
    monkeypatch.setattr(
        github,
        "repo",
        lambda name: {"fork": False, "archived": True, "stargazers_count": 5000},
    )
    assert authenticity.run(opp()).verdict is Verdict.FATAL


def test_an_unknown_repository_is_suspect_not_fatal(monkeypatch):
    """Being small is a reason for care, never proof of fraud."""
    monkeypatch.setattr(
        github,
        "repo",
        lambda name: {
            "fork": False,
            "stargazers_count": 3,
            "pushed_at": "2026-08-18T00:00:00Z",
            "owner": {"type": "User"},
        },
    )
    assert authenticity.run(opp()).verdict is Verdict.SUSPECT


def test_a_real_active_project_is_clean(monkeypatch):
    monkeypatch.setattr(
        github,
        "repo",
        lambda name: {
            "fork": False,
            "stargazers_count": 24000,
            "pushed_at": "2026-08-19T00:00:00Z",
            "owner": {"type": "Organization"},
        },
    )
    assert authenticity.run(opp()).verdict is Verdict.CLEAN


def test_an_unreachable_api_is_unknown_never_clean(monkeypatch):
    def boom(name):
        raise github.GitHubUnavailable("403 rate limited")

    monkeypatch.setattr(github, "repo", boom)
    signal = authenticity.run(opp())
    assert signal.verdict is Verdict.UNKNOWN
    assert signal.confidence < 1.0


# --- saturation -----------------------------------------------------------


def test_a_thousand_open_bounties_is_fatal(monkeypatch):
    monkeypatch.setattr(github, "search_issues", lambda q, **k: {"total_count": 900})
    signal = saturation.run(opp(amount=780))
    assert signal.verdict is Verdict.FATAL
    assert any("liability" in e for e in signal.evidence)


def test_a_handful_of_bounties_is_clean(monkeypatch):
    monkeypatch.setattr(github, "search_issues", lambda q, **k: {"total_count": 4})
    assert saturation.run(opp()).verdict is Verdict.CLEAN


# --- provenance -----------------------------------------------------------


def test_promising_everything_and_settling_nothing_is_suspect(monkeypatch):
    def search(query, **kwargs):
        return {"total_count": 0 if "Rewarded" in query or "Paid" in query or "paid" in query else 40}

    monkeypatch.setattr(github, "search_issues", search)
    signal = provenance.run(opp())
    assert signal.verdict is Verdict.SUSPECT


def test_a_settled_history_is_clean(monkeypatch):
    def search(query, **kwargs):
        return {"total_count": 30 if "Rewarded" in query else 6}

    monkeypatch.setattr(github, "search_issues", search)
    assert provenance.run(opp()).verdict is Verdict.CLEAN


# --- contention -----------------------------------------------------------


def test_an_assigned_issue_is_fatal():
    signal = contention.run(opp(assignee="someone-else"))
    assert signal.verdict is Verdict.FATAL
    assert "someone-else" in signal.summary


def test_an_open_pull_request_against_the_issue_is_fatal(monkeypatch):
    monkeypatch.setattr(
        github,
        "issue_timeline",
        lambda repo, number: [
            {
                "event": "cross-referenced",
                "source": {"issue": {"pull_request": {}, "state": "open"}},
            }
        ],
    )
    assert contention.run(opp()).verdict is Verdict.FATAL


def test_a_quiet_unclaimed_issue_is_clean(monkeypatch):
    monkeypatch.setattr(github, "issue_timeline", lambda repo, number: [])
    assert contention.run(opp(comments=1)).verdict is Verdict.CLEAN
