from pathlib import Path

import pytest

from ddp.core.exceptions import PathSafetyError
from ddp.discovery.path_safety import is_under_root, resolve_within_root


def test_resolve_within_root(tmp_path: Path):
    root = tmp_path / "root"
    root.mkdir()
    child = root / "a" / "b.txt"
    child.parent.mkdir(parents=True)
    child.write_text("x", encoding="utf-8")
    assert resolve_within_root(root, child) == child.resolve()


def test_path_escape_rejected(tmp_path: Path):
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "secret.txt"
    outside.write_text("no", encoding="utf-8")
    with pytest.raises(PathSafetyError):
        resolve_within_root(root, outside)
    assert is_under_root(root, outside) is False
