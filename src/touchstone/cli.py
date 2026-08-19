"""Touchstone's command line.

Two modes, and the split is deliberate.

`triage` and `assess` run the rules alone. No credentials, no model, no network
beyond GitHub. This is what runs in CI and what a sceptical reader can rerun.

`ask` puts the Strands agent in front of the same tools, for the judgment calls
rules cannot make.
"""

from __future__ import annotations

import argparse
import json
import sys

from . import checks
from .signals import Opportunity, Verdict
from .sources import github_bounties

BAR = "─" * 72


def _colour(text: str, code: str) -> str:
    return text if not sys.stdout.isatty() else f"\033[{code}m{text}\033[0m"


def _verdict_line(assessment) -> str:
    trust = assessment.trust
    code = "32" if trust >= 80 else "33" if trust >= 50 else "31"
    return _colour(f"{trust:>3}/100  {assessment.recommendation}", code)


def cmd_triage(args) -> int:
    print(f"Fetching open bounties (minimum ${args.min_amount:,.0f}) ...\n")
    opportunities = github_bounties.fetch(limit=args.limit, min_amount=args.min_amount)
    if not opportunities:
        print("Nothing matched.")
        return 0

    results = []
    for index, opportunity in enumerate(opportunities, 1):
        print(f"  [{index}/{len(opportunities)}] {opportunity.title[:56]}", end="\r")
        results.append(checks.assess(opportunity))
    print(" " * 78, end="\r")

    results.sort(key=lambda a: -a.trust)
    survivors = [a for a in results if a.trust >= args.floor]

    print(BAR)
    print(f"{len(results)} assessed, {len(survivors)} worth an hour\n")
    for assessment in results:
        opportunity = assessment.opportunity
        money = f"${opportunity.amount:,.0f}" if opportunity.amount else "  unpriced"
        print(f"{_verdict_line(assessment)}  {money:>10}  {opportunity.title[:44]}")
        for signal in assessment.fatal:
            print(f"{'':>13}└─ {signal.summary}")
    print(BAR)

    if args.json:
        payload = [
            {
                "title": a.opportunity.title,
                "url": a.opportunity.url,
                "amount": a.opportunity.amount,
                "trust": a.trust,
                "recommendation": a.recommendation,
                "signals": [
                    {
                        "check": s.check,
                        "verdict": s.verdict.value,
                        "summary": s.summary,
                        "evidence": s.evidence,
                    }
                    for s in a.signals
                ],
            }
            for a in results
        ]
        with open(args.json, "w") as handle:
            json.dump(payload, handle, indent=2)
        print(f"Written to {args.json}")

    return 0


def cmd_assess(args) -> int:
    from . import github

    repo_name, number = github.split_url(args.url)
    # Fetch the real issue. The manipulation check reads prose, and assessing a
    # body we never retrieved would be exactly the unfounded claim this tool exists
    # to prevent.
    try:
        live = github.issue(repo_name, number)
    except github.GitHubUnavailable as error:
        print(f"Could not read the issue: {error}", file=sys.stderr)
        return 2

    labels = [label["name"] for label in live.get("labels", [])]
    opportunity = Opportunity(
        title=live.get("title", ""),
        url=args.url,
        source="manual",
        amount=args.amount or github.parse_amount(labels),
        body=live.get("body") or "",
        raw={
            "repo": repo_name,
            "labels": labels,
            "comments": live.get("comments", args.comments),
            "assignee": (live.get("assignee") or {}).get("login"),
        },
    )
    assessment = checks.assess(opportunity)
    print(BAR)
    print(assessment.report())
    print(BAR)
    return 1 if assessment.fatal else 0


def cmd_ask(args) -> int:
    from .agent import build

    agent = build(model=args.model)
    agent(args.question)
    return 0


def cmd_checks(args) -> int:
    for module in checks.REGISTRY:
        doc = (module.__doc__ or "").strip().split("\n")[0]
        print(f"{module.NAME:<14} {doc}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="touchstone",
        description="Verify an opportunity against primary sources before you spend an hour on it.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    triage = sub.add_parser("triage", help="rank every open bounty by whether it is real")
    triage.add_argument("--limit", type=int, default=30)
    triage.add_argument("--min-amount", type=float, default=100.0)
    triage.add_argument("--floor", type=int, default=50, help="trust score worth an hour")
    triage.add_argument("--json", help="also write the full assessment here")
    triage.set_defaults(func=cmd_triage)

    assess = sub.add_parser("assess", help="assess one opportunity by URL")
    assess.add_argument("url")
    assess.add_argument("--amount", type=float)
    assess.add_argument("--comments", type=int, default=0)
    assess.set_defaults(func=cmd_assess)

    ask = sub.add_parser("ask", help="put the agent in front of the checks")
    ask.add_argument("question")
    ask.add_argument("--model", help="model id, default is the SDK's own")
    ask.set_defaults(func=cmd_ask)

    listing = sub.add_parser("checks", help="list the registered checks")
    listing.set_defaults(func=cmd_checks)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
