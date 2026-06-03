from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path

from PIL import Image

from .colors import Color


# --- Readability tuning ---------------------------------------------------
# WCAG contrast floors enforced between colours and the background. Raising
# these makes text more readable but flattens colours toward white/black;
# lowering them keeps colours closer to the image at the cost of legibility.
MIN_FG_CONTRAST = 7.0      # primary foreground vs background (AAA)
MIN_DIM_CONTRAST = 4.5     # dim foreground (color7) vs background (AA)
MIN_ACCENT_CONTRAST = 4.5  # each accent vs background (AA)

# Target lightness/saturation when shaping the background and foreground.
BG_DARK_LIGHTNESS = 0.10        # dark-mode background HSL lightness
BG_LIGHT_LIGHTNESS = 0.95       # light-mode background HSL lightness
BG_MAX_SATURATION = 0.22        # tint allowed in a dark background
BG_MAX_SATURATION_LIGHT = 0.12  # tint allowed in a light background
FG_DARK_LIGHTNESS = 0.85        # floor for dark-mode foreground lightness
FG_LIGHT_LIGHTNESS = 0.20       # ceiling for light-mode foreground lightness


@dataclass(frozen=True)
class Palette:
    """16-color ANSI-style palette plus background/foreground.

    color0  = background
    color7  = foreground
    color8  = bright background (selection / dim bg)
    color15 = bright foreground
    color1..6 / color9..14 = accents (normal + bright)
    """

    source_image: str
    mode: str  # "dark" or "light"
    background: Color
    foreground: Color
    cursor: Color
    accents: tuple[Color, ...]  # length 16
    nearest_macos_accent: str  # one of macOS' fixed accent names

    def to_dict(self) -> dict:
        return {
            "source_image": self.source_image,
            "mode": self.mode,
            "background": self.background.hex,
            "foreground": self.foreground.hex,
            "cursor": self.cursor.hex,
            "accents": [c.hex for c in self.accents],
            "nearest_macos_accent": self.nearest_macos_accent,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Palette":
        return cls(
            source_image=d["source_image"],
            mode=d["mode"],
            background=Color.from_hex(d["background"]),
            foreground=Color.from_hex(d["foreground"]),
            cursor=Color.from_hex(d["cursor"]),
            accents=tuple(Color.from_hex(c) for c in d["accents"]),
            nearest_macos_accent=d["nearest_macos_accent"],
        )

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2))

    @classmethod
    def load(cls, path: Path) -> "Palette":
        return cls.from_dict(json.loads(path.read_text()))

    @property
    def color(self) -> dict[str, str]:
        """Convenience dict color0..color15 → hex, used by templates."""
        d = {f"color{i}": self.accents[i].hex for i in range(16)}
        d["background"] = self.background.hex
        d["foreground"] = self.foreground.hex
        d["cursor"] = self.cursor.hex
        return d


# macOS system accent options (AppleAccentColor values). Multicolor = -1.
# These are the on-screen colors Apple uses; values picked from system swatches.
MACOS_ACCENTS: dict[str, tuple[int, Color]] = {
    "graphite": (-1, Color.from_hex("#8c8c8c")),
    "red":      (0,  Color.from_hex("#e0383e")),
    "orange":   (1,  Color.from_hex("#f2843a")),
    "yellow":   (2,  Color.from_hex("#f7c844")),
    "green":    (3,  Color.from_hex("#6ab04c")),
    "blue":     (4,  Color.from_hex("#0a7afd")),
    "purple":   (5,  Color.from_hex("#9854cb")),
    "pink":     (6,  Color.from_hex("#f74f9e")),
}


def _nearest_macos_accent(c: Color) -> str:
    return min(MACOS_ACCENTS, key=lambda name: c.distance(MACOS_ACCENTS[name][1]))


