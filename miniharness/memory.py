"""Conversation memory and execution trace for the AI Agent Harness."""

from dataclasses import dataclass, field


@dataclass
class AgentMemory:
    """Stores conversation messages and step-by-step trace events."""

    messages: list[dict[str, str]] = field(default_factory=list)
    trace: list[str] = field(default_factory=list)

    def add_message(self, role: str, content: str) -> None:
        self.messages.append({"role": role, "content": content})

    def log_trace(self, event: str) -> None:
        self.trace.append(event)
