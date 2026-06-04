from __future__ import annotations

import colorsys
from dataclasses import dataclass


@dataclass(frozen=True)
class Color:
    r: int
    g: int
    b: int

    @classmethod
    def from_hex(cls, value: str) -> "Color":
        v = value.lstrip("#")
        if len(v) == 3:
            v = "".join(c * 2 for c in v)
        return cls(int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16))

    @classmethod
    def from_rgb(cls, rgb: tuple[int, int, int]) -> "Color":
        return cls(int(rgb[0]), int(rgb[1]), int(rgb[2]))

    @classmethod
    def from_hsl(cls, h: float, s: float, l: float) -> "Color":
        """Build a color from HSL components (each in 0..1)."""
        r, g, b = colorsys.hls_to_rgb(h % 1.0, max(0.0, min(1.0, l)), max(0.0, min(1.0, s)))
        return cls(round(r * 255), round(g * 255), round(b * 255))

    @property
    def hex(self) -> str:
        return f"#{self.r:02x}{self.g:02x}{self.b:02x}"

    @property
    def hex_no_hash(self) -> str:
        return f"{self.r:02x}{self.g:02x}{self.b:02x}"

    @property
    def rgb(self) -> tuple[int, int, int]:
        return (self.r, self.g, self.b)

    @property
    def rgb_float(self) -> tuple[float, float, float]:
        return (self.r / 255, self.g / 255, self.b / 255)

    @property
    def hsl(self) -> tuple[float, float, float]:
        h, l, s = colorsys.rgb_to_hls(*self.rgb_float)
        return (h, s, l)

    @property
    def luminance(self) -> float:
        """Relative luminance per WCAG."""
        def lin(c: float) -> float:
            return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        r, g, b = (lin(v) for v in self.rgb_float)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    @property
    def saturation(self) -> float:
        return self.hsl[1]

    def lighten(self, amount: float) -> "Color":
        h, s, l = self.hsl
        l = max(0.0, min(1.0, l + amount))
        r, g, b = colorsys.hls_to_rgb(h, l, s)
        return Color(round(r * 255), round(g * 255), round(b * 255))

    def darken(self, amount: float) -> "Color":
        return self.lighten(-amount)

    def saturate(self, amount: float) -> "Color":
        h, s, l = self.hsl
        s = max(0.0, min(1.0, s + amount))
        r, g, b = colorsys.hls_to_rgb(h, l, s)
        return Color(round(r * 255), round(g * 255), round(b * 255))

    def with_lightness(self, l: float) -> "Color":
        """Same hue and saturation, but a specific HSL lightness."""
        h, s, _ = self.hsl
        l = max(0.0, min(1.0, l))
        r, g, b = colorsys.hls_to_rgb(h, l, s)
        return Color(round(r * 255), round(g * 255), round(b * 255))

    def with_saturation(self, s: float) -> "Color":
        """Same hue and lightness, but a specific HSL saturation."""
        h, _, l = self.hsl
        s = max(0.0, min(1.0, s))
        r, g, b = colorsys.hls_to_rgb(h, l, s)
        return Color(round(r * 255), round(g * 255), round(b * 255))

    def ensure_contrast(
        self, bg: "Color", ratio: float, *, direction: str | None = None
    ) -> "Color":
        """Return a variant of this color whose WCAG contrast against ``bg`` is
        at least ``ratio``.

        Only lightness is moved (hue and saturation are preserved), so the
        colour keeps its identity and still "matches" the source image — it just
        becomes readable. Lightness is pushed away from the background; if one
        direction can't reach the target before the channel is exhausted, the
        other is tried, and the best-achieved variant is returned as a fallback.
        """
        if contrast(self, bg) >= ratio:
            return self
        if direction == "lighter":
            dirs = (1,)
        elif direction == "darker":
            dirs = (-1,)
        else:
            # Move away from the background's luminance first.
            dirs = (1, -1) if bg.luminance < 0.5 else (-1, 1)
        _, _, l0 = self.hsl
        best, best_c = self, contrast(self, bg)
        for step in dirs:
            l = l0
            for _ in range(50):
                l += step * 0.02
                if not 0.0 <= l <= 1.0:
                    break
                cand = self.with_lightness(l)
                c = contrast(cand, bg)
                if c > best_c:
                    best, best_c = cand, c
                if c >= ratio:
                    return cand
        return best

    def mix(self, other: "Color", t: float) -> "Color":
        return Color(
            round(self.r * (1 - t) + other.r * t),
            round(self.g * (1 - t) + other.g * t),
            round(self.b * (1 - t) + other.b * t),
        )

    def distance(self, other: "Color") -> float:
        return ((self.r - other.r) ** 2 + (self.g - other.g) ** 2 + (self.b - other.b) ** 2) ** 0.5


def contrast(a: Color, b: Color) -> float:
    la, lb = a.luminance, b.luminance
    lighter, darker = max(la, lb), min(la, lb)
    return (lighter + 0.05) / (darker + 0.05)