def extract_palette(image_path: Path, *, force_mode: str | None = None) -> Palette:
    """Build a 16-color palette from an image.

    Strategy:
    1. Downscale to keep extraction fast.
    2. Use Pillow median-cut to find dominant colors.
    3. Use mean image luminance to pick dark/light mode.
    4. Choose bg/fg from the darkest/lightest dominant colors (with adjustment for contrast).
    5. Use the most saturated remaining colors as the 6 accents, sorted by hue.
    6. Build bright variants by lightening.
    """
    img = Image.open(image_path).convert("RGB")
    img.thumbnail((400, 400))

    # Mean luminance to decide mode
    pixels = list(img.getdata())
    mean_lum = sum(Color.from_rgb(p).luminance for p in pixels) / len(pixels)
    if force_mode:
        mode = force_mode
    else:
        mode = "dark" if mean_lum < 0.5 else "light"

    # Median-cut quantize to a generous palette, then pull dominant colors by count
    quant = img.quantize(colors=24, method=Image.Quantize.MEDIANCUT)
    pal = quant.getpalette()[: 24 * 3]
    counts = sorted(quant.getcolors(), key=lambda x: -x[0])  # [(count, idx)]
    dominants: list[Color] = []
    for _, idx in counts:
        r, g, b = pal[idx * 3 : idx * 3 + 3]
        dominants.append(Color(r, g, b))

    sorted_by_lum = sorted(dominants, key=lambda c: c.luminance)
    darkest = sorted_by_lum[0]
    lightest = sorted_by_lum[-1]
    most_common = dominants[0]  # dominants is ordered by pixel count

    # Background carries the image's *dominant* hue (what the eye reads as the
    # wallpaper background) rather than the darkest shadow, but is lightly
    # desaturated and pushed to a comfortable terminal lightness. Foreground is
    # the high-luminance counterpart, then forced to readable contrast below.
    if mode == "dark":
        background = most_common.with_saturation(
            min(most_common.saturation, BG_MAX_SATURATION)
        ).with_lightness(BG_DARK_LIGHTNESS)
        foreground = lightest.with_lightness(max(lightest.hsl[2], FG_DARK_LIGHTNESS))
    else:
        background = most_common.with_saturation(
            min(most_common.saturation, BG_MAX_SATURATION_LIGHT)
        ).with_lightness(BG_LIGHT_LIGHTNESS)
        foreground = darkest.with_lightness(min(darkest.hsl[2], FG_LIGHT_LIGHTNESS))

    # Guarantee primary text is comfortably readable (AAA).
    foreground = foreground.ensure_contrast(background, MIN_FG_CONTRAST)

    # Accent candidates: most saturated colors that aren't bg/fg
    saturated = sorted(
        (c for c in dominants if c.saturation > 0.18),
        key=lambda c: -c.saturation,
    )
    # Deduplicate by perceptual distance and drop anything too close to the
    # background (those would render as near-invisible accents).
    accents_seed: list[Color] = []
    for c in saturated:
        if c.distance(background) <= 25:
            continue
        if all(c.distance(s) > 35 for s in accents_seed):
            accents_seed.append(c)
        if len(accents_seed) >= 6:
            break
    # Fallback if image has too few saturated colors: derive from hues of dominants
    while len(accents_seed) < 6:
        # generate from hue rotation of foreground
        h, s, l = foreground.hsl
        import colorsys
        new_h = (h + 0.16 * len(accents_seed)) % 1.0
        r, g, b = colorsys.hls_to_rgb(new_h, 0.5, 0.55)
        accents_seed.append(Color(round(r * 255), round(g * 255), round(b * 255)))

    # Sort accents by hue so the ANSI order is roughly red→yellow→green→cyan→blue→magenta
    accents_seed.sort(key=lambda c: c.hsl[0])
    # Try to align so accent[0] (red slot) is closest to red
    red_target = Color.from_hex("#e06c75")
    best_rot = min(
        range(6),
        key=lambda r: accents_seed[r].distance(red_target),
    )
    accents_seed = accents_seed[best_rot:] + accents_seed[:best_rot]

    # Every accent must stay readable against the background while keeping its
    # hue — only lightness is adjusted, so the colour still matches the image.
    accents_seed = [
        c.ensure_contrast(background, MIN_ACCENT_CONTRAST) for c in accents_seed[:6]
    ]

    # Build the 16 ANSI colors
    accents16: list[Color] = []
    # 0: background-ish dark
    accents16.append(background if mode == "dark" else background.darken(0.05))
    # 1..6: the six accents
    accents16.extend(accents_seed)
    # 7: foreground-ish dim — still readable as body text (AA)
    dim_fg = foreground.darken(0.10) if mode == "dark" else foreground.lighten(0.10)
    accents16.append(dim_fg.ensure_contrast(background, MIN_DIM_CONTRAST))
    # 8: bright background (selection / dim bg) — intentionally low-contrast
    accents16.append(background.lighten(0.10) if mode == "dark" else background.darken(0.05))
    # 9..14: bright variants of accents, kept readable
    for c in accents_seed:
        accents16.append(
            c.lighten(0.10).saturate(0.05).ensure_contrast(background, MIN_ACCENT_CONTRAST)
        )
    # 15: bright foreground
    accents16.append(foreground)

    cursor = accents_seed[0]

    return Palette(
        source_image=str(image_path.resolve()),
        mode=mode,
        background=background,
        foreground=foreground,
        cursor=cursor,
        accents=tuple(accents16),
        nearest_macos_accent=_nearest_macos_accent(cursor),
    )
