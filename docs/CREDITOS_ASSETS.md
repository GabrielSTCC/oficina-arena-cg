# Créditos e assets embutidos

Uso **acadêmico** (Computação Gráfica). Os arquivos necessários para rodar o jogo estão **embutidos no repositório**; não é preciso baixar nada externo para apresentar ou jogar.

## Animações dos robôs (NPZ)

Clipes de animação empacotados em NPZ (walk, idle, kneel, danças), carregados em `gfx/anim_clip.py` / `scene/robot_models.py`:

- `assets/models/robo3_clips/`
- `assets/models/robo5_clips/`

Root motion removido com `make_in_place`.

## Modelos 3D (glTF) e texturas

| Pasta no repo | Uso |
|---------------|-----|
| `assets/gltf/Base2/` | Plataforma / base na grade |
| `assets/gltf/Minerios/{diamante,ouro,prata}/` | Minérios 3D |
| `assets/gltf/Moeda/euro/` | Moeda (vitória / HUD) |
| `assets/textures/` | Piso, hangar, painéis e materiais |

Cada pasta glTF pode trazer `license.txt` com a licença do modelo (ex.: CC-BY). Respeite esses termos ao redistribuir.

## Áudio

| Arquivo | Uso |
|---------|-----|
| `assets/audio/hiphop.mp3`, `salsa.mp3`, `opaganastar.mp3` | Música na tela de vitória (conforme dança) |
| `assets/audio/voice/robo3.mp3`, `robo5.mp3` | Fala na seleção de personagem |

Trilhas e falas de uso interno do trabalho; mantenha a atribuição do autor original ao republicar.

## Código / lógica

- **OpenGL + GLFW + shaders:** implementados para a disciplina de CG.
- **Módulo de decisão / lógica de partida:** reuso adaptado de outro trabalho da **disciplina de IA** (PP01) em `world/core` e `world/ia` (sem a UI Pygame original).

## Ícones

`assets/icons/app_icon*.png` — ícone do aplicativo (tema Autobot / trabalho).
