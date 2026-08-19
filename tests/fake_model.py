"""A model that returns a script instead of calling an API.

Touchstone ships an agent. Without this, that agent would ship having never
run, because no model provider is reachable in the build environment.

The fake implements the SDK's Model interface and yields the same stream events
a real provider does. That exercises the real agent loop: tool selection, tool
execution, and the result coming back into the conversation. Only the token
source is replaced.
"""

from __future__ import annotations

from typing import Any, AsyncIterable

from strands.models.model import Model


class ScriptedModel(Model):
    """Yields a scripted sequence of turns, one per invocation.

    Each turn is either a tool call or a final text answer. The agent loop
    decides what to do with them, which is exactly the behaviour under test.
    """

    def __init__(self, turns: list[dict[str, Any]]):
        self._turns = list(turns)
        self.seen_tool_names: list[str] = []
        self.seen_system_prompt: str | None = None
        self.calls = 0

    def get_config(self) -> Any:
        return {"model": "scripted"}

    def update_config(self, **model_config: Any) -> None:
        return None

    async def structured_output(self, output_model, prompt, system_prompt=None, **kwargs):
        raise NotImplementedError("The scripted model answers no structured requests.")

    async def stream(
        self,
        messages,
        tool_specs=None,
        system_prompt=None,
        **kwargs: Any,
    ) -> AsyncIterable[dict[str, Any]]:
        self.calls += 1
        self.seen_system_prompt = system_prompt
        if tool_specs:
            self.seen_tool_names = [spec["name"] for spec in tool_specs]

        turn = self._turns.pop(0) if self._turns else {"text": "No further findings."}

        yield {"messageStart": {"role": "assistant"}}

        if "tool" in turn:
            yield {
                "contentBlockStart": {
                    "start": {
                        "toolUse": {
                            "toolUseId": f"call-{self.calls}",
                            "name": turn["tool"],
                        }
                    }
                }
            }
            yield {
                "contentBlockDelta": {
                    "delta": {"toolUse": {"input": turn.get("input_json", "{}")}}
                }
            }
            yield {"contentBlockStop": {}}
            yield {"messageStop": {"stopReason": "tool_use"}}
        else:
            yield {"contentBlockStart": {"start": {}}}
            yield {"contentBlockDelta": {"delta": {"text": turn["text"]}}}
            yield {"contentBlockStop": {}}
            yield {"messageStop": {"stopReason": "end_turn"}}

        yield {
            "metadata": {
                "usage": {"inputTokens": 1, "outputTokens": 1, "totalTokens": 2},
                "metrics": {"latencyMs": 0},
            }
        }

    async def count_tokens(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        return 0

    def estimate_utilization(self, input_tokens: int) -> float:
        return 0.0
