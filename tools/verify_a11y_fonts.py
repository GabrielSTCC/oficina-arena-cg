#!/usr/bin/env python3
"""Verifica offline que Acessibilidade Grande redimensiona glifos de verdade.

Simula o bug do Windows (sem TTF de sistema) e confere que a fonte embutida
ainda escala. Também compara Normal vs Grande com o loader real.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.user_settings import FONT_GRANDE, FONT_NORMAL, font_scale_for  # noqa: E402
from gfx import ui_fonts  # noqa: E402


def _glyph_size(font: ImageFont.ImageFont, text: str = "FONTE: GRANDE") -> tuple[int, int]:
    img = Image.new("RGBA", (640, 120), (0, 0, 0, 255))
    draw = ImageDraw.Draw(img)
    bb = draw.textbbox((0, 0), text, font=font)
    return bb[2] - bb[0], bb[3] - bb[1]


def _assert_scales(label: str, small: ImageFont.ImageFont, big: ImageFont.ImageFont) -> None:
    sw, sh = _glyph_size(small)
    bw, bh = _glyph_size(big)
    ratio_w = bw / max(1, sw)
    ratio_h = bh / max(1, sh)
    print(f"[{label}] normal={sw}x{sh}px  grande={bw}x{bh}px  ratio≈{ratio_w:.2f}x/{ratio_h:.2f}x")
    if ratio_w < 1.35 or ratio_h < 1.25:
        raise SystemExit(
            f"FALHA [{label}]: Grande não aumentou a fonte o suficiente "
            f"(ratio_w={ratio_w:.3f}, ratio_h={ratio_h:.3f})."
        )


def main() -> None:
    bundled = ROOT / "assets" / "fonts" / "DejaVuSans-Bold.ttf"
    if not bundled.is_file():
        raise SystemExit(f"FALHA: fonte embutida ausente: {bundled}")

    # 1) Loader real (usa bundled + sistema).
    ui_fonts.reset_resolved_font_path()
    n = ui_fonts.load_ui_font(int(round(18 * font_scale_for(FONT_NORMAL))))
    g = ui_fonts.load_ui_font(int(round(18 * font_scale_for(FONT_GRANDE))))
    print(f"TTF resolvida: {ui_fonts.resolved_font_path()}")
    _assert_scales("loader-real", n, g)

    # 2) Simula Windows sem fontes de sistema: só bundled no path.
    ui_fonts.reset_resolved_font_path()
    only_bundled = [bundled]
    orig = ui_fonts.candidate_font_paths
    ui_fonts.candidate_font_paths = lambda: only_bundled  # type: ignore[assignment]
    try:
        n2 = ui_fonts.load_ui_font(18)
        g2 = ui_fonts.load_ui_font(29)
        print(f"TTF (só bundled): {ui_fonts.resolved_font_path()}")
        _assert_scales("windows-sim", n2, g2)
    finally:
        ui_fonts.candidate_font_paths = orig  # type: ignore[assignment]

    # 3) Regressão: load_default() SEM size NÃO escala (documenta o bug antigo).
    broken_n = ImageFont.load_default()
    broken_g = ImageFont.load_default()
    bw0, bh0 = _glyph_size(broken_n)
    bw1, bh1 = _glyph_size(broken_g)
    print(f"[bug-antigo load_default()] {bw0}x{bh0} vs {bw1}x{bh1} (iguais = bug Windows)")
    if (bw0, bh0) != (bw1, bh1):
        raise SystemExit("Inesperado: load_default() sem size mudou de tamanho.")

    # 4) Fallback size-aware do Pillow ainda escala se TTF sumir.
    try:
        fb_n = ImageFont.load_default(size=18)
        fb_g = ImageFont.load_default(size=29)
        _assert_scales("pillow-default-size", fb_n, fb_g)
    except TypeError:
        print("[pillow-default-size] Pillow antigo sem size= — bundled cobre o caso.")

    print("OK: Acessibilidade Grande redimensiona a fonte real.")


if __name__ == "__main__":
    main()
