"""Carregamento de fontes tipográficas da HUD (Pillow ImageFont).

Causa histórica no Windows: `_FONT_PATHS` só tinha caminhos Linux → fallback
para `ImageFont.load_default()` SEM `size` → glifos fixos (~10px) enquanto
`layout_scale`/`ui()` ainda engordava painéis. Acessibilidade "Grande" parecia
aumentar só o container.

Solução: TTF embutida em `assets/fonts/` + candidatos do SO + `load_default(size=)`.
"""

from __future__ import annotations

import os
from pathlib import Path

from PIL import ImageFont

_REPO_ROOT = Path(__file__).resolve().parents[1]
_BUNDLED_FONT_DIR = _REPO_ROOT / "assets" / "fonts"
_RESOLVED_FONT_PATH: Path | None = None

# Tamanhos-base (px) em escala Normal; Grande multiplica por font_scale.
# "button" é propositalmente maior que "title" para labels de menu/CTA.
FONT_BASE = {
    "hero": 26,
    "h1": 20,
    "title": 15,
    "button": 18,
    "score": 19,
    "body": 13,
    "small": 11,
    "popup": 13,
    "tut_hero": 40,
    "tut_sub": 20,
    "tut_label": 22,
    "tut_body": 18,
    "tut_hint": 15,
}


def candidate_font_paths() -> list[Path]:
    """TTF embutida primeiro; depois fontes do SO (Linux/Windows/macOS)."""
    windir = Path(os.environ.get("WINDIR", r"C:\Windows"))
    win_fonts = windir / "Fonts"
    return [
        _BUNDLED_FONT_DIR / "DejaVuSans-Bold.ttf",
        _BUNDLED_FONT_DIR / "DejaVuSans.ttf",
        # Linux
        Path("/usr/share/fonts/Adwaita/AdwaitaMono-Bold.ttf"),
        Path("/usr/share/fonts/Adwaita/AdwaitaSans-Regular.ttf"),
        Path("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/TTF/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/liberation/LiberationSans-Bold.ttf"),
        Path("/usr/share/fonts/noto/NotoSans-Bold.ttf"),
        # Windows
        win_fonts / "arialbd.ttf",
        win_fonts / "arial.ttf",
        win_fonts / "segoeuib.ttf",
        win_fonts / "segoeui.ttf",
        win_fonts / "tahomabd.ttf",
        win_fonts / "tahoma.ttf",
        win_fonts / "consolab.ttf",
        win_fonts / "consola.ttf",
        # macOS
        Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
        Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
        Path("/Library/Fonts/Arial Bold.ttf"),
        Path("/Library/Fonts/Arial.ttf"),
    ]


def resolved_font_path() -> Path | None:
    """Caminho TTF efetivamente usado (diagnóstico)."""
    return _RESOLVED_FONT_PATH


def reset_resolved_font_path() -> None:
    """Limpa cache do TTF resolvido (testes)."""
    global _RESOLVED_FONT_PATH
    _RESOLVED_FONT_PATH = None


def load_ui_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Carrega TTF escalável. Nunca use load_default() sem size no fallback."""
    global _RESOLVED_FONT_PATH
    px = max(8, int(size))

    candidates: list[Path] = []
    if _RESOLVED_FONT_PATH is not None:
        candidates.append(_RESOLVED_FONT_PATH)
    candidates.extend(candidate_font_paths())

    seen: set[str] = set()
    for path in candidates:
        key = str(path)
        if key in seen:
            continue
        seen.add(key)
        if not path.is_file():
            continue
        try:
            font = ImageFont.truetype(str(path), px)
            _RESOLVED_FONT_PATH = path
            return font
        except OSError:
            continue

    try:
        return ImageFont.load_default(size=px)
    except TypeError:
        return ImageFont.load_default()


def font_pixel_size(font: ImageFont.ImageFont | ImageFont.FreeTypeFont, fallback: int) -> int:
    """Tamanho em px da fonte FreeType; fallback se for bitmap/default antigo."""
    raw = getattr(font, "size", None)
    try:
        val = int(raw) if raw is not None else int(fallback)
    except (TypeError, ValueError):
        val = int(fallback)
    return max(8, val)
