# Sprint 3 — Versão prévia

**Instituição:** Universidade Federal do Ceará — Campus de Russas  
**Curso:** Ciência da Computação  
**Disciplina:** Computação Gráfica  
**Professor:** Rafael Ivo  

**Projeto:** Oficina cosy da arena de mineração  
**Entrega:** Sprint 3 — Versão prévia  
**Data:** 09 de novembro de 2026  

**Equipe**

| Nome | Matrícula |
|------|-----------|
| Gabriel Santos Teixeira | 515128 |
| Eloi Teles de Morais Neto | 514502 |

---

## 1. Resumo do Projeto

A aplicação desenvolvida consiste em um ambiente tridimensional fechado: um hangar industrial sci-fi (low-poly) cuja planta é uma grade configurável (padrão 15×9). O projeto unifica os requisitos da disciplina de Computação Gráfica com a lógica de um trabalho anterior de Inteligência Artificial (Projeto Prático 01 — outro trabalho da disciplina de IA).

Enquanto a lógica de movimentação e decisão dos robôs (Alfa e Beta) reaproveita algoritmos de decisão (busca A* com heurística de Manhattan, Minimax com poda α-β e base de conhecimento para autorizar a coleta), o foco desta implementação está inteiramente na representação gráfica interativa: modelagem, transformações geométricas, múltiplas câmeras, iluminação de Phong com texturas, animação dos robôs (clipes NPZ) e a interação do usuário para montagem do mapa.

---

## 2. Concepção e Adaptação do Tema

O enunciado solicitava um ambiente fechado customizável (como uma sala ou escritório), acompanhado de um catálogo de objetos para translação, redimensionamento e rotação. A nossa adaptação transformou este conceito em uma **arena de mineração dentro de um hangar**. A grande diferença é que os objetos inseridos na grade não têm apenas função decorativa; eles afetam diretamente a lógica do mundo onde os robôs operam.

| Requisito do enunciado | Adaptação no projeto |
|------------------------|--------------------------------------|
| Sala, quarto ou escritório fechado | Hangar fechado com piso em grade, paredes, teto, janela e mureta. O clima visual é industrial (painéis, concreto, hologramas). |
| Organização de objetos no cenário | Catálogo funcional de parede, minério, armadilha e base que se encaixam nas células da grade. |
| Posições que fazem sentido | Parede bloqueia; minério e armadilha ocupam a célula; bases são fixas nos cantos; células ocupadas rejeitam novos objetos. |
| Diferenciação (originalidade) | O mapa montado interativamente define o ambiente no qual os agentes autônomos (Alfa e Beta) decidirão rotas e coletas. A tela 2D em Pygame original foi descartada em prol de OpenGL moderno. |

---

## 3. Arquitetura da Aplicação

### 3.1. Interface visual e experiência do usuário

O usuário visualiza um hangar fechado em 3D. Sobre o chão da arena aparecem hologramas indicando paredes, além das malhas 3D de minérios, armadilhas, bases e os robôs animados. Ao selecionar um item do catálogo, um “fantasma” acompanha o cursor indicando a validade da posição (verde para livre, vermelho para proibida). O sistema conta com menus pré-jogo (jogar, configurações, seleção de robô, modo COM/jogador) e uma moeda 3D para o sorteio inicial. Ao final do round, o robô vencedor executa uma animação de dança no centro da arena.

### 3.2. Lógica de sincronização (cena × módulo de decisão)

A cena OpenGL e a lógica da arena comunicam-se de forma desacoplada através de uma grade:

- O renderizador apenas lê as posições, orientações e estados, encarregando-se exclusivamente do desenho.
- O usuário posiciona um objeto (ou o sistema gera via seed), atualizando a célula na matriz e a sua representação 3D simultaneamente.
- O algoritmo Minimax decide o alvo, o A* calcula a rota (evitando paredes e considerando o custo dobrado das armadilhas), e a malha animada interpola suavemente seu movimento entre os centros das células.

---

## 4. Implementação Gráfica e Técnica

### 4.1. Catálogo e interação

O catálogo apresenta quatro itens principais (elementos decorativos sem função lógica foram removidos para manter o foco da demonstração):

