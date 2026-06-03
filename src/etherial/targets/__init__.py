from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

from ..palette import Palette


@dataclass
class TargetResult:
    name: str
    ok: bool
    detail: str = ""


class Target:
    """Base for all targets. Subclasses set `name` and implement `apply`."""

    name: str = ""
    description: str = ""

    def is_available(self) -> bool:
        """Should we even attempt this target on this machine? Default yes."""
        return True

    def apply(self, palette: Palette) -> TargetResult:
        raise NotImplementedError


_registry: dict[str, Target] = {}


def register(target: Target) -> Target:
    if not target.name:
        raise ValueError(f"target {type(target).__name__} has no name")
    _registry[target.name] = target
    return target


def all_targets() -> list[Target]:
    # Import to trigger registration
    from . import (  # noqa: F401
        wallpaper, appearance, iterm2, ghostty, alacritty, kitty, wezterm,
        terminal_app, neovim, lazyvim, vscode, zed, helix, starship, tmux, btop, bat,
        lazygit, fzf, k9s,
    )
    return list(_registry.values())


def get_targets(only: Iterable[str] | None = None, skip: Iterable[str] | None = None) -> list[Target]:
    targets = all_targets()
    if only:
        only_set = set(only)
        targets = [t for t in targets if t.name in only_set]
    if skip:
        skip_set = set(skip)
        targets = [t for t in targets if t.name not in skip_set]
    return targets


# ---- Small helpers shared by many targets ----

def write_text_with_backup(path: Path, content: str, *, ensure_parent: bool = True) -> None:
    from ..state import backup_file
    if ensure_parent:
        path.parent.mkdir(parents=True, exist_ok=True)
    backup_file(path)
    path.write_text(content)


def replace_block(
    path: Path,
    block: str,
    *,
    start_marker: str = "# >>> etherial >>>",
    end_marker: str = "# <<< etherial <<<",
) -> None:
    """Insert or replace an etherial-managed block inside an existing config file."""
    from ..state import backup_file
    path.parent.mkdir(parents=True, exist_ok=True)
    backup_file(path)
    existing = path.read_text() if path.exists() else ""
    new_block = f"{start_marker}\n{block.rstrip()}\n{end_marker}\n"
    if start_marker in existing and end_marker in existing:
        before, _, rest = existing.partition(start_marker)
        _, _, after = rest.partition(end_marker)
        after = after.lstrip("\n")
        new_content = before.rstrip() + ("\n\n" if before.strip() else "") + new_block
        if after:
            new_content += "\n" + after
    else:
        sep = "\n\n" if existing.strip() else ""
        new_content = existing.rstrip() + sep + new_block
    path.write_text(new_content)
