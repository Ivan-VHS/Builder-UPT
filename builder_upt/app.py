"""Compatibility alias for Builder-UPT's canonical application entry point.

The command router lives in :mod:`builder_upt.application`.
"""
from .application import main

if __name__ == "__main__":
    raise SystemExit(main())
