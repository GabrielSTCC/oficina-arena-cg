#!/usr/bin/env python3
"""Gera docs/REVISAO_OTA_OFICINA_ARENA.pdf — documento de revisão para o OTA."""

from __future__ import annotations

import html as htmlmod
import json
import re
from html.parser import HTMLParser
from pathlib import Path

from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
DOCS = Path(__file__).resolve().parent
OUT = DOCS / "REVISAO_OTA_OFICINA_ARENA.pdf"
SLIDE = DOCS / "_slide_capa-01.png"
APRES_HTML = DOCS / "APRESENTACAO_FINAL.html"
SLIDES_JSON = DOCS / "_slides_extract.json"
PROF_SLIDES_DIR = DOCS / "_prof_slides_text"
COURSE_DIR = Path("/home/gabriel/Documents/Faculdade/Computação Grafica")

# Slides acrescentados após o deck inicial (bloco de dificuldades / reflexão).
NEW_SLIDE_TITLES = {
    "10. Dificuldades e superações",
    "11. Dificuldades — modelagem e assets",
    "12. Dificuldades — luz, câmera e arena",
    "13. O que fluiu — e o que pesquisamos",
    "14. Pesquisa, aprendizados e pendências",
}


class _SlideParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.slides: list[dict] = []
        self.cur: dict | None = None
        self.cap: str | None = None
        self.buf: list[str] = []
        self.in_roteiro = False
        self.in_code = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        cls = attrs.get("class", "")
        if tag == "section" and "slide" in cls.split():
            self.cur = {"title": "", "blocks": [], "roteiro": "", "images": []}
            self.slides.append(self.cur)
            return
        if not self.cur:
            return
        if tag == "div" and "roteiro" in cls.split():
            self.in_roteiro = True
            self.buf = []
            return
        if self.in_roteiro:
            if tag == "br":
                self.buf.append("\n")
            return
        if tag in ("h1", "h2"):
            self.cap = "title"
            self.buf = []
            return
        if tag == "h3":
            self.cap = "h3"
            self.buf = []
            return
        if tag == "p":
            self.cap = "p"
            self.buf = []
            return
        if tag == "li":
            self.cap = "li"
            self.buf = []
            return
        if tag == "div" and "code" in cls.split():
            self.cap = "code"
            self.buf = []
            self.in_code = True
            return
        if tag == "th":
            self.cap = "th"
            self.buf = []
            return
        if tag == "td":
            self.cap = "td"
            self.buf = []
            return
        if tag == "tr":
            self.cur.setdefault("_row", [])
            return
        if tag == "br" and self.in_code:
            self.buf.append("\n")
        if tag == "img":
            info = {"alt": attrs.get("alt", ""), "src": attrs.get("src", "")}
            self.cur["images"].append(info)
            self.cur["blocks"].append(("img", info["alt"] or info["src"] or "(imagem)"))

    def handle_endtag(self, tag):
        if not self.cur:
            return
        if tag == "div" and self.in_roteiro:
            self.cur["roteiro"] = re.sub(r"\n{3,}", "\n\n", "".join(self.buf)).strip()
            self.in_roteiro = False
            return
        if self.in_roteiro:
            return
        if tag in ("h1", "h2") and self.cap == "title":
            self.cur["title"] = "".join(self.buf).strip()
            self.cap = None
            return
        if tag == "h3" and self.cap == "h3":
            self.cur["blocks"].append(("h3", "".join(self.buf).strip()))
            self.cap = None
            return
        if tag == "p" and self.cap == "p":
            t = re.sub(r"\s+", " ", "".join(self.buf)).strip()
            if t:
                self.cur["blocks"].append(("p", t))
            self.cap = None
            return
        if tag == "li" and self.cap == "li":
            t = re.sub(r"\s+", " ", "".join(self.buf)).strip()
            if t:
                self.cur["blocks"].append(("li", t))
            self.cap = None
            return
        if tag == "div" and self.in_code:
            t = "".join(self.buf).strip()
            if t:
                self.cur["blocks"].append(("code", t))
            self.in_code = False
            self.cap = None
            return
        if tag == "th" and self.cap == "th":
            self.cur.setdefault("_row", []).append(
                ("th", re.sub(r"\s+", " ", "".join(self.buf)).strip())
            )
            self.cap = None
            return
        if tag == "td" and self.cap == "td":
            self.cur.setdefault("_row", []).append(
                ("td", re.sub(r"\s+", " ", "".join(self.buf)).strip())
            )
            self.cap = None
            return
        if tag == "tr":
            row = self.cur.pop("_row", [])
            if row:
                cells = [c[1] for c in row]
                kind = "th" if row[0][0] == "th" else "td"
                self.cur["blocks"].append(("row", kind, cells))

    def handle_data(self, data):
        if self.cur and (self.in_roteiro or self.cap):
            self.buf.append(data)


def load_slides() -> list[dict]:
    if not APRES_HTML.exists():
        return []
    parser = _SlideParser()
    parser.feed(APRES_HTML.read_text(encoding="utf-8"))
    for s in parser.slides:
        s.pop("_row", None)
    SLIDES_JSON.write_text(json.dumps(parser.slides, ensure_ascii=False, indent=2), encoding="utf-8")
    return parser.slides


def esc(text: str) -> str:
    return htmlmod.escape(text).replace("\n", "<br/>")


def load_prof_slides() -> list[dict]:
    """Carrega CG01–CG23 com texto página a página (docs/_prof_slides_text/)."""
    idx = PROF_SLIDES_DIR / "index.json"
    if not idx.exists():
        return []
    meta = json.loads(idx.read_text(encoding="utf-8"))
    for m in meta:
        slides_out = []
        for s in m.get("slides") or []:
            tp = Path(s["txt"])
            text = tp.read_text(encoding="utf-8", errors="replace") if tp.exists() else ""
            slides_out.append({"page": s["page"], "chars": len(text), "text": text})
        m["page_slides"] = slides_out
        # fallback: arquivo único por deck
        if not slides_out:
            tp = Path(m.get("txt", ""))
            full = tp.read_text(encoding="utf-8", errors="replace") if tp.exists() else ""
            m["text"] = full
        else:
            m["text"] = "\n\n".join(
                f"----- SLIDE {s['page']}/{m['pages']} -----\n{s['text']}" for s in slides_out
            )
            m["chars"] = sum(s["chars"] for s in slides_out)
    return meta

ACCENT = HexColor("#1A6B8A")
MUTED = HexColor("#445566")
ROW_BG = HexColor("#f4f8fa")
GRID = HexColor("#c5d5de")


