"""Preferências de UI persistidas em disco (fonte / acessibilidade)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

FONT_NORMAL = "normal"
FONT_GRANDE = "grande"
VALID_FONT_SIZES = frozenset({FONT_NORMAL, FONT_GRANDE})

# Escala tipográfica (glyphs). Grande precisa ser nitidamente maior que o layout.
FONT_SCALE = {
    FONT_NORMAL: 1.0,
    FONT_GRANDE: 1.6,
}

# Escala de painéis/botões/espaçamento — cresce menos que a fonte para o texto
# "vencer" visualmente o painel (evita zoom proporcional que mascara a tipografia).
LAYOUT_SCALE = {
    FONT_NORMAL: 1.0,
    FONT_GRANDE: 1.2,
}


def settings_path() -> Path:
    """Arquivo de preferências (Windows: %APPDATA%; senão XDG ~/.config)."""
    if sys.platform.startswith("win"):
        appdata = os.environ.get("APPDATA")
        if appdata:
            return Path(appdata) / "oficina-arena" / "settings.json"
    return Path.home() / ".config" / "oficina-arena" / "settings.json"


def _legacy_settings_paths() -> list[Path]:
    """Caminhos antigos (ex.: ~/.config no Windows) para não perder a preferência."""
    legacy = Path.home() / ".config" / "oficina-arena" / "settings.json"
    primary = settings_path()
    return [p for p in (legacy,) if p != primary]


def default_settings() -> dict[str, Any]:
    return {"font_size": FONT_NORMAL}


def load_settings() -> dict[str, Any]:
    data = default_settings()
    path = settings_path()
    if not path.is_file():
        for legacy in _legacy_settings_paths():
            if legacy.is_file():
                path = legacy
                break
        else:
            return data
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return data
        font = str(raw.get("font_size", FONT_NORMAL)).lower().strip()
        if font in VALID_FONT_SIZES:
            data["font_size"] = font
        # Preserva outras chaves futuras (volume etc.) sem sobrescrever defaults locais.
        for k, v in raw.items():
            if k not in data:
                data[k] = v
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        pass
    return data


def save_settings(settings: dict[str, Any]) -> None:
    path = settings_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        # Merge com o que já existir no disco para não apagar outras prefs.
        existing: dict[str, Any] = {}
        if path.is_file():
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    existing = raw
            except (OSError, json.JSONDecodeError):
                existing = {}
        merged = {**existing, **settings}
        font = str(merged.get("font_size", FONT_NORMAL)).lower().strip()
        if font not in VALID_FONT_SIZES:
            font = FONT_NORMAL
        merged["font_size"] = font
        path.write_text(json.dumps(merged, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    except OSError:
        pass


def font_scale_for(font_size: str) -> float:
    return float(FONT_SCALE.get(font_size, 1.0))


def layout_scale_for(font_size: str) -> float:
    return float(LAYOUT_SCALE.get(font_size, 1.0))
