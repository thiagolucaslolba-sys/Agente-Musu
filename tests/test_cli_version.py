import pytest

from muso.cli import main


@pytest.mark.parametrize("flag", ["--version", "-V"])
def test_cli_version_flags_are_offline_and_read_only(flag, capsys, tmp_path, monkeypatch):
    queue_file = tmp_path / "queue.json"
    monkeypatch.setenv("MUSO_QUEUE_FILE", str(queue_file))

    with pytest.raises(SystemExit) as exc_info:
        main([flag])

    assert exc_info.value.code == 0
    assert capsys.readouterr().out.strip() == "muso 0.1.0"
    assert not queue_file.exists()
