"""Single application entry point for the Builder-UPT workbench and CLI."""
from __future__ import annotations

import sys
from collections.abc import Sequence


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if not arguments or arguments[0] in {"gui", "--gui"}:
        from .gui import BuilderWorkbench

        BuilderWorkbench().mainloop()
        return 0

    from .cli import main as cli_main

    return int(cli_main(arguments))


if __name__ == "__main__":
    raise SystemExit(main())
