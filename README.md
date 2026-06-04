# Etherial

A macOS CLI that extracts a 16-color palette from an image and applies it to
your desktop background, system appearance, terminals, editors, and TUI tools.

Like Aether (Omarchy) for Linux, but built for macOS — where most apps are not
text-configurable, so we focus on the ones that *are* and apply best-effort
system tweaks where they are not.

## Install

```sh
pipx install .
# or:
python3 -m venv .venv && .venv/bin/pip install -e .
```

## Use

```sh
etherial apply ~/Pictures/wallpaper.jpg
etherial apply ~/Pictures/wallpaper.jpg --only iterm2,ghostty,neovim
etherial apply ~/Pictures/wallpaper.jpg --skip terminal_app,bat
etherial apply ~/Pictures/wallpaper.jpg --mode dark --dry-run

# Pick how the accents are generated with a colour harmony:
etherial apply ~/Pictures/wallpaper.jpg --palette monotone
etherial preview ~/Pictures/wallpaper.jpg --palette tricolor

etherial preview ~/Pictures/wallpaper.jpg   # show palette, change nothing
etherial show                               # currently applied palette
etherial list-targets                       # supported apps
etherial restore                            # roll back every change

etherial where                              # state/backup locations
```

## Palette types

By default (`--palette auto`) the six accent colours are pulled straight from
the image's most saturated colours. Pass `--palette <type>` to `apply` or
`preview` to instead generate the accents from a classic colour-wheel harmony
around a base hue found in the image:

| Type | Aliases | What you get |
| --- | --- | --- |
| `auto` | | Accents taken directly from the image (default) |
| `monochromatic` | `monotone`, `mono` | One hue across all accents, varied in lightness |
| `analogous` | | Neighbouring hues either side of the base |
| `complementary` | `comp` | The base hue and its opposite |
| `split-complementary` | `split` | The base hue plus the two hues beside its opposite |
| `triadic` | `tricolor` | Three hues evenly spaced (120° apart) |
| `tetradic` | `square` | Four hues evenly spaced (90° apart) |

## Targets

| Target | What it does |
| --- | --- |
| `wallpaper` | Sets the image as desktop background on all spaces / displays |
| `appearance` | Dark/light mode + nearest macOS accent + highlight color |
| `iterm2` | Writes a dynamic profile named `Etherial` |
| `terminal_app` | Adds an `Etherial` profile and makes it the default |
| `ghostty` | Managed color block in `~/.config/ghostty/config` |
| `alacritty` | Theme file + `import` line in `alacritty.toml` |
| `kitty` | Theme file + `include` line; reloads running kitty if available |
| `wezterm` | Color scheme under `~/.config/wezterm/colors/` |
| `neovim` | Colorscheme at `~/.config/nvim/colors/etherial.lua` |
| `lazyvim` | Plugin spec at `~/.config/nvim/lua/plugins/etherial.lua` that selects the `etherial` colorscheme (only when LazyVim is detected) |
| `vscode` | `workbench.colorCustomizations` in VSCode / Cursor / Windsurf / VSCodium |
| `zed` | Theme JSON + `theme: Etherial` in settings |
| `helix` | Theme TOML + `theme = "etherial"` in config |
| `starship` | `[palettes.etherial]` block + `palette = "etherial"` |
| `tmux` | Theme conf + `source-file` line; live-reloads if tmux is running |
| `btop` | Theme at `~/.config/btop/themes/etherial.theme` |
| `bat` | Sublime `.tmTheme` and `bat cache --build` |
| `lazygit` | `gui.theme` block in config.yml |
| `fzf` | `FZF_DEFAULT_OPTS --color=` block sourced from your shell rc |
| `k9s` | Skin under `~/.config/k9s/skins/etherial.yaml` |

For each editable target, etherial writes a managed `# >>> etherial >>>` /
`# <<< etherial <<<` block so you can keep your own config around it. Existing
files are backed up under `~/.config/etherial/backups/` the first time they are
touched, so `etherial restore` can roll everything back.

## Notes & limits

- **macOS accent** is constrained to the eight Apple options; we pick the
  nearest match. Highlight color is set to the palette's accent color exactly.
- **Some targets do not change immediately.** Reload the terminal/editor.
  `kitty` and `tmux` are reloaded automatically if they're running.
- **Wezterm / Helix / Zed** require selecting the theme — we set it in
  settings where possible.
- **Spicetify, BetterDiscord, browser themes**: not in v1. They need
  per-app injection and live outside text config files.

## Architecture

```
src/etherial/
  cli.py        # click entry point: apply / preview / show / restore
  palette.py    # Pillow median-cut → 16-color ANSI palette (+ colour harmonies)
  colors.py     # Color dataclass: hex/rgb/hsl/luminance, mix/lighten/darken
  state.py     # backup + restore + current palette persistence
  targets/      # one module per app; each `register(...)`s a Target
```

Add a target by dropping a new module under `targets/` that exposes a class
inheriting `Target`, then calling `register(YourTarget())`. Add it to the
import block in `targets/__init__.py:all_targets`.
