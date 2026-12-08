"""Primitivas low-poly (caixa, piso, decal, parede interna, cilindro, cone, esfera)."""

from __future__ import annotations

import math

import numpy as np

from gfx.mesh import Mesh


def make_box(sx: float, sy: float, sz: float, *, uv_scale: float = 1.0, y0: float = 0.0) -> Mesh:
    """Caixa centrada em XZ, base em y=y0, topo em y=y0+sy."""
    hx, hz = sx * 0.5, sz * 0.5
    y1 = y0 + sy
    u_x, u_z, u_y = sx * uv_scale, sz * uv_scale, sy * uv_scale
    faces = [
        # +Y
        ([(-hx, y1, -hz), (hx, y1, -hz), (hx, y1, hz), (-hx, y1, hz)], (0, 1, 0), [(0, 0), (u_x, 0), (u_x, u_z), (0, u_z)]),
        # -Y
        ([(-hx, y0, hz), (hx, y0, hz), (hx, y0, -hz), (-hx, y0, -hz)], (0, -1, 0), [(0, 0), (u_x, 0), (u_x, u_z), (0, u_z)]),
        # +Z
        ([(-hx, y0, hz), (-hx, y1, hz), (hx, y1, hz), (hx, y0, hz)], (0, 0, 1), [(0, 0), (0, u_y), (u_x, u_y), (u_x, 0)]),
        # -Z
        ([(hx, y0, -hz), (hx, y1, -hz), (-hx, y1, -hz), (-hx, y0, -hz)], (0, 0, -1), [(0, 0), (0, u_y), (u_x, u_y), (u_x, 0)]),
        # +X
        ([(hx, y0, hz), (hx, y1, hz), (hx, y1, -hz), (hx, y0, -hz)], (1, 0, 0), [(0, 0), (0, u_y), (u_z, u_y), (u_z, 0)]),
        # -X
        ([(-hx, y0, -hz), (-hx, y1, -hz), (-hx, y1, hz), (-hx, y0, hz)], (-1, 0, 0), [(0, 0), (0, u_y), (u_z, u_y), (u_z, 0)]),
    ]
    verts: list[float] = []
    inds: list[int] = []
    for corners, n, uvs in faces:
        base = len(verts) // 8
        for (x, y, z), (u, v) in zip(corners, uvs):
            verts.extend([x, y, z, *n, u, v])
        inds.extend([base, base + 1, base + 2, base, base + 2, base + 3])
    return Mesh(np.asarray(verts, np.float32), np.asarray(inds, np.uint32))


def make_floor(
    width: float,
    depth: float,
    y: float = 0.0,
    *,
    uv_repeat: tuple[float, float] = (1.0, 1.0),
    normal_up: bool = True,
) -> Mesh:
    hw, hd = width * 0.5, depth * 0.5
    ru, rv = uv_repeat
    ny = 1.0 if normal_up else -1.0
    if normal_up:
        # CCW visto de cima (+Y)
        verts = np.asarray(
            [
                -hw, y, -hd, 0, ny, 0, 0, 0,
                -hw, y,  hd, 0, ny, 0, 0, rv,
                 hw, y,  hd, 0, ny, 0, ru, rv,
                 hw, y, -hd, 0, ny, 0, ru, 0,
            ],
            np.float32,
        )
    else:
        # CCW visto de baixo (-Y) — teto do hangar com backface culling
        verts = np.asarray(
            [
                -hw, y, -hd, 0, ny, 0, 0, 0,
                 hw, y, -hd, 0, ny, 0, ru, 0,
                 hw, y,  hd, 0, ny, 0, ru, rv,
                -hw, y,  hd, 0, ny, 0, 0, rv,
            ],
            np.float32,
        )
    inds = np.asarray([0, 1, 2, 0, 2, 3], np.uint32)
    return Mesh(verts, inds)


def make_decal_quad(size: float = 0.95, y: float = 0.006) -> Mesh:
    """Quad horizontal em y ligeiramente acima do piso, UV [0,1]²."""
    return make_floor(size, size, y=y, uv_repeat=(1.0, 1.0), normal_up=True)


def make_wall_quad(
    width: float,
    height: float,
    *,
    uv_repeat: tuple[float, float] = (1.0, 1.0),
) -> Mesh:
    """Painel vertical no plano XY (Z=0), base em Y=0, normal apontando para +Z (CCW visto de +Z)."""
    hw = width * 0.5
    ru, rv = uv_repeat
    verts = np.asarray(
        [
            -hw, 0.0,    0.0, 0, 0, 1, 0.0, 0.0,
             hw, 0.0,    0.0, 0, 0, 1, ru,  0.0,
             hw, height, 0.0, 0, 0, 1, ru,  rv,
            -hw, height, 0.0, 0, 0, 1, 0.0, rv,
        ],
        np.float32,
    )
    inds = np.asarray([0, 1, 2, 0, 2, 3], np.uint32)
    return Mesh(verts, inds)


