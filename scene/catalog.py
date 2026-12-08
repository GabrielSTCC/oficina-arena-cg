"""Catálogo de objetos posicionáveis e regras de célula."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

import glm

from gfx.mesh import (
    MAT_ALFA,
    MAT_ARMADILHA,
    MAT_BASE,
    MAT_BETA,
    MAT_LUMINARIA,
    MAT_MINERIO,
    MAT_PAREDE,
    Material,
)


class CellKind(Enum):
    LIVRE = auto()
    PAREDE = auto()
    ARMADILHA = auto()
    MINERIO = auto()
    BASE = auto()
    LUMINARIA = auto()


@dataclass(frozen=True)
class CatalogItem:
    id: str
    label: str
    cell_kind: CellKind
    material: Material
    can_rotate: bool = True
    can_scale: bool = True
    default_scale: float = 1.0
    emits_light: bool = False
    is_robot: bool = False


CATALOG: list[CatalogItem] = [
    CatalogItem("parede", "Parede", CellKind.PAREDE, MAT_PAREDE, can_rotate=False, can_scale=False),
    CatalogItem("minerio", "Minério", CellKind.MINERIO, MAT_MINERIO, default_scale=1.15),
    CatalogItem("armadilha", "Armadilha", CellKind.ARMADILHA, MAT_ARMADILHA, default_scale=0.85, can_scale=False),
    CatalogItem("base", "Base", CellKind.BASE, MAT_BASE, can_scale=False),
    CatalogItem(
        "luminaria",
        "Luminária",
        CellKind.LUMINARIA,
        MAT_LUMINARIA,
        default_scale=1.0,
        emits_light=True,
    ),
]

# Abajures decorativos NÃO ocupam célula: ficam no topo dos postes de canto do
# hangar (`HangarEnvironment.corner_lamp_bases`). Ver workshop.ensure_luminarias.

ROBOT_ALFA = CatalogItem("robo", "Robô Alfa", CellKind.LIVRE, MAT_ALFA, is_robot=True, can_scale=False)
ROBOT_BETA = CatalogItem("robo", "Robô Beta", CellKind.LIVRE, MAT_BETA, is_robot=True, can_scale=False)


def cell_to_world(x: int, y: int) -> glm.vec3:
    """Centro da célula (x,y) no chão Y=0."""
    return glm.vec3(x + 0.5, 0.0, y + 0.5)
