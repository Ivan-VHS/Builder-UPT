"""Single application entry point for Builder-UPT's desktop and CLI workspaces."""

from __future__ import annotations

import sys
from collections.abc import Sequence


def _run_desktop() -> int:
    try:
        from .desktop import main as desktop_main
    except ImportError as exc:
        print(f"Builder-UPT desktop workbench is unavailable: {exc}", file=sys.stderr)
        return 2
    return int(desktop_main())


def main(argv: Sequence[str] | None = None) -> int:
    """Launch the desktop workbench by default, or route a CLI command.

    The desktop and command-line surfaces share the same builder_upt domain
    modules. Build execution remains explicit and requires the CLI's --yes
    acknowledgement or the desktop confirmation dialog.
    """
    args = list(sys.argv[1:] if argv is None else argv)

    if not args:
        return _run_desktop()

    if args[0] in {"gui", "desktop"}:
        if len(args) != 1:
            print("The desktop command does not accept extra arguments.", file=sys.stderr)
            return 2
        return _run_desktop()

    from .cli import main as cli_main

    return int(cli_main(args))


if __name__ == "__main__":
    raise SystemExit(main())
