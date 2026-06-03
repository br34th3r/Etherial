from __future__ import annotations

import json
import os
import re
from pathlib import Path

from ..palette import Palette
from ..state import backup_file
from . import Target, TargetResult, register


def _zed_dir() -> Path:
    # Zed on macOS uses ~/.config/zed.
    xdg = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(xdg) / "zed"


def _strip_jsonc(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    text = re.sub(r"^\s*//.*?$", "", text, flags=re.MULTILINE)
    text = re.sub(r",(\s*[}\]])", r"\1", text)
    return text


class Zed(Target):
    name = "zed"
    description = "Write a Zed custom theme and select it in settings.json."

    def apply(self, palette: Palette) -> TargetResult:
        themes_dir = _zed_dir() / "themes"
        themes_dir.mkdir(parents=True, exist_ok=True)
        out = themes_dir / "etherial.json"

        a = palette.accents
        appearance = "dark" if palette.mode == "dark" else "light"
        style = {
            "background": palette.background.hex,
            "foreground": palette.foreground.hex,
            "border": a[8].hex,
            "border.variant": a[8].hex,
            "editor.background": palette.background.hex,
            "editor.foreground": palette.foreground.hex,
            "editor.gutter.background": palette.background.hex,
            "editor.line_number": a[8].hex,
            "editor.active_line_number": palette.foreground.hex,
            "editor.active_line.background": a[8].hex,
            "editor.highlighted_line.background": a[8].hex,
            "panel.background": palette.background.hex,
            "panel.focused_border": a[4].hex,
            "tab_bar.background": palette.background.hex,
            "tab.active_background": palette.background.hex,
            "tab.inactive_background": a[8].hex,
            "status_bar.background": a[8].hex,
            "title_bar.background": palette.background.hex,
            "terminal.background": palette.background.hex,
            "terminal.foreground": palette.foreground.hex,
            "terminal.ansi.black": a[0].hex,
            "terminal.ansi.red": a[1].hex,
            "terminal.ansi.green": a[2].hex,
            "terminal.ansi.yellow": a[3].hex,
            "terminal.ansi.blue": a[4].hex,
            "terminal.ansi.magenta": a[5].hex,
            "terminal.ansi.cyan": a[6].hex,
            "terminal.ansi.white": a[7].hex,
            "terminal.ansi.bright_black": a[8].hex,
            "terminal.ansi.bright_red": a[9].hex,
            "terminal.ansi.bright_green": a[10].hex,
            "terminal.ansi.bright_yellow": a[11].hex,
            "terminal.ansi.bright_blue": a[12].hex,
            "terminal.ansi.bright_magenta": a[13].hex,
            "terminal.ansi.bright_cyan": a[14].hex,
            "terminal.ansi.bright_white": a[15].hex,
            "syntax": {
                "comment": {"color": palette.foreground.mix(palette.background, 0.55).hex},
                "string":  {"color": a[2].hex},
                "keyword": {"color": a[5].hex},
                "function":{"color": a[4].hex},
                "type":    {"color": a[3].hex},
                "number":  {"color": a[1].hex},
                "constant":{"color": a[1].hex},
                "variable":{"color": palette.foreground.hex},
            },
            "players": [{"cursor": palette.cursor.hex, "selection": a[8].hex, "background": a[4].hex}],
        }
        theme = {
            "$schema": "https://zed.dev/schema/themes/v0.2.0.json",
            "name": "Etherial",
            "author": "etherial",
            "themes": [{
                "name": "Etherial",
                "appearance": appearance,
                "style": style,
            }],
        }
        backup_file(out)
        out.write_text(json.dumps(theme, indent=2))

        # Point Zed's settings.json at the theme.
        settings_path = _zed_dir() / "settings.json"
        backup_file(settings_path)
        if settings_path.exists() and settings_path.read_text().strip():
            try:
                settings = json.loads(_strip_jsonc(settings_path.read_text()))
            except json.JSONDecodeError:
                settings = {}
        else:
            settings = {}
        settings["theme"] = "Etherial"
        settings_path.parent.mkdir(parents=True, exist_ok=True)
        settings_path.write_text(json.dumps(settings, indent=2))

        return TargetResult(self.name, True, str(out))


register(Zed())
