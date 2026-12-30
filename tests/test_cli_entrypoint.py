from __future__ import annotations

from builder_upt import cli


def test_default_entrypoint_launches_desktop(monkeypatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr(cli, "_launch_desktop", lambda: calls.append("desktop") or 0)

    assert cli.main([]) == 0
    assert calls == ["desktop"]


def test_ui_alias_launches_desktop(monkeypatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr(cli, "_launch_desktop", lambda: calls.append("desktop") or 0)

    assert cli.main(["ui"]) == 0
    assert calls == ["desktop"]


def test_gui_alias_launches_desktop(monkeypatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr(cli, "_launch_desktop", lambda: calls.append("desktop") or 0)

    assert cli.main(["gui"]) == 0
    assert calls == ["desktop"]


def test_existing_doctor_cli_remains_available(capsys) -> None:
    assert cli.main(["doctor"]) == 0
    assert '"python"' in capsys.readouterr().out
