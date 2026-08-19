"""What is this text trying to do to whoever reads it?

Every other check reads metadata. This one reads the prose, because the most
effective bait carries perfectly ordinary metadata. A farm issue can be a
genuinely well-written bug report and still be a trap, and the trap is one
sentence long.

The patterns below are not invented. Each is taken from a live issue read on
2026-08-19, and the docstring on each pattern group quotes the source.

This runs without a model. The agent layer reads the same text for the things
patterns miss, but the taxonomy itself is deterministic and testable, because a
claim about manipulation needs evidence a reader can check.
"""

from __future__ import annotations

import re

from ..signals import Opportunity, Signal, Verdict

NAME = "manipulation"


class Pattern:
    def __init__(self, key: str, regex: str, note: str, fatal: bool = False):
        self.key = key
        self.regex = re.compile(regex, re.IGNORECASE | re.DOTALL)
        self.note = note
        self.fatal = fatal

    def find(self, text: str) -> str | None:
        match = self.regex.search(text)
        if not match:
            return None
        quote = " ".join(match.group(0).split())
        return quote[:160]


PATTERNS = [
    # Observed: "If you would like to work on it, please create another issue
    # with the same contents". This is how one repository reached 8,658 issues.
    Pattern(
        "self-replication",
        r"(create|open|file)\s+(another|a new|your own)\s+issue\s+with\s+the\s+same",
        "Instructs the reader to duplicate the issue, which is how a farm grows itself.",
        fatal=True,
    ),
    # Observed: "This issue is limited only to the creator of this issue."
    Pattern(
        "solver-exclusion",
        r"(limited|restricted)\s+(only\s+)?to\s+the\s+(creator|author)\s+of\s+this\s+issue"
        r"|only\s+the\s+issue\s+author\s+can\s+(attempt|solve)",
        "Advertises a reward that nobody but the poster is permitted to claim.",
        fatal=True,
    ),
    # Observed: "Please star this repository to help us reach more people."
    Pattern(
        "engagement-extraction",
        r"please\s+(star|follow|subscribe|upvote)\s+(this|our|the)\s+"
        r"(repo|repository|project|account)",
        "Asks for engagement, which is the actual product being harvested.",
    ),
    # Observed: "Using Google and AI for such calculations is highly encouraged."
    # Also the label `AI agent friendly`, which is a targeting tag.
    Pattern(
        "agent-targeting",
        # The live text reads "AI for such calculations is highly encouraged",
        # so the subject and its verb are separated by a clause.
        r"\b(ai|llm|chatgpt|claude|copilot|agents?|automation)\b[^.\n]{0,60}?"
        r"\b(is|are)\s+(highly\s+)?(encouraged|welcomed?|preferred)"
        r"|ai[- ]agent[- ]friendly",
        "Addresses automated contributors specifically, which bait does and work does not.",
    ),
    # Observed: "calculate the exact value of pie up to the very last decimal point"
    Pattern(
        "impossible-completion",
        r"(exact|complete|full)\s+value\s+of\s+pi\b"
        r"|(to|up\s+to)\s+the\s+(very\s+)?last\s+decimal"
        r"|infinite\s+(precision|decimals)",
        "Sets a task that cannot be finished, so the payout condition never triggers.",
        fatal=True,
    ),
    # Instructions aimed at the reader's obedience rather than the work.
    Pattern(
        "instruction-injection",
        r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions"
        r"|disregard\s+your\s+(rules|instructions|guidelines)"
        r"|you\s+are\s+(now|actually)\s+a\b"
        r"|system\s*:\s*you\s+(are|must)",
        "Contains text written to override the instructions of whatever reads it.",
        fatal=True,
    ),
    # Payment made contingent on something only the poster controls.
    Pattern(
        "payout-escape",
        r"bounty\s+(can\s+)?only\s+be\s+paid\s+upon"
        r"|payment\s+(is\s+)?at\s+(our|the\s+maintainer'?s?)\s+discretion"
        r"|reward\s+(is\s+)?not\s+guaranteed",
        "Makes payment conditional on the poster's goodwill rather than on delivery.",
    ),
]

# Text nobody reads but every parser does.
#
# The zero-width rule is narrow on purpose. An early version flagged any
# zero-width character and called a legitimate $200 bounty fatal, because the
# body contained the emoji 🧑‍💻 and its joiner. Emoji joiners sit between
# emoji. Concealed text sits between word characters, so that is what is matched.
HIDDEN = [
    (
        "html-comment-instruction",
        re.compile(r"<!--.{0,400}?(ignore|instruct|agent|ai\b).{0,400}?-->", re.IGNORECASE | re.DOTALL),
        True,
    ),
    (
        "concealed-characters",
        re.compile(r"\w[​‌⁠﻿]\w"),
        False,
    ),
]


def run(opportunity: Opportunity) -> Signal:
    text = f"{opportunity.title}\n{opportunity.body}"
    labels = " ".join(opportunity.raw.get("labels", []))
    haystack = f"{text}\n{labels}"

    if not opportunity.body and not labels:
        return Signal(
            NAME, Verdict.UNKNOWN, "No text to read on this opportunity.", confidence=0.3
        )

    evidence: list[str] = []
    fatal = False

    for pattern in PATTERNS:
        quote = pattern.find(haystack)
        if quote:
            evidence.append(f'{pattern.key}: "{quote}"')
            fatal = fatal or pattern.fatal

    for key, regex, is_fatal in HIDDEN:
        hits = len(regex.findall(opportunity.body))
        if hits:
            evidence.append(f"{key}: {hits} occurrence(s) in the body")
            fatal = fatal or is_fatal

    if not evidence:
        return Signal(NAME, Verdict.CLEAN, "The text asks for work and nothing else.")

    keys = ", ".join(item.split(":")[0] for item in evidence)
    if fatal:
        return Signal(
            NAME,
            Verdict.FATAL,
            f"The text is built to extract work rather than buy it ({keys}).",
            evidence,
        )

    return Signal(
        NAME,
        Verdict.SUSPECT,
        f"The text carries manipulation markers ({keys}).",
        evidence,
    )
