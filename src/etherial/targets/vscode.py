from __future__ import annotations

import json
import re
from pathlib import Path

from ..palette import Palette
from ..state import backup_file
from . import Target, TargetResult, register


# (label, settings.json path)
CANDIDATES: list[tuple[str, Path]] = [
    ("VSCode",     Path.home() / "Library" / "Application Support" / "Code" / "User" / "settings.json"),
    ("VSCode-Ins", Path.home() / "Library" / "Application Support" / "Code - Insiders" / "User" / "settings.json"),
    ("Cursor",     Path.home() / "Library" / "Application Support" / "Cursor" / "User" / "settings.json"),
    ("Windsurf",   Path.home() / "Library" / "Application Support" / "Windsurf" / "User" / "settings.json"),
    ("VSCodium",   Path.home() / "Library" / "Application Support" / "VSCodium" / "User" / "settings.json"),
]


def _strip_jsonc(text: str) -> str:
    # Remove // line comments and /* block comments — VSCode settings are JSONC.
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    text = re.sub(r"^\s*//.*?$", "", text, flags=re.MULTILINE)
    text = re.sub(r",(\s*[}\]])", r"\1", text)  # trailing commas
    return text


class VSCode(Target):
    name = "vscode"
    description = "Update workbench.colorCustomizations in any installed VSCode/Cursor/Windsurf user settings."

    def apply(self, palette: Palette) -> TargetResult:
        a = palette.accents
        customizations = {
            "editor.background": palette.background.hex,
            "editor.foreground": palette.foreground.hex,
            "editorCursor.foreground": palette.cursor.hex,
            "editor.selectionBackground": a[8].hex,
            "terminal.background": palette.background.hex,
            "terminal.foreground": palette.foreground.hex,
            "activityBar.background": palette.background.hex,
            "sideBar.background": palette.background.hex,
            "statusBar.background": a[8].hex,
            "statusBar.foreground": palette.foreground.hex,
            "titleBar.activeBackground": palette.background.hex,
            "titleBar.activeForeground": palette.foreground.hex,
            "tab.activeBackground": palette.background.hex,
            "tab.inactiveBackground": a[8].hex,
            "focusBorder": a[4].hex,
        }
        for i in range(16):
            customizations[f"terminal.ansi{['Black','Red','Green','Yellow','Blue','Magenta','Cyan','White','BrightBlack','BrightRed','BrightGreen','BrightYellow','BrightBlue','BrightMagenta','BrightCyan','BrightWhite'][i]}"] = a[i].hex

        updated: list[str] = []
        for label, path in CANDIDATES:
            if not path.parent.exists():
                continue
            backup_file(path)
            if path.exists() and path.read_text().strip():
                try:
                    settings = json.loads(_strip_jsonc(path.read_text()))
                except json.JSONDecodeError:
                    settings = {}
            else:
                settings = {}
            settings["workbench.colorCustomizations"] = customizations
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(settings, indent=2))
            updated.append(label)

        if not updated:
            return TargetResult(self.name, False, "no VSCode-family editor found")
        return TargetResult(self.name, True, ", ".join(updated))


register(VSCode())
