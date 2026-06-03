from __future__ import annotations

from pathlib import Path

from ..palette import Palette
from . import Target, TargetResult, register, replace_block


class Fzf(Target):
    name = "fzf"
    description = "Set FZF_DEFAULT_OPTS in ~/.fzf.colors.sh — source it from your shell rc."

    def apply(self, palette: Palette) -> TargetResult:
        a = palette.accents
        # fzf accepts hex with --color since fzf 0.34+. Use ANSI roles users will recognize.
        fzf_colors = ",".join([
            f"bg+:{a[8].hex}",
            f"bg:{palette.background.hex}",
            f"fg:{palette.foreground.hex}",
            f"fg+:{palette.foreground.hex}",
            f"hl:{a[1].hex}",
            f"hl+:{a[3].hex}",
            f"info:{a[4].hex}",
            f"marker:{a[2].hex}",
            f"pointer:{a[5].hex}",
            f"prompt:{a[6].hex}",
            f"spinner:{a[5].hex}",
            f"header:{a[4].hex}",
            f"border:{a[8].hex}",
        ])
        out = Path.home() / ".fzf.colors.sh"
        block = f"""export FZF_DEFAULT_OPTS="$FZF_DEFAULT_OPTS --color={fzf_colors}\""""
        replace_block(out, block, start_marker="# >>> etherial >>>", end_marker="# <<< etherial <<<")

        # Also try to add a source line to the user's interactive shell rc.
        for rc in [Path.home() / ".zshrc", Path.home() / ".bashrc"]:
            if rc.exists():
                replace_block(
                    rc,
                    f"[ -f {out} ] && source {out}",
                    start_marker="# >>> etherial-fzf >>>",
                    end_marker="# <<< etherial-fzf <<<",
                )
        return TargetResult(self.name, True, str(out))


register(Fzf())
