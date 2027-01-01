from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "builder_upt" / "desktop.py"


def test_project_foundry_controls_keep_large_targets() -> None:
    source = SOURCE.read_text(encoding="utf-8")
    assert 'padding=(15, 14)' in source
    assert 'padding=(12, 13)' in source
    assert 'rowheight=40' in source
    assert 'style.configure("TEntry", padding=(11, 11)' in source
