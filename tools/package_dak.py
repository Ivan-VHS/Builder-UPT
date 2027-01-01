#!/usr/bin/env python3
"""Build and verify a .dak artifact through the canonical dak-exec CLI."""
from __future__ import annotations
import argparse, hashlib, json, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

def run_checked(command: list[str]) -> None:
    result = subprocess.run(command, check=False, capture_output=True, text=True, timeout=120)
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    if result.returncode:
        raise RuntimeError(f"command failed with exit code {result.returncode}: {command[0]}")

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--module", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--dak-exec", default="dak-exec")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    try:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        if not isinstance(manifest, dict) or manifest.get("schema") != "dak.manifest.v1" or manifest.get("target") != "wasm32-wasip1":
            raise ValueError("manifest must declare dak.manifest.v1 and wasm32-wasip1")
        if args.output.exists() and not args.overwrite:
            raise FileExistsError(f"refusing to overwrite {args.output}; pass --overwrite explicitly")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        run_checked([args.dak_exec, "pack", "--manifest", str(args.manifest), "--module", str(args.module), "--out", str(args.output)])
        run_checked([args.dak_exec, "verify", str(args.output)])
        receipt = {
            "schema": "builder-upt.dak-package-receipt.v1",
            "artifact": args.output.name,
            "artifact_size": args.output.stat().st_size,
            "artifact_sha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
            "format": "DAKEXE 1.0",
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "verification": "passed"
        }
        receipt_path = args.output.with_suffix(args.output.suffix + ".receipt.json")
        receipt_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"receipt: {receipt_path}")
        return 0
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired, json.JSONDecodeError) as exc:
        print(f"package_dak: {exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
