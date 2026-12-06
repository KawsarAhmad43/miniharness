"""Interactive CLI for MiniHarness (plug-and-play local AI Agent Harness)."""

import sys
import urllib.error

from miniharness.agent import AgentHarness
from miniharness.config import HarnessConfig, load_settings, save_settings
from miniharness.llm import list_local_models, pull_local_model
from miniharness.setup_manager import ensure_setup
from miniharness.ui import CYAN, DIM, GREEN, RESET, Spinner, YELLOW, print_banner, print_panel


def select_local_model(config: HarnessConfig, force_prompt: bool = False) -> bool:
    """Discover local Ollama models, let user choose one, or install one."""
    if config.model_provider.lower() == "mock":
        return True

    if config.model_name and not force_prompt:
        return True

    try:
        models = list_local_models(config.ollama_base_url)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        print(f"{YELLOW}Could not connect to Ollama at {config.ollama_base_url}: {exc}{RESET}")
        print("1. Make sure Ollama is installed and running (`ollama serve`).")
        use_mock = input("2. Run in offline 'mock' demo mode instead? (y/N): ").strip().lower()
        if use_mock in {"y", "yes"}:
            config.model_provider = "mock"
            config.model_name = "mock"
            return True
        return False

    if not models:
        print("No local models are installed in Ollama.")
        choice = input(
            f"Install '{config.default_install_model}' now? (Y/n, or type another model name): "
        ).strip()
        if choice.lower() in {"n", "no"}:
            return False
        model_to_pull = config.default_install_model if choice in {"", "y", "yes"} else choice
        print(f"Pulling '{model_to_pull}'...")
        if not pull_local_model(model_to_pull):
            print(f"Failed to install '{model_to_pull}'.")
            return False
        config.model_name = model_to_pull
        save_settings(config)
        return True

    print("Available local models:")
    for idx, name in enumerate(models, start=1):
        print(f"  {idx}. {name}")
    print(f"  0. Install a new model (e.g. {config.default_install_model})")

    selection = input("Choose a model number (default 1): ").strip()
    if selection == "0":
        model_to_pull = (
            input(f"Model name to install (default {config.default_install_model}): ").strip()
            or config.default_install_model
        )
        if not pull_local_model(model_to_pull):
            print(f"Failed to install '{model_to_pull}'.")
            return False
        config.model_name = model_to_pull
        save_settings(config)
        return True

    idx = int(selection) - 1 if selection.isdigit() else 0
    if 0 <= idx < len(models):
        config.model_name = models[idx]
        save_settings(config)
        return True

    print("Invalid selection.")
    return False


def run_doctor(config: HarnessConfig) -> None:
    """Print environment & Ollama diagnostics."""
    print("\n--- MiniHarness Doctor ---")
    print(f"Python   : {sys.version.split()[0]}")
    print(f"Provider : {config.model_provider}")
    print(f"Compute  : {config.compute_mode}")
    print(f"Sandbox  : {config.sandbox_root} (exists={config.sandbox_root.exists()})")
    if config.model_provider == "ollama":
        try:
            models = list_local_models(config.ollama_base_url)
            print(f"Ollama   : Connected ({len(models)} model(s) installed)")
        except Exception as exc:  # noqa: BLE001
            print(f"Ollama   : NOT reachable ({exc})")
    print("--------------------------\n")


def open_settings(config: HarnessConfig) -> AgentHarness:
    """Interactive settings menu to change model, CPU/GPU, max_steps, and HITL."""
    while True:
        print("\n--- Settings ---")
        print(f"  1. Change Model        (current: {config.model_name or 'mock'})")
        print(f"  2. Compute Runtime     (current: {config.compute_mode} [auto/gpu/cpu])")
        print(f"  3. Max Steps           (current: {config.max_steps})")
        print(f"  4. HITL Overwrite Gate (current: {config.require_hitl_for_overwrite})")
        print("  0. Back to chat")
        choice = input("Select option: ").strip()

        if choice == "1":
            config.model_provider = "ollama"
            select_local_model(config, force_prompt=True)
        elif choice == "2":
            mode = input("Enter compute mode (auto / gpu / cpu): ").strip().lower()
            if mode in {"auto", "gpu", "cpu"}:
                config.compute_mode = mode
                save_settings(config)
            else:
                print("Invalid mode. Choose auto, gpu, or cpu.")
        elif choice == "3":
            val = input("Enter max steps (e.g. 10): ").strip()
            if val.isdigit() and int(val) > 0:
                config.max_steps = int(val)
                save_settings(config)
            else:
                print("Please enter a positive integer.")
        elif choice == "4":
            config.require_hitl_for_overwrite = not config.require_hitl_for_overwrite
            save_settings(config)
            print(f"HITL Overwrite Gate set to {config.require_hitl_for_overwrite}")
        elif choice == "0":
            break

    return AgentHarness(config=config)


def show_session_panel(config: HarnessConfig) -> None:
    print_panel(
        "Session Info",
        [
            ("Provider", config.model_provider),
            ("Model", config.model_name or "mock"),
            ("Compute", config.compute_mode),
            ("Sandbox", str(config.sandbox_root)),
            ("Commands", "'settings' | 'trace' | 'doctor' | 'exit'"),
        ],
    )


def main() -> None:
    print_banner()
    if not ensure_setup():
        return
    config = load_settings(HarnessConfig())
    if not select_local_model(config):
        return

    agent = AgentHarness(config=config)
    show_session_panel(config)

    def log_event(event: str) -> None:
        print(f"{DIM}  [{event}]{RESET}")

    def run_with_spinner(call_fn, step: int) -> str:
        label = f"Step {step}: Thinking with {config.model_name or 'mock'} ({config.compute_mode})..."
        with Spinner(label):
            return call_fn()

    while True:
        try:
            prompt = input(f"{CYAN}You>{RESET} ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break

        if not prompt:
            continue
        cmd = prompt.lower()
        if cmd in {"exit", "quit"}:
            break
        if cmd == "trace":
            print("\n--- Execution Trace ---")
            for line in agent.memory.trace:
                print(line)
            print("-----------------------\n")
            continue
        if cmd == "doctor":
            run_doctor(config)
            continue
        if cmd == "settings":
            agent = open_settings(config)
            show_session_panel(config)
            continue

        reply = agent.run(prompt, on_event=log_event, llm_wrapper=run_with_spinner)
        print(f"\n{GREEN}Agent>{RESET} {reply}\n")


if __name__ == "__main__":
    main()