def build_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="CoverTitle",
            fontSize=20,
            leading=24,
            alignment=TA_CENTER,
            spaceAfter=8,
            textColor=HexColor("#0b3d4f"),
        )
    )
    styles.add(
        ParagraphStyle(
            name="CoverSub",
            fontSize=10,
            leading=13,
            alignment=TA_CENTER,
            spaceAfter=3,
            textColor=MUTED,
        )
    )
    styles.add(
        ParagraphStyle(
            name="H1Doc",
            fontSize=13,
            leading=17,
            spaceBefore=12,
            spaceAfter=7,
            textColor=HexColor("#0b3d4f"),
            fontName="Helvetica-Bold",
        )
    )
    styles.add(
        ParagraphStyle(
            name="H2Doc",
            fontSize=11,
            leading=14,
            spaceBefore=9,
            spaceAfter=4,
            textColor=ACCENT,
            fontName="Helvetica-Bold",
        )
    )
    styles.add(
        ParagraphStyle(
            name="BodyJ",
            fontSize=9,
            leading=12,
            alignment=TA_JUSTIFY,
            spaceAfter=5,
        )
    )
    styles.add(
        ParagraphStyle(
            name="BulletB",
            fontSize=9,
            leading=11.5,
            leftIndent=10,
            spaceAfter=1.5,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Small",
            fontSize=8,
            leading=10,
            textColor=MUTED,
            spaceAfter=3,
        )
    )
    styles.add(
        ParagraphStyle(
            name="TableCell",
            fontSize=8,
            leading=10.5,
        )
    )
    styles.add(
        ParagraphStyle(
            name="TableHead",
            fontSize=8,
            leading=10.5,
            fontName="Helvetica-Bold",
            textColor=white,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Caption",
            fontSize=8,
            leading=10,
            alignment=TA_CENTER,
            textColor=MUTED,
            spaceBefore=3,
            spaceAfter=8,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Note",
            fontSize=8,
            leading=10.5,
            textColor=HexColor("#6a3b00"),
            spaceAfter=6,
        )
    )
    return styles


