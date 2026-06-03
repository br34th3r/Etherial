from __future__ import annotations

from pathlib import Path

from ..palette import Palette
from ..state import backup_file
from . import Target, TargetResult, register, replace_block


def _config() -> Path:
    return Path.home() / "Library" / "Application Support" / "lazygit" / "config.yml"


class Lazygit(Target):
    name = "lazygit"
    description = "Inject a gui.theme block in lazygit's config.yml."

    def apply(self, palette: Palette) -> TargetResult:
        a = palette.accents
        block = f"""gui:
  theme:
    activeBorderColor:
      - "{a[4].hex}"
      - bold
    inactiveBorderColor:
      - "{a[8].hex}"
    optionsTextColor:
      - "{a[4].hex}"
    selectedLineBgColor:
      - "{a[8].hex}"
    selectedRangeBgColor:
      - "{a[8].hex}"
    cherryPickedCommitBgColor:
      - "{a[5].hex}"
    cherryPickedCommitFgColor:
      - "{palette.background.hex}"
    unstagedChangesColor:
      - "{a[1].hex}"
"""
        replace_block(_config(), block, start_marker="# >>> etherial >>>", end_marker="# <<< etherial <<<")
        return TargetResult(self.name, True, str(_config()))


register(Lazygit())