def make_cylinder(
    radius: float,
    height: float,
    *,
    y0: float = 0.0,
    segments: int = 16,
) -> Mesh:
    """Cilindro vertical centrado em XZ, base em y0."""
    y1 = y0 + height
    verts: list[float] = []
    inds: list[int] = []

    def _push(x: float, y: float, z: float, nx: float, ny: float, nz: float, u: float, v: float) -> int:
        i = len(verts) // 8
        verts.extend([x, y, z, nx, ny, nz, u, v])
        return i

    # Lateral
    ring0: list[int] = []
    ring1: list[int] = []
    for i in range(segments):
        a = (i / segments) * math.tau
        c, s = math.cos(a), math.sin(a)
        x, z = radius * c, radius * s
        u = i / segments
        ring0.append(_push(x, y0, z, c, 0.0, s, u, 0.0))
        ring1.append(_push(x, y1, z, c, 0.0, s, u, 1.0))
    for i in range(segments):
        j = (i + 1) % segments
        a, b, c, d = ring0[i], ring0[j], ring1[j], ring1[i]
        inds.extend([a, b, c, a, c, d])

    # Tampas
    c0 = _push(0.0, y0, 0.0, 0.0, -1.0, 0.0, 0.5, 0.5)
    c1 = _push(0.0, y1, 0.0, 0.0, 1.0, 0.0, 0.5, 0.5)
    bot: list[int] = []
    top: list[int] = []
    for i in range(segments):
        a = (i / segments) * math.tau
        c, s = math.cos(a), math.sin(a)
        x, z = radius * c, radius * s
        u, v = 0.5 + 0.5 * c, 0.5 + 0.5 * s
        bot.append(_push(x, y0, z, 0.0, -1.0, 0.0, u, v))
        top.append(_push(x, y1, z, 0.0, 1.0, 0.0, u, v))
    for i in range(segments):
        j = (i + 1) % segments
        inds.extend([c0, bot[j], bot[i]])
        inds.extend([c1, top[i], top[j]])

    return Mesh(np.asarray(verts, np.float32), np.asarray(inds, np.uint32))


def make_cone(
    radius: float,
    height: float,
    *,
    y0: float = 0.0,
    segments: int = 16,
    invert: bool = False,
) -> Mesh:
    """Cone vertical. ``invert=True``: ápice embaixo e base larga em cima (abajur)."""
    y_apex = y0 if invert else y0 + height
    y_base = y0 + height if invert else y0
    hyp = math.hypot(radius, height)
    n_radial = height / hyp
    n_y = (-radius if invert else radius) / hyp
    verts: list[float] = []
    inds: list[int] = []

    def _push(x: float, y: float, z: float, nx: float, ny: float, nz: float, u: float, v: float) -> int:
        i = len(verts) // 8
        verts.extend([x, y, z, nx, ny, nz, u, v])
        return i

    apex = _push(0.0, y_apex, 0.0, 0.0, -1.0 if invert else 1.0, 0.0, 0.5, 1.0)
    rim: list[int] = []
    for i in range(segments):
        a = (i / segments) * math.tau
        c, s = math.cos(a), math.sin(a)
        rim.append(
            _push(radius * c, y_base, radius * s, n_radial * c, n_y, n_radial * s, i / segments, 0.0)
        )
    for i in range(segments):
        j = (i + 1) % segments
        inds.extend([apex, rim[i], rim[j]] if invert else [apex, rim[j], rim[i]])

    ny_cap = 1.0 if invert else -1.0
    center = _push(0.0, y_base, 0.0, 0.0, ny_cap, 0.0, 0.5, 0.5)
    base_rim: list[int] = []
    for i in range(segments):
        a = (i / segments) * math.tau
        c, s = math.cos(a), math.sin(a)
        base_rim.append(
            _push(radius * c, y_base, radius * s, 0.0, ny_cap, 0.0, 0.5 + 0.5 * c, 0.5 + 0.5 * s)
        )
    for i in range(segments):
        j = (i + 1) % segments
        inds.extend(
            [center, base_rim[j], base_rim[i]] if invert else [center, base_rim[i], base_rim[j]]
        )

    return Mesh(np.asarray(verts, np.float32), np.asarray(inds, np.uint32))


def make_sphere(
    radius: float,
    *,
    y_center: float = 0.0,
    slices: int = 12,
    stacks: int = 8,
) -> Mesh:
    """Esfera centrada em (0, y_center, 0)."""
    verts: list[float] = []
    inds: list[int] = []
    for i in range(stacks + 1):
        v = i / stacks
        phi = v * math.pi
        sp, cp = math.sin(phi), math.cos(phi)
        for j in range(slices + 1):
            u = j / slices
            th = u * math.tau
            st, ct = math.sin(th), math.cos(th)
            nx, ny, nz = sp * ct, cp, sp * st
            verts.extend([radius * nx, y_center + radius * ny, radius * nz, nx, ny, nz, u, v])
    for i in range(stacks):
        for j in range(slices):
            a = i * (slices + 1) + j
            b = a + slices + 1
            inds.extend([a, a + 1, b + 1, a, b + 1, b])
    return Mesh(np.asarray(verts, np.float32), np.asarray(inds, np.uint32))
