#!/usr/bin/env python3
"""Gera CAPA_SPRINT3.png e SPRINT3_VERSAO_PREVIA.pdf (estilo relatório acadêmico)."""

from __future__ import annotations

import shutil
from pathlib import Path

from fpdf import FPDF
from fpdf.enums import XPos, YPos
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
FAC = Path(__file__).resolve().parents[3] / "docs"
UFC_LOGO = ROOT / "assets_doc" / "ufc_logo.png"

FONT_SANS = Path("/usr/share/fonts/noto/NotoSans-Regular.ttf")
FONT_SANS_B = Path("/usr/share/fonts/noto/NotoSans-Bold.ttf")
FONT_SERIF = Path("/usr/share/fonts/noto/NotoSerif-Regular.ttf")
FONT_SERIF_B = Path("/usr/share/fonts/noto/NotoSerif-Bold.ttf")
FONT_SERIF_I = Path("/usr/share/fonts/noto/NotoSerif-Italic.ttf")
FONT_MONO = Path("/usr/share/fonts/noto/NotoSansMono-Regular.ttf")

BLUE = (37, 99, 168)
BLUE_LINE = (160, 190, 220)
GRAY_HDR = (232, 236, 240)
GRAY_CODE = (245, 246, 248)
GRAY_FOOT = (120, 120, 120)
BLACK = (20, 20, 20)

PROJECT_NAME = "Oficina cosy da arena de mineração"
PROJECT_NAME_CAPS = "OFICINA COSY DA ARENA DE MINERAÇÃO"


