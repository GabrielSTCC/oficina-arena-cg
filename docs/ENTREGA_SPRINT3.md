# Entrega Sprint 3 — Versão prévia (SIGAA)

**Disciplina:** Computação Gráfica · **Professor:** Rafael Ivo  
**Equipe:** Gabriel Santos Teixeira (515128) · Eloi Teles de Morais Neto (514502)

## Regra de envio (professor)

- O **código-fonte deve ir anexo no SIGAA** (ZIP).
- **GitHub e Drive NÃO são aceitos** como forma de envio do código.
- **Assets grandes** podem ir por **link** (com acesso liberado) nas observações.
- GitHub pode existir como **backup/clone da equipe**, mas **não substitui** o anexo do código no SIGAA.

## O que anexar no SIGAA

1. **Código-fonte (obrigatório)** — ZIP anexo no SIGAA. Recomendado: `dist/oficina-arena-sprint3-codigo-docs.zip` (≤10 MiB; código + docs; sem NPZ/glTF/texturas pesadas; screenshots comprimidos).  
   Se o limite do SIGAA permitir, pode anexar também `dist/oficina-arena-sprint3.zip` (jogo completo com assets).
2. **Documento PDF** — `SPRINT3_VERSAO_PREVIA.pdf` (capa + relatório; na raiz do ZIP e em `docs/`).
3. **Assets grandes (opcional por link)** — se o ZIP de código estiver leve sem NPZ/glTF/áudio, coloque nas observações um **link só dos assets** (acesso liberado). Isso **não** substitui o anexo do código.

Nas observações do SIGAA: indicar o PDF único, o link dos **assets** (se houver) e, na Sprint Final, o link do **vídeo**. Não use o repositório remoto como “entrega do código”.

## Conteúdo do ZIP de código

- `main.py`, `requirements.txt`, `README.md`
- Pacotes: `app/`, `gfx/`, `scene/`, `world/`, `audio/`
- `assets/` leve ou ausente (assets grandes → link nas observações)
- `docs/` (MD, screenshots, **SPRINT3_VERSAO_PREVIA.pdf**)
- `OficinaArena.desktop`, `launch-oficina-arena.sh`

**Não inclui:** `.venv/`, `.git/`, `__pycache__/`.

## Como rodar (a partir do ZIP anexado)

```bash
unzip oficina-arena-sprint3-codigo-docs.zip
cd oficina-arena-sprint3-codigo-docs   # ajuste o nome da pasta
python3 -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# Se assets grandes vieram por link, extraia-os em assets/ antes de jogar
python main.py
```

Requisitos: Python 3.11+, OpenGL 3.3+.

## Documentos de texto desta entrega

| Arquivo | Uso |
|---------|-----|
| `SPRINT3_VERSAO_PREVIA.pdf` | **Entregável** (capa + Sprint 3) |
| `SPRINT3_PREVIA.md` | Fonte editável do relatório |
| `CAPA_SPRINT3.md` | Fonte editável da capa |
| `SPRINT2_PROTOTIPO.md` | Protótipo (contexto) |
| `AMBIENTE_VISUAL.md`, `LOGICA_DO_JOGO.md`, `GUIA_ESTUDO.md` | Material de apoio |
| `CREDITOS_ASSETS.md` | assets embutidos e licenças |
| `docs/screenshots/` | Capturas da demonstração |

Não há vídeo nesta prévia; o roteiro ao monitor está no PDF/MD (seção 4).

## Sprint Final — vídeo e apresentação

O **vídeo de demonstração** é produzido pela equipe (gravação de tela / OBS / celular). Anexe o **link do vídeo** nas observações do SIGAA (junto com o link de assets, se houver). O código continua sendo o **ZIP anexo** — não o repositório remoto.

### Checklist sugerido (~2–4 min)

1. Hangar / cena 3D (visão geral)  
2. Menu → tutorial → seleção de robô (voz) → início de partida  
3. Config rápida (opcional) ou troca de câmera  
4. Passo + **coleta com popup verde** + entrega na base  
5. Armadilha (se aparecer) ou gasto de bateria no HUD  
6. Vitória / dança + música (comportamento já validado; não regravar se já tiver take bom)  
7. (Opcional) modo COM vs COM ou 2 jogadores

A **apresentação presencial** (até 15 min) será feita pela equipe (**todos** apresentam).
