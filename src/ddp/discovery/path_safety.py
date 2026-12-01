from __future__ import annotations

from pathlib import Path

from ddp.core.exceptions import PathSafetyError


def resolve_within_root(root: Path, candidate: Path) -> Path:
    """Ensure candidate resolves inside root. Raises PathSafetyError otherwise."""
    root_resolved = root.resolve()
    candidate_resolved = candidate.resolve()
    try:
        candidate_resolved.relative_to(root_resolved)
    except ValueError as exc:
        raise PathSafetyError(
            f"path escapes configured root: {candidate}"
        ) from exc
    return candidate_resolved


def is_under_root(root: Path, candidate: Path) -> bool:
    try:
        resolve_within_root(root, candidate)
        return True
    except PathSafetyError:
        return False
