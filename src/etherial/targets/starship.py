from __future__ import annotations

import os
from pathlib import Path

from ..palette import Palette
from . import Target, TargetResult, register, replace_block


def _config() -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(xdg) / "starship.toml"


class Starship(Target):
    name = "starship"
    description = "Inject an [palettes.etherial] block in starship.toml and select it."

    def apply(self, palette: Palette) -> TargetResult:
        path = _config()
        a = palette.accents
        block = f"""palette = "etherial"

[palettes.etherial]
background = "{palette.background.hex}"
foreground = "{palette.foreground.hex}"
black   = "{a[0].hex}"
red     = "{a[1].hex}"
green   = "{a[2].hex}"
yellow  = "{a[3].hex}"
blue    = "{a[4].hex}"
magenta = "{a[5].hex}"
cyan    = "{a[6].hex}"
white   = "{a[7].hex}"
bright_black   = "{a[8].hex}"
bright_red     = "{a[9].hex}"
bright_green   = "{a[10].hex}"
bright_yellow  = "{a[11].hex}"
bright_blue    = "{a[12].hex}"
bright_magenta = "{a[13].hex}"
bright_cyan    = "{a[14].hex}"
bright_white   = "{a[15].hex}"
"""
        replace_block(path, block, start_marker="# >>> etherial >>>", end_marker="# <<< etherial <<<")
        return TargetResult(self.name, True, str(path))


register(Starship())
