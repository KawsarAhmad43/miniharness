"""Terminal UI helpers for MiniHarness (zero external dependencies)."""

import itertools
import sys
import threading
import time
from types import TracebackType


CYAN = "\033[96m"
MAGENTA = "\033[95m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
DIM = "\033[2m"
BOLD = "\033[1m"
RESET = "\033[0m"


BANNER = rf"""{CYAN}
   /\_/\     __  __ _       _ _   _
  ( o.o )   |  \/  (_)_ __ (_) | | | __ _ _ __ _ __   ___  ___ ___
   > ^ <    | |\/| | | '_ \| | |_| |/ _` | '__| '_ \ / _ \/ __/ __|
  /|   |\   | |  | | | | | | |  _  | (_| | |  | | | |  __/\__ \__ \
 (_|   |_)  |_|  |_|_|_| |_|_|_| |_|\__,_|_|  |_| |_|\___||___/___/
{RESET}{DIM}  Safe, Local-Only AI Agent Harness{RESET}
"""


def print_banner() -> None:
    print(BANNER)


def print_panel(title: str, rows: list[tuple[str, str]]) -> None:
    width = 64
    print(f"{MAGENTA}+-- {BOLD}{title}{RESET}{MAGENTA} " + "-" * max(0, width - len(title) - 5) + f"+{RESET}")
    for key, val in rows:
        line = f"  {CYAN}{key:<10}{RESET}: {val}"
        print(f"{MAGENTA}|{RESET} {line}")
    print(f"{MAGENTA}+" + "-" * (width - 1) + f"+{RESET}\n")


class Spinner:
    """Animated terminal spinner with elapsed timer."""

    def __init__(self, message: str = "Thinking") -> None:
        self.message = message
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def _animate(self) -> None:
        frames = itertools.cycle(["|", "/", "-", "\\"])
        start = time.time()
        while not self._stop_event.is_set():
            elapsed = time.time() - start
            frame = next(frames)
            sys.stdout.write(
                f"\r{YELLOW}[{frame}]{RESET} {self.message} {DIM}({elapsed:.1f}s){RESET}   "
            )
            sys.stdout.flush()
            time.sleep(0.12)
        sys.stdout.write("\r" + " " * (len(self.message) + 25) + "\r")
        sys.stdout.flush()

    def __enter__(self) -> "Spinner":
        self._thread = threading.Thread(target=self._animate, daemon=True)
        self._thread.start()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=1.0)
