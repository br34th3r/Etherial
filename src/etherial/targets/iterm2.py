from __future__ import annotations

import json
from pathlib import Path

from ..palette import Palette
from ..state import backup_file
from . import Target, TargetResult, register


def _comp(c) -> dict:
    return {
        "Color Space": "sRGB",
        "Red Component": c.r / 255,
        "Green Component": c.g / 255,
        "Blue Component": c.b / 255,
        "Alpha Component": 1,
    }


class ITerm2(Target):
    name = "iterm2"
    description = "Write an iTerm2 dynamic profile named 'Etherial'."

    def is_available(self) -> bool:
        # iTerm2 reads the directory whether or not the app is running; only check the parent app dir exists.
        return (Path.home() / "Library" / "Application Support").exists()

    def apply(self, palette: Palette) -> TargetResult:
        out_dir = Path.home() / "Library" / "Application Support" / "iTerm2" / "DynamicProfiles"
        out_dir.mkdir(parents=True, exist_ok=True)
        out = out_dir / "Etherial.json"
        backup_file(out)

        profile: dict = {
            "Name": "Etherial",
            "Guid": "etherial-dynamic-profile",
            "Dynamic Profile Parent Name": "Default",
            "Background Color": _comp(palette.background),
            "Foreground Color": _comp(palette.foreground),
            "Cursor Color": _comp(palette.cursor),
            "Cursor Text Color": _comp(palette.background),
            "Selection Color": _comp(palette.accents[8]),
            "Selected Text Color": _comp(palette.foreground),
            "Bold Color": _comp(palette.foreground),
            "Link Color": _comp(palette.accents[4]),
        }
        for i in range(16):
            profile[f"Ansi {i} Color"] = _comp(palette.accents[i])

        out.write_text(json.dumps({"Profiles": [profile]}, indent=2))
        return TargetResult(self.name, True, str(out))


register(ITerm2())
