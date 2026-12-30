from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from builder_upt import mcp_server


class ProtocolTests(unittest.TestCase):
    def test_initialize_and_tool_catalog(self) -> None:
        initialized = mcp_server.handle_message({
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2025-11-25"},
        })
        self.assertEqual(initialized["result"]["serverInfo"]["name"], "builder-upt")
        listed = mcp_server.handle_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = {item["name"] for item in listed["result"]["tools"]}
        self.assertEqual(names, {
            "builder_upt_doctor", "builder_upt_inspect", "builder_upt_plan",
            "builder_upt_build", "builder_upt_package",
        })

    def test_unknown_tool_is_rejected(self) -> None:
        response = mcp_server.handle_message({
            "jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {"name": "run_shell", "arguments": {"command": "whoami"}},
        })
        self.assertEqual(response["error"]["code"], -32602)


class BoundaryTests(unittest.TestCase):
    def test_project_paths_are_confined(self) -> None:
        with tempfile.TemporaryDirectory() as allowed, tempfile.TemporaryDirectory() as outside:
            project = Path(allowed) / "project"
            project.mkdir()
            with patch.dict(os.environ, {"BUILDER_UPT_ALLOWED_ROOTS": allowed}):
                self.assertEqual(mcp_server._project_path(str(project)), project.resolve())
                with self.assertRaisesRegex(ValueError, "outside configured"):
                    mcp_server._project_path(outside)

    def test_build_and_package_require_confirmation(self) -> None:
        with self.assertRaisesRegex(ValueError, "confirmed=true"):
            mcp_server._build({"path": "not-used", "confirmed": False})
        with self.assertRaisesRegex(ValueError, "confirmed=true"):
            mcp_server._package({"source": "not-used", "output": "not-used", "confirmed": False})

    def test_package_output_cannot_overlap_source(self) -> None:
        with tempfile.TemporaryDirectory() as allowed:
            source = Path(allowed) / "project"
            source.mkdir()
            nested = source / "release"
            nested.mkdir()
            with patch.dict(os.environ, {"BUILDER_UPT_ALLOWED_ROOTS": allowed}):
                with self.assertRaisesRegex(ValueError, "must not overlap"):
                    mcp_server._package({
                        "source": str(source), "output": str(nested), "confirmed": True,
                    })

    def test_plan_is_read_only(self) -> None:
        tools = {item["name"]: item for item in mcp_server.TOOLS}
        self.assertIn("does not execute", tools["builder_upt_plan"]["description"])
        self.assertIn("confirmed=true", tools["builder_upt_build"]["description"])


if __name__ == "__main__":
    unittest.main()