class Report(FPDF):
    def __init__(self) -> None:
        super().__init__(orientation="P", unit="mm", format="A4")
        self.set_auto_page_break(auto=True, margin=18)
        self.set_margins(18, 16, 18)
        self.add_font("Sans", "", str(FONT_SANS))
        self.add_font("Sans", "B", str(FONT_SANS_B))
        self.add_font("Serif", "", str(FONT_SERIF))
        self.add_font("Serif", "B", str(FONT_SERIF_B))
        self.add_font("Serif", "I", str(FONT_SERIF_I))
        self.add_font("Mono", "", str(FONT_MONO))

    def footer(self) -> None:
        if self.page_no() == 1:
            return
        self.set_y(-14)
        self.set_draw_color(*BLUE_LINE)
        self.set_line_width(0.3)
        self.line(18, self.get_y(), 210 - 18, self.get_y())
        self.ln(2)
        self.set_font("Sans", "", 8)
        self.set_text_color(*GRAY_FOOT)
        self.cell(0, 5, PROJECT_NAME, align="L")
        self.set_x(18)
        self.cell(0, 5, f"Página {self.page_no()} de {{nb}}", align="R")
        self.set_text_color(*BLACK)

    def section(self, num: str, title: str) -> None:
        self.ln(3)
        self.set_font("Sans", "B", 13)
        self.set_text_color(*BLUE)
        self.cell(0, 7, f"{num}. {title}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        y = self.get_y()
        self.set_draw_color(*BLUE_LINE)
        self.set_line_width(0.45)
        self.line(18, y, 210 - 18, y)
        self.ln(3)
        self.set_text_color(*BLACK)

    def subsection(self, title: str) -> None:
        self.ln(1.5)
        self.set_font("Sans", "B", 11)
        self.set_text_color(*BLACK)
        self.cell(0, 6, title, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(1)

    def body(self, text: str) -> None:
        self.set_font("Serif", "", 10)
        self.set_text_color(*BLACK)
        self.multi_cell(0, 5.0, text, align="J")
        self.ln(1.5)

    def bullet(self, lead: str, rest: str = "") -> None:
        self.set_font("Serif", "", 10)
        self.set_x(self.l_margin + 3)
        if rest:
            self.set_font("Serif", "B", 10)
            self.write(5.0, f"• {lead}")
            self.set_font("Serif", "", 10)
            self.write(5.0, f" {rest}")
            self.ln(5.5)
        else:
            self.multi_cell(0, 5.0, f"• {lead}")

    def draw_table(self, headers: list[str], rows: list[list[str]], col_w: list[float]) -> None:
        from fpdf.fonts import FontFace

        # Tabela nativa do fpdf2 — Sans em tudo para métricas consistentes
        self.set_font("Sans", "", 9)
        self.set_draw_color(180, 180, 180)
        with super().table(
            col_widths=tuple(col_w),
            line_height=6.0,
            first_row_as_headings=True,
            text_align=("LEFT",) * len(headers),
            headings_style=FontFace(
                family="Sans",
                emphasis="BOLD",
                size_pt=9,
                fill_color=GRAY_HDR,
                color=BLACK,
            ),
            borders_layout="ALL",
            v_align="TOP",
            padding=2.5,
        ) as tbl:
            head = tbl.row()
            for h in headers:
                head.cell(h)
            for row in rows:
                r = tbl.row()
                for cell in row:
                    r.cell(cell)
        self.ln(3)

    def code_block(self, lines: list[str]) -> None:
        self.ln(1)
        self.set_fill_color(*GRAY_CODE)
        self.set_draw_color(210, 210, 210)
        self.set_font("Mono", "", 8.5)
        pad = 2.5
        h = len(lines) * 4.2 + 2 * pad
        x = self.l_margin
        y = self.get_y()
        usable = 210 - 18 - 18
        if y + h > self.page_break_trigger:
            self.add_page()
            y = self.get_y()
        self.rect(x, y, usable, h, style="DF")
        self.set_xy(x + pad, y + pad)
        for line in lines:
            self.cell(usable - 2 * pad, 4.2, line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.set_x(x + pad)
        self.set_y(y + h + 2)


def gen_capa_png() -> Path:
    w, h = 1240, 1754
    img = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(img)

    def font(size: int, bold: bool = False) -> ImageFont.ImageFont:
        path = FONT_SANS_B if bold else FONT_SANS
        return ImageFont.truetype(str(path), size)

    def center(y: int, text: str, f: ImageFont.ImageFont, fill=(0, 0, 0)) -> None:
        bbox = d.textbbox((0, 0), text, font=f)
        tw = bbox[2] - bbox[0]
        d.text(((w - tw) // 2, y), text, font=f, fill=fill)

    if UFC_LOGO.is_file():
        logo = Image.open(UFC_LOGO).convert("RGBA")
        lw = 220
        lh = int(logo.height * (lw / logo.width))
        logo = logo.resize((lw, lh), Image.Resampling.LANCZOS)
        img.paste(logo, ((w - lw) // 2, 80), logo)

    center(340, "UNIVERSIDADE FEDERAL DO CEARÁ", font(36, True))
    center(400, "CAMPUS DE RUSSAS", font(28))
    center(450, "CURSO DE CIÊNCIA DA COMPUTAÇÃO", font(28))
    center(640, "GABRIEL SANTOS TEIXEIRA — Matrícula 515128", font(26, True))
    center(700, "ELOI TELES DE MORAIS NETO — Matrícula 514502", font(26, True))
    center(960, PROJECT_NAME_CAPS, font(34, True))
    center(1040, "Versão prévia (Sprint 3)", font(28))
    center(1500, "RUSSAS", font(28))
    center(1560, "2026", font(28))
    out = ROOT / "CAPA_SPRINT3.png"
    img.save(out)
    return out


def _draw_capa_page(pdf: Report) -> None:
    """Capa institucional (página 1)."""
    pdf.set_auto_page_break(auto=False)
    left = 20.0

    def line(txt: str, *, size: int = 12, bold: bool = False, h: float = 8) -> None:
        pdf.set_x(left)
        pdf.set_font("Sans", "B" if bold else "", size)
        pdf.set_text_color(*BLACK)
        pdf.cell(0, h, txt, align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    if UFC_LOGO.is_file():
        logo_w_mm = 32.0
        with Image.open(UFC_LOGO) as im:
            logo_h_mm = logo_w_mm * (im.height / im.width)
        x = (210.0 - logo_w_mm) / 2.0
        pdf.image(str(UFC_LOGO), x=x, y=18.0, w=logo_w_mm, h=logo_h_mm)
        pdf.set_y(18.0 + logo_h_mm + 10.0)
    else:
        pdf.ln(30)

    line("UNIVERSIDADE FEDERAL DO CEARÁ", size=14, bold=True)
    pdf.ln(3)
    line("CAMPUS DE RUSSAS", size=12)
    line("CURSO DE CIÊNCIA DA COMPUTAÇÃO", size=12)
    pdf.ln(28)
    line("GABRIEL SANTOS TEIXEIRA  —  Matrícula 515128", size=12, bold=True)
    line("ELOI TELES DE MORAIS NETO  —  Matrícula 514502", size=12, bold=True)
    pdf.ln(36)
    line(PROJECT_NAME_CAPS, size=15, bold=True, h=9)
    pdf.ln(6)
    line("Versão prévia (Sprint 3)", size=13)
    pdf.set_y(-45)
    line("RUSSAS", size=12)
    line("2026", size=12)
    pdf.set_auto_page_break(auto=True, margin=18)


def gen_unified_pdf() -> Path:
    """Capa (pág. 1) + relatório no estilo do PDF reestruturado."""
    pdf = Report()
    pdf.alias_nb_pages()
    pdf.add_page()
    _draw_capa_page(pdf)

    pdf.add_page()
    pdf.set_margins(18, 16, 18)

    # Cabeçalho institucional
    pdf.set_font("Sans", "B", 12)
    pdf.set_text_color(*BLACK)
    pdf.cell(0, 6, "UNIVERSIDADE FEDERAL DO CEARÁ — CAMPUS DE RUSSAS", align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Sans", "", 9.5)
    pdf.cell(0, 5, "Curso de Ciência da Computação  |  Disciplina: Computação Gráfica", align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.cell(0, 5, "Professor: Rafael Ivo", align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(3)
    pdf.set_draw_color(*BLUE_LINE)
    pdf.set_line_width(0.5)
    pdf.line(18, pdf.get_y(), 210 - 18, pdf.get_y())
    pdf.ln(4)

    # Meta em duas colunas
    y = pdf.get_y()
    pdf.set_font("Sans", "B", 9.5)
    pdf.set_xy(18, y)
    pdf.cell(95, 5, f"Projeto: {PROJECT_NAME}")
    pdf.set_xy(115, y)
    pdf.cell(77, 5, "Data: 09 de novembro de 2026", align="R")
    pdf.set_xy(18, y + 5)
    pdf.set_font("Sans", "", 9.5)
    pdf.cell(95, 5, "Entrega: Sprint 3 — Versão prévia")
    pdf.set_xy(115, y + 5)
    pdf.multi_cell(
        77,
        4.5,
        "Equipe: Gabriel Santos Teixeira (515128)\nEloi Teles de Morais Neto (514502)",
        align="R",
    )
    pdf.ln(2)

    # 1
    pdf.section("1", "Resumo do Projeto")
    pdf.body(
        "A aplicação desenvolvida consiste em um ambiente tridimensional fechado: um hangar "
        "industrial sci-fi (low-poly) cuja planta é uma grade configurável (padrão 15x9). "
        "O projeto unifica os requisitos da disciplina de Computação Gráfica com a lógica de "
        "um trabalho anterior de Inteligência Artificial (Projeto Prático 01 — outro trabalho da disciplina de IA)."
    )
    pdf.body(
        "Enquanto a lógica de movimentação e decisão dos robôs (Alfa e Beta) reaproveita "
        "algoritmos de IA (busca A* com heurística de Manhattan, Minimax com poda α-β e base "
        "de conhecimento para autorizar a coleta), o foco desta implementação está inteiramente "
        "na representação gráfica interativa: modelagem, transformações geométricas, múltiplas "
        "câmeras, iluminação de Phong com texturas, animação dos robôs (clipes NPZ) e a interação "
        "do usuário para montagem do mapa."
    )

    # 2
    pdf.section("2", "Concepção e Adaptação do Tema")
    pdf.body(
        "O enunciado solicitava um ambiente fechado customizável (como uma sala ou escritório), "
        "acompanhado de um catálogo de objetos para translação, redimensionamento e rotação. "
        "A nossa adaptação transformou este conceito em uma arena de mineração dentro de um hangar. "
        "A grande diferença é que os objetos inseridos na grade não têm apenas função decorativa; "
        "eles afetam diretamente a lógica do mundo onde os robôs operam."
    )
    pdf.draw_table(
        ["Requisito do enunciado", "Adaptação no projeto"],
        [
            [
                "Sala, quarto ou escritório fechado",
                "Hangar fechado com piso em grade, paredes, teto, janela e mureta. Clima industrial (painéis, concreto, hologramas).",
            ],
            [
                "Organização de objetos no cenário",
                "Catálogo funcional de parede, minério, armadilha e base encaixados nas células da grade.",
            ],
            [
                "Posições que fazem sentido",
                "Parede bloqueia; minério e armadilha ocupam a célula; bases fixas nos cantos; células ocupadas rejeitam novos objetos.",
            ],
            [
                "Diferenciação (originalidade)",
                "O mapa montado define o ambiente dos agentes Alfa e Beta. A tela 2D em Pygame foi descartada em prol de OpenGL moderno.",
            ],
        ],
        [55, 119],
    )

    # 3
    pdf.section("3", "Arquitetura da Aplicação")
    pdf.subsection("3.1. Interface visual e experiência do usuário")
    pdf.body(
        "O usuário visualiza um hangar fechado em 3D. Sobre o chão da arena aparecem hologramas "
        "indicando paredes, além das malhas 3D de minérios, armadilhas, bases e os robôs animados. "
        "Ao selecionar um item do catálogo, um “fantasma” acompanha o cursor indicando a validade "
        "da posição (verde para livre, vermelho para proibida). O sistema conta com menus pré-jogo "
        "(jogar, configurações, seleção de robô, modo COM/jogador) e uma moeda 3D para o sorteio "
        "inicial. Ao final do round, o robô vencedor executa uma animação de dança no centro da arena."
    )
    pdf.subsection("3.2. Lógica de sincronização (visão x IA)")
    pdf.body(
        "A cena OpenGL e a lógica da arena comunicam-se de forma desacoplada através de uma grade:"
    )
    pdf.bullet(
        "O renderizador",
        "apenas lê as posições, orientações e estados, encarregando-se exclusivamente do desenho.",
    )
    pdf.bullet(
        "O usuário",
        "posiciona um objeto (ou o sistema gera via seed), atualizando a célula na matriz e a representação 3D.",
    )
    pdf.bullet(
        "Minimax / A*",
        "decidem alvo e rota (evitando paredes e com custo dobrado nas armadilhas); a malha anima o deslocamento entre células.",
    )

    # 4
    pdf.section("4", "Implementação Gráfica e Técnica")
    pdf.subsection("4.1. Catálogo e interação")
    pdf.body(
        "O catálogo apresenta quatro itens principais (elementos decorativos sem função lógica "
        "foram removidos para manter o foco da demonstração):"
    )
    pdf.bullet("Parede:", "célula PAREDE; renderizada como holograma com trilhos.")
    pdf.bullet(
        "Minério:",
        "célula MINERIO; variações visuais (diamante, ouro, prata, rubi, bronze).",
    )
    pdf.bullet(
        "Armadilha:",
        "célula ARMADILHA; transitável, com custo dobrado no trajeto do A*.",
    )
    pdf.bullet("Base:", "célula BASE; travadas nas posições iniciais de Alfa e Beta.")
    pdf.body(
        "Os objetos permitem translação na grade e, quando aplicável, rotação e escala. "
        "O sistema de picking valida os espaços pela projeção do cursor sobre a grade."
    )

    pdf.subsection("4.2. Sistema de câmeras")
    pdf.body(
        "A aplicação envia matrizes de visão e projeção ao shader via PyGLM, com três modos "
        "alternados por tecla, sem interferir na lógica da arena:"
    )
    pdf.bullet("Planta (ortogonal):", "organização do catálogo e visão da grade completa.")
    pdf.bullet(
        "Orbital (perspectiva):",
        "giro ao redor do centro do hangar com o mouse para analisar volumes e materiais.",
    )
    pdf.bullet(
        "Seguir robô (perspectiva):",
        "câmera nas costas do robô selecionado (Tab alterna Alfa/Beta).",
    )

    pdf.subsection("4.3. Iluminação e materiais")
    pdf.body(
        "O modelo de reflexão de Phong foi implementado no fragment shader (ambiente, difusa e "
        "especular a partir da normal da malha), com pós-processamento (bloom / tonemapping)."
    )
    pdf.draw_table(
        ["Fontes de luz na cena", "Materiais e superfícies"],
        [
            ["Direcional: luz constante da janela", "Painéis / concreto: texturas industriais"],
            ["Emissivos (teto): faixas luminosas", "Metal (muretas): especular alto"],
            ["Pontuais: bases, armadilhas e minérios", "Minérios / bases: emissivo e cor"],
            ["", "Armadilha: emissivo pulsante"],
        ],
        [87, 87],
    )

    # 5
    pdf.section("5", "Manual do Usuário e Execução")
    pdf.subsection("5.1. Controles e menus")
    pdf.body(
        "A interface conta com menus e HUD simples (Pillow -> textura OpenGL). Durante a simulação, "
        "a edição da grade fica bloqueada e é liberada ao pausar."
    )
    pdf.draw_table(
        ["Ação de edição", "Comando", "Ação de jogo", "Comando"],
        [
            ["Percorrer catálogo", "Mouse / UI", "Alternar câmera", "C ou 1, 2, 3"],
            ["Mover fantasma", "Mouse", "Girar orbital", "Arrastar mouse"],
            ["Rotacionar / escalar", "Q / E, + / −", "Iniciar / pausar", "P ou Espaço"],
            ["Confirmar (verde)", "Clique", "Reiniciar", "R"],
            ["Cancelar", "Esc", "Trocar foco", "Tab"],
        ],
        [48, 39, 48, 39],
    )
    pdf.body(
        "Atalhos de janela: Alt+F4 fechar, Alt+F9 minimizar, Alt+F10 maximizar (e ícones no HUD)."
    )

    pdf.subsection("5.2. Como executar (ambiente e terminal)")
    pdf.code_block(
        [
            "git clone https://github.com/GabrielSTCC/oficina-arena-cg.git",
            "cd oficina-arena-cg",
            "python3 -m venv .venv",
            "source .venv/bin/activate",
            "pip install -r requirements.txt",
            "python main.py",
        ]
    )
    pdf.set_font("Serif", "I", 9.5)
    pdf.multi_cell(
        0,
        4.8,
        "Dicas: python main.py --state robo ou python main.py --state vitoria. "
        "Roteiro ao monitor: explorar câmeras, ajustar arena, editar a grade, jogar com P e observar a dança de vitória/HUD. "
        "Capturas em docs/screenshots/.",
        align="J",
    )
    pdf.ln(1)

    # 6
    pdf.section("6", "Organização do Código")
    pdf.body(
        "A aplicação utiliza programação orientada a objetos (POO), segregando a interface gráfica "
        "da lógica de regras de negócio da arena:"
    )
    pdf.bullet("app/:", "janela GLFW, teclado/mouse, fluxo de telas e loop principal.")
    pdf.bullet("gfx/:", "shaders Phong, malhas, câmeras, HUD, texturas e pós-processamento.")
    pdf.bullet(
        "scene/:",
        "hangar, oficina, catálogo, placeables, atores (robôs, moeda) e clipes de animação empacotados em NPZ.",
    )
    pdf.bullet(
        "world/:",
        "(reaproveitado) IA, grade, agentes, partida, A*, Minimax e base de conhecimento.",
    )
    pdf.bullet("audio/:", "música de vitória (pygame.mixer só para áudio).")

    # 7
    pdf.section("7", "Avaliação e Atendimento aos Critérios")
    pdf.body(
        "O projeto foi construído dentro do escopo (sem física complexa, menus simples e estética "
        "low-poly consolidada)."
    )
    pdf.draw_table(
        ["Critério do enunciado", "Peso", "Situação na versão prévia (Sprint 3)"],
        [
            [
                "Modelagem e transformações",
                "2,5",
                "Hangar, bases, minérios e armadilhas. Catálogo com T/R/S e fantasma.",
            ],
            [
                "Visualização e câmera",
                "1,5",
                "Três câmeras: planta, orbital e seguir robô (mouse e teclado).",
            ],
            [
                "Iluminação e materiais",
                "2,5",
                "Phong com janela, teto e pontos de gameplay. Texturas do hangar/minérios.",
            ],
            [
                "Interação",
                "2,0",
                "Catálogo, menus, moeda 3D e seleção de agente.",
            ],
            [
                "Desenvolvimento / criatividade",
                "1,5",
                "POO modular; integração com IA acadêmica; sprints documentadas.",
            ],
        ],
        [52, 16, 106],
    )

    # 8
    pdf.section("8", "Dificuldades Conhecidas e Próximos Passos")
    pdf.body(
        "A Sprint 3 pede defeitos e dificuldades de forma explícita. Como equipe iniciante "
        "em OpenGL moderno, os maiores obstáculos foram técnicos de implementação — não só "
        "ajustes cosméticos. Resumo do que enfrentamos e como mitigamos:"
    )
    pdf.draw_table(
        ["Item", "Situação"],
        [
            [
                "Texturas em modelos 3D",
                "Foi difícil alinhar caminhos de textura entre glTF, OBJ e clips NPZ, além de "
                "corrigir o eixo Y ao carregar PNG e limitar a resolução (max_size) com mipmaps. "
                "Sem isso a textura sumia, aparecia invertida ou o modelo virava caixa cinza.",
            ],
            [
                "Travamentos / desempenho",
                "A animação por vértice (NPZ) e o volume de texturas do hangar chegaram a "
                "travar ou deixar a aplicação pesada. Mitigamos com cache e max_size nas "
                "texturas, pré-carga só de walk/idle/kneel e danças sob demanda, liberação "
                "das meshes de dança na GPU após a vitória (release_meshes), e um ZIP leve "
                "sem NPZ/glTF para entrega no SIGAA.",
            ],
            [
                "Animação NPZ / root motion",
                "Os clipes de animação empacotados em NPZ deslocavam o robô no chão durante a animação. O make_in_place "
                "centraliza XZ/Y e limita o raio XZ nos frames extremos (percentil 95 do "
                "frame 0 x 1,20), reduzindo a oscilação residual das danças.",
            ],
            [
                "Pipeline com vários passes",
                "Sombra, FBO da cena, bloom/ACES e cell map no piso aumentam bastante a "
                "complexidade operacional para quem está começando em CG — debugar um passo "
                "errado quebra a imagem inteira.",
            ],
            [
                "Picking do fantasma",
                "A seleção usa um raio no plano Y=0; em câmeras muito rasantes a projeção "
                "pode falhar e é preciso reposicionar a vista.",
            ],
        ],
        [48, 126],
    )
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Serif", "", 10)
    pdf.multi_cell(
        0,
        5.0,
        "Foco / status Sprint Final (01/12): (1) transicoes polidas e make_in_place "
        "reforcado nas dancas (selecao aleatoria de musica inalterada); (2) feedback "
        "de coleta via popup verde do RobotActor; (3) meshes de danca liberadas apos "
        "a vitoria; (4) video gravado pela equipe (checklist em ENTREGA_SPRINT3.md); "
        "(5) apresentacao presencial ate 15 min por um membro.",
        align="J",
    )

    out = ROOT / "SPRINT3_VERSAO_PREVIA.pdf"
    pdf.output(out)
    return out


def sync_faculty_previa_md() -> None:
    src = ROOT / "SPRINT3_PREVIA.md"
    dst = FAC / "SPRINT3_PREVIA.md"
    if FAC.is_dir() and src.is_file():
        shutil.copy2(src, dst)


def main() -> None:
    print(gen_capa_png())
    print(gen_unified_pdf())
    for obsolete in ("CAPA_SPRINT3.pdf", "SPRINT3_PREVIA.pdf"):
        for base in (ROOT, FAC):
            p = base / obsolete
            if p.is_file():
                p.unlink()
                print("removed", p)
    sync_faculty_previa_md()
    for name in (
        "SPRINT3_VERSAO_PREVIA.pdf",
        "CAPA_SPRINT3.png",
        "CAPA_SPRINT3.md",
        "SPRINT3_PREVIA.md",
        "ENTREGA_SPRINT3.md",
    ):
        src = ROOT / name
        if src.is_file() and FAC.is_dir():
            shutil.copy2(src, FAC / name)
            print("copied", name)


if __name__ == "__main__":
    main()
