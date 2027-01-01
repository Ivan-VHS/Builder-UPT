from __future__ import annotations

from builder_upt.app import main as legacy_main
from builder_upt.application import main as canonical_main


def test_legacy_app_entrypoint_reexports_the_canonical_router() -> None:
    assert legacy_main is canonical_main
