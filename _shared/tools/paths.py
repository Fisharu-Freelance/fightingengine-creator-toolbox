"""Resolve public workspace paths while preserving existing character folders."""
from __future__ import annotations

from pathlib import Path


def character_path(root: str | Path, name: str) -> tuple[Path, str | None]:
    """Return the old character folder when present, otherwise workspace/<name>.

    Existing folders remain stable for current fighters. New fighters are placed
    under workspace so generated and private work never lands in the public tree.
    """
    root = Path(root)
    old = root / "characters" / name
    if old.exists():
        return old, None
    return root / "workspace" / "characters" / name, (
        f"workspace: using {root / 'workspace' / 'characters' / name}"
    )


def stage_path(root: str | Path, stage: str) -> tuple[Path, str | None]:
    """Resolve a stage's workspace folder, retaining an existing old folder."""
    root = Path(root)
    old = root / stage
    if old.exists():
        return old, None
    return root / "workspace" / stage, f"workspace: using {root / 'workspace' / stage}"
