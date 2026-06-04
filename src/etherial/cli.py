from __future__ import annotations

import sys
from pathlib import Path

import click

from .palette import extract_palette, normalize_palette_type, Palette, PALETTE_TYPES
from .state import load_current, palette_path, restore_all, save_current, state_dir
from .targets import all_targets, get_targets


def _split(s: str | None) -> list[str]:
    return [x.strip() for x in s.split(",") if x.strip()] if s else []


def _palette_cb(ctx, param, value):  # noqa: ANN001
    """Validate/normalize --palette, accepting friendly aliases."""
    try:
        return normalize_palette_type(value)
    except ValueError as e:
        raise click.BadParameter(str(e)) from e


_PALETTE_HELP = (
    "Colour harmony for the accents: " + ", ".join(PALETTE_TYPES) + ". "
    "Aliases like 'monotone' and 'tricolor' are accepted. Default: auto."
)


def _render_swatch(palette: Palette) -> str:
    # ANSI true-color blocks for a quick visual preview.
    lines = ["", click.style("  Etherial palette", bold=True), ""]
    for label, c in [("bg", palette.background), ("fg", palette.foreground), ("cursor", palette.cursor)]:
        block = f"\x1b[48;2;{c.r};{c.g};{c.b}m       \x1b[0m"
        lines.append(f"  {label:8s} {c.hex}  {block}")
    lines.append("")
    for row, group in (("normal", palette.accents[:8]), ("bright", palette.accents[8:])):
        blocks = "".join(f"\x1b[48;2;{c.r};{c.g};{c.b}m   \x1b[0m" for c in group)
        lines.append(f"  {row:8s}{blocks}")
    lines.append("")
    lines.append(
        f"  mode={palette.mode}  type={palette.palette_type}  "
        f"accent={palette.nearest_macos_accent}"
    )
    lines.append("")
    return "\n".join(lines)


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(package_name="etherial")
def cli() -> None:
    """Generate a color palette from an image and apply it across macOS apps."""


@cli.command()
@click.argument("image", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option("--only", help="Comma-separated targets to apply (e.g. --only iterm2,ghostty).")
@click.option("--skip", help="Comma-separated targets to skip.")
@click.option("--mode", type=click.Choice(["dark", "light"]), help="Force a specific theme mode.")
@click.option("--palette", "palette_type", default="auto", callback=_palette_cb, help=_PALETTE_HELP)
@click.option("--dry-run", is_flag=True, help="Compute the palette and print what would change, but make no changes.")
def apply(image: Path, only: str | None, skip: str | None, mode: str | None, palette_type: str, dry_run: bool) -> None:
    """Generate a palette from IMAGE and apply it to all configured targets."""
    palette = extract_palette(image, force_mode=mode, palette_type=palette_type)
    click.echo(_render_swatch(palette))

    targets = get_targets(only=_split(only), skip=_split(skip))
    if dry_run:
        click.echo(click.style("dry run — no changes made:", fg="yellow"))
        for t in targets:
            avail = "available" if t.is_available() else "unavailable"
            click.echo(f"  {click.style(t.name, bold=True):24s} ({avail}) — {t.description}")
        return

    save_current(palette)
    failures = 0
    for t in targets:
        if not t.is_available():
            click.echo(f"  {click.style('skip', fg='yellow')} {t.name:14s} (unavailable)")
            continue
        try:
            r = t.apply(palette)
        except Exception as e:  # noqa: BLE001
            click.echo(f"  {click.style('fail', fg='red')} {t.name:14s} {e}")
            failures += 1
            continue
        if r.ok:
            click.echo(f"  {click.style('ok',   fg='green')} {t.name:14s} {r.detail}")
        else:
            click.echo(f"  {click.style('fail', fg='red')}   {t.name:14s} {r.detail}")
            failures += 1

    if failures:
        click.echo(click.style(f"\n{failures} target(s) failed.", fg="red"))
        sys.exit(1)
    click.echo(click.style("\nDone. Reload your terminal/editor to see changes.", fg="green"))


@cli.command("list-targets")
def list_targets() -> None:
    """List supported targets."""
    for t in all_targets():
        avail = click.style("avail", fg="green") if t.is_available() else click.style("none ", fg="yellow")
        click.echo(f"  [{avail}] {click.style(t.name, bold=True):14s} {t.description}")


@cli.command()
def show() -> None:
    """Show the currently applied palette."""
    p = load_current()
    if not p:
        click.echo("no current palette — run `etherial apply <image>` first.")
        sys.exit(1)
    click.echo(f"source: {p.source_image}")
    click.echo(_render_swatch(p))


@cli.command()
@click.argument("image", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option("--mode", type=click.Choice(["dark", "light"]), help="Force mode.")
@click.option("--palette", "palette_type", default="auto", callback=_palette_cb, help=_PALETTE_HELP)
def preview(image: Path, mode: str | None, palette_type: str) -> None:
    """Generate and print a palette for an image without applying it."""
    palette = extract_palette(image, force_mode=mode, palette_type=palette_type)
    click.echo(_render_swatch(palette))


@cli.command()
@click.confirmation_option(prompt="Restore all backed-up config files? This overwrites current files.")
def restore() -> None:
    """Restore every config file etherial has modified back to its pre-etherial state."""
    restored = restore_all()
    if not restored:
        click.echo("no backups found.")
        return
    for p in restored:
        click.echo(f"  restored {p}")
    click.echo(f"\n{len(restored)} file(s) restored.")


@cli.command()
def where() -> None:
    """Print where etherial stores state and backups."""
    click.echo(f"state:    {state_dir()}")
    click.echo(f"palette:  {palette_path()}")


def main() -> None:
    cli()


if __name__ == "__main__":
    main()
