# MiniHarness 

> **A safe, plug-and-play, 100% local AI Agent Harness for Windows, macOS, and Linux.**

MiniHarness wraps your local [Ollama](https://ollama.com) models in a secure, interactive terminal agent—giving students, office workers, and developers real file & document superpowers without sending data to the cloud or risking their PC.

---

##  Key Features

- **100% Local & Private:** Runs exclusively on your local Ollama models (no API keys, no cloud).
- **Model-Agnostic:** Auto-detects installed models (e.g., `gemma4:e4b`, `nemotron`, `llama3`) and lets you switch or pull new models anytime.
- **CPU / GPU Runtime Control:** Switch between `auto`, `gpu`, or `cpu` from the built-in `settings` menu.
- **Self-Healing Setup:** Run `python main.py`—it automatically checks dependencies, prompts to install/update if `requirements.txt` changes, and remembers your setup.
- **Student & Office Ready:** Read `.pdf`, `.docx`, `.txt`, and `.md` files, and generate formatted `.pdf` and `.docx` reports.
- **Security-First Sandbox:**
  - All file access is strictly jailed inside `sandbox_workspace/`.
  - No arbitrary shell/PowerShell execution or `eval()`.
  - **Human-in-the-Loop (HITL):** Asks `y/N` before overwriting any existing file.

---

##  What You Can Do With It

- **Students:** Drop lecture slides (`lecture.pdf`) into `sandbox_workspace/` and ask:
  > *"Read lecture.pdf and create clean study notes in notes/summary.pdf"*
- **Office & Teams:** Drop raw notes (`meeting.txt`) into `sandbox_workspace/` and ask:
  > *"Read meeting.txt and generate formatted meeting minutes in reports/minutes.docx"*
- **Everyday Tasks:** Search across files, organize markdown notes, or run safe calculations.

---

##  Quick Start (Windows, macOS & Linux)

### Prerequisites
- **Python 3.10+**
- **[Ollama](https://ollama.com)** installed and running (`ollama serve`)

### Option 1: One-Command Start (Recommended)
```bash
git clone <your-repo-url>
cd harness
python main.py
```
*(On macOS/Linux, use `python3 main.py` if `python` points to Python 2.)*

### Option 2: One-Click Setup Script
- **Windows:** Double-click `setup.bat`
- **macOS / Linux:**
  ```bash
  chmod +x setup.sh
  ./setup.sh
  ```

---

## 🎮 Interactive Commands

Inside MiniHarness, you can type:
- `settings` — Change model, switch `auto`/`gpu`/`cpu`, adjust `max_steps`, or toggle HITL approval.
- `trace` — Inspect the agent's step-by-step `THOUGHT`, `TOOL`, and `RESULT` log.
- `doctor` — Run environment and Ollama diagnostics.
- `exit` — Quit MiniHarness.

---

##  Feel Free to Use & Contact Me

Feel free to use, fork, and customize **MiniHarness** for your own study, office, or personal projects!  
If you have questions, ideas, or feedback, feel free to reach out or open an issue on this repository.
