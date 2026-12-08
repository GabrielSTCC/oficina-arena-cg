#!/usr/bin/env python3
"""Gera ZIP(s) para entrega Sprint 3 no SIGAA."""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist"
FULL = "oficina-arena-sprint3"
LIGHT = "oficina-arena-sprint3-codigo-docs"
THRESHOLD_MB = 95
LIGHT_MAX_MB = 10.0
SKIP_DIRS = {".venv", ".git", ".cursor", "dist", "__pycache__"}
SKIP_FILES = {"_gen_pdfs_equipe.py", "pack_sprint3_sigaa.sh", "pack_sprint3_sigaa.py", "AGENTS.md"}


def should_skip(rel: Path, *, skip_assets: bool) -> bool:
    if set(rel.parts) & SKIP_DIRS:
        return True
    if rel.name in SKIP_FILES:
        return True
    if skip_assets and rel.parts and rel.parts[0] == "assets":
        return True
    return rel.suffix == ".pyc"


def copy_tree(dest: Path, *, skip_assets: bool) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if should_skip(rel, skip_assets=skip_assets):
            continue
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)


def _shrink_image(path: Path, *, max_side: int, quality: int) -> None:
    """Reduz PNG/JPEG in-place para JPEG (só no pacote de entrega)."""
    try:
        with Image.open(path) as im:
            im = im.convert("RGB")
            w, h = im.size
            scale = min(1.0, max_side / max(w, h))
            if scale < 1.0:
                im = im.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.Resampling.LANCZOS)
            out = path.with_suffix(".jpg")
            im.save(out, format="JPEG", quality=quality, optimize=True)
        if out != path and path.exists():
            path.unlink()
    except Exception as exc:  # noqa: BLE001
        print(f"aviso: nao comprimiu {path.name}: {exc}")


def optimize_light_docs(light_dir: Path) -> None:
    """Comprime screenshots/capa do ZIP leve para caber no limite do SIGAA."""
    shots = light_dir / "docs" / "screenshots"
    if shots.is_dir():
        for p in list(shots.glob("*")):
            if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
                _shrink_image(p, max_side=1280, quality=72)
    capa = light_dir / "docs" / "CAPA_SPRINT3.png"
    if capa.is_file():
        _shrink_image(capa, max_side=1240, quality=80)
    # logo UFC so no pacote de docs (nao precisa PNG grande)
    logo = light_dir / "docs" / "assets_doc" / "ufc_logo.png"
    if logo.is_file():
        _shrink_image(logo, max_side=512, quality=80)


def make_zip(folder: Path, zip_path: Path) -> None:
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for f in folder.rglob("*"):
            if f.is_file():
                zf.write(f, arcname=str(f.relative_to(OUT)))


def main() -> None:
    OUT.mkdir(exist_ok=True)
    full_dir, light_dir = OUT / FULL, OUT / LIGHT
    copy_tree(full_dir, skip_assets=False)
    copy_tree(light_dir, skip_assets=True)
    optimize_light_docs(light_dir)
    assets = light_dir / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    (assets / "LEIA-ME_ASSETS.txt").write_text(
        "Assets grandes (NPZ, glTF, texturas, audio) nao incluidos neste ZIP de codigo.\n"
        "Obtenha os assets pelo link indicado nas observacoes do SIGAA (acesso liberado).\n"
        "O codigo-fonte da entrega e este ZIP anexado no SIGAA.\n"
        "GitHub/Drive NAO substituem o anexo do codigo no SIGAA.\n",
        encoding="utf-8",
    )
    full_zip, light_zip = OUT / f"{FULL}.zip", OUT / f"{LIGHT}.zip"
    # PDF entregavel tambem na raiz dos pacotes
    pdf = ROOT / "docs" / "SPRINT3_VERSAO_PREVIA.pdf"
    if pdf.is_file():
        for d in (full_dir, light_dir):
            shutil.copy2(pdf, d / pdf.name)
    make_zip(full_dir, full_zip)
    make_zip(light_dir, light_zip)
    full_mb = full_zip.stat().st_size / (1024 * 1024)
    light_mb = light_zip.stat().st_size / (1024 * 1024)
    print(f"FULL  {full_zip.name}  ({full_mb:.1f} MiB)")
    print(f"LIGHT {light_zip.name} ({light_mb:.1f} MiB)")
    if light_mb > LIGHT_MAX_MB:
        raise SystemExit(
            f"ERRO: ZIP leve com {light_mb:.1f} MiB (limite {LIGHT_MAX_MB:.0f} MiB). "
            "Reduza screenshots/docs."
        )
    print(f"RECOMENDADO SIGAA: {light_zip} (<= {LIGHT_MAX_MB:.0f} MiB)")


if __name__ == "__main__":
    main()