- **Parede:** célula `PAREDE`; renderizada como holograma com trilhos.
- **Minério:** célula `MINERIO`; variações visuais baseadas nos tipos da arena (diamante, ouro, prata, rubi, bronze).
- **Armadilha:** célula `ARMADILHA`; transitável, mas impõe custo dobrado no trajeto do A*.
- **Base:** célula `BASE`; travadas nas posições iniciais de Alfa e Beta.

Os objetos permitem translação na grade e, quando aplicável, rotação e escala. O sistema de picking valida os espaços utilizando a projeção do cursor sobre a grade.

### 4.2. Sistema de câmeras

A aplicação envia matrizes de visão e projeção ao shader via PyGLM, suportando três modos distintos alternados por tecla, sem interferir na lógica da arena:

1. **Planta (ortogonal):** focada na organização do catálogo e visualização da grade completa.
2. **Orbital (perspectiva):** permite o giro ao redor do centro do hangar com o mouse para análise de volumes e materiais.
3. **Seguir robô (perspectiva):** câmera posicionada nas costas do robô selecionado (`Tab` para alternar entre Alfa e Beta), acompanhando seu percurso.

### 4.3. Iluminação e materiais

O modelo de reflexão de Phong foi implementado no fragment shader, calculando componentes ambiente, difusa e especular utilizando a normal da malha, complementado por pós-processamento (bloom / tonemapping).

| Fontes de luz na cena | Materiais e superfícies |
|-----------------------|-------------------------|
| **Direcional:** luz constante vinda da janela | **Painéis / concreto:** texturas industriais |
| **Emissivos (teto):** faixas luminosas do hangar | **Metal (muretas):** alta componente especular |
| **Pontuais:** anexadas às bases, armadilhas e minérios | **Minérios / bases:** brilho próprio (emissivo) e coloração |
| | **Armadilha:** material com emissivo pulsante |

---

## 5. Manual do Usuário e Execução

### 5.1. Controles e menus

A interface conta com menus e HUD simples baseados na conversão de texturas via Pillow. Durante a execução, a edição da grade fica bloqueada, sendo liberada ao pausar a simulação.

**Edição (catálogo)**

| Ação | Comando |
|------|---------|
| Percorrer itens do catálogo | Mouse / atalhos da UI |
| Mover o fantasma na grade | Mouse |
| Rotacionar / escalar | `Q` / `E`, `+` / `-` |
| Confirmar posição (se verde) | Clique esquerdo |
| Cancelar | `Esc` |

**Visualização e jogo**

| Ação | Comando |
|------|---------|
| Alternar câmera | `C` ou `1`, `2`, `3` |
| Girar câmera orbital | Arrastar mouse |
| Iniciar / pausar simulação | `P` ou `Espaço` |
| Nova série / reiniciar | `R` |
| Trocar foco da câmera | `Tab` |

Também há atalhos de janela: Alt+F4 fechar, Alt+F9 minimizar, Alt+F10 maximizar (e ícones equivalentes no HUD).

### 5.2. Como executar (ambiente e terminal)

A entrega oficial do código é o **ZIP anexo no SIGAA** (GitHub/Drive não substituem esse anexo). Assets grandes, se não estiverem no ZIP, vêm por **link** nas observações.

```bash
unzip oficina-arena-sprint3-codigo-docs.zip
cd oficina-arena-sprint3-codigo-docs   # ajuste o nome da pasta
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# Se houver link de assets grandes, extraia-os em assets/ antes de jogar
python main.py
```

Dicas para testes rápidos: `python main.py --state robo` ou `python main.py --state vitoria`.

Roteiro sugerido ao monitor: explorar as câmeras, ajustar a arena em Configurações, testar a edição de grade, jogar um round com a tecla `P` e observar a animação de vitória e as interações do HUD. Capturas em `docs/screenshots/`.

---

## 6. Organização do Código

A aplicação utiliza programação orientada a objetos (POO), segregando a interface gráfica da lógica de regras de negócio da arena:

