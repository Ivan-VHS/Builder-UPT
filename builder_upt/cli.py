from __future__ import annotations
import argparse
import json
import os
import platform
import sys
import re
from pathlib import Path
from typing import Any
from . import __version__
from .detect import detect_project, inventory
from .doctor import diagnostics
from .errors import BuilderError
from .executor import run_plan, project_cache_path, default_cache_root
from .manifest import load_manifest
from .packaging import create_portable_zip, write_checksums
from .planner import build_plan
from .runtime_governor import RuntimeSnapshot, heat_band, worker_budget, retry_delay_ms, POLL_INTERVAL_MS


def _steps(raw: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return raw

def _load_plan(project_root: Path, target_id: str | None) -> tuple[dict[str, Any], Any]:
    config_path = project_root / "builder-upt.json"
    if not config_path.is_file():
        raise BuilderError("Project manifest builder-upt.json not found; run `builder-upt init`")
    data = load_manifest(config_path)
    chosen = next((t for t in data["targets"] if target_id is None or t["target_id"] == target_id), None)
    if chosen is None:
        raise BuilderError(f"Target not found: {target_id}")
    plan = build_plan(data["project_id"], chosen, _steps(chosen["steps"]))
    return data, plan

def create_manifest(path: str | Path, *, force: bool = False) -> Path:
    """Create the starter project manifest without executing any build steps."""
    root = Path(path).expanduser().resolve()
    project = detect_project(root)
    project_id = re.sub(r"[^a-z0-9._-]+", "-", project.name.lower()).strip(".-_") or "project"
    template = {
        "schema": "builder-upt.project.v1", "project_id": project_id,
        "name": project.name, "version": "0.1.0", "description": "",
        "targets": [{"target_id": f"{platform.system().lower()}-{platform.machine().lower()}", "maturity": "partial",
                     "steps": _default_steps(project.kind)}],
    }
    destination = root / "builder-upt.json"
    if destination.exists() and not force:
        raise BuilderError("builder-upt.json already exists; pass --force to replace it")
    destination.write_text(json.dumps(template, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return destination


def _cmd_init(args: argparse.Namespace) -> int:
    destination = create_manifest(args.path, force=args.force)
    print(f"Created {destination}")
    print("Review every argv and target maturity before using `builder-upt build`.")
    return 0

def _cmd_inspect(args: argparse.Namespace) -> int:
    project = detect_project(Path(args.path))
    output = {"project": {"name": project.name, "root": str(project.root), "kind": project.kind,
                          "manifest": str(project.manifest), "metadata": project.metadata},
              "toolchains": [t.__dict__ for t in inventory()]}
    print(json.dumps(output, indent=2, ensure_ascii=False))
    return 0

def _cmd_plan(args: argparse.Namespace) -> int:
    data, plan = _load_plan(Path(args.path).expanduser().resolve(), args.target)
    print(json.dumps(plan.as_dict(), indent=2, ensure_ascii=False))
    return 0

def _cmd_build(args: argparse.Namespace) -> int:
    root = Path(args.path).expanduser().resolve()
    data, plan = _load_plan(root, args.target)
    if not args.yes:
        raise BuilderError("Build not started. Use --yes after reviewing `builder-upt plan`.")
    output = Path(args.output).expanduser() if args.output else None
    # Keep the reviewed plan immutable. The executor expands only the two
    # documented path tokens after deriving the safe external output root.
    receipt = run_plan(plan, root, output=output, confirm=True, log=print)
    print(json.dumps(receipt, indent=2, ensure_ascii=False))
    return 0

def _cmd_package(args: argparse.Namespace) -> int:
    source = Path(args.source).expanduser()
    if source.is_symlink():
        raise BuilderError("Package source must not be a symbolic link")
    output_dir = (
        Path(args.output).expanduser()
        if args.output
        else default_cache_root() / "Builder-UPT" / "packages"
    )
    if output_dir.is_symlink():
        raise BuilderError("Package output directory must not be a symbolic link")
    def safe_label(value: str, fallback: str) -> str:
        label = re.sub(r"[^A-Za-z0-9._-]+", "-", value.strip()).strip(".-_")
        if not label or label in {".", ".."}:
            return fallback
        return label
    package_name = safe_label(args.name or source.name, source.name)
    version = safe_label(args.version, __version__)
    target_platform = safe_label(args.platform, platform.system().lower())
    target_arch = safe_label(args.arch, platform.machine().lower())
    target = output_dir / f"{package_name}-{version}-{target_platform}-{target_arch}.zip"
    result = create_portable_zip(
        source,
        target,
        product_name=package_name,
        version=version,
        platform=target_platform,
        arch=target_arch,
        reproducible=args.reproducible,
    )
    write_checksums(output_dir)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0

def _cmd_verify(args: argparse.Namespace) -> int:
    if args.receipt is not None:
        report = verify_build_receipt(args.receipt)
    elif args.package is not None:
        report = verify_portable_zip(args.package)
    else:
        report = verify_checksums(args.checksums)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


def _cmd_doctor(args: argparse.Namespace) -> int:
    print(json.dumps(diagnostics(), indent=2, ensure_ascii=False))
    return 0

def _cmd_runtime(args: argparse.Namespace) -> int:
    """Evaluate the bounded runtime policy from an explicit host snapshot."""
    try:
        snapshot = RuntimeSnapshot(
            cpu_percent=args.cpu_percent,
            memory_percent=args.memory_percent,
            io_wait_percent=args.io_wait_percent,
            queue_depth=args.queue_depth,
            gpu_utilization_percent=args.gpu_percent,
            gpu_memory_percent=args.gpu_memory_percent,
            gpu_vendor=args.gpu_vendor,
        )
        cpu_count = args.cpu_count if args.cpu_count is not None else (os.cpu_count() or 1)
        configured_limit = args.limit if args.limit is not None else cpu_count
        workers = worker_budget(
            snapshot, cpu_count=cpu_count, configured_limit=configured_limit
        )
        retry_example = retry_delay_ms(args.retry_attempt)
    except (TypeError, ValueError) as exc:
        raise BuilderError(f"Invalid runtime policy input: {exc}") from exc

    report = {
        "schema": "builder-upt.runtime-policy.v1",
        "telemetry_interval_ms": POLL_INTERVAL_MS,
        "heat_band": heat_band(snapshot),
        "worker_budget": workers,
        "retry_backoff_example_ms": retry_example,
        "snapshot": {
            "cpu_percent": snapshot.cpu_percent,
            "memory_percent": snapshot.memory_percent,
            "io_wait_percent": snapshot.io_wait_percent,
            "queue_depth": snapshot.queue_depth,
            "gpu_utilization_percent": snapshot.gpu_utilization_percent,
            "gpu_memory_percent": snapshot.gpu_memory_percent,
            "gpu_vendor": snapshot.gpu_vendor,
        },
        "execution_started": False,
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="builder-upt", description="Local project builder and release packager")
    parser.add_argument("--version", action="version", version=f"Builder-UPT {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("init", help="Detect a project and create a starter manifest")
    p.add_argument("path", nargs="?", default=".")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=_cmd_init)
    p = sub.add_parser("inspect", help="Inspect project and available toolchains without executing them")
    p.add_argument("path", nargs="?", default=".")
    p.set_defaults(func=_cmd_inspect)
    p = sub.add_parser("plan", help="Validate manifest and print deterministic build plan")
    p.add_argument("path", nargs="?", default=".")
    p.add_argument("--target")
    p.set_defaults(func=_cmd_plan)
    p = sub.add_parser("build", help="Execute the reviewed build plan")
    p.add_argument("path", nargs="?", default=".")
    p.add_argument("--target")
    p.add_argument("--output")
    p.add_argument("--yes", action="store_true", help="Confirm local build execution")
    p.set_defaults(func=_cmd_build)
    p = sub.add_parser("package", help="Create filtered portable ZIP and checksums")
    p.add_argument("source")
    p.add_argument("--output", default=None, help="Output directory (defaults to the per-user Builder-UPT package cache)")
    p.add_argument("--name")
    p.add_argument("--version", default=__version__)
    p.add_argument("--platform", default=platform.system().lower())
    p.add_argument("--arch", default=platform.machine().lower())
    p.add_argument(
        "--reproducible",
        action="store_true",
        help="Create byte-identical ZIP output for identical files and metadata",
    )
    p.set_defaults(func=_cmd_package)
    p = sub.add_parser("verify", help="Verify build receipts, portable archives or checksum trees")
    verify_group = p.add_mutually_exclusive_group(required=True)
    verify_group.add_argument("--receipt", type=Path, help="Verify a build receipt and its artifact bytes")
    verify_group.add_argument("--package", type=Path, help="Verify a Builder-UPT portable ZIP")
    verify_group.add_argument("--checksums", type=Path, help="Verify SHA256SUMS.txt and the recursive file tree")
    p.set_defaults(func=_cmd_verify)
    p = sub.add_parser("doctor", help="Report host and installed toolchains")
    p.set_defaults(func=_cmd_doctor)
    p = sub.add_parser("runtime", help="Evaluate runtime load policy from an explicit host snapshot")
    p.add_argument("--cpu-percent", type=float, default=0.0)
    p.add_argument("--memory-percent", type=float, default=0.0)
    p.add_argument("--io-wait-percent", type=float, default=0.0)
    p.add_argument("--queue-depth", type=int, default=0)
    p.add_argument("--gpu-percent", type=float, default=None,
                   help="Optional vendor-neutral GPU utilization from nvidia-smi or amd-smi")
    p.add_argument("--gpu-memory-percent", type=float, default=None,
                   help="Optional VRAM utilization percentage from nvidia-smi or amd-smi")
    p.add_argument("--gpu-vendor", choices=("nvidia", "amd", "other"), default=None,
                   help="Vendor label for the supplied GPU snapshot")
    p.add_argument("--cpu-count", type=int)
    p.add_argument("--limit", type=int)
    p.add_argument("--retry-attempt", type=int, default=1)
    p.set_defaults(func=_cmd_runtime)
    return parser

def _launch_desktop() -> int:
    """Start the canonical Tk workbench without changing the CLI contract."""
    try:
        from desktop.builder_upt import main as desktop_main
    except ImportError as exc:
        print(f"Builder-UPT desktop UI is unavailable: {exc}", file=sys.stderr)
        return 2
    return int(desktop_main())


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if not arguments or arguments[0] in {"ui", "gui"}:
        if len(arguments) > 1:
            build_parser().error("the UI launcher does not accept CLI subcommand arguments")
        return _launch_desktop()

    parser = build_parser()
    args = parser.parse_args(arguments)
    try:
        return int(args.func(args))
    except BuilderError as exc:
        print(json.dumps({"error": exc.as_dict()}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
