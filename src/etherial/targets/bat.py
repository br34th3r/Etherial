from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from ..palette import Palette
from ..state import backup_file
from . import Target, TargetResult, register


class Bat(Target):
    """bat themes are Sublime .tmTheme files. Generating a complete one is heavy,
    but bat ALSO honors --theme= against any installed tmTheme and runs `bat cache --build`
    to register new ones. We write a minimal tmTheme that maps editor + syntax basics."""

    name = "bat"
    description = "Generate a Sublime .tmTheme for bat and rebuild bat's cache."

    def is_available(self) -> bool:
        return shutil.which("bat") is not None

    def apply(self, palette: Palette) -> TargetResult:
        # Find bat's theme dir
        try:
            theme_dir = Path(subprocess.run(
                ["bat", "--config-dir"], check=True, capture_output=True, text=True
            ).stdout.strip()) / "themes"
        except subprocess.CalledProcessError as e:
            return TargetResult(self.name, False, e.stderr.strip() or str(e))
        theme_dir.mkdir(parents=True, exist_ok=True)
        out = theme_dir / "Etherial.tmTheme"

        a = palette.accents
        cmt = palette.foreground.mix(palette.background, 0.55).hex

        def entry(name: str, scope: str, fg: str | None = None, font_style: str = "") -> str:
            settings = ""
            if fg:
                settings += f"<key>foreground</key><string>{fg}</string>"
            if font_style:
                settings += f"<key>fontStyle</key><string>{font_style}</string>"
            return f"""    <dict>
        <key>name</key><string>{name}</string>
        <key>scope</key><string>{scope}</string>
        <key>settings</key><dict>{settings}</dict>
    </dict>"""

        body = "\n".join([
            entry("Comment", "comment", cmt, "italic"),
            entry("String", "string", a[2].hex),
            entry("Number", "constant.numeric", a[1].hex),
            entry("Constant", "constant", a[1].hex),
            entry("Keyword", "keyword", a[5].hex),
            entry("Storage", "storage", a[5].hex),
            entry("Function", "entity.name.function, support.function", a[4].hex),
            entry("Type", "entity.name.type, support.type, support.class", a[3].hex),
            entry("Variable", "variable", palette.foreground.hex),
            entry("Operator", "keyword.operator", a[6].hex),
            entry("Tag", "entity.name.tag", a[1].hex),
            entry("Attribute", "entity.other.attribute-name", a[3].hex),
            entry("Invalid", "invalid", a[1].hex, "bold"),
        ])

        plist = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
<key>name</key><string>Etherial</string>
<key>uuid</key><string>etherial-bat-theme</string>
<key>settings</key>
<array>
    <dict>
        <key>settings</key><dict>
            <key>background</key><string>{palette.background.hex}</string>
            <key>foreground</key><string>{palette.foreground.hex}</string>
            <key>caret</key><string>{palette.cursor.hex}</string>
            <key>selection</key><string>{a[8].hex}</string>
            <key>lineHighlight</key><string>{a[8].hex}</string>
        </dict>
    </dict>
{body}
</array>
</dict>
</plist>
"""
        backup_file(out)
        out.write_text(plist)
        try:
            subprocess.run(["bat", "cache", "--build"], check=False, capture_output=True, timeout=30)
        except FileNotFoundError:
            pass
        return TargetResult(self.name, True, f"{out} (use `bat --theme=Etherial`)")


register(Bat())
