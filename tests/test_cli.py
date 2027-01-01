import json
from argparse import Namespace

import pytest

from builder_upt.cli import _cmd_build, build_parser
from builder_upt.errors import BuilderError


def test_unconfirmed_build_does_not_create_output_directory(tmp_path):
    project = tmp_path / "demo"
    project.mkdir()
    manifest = {
        "schema": "builder-upt.project.v1",
        "project_id": "demo",
        "name": "Demo",
        "version": "0.1.0",
        "targets": [
            {
                "target_id": "local",
                "maturity": "partial",
                "steps": [
                    {
                        "step_id": "test",
                        "toolchain": "python",
                        "argv": ["python", "-V"],
                        "dependencies": [],
                    }
                ],
            }
        ],
    }
    (project / "builder-upt.json").write_text(json.dumps(manifest), encoding="utf-8")
    output = tmp_path / "build-output"

    args = Namespace(path=str(project), target=None, output=str(output), yes=False)
    with pytest.raises(BuilderError, match="Build not started"):
        _cmd_build(args)

    assert not output.exists()



def test_cli_verify_build_receipt_and_artifact_bytes(tmp_path, capsys):
    from builder_upt.executor import run_plan
    from builder_upt.models import BuildPlan, BuildStep

    source = tmp_path / "src"
    source.mkdir()
    output = tmp_path / "cache"
    code = (
        "from pathlib import Path; import sys; "
        "Path(sys.argv[1]).write_bytes(b'cli verified')"
    )
    plan = BuildPlan(
        "builder-upt.build-plan.v1",
        "demo",
        "local",
        "verified",
        (
            BuildStep(
                "build",
                (),
                "python",
                ("python", "-c", code, "{output}/cli.bin"),
                ("cli.bin",),
            ),
        ),
    )
    run_plan(plan, source, output=output, confirm=True)

    args = build_parser().parse_args(
        ["verify", "--receipt", str(output / "builder-upt-receipt.json")]
    )
    assert args.func(args) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["valid"] is True
    assert report["artifacts_verified"] == 1


def test_cli_verify_portable_package_and_recursive_checksums(tmp_path, capsys):
    from builder_upt.packaging import create_portable_zip, write_checksums

    source = tmp_path / "source"
    source.mkdir()
    (source / "app.txt").write_text("hello", encoding="utf-8")
    release = tmp_path / "release"
    package = release / "demo.zip"
    create_portable_zip(source, package, product_name="Demo", version="1.0")
    write_checksums(release)

    args = build_parser().parse_args(["verify", "--package", str(package)])
    assert args.func(args) == 0
    assert json.loads(capsys.readouterr().out)["valid"] is True

    args = build_parser().parse_args(["verify", "--checksums", str(release)])
    assert args.func(args) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["valid"] is True
    assert report["files"] == 1


def test_package_cli_supports_explicit_reproducible_mode():
    args = build_parser().parse_args(
        ["package", ".", "--reproducible"]
    )
    assert args.reproducible is True


def test_verify_cli_requires_exactly_one_verification_subject():
    parser = build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["verify"])
    with pytest.raises(SystemExit):
        parser.parse_args(["verify", "--receipt", "receipt.json", "--package", "app.zip"])



def test_cli_build_receipt_uses_the_exact_reviewed_plan_fingerprint(tmp_path, capsys):
    from builder_upt.cli import _load_plan

    project = tmp_path / "fingerprinted-project"
    project.mkdir()
    manifest = {
        "schema": "builder-upt.project.v1",
        "project_id": "fingerprinted-project",
        "name": "Fingerprint check",
        "version": "1.0.0",
        "targets": [
            {
                "target_id": "local",
                "maturity": "partial",
                "steps": [
                    {
                        "step_id": "build",
                        "dependencies": [],
                        "toolchain": "python",
                        "argv": [
                            "python",
                            "-c",
                            "print('fingerprint-stable')",
                        ],
                    }
                ],
            }
        ],
    }
    (project / "builder-upt.json").write_text(
        json.dumps(manifest), encoding="utf-8"
    )
    _, reviewed_plan = _load_plan(project, None)
    expected_fingerprint = reviewed_plan.plan_sha256

    output = tmp_path / "build-output"
    args = Namespace(
        path=str(project),
        target=None,
        output=str(output),
        yes=True,
    )
    assert _cmd_build(args) == 0
    rendered = capsys.readouterr().out
    receipt_start = rendered.find("{\n")
    assert receipt_start >= 0
    receipt = json.loads(rendered[receipt_start:])
    assert receipt["plan_sha256"] == expected_fingerprint
    assert receipt["status"] == "succeeded"



def test_package_cli_defaults_to_the_canonical_application_version():
    from builder_upt import __version__

    args = build_parser().parse_args(["package", "."])
    assert args.version == __version__