- **`app/`:** gerenciamento da janela GLFW, entrada de teclado/mouse, fluxo de telas e loop principal.
- **`gfx/`:** shaders Phong, carregamento de malhas 3D, controle de câmeras, HUD, texturas e pós-processamento.
- **`scene/`:** estrutura do hangar, oficina, catálogo, objetos posicionáveis (placeables), atores (robôs, moeda) e clipes de animação empacotados em NPZ.
- **`world/`:** (reaproveitado) lógica de IA, matriz da grade, agentes, partida, A*, Minimax e base de conhecimento.
- **`audio/`:** execução da música de vitória (utilizando `pygame.mixer` exclusivamente para áudio).

---

## 7. Avaliação e Atendimento aos Critérios

O projeto foi construído dentro do escopo (sem física complexa, com menus simples e estética low-poly consolidada).

| Critério do enunciado | Peso | Situação na versão prévia (Sprint 3) |
|-----------------------|------|--------------------------------------|
| Modelagem e transformações | 2,5 | Hangar, bases, minérios e armadilhas implementados. Catálogo com T/R/S e feedback visual (fantasma). |
| Visualização e câmera | 1,5 | Três câmeras operantes: planta, orbital e seguir robô (mouse e teclado). |
| Iluminação e materiais | 2,5 | Phong integrado à janela, teto e fontes pontuais nos elementos de gameplay. Texturização de hangar e minérios. |
| Interação | 2,0 | Catálogo interativo, menus de configuração, sorteio com moeda e seleção de agente. |
| Desenvolvimento / criatividade | 1,5 | Código POO modularizado. Integração com a IA acadêmica preexistente. Sprints documentadas. |

---

## 8. Dificuldades Conhecidas e Próximos Passos

A Sprint 3 pede defeitos e dificuldades de forma explícita. Como equipe iniciante em OpenGL moderno, os maiores obstáculos foram técnicos de implementação — não só ajustes cosméticos. Resumo do que enfrentamos e como mitigamos:

| Item | Situação |
|------|----------|
| Texturas em modelos 3D | Foi difícil alinhar caminhos de textura entre glTF, OBJ e clips NPZ, além de corrigir o eixo Y ao carregar PNG e limitar a resolução (`max_size`) com mipmaps. Sem isso a textura sumia, aparecia invertida ou o modelo virava caixa cinza. |
| Travamentos / desempenho | A animação por vértice (NPZ) e o volume de texturas do hangar chegaram a travar ou deixar a aplicação pesada. Mitigamos com cache e `max_size` nas texturas, pré-carga só de walk/idle/kneel e danças sob demanda, **liberação das meshes de dança na GPU após a vitória** (`release_meshes`), e um ZIP leve sem NPZ/glTF para entrega no SIGAA. |
| Animação NPZ / root motion | Os clipes de animação empacotados em NPZ deslocavam o robô no chão durante a animação. O `make_in_place` centraliza XZ/Y e **limita o raio XZ nos frames extremos** (percentil 95 do frame 0 × 1,20), reduzindo a oscilação residual das danças. |
| Pipeline com vários passes | Sombra, FBO da cena, bloom/ACES e cell map no piso aumentam bastante a complexidade operacional para quem está começando em CG — debugar um passo errado quebra a imagem inteira. |
| Picking do fantasma | A seleção usa um raio no plano Y=0; em câmeras muito rasantes a projeção pode falhar e é preciso reposicionar a vista. |

**Foco / status Sprint Final (01/12):**

1. **Transições de animação** — polidas (walk→idle com settle; kneel suave; `make_in_place` reforçado nas danças). Seleção aleatória de dança/música inalterada.
2. **Feedback visual da coleta** — popup flutuante do `RobotActor` prioriza texto verde de coleta/entrega (sem reescrever a mecânica).
3. **Desempenho** — danças só sob demanda; meshes GPU liberadas ao sair da vitória.
4. **Vídeo de demonstração** — **gravado pela equipe** (checklist em [`ENTREGA_SPRINT3.md`](ENTREGA_SPRINT3.md)); anexe o link no SIGAA.
5. **Apresentação presencial** — até 15 min; **um membro** apresenta.
