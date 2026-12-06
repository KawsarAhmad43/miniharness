"""Safe, allowlisted tools for the AI Agent Harness."""

import ast
import operator
from pathlib import Path
from typing import Any, Callable

from .config import HarnessConfig
from .security import SecurityError, confirm_action, resolve_sandbox_path

_SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _safe_eval_math(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _safe_eval_math(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_OPS:
        return _SAFE_OPS[type(node.op)](
            _safe_eval_math(node.left), _safe_eval_math(node.right)
        )
    if isinstance(node, ast.UnaryOp) and type(node.op) in _SAFE_OPS:
        return _SAFE_OPS[type(node.op)](_safe_eval_math(node.operand))
    raise ValueError("Unsupported math expression.")


class ToolRegistry:
    """Registry of allowlisted tools with strict sandbox enforcement."""

    def __init__(
        self,
        config: HarnessConfig,
        hitl_input_fn: Callable[[str], str] = input,
        auto_approve_hitl: bool = False,
    ) -> None:
        self.config = config
        self.hitl_input_fn = hitl_input_fn
        self.auto_approve_hitl = auto_approve_hitl
        self._tools: dict[str, Callable[..., str]] = {
            "list_files": self.list_files,
            "read_file": self.read_file,
            "read_document": self.read_document,
            "write_file": self.write_file,
            "create_pdf": self.create_pdf,
            "create_docx": self.create_docx,
            "search_text": self.search_text,
            "calculate": self.calculate,
        }

    def describe_tools(self) -> str:
        """Return a human/LLM-readable description of available tools."""
        return (
            "Available tools:\n"
            "- list_files(subdir='.'): List files inside sandbox_workspace.\n"
            "- read_file(path): Read a plain-text file inside sandbox_workspace.\n"
            "- read_document(path): Read text from .txt, .md, .pdf, or .docx in sandbox_workspace.\n"
            "- write_file(path, content): Write a plain-text/.md file inside sandbox_workspace.\n"
            "- create_pdf(path, title, content): Create a formatted PDF in sandbox_workspace.\n"
            "- create_docx(path, title, content): Create a Word .docx file in sandbox_workspace.\n"
            "- search_text(query): Search for text across files in sandbox_workspace.\n"
            "- calculate(expression): Safely evaluate a basic math expression."
        )

    def execute(self, name: str, args: dict[str, Any]) -> str:
        """Execute an allowlisted tool by name."""
        if name not in self._tools:
            return f"Error: Tool '{name}' is not in the allowlist."
        try:
            return self._tools[name](**args)
        except SecurityError as exc:
            return f"SecurityError: {exc}"
        except TypeError as exc:
            return f"ArgumentError: {exc}"
        except Exception as exc:  # noqa: BLE001
            return f"ToolError: {exc}"

    def list_files(self, subdir: str = ".") -> str:
        target = resolve_sandbox_path(self.config.sandbox_root, subdir)
        if not target.exists():
            return f"Directory '{subdir}' does not exist."
        entries = sorted(
            str(p.relative_to(self.config.sandbox_root.resolve()))
            for p in target.rglob("*")
            if p.is_file()
        )
        return "\n".join(entries) if entries else "(sandbox_workspace is empty)"

    def read_file(self, path: str) -> str:
        target = resolve_sandbox_path(self.config.sandbox_root, path)
        if not target.is_file():
            return f"File '{path}' not found."
        content = target.read_text(encoding="utf-8")
        limit = self.config.max_file_read_chars
        if len(content) > limit:
            return content[:limit] + f"\n... [truncated at {limit} chars]"
        return content

    def write_file(self, path: str, content: str) -> str:
        target = resolve_sandbox_path(self.config.sandbox_root, path)
        if target.exists() and self.config.require_hitl_for_overwrite:
            approved = confirm_action(
                f"Overwrite existing file '{path}'?",
                input_fn=self.hitl_input_fn,
                auto_approve=self.auto_approve_hitl,
            )
            if not approved:
                return f"Action cancelled by user: overwrite '{path}'."
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return f"Successfully wrote {len(content)} chars to '{path}'."

    def search_text(self, query: str) -> str:
        root = self.config.sandbox_root.resolve()
        root.mkdir(parents=True, exist_ok=True)
        matches: list[str] = []
        for file_path in sorted(root.rglob("*")):
            if not file_path.is_file():
                continue
            try:
                lines = file_path.read_text(encoding="utf-8").splitlines()
            except UnicodeDecodeError:
                continue
            for idx, line in enumerate(lines, start=1):
                if query.lower() in line.lower():
                    rel = file_path.relative_to(root)
                    matches.append(f"{rel}:{idx}: {line.strip()}")
        return "\n".join(matches[:50]) if matches else f"No matches for '{query}'."

    def calculate(self, expression: str) -> str:
        tree = ast.parse(expression, mode="eval")
        result = _safe_eval_math(tree)
        return str(result)

    def read_document(self, path: str) -> str:
        target = resolve_sandbox_path(self.config.sandbox_root, path)
        if not target.is_file():
            return f"File '{path}' not found."
        suffix = target.suffix.lower()
        limit = self.config.max_file_read_chars

        if suffix == ".pdf":
            try:
                from pypdf import PdfReader
            except ImportError:
                return "Missing dependency: run `pip install -r requirements.txt` to read PDFs."
            reader = PdfReader(str(target))
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        elif suffix == ".docx":
            try:
                from docx import Document
            except ImportError:
                return "Missing dependency: run `pip install -r requirements.txt` to read DOCX files."
            doc = Document(str(target))
            text = "\n".join(p.text for p in doc.paragraphs)
        else:
            text = target.read_text(encoding="utf-8")

        if len(text) > limit:
            return text[:limit] + f"\n... [truncated at {limit} chars]"
        return text

    def create_pdf(self, path: str, title: str, content: str) -> str:
        try:
            from fpdf import FPDF
        except ImportError:
            return "Missing dependency: run `pip install -r requirements.txt` to create PDFs."

        target = resolve_sandbox_path(self.config.sandbox_root, path)
        if target.exists() and self.config.require_hitl_for_overwrite:
            approved = confirm_action(
                f"Overwrite existing PDF '{path}'?",
                input_fn=self.hitl_input_fn,
                auto_approve=self.auto_approve_hitl,
            )
            if not approved:
                return f"Action cancelled by user: overwrite '{path}'."

        target.parent.mkdir(parents=True, exist_ok=True)
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 16)
        pdf.multi_cell(0, 10, title.encode("latin-1", "replace").decode("latin-1"))
        pdf.ln(4)
        pdf.set_font("Helvetica", "", 11)
        pdf.multi_cell(0, 7, content.encode("latin-1", "replace").decode("latin-1"))
        pdf.output(str(target))
        return f"Successfully created PDF at '{path}'."

    def create_docx(self, path: str, title: str, content: str) -> str:
        try:
            from docx import Document
        except ImportError:
            return "Missing dependency: run `pip install -r requirements.txt` to create DOCX files."

        target = resolve_sandbox_path(self.config.sandbox_root, path)
        if target.exists() and self.config.require_hitl_for_overwrite:
            approved = confirm_action(
                f"Overwrite existing DOCX '{path}'?",
                input_fn=self.hitl_input_fn,
                auto_approve=self.auto_approve_hitl,
            )
            if not approved:
                return f"Action cancelled by user: overwrite '{path}'."

        target.parent.mkdir(parents=True, exist_ok=True)
        doc = Document()
        doc.add_heading(title, level=1)
        for para in content.split("\n\n"):
            if para.strip():
                doc.add_paragraph(para.strip())
        doc.save(str(target))
        return f"Successfully created DOCX at '{path}'."
