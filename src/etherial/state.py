from __future__ import annotations

import os
import shutil
import time
from pathlib import Path

from .palette import Palette


def state_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    p = Path(base) / "etherial"
    p.mkdir(parents=True, exist_ok=True)
    return p


def backups_dir() -> Path:
    p = state_dir() / "backups"
    p.mkdir(parents=True, exist_ok=True)
    return p


def palette_path() -> Path:
    return state_dir() / "current.json"


def save_current(palette: Palette) -> None:
    palette.save(palette_path())


def load_current() -> Palette | None:
    p = palette_path()
    if not p.exists():
        return None
    return Palette.load(p)


def backup_file(path: Path) -> Path | None:
    """Copy `path` into backups/ with a per-target tag the first time we see it.

    Returns the backup path, or None if the source doesn't exist.
    Existing backups are not overwritten, so the very first state is preserved.
    """
    if not path.exists():
        return None
    # Tag uses the absolute path, sanitized, so each unique file backs up once.
    tag = str(path.resolve()).strip("/").replace("/", "_")
    dest = backups_dir() / tag
    if not dest.exists():
        shutil.copy2(path, dest)
        # write a sidecar with the original path for restore
        (backups_dir() / (tag + ".path")).write_text(str(path.resolve()))
    return dest


def restore_all() -> list[Path]:
    """Restore every backed-up file to its original location. Returns list of restored paths."""
    restored: list[Path] = []
    for sidecar in backups_dir().glob("*.path"):
        tag = sidecar.stem
        backup = backups_dir() / tag
        if not backup.exists():
            continue
        original = Path(sidecar.read_text().strip())
        original.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(backup, original)
        restored.append(original)
    return restored
