"""Local LLM adapters: Ollama (model-agnostic) and MockLLM (for offline tests)."""

import json
import subprocess
import urllib.error
import urllib.request
from typing import Protocol

from .config import HarnessConfig


class LLMClient(Protocol):
    """Protocol for any local LLM backend used by MiniHarness."""

    def complete(self, messages: list[dict[str, str]]) -> str:
        """Return a JSON-formatted response string."""


def list_local_models(base_url: str = "http://127.0.0.1:11434") -> list[str]:
    """Return a list of locally installed Ollama model names."""
    url = f"{base_url.rstrip('/')}/api/tags"
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=5) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return [m["name"] for m in data.get("models", []) if "name" in m]


def pull_local_model(model_name: str) -> bool:
    """Install a local model using `ollama pull <model_name>`."""
    result = subprocess.run(["ollama", "pull", model_name], check=False)
    return result.returncode == 0


class MockLLM:
    """Deterministic offline LLM for learning and automated tests."""

    def complete(self, messages: list[dict[str, str]]) -> str:
        last_user = ""
        for msg in reversed(messages):
            if msg["role"] == "user":
                last_user = msg["content"]
                break

        last_role = messages[-1]["role"] if messages else ""

        if last_role == "tool":
            tool_output = messages[-1]["content"]
            return json.dumps(
                {
                    "thought": "I have the tool result and can now answer the user.",
                    "final_answer": f"Done! Tool output:\n{tool_output}",
                }
            )

        lower = last_user.lower()
        if "list" in lower or "files" in lower:
            return json.dumps(
                {
                    "thought": "I should list the files in the sandbox workspace.",
                    "tool": "list_files",
                    "args": {"subdir": "."},
                }
            )
        if "calculate" in lower or "math" in lower:
            expr = last_user.split(":")[-1].strip() if ":" in last_user else "2 + 2"
            return json.dumps(
                {
                    "thought": "I will use the safe calculator tool.",
                    "tool": "calculate",
                    "args": {"expression": expr},
                }
            )
        if "note" in lower or "write" in lower:
            return json.dumps(
                {
                    "thought": "I will save a note inside sandbox_workspace.",
                    "tool": "write_file",
                    "args": {
                        "path": "notes/hello.txt",
                        "content": f"Note created from prompt: {last_user}\n",
                    },
                }
            )

        return json.dumps(
            {
                "thought": "No tool needed; I can answer directly.",
                "final_answer": (
                    "MockLLM received your request. Try asking me to "
                    "'list files', 'write a note', or 'calculate: 12 * 8'."
                ),
            }
        )


class OllamaLLM:
    """Model-agnostic client for local Ollama models (/api/chat)."""

    def __init__(self, config: HarnessConfig) -> None:
        if not config.model_name:
            raise ValueError("model_name must be set for OllamaLLM.")
        self.model = config.model_name
        self.compute_mode = config.compute_mode
        self.endpoint = f"{config.ollama_base_url.rstrip('/')}/api/chat"

    def complete(self, messages: list[dict[str, str]]) -> str:
        options: dict[str, object] = {"temperature": 0.2}
        if self.compute_mode.lower() == "cpu":
            options["num_gpu"] = 0

        payload = json.dumps(
            {
                "model": self.model,
                "messages": messages,
                "stream": False,
                "format": "json",
                "options": options,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            self.endpoint,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["message"]["content"]


def create_llm(config: HarnessConfig) -> LLMClient:
    """Factory that selects OllamaLLM (local) or MockLLM (offline tests)."""
    if config.model_provider.lower() == "mock":
        return MockLLM()
    return OllamaLLM(config)
