"""Compatibility import for the canonical Builder-UPT desktop workbench.

The single GUI implementation lives in :mod:`builder_upt.desktop`.
"""

from .desktop import BuilderWorkbench, main

__all__ = ["BuilderWorkbench", "main"]

if __name__ == "__main__":
    raise SystemExit(main())
