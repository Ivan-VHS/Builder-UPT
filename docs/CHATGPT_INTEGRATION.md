# Builder-UPT local MCP integration

Builder-UPT exposes the existing build workbench to a local MCP-enabled ChatGPT desktop or Codex host. It does not introduce a second build engine and does not expose arbitrary shell execution.

## Tools

- builder_upt_doctor — local host and toolchain diagnostics.
- builder_upt_inspect — project and toolchain inventory.
- builder_upt_plan — validates builder-upt.json and returns the deterministic dependency-ordered plan without executing commands.
- builder_upt_build — runs the reviewed manifest plan and requires confirmed=true.
- builder_upt_package — creates a filtered portable ZIP and checksums and requires confirmed=true.

The server is dependency-free and uses MCP stdio. It delegates to the existing CLI and the established executor checks.

## Install

From the Builder-UPT checkout:

~~~powershell
python -m pip install -e .
~~~

The package installs the builder-upt-mcp console command. It can also run as:

~~~powershell
python -m builder_upt.mcp_server
~~~

## Host configuration

The SAM installer adds this MCP server automatically when Builder-UPT is a direct child checkout of the configured workspace root:

~~~toml
[mcp_servers.builder_upt]
command = "python"
args = ["-m", "builder_upt.mcp_server"]
startup_timeout_sec = 30
tool_timeout_sec = 3600

[mcp_servers.builder_upt.env]
BUILDER_UPT_ALLOWED_ROOTS = "D:\\src"
~~~

Replace D:\src with the parent directory containing the project checkouts. The server resolves every project path and refuses paths outside the configured roots. Multiple roots use the OS path separator.

## Recommended flow

1. Run builder_upt_doctor.
2. Run builder_upt_inspect for the target project.
3. Run builder_upt_plan and review targets, commands and output paths.
4. Only then run builder_upt_build with confirmed=true.
5. Use builder_upt_package with confirmed=true after reviewing the source and output folders.

A successful tool response reports the local CLI result; it does not imply that a release was published or that GitHub accepted an artifact.
