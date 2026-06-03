from __future__ import annotations

import subprocess

from ..palette import MACOS_ACCENTS, Palette
from . import Target, TargetResult, register


class Appearance(Target):
    name = "appearance"
    description = "Set system dark/light mode and the nearest macOS accent color."

    def apply(self, palette: Palette) -> TargetResult:
        msgs: list[str] = []

        # Dark / light mode
        if palette.mode == "dark":
            self._osa_set_dark(True)
            msgs.append("mode=dark")
        else:
            self._osa_set_dark(False)
            msgs.append("mode=light")

        # Accent color
        name = palette.nearest_macos_accent
        value, _ = MACOS_ACCENTS[name]
        # AppleAccentColor is an integer 0..6; graphite is special (-1) and also wants
        # AppleAquaColorVariant = 6. Multicolor would be -1 but we don't pick it here.
        subprocess.run(
            ["defaults", "write", "-g", "AppleAccentColor", "-int", str(value)],
            check=False,
        )
        if value == -1:  # graphite
            subprocess.run(
                ["defaults", "write", "-g", "AppleAquaColorVariant", "-int", "6"],
                check=False,
            )
        else:
            subprocess.run(["defaults", "delete", "-g", "AppleAquaColorVariant"], check=False, capture_output=True)
        msgs.append(f"accent={name}")

        # Highlight color matches accent loosely; we set it from the cursor hex.
        c = palette.cursor.rgb_float
        hl = f"{c[0]:.6f} {c[1]:.6f} {c[2]:.6f} Etherial"
        subprocess.run(["defaults", "write", "-g", "AppleHighlightColor", "-string", hl], check=False)

        return TargetResult(self.name, True, ", ".join(msgs))

    def _osa_set_dark(self, dark: bool) -> None:
        val = "true" if dark else "false"
        script = (
            f'tell application "System Events" to tell appearance preferences '
            f"to set dark mode to {val}"
        )
        subprocess.run(["osascript", "-e", script], check=False, capture_output=True)


register(Appearance())
