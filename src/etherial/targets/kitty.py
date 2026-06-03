from __future__ import annotations

import os
import subprocess
from pathlib import Path

from ..palette import Palette
from ..state import backup_file
from . import Target, TargetResult, register, replace_block


def _config_dir() -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(xdg) / "kitty"


class Kitty(Target):
    name = "kitty"
    description = "Write a kitty theme and include it from kitty.conf. Live-reload via `kitty +kitten`."

    def apply(self, palette: Palette) -> TargetResult:
        cfg_dir = _config_dir()
        themes = cfg_dir / "themes"
        themes.mkdir(parents=True, exist_ok=True)
        theme = themes / "etherial.conf"

        a = palette.accents
        lines = [
            f"background {palette.background.hex}",
            f"foreground {palette.foreground.hex}",
            f"cursor {palette.cursor.hex}",
            f"cursor_text_color {palette.background.hex}",
            f"selection_background {a[8].hex}",
            f"selection_foreground {palette.foreground.hex}",
            f"url_color {a[4].hex}",
        ]
        for i in range(16):
            lines.append(f"color{i} {a[i].hex}")
        backup_file(theme)
        theme.write_text("\n".join(lines) + "\n")

        # Ensure kitty.conf includes the theme. Use a managed block so we don't duplicate.
        conf = cfg_dir / "kitty.conf"
        replace_block(
            conf,
            "include themes/etherial.conf",
            start_marker="# >>> etherial >>>",
            end_marker="# <<< etherial <<<",
        )

        # Try to live-reload running kitty instances; non-fatal if unavailable.
        try:
            subprocess.run(
                ["kitty", "+kitten", "themes", "--reload-in=all", "etherial"],
                check=False, capture_output=True, timeout=5,
            )
        except FileNotFoundError:
            pass

        return TargetResult(self.name, True, str(theme))


register(Kitty())
