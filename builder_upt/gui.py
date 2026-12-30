"""Compatibility import for the canonical Builder-UPT desktop workbench."""

from .desktop import BuilderWorkbench, main

__all__ = ["BuilderWorkbench", "main"]

if __name__ == "__main__":
    raise SystemExit(main())
