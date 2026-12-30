import json
from argparse import Namespace

import pytest

from builder_upt.cli import _cmd_build
from builder_upt.errors import BuilderError


def test_unconfirmed_build_does_not_create_output_directory(tmp_path):
    project = tmp_path / "demo"
    project.mkdir()
    manifest = {
        "schema": "builder-upt.project.v1",
        "project_id": "demo",
        "name": "Demo",
        "targets": [
            {
                "target_id": "local",
                "maturity": "partial",
                "steps": [{"step_id": "test", "argv": ["python", "-V"]}],
            }
        ],
    }
    (project / "builder-upt.json").write_text(json.dumps(manifest), encoding="utf-8")
    output = tmp_path / "build-output"

    args = Namespace(path=str(project), target=None, output=str(output), yes=False)
    with pytest.raises(BuilderError, match="Build not started"):
        _cmd_build(args)

    assert not output.exists()
