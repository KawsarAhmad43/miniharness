"""Automated security and functional tests for the AI Agent Harness."""

import tempfile
import unittest
from pathlib import Path

from miniharness.agent import AgentHarness
from miniharness.config import HarnessConfig, load_settings, save_settings
from miniharness.security import SecurityError, resolve_sandbox_path
from miniharness.setup_manager import check_setup_status, save_setup_state
from miniharness.tools import ToolRegistry


class TestAgentHarness(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.sandbox = Path(self._tmp.name) / "sandbox_workspace"
        self.config = HarnessConfig(
            sandbox_root=self.sandbox, max_steps=5, model_provider="mock"
        )
        self.tools = ToolRegistry(self.config, auto_approve_hitl=False)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_blocks_path_traversal(self) -> None:
        with self.assertRaises(SecurityError):
            resolve_sandbox_path(self.sandbox, "../outside.txt")

    def test_blocks_absolute_path(self) -> None:
        with self.assertRaises(SecurityError):
            resolve_sandbox_path(self.sandbox, "C:/Windows/System32/drivers/etc/hosts")

    def test_write_and_read_inside_sandbox(self) -> None:
        write_res = self.tools.execute(
            "write_file", {"path": "notes/test.txt", "content": "hello harness"}
        )
        self.assertIn("Successfully wrote", write_res)
        read_res = self.tools.execute("read_file", {"path": "notes/test.txt"})
        self.assertEqual(read_res, "hello harness")

    def test_hitl_blocks_overwrite_when_declined(self) -> None:
        self.tools.execute("write_file", {"path": "doc.txt", "content": "v1"})
        declining_tools = ToolRegistry(
            self.config, hitl_input_fn=lambda _: "n", auto_approve_hitl=False
        )
        res = declining_tools.execute("write_file", {"path": "doc.txt", "content": "v2"})
        self.assertIn("Action cancelled", res)
        self.assertEqual(declining_tools.execute("read_file", {"path": "doc.txt"}), "v1")

    def test_safe_calculator(self) -> None:
        self.assertEqual(self.tools.execute("calculate", {"expression": "12 * 8 + 4"}), "100.0")
        err = self.tools.execute("calculate", {"expression": "__import__('os').system('dir')"})
        self.assertIn("ToolError", err)

    def test_agent_loop_end_to_end(self) -> None:
        agent = AgentHarness(config=self.config, tools=self.tools)
        reply = agent.run("Please write a note")
        self.assertIn("Successfully wrote", reply)
        self.assertTrue((self.sandbox / "notes" / "hello.txt").is_file())

    def test_settings_persistence(self) -> None:
        settings_path = Path(self._tmp.name) / "settings.json"
        cfg = HarnessConfig(
            sandbox_root=self.sandbox,
            model_name="gemma4:e4b",
            compute_mode="cpu",
            max_steps=7,
        )
        save_settings(cfg, settings_path)
        loaded = load_settings(HarnessConfig(sandbox_root=self.sandbox), settings_path)
        self.assertEqual(loaded.model_name, "gemma4:e4b")
        self.assertEqual(loaded.compute_mode, "cpu")
        self.assertEqual(loaded.max_steps, 7)

    def test_read_document_text_fallback(self) -> None:
        self.tools.execute("write_file", {"path": "study.md", "content": "# AI Notes\nKey point."})
        res = self.tools.execute("read_document", {"path": "study.md"})
        self.assertIn("AI Notes", res)

    def test_setup_detects_requirements_change(self) -> None:
        req = Path(self._tmp.name) / "requirements.txt"
        state = Path(self._tmp.name) / ".setup.json"
        req.write_text("pypdf>=4.0.0\n", encoding="utf-8")
        save_setup_state(req, state)

        req.write_text("pypdf>=4.0.0\nfpdf2>=2.7.0\n", encoding="utf-8")
        needs, reason = check_setup_status(req, state)
        self.assertTrue(needs)
        self.assertIn("changed", reason)


if __name__ == "__main__":
    unittest.main()
