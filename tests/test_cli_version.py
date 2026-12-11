import tomllib
from pathlib import Path

import pytest

from muso._version import __version__
from muso.cli import main


@pytest.mark.parametrize("flag", ["--version", "-V"])
def test_cli_version_flags_are_offline_and_read_only(flag, capsys, tmp_path, monkeypatch):
    queue_file = tmp_path / "queue.json"
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(queue_file))

    with pytest.raises(SystemExit) as exc_info:
        main([flag])

    assert exc_info.value.code == 0
    assert capsys.readouterr().out.strip() == f"muso {__version__}"
    assert not queue_file.exists()


def test_build_metadata_uses_the_same_version_source():
    project_file = Path(__file__).resolve().parents[1] / "pyproject.toml"
    metadata = tomllib.loads(project_file.read_text(encoding="utf-8"))

    assert metadata["project"]["dynamic"] == ["version"]
    assert metadata["tool"]["setuptools"]["dynamic"]["version"]["attr"] == (
        "muso._version.__version__"
    )
