from __future__ import annotations

import os
from pathlib import Path

from ..palette import Palette
from . import Target, TargetResult, register, replace_block


def _ghostty_config() -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(xdg) / "ghostty" / "config"


class Ghostty(Target):
    name = "ghostty"
    description = "Inject a managed color block into ~/.config/ghostty/config."

    def apply(self, palette: Palette) -> TargetResult:
        path = _ghostty_config()
        lines = [
            f"background = {palette.background.hex_no_hash}",
            f"foreground = {palette.foreground.hex_no_hash}",
            f"cursor-color = {palette.cursor.hex_no_hash}",
            f"selection-background = {palette.accents[8].hex_no_hash}",
            f"selection-foreground = {palette.foreground.hex_no_hash}",
        ]
        for i in range(16):
            lines.append(f"palette = {i}={palette.accents[i].hex_no_hash}")
        # use ghostty's comment syntax for the markers
        replace_block(
            path,
            "\n".join(lines),
            start_marker="# >>> etherial >>>",
            end_marker="# <<< etherial <<<",
        )
        return TargetResult(self.name, True, str(path))


register(Ghostty())
