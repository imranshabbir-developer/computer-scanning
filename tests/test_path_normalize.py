from pathlib import Path

from ddp.core.paths import normalize_fs_path


def test_strips_quotes_and_whitespace(tmp_path: Path):
    target = tmp_path / "folder"
    target.mkdir()
    quoted = f'  "{target}"  '
    assert normalize_fs_path(quoted) == Path(str(target))
