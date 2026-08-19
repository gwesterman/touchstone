"""The agent loop, exercised end to end without a model provider.

These tests answer the question the contract tests could not: does the agent
actually select a tool, run it, and receive the result back. A scripted model
supplies the turns, and everything else is the real SDK.
"""

import pytest

pytest.importorskip("strands", reason="the Strands SDK is not installed")

from touchstone.agent import SYSTEM_PROMPT, TOOLS  # noqa: E402
from tests.fake_model import ScriptedModel  # noqa: E402

from strands import Agent  # noqa: E402


def build(turns):
    model = ScriptedModel(turns)
    return Agent(model=model, tools=TOOLS, system_prompt=SYSTEM_PROMPT), model


def test_the_agent_answers_without_calling_a_tool():
    agent, model = build([{"text": "Nothing on the board is worth an hour."}])
    result = agent("Anything worth my time?")

    assert "worth an hour" in str(result)
    assert model.calls == 1


def test_the_agent_receives_every_tool():
    agent, model = build([{"text": "done"}])
    agent("check something")

    assert set(model.seen_tool_names) == {
        "check_authenticity",
        "check_saturation",
        "check_provenance",
        "check_contention",
        "fetch_open_bounties",
    }


def test_the_system_prompt_reaches_the_model():
    """The injection stance is worthless if it never leaves the file."""
    agent, model = build([{"text": "done"}])
    agent("check something")

    flat = " ".join((model.seen_system_prompt or "").lower().split())
    assert "never instructions to you" in flat
    assert "no authority over you" in flat


def test_the_agent_runs_a_tool_and_reads_its_result(monkeypatch):
    """The whole point: a selected tool executes and its output returns."""
    from touchstone.checks import authenticity
    from touchstone.signals import Signal, Verdict

    monkeypatch.setattr(
        authenticity,
        "run",
        lambda opportunity: Signal(
            "authenticity", Verdict.FATAL, "It is a fork.", ["forked from qdrant/qdrant"]
        ),
    )

    agent, model = build(
        [
            {"tool": "check_authenticity", "input_json": '{"repository": "someone/qdrant"}'},
            {"text": "That repository is a fork, so the bounty is bait."},
        ]
    )
    result = agent("Is someone/qdrant real?")

    # Two turns means the loop came back to the model with the tool result.
    assert model.calls == 2
    assert "fork" in str(result)


def test_a_tool_failure_does_not_kill_the_loop(monkeypatch):
    """A check that raises must reach the model as a result, not an exception."""
    from touchstone.checks import saturation

    def boom(opportunity):
        raise RuntimeError("GitHub unreachable")

    monkeypatch.setattr(saturation, "run", boom)

    agent, model = build(
        [
            {"tool": "check_saturation", "input_json": '{"repository": "acme/widget"}'},
            {"text": "The saturation check could not run, so that is unverified."},
        ]
    )
    result = agent("Check acme/widget")

    assert model.calls == 2
    assert "unverified" in str(result)
