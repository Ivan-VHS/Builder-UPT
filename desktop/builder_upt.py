"""Compatibility launcher for the canonical Builder-UPT desktop application."""

from builder_upt.application import main as application_main


def main() -> int:
    """Launch the unified desktop workbench."""
    return application_main(["gui"])


if __name__ == "__main__":
    raise SystemExit(main())
