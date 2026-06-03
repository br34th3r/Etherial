from __future__ import annotations

import subprocess
from pathlib import Path

from ..palette import Palette
from . import Target, TargetResult, register


class Wallpaper(Target):
    name = "wallpaper"
    description = "Set the macOS desktop background to the source image (all spaces, all displays)."

    def apply(self, palette: Palette) -> TargetResult:
        img = Path(palette.source_image)
        if not img.exists():
            return TargetResult(self.name, False, f"source image missing: {img}")
        # Use AppleScript so it applies to every desktop on every display.
        script = (
            'tell application "System Events" to '
            f'set picture of every desktop to "{img}"'
        )
        try:
            subprocess.run(
                ["osascript", "-e", script],
                check=True,
                capture_output=True,
                text=True,
            )
        except subprocess.CalledProcessError as e:
            return TargetResult(self.name, False, e.stderr.strip() or str(e))
        return TargetResult(self.name, True, str(img))


register(Wallpaper())
