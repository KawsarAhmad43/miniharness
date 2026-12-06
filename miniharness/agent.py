"""Core AI Agent Harness loop with step budgets and structured tool calls."""

import json
from typing import Any, Callable

from .config import HarnessConfig
from .llm import LLMClient, create_llm
from .memory import AgentMemory
from .tools import ToolRegistry


SYSTEM_PROMPT_TEMPLATE = """You are a helpful AI assistant running inside a secure Agent Harness.
You must respond ONLY with a valid JSON object in one of two formats:

1) To call a tool:
{{"thought": "brief reasoning", "tool": "tool_name", "args": {{"param": "value"}}}}

2) To give the final answer:
{{"thought": "brief reasoning", "final_answer": "your response to the user"}}

{tools_description}
"""


class AgentHarness:
    """Runs the LLM <-> Tool loop safely within configured budgets."""

    def __init__(
        self,
        config: HarnessConfig | None = None,
        tools: ToolRegistry | None = None,
        llm: LLMClient | None = None,
    ) -> None:
        self.config = config or HarnessConfig()
        self.tools = tools or ToolRegistry(self.config)
        self.llm = llm or create_llm(self.config)
        self.memory = AgentMemory()
        system_prompt = SYSTEM_PROMPT_TEMPLATE.format(
            tools_description=self.tools.describe_tools()
        )
        self.memory.add_message("system", system_prompt)

    def run(
        self,
        user_prompt: str,
        on_event: Callable[[str], None] | None = None,
        llm_wrapper: Callable[[Callable[[], str], int], str] | None = None,
    ) -> str:
        """Execute a user task up to config.max_steps turns."""
        self.memory.add_message("user", user_prompt)
        self.memory.log_trace(f"USER: {user_prompt}")

        for step in range(1, self.config.max_steps + 1):
            try:
                if llm_wrapper is not None:
                    raw_response = llm_wrapper(
                        lambda: self.llm.complete(self.memory.messages), step
                    )
                else:
                    raw_response = self.llm.complete(self.memory.messages)
            except Exception as exc:  # noqa: BLE001
                err_msg = f"STEP {step} ERROR: LLM call failed: {exc}"
                self.memory.log_trace(err_msg)
                if on_event:
                    on_event(err_msg)
                return f"HarnessError: {exc}"
            try:
                parsed: dict[str, Any] = json.loads(raw_response)
            except json.JSONDecodeError:
                self.memory.log_trace(f"STEP {step}: Invalid JSON from LLM.")
                return f"HarnessError: LLM returned invalid JSON:\n{raw_response}"

            thought = parsed.get("thought", "")
            if thought:
                msg = f"STEP {step} THOUGHT: {thought}"
                self.memory.log_trace(msg)
                if on_event:
                    on_event(msg)

            if "final_answer" in parsed:
                answer = str(parsed["final_answer"])
                self.memory.add_message("assistant", raw_response)
                self.memory.log_trace(f"STEP {step} FINAL: {answer}")
                return answer

            tool_name = parsed.get("tool")
            tool_args = parsed.get("args", {})
            if not tool_name or not isinstance(tool_args, dict):
                return "HarnessError: Response missing 'tool' or 'final_answer'."

            tool_msg = f"STEP {step} TOOL: {tool_name}({tool_args})"
            self.memory.log_trace(tool_msg)
            if on_event:
                on_event(tool_msg)

            tool_result = self.tools.execute(tool_name, tool_args)
            res_msg = f"STEP {step} RESULT: {tool_result}"
            self.memory.log_trace(res_msg)
            if on_event:
                on_event(res_msg)

            self.memory.add_message("assistant", raw_response)
            self.memory.add_message("tool", tool_result)

        return f"HarnessStopped: Reached max_steps ({self.config.max_steps})."
