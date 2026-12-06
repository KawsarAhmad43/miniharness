"""Central configuration and persistent settings for MiniHarness."""

from dataclasses import asdict, dataclass, field
import json
import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
SANDBOX_ROOT = BASE_DIR / "sandbox_workspace"
SETTINGS_FILE = BASE_DIR / "miniharness_settings.json"


@dataclass
class HarnessConfig:
    """Configuration and safety budgets for MiniHarness."""

    sandbox_root: Path = SANDBOX_ROOT
    max_steps: int = 10
    max_file_read_chars: int = 8000
    require_hitl_for_overwrite: bool = True
    model_provider: str = field(
        default_factory=lambda: os.getenv("HARNESS_PROVIDER", "ollama")
    )
    model_name: str = field(
        default_factory=lambda: os.getenv("HARNESS_MODEL", "")
    )
    compute_mode: str = field(
        default_factory=lambda: os.getenv("HARNESS_COMPUTE", "auto")
    )  # "auto", "gpu", or "cpu"
    ollama_base_url: str = field(
        default_factory=lambda: os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
    )
    default_install_model: str = "gemma4:e4b"


def load_settings(config: HarnessConfig, path: Path = SETTINGS_FILE) -> HarnessConfig:
    """Load saved user settings from JSON if present."""
    if not path.is_file():
        return config
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return config

    for key in (
        "model_provider",
        "model_name",
        "compute_mode",
        "max_steps",
        "require_hitl_for_overwrite",
        "ollama_base_url",
    ):
        if key in data:
            setattr(config, key, data[key])
    return config


def save_settings(config: HarnessConfig, path: Path = SETTINGS_FILE) -> None:
    """Persist user settings to JSON."""
    payload = asdict(config)
    payload["sandbox_root"] = str(config.sandbox_root)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
