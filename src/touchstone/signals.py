"""The vocabulary every check speaks.

A check never returns a boolean. A boolean cannot be argued with, cannot be
audited, and cannot tell a reader why it decided. Every check returns a Signal
carrying its verdict, its confidence, and the evidence that produced it.

The evidence is the point. A verdict a reader cannot check is a rumour.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Verdict(str, Enum):
    """What one check concluded about one opportunity."""

    CLEAN = "clean"
    """Nothing about this signal argues against spending time."""

    SUSPECT = "suspect"
    """Something is wrong. A human should look before committing hours."""

    FATAL = "fatal"
    """This is bait. No amount of good work here will ever pay."""

    UNKNOWN = "unknown"
    """The check could not reach what it needed. Absence of evidence, recorded."""


# How much each verdict moves the final score, per unit of confidence.
_WEIGHT = {
    Verdict.CLEAN: 0.0,
    Verdict.SUSPECT: -35.0,
    Verdict.FATAL: -100.0,
    Verdict.UNKNOWN: -5.0,
}


@dataclass(frozen=True)
class Signal:
    """One check's finding about one opportunity."""

    check: str
    """The check that produced this, by name."""

    verdict: Verdict

    summary: str
    """One sentence a human reads first. States the finding, never the process."""

    evidence: list[str] = field(default_factory=list)
    """Concrete observations. A number, a URL, a count. Never a paraphrase."""

    confidence: float = 1.0
    """0.0 to 1.0. A check that half-reached its source says so here."""

    def penalty(self) -> float:
        """How far this signal drags the trust score down."""
        return _WEIGHT[self.verdict] * max(0.0, min(1.0, self.confidence))

    def __str__(self) -> str:
        mark = {
            Verdict.CLEAN: "ok",
            Verdict.SUSPECT: "!!",
            Verdict.FATAL: "XX",
            Verdict.UNKNOWN: "??",
        }[self.verdict]
        return f"[{mark}] {self.check}: {self.summary}"


@dataclass
class Assessment:
    """Every signal gathered about one opportunity, and what they add up to."""

    opportunity: "Opportunity"
    signals: list[Signal] = field(default_factory=list)

    @property
    def trust(self) -> int:
        """0 to 100. What survives after every signal takes its bite."""
        score = 100.0
        for signal in self.signals:
            score += signal.penalty()
        return int(max(0.0, min(100.0, score)))

    @property
    def fatal(self) -> list[Signal]:
        return [s for s in self.signals if s.verdict is Verdict.FATAL]

    @property
    def suspect(self) -> list[Signal]:
        return [s for s in self.signals if s.verdict is Verdict.SUSPECT]

    @property
    def recommendation(self) -> str:
        """The one line a busy reader acts on."""
        if self.fatal:
            return "DO NOT SPEND TIME"
        if self.trust < 50:
            return "VERIFY BY HAND FIRST"
        if self.trust < 80:
            return "PROCEED WITH CARE"
        return "WORTH YOUR HOURS"

    def report(self) -> str:
        """The full finding, evidence included, for a human or an agent."""
        lines = [
            f"{self.opportunity.title}",
            f"{self.opportunity.url}",
            "",
            f"Trust {self.trust}/100 — {self.recommendation}",
            "",
        ]
        for signal in sorted(self.signals, key=lambda s: s.penalty()):
            lines.append(str(signal))
            for item in signal.evidence:
                lines.append(f"       - {item}")
        return "\n".join(lines)


@dataclass
class Opportunity:
    """An inbound claim that someone will pay for work.

    Deliberately source-agnostic. A bounty issue, a job post, an RFP, and a
    marketplace brief are the same shape: someone claims money exists, and
    somebody is about to spend hours believing it.
    """

    title: str
    url: str
    source: str
    """Which adapter produced this, by name."""

    amount: float | None = None
    currency: str = "USD"
    poster: str | None = None
    body: str = ""
    raw: dict = field(default_factory=dict)
    """The untouched payload, so a check can read a field the model never saw."""

    def __str__(self) -> str:
        money = f"{self.currency} {self.amount:,.0f}" if self.amount else "unpriced"
        return f"{self.title} ({money})"
