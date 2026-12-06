"""Smart, self-healing setup manager for MiniHarness."""

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

from .config import BASE_DIR

SETUP_STATE_FILE = BASE_DIR / ".miniharness_setup.json"
REQUIREMENTS_FILE = BASE_DIR / "requirements.txt"
REQUIRED_MODULES = ("pypdf", "docx", "fpdf")


def compute_file_hash(path: Path) -> str:
    """Return SHA-256 hex digest of a file, or empty string if missing."""
    if not path.is_file():
        return ""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def missing_modules(modules: tuple[str, ...] = REQUIRED_MODULES) -> list[str]:
    """Return list of required module names that are not importable."""
    return [mod for mod in modules if importlib.util.find_spec(mod) is None]


def check_setup_status(
    req_file: Path = REQUIREMENTS_FILE,
    state_file: Path = SETUP_STATE_FILE,
) -> tuple[bool, str]:
    """Check whether setup or re-setup is needed.

    Returns (needs_setup, reason).
    """
    missing = missing_modules()
    current_hash = compute_file_hash(req_file)

    if not state_file.is_file():
        if missing:
            return True, f"First-time setup needed (missing: {', '.join(missing)})."
        return False, "All requirements already installed."

    try:
        state = json.loads(state_file.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return True, "Setup state corrupted; re-setup needed."

    if state.get("requirements_hash") != current_hash:
        return True, "requirements.txt has changed; re-setup needed."

    if missing:
        return True, f"Missing packages detected: {', '.join(missing)}."

    return False, "Setup up to date."


def save_setup_state(
    req_file: Path = REQUIREMENTS_FILE,
    state_file: Path = SETUP_STATE_FILE,
) -> None:
    """Persist the current requirements hash after successful setup."""
    payload = {"requirements_hash": compute_file_hash(req_file)}
    state_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def ensure_setup() -> bool:
    """Ensure all dependencies are installed, prompting only when needed."""
    needs, reason = check_setup_status()
    if not needs:
        return True

    print(f"\n[Setup] {reason}")
    answer = input("Install/update requirements now? (Y/n): ").strip().lower()
    if answer in {"n", "no"}:
        print("[Setup] Skipped. PDF/DOCX tools may not work until installed.")
        return True

    print("[Setup] Installing requirements...")
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", str(REQUIREMENTS_FILE)],
        check=False,
    )
    if result.returncode != 0:
        print("[Setup] Installation failed. Please check your Python/pip environment.")
        return False

    save_setup_state()
    print("[Setup] Completed successfully!\n")
    return True
