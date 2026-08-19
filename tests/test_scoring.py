"""The scoring layer must be boring, deterministic, and impossible to argue with.

These tests run with no network and no credentials. That is the point: the rules
half of Touchstone is verifiable by anyone who clones the repository.
"""

from touchstone.signals import Assessment, Opportunity, Signal, Verdict


def opportunity(**kwargs) -> Opportunity:
    base = {"title": "Fix the thing", "url": "https://example.test/1", "source": "test"}
    return Opportunity(**{**base, **kwargs})


def test_a_clean_run_keeps_full_trust():
    assessment = Assessment(
        opportunity(),
        [Signal("a", Verdict.CLEAN, "fine"), Signal("b", Verdict.CLEAN, "fine")],
    )
    assert assessment.trust == 100
    assert assessment.recommendation == "WORTH YOUR HOURS"


def test_one_fatal_signal_empties_the_score():
    assessment = Assessment(
        opportunity(),
        [Signal("a", Verdict.CLEAN, "fine"), Signal("b", Verdict.FATAL, "a fork")],
    )
    assert assessment.trust == 0
    assert assessment.recommendation == "DO NOT SPEND TIME"


def test_a_fatal_signal_cannot_be_outvoted_by_clean_ones():
    """Ten reassuring checks must never bury one disqualifying fact."""
    signals = [Signal(f"c{i}", Verdict.CLEAN, "fine") for i in range(10)]
    signals.append(Signal("kill", Verdict.FATAL, "already assigned"))
    assert Assessment(opportunity(), signals).trust == 0


def test_suspicion_accumulates_across_independent_checks():
    signals = [Signal(f"s{i}", Verdict.SUSPECT, "odd") for i in range(2)]
    assessment = Assessment(opportunity(), signals)
    assert assessment.trust == 30
    assert assessment.recommendation == "VERIFY BY HAND FIRST"


def test_low_confidence_softens_a_signal():
    full = Assessment(opportunity(), [Signal("s", Verdict.SUSPECT, "odd", confidence=1.0)])
    half = Assessment(opportunity(), [Signal("s", Verdict.SUSPECT, "odd", confidence=0.5)])
    assert full.trust < half.trust < 100


def test_unknown_costs_a_little_and_is_never_free():
    """A check that could not reach its source must not read as reassurance."""
    assessment = Assessment(opportunity(), [Signal("s", Verdict.UNKNOWN, "unreachable")])
    assert assessment.trust < 100


def test_the_score_never_leaves_its_bounds():
    many = [Signal(f"f{i}", Verdict.FATAL, "bad") for i in range(5)]
    assert Assessment(opportunity(), many).trust == 0
    assert Assessment(opportunity(), []).trust == 100


def test_the_report_carries_the_evidence_not_just_the_verdict():
    assessment = Assessment(
        opportunity(),
        [Signal("authenticity", Verdict.FATAL, "It is a fork.", ["forked from qdrant/qdrant"])],
    )
    report = assessment.report()
    assert "forked from qdrant/qdrant" in report
    assert "DO NOT SPEND TIME" in report


def test_the_worst_finding_is_reported_first():
    assessment = Assessment(
        opportunity(),
        [
            Signal("ok", Verdict.CLEAN, "fine"),
            Signal("dead", Verdict.FATAL, "a fork"),
            Signal("odd", Verdict.SUSPECT, "strange"),
        ],
    )
    body = assessment.report()
    assert body.index("a fork") < body.index("strange") < body.index("fine")