def main() -> None:
    styles = build_styles()
    story: list = []

    def P(text: str, style: str = "BodyJ"):
        return Paragraph(text, styles[style])

    def bullets(items: list[str]):
        return [P(f"• {it}", "BulletB") for it in items]

    def table(rows: list[list], widths: list[float]):
        t = Table(rows, colWidths=widths)
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
                    ("BACKGROUND", (0, 1), (-1, -1), ROW_BG),
                    ("GRID", (0, 0), (-1, -1), 0.4, GRID),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 3),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                    ("TOPPADDING", (0, 0), (-1, -1), 2.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
                ]
            )
        )
        return t

    # ---- CAPA ----
    story.append(Spacer(1, 0.8 * cm))
    story.append(P("Universidade Federal do Ceará — Campus de Russas", "CoverSub"))
    story.append(P("Disciplina: Computação Gráfica (RUS0080) · Prof. Rafael Fernandes Ivo", "CoverSub"))
    story.append(Spacer(1, 0.45 * cm))
    story.append(P("Documento de Revisão para o OTA / Monitor", "CoverTitle"))
    story.append(P("<b>Projeto: Oficina Arena</b>", "CoverSub"))
    story.append(
        P(
            "O que está implementado · Conteúdo do projeto · Comportamento · "
            "Exigências do enunciado · Como fazer (2 pessoas) · Alinhamento à ementa",
            "CoverSub",
        )
    )
    story.append(Spacer(1, 0.25 * cm))
    story.append(HRFlowable(width="85%", thickness=1, color=ACCENT, spaceBefore=2, spaceAfter=8))
    story.append(
        P(
            "Equipe: Gabriel Santos Teixeira (515128) · Eloi Teles de Morais Neto (514502)",
            "CoverSub",
        )
    )
    story.append(
        P(
            "Fontes oficiais do professor (nomes dos arquivos): ver seção 6.1. "
            "Código em <font face='Courier'>oficina-arena/</font>. Não há rubrica tabular além do enunciado.",
            "Small",
        )
    )
    story.append(P("Documento atualizado: 07/12/2026", "Small"))
    story.append(Spacer(1, 0.35 * cm))
    if SLIDE.exists():
        story.append(Image(str(SLIDE), width=15.5 * cm, height=8.7 * cm))
        story.append(
            P(
                "Anexo — slide de abertura (docs/APRESENTACAO_FINAL.pdf, p.1).",
                "Caption",
            )
        )

    story.append(PageBreak())

    # ---- 1 IMPLEMENTADO ----
    story.append(P("1. O que está implementado (funcionalidades reais do código)", "H1Doc"))
    story.append(
        P(
            "Lista factual do que o repositório executa hoje. Nada aqui foi inventado: "
            "cada item aponta para módulos existentes.",
            "BodyJ",
        )
    )

    story.append(P("1.1 Núcleo gráfico e janela", "H2Doc"))
    story.extend(
        bullets(
            [
                "Contexto <b>OpenGL 3.3 core</b> + janela/input <b>GLFW</b> (<font face='Courier'>app/application.py</font>, <font face='Courier'>main.py</font>).",
                "Loop: clear, viewport, render multi-passe, swap; callbacks de teclado/mouse.",
                "Matemática com <b>PyGLM</b>; HUD rasterizado com <b>Pillow</b>; áudio auxiliar com <b>pygame.mixer</b> (não substitui o render).",
                "Dependências: glfw, PyOpenGL, numpy, PyGLM, Pillow, pygame (<font face='Courier'>requirements.txt</font>).",
            ]
        )
    )

    story.append(P("1.2 Ambiente 3D (hangar fechado)", "H2Doc"))
    story.extend(
        bullets(
            [
                "Hangar sci-fi em torno da grade (padrão <b>15×9</b>, tamanhos configuráveis) — <font face='Courier'>scene/environment.py</font>.",
                "Piso, muretas/hazard, painéis, teto com vigas e faixas luminosas, janela norte, pilares.",
                "Dollhouse culling (back-face) quando a câmera sai do volume; texturas com mipmaps/anisotropia (<font face='Courier'>gfx/texture.py</font>).",
            ]
        )
    )

    story.append(P("1.3 Catálogo, modelagem e transformações", "H2Doc"))
    story.extend(
        bullets(
            [
                "<b>5 objetos no catálogo</b> (<font face='Courier'>scene/catalog.py</font>): Parede, Minério, Armadilha, Base, Luminária.",
                "Parede: caixa → holograma + trilhos conectados; Armadilha: caixa texturizada + emissivo pulsante.",
                "Minério: OBJ/glTF; variantes diamante/ouro/prata/rubi/bronze (mesmo item de catálogo).",
                "Base: glTF Base2; Alfa <b>(0,0)</b>, Beta <b>(W−1,H−1)</b>; locked.",
                "Luminária: cilindro + cone + esfera (<font face='Courier'>gfx/primitives.py</font>), materiais distintos; seed em <b>(1,1)</b>; luz pontual.",
                "T/R/S: célula → mundo <font face='Courier'>(x+0.5, 0, y+0.5)</font>; yaw Q/E; escala +/- — <font face='Courier'>scene/placeable.py</font>.",
                "Fantasma de colocação verde/vermelho; ocupação por célula (<font face='Courier'>scene/workshop.py</font>).",
            ]
        )
    )

    story.append(P("1.4 Câmera", "H2Doc"))
    story.extend(
        bullets(
            [
                "Três modos (<font face='Courier'>gfx/camera.py</font>): <b>1</b> Planta (ortográfica), <b>2</b> Orbital (perspectiva + botão direito + scroll), <b>3</b> Seguir robô (Tab troca Alfa/Beta).",
            ]
        )
    )

    story.append(P("1.5 Iluminação Phong, materiais, sombra e pós", "H2Doc"))
    story.extend(
        bullets(
            [
                "Shaders <font face='Courier'>gfx/shaders/phong.vert/.frag</font>: ambiente, difusa, especular; normal/emissive maps; fog; bloom threshold.",
                "Luzes: direcional (janela) + pontuais do teto + bases + armadilhas + minérios + luminária (até 16 pontuais).",
                "Materiais Kd/Ks/shininess/emissive em <font face='Courier'>gfx/mesh.py</font> (metal, concreto, hazard, ores, etc.).",
                "Shadow map (<font face='Courier'>gfx/shadow_map.py</font>); pós bloom/ACES (<font face='Courier'>gfx/postprocess.py</font>); holograma (<font face='Courier'>hologram.*</font>).",
            ]
        )
    )

    story.append(P("1.6 UI / estados da aplicação", "H2Doc"))
    story.extend(
        bullets(
            [
                "Fluxo: Tutorial → Menu (volume/jogar/config) → Seleção de robô (voz) → Modo COM/P1/P2 → Moeda 3D → Em jogo → Vitória (dança + música).",
                "Config: tamanho da arena, paredes, armadilhas, minérios, bateria — HUD em <font face='Courier'>gfx/hud.py</font>.",
                "Edição na pausa: catálogo, fantasma, Delete; P/Espaço pausa; R reinicia; F12 screenshot.",
            ]
        )
    )

    story.append(P("1.7 Partida, robôs, moeda e IA (reuso)", "H2Doc"))
    story.extend(
        bullets(
            [
                "Arena procedural (<font face='Courier'>world/core/arena.py</font>): paredes/armadilhas/minérios; células protegidas nas bases.",
                "A*, Minimax α-β, bateria, carga — <font face='Courier'>world/ia/</font> + <font face='Courier'>world/bridge.py</font>.",
                "Robôs com clipes NPZ (walk/idle/kneel/dance) — <font face='Courier'>robot_actor.py</font>, clips NPZ, <font face='Courier'>make_in_place</font>.",
                "Moeda euro 3D (<font face='Courier'>scene/coin_actor.py</font>): sorteio cara/coroa — <b>não</b> é item de catálogo nem coleta.",
            ]
        )
    )

    story.append(PageBreak())

    # ---- 2 CONTEÚDO DO PROJETO ----
    story.append(P("2. O que o projeto contém (inventário)", "H1Doc"))
    story.append(P("2.1 Módulos Python", "H2Doc"))
    inv = [
        [P("Pacote", "TableHead"), P("Arquivos principais", "TableHead"), P("Papel", "TableHead")],
        [P("app/", "TableCell"), P("application.py", "TableCell"), P("Loop GLFW, estados, input", "TableCell")],
        [P("gfx/", "TableCell"), P("camera, mesh, shader, texture, primitives, postprocess, shadow_map, hud, anim_clip, loaders", "TableCell"), P("Render OpenGL", "TableCell")],
        [P("gfx/shaders/", "TableCell"), P("phong, depth, hologram, hud, bloom/composite", "TableCell"), P("GLSL 330", "TableCell")],
        [P("scene/", "TableCell"), P("catalog, workshop, environment, placeable, robot_*, coin_actor", "TableCell"), P("Cena e objetos", "TableCell")],
        [P("world/", "TableCell"), P("bridge, config, core/*, ia/*", "TableCell"), P("Regras/IA outro trabalho da disciplina de IA", "TableCell")],
        [P("audio/", "TableCell"), P("music.py, sfx.py", "TableCell"), P("Música e voz", "TableCell")],
        [P("tools/", "TableCell"), P("pack_sprint3_sigaa.py", "TableCell"), P("Empacote SIGAA", "TableCell")],
        [P("raiz", "TableCell"), P("main.py, README, requirements, .desktop", "TableCell"), P("Entrada e docs", "TableCell")],
    ]
    story.append(table(inv, [2.6 * cm, 8.2 * cm, 5.7 * cm]))

    story.append(P("2.2 Assets", "H2Doc"))
    story.extend(
        bullets(
            [
                "<font face='Courier'>assets/gltf/</font>: Base2, Minerios/{diamante,ouro,prata}, Moeda/euro (+ texturas e licenses).",
                "<font face='Courier'>assets/models/</font>: base.obj, minerio.obj, robo.obj; robo3_clips/ e robo5_clips/ (NPZ walk/idle/kneel/dance + textures).",
                "<font face='Courier'>assets/textures/</font>: chão, concreto, painel, janela, metal, hazard, armadilha, ores, decals (anel_base, brilho) + maps emissive/normal.",
                "<font face='Courier'>assets/audio/</font>: música de vitória + voice/; <font face='Courier'>assets/icons/</font>: ícone da janela.",
            ]
        )
    )

    story.append(P("2.3 Documentação e entregáveis auxiliares", "H2Doc"))
    story.extend(
        bullets(
            [
                "README, GUIA_ESTUDO, AMBIENTE_VISUAL, LOGICA_DO_JOGO, CREDITOS_ASSETS, ADICIONAR_ROBO.",
                "Sprints: SPRINT2_PROTOTIPO, SPRINT3_PREVIA / PDF, ENTREGA_SPRINT3, CAPA_SPRINT3.",
                "Apresentação: APRESENTACAO_FINAL.html / .pdf; dist/ com ZIPs de sprint.",
            ]
        )
    )

    # ---- 3 O QUE FAZ + GAMEPLAY ----
    story.append(P("3. O que o sistema faz (comportamento e gameplay)", "H1Doc"))
    story.append(
        P(
            "Propósito: ambiente 3D customizável (hangar/oficina) onde o usuário monta a grade com o catálogo; "
            "em seguida uma partida de mineração entre robôs <b>Alfa</b> e <b>Beta</b> usa essa grade. "
            "O foco acadêmico de CG é a representação gráfica; a lógica de partida reusa o outro trabalho da disciplina de IA (PP01). "
            "Fontes: <font face='Courier'>docs/LOGICA_DO_JOGO.md</font>, <font face='Courier'>README.md</font>, "
            "<font face='Courier'>world/</font>, <font face='Courier'>app/application.py</font>.",
            "BodyJ",
        )
    )

    story.append(P("3.1 Fluxo de sessão (do menu à vitória)", "H2Doc"))
    story.extend(
        bullets(
            [
                "Tutorial → Menu principal (Jogar / Configurações / volume) → Seleção de robô (Robo 3 / Robo 5; voz) → "
                "Modo (<b>COM vs COM</b>, <b>P1 vs COM</b>, <b>P1 vs P2</b>) → Moeda 3D (cara/coroa) → Em jogo → Vitória.",
                "Alfa = robô escolhido na seleção; Beta = o outro modelo. Configurações ajustam grade, paredes, armadilhas, "
                "minérios por tipo e bateria antes de gerar a arena.",
                "Estados em <font face='Courier'>gfx/hud.py</font> (<font face='Courier'>AppState</font>) e "
                "transições em <font face='Courier'>app/application.py</font>.",
            ]
        )
    )

    story.append(P("3.2 Objetivo, pontuação e fim de partida", "H2Doc"))
    story.extend(
        bullets(
            [
                "<b>Objetivo:</b> coletar minérios, levar à própria base e marcar mais pontos que o oponente.",
                "<b>Pontos:</b> +valor do minério ao coletar; ao descarregar na base, bônus <font face='Courier'>itens×10</font> "
                "(<font face='Courier'>world/core/agente.py</font>, <font face='Courier'>partida.py</font>).",
                "<b>Valores:</b> diamante 100 · rubi 80 · ouro 50 · prata 30 · bronze 10 "
                "(defaults/mínimos na 15×9: 3/4/5/6/7 unidades; escala com a área).",
                "<b>Carga:</b> até 3 espaços; diamante ocupa 2, demais 1.",
                "<b>Fim:</b> ambos sem bateria, ou sem minérios/entregas possíveis. Vence quem tem mais pontos; "
                "empate sem dança. Vitória: dança (clipes NPZ) no centro + música "
                "(<font face='Courier'>AppState.VITORIA</font>).",
            ]
        )
    )

    story.append(P("3.3 Mundo da grade e regras de célula", "H2Doc"))
    story.extend(
        bullets(
            [
                "Grade padrão <b>15×9</b> (config até ~28×17); movimento ortogonal N/S/L/O; sem colisão robô–robô.",
                "<b>Parede:</b> intransitável (holograma na cena). <b>Armadilha:</b> transitável, custo de passo dobrado.",
                "<b>Base Alfa</b> (0,0); <b>Base Beta</b> (W−1, H−1). Células protegidas no seed "
                "(bases + vizinhas) não recebem parede/minério/armadilha na geração.",
                "Defaults típicos 15×9: 25 paredes, 6 armadilhas, 25 minérios. "
                "Geração: <font face='Courier'>world/core/arena.py</font> → espelho 3D "
                "<font face='Courier'>workshop.seed_from_arena</font>.",
                "Luminária decorativa locked em (1,1) — não altera a lógica da arena.",
            ]
        )
    )

    story.append(P("3.4 Loop de turno e bateria", "H2Doc"))
    story.extend(
        bullets(
            [
                "Com a partida rodando, a cada ~0,35 s: <font face='Courier'>Partida.executar_turno()</font> "
                "(via <font face='Courier'>WorldBridge</font>).",
                "Alterna Alfa/Beta. Se bateria ≤ 0, passa a vez. Senão: decide alvo → A* → avança <b>1 célula</b>.",
                "Custo de bateria: <b>−2</b> passo normal, <b>−4</b> armadilha. Na base: descarrega carga, "
                "soma bônus e recarrega bateria.",
                "Fora da base: tenta coletar só se a base de conhecimento derivar <font face='Courier'>Acoletar</font>.",
                "OpenGL não decide rota: só anima posições/estados vindos de <font face='Courier'>world/</font>.",
            ]
        )
    )

    story.append(P("3.5 Decisão (IA) e modos humano", "H2Doc"))
    story.extend(
        bullets(
            [
                "<b>BC</b> (<font face='Courier'>world/ia/conhecimento.py</font>): regras para coleta/retorno "
                "(ex.: carga cheia ou bateria crítica → descarga; minério + permissão → coletar).",
                "<b>Minimax α-β</b> profundidade 4 (<font face='Courier'>estrategia.py</font>): escolhe minério/base "
                "(não cada passo); filtra alvos sem bateria ida+volta.",
                "<b>A*</b> (<font face='Courier'>navegacao.py</font>): caminho até o alvo; aresta 1 / 2 em armadilha.",
                "<b>COM vs COM:</b> ambos IA. <b>P1 vs COM:</b> humano controla Alfa (WASD/setas conforme binding). "
                "<b>P1 vs P2:</b> Alfa e Beta manuais (<font face='Courier'>step_human</font>).",
            ]
        )
    )

    story.append(P("3.6 Controles (gameplay + edição + câmera)", "H2Doc"))
    ctrl = [
        [P("Contexto", "TableHead"), P("Teclas / mouse", "TableHead"), P("Efeito", "TableHead")],
        [P("Menu", "TableCell"), P("Clique / Enter; Esc", "TableCell"), P("Confirma / volta", "TableCell")],
        [P("Seleção robô", "TableCell"), P("← → ou clique", "TableCell"), P("Escolhe modelo Alfa", "TableCell")],
        [P("Moeda", "TableCell"), P("Cara / Coroa na UI", "TableCell"), P("Sorteio de quem começa", "TableCell")],
        [P("Partida", "TableCell"), P("P / Espaço", "TableCell"), P("Pausa / retoma (edição só na pausa)", "TableCell")],
        [P("Partida", "TableCell"), P("R", "TableCell"), P("Reinicia seed / nova série conforme fluxo", "TableCell")],
        [P("Edição", "TableCell"), P("Setas / [ ] ; mouse", "TableCell"), P("Catálogo + fantasma na grade", "TableCell")],
        [P("Edição", "TableCell"), P("Clique / Enter; Q/E; +/-; Delete", "TableCell"), P("Coloca; gira; escala; remove", "TableCell")],
        [P("Câmera", "TableCell"), P("1 / 2 / 3 ; Tab", "TableCell"), P("Planta / orbital / seguir; troca foco", "TableCell")],
        [P("Câmera", "TableCell"), P("Botão direito + scroll", "TableCell"), P("Órbita e zoom (orbital)", "TableCell")],
        [P("Janela", "TableCell"), P("F12; Alt+F4; F9/F10", "TableCell"), P("Screenshot; fechar; janela", "TableCell")],
    ]
    story.append(table(ctrl, [2.8 * cm, 5.5 * cm, 8.2 * cm]))
    story.append(
        P(
            "IHC de edição: fantasma <b>verde</b> = célula livre; <b>vermelho</b> = ocupada/inválida "
            "(<font face='Courier'>workshop.can_place</font> / <font face='Courier'>confirm_ghost</font>). "
            "HUD mostra bateria, pontos, carga e eventos (popup verde de coleta/entrega no "
            "<font face='Courier'>RobotActor</font>).",
            "BodyJ",
        )
    )

    story.append(P("3.7 Camadas (o que cada pacote decide)", "H2Doc"))
    story.extend(
        bullets(
            [
                "<b>world/</b>: regras, IA, pontuação, turnos — fonte de verdade da partida.",
                "<b>scene/ + gfx/</b>: hangar, catálogo, Phong, câmeras, animação — só visualizam e editam a grade.",
                "<b>app/</b>: estados de UI, input, orquestra bridge ↔ workshop ↔ HUD.",
                "<b>audio/</b>: voz na seleção e música na vitória (pygame.mixer; não substitui OpenGL).",
            ]
        )
    )

    # ---- 4 ENUNCIADO ----
    story.append(P("4. O que o enunciado exige (CG - Trabalho.pdf)", "H1Doc"))
    story.append(
        P(
            "Único PDF do trabalho na pasta Trabalho: <i>CG - Trabalho.pdf</i> (Prof. Rafael Ivo). Resumo fiel:",
            "BodyJ",
        )
    )
    story.append(P("4.1 Objetivo e stack", "H2Doc"))
    story.extend(
        bullets(
            [
                "App 3D interativa estilo cosy/organização; ambiente customizável; Python + OpenGL moderno (preferência GLFW + GLM).",
                "Código no SIGAA; assets grandes por link com acesso; vídeo da execução; equipe até 3 (ou o mais próximo).",
                "Sprints 24/09, 15/10, 05/11, 01/12 + apresentação final ao professor.",
            ]
        )
    )
    story.append(P("4.2 Critérios da aplicação (soma 10)", "H2Doc"))
    crit = [
        [P("Critério", "TableHead"), P("Peso", "TableHead"), P("Exigência", "TableHead")],
        [P("Modelagem e transformações", "TableCell"), P("2,5", "TableCell"), P("Ambiente fechado + catálogo 5–8 objetos; T e/ou R e/ou S", "TableCell")],
        [P("Visualização e câmera", "TableCell"), P("1,5", "TableCell"), P("Câmera interativa com troca de modos", "TableCell")],
        [P("Iluminação e materiais", "TableCell"), P("2,5", "TableCell"), P("≥1 luz pontual/direcional + outras; Phong; materiais distintos", "TableCell")],
        [P("Interação", "TableCell"), P("2,0", "TableCell"), P("Catálogo + posicionar; IHC (fantasma/cores) bem-vinda", "TableCell")],
        [P("Desenvolvimento e criatividade", "TableCell"), P("1,5", "TableCell"), P("POO; diferenciação; sprints", "TableCell")],
    ]
    story.append(table(crit, [4.2 * cm, 1.4 * cm, 10.9 * cm]))
    story.append(P("4.3 Apresentação e nota final", "H2Doc"))
    story.extend(
        bullets(
            [
                "Todos apresentam (nota individual); ≤15 min; demo primeiro; cada um explica um aspecto com segurança.",
                "<b>Nota = (Aplicação × Apresentação) / 10</b>. Não apresentar anula a nota.",
                "Fora de escopo: física complexa; GUI avançada obrigatória; hiper-realismo.",
            ]
        )
    )
    story.append(
        P(
            "Cobertura atual vs. enunciado: hangar fechado; 5 objetos; T/R/S; 3 câmeras; Phong multi-luz; fantasma; "
            "POO + tema original. Entrega: ZIP de código no SIGAA + link de assets grandes (se preciso) + vídeo; ambos apresentam.",
            "Note",
        )
    )

    story.append(PageBreak())

    # ---- 5 COMO FAZER (2 PESSOAS) ----
    story.append(P("5. Como fazer / melhor abordagem (equipe de duas pessoas)", "H1Doc"))
    story.append(
        P(
            "O enunciado admite equipe “o mais próximo” de 3 (máx. 3). Com <b>duas pessoas</b>, a nota individual "
            "exige que <b>ambos</b> apresentem. Divisão recomendada alinhada aos slides e ao código:",
            "BodyJ",
        )
    )
    story.append(P("5.1 Divisão de responsabilidades", "H2Doc"))
    div = [
        [P("Membro", "TableHead"), P("Foco técnico / demo", "TableHead"), P("Na apresentação (~7 min cada)", "TableHead")],
        [
            P("Gabriel", "TableCell"),
            P("Modelagem, catálogo (5 itens + luminária), T/R/S, arquitetura app/gfx/scene, assets/primitivas", "TableCell"),
            P("Tema/adaptação; estrutura de pastas; objetos e transformações; trechos catalog/placeable/primitives", "TableCell"),
        ],
        [
            P("Eloi", "TableCell"),
            P("Câmeras, Phong/luzes/materiais, interação/fantasma, demo ao vivo, arena/robôs/moeda na superfície", "TableCell"),
            P("Demo rodando; 1/2/3; luz/janela/luminária; fantasma verde/vermelho; partida/HUD; critérios cobertos", "TableCell"),
        ],
    ]
    story.append(table(div, [2.4 * cm, 7.5 * cm, 6.6 * cm]))

    story.append(P("5.2 Roteiro de demo (ordem sugerida)", "H2Doc"))
    story.extend(
        bullets(
            [
                "Hangar orbital → câmeras 1/2/3 → zoom Base Alfa + luminária (1,1).",
                "Pausa → catálogo → fantasma → colocar/rotacionar → célula vermelha.",
                "Play → coleta/popup → bases; se der tempo, vitória/dança.",
                "Fechar com tabela dos 5 critérios × o que acabou de ser mostrado.",
            ]
        )
    )

    story.append(P("5.3 Entrega SIGAA (checklist)", "H2Doc"))
    story.extend(
        bullets(
            [
                "Anexar código-fonte no SIGAA — GitHub/Drive NÃO são aceitos como envio do código.",
                "Link de assets grandes com acesso liberado.",
                "Link do vídeo de execução (Drive/YouTube etc.).",
                "Slides/PDF de apoio (APRESENTACAO_FINAL) e ambos falando.",
            ]
        )
    )

    # ---- 6 EMENTA / MATERIAL DO PROFESSOR ----
    story.append(P("6. Material do professor e alinhamento à ementa", "H1Doc"))
    story.append(P("6.1 Fontes fornecidas pelo professor (citação explícita)", "H2Doc"))
    story.append(
        P(
            "Na pasta <font face='Courier'>Trabalho/</font> o único PDF do <b>enunciado do trabalho</b> é "
            "<i>CG - Trabalho.pdf</i>. O restante do material didático do Prof. Rafael Fernandes Ivo está na pasta "
            "pai <font face='Courier'>Computação Grafica/</font> (não dentro de Trabalho/). Arquivos localizados:",
            "BodyJ",
        )
    )
    prof = load_prof_slides()
    new_prof = [m for m in prof if m.get("is_new")]
    story.extend(
        bullets(
            [
                "<b>Lido e citado:</b> <i>CG_2026_2_plano_ensino.pdf</i> "
                "(ementa, objetivos, calendário; RUS0080, 2026.2).",
                "<b>Lido e citado:</b> <i>Trabalho/CG - Trabalho.pdf</i> "
                "(critérios, pesos, fórmula da nota, envio).",
                f"<b>Slides do professor (pasta do curso):</b> <b>{len(prof)} arquivos</b> "
                f"<i>CG01</i>–<i>CG23</i> — "
                f"<b>{sum(len(m.get('page_slides') or []) for m in prof)} slides</b> "
                "extraídos um a um; texto completo na <b>seção 9</b>.",
                "<b>Novos além de CG15 (8):</b> "
                + (
                    "; ".join(esc(m["file"]) for m in new_prof)
                    if new_prof
                    else "(nenhum)"
                ),
                "Também na pasta do curso (apoio, não “slides CG##”): "
                "<i>Tutorial de OpenGL Moderno.pdf</i>; "
                "<i>Livro-Tutorial - CG com OpenGL - Unidade 1 - Introdução.pdf</i>; "
                "Listas de exercícios 1–3.",
            ]
        )
    )

    story.append(P("6.2 Trechos do plano de ensino (citação)", "H2Doc"))
    story.append(
        P(
            "Do arquivo <i>CG_2026_2_plano_ensino.pdf</i>, seção <b>3. Ementa</b> (texto fiel ao PDF): "
            "“Fundamentos de geometria plana e espacial. Espaço de cores e representação. Objetos gráficos 2D. "
            "Transformações geométricas no plano. Objetos gráficos 3D. Transformações geométricas no espaço. "
            "Representação digital de imagens. Processamento de imagens digitais.”",
            "BodyJ",
        )
    )
    story.append(
        P(
            "Da seção <b>4. Objetivos</b> do mesmo plano: proporcionar conhecimentos sobre representação de cores; "
            "representação e construção de objetos bi- e tridimensionais; técnicas de realismo e animação; "
            "representação e tratamento de imagens digitais; utilização de ferramentas gráficas atuais "
            "(<b>com maior foco em OpenGL</b>).",
            "BodyJ",
        )
    )
    story.append(
        P(
            "Do calendário do mesmo plano (Caps. usados no mapeamento): Cap.1 Introdução (imagens, cores, objetos, "
            "pipeline, shaders, entrada); Cap.2 Transformações geométricas 2D/3D e concatenação; Cap.3 Visualização "
            "(câmera, projeções paralelas e perspectiva); Cap.4 Iluminação (Phong, sombreamento, fontes de luz); "
            "Cap.5 Texturas; Cap.6 De vértices para fragmentos (back-face culling, Z-buffer, clipping).",
            "BodyJ",
        )
    )

    story.append(P("6.3 Mapa: material do professor → Oficina Arena", "H2Doc"))
    map_rows = [
        [
            P("Documento / tópico do professor", "TableHead"),
            P("Onde o Oficina Arena aborda", "TableHead"),
        ],
        [
            P("Plano Cap.1 + CG01…CG06 + Tutorial OpenGL Moderno (pipeline, shaders, entrada)", "TableCell"),
            P("GLFW + VAO/VBO (mesh.py); shaders phong/hologram/hud; input em application.py", "TableCell"),
        ],
        [
            P("Plano Cap.2 + CG07…CG12 (álgebra, T 2D/3D, concatenação, OpenGL)", "TableCell"),
            P("T·R·S em placeable.py; PyGLM; célula→mundo; concatenação de matrizes", "TableCell"),
        ],
        [
            P("Plano Cap.3 + CG13…CG15 (projeções, câmera)", "TableCell"),
            P("camera.py: planta ortográfica; orbital/seguir em perspectiva", "TableCell"),
        ],
        [
            P("Plano Cap.4 (iluminação Phong, fontes de luz)", "TableCell"),
            P("phong.frag; luz direcional + pontuais; materiais Kd/Ks/emissive", "TableCell"),
        ],
        [
            P("Plano Cap.5 (texturas)", "TableCell"),
            P("texture.py; albedo/normal/emissive no hangar e ores", "TableCell"),
        ],
        [
            P("Plano Cap.6 (culling, Z-buffer)", "TableCell"),
            P("GL_CULL_FACE dollhouse; depth buffer; shadow depth pass", "TableCell"),
        ],
        [
            P("Ementa: cores / imagens digitais (CG02, CG03)", "TableCell"),
            P("Materiais coloridos; HUD Pillow→textura; tonemap/bloom", "TableCell"),
        ],
        [
            P("Objetivo: realismo e animação", "TableCell"),
            P("Phong+texturas+sombra; clipes de animação empacotados em NPZ; vitória", "TableCell"),
        ],
        [
            P("Enunciado CG - Trabalho.pdf", "TableCell"),
            P("Critérios 2,5/1,5/2,5/2,0/1,5; fórmula nota; SIGAA/vídeo — seções 4–5 deste doc", "TableCell"),
        ],
    ]
    story.append(table(map_rows, [8.2 * cm, 8.3 * cm]))
    story.append(
        P(
            "Conclusão metodológica: a seção 6 ancora o <i>CG_2026_2_plano_ensino.pdf</i> e os "
            "<b>23 slides CG01–CG23</b> do professor (texto integral na seção 9). "
            "Itens da ementa pouco cobertos pelo enunciado prático (processamento avançado de imagens 2D) "
            "permanecem secundários neste trabalho.",
            "Note",
        )
    )

    story.append(P("6.4 Alinhamento: código implementado ↔ slides CG01–CG23", "H2Doc"))
    story.append(
        P(
            "Cruzamento factual entre features do Oficina Arena e os temas dos PDFs "
            "<i>CG01</i>–<i>CG23</i>. Legenda: <b>MATCH</b> = segue o ensinado; "
            "<b>DIVERGE</b> = relacionado mas abordagem diferente/estendida; "
            "<b>GAP</b> = tópico do slide sem implementação correspondente relevante.",
            "BodyJ",
        )
    )
    align_match = [
        [P("Feature no código", "TableHead"), P("Slide(s)", "TableHead"), P("Como segue o ensinado", "TableHead")],
        [
            P("OpenGL 3.3 core, VAO/VBO, loop GLFW", "TableCell"),
            P("CG01, CG04, CG05, CG06", "TableCell"),
            P("Mesh com VBO/EBO; shaders GLSL 330; input GLFW (application.py)", "TableCell"),
        ],
        [
            P("Pipeline (model/view/proj, fragment)", "TableCell"),
            P("CG05, CG11", "TableCell"),
            P("Uniforms uModel/uView/uProj; phong.vert→phong.frag", "TableCell"),
        ],
        [
            P("T·R·S 3D, coordenadas homogêneas (PyGLM)", "TableCell"),
            P("CG07–CG12", "TableCell"),
            P("placeable.model_matrix: translate·rotate·scale; célula→mundo", "TableCell"),
        ],
        [
            P("Câmera look-at; ortográfica e perspectiva", "TableCell"),
            P("CG13, CG14, CG15", "TableCell"),
            P("camera.py: PLANTA ortho; ORBITAL/SEGUIR perspective", "TableCell"),
        ],
        [
            P("Iluminação local ambient+difusa+especular", "TableCell"),
            P("CG16, CG17, CG19", "TableCell"),
            P("phong.frag: Ka/Kd/Ks, n·L; materiais em mesh.py", "TableCell"),
        ],
        [
            P("Blinn-Phong (half-vector H)", "TableCell"),
            P("CG19", "TableCell"),
            P("phong.frag: H=normalize(L+V); pow(dot(N,H), shininess) — como o slide de Blinn-Phong", "TableCell"),
        ],
        [
            P("Fontes direcional e pontuais", "TableCell"),
            P("CG18", "TableCell"),
            P("uDirLight* + uPointPos/Color[16] (janela, teto, objetos)", "TableCell"),
        ],
        [
            P("Texturas 2D (s,t), mipmaps, amostragem", "TableCell"),
            P("CG20, CG21", "TableCell"),
            P("texture.py + UV no Mesh; hangar/ores/HUD", "TableCell"),
        ],
        [
            P("Normal/emissive maps; triplanar", "TableCell"),
            P("CG21, CG22", "TableCell"),
            P("Uniforms uNormalMap/uEmissiveMap; triplanar_scale em materiais", "TableCell"),
        ],
        [
            P("Back-face culling + Z-buffer", "TableCell"),
            P("CG23", "TableCell"),
            P("GL_CULL_FACE dollhouse no hangar; GL_DEPTH_TEST no render", "TableCell"),
        ],
        [
            P("Primitivas / malhas / catálogo 3D", "TableCell"),
            P("CG04, CG08–CG10", "TableCell"),
            P("primitives.py (box/cyl/cone/sphere); OBJ/glTF loaders; catalog.py", "TableCell"),
        ],
        [
            P("Interação teclado/mouse", "TableCell"),
            P("CG06", "TableCell"),
            P("Callbacks GLFW; catálogo/fantasma; modos de câmera", "TableCell"),
        ],
    ]
    story.append(table(align_match, [4.8 * cm, 3.2 * cm, 8.5 * cm]))

    story.append(P("Divergências (relacionado ao slide, mas não “igual à aula”)", "H2Doc"))
    align_div = [
        [P("Feature", "TableHead"), P("Slide(s)", "TableHead"), P("Onde diverge", "TableHead")],
        [
            P("Iluminação global / path tracing", "TableCell"),
            P("CG16, CG19", "TableCell"),
            P("Aula cita realismo avançado; projeto fica em Phong local + emissivos + bloom (aproximação)", "TableCell"),
        ],
        [
            P("Sombreamento Gouraud vs por fragmento", "TableCell"),
            P("CG17, CG19", "TableCell"),
            P("Iluminação é por fragmento (não Gouraud por vértice); nome do arquivo phong.* mas especular é Blinn-Phong", "TableCell"),
        ],
        [
            P("Texturas procedurais (nuvem/fogo/terreno)", "TableCell"),
            P("CG22", "TableCell"),
            P("Há triplanar/procedural leve e cell map; não há sistema completo de noise procedural da aula", "TableCell"),
        ],
        [
            P("Shadow mapping / pós (bloom, ACES)", "TableCell"),
            P("CG16–CG19 (realismo)", "TableCell"),
            P("Extra além do núcleo da aula: shadow_map.py + postprocess — alinhado ao objetivo de realismo, não ao slide literal", "TableCell"),
        ],
        [
            P("Animação de personagens (clipes NPZ)", "TableCell"),
            P("Objetivo “animação” do plano", "TableCell"),
            P("Não há slide CG dedicado a skinning; animação é morfologia por frame em GPU (anim_clip.py)", "TableCell"),
        ],
        [
            P("IA / gameplay outro trabalho da disciplina de IA", "TableCell"),
            P("(fora da ementa CG)", "TableCell"),
            P("world/ (A*, Minimax) não é conteúdo dos slides CG; é reuso motivacional", "TableCell"),
        ],
    ]
    story.append(table(align_div, [4.5 * cm, 3.0 * cm, 9.0 * cm]))

    story.append(P("Gaps: tópicos dos slides sem implementação correspondente forte", "H2Doc"))
    align_gap = [
        [P("Tópico do professor", "TableHead"), P("Slide(s)", "TableHead"), P("Situação no Oficina Arena", "TableHead")],
        [
            P("Processamento de imagens digitais (filtros, etc.)", "TableCell"),
            P("CG02 + ementa", "TableCell"),
            P("Só uso de imagens como textura/HUD; sem pipeline de processamento de imagem", "TableCell"),
        ],
        [
            P("Sistemas de cores em profundidade (espaços, conversões)", "TableCell"),
            P("CG03", "TableCell"),
            P("Cores RGB em materiais; sem laboratório de modelos de cor", "TableCell"),
        ],
        [
            P("Clipping geométrico explícito (algoritmos de recorte)", "TableCell"),
            P("CG23", "TableCell"),
            P("Depende do clip da GPU/OpenGL; sem implementação didática de clipping de polígonos", "TableCell"),
        ],
        [
            P("Remoção de superfícies avançada (BSP, portal, etc.)", "TableCell"),
            P("CG23", "TableCell"),
            P("Apenas culling + depth + dollhouse; sem BSP/portais", "TableCell"),
        ],
        [
            P("Projeções paralelas especiais (oblíquas, etc.) além da planta", "TableCell"),
            P("CG13", "TableCell"),
            P("Há ortográfica (planta); não há suite de projeções paralelas da aula", "TableCell"),
        ],
        [
            P("Iluminação global completa / radiosidade", "TableCell"),
            P("CG16, CG19 (e plano Cap.4)", "TableCell"),
            P("Não implementado; ambient aproximado + emissivos", "TableCell"),
        ],
    ]
    story.append(table(align_gap, [5.0 * cm, 2.8 * cm, 8.7 * cm]))
    story.append(
        P(
            "Leitura para o OTA: o projeto cobre bem o eixo OpenGL 3D dos slides "
            "(pipeline, T/R/S, câmera, Phong, luzes, texturas, culling/Z). "
            "Os gaps concentram-se em tópicos teóricos/2D da ementa e em extensões avançadas de CG23/iluminação global.",
            "Note",
        )
    )

    story.append(P("7. Slide anexado (capa)", "H1Doc"))
    story.append(
        P(
            "O slide de abertura da apresentação da equipe está na capa deste PDF "
            "(extraído de <i>docs/APRESENTACAO_FINAL.pdf</i>). O conteúdo integral de todos os slides "
            "está na seção 8.",
            "BodyJ",
        )
    )

    # ---- 8 TODOS OS SLIDES ----
    slides = load_slides()
    story.append(PageBreak())
    story.append(P("8. Conteúdo completo da apresentação (todos os slides)", "H1Doc"))
    story.append(
        P(
            f"Fonte: <i>docs/APRESENTACAO_FINAL.html</i> (espelhado em <i>APRESENTACAO_FINAL.pdf</i>). "
            f"<b>Total atual no disco: {len(slides)} slides</b>. "
            "Não foi encontrado arquivo de apresentação mais recente que o de 07/12/2026 21:41 com "
            "acréscimo de 7–8 slides além deste HTML. "
            "Os slides marcados como <b>[NOVO]</b> abaixo são o bloco acrescentado após o deck inicial "
            "(dificuldades, o que fluiu, pesquisa/pendências) — 5 slides identificáveis no arquivo atual.",
            "BodyJ",
        )
    )
    new_list = [
        f"{i}. {s['title']}"
        for i, s in enumerate(slides, 1)
        if s.get("title") in NEW_SLIDE_TITLES
    ]
    story.append(
        P(
            "<b>Slides novos (bloco dificuldades/reflexão):</b> "
            + ("; ".join(esc(x) for x in new_list) if new_list else "(nenhum)"),
            "Note",
        )
    )

    styles.add(
        ParagraphStyle(
            name="SlideTitle",
            fontSize=10,
            leading=13,
            spaceBefore=8,
            spaceAfter=3,
            textColor=HexColor("#0b3d4f"),
            fontName="Helvetica-Bold",
        )
    )
    styles.add(
        ParagraphStyle(
            name="SlideBody",
            fontSize=8,
            leading=10.5,
            spaceAfter=1.5,
            leftIndent=4,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SlideNotes",
            fontSize=7.5,
            leading=10,
            spaceBefore=2,
            spaceAfter=6,
            leftIndent=4,
            textColor=HexColor("#5a4a20"),
        )
    )

    for i, s in enumerate(slides, 1):
        title = s.get("title") or f"Slide {i}"
        is_new = title in NEW_SLIDE_TITLES
        tag = " [NOVO]" if is_new else ""
        block_flow = [P(f"Slide {i}/{len(slides)} — {esc(title)}{tag}", "SlideTitle")]
        for b in s.get("blocks", []):
            kind = b[0]
            if kind == "h3":
                block_flow.append(P(f"<b>{esc(b[1])}</b>", "SlideBody"))
            elif kind == "p":
                block_flow.append(P(esc(b[1]), "SlideBody"))
            elif kind == "li":
                block_flow.append(P(f"• {esc(b[1])}", "SlideBody"))
            elif kind == "code":
                for line in str(b[1]).split("\n"):
                    line = line.strip()
                    if line:
                        block_flow.append(
                            P(f"<font face='Courier' size='7'>{esc(line)}</font>", "SlideBody")
                        )
            elif kind == "row":
                cells = b[2]
                line = " | ".join(cells)
                block_flow.append(P(esc(line), "SlideBody"))
            elif kind == "img":
                block_flow.append(P(f"[Imagem: {esc(b[1])}]", "SlideBody"))
        if not s.get("blocks"):
            block_flow.append(P("(sem corpo textual além do título)", "SlideBody"))
        notes = s.get("roteiro") or ""
        if notes:
            block_flow.append(P(f"<b>Roteiro / notas:</b> {esc(notes)}", "SlideNotes"))
        else:
            block_flow.append(P("<b>Roteiro / notas:</b> (vazio)", "SlideNotes"))
        imgs = s.get("images") or []
        if imgs:
            descs = "; ".join((im.get("alt") or im.get("src") or "(sem alt)") for im in imgs)
            block_flow.append(P(f"<b>Imagens no slide:</b> {esc(descs)}", "SlideBody"))
        story.append(KeepTogether(block_flow))

    # ---- 9 SLIDES DO PROFESSOR (texto completo, página a página) ----
    story.append(PageBreak())
    total_indiv = sum(len(m.get("page_slides") or []) for m in prof)
    story.append(P("9. Conteúdo completo dos slides do professor (CG01–CG23)", "H1Doc"))
    story.append(
        P(
            f"Pasta: <font face='Courier'>{esc(str(COURSE_DIR))}</font>. "
            f"<b>{len(prof)} arquivos</b> CG01–CG23; <b>{total_indiv} slides/páginas</b> processados "
            f"individualmente com <font face='Courier'>pdftotext -f N -l N</font>. "
            f"<b>Novos (após CG15): {len(new_prof)}</b> — "
            + (", ".join(f"CG{m['num']:02d}" for m in new_prof) if new_prof else "nenhum")
            + ". Conteúdo abaixo: texto integral extraível de cada slide (sem condensar). "
            "Fórmulas/diagramas só como texto quando o PDF permite; imagens não embutidas.",
            "BodyJ",
        )
    )
    if prof:
        rows = [
            [
                P("Arquivo", "TableHead"),
                P("Slides", "TableHead"),
                P("Status", "TableHead"),
            ]
        ]
        for m in prof:
            rows.append(
                [
                    P(esc(m["file"]), "TableCell"),
                    P(str(m.get("pages", "?")), "TableCell"),
                    P("NOVO" if m.get("is_new") else "já existia", "TableCell"),
                ]
            )
        story.append(table(rows, [12.5 * cm, 1.8 * cm, 2.2 * cm]))

    styles.add(
        ParagraphStyle(
            name="ProfDeckHead",
            fontSize=11,
            leading=13,
            spaceBefore=12,
            spaceAfter=4,
            textColor=HexColor("#0b3d4f"),
            fontName="Helvetica-Bold",
        )
    )
    styles.add(
        ParagraphStyle(
            name="ProfSlideHead",
            fontSize=9,
            leading=11,
            spaceBefore=8,
            spaceAfter=2,
            textColor=ACCENT,
            fontName="Helvetica-Bold",
        )
    )
    styles.add(
        ParagraphStyle(
            name="ProfSlideBody",
            fontSize=7,
            leading=9,
            spaceAfter=1,
            fontName="Courier",
        )
    )

    for m in prof:
        tag = " [NOVO]" if m.get("is_new") else ""
        nslides = len(m.get("page_slides") or [])
        story.append(
            P(
                f"CG{m['num']:02d} — {esc(m['file'])}{tag} "
                f"({nslides} slides individuais, {m.get('chars', 0)} chars)",
                "ProfDeckHead",
            )
        )
        page_slides = m.get("page_slides") or []
        if not page_slides:
            text = (m.get("text") or "").strip()
            if not text:
                story.append(P("(sem texto extraível neste arquivo)", "SlideBody"))
                continue
            story.append(P(esc(text), "ProfSlideBody"))
            continue

        for s in page_slides:
            page = s["page"]
            story.append(
                P(
                    f"CG{m['num']:02d} · Slide {page}/{nslides}",
                    "ProfSlideHead",
                )
            )
            text = (s.get("text") or "").strip()
            if not text:
                story.append(
                    P(
                        "(slide sem texto extraível — provavelmente só imagem/diagrama)",
                        "SlideBody",
                    )
                )
                continue
            chunk: list[str] = []
            size = 0
            for line in text.splitlines():
                line = line.rstrip()
                chunk.append(line)
                size += len(line) + 1
                if size >= 3000:
                    story.append(P(esc("\n".join(chunk)), "ProfSlideBody"))
                    chunk = []
                    size = 0
            if chunk:
                story.append(P(esc("\n".join(chunk)), "ProfSlideBody"))

    story.append(Spacer(1, 0.3 * cm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=MUTED))
    story.append(
        P(
            "Gerado a partir do enunciado, do plano de ensino 2026.2, dos slides CG01–CG23 do professor, "
            "do código/documentação do Oficina Arena e do HTML da apresentação da equipe. "
            "Nenhuma funcionalidade foi inventada.",
            "Small",
        )
    )

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(MUTED)
        canvas.drawString(1.5 * cm, 1 * cm, "Oficina Arena — Revisão OTA / CG")
        canvas.drawRightString(A4[0] - 1.5 * cm, 1 * cm, f"Página {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(
        str(OUT),
        pagesize=A4,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=1.3 * cm,
        bottomMargin=1.5 * cm,
        title="Revisão OTA — Oficina Arena (CG)",
        author="Equipe Oficina Arena",
    )
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
