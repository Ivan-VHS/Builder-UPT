"""Dependency-free MCP stdio server exposing Builder-UPT's named build actions.

It delegates to the existing CLI and manifest-based executor. Project paths are
restricted to BUILDER_UPT_ALLOWED_ROOTS; arbitrary shell commands are not exposed.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

PROTOCOL_VERSION = "2025-11-25"
SERVER_NAME = "builder-upt"
PACKAGE_ROOT = Path(__file__).resolve().parents[1]
MAX_OUTPUT_CHARS = 40_000


def _allowed_roots() -> tuple[Path, ...]:
    raw = os.environ.get("BUILDER_UPT_ALLOWED_ROOTS", "").strip()
    values = [Path(item).expanduser() for item in raw.split(os.pathsep) if item.strip()]
    if not values:
        values = [Path.cwd()]
    roots: list[Path] = []
    for value in values:
        try:
            root = value.resolve(strict=True)
        except OSError:
            continue
        if root.is_dir() and root not in roots:
            roots.append(root)
    return tuple(roots)


def _inside(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def _project_path(value: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("path must be a non-empty project directory")
    path = Path(value).expanduser().resolve(strict=True)
    if not path.is_dir():
        raise ValueError("path must be an existing project directory")
    if not any(_inside(path, root) for root in _allowed_roots()):
        raise ValueError(f"project is outside configured BUILDER_UPT_ALLOWED_ROOTS: {path}")
    return path


def _run(argv: list[str], *, timeout: int = 120) -> dict[str, Any]:
    completed = subprocess.run(
        [sys.executable, "-m", "builder_upt.cli", *argv],
        cwd=PACKAGE_ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, check=False, shell=False,
    )
    output = (completed.stdout or "")[-MAX_OUTPUT_CHARS:]
    result = {"exit_code": completed.returncode, "output": output}
    if completed.returncode:
        raise RuntimeError(f"Builder-UPT command failed ({completed.returncode}):\n{output}")
    return result


def _doctor(_: dict[str, Any]) -> dict[str, Any]:
    return _run(["doctor"])


def _inspect(args: dict[str, Any]) -> dict[str, Any]:
    path = _project_path(args.get("path", ""))
    return {"project_path": str(path), **_run(["inspect", str(path)])}


def _plan(args: dict[str, Any]) -> dict[str, Any]:
    path = _project_path(args.get("path", ""))
    command = ["plan", str(path)]
    target = args.get("target")
    if target:
        if not isinstance(target, str) or not target.strip() or target.startswith("-"):
            raise ValueError("target must be a non-option target id")
        command.extend(["--target", target])
    return {"project_path": str(path), **_run(command)}


def _build(args: dict[str, Any]) -> dict[str, Any]:
    if args.get("confirmed") is not True:
        raise ValueError("build execution requires confirmed=true after reviewing builder_upt_plan")
    path = _project_path(args.get("path", ""))
    command = ["build", str(path)]
    target = args.get("target")
    if target:
        if not isinstance(target, str) or not target.strip() or target.startswith("-"):
            raise ValueError("target must be a non-option target id")
        command.extend(["--target", target])
    output = args.get("output")
    if output:
        output_path = Path(output).expanduser().resolve()
        if not any(_inside(output_path, root) for root in _allowed_roots()):
            raise ValueError("build output path must be inside configured BUILDER_UPT_ALLOWED_ROOTS")
        command.extend(["--output", str(output_path)])
    return {"project_path": str(path), **_run(command + ["--yes"], timeout=3600)}


def _package(args: dict[str, Any]) -> dict[str, Any]:
    if args.get("confirmed") is not True:
        raise ValueError("package creation requires confirmed=true")
    source = _project_path(args.get("source", ""))
    output = Path(args.get("output", "")).expanduser().resolve()
    if not any(_inside(output, root) for root in _allowed_roots()):
        raise ValueError("package output path must be inside configured BUILDER_UPT_ALLOWED_ROOTS")
    if output == source or _inside(output, source) or _inside(source, output):
        raise ValueError("package output must not overlap the source project directory")
    command = ["package", str(source), "--output", str(output)]
    for key, flag in (("name", "--name"), ("version", "--version"), ("platform", "--platform"), ("arch", "--arch")):
        value = args.get(key)
        if value is not None:
            if not isinstance(value, str) or not value.strip() or value.startswith("-"):
                raise ValueError(f"{key} must be a non-empty value")
            command.extend([flag, value])
    return {"source": str(source), **_run(command, timeout=600)}


def _tool(name: str, description: str, properties: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {"name": name, "description": description, "inputSchema": {
        "type": "object", "properties": properties, "required": required, "additionalProperties": False}}


_STRING = {"type": "string"}
_BOOL = {"type": "boolean"}
TOOLS = [
    _tool("builder_upt_doctor", "Diagnose local host prerequisites and installed build toolchains.", {}, []),
    _tool("builder_upt_inspect", "Inspect an allowed local project and available toolchains; does not build.", {"path": _STRING}, ["path"]),
    _tool("builder_upt_plan", "Validate builder-upt.json and return the deterministic build plan; does not execute it.", {"path": _STRING, "target": _STRING}, ["path"]),
    _tool("builder_upt_build", "Execute the validated manifest plan after builder_upt_plan; requires confirmed=true.", {"path": _STRING, "target": _STRING, "output": _STRING, "confirmed": _BOOL}, ["path", "confirmed"]),
    _tool("builder_upt_package", "Create a filtered ZIP and checksums from an allowed project; requires confirmed=true.", {
        "source": _STRING, "output": _STRING, "name": _STRING, "version": _STRING,
        "platform": _STRING, "arch": _STRING, "confirmed": _BOOL}, ["source", "output", "confirmed"]),
]
HANDLERS = {
    "builder_upt_doctor": _doctor,
    "builder_upt_inspect": _inspect,
    "builder_upt_plan": _plan,
    "builder_upt_build": _build,
    "builder_upt_package": _package,
}


def handle_message(message: dict[str, Any]) -> dict[str, Any] | None:
    method, request_id = message.get("method"), message.get("id")
    if isinstance(method, str) and method.startswith("notifications/"):
        return None
    if method == "initialize":
        params = message.get("params", {})
        version = params.get("protocolVersion") if isinstance(params, dict) else None
        return {"jsonrpc": "2.0", "id": request_id, "result": {
            "protocolVersion": version if version in {"2025-11-25", "2025-06-18", "2024-11-05"} else PROTOCOL_VERSION,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": SERVER_NAME, "version": "1.0.0"}}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": request_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = message.get("params", {})
        if not isinstance(params, dict) or params.get("name") not in HANDLERS or not isinstance(params.get("arguments", {}), dict):
            return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32602, "message": "unknown tool or invalid arguments"}}
        try:
            result = HANDLERS[params["name"]](params.get("arguments", {}))
            return {"jsonrpc": "2.0", "id": request_id, "result": {
                "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}], "isError": False}}
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": request_id, "result": {
                "content": [{"type": "text", "text": f"{type(exc).__name__}: {exc}"}], "isError": True}}
    if request_id is None:
        return None
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": f"method not found: {method}"}}


def main() -> int:
    for raw in sys.stdin:
        try:
            message = json.loads(raw)
            response = handle_message(message) if isinstance(message, dict) and message.get("jsonrpc") == "2.0" else {
                "jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "invalid JSON-RPC message"}}
        except json.JSONDecodeError as exc:
            response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}
        except Exception as exc:
            response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32603, "message": str(exc)}}
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False, separators=(",", ":")) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
