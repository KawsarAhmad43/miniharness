"""Security guardrails: path jail and human-in-the-loop (HITL) gates."""

from pathlib import Path
from typing import Callable


class SecurityError(Exception):
    """Raised when an agent attempts an unsafe or out-of-bounds action."""


def resolve_sandbox_path(sandbox_root: Path, requested_path: str) -> Path:
    """Resolve a relative path strictly inside sandbox_root.

    Blocks absolute paths, '..' traversal, and symlink escapes.
    """
    if not requested_path or not isinstance(requested_path, str):
        raise SecurityError("Path must be a non-empty string.")

    candidate = Path(requested_path)
    if candidate.is_absolute():
        raise SecurityError(
            f"Absolute paths are blocked for security: '{requested_path}'"
        )

    root_resolved = sandbox_root.resolve()
    root_resolved.mkdir(parents=True, exist_ok=True)
    target_resolved = (root_resolved / candidate).resolve()

    try:
        target_resolved.relative_to(root_resolved)
    except ValueError as exc:
        raise SecurityError(
            f"Path escape blocked: '{requested_path}' resolves outside sandbox."
        ) from exc

    return target_resolved


def confirm_action(
    action_description: str,
    input_fn: Callable[[str], str] = input,
    auto_approve: bool = False,
) -> bool:
    """Ask the human user to approve a sensitive action."""
    if auto_approve:
        return True
    response = input_fn(f"[HITL Approval Required] {action_description} (y/N): ")
    return response.strip().lower() in {"y", "yes"}
