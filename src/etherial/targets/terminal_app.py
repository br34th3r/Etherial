from __future__ import annotations

import plistlib
import subprocess
from pathlib import Path

from ..palette import Palette
from . import Target, TargetResult, register


def _ns_color_archive(c) -> bytes:
    """Build the NSKeyedArchiver payload Terminal.app expects for a color.

    Terminal.app stores colors as keyed-archived NSColor objects. The minimal
    archive below produces a calibrated-RGB NSColor that Terminal accepts.
    """
    components = f"{c.r/255:.6f} {c.g/255:.6f} {c.b/255:.6f} 1.000000"
    # Build a minimal NSKeyedArchiver plist for an NSColor in NSCalibratedRGBColorSpace.
    archive = {
        "$archiver": "NSKeyedArchiver",
        "$version": 100000,
        "$top": {"root": plistlib.UID(1)},
        "$objects": [
            "$null",
            {
                "$class": plistlib.UID(2),
                "NSColorSpace": 1,  # NSCalibratedRGBColorSpace
                "NSRGB": components.encode(),
            },
            {
                "$classname": "NSColor",
                "$classes": ["NSColor", "NSObject"],
            },
        ],
    }
    return plistlib.dumps(archive, fmt=plistlib.FMT_BINARY)


class TerminalApp(Target):
    name = "terminal_app"
    description = "Add/update an 'Etherial' profile in Terminal.app and make it default."

    def apply(self, palette: Palette) -> TargetResult:
        # Write a profile dict via `defaults`. We construct it in Python, then `defaults import`.
        profile = {
            "name": "Etherial",
            "type": "Window Settings",
            "BackgroundColor": _ns_color_archive(palette.background),
            "TextColor": _ns_color_archive(palette.foreground),
            "TextBoldColor": _ns_color_archive(palette.foreground),
            "CursorColor": _ns_color_archive(palette.cursor),
            "SelectionColor": _ns_color_archive(palette.accents[8]),
        }
        ansi_keys = [
            "ANSIBlackColor", "ANSIRedColor", "ANSIGreenColor", "ANSIYellowColor",
            "ANSIBlueColor", "ANSIMagentaColor", "ANSICyanColor", "ANSIWhiteColor",
            "ANSIBrightBlackColor", "ANSIBrightRedColor", "ANSIBrightGreenColor",
            "ANSIBrightYellowColor", "ANSIBrightBlueColor", "ANSIBrightMagentaColor",
            "ANSIBrightCyanColor", "ANSIBrightWhiteColor",
        ]
        for k, c in zip(ansi_keys, palette.accents):
            profile[k] = _ns_color_archive(c)

        # Read existing Window Settings dict, splice in our profile, write back.
        try:
            existing_raw = subprocess.run(
                ["defaults", "export", "com.apple.Terminal", "-"],
                check=True, capture_output=True,
            ).stdout
            existing = plistlib.loads(existing_raw)
        except subprocess.CalledProcessError:
            existing = {}

        windows = existing.get("Window Settings", {})
        windows["Etherial"] = profile
        existing["Window Settings"] = windows
        existing["Default Window Settings"] = "Etherial"
        existing["Startup Window Settings"] = "Etherial"

        # `defaults import` reads a plist file.
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".plist", delete=False) as tmp:
            tmp.write(plistlib.dumps(existing, fmt=plistlib.FMT_BINARY))
            tmp_path = tmp.name
        try:
            subprocess.run(
                ["defaults", "import", "com.apple.Terminal", tmp_path],
                check=True, capture_output=True,
            )
        except subprocess.CalledProcessError as e:
            return TargetResult(self.name, False, e.stderr.decode().strip() or str(e))
        return TargetResult(self.name, True, "profile 'Etherial' set as default")


register(TerminalApp())
