"""3D kit: tools for shape, material, light and camera. The look comes from the project's style.json.

In objects.py and shots.py:  from kit import *
Colours work two ways: "#FF7A3C", or a palette name from style.json such as "main".
"""
import json
import math
import os
import sys
from functools import lru_cache
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

try:
    import openvdb
except ImportError:                 # older Blender versions use another name
    import pyopenvdb as openvdb

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / "scripts"))
from tools import find_font

PI = math.pi
PROJECT = Path(os.environ["REEL_PROJECT"]).resolve() if os.environ.get("REEL_PROJECT") else None

DEFAULT_STYLE = json.loads((SKILL / "templates" / "blank" / "style.json").read_text("utf-8"))


def _merge(a, b):
    return {k: _merge(a[k], b[k]) if isinstance(a.get(k), dict) and isinstance(b.get(k), dict) else b.get(k, a.get(k)) for k in {**a, **b}}


STYLE = DEFAULT_STYLE
if PROJECT and (PROJECT / "style.json").exists():
    STYLE = _merge(DEFAULT_STYLE, json.loads((PROJECT / "style.json").read_text("utf-8")))
PALETTE, MATERIAL = STYLE["palette"], STYLE["material"]


# ---------------------------------------------------------------- colour
def lin(h, a=1.0):
    """'#hex' or palette name -> linear rgba"""
    if not isinstance(h, str):
        return tuple(h) if len(h) == 4 else (*h, a)
    if not h.startswith("#"):
        if h not in PALETTE:
            raise KeyError(f"'{h}' is not in the palette. Available: {', '.join(PALETTE)}")
        h = PALETTE[h]
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (a,)


# ---------------------------------------------------------------- time and motion
def ease(t):
    """0..1 -> slow start, slow end"""
    t = min(max(t, 0), 1)
    return t * t * (3 - 2 * t)


def ramp(t, a, b):
    """0 to 1 (smooth) while t goes from a to b"""
    return ease((t - a) / (b - a))


def back(t, s=1.7):
    """Ease-out with a slight overshoot."""
    t = min(max(t, 0), 1) - 1
    return t * t * ((s + 1) * t + s) + 1


def on_path(P, L, v):
    """The point at distance v along a path, without jerks."""
    return np.array([np.interp(v, L, P[:, k]) for k in range(P.shape[1])])


def pop(t, t0, d):
    """A scale that springs up from 0. Never exactly 0."""
    return max(back((t - t0) / d), .001)


def wall(F, lum, th, cut=0.0, k=.03):
    """A wall around a hollow, cut open on the camera side (y < cut)."""
    d = smax(smax(lum - th, -lum, .02), cut - F.Y, k)
    return d, {"layer": np.clip(lum / th, 0, 1)}


def facing(d):
    """X axis towards d, Y axis along the view: an open mouth is always seen from the side."""
    x = Vector(d).normalized()
    y = (Vector((0, 1, 0)) - x * x.y).normalized()
    return Matrix((x, y, x.cross(y))).transposed().to_euler()


# ---------------------------------------------------------------- noise (numpy)
_LAT = {}


def vnoise(p, freq=1.0, seed=0):
    """Value noise, -1..1. p: (n,3)"""
    if seed not in _LAT:
        _LAT[seed] = np.random.default_rng(seed).uniform(-1, 1, (32, 32, 32)).astype(np.float32)
    L = _LAT[seed]
    q = np.asarray(p, np.float32) * freq + 100.37
    i = np.floor(q).astype(int)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * L[(i[:, 0] + dx) & 31, (i[:, 1] + dy) & 31, (i[:, 2] + dz) & 31]
    return out


def fbm(p, freq=1.0, seed=0, octaves=3):
    return sum(vnoise(p, freq * 2 ** k, seed + k) / 2 ** k for k in range(octaves))


def smoothstep(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


# ---------------------------------------------------------------- SDF field
class Field:
    """An even grid. Array order is [x, y, z]."""

    def __init__(self, lo, hi, h):
        self.lo, self.h = np.array(lo, np.float32), h
        ax = [np.arange(lo[i], hi[i] + h * .5, h, dtype=np.float32) for i in range(3)]
        self.X, self.Y, self.Z = ax[0][:, None, None], ax[1][None, :, None], ax[2][None, None, :]
        self.shape = tuple(len(a) for a in ax)

    def path(self, pts, samples=260, closed_param=False):
        """pts: [(x, z, r)...] a path in the XZ plane. Returns (d2, side, s, r), each (nx,nz)."""
        P = catmull(np.array(pts, float), samples)
        x, z = self.X[:, 0, 0][:, None], self.Z[0, 0, :][None, :]
        best = np.full((self.shape[0], self.shape[2]), 1e9, np.float32)
        d2, side, s, r = (np.zeros_like(best) for _ in range(4))
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))]
        for i in range(len(P) - 1):
            a, b = P[i], P[i + 1]
            ex, ez = b[0] - a[0], b[1] - a[1]
            q = ex * ex + ez * ez + 1e-12
            t = np.clip(((x - a[0]) * ex + (z - a[1]) * ez) / q, 0, 1)
            dx, dz = x - a[0] - t * ex, z - a[1] - t * ez
            d = np.hypot(dx, dz)
            rr = a[2] + t * (b[2] - a[2])
            m = d - rr < best
            best = np.where(m, d - rr, best)
            sg = np.sign(ex * dz - ez * dx)
            d2, side = np.where(m, d, d2), np.where(m, d * sg, side)
            s, r = np.where(m, L[i] + t * (L[i + 1] - L[i]), s), np.where(m, rr, r)
        return [a.astype(np.float32) for a in (d2, side, s, r)]

    def tube(self, path, y0=0.0, ky=1.0):
        d2, _, _, r = path
        return np.sqrt(d2[:, None, :] ** 2 + ((self.Y - y0) / ky) ** 2) - r[:, None, :]

    def angle(self, path, y0=0.0):
        return np.arctan2(self.Y - y0, path[1][:, None, :])

    def sphere(self, c, r, scale=(1, 1, 1)):
        return np.sqrt(((self.X - c[0]) / scale[0]) ** 2 + ((self.Y - c[1]) / scale[1]) ** 2 + ((self.Z - c[2]) / scale[2]) ** 2) - r

    def capsule(self, a, b, r0, r1=None, waist=None):
        a, b = np.array(a, np.float32), np.array(b, np.float32)
        r1 = r0 if r1 is None else r1
        e = b - a
        px, py, pz = self.X - a[0], self.Y - a[1], self.Z - a[2]
        t = np.clip((px * e[0] + py * e[1] + pz * e[2]) / (e @ e), 0, 1)
        d = np.sqrt((px - t * e[0]) ** 2 + (py - t * e[1]) ** 2 + (pz - t * e[2]) ** 2)
        r = r0 + (r1 - r0) * t
        if waist is not None:
            r = r * (1 - (1 - waist) * np.sin(np.pi * t) ** .7)
        return d - r

    def noise(self, freq, seed=0):
        """Cheap noise on the grid: computed on a coarse grid, then upscaled."""
        st = max(1, int(round(.22 / freq / self.h)))
        ax = [np.arange(0, n + st, st) for n in self.shape]
        g = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3) * self.h + self.lo
        c = vnoise(g, freq, seed).reshape([len(a) for a in ax]).astype(np.float32)
        for k in range(3):
            i = np.arange(self.shape[k]) / st
            j = i.astype(int)
            f = (i - j).astype(np.float32).reshape([-1 if q == k else 1 for q in range(3)])
            c = np.take(c, j, k) * (1 - f) + np.take(c, j + 1, k) * f
        return c

    def sample(self, arr, p):
        q = (np.asarray(p, np.float32) - self.lo) / self.h
        i = np.clip(np.floor(q).astype(int), 0, np.array(self.shape) - 2)
        f = np.clip(q - i, 0, 1)
        out = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                    out = out + w * arr[i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz]
        return out

    def mesh(self, d, name, mat, attrs=None):
        band = 4 * self.h
        d = np.clip(np.broadcast_to(d, self.shape), -band, band).astype(np.float32).copy()
        for k in range(3):
            sl = [slice(None)] * 3
            for e in (0, -1):
                sl[k] = e
                d[tuple(sl)] = np.maximum(d[tuple(sl)], self.h * .5)
        g = openvdb.FloatGrid(background=band)
        g.copyFromArray(d)
        g.transform = openvdb.createLinearTransform(voxelSize=self.h)
        p, q = g.convertToQuads(isovalue=0.0)
        p = p + self.lo
        # check on one quad whether the normals point outwards
        n = min(len(q), 400)
        a, b, c = p[q[:n, 0]], p[q[:n, 1]], p[q[:n, 2]]
        nn = np.cross(b - a, c - a)
        nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9
        m = (a + c) / 2
        if (self.sample(d, m + nn * self.h) - self.sample(d, m - nn * self.h)).mean() < 0:
            q = q[:, ::-1]
        ob = mesh_obj(name, p, q, mat)
        for k, arr in (attrs or {}).items():
            at = ob.data.attributes.new(k, "FLOAT", "POINT")
            at.data.foreach_set("value", self.sample(np.broadcast_to(arr, self.shape), p).astype(np.float32))
        return ob


def catmull(P, n):
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    t = np.linspace(0, len(P) - 3 - 1e-6, n)
    i = t.astype(int)
    f = (t - i)[:, None]
    a, b, c, d = P[i], P[i + 1], P[i + 2], P[i + 3]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)


# ---------------------------------------------------------------- crowds and falling
def pack(sdf, r, seed, box, n_iter=260, g=(0, 0, -.004), fill=.9):
    """Pack balls inside a shape. sdf(p) < 0 = inside."""
    rng = np.random.default_rng(seed)
    p = rng.uniform(box[0], box[1], (len(r), 3))
    e = .02
    for _ in range(n_iter):
        d = p[:, None] - p[None]
        L = np.linalg.norm(d, axis=2) + np.eye(len(r)) * 9
        o = np.clip((r[:, None] + r[None]) * fill - L, 0, None)
        p = p + (d / L[..., None] * o[..., None]).sum(1) * .3 + np.array(g)
        s = sdf(p) + r * fill
        gr = np.stack([sdf(p + e * np.eye(3)[k]) - sdf(p - e * np.eye(3)[k]) for k in range(3)], 1) / (2 * e)
        p = p - gr * np.clip(s, 0, None)[:, None] * .8
    return p


def simulate(p, r, n, dt, project, gravity=-9.0, push=None, sub=5, iters=5, fill=.98, damp=.992, start=None):
    """Balls really falling and colliding (position based dynamics). Returns (n, m, 3)."""
    p, v, out, h = p.copy(), np.zeros_like(p), [], dt / sub
    G, m = np.array((0, 0, gravity)), len(r)
    rr = (r[:, None] + r[None]) * fill
    for f in range(n):
        out.append(p.copy())
        for k in range(sub):
            tm = (f + k / sub) * dt
            on = np.ones(m, bool) if start is None else tm >= start
            v = v * damp + G * h
            if push is not None:
                v = v + push(p, v, tm) * h
            q = p + v * h * on[:, None]
            for _ in range(iters):
                d = q[:, None] - q[None]
                L = np.linalg.norm(d, axis=2) + np.eye(m) * 9 + 1e-6
                o = np.clip(rr - L, 0, None) * on[:, None] * on[None]
                q = q + (d / L[..., None] * o[..., None]).sum(1) * .32
                q = np.where(on[:, None], project(q, tm), q)
            v = np.where(on[:, None], np.clip((q - p) / h, -7, 7), 0)
            p = q
    return np.array(out)


def smooth_track(P, sigma=2.0):
    """Smooth simulated positions (frame, item, 3) over time: removes stop-and-go sliding."""
    k = np.arange(-int(3 * sigma), int(3 * sigma) + 1)
    w = np.exp(-.5 * (k / sigma) ** 2)
    w /= w.sum()
    Q = np.pad(P, ((len(k) // 2,) * 2, (0, 0), (0, 0)), mode="edge")
    return sum(w[i] * Q[i:i + len(P)] for i in range(len(k)))


def at_frame(P, f):
    """Frame f of the simulation (fractions are fine)."""
    f = min(max(f, 0), len(P) - 1)
    i = min(int(f), len(P) - 2)
    return P[i] + (P[i + 1] - P[i]) * (f - i)


# ---------------------------------------------------------------- objects
def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def mesh_obj(name, p, q, mat=None, smooth=True):
    p, q = np.asarray(p, np.float32), np.asarray(q, np.int32)
    k = q.shape[1]
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(p))
    me.vertices.foreach_set("co", p.ravel())
    me.loops.add(q.size)
    me.loops.foreach_set("vertex_index", q.ravel())
    me.polygons.add(len(q))
    me.polygons.foreach_set("loop_start", np.arange(0, q.size, k, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.full(len(q), smooth))
    me.validate()
    if mat:
        me.materials.append(mat)
    return link(bpy.data.objects.new(name, me))


def grid_obj(name, V, mat, wrap=False, smooth=True):
    """V: (n,m,3)"""
    n, m = V.shape[:2]
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m if wrap else m - 1), indexing="ij")
    k = (j + 1) % m
    q = np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).reshape(-1, 4)
    return mesh_obj(name, V.reshape(-1, 3), q, mat, smooth)


def lathe(name, prof, mat, loc=(0, 0, 0), seg=96):
    """prof: [(r, z)...] from bottom to top"""
    pr = np.array(prof, float)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    V = np.stack([pr[:, :1] * np.cos(a), pr[:, :1] * np.sin(a), np.repeat(pr[:, 1:], seg, 1)], -1)
    ob = grid_obj(name, V, mat, wrap=True)
    ob.location = loc
    return ob


def ico(name, r, mat, loc=(0, 0, 0), sub=4, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc)
    ob = bpy.context.object
    ob.name, ob.scale = name, scale
    ob.data.polygons.foreach_set("use_smooth", np.ones(len(ob.data.polygons), bool))
    ob.data.materials.append(mat)
    return ob


def copy_of(ob, loc, scale=1.0, rot=(0, 0, 0), mat=None):
    c = ob.copy()
    if mat:
        c.data = ob.data.copy()
        c.data.materials.clear()
        c.data.materials.append(mat)
    c.location, c.rotation_euler = loc, rot
    c.scale = (scale,) * 3 if np.isscalar(scale) else scale
    return link(c)


def lump(name, r, mat, loc=(0, 0, 0), seed=1, scale=(1, 1, 1), rot=(0, 0, 0), sub=6, crease=1.0):
    """A soft, uneven, folded lump (dough, gum, clay, rock)."""
    ob = ico(name, 1.0, mat, sub=sub)
    n = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", n)
    n = n.reshape(-1, 3)
    w = n + .35 * np.stack([vnoise(n, 1.6, seed + 20 + k) for k in range(3)], 1)
    big = .20 * vnoise(w, 1.25, seed) + .07 * vnoise(w, 2.8, seed + 1)
    f1, f2 = vnoise(w, 1.5, seed + 5), vnoise(w, 2.1, seed + 9)
    cr = -.17 * np.exp(-(f1 / .085) ** 2) - .10 * np.exp(-(f2 / .07) ** 2)
    v = n * (1 + big + crease * cr)[:, None] * r
    ob.data.vertices.foreach_set("co", v.astype(np.float32).ravel())
    ob.data.update()
    ob.location, ob.rotation_euler, ob.scale = loc, rot, scale
    return ob


def cube(name, size, mat, loc=(0, 0, 0), round_=.12, rot=(0, 0, 0), seg=6):
    """A box with rounded edges. size: (x, y, z), round_: edge radius (as a share of the shortest side)."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.object
    ob.name = name
    size = (size,) * 3 if np.isscalar(size) else size
    ob.data.vertices.foreach_set("co", (np.array([v.co for v in ob.data.vertices]) * np.array(size)).astype(np.float32).ravel())
    m = ob.modifiers.new("kinara", "BEVEL")
    m.width, m.segments = max(round_ * min(size), 1e-4), seg
    m.harden_normals = False
    ob.data.polygons.foreach_set("use_smooth", np.ones(len(ob.data.polygons), bool))
    n = ob.modifiers.new("normal", "WEIGHTED_NORMAL")
    n.keep_sharp = False
    ob.data.materials.append(mat)
    return ob


def tube(name, pts, r, mat, samples=120, seg=28, caps=True):
    """A tube along a 3D path. pts: [(x,y,z)...], r: a number, or one radius per point."""
    P0 = np.array(pts, float)
    R0 = np.full(len(P0), r, float) if np.isscalar(r) else np.array(r, float)
    Q = catmull(np.c_[P0, R0], samples)
    P, R = Q[:, :3], np.maximum(Q[:, 3], 1e-4)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    # parallel transport: the tube does not twist midway
    u = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .9 else (1, 0, 0))
    U = [u / np.linalg.norm(u)]
    for t in T[1:]:
        u = U[-1] - t * (U[-1] @ t)
        U.append(u / (np.linalg.norm(u) + 1e-9))
    U = np.array(U)
    V = np.cross(T, U)
    if caps:                       # round ends
        k = np.linspace(0, PI / 2, 9)[:-1]
        P = np.vstack([P[0] - T[0] * R[0] * np.cos(k)[:, None], P, (P[-1] + T[-1] * R[-1] * np.cos(k)[:, None])[::-1]])
        R = np.r_[np.maximum(R[0] * np.sin(k), 1e-4), R, np.maximum(R[-1] * np.sin(k), 1e-4)[::-1]]
        U, V = (np.vstack([np.repeat(a[:1], 8, 0), a, np.repeat(a[-1:], 8, 0)]) for a in (U, V))
    a = np.linspace(0, 2 * PI, seg, endpoint=False)
    G = P[:, None] + R[:, None, None] * (U[:, None] * np.cos(a)[None, :, None] + V[:, None] * np.sin(a)[None, :, None])
    return grid_obj(name, G, mat, wrap=True)


def group(objs, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    """Join several parts into one thing to move/rotate/scale together. Returns an empty."""
    e = link(bpy.data.objects.new("group", None))
    for o in objs:
        if o.parent is None:
            o.parent = e
    e.location, e.rotation_euler, e.scale = loc, rot, (max(scale, .001),) * 3 if np.isscalar(scale) else scale
    return e


def text3d(body, size, mat, loc, side_mat=None, rot=(math.pi / 2, 0, 0), extrude=.09, fat=.0):
    """3D text. Build it at full size and animate the object's scale (changing size makes the letters jitter)."""
    c = bpy.data.curves.new("text", "FONT")
    c.body, c.size, c.extrude, c.offset = body, size, extrude * size, fat * size
    f = find_font("heavy")[0]
    if f:                          # if none is found, Blender's own font is used
        c.font = bpy.data.fonts.load(f, check_existing=True)
    c.bevel_depth, c.bevel_resolution = .022 * size, 4
    c.align_x, c.align_y, c.resolution_u = "CENTER", "CENTER", 12
    c.materials.append(mat)
    ob = link(bpy.data.objects.new("text", c))
    ob.location, ob.rotation_euler = loc, rot
    # letters overlap each other; remeshing turns them into one solid piece (no seams)
    m = ob.modifiers.new("ek", "REMESH")
    m.mode, m.voxel_size, m.use_smooth_shade = "VOXEL", max(.007 * size, .004), True
    return ob


def arrow(mat, pts, width=.16, name="arrow", head=2.3, thick=.05, y=0.0, grow=1.0):
    """A thick curved 3D arrow in the XZ plane. pts: [(x,z)...]"""
    P = catmull(np.array([(a, b, 0) for a, b in pts], float), 400)[:, :2]
    q = np.linspace(0, 399 * grow, 60)      # grow: how much of the arrow has been drawn
    P = np.stack([np.interp(q, np.arange(400), P[:, i]) for i in (0, 1)], 1)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    N = np.stack([-T[:, 1], T[:, 0]], 1)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    k = int(np.searchsorted(L, L[-1] - width * head * 1.15))
    w = width / 2
    out = list(P[:k + 1] + N[:k + 1] * w) + [P[k] + N[k] * w * head, P[-1], P[k] - N[k] * w * head] + list((P[:k + 1] - N[:k + 1] * w)[::-1])
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.fill_mode, cu.extrude, cu.bevel_depth, cu.bevel_resolution = "2D", "BOTH", thick, .025, 3
    sp = cu.splines.new("POLY")
    sp.points.add(len(out) - 1)
    for p, o in zip(sp.points, out):
        p.co = (o[0], o[1], 0, 1)
    sp.use_cyclic_u = True
    cu.materials.append(mat)
    ob = link(bpy.data.objects.new(name, cu))
    ob.rotation_euler, ob.location = (math.pi / 2, 0, 0), (0, y, 0)
    return ob


# ---------------------------------------------------------------- materials
def _mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]


def _bump(N, L, b, layers, coord="Object"):
    """layers: [(scale, strength)]"""
    tc = N.new("ShaderNodeTexCoord")
    prev = None
    for sc, st in layers:
        no = N.new("ShaderNodeTexNoise")
        no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = sc, 4
        L.new(tc.outputs[coord], no.inputs["Vector"])
        bu = N.new("ShaderNodeBump")
        bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = st, .04
        L.new(no.outputs["Fac"], bu.inputs["Height"])
        if prev:
            L.new(prev.outputs["Normal"], bu.inputs["Normal"])
        prev = bu
    if prev:
        L.new(prev.outputs["Normal"], b.inputs["Normal"])
        L.new(prev.outputs["Normal"], b.inputs["Coat Normal"])


def plastic(name, col="main", rough=None, sss=None, coat=None, metal=0.0, bump=(), emit=0.0, sss_scale=.12, vary=0.0):
    """The most useful material. Leave rough / sss / coat empty to use the finish from style.json."""
    m, N, L, b = _mat(name)
    c = lin(col)
    rough = MATERIAL["roughness"] if rough is None else rough
    sss = MATERIAL["sss"] if sss is None else sss
    coat = MATERIAL["coat"] if coat is None else coat
    I = b.inputs
    I["Base Color"].default_value = c
    I["Roughness"].default_value, I["Metallic"].default_value = rough, metal
    I["Coat Weight"].default_value, I["Coat Roughness"].default_value = coat, .06
    I["Subsurface Weight"].default_value, I["Subsurface Scale"].default_value = sss, sss_scale
    I["Subsurface Radius"].default_value = (1, .35, .3)
    if emit:
        I["Emission Color"].default_value, I["Emission Strength"].default_value = c, emit
    if vary:
        no = N.new("ShaderNodeTexNoise")
        no.inputs["Scale"].default_value = 2.2
        mx = N.new("ShaderNodeHueSaturation")
        mr = N.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 1 - vary, 1 + vary
        L.new(no.outputs["Fac"], mr.inputs["Value"])
        L.new(mr.outputs["Result"], mx.inputs["Value"])
        mx.inputs["Color"].default_value = c
        L.new(mx.outputs["Color"], I["Base Color"])
    _bump(N, L, b, bump)
    return m


def metal(name, col="#D9DEE4", rough=.22, bump=()):
    return plastic(name, col, rough=rough, metal=1, coat=0, sss=0, bump=bump)


def soft(name, col="main", bump=((7, .25), (38, .12))):
    """Soft and slightly translucent: gum, jelly, skin-like surfaces, sweets. Shine follows style.json."""
    return plastic(name, col, rough=max(.3, MATERIAL["roughness"]), sss=.35, coat=min(1, MATERIAL["coat"] * 1.3), bump=bump, sss_scale=.15, vary=.12)


def clay(name, col="main"):
    """Matte clay look with faint finger marks."""
    return plastic(name, col, rough=.75, sss=.08, coat=0, bump=[(3, .18), (16, .10)])


def neon(name, col, power=2.5):
    return plastic(name, col, rough=.3, coat=.5, emit=power)


def juice(name, col, emit=.16, trans=.4, deep=None):
    """A bright coloured liquid that never turns black."""
    m = plastic(name, col, rough=.07, sss=.5, coat=1, emit=emit, sss_scale=.4, bump=[(3.5, .12)])
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Transmission Weight"].default_value = trans
    if deep:
        ge, sp, mr, mx = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeMapRange"), N.new("ShaderNodeMix")
        mr.interpolation_type = "SMOOTHSTEP"
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = deep[1], deep[2]
        mx.data_type = "RGBA"
        mx.inputs[6].default_value, mx.inputs[7].default_value = lin(deep[0]), lin(col)
        L.new(ge.outputs["Position"], sp.inputs[0])
        L.new(sp.outputs["Z"], mr.inputs["Value"])
        L.new(mr.outputs[0], mx.inputs[0])
        L.new(mx.outputs[2], b.inputs["Base Color"])
        L.new(mx.outputs[2], b.inputs["Emission Color"])
    return m


def bubble_mat(name="bubble", col="#F4FFFF", rim=1.0):
    """A bubble or drop: clear in the middle, white at the rim."""
    m, N, L, b = _mat(name)
    tr, em, gl, m1, m2, lw = (N.new("ShaderNode" + k) for k in ("BsdfTransparent", "Emission", "BsdfAnisotropic", "MixShader", "MixShader", "LayerWeight"))
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = lin(col), rim
    gl.inputs["Roughness"].default_value = .05
    lw.inputs["Blend"].default_value = .32
    L.new(lw.outputs["Facing"], m1.inputs["Fac"])
    L.new(tr.outputs[0], m1.inputs[1])
    L.new(em.outputs[0], m1.inputs[2])
    m2.inputs["Fac"].default_value = .12
    L.new(m1.outputs[0], m2.inputs[1])
    L.new(gl.outputs[0], m2.inputs[2])
    L.new(m2.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def glass(name, col="#FFFFFF", rough=.0, ior=1.33, density=0.0, bump=(), clear=0.0, glow=0.0):
    """clear: how much you see straight through (0..1), so things inside stay visible.
    glow: a faint colour of its own. Use .1-.3 if water looks muddy against a coloured background."""
    m, N, L, b = _mat(name)
    b.inputs["Base Color"].default_value = lin(col)
    b.inputs["Transmission Weight"].default_value = 1
    b.inputs["Roughness"].default_value, b.inputs["IOR"].default_value = rough, ior
    b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = lin(col), glow
    _bump(N, L, b, bump)
    out = N["Material Output"]
    if clear:
        tr, mx = N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeMixShader")
        tr.inputs["Color"].default_value = lin(col)
        mx.inputs["Fac"].default_value = clear
        L.new(b.outputs[0], mx.inputs[1])
        L.new(tr.outputs[0], mx.inputs[2])
        L.new(mx.outputs[0], out.inputs["Surface"])
    if density:
        ab = N.new("ShaderNodeVolumeAbsorption")
        ab.inputs["Color"].default_value, ab.inputs["Density"].default_value = lin(col), density
        L.new(ab.outputs[0], out.inputs["Volume"])
    return m


def thin_glass(name="thinglass"):
    """Thin glass: only the edges and reflections show."""
    m, N, L, b = _mat(name)
    tr, gl, mx, fr = (N.new("ShaderNode" + k) for k in ("BsdfTransparent", "BsdfAnisotropic", "MixShader", "LayerWeight"))
    gl.inputs["Roughness"].default_value = .02
    # "Facing", not "Fresnel": on inner faces Fresnel becomes a full mirror and turns the glass black
    fr.inputs["Blend"].default_value = .22
    L.new(fr.outputs["Facing"], mx.inputs["Fac"])
    L.new(tr.outputs[0], mx.inputs[1])
    L.new(gl.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["Material Output"].inputs["Surface"])
    return m


# ---- layered cut surface (organ, fruit, soil, cable): change the ramp for anything else
FLESH = [(0, "#E9636F"), (.12, "#F27F86"), (.24, "#FFD9C9"), (.40, "#FFC2B0"), (.48, "#D8404C"), (.80, "#C22F3E"), (.90, "#F08A84"), (1, "#E0606A")]


def flesh(name="flesh", ramp=None, veins=.38, bump=((5, .35), (22, .22)), sss=.18, red=0.0):
    """'layer' attribute: 0 = inner layer, 1 = outer. The layers show on the cut surface."""
    m, N, L, b = _mat(name)
    at = N.new("ShaderNodeAttribute")
    at.attribute_name = "layer"
    tc = N.new("ShaderNodeTexCoord")
    no = N.new("ShaderNodeTexNoise")
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 6, 5
    L.new(tc.outputs["Object"], no.inputs["Vector"])
    ad = N.new("ShaderNodeMath")
    ad.operation = "MULTIPLY_ADD"
    ad.inputs[1].default_value = .10
    L.new(no.outputs["Fac"], ad.inputs[0])
    sb = N.new("ShaderNodeMath")
    sb.operation = "SUBTRACT"
    sb.inputs[1].default_value = .05
    L.new(at.outputs["Fac"], sb.inputs[0])
    L.new(sb.outputs[0], ad.inputs[2])
    rp = N.new("ShaderNodeValToRGB")
    R = ramp or FLESH
    el = rp.color_ramp.elements
    while len(el) < len(R):
        el.new(.5)
    for e, (p, c) in zip(el, R):
        e.position, e.color = p, lin(c)
    L.new(ad.outputs[0], rp.inputs[0])
    col = rp.outputs[0]

    def mix(fac, a, color, mode="MIX"):
        x = N.new("ShaderNodeMix")
        x.data_type, x.blend_type = "RGBA", mode
        if hasattr(fac, "links"):
            L.new(fac, x.inputs[0])
        else:
            x.inputs[0].default_value = fac
        L.new(a, x.inputs[6])
        x.inputs[7].default_value = lin(color)
        return x.outputs[2]

    if veins:
        vo = N.new("ShaderNodeTexVoronoi")
        vo.feature = "DISTANCE_TO_EDGE"
        vo.inputs["Scale"].default_value = 2.6
        dn = N.new("ShaderNodeTexNoise")
        dn.inputs["Scale"].default_value = 3
        vm = N.new("ShaderNodeVectorMath")
        vm.operation = "MULTIPLY_ADD"
        vm.inputs[1].default_value = (.55,) * 3
        L.new(tc.outputs["Object"], dn.inputs["Vector"])
        L.new(dn.outputs["Color"], vm.inputs[0])
        L.new(tc.outputs["Object"], vm.inputs[2])
        L.new(vm.outputs[0], vo.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange")
        mr.interpolation_type = "SMOOTHSTEP"
        mr.inputs["From Max"].default_value = .075
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = veins, 0
        L.new(vo.outputs["Distance"], mr.inputs["Value"])
        col = mix(mr.outputs["Result"], col, "#B3203A")
    if red:
        ra = N.new("ShaderNodeAttribute")
        ra.attribute_name = "hot"
        col = mix(ra.outputs["Fac"], col, "#F01420")
        ml = N.new("ShaderNodeMath")
        ml.operation = "MULTIPLY"
        ml.inputs[1].default_value = red
        L.new(ra.outputs["Fac"], ml.inputs[0])
        b.inputs["Emission Color"].default_value = lin("#FF1A20")
        L.new(ml.outputs[0], b.inputs["Emission Strength"])
    L.new(col, b.inputs["Base Color"])
    I = b.inputs
    I["Roughness"].default_value = .34
    I["Coat Weight"].default_value, I["Coat Roughness"].default_value = 1, .07
    I["Subsurface Weight"].default_value, I["Subsurface Scale"].default_value = sss, .1
    I["Subsurface Radius"].default_value = (1, .3, .25)
    _bump(N, L, b, bump)
    return m


def _wood(N, L, b, tc, a, c):
    """Wood: long grain + plank joints. No downloaded photo."""
    mp, no, wv, br = (N.new("ShaderNode" + k) for k in ("Mapping", "TexNoise", "TexWave", "TexBrick"))
    mp.inputs["Scale"].default_value = (.5, 5, 1)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Distortion"].default_value = 1.6, 8, 1.4
    L.new(mp.outputs[0], no.inputs["Vector"])
    rp = N.new("ShaderNodeValToRGB")
    e = rp.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = .32, a, .68, c
    L.new(no.outputs["Fac"], rp.inputs[0])
    br.inputs["Scale"].default_value, br.inputs["Mortar Size"].default_value, br.inputs["Mortar Smooth"].default_value = .8, .006, .4
    br.inputs["Brick Width"].default_value, br.inputs["Row Height"].default_value = 4, .8
    br.inputs["Color1"].default_value, br.inputs["Color2"].default_value, br.inputs["Mortar"].default_value = (1, 1, 1, 1), (.88, .88, .88, 1), (.35, .35, .35, 1)
    L.new(tc.outputs["Object"], br.inputs["Vector"])
    mx = N.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    mx.inputs[0].default_value = 1
    L.new(rp.outputs[0], mx.inputs[6])
    L.new(br.outputs["Color"], mx.inputs[7])
    L.new(mx.outputs[2], b.inputs["Base Color"])
    bu = N.new("ShaderNodeBump")
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .25, .03
    L.new(no.outputs["Fac"], bu.inputs["Height"])
    L.new(bu.outputs[0], b.inputs["Normal"])
    N.remove(wv)


def floor(z=0.0, kind=None, fade=(3, 9)):
    """A floor/table that fades into the background far away, so there is no horizon line.
    kind: 'smooth' | 'wood' | 'none' (empty = style.json)"""
    F = STYLE["floor"]
    kind = kind or F["kind"]
    if kind == "none":
        return None
    m, N, L, b = _mat("floor")
    tc = N.new("ShaderNodeTexCoord")
    a, c = lin(F["color_a"]), lin(F["color_b"])
    if kind == "wood":
        _wood(N, L, b, tc, a, c)
    else:
        no, mx = N.new("ShaderNodeTexNoise"), N.new("ShaderNodeMix")
        no.inputs["Scale"].default_value = .6
        mx.data_type = "RGBA"
        mx.inputs[6].default_value, mx.inputs[7].default_value = a, c
        L.new(tc.outputs["Object"], no.inputs["Vector"])
        L.new(no.outputs["Fac"], mx.inputs[0])
        L.new(mx.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = F["roughness"]
    b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = .4, .15
    ln, fd, tr, mx = (N.new("ShaderNode" + k) for k in ("VectorMath", "MapRange", "BsdfTransparent", "MixShader"))
    ln.operation, fd.interpolation_type = "LENGTH", "SMOOTHSTEP"
    fd.inputs["From Min"].default_value, fd.inputs["From Max"].default_value = fade
    L.new(tc.outputs["Object"], ln.inputs[0])
    L.new(ln.outputs["Value"], fd.inputs["Value"])
    L.new(fd.outputs[0], mx.inputs[0])
    L.new(b.outputs[0], mx.inputs[1])
    L.new(tr.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["Material Output"].inputs["Surface"])
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, z))
    ob = bpy.context.object
    ob.data.materials.append(m)
    return ob


# ---------------------------------------------------------------- scene, light, camera
def pick_device():
    """The fastest GPU, otherwise the CPU. Returns (type, [names])."""
    p = bpy.context.preferences.addons["cycles"].preferences
    want = os.environ.get("REEL_DEVICE", "").upper()        # REEL_DEVICE=CPU forces it
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        if want and want != kind:
            continue
        try:
            p.compute_device_type = kind
            p.get_devices()
        except Exception:                                   # this Blender does not have that type
            continue
        d = [x for x in p.devices if x.type == kind]
        if d:
            for x in p.devices:
                x.use = x.type == kind
            return kind, [x.name for x in d]
    return "CPU", ["CPU"]


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    kind, _ = pick_device()
    c = s.cycles
    c.device, c.use_denoising, c.denoiser = "CPU" if kind == "CPU" else "GPU", True, "OPENIMAGEDENOISE"
    c.denoising_use_gpu = kind != "CPU"
    c.max_bounces, c.transmission_bounces, c.transparent_max_bounces, c.glossy_bounces = 10, 10, 16, 4
    c.sample_clamp_indirect = 6
    c.caustics_reflective = c.caustics_refractive = False
    s.render.resolution_x, s.render.resolution_y = 1080, 1920
    s.render.use_stamp = False
    s.view_settings.view_transform = STYLE["render"]["view"]
    s.view_settings.exposure = STYLE["render"]["exposure"]
    return s


def world(center=None, glow=None, mid=None, edge=None, size=None, hdri=None, rot=0.0):
    """The camera sees the style's gradient (glow in the middle); light and reflections come from the HDRI."""
    B = STYLE["background"]
    center, glow, mid, edge, size = center or B["center"], glow or B["glow"], mid or B["mid"], edge or B["edge"], size or B["size"]
    hdri = STYLE["light"]["hdri"] if hdri is None else hdri
    w = bpy.data.worlds.new("world")
    bpy.context.scene.world = w
    w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    N.clear()
    out, mx, b1, b2, lp, tc = (N.new("ShaderNode" + k) for k in ("OutputWorld", "MixShader", "Background", "Background", "LightPath", "TexCoord"))
    env, mp = N.new("ShaderNodeTexEnvironment"), N.new("ShaderNodeMapping")
    env.image = bpy.data.images.load(str(SKILL / "assets" / "studio.hdr"), check_existing=True)
    mp.inputs["Rotation"].default_value = (0, 0, rot)
    L.new(tc.outputs["Generated"], mp.inputs[0])
    L.new(mp.outputs[0], env.inputs[0])
    L.new(env.outputs[0], b1.inputs[0])
    b1.inputs[1].default_value = hdri
    sb, sc, ln, rp = N.new("ShaderNodeVectorMath"), N.new("ShaderNodeVectorMath"), N.new("ShaderNodeVectorMath"), N.new("ShaderNodeValToRGB")
    sb.operation, sc.operation, ln.operation = "SUBTRACT", "MULTIPLY", "LENGTH"
    sb.inputs[1].default_value = (*center, 0)
    sc.inputs[1].default_value = (1, 1.6, 0)
    L.new(tc.outputs["Window"], sb.inputs[0])
    L.new(sb.outputs[0], sc.inputs[0])
    L.new(sc.outputs[0], ln.inputs[0])
    L.new(ln.outputs["Value"], rp.inputs[0])
    e = rp.color_ramp.elements
    rp.color_ramp.interpolation = "EASE"
    e.new(.5)
    for q, (p, c) in zip(e, ((0, glow), (size * .55, mid), (size * 1.35, edge))):
        q.position, q.color = min(p, 1), lin(c)
    L.new(rp.outputs[0], b2.inputs[0])
    mm = N.new("ShaderNodeMath")
    mm.operation = "MAXIMUM"
    L.new(lp.outputs["Is Camera Ray"], mm.inputs[0])
    L.new(lp.outputs["Is Transmission Ray"], mm.inputs[1])
    L.new(mm.outputs[0], mx.inputs[0])
    L.new(b1.outputs[0], mx.inputs[1])
    L.new(b2.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs[0])


def aim(ob, target):
    ob.rotation_euler = (Vector(target) - Vector(ob.location)).to_track_quat("-Z", "Y").to_euler()


def area(loc, target, size, power, col="#FFFFFF"):
    d = bpy.data.lights.new("area", "AREA")
    d.shape, d.size, d.energy, d.color = "DISK", size, power, lin(col)[:3]
    ob = link(bpy.data.objects.new("area", d))
    ob.location = loc
    aim(ob, target)
    ob.visible_camera = False
    return ob


def lights(c=(0, 0, 0), s=1.0, key=None, rim=None, fill=None):
    """Large soft key, rim from behind, faint coloured fill. c: centre of the subject, s: its size (1 = ~2 units)."""
    G = STYLE["light"]
    key, rim, fill = (G[k] if v is None else v for k, v in (("key", key), ("rim", rim), ("fill", fill)))
    c, k = Vector(c), s * s
    x = -1 if G["key_side"] == "left" else 1
    area(c + Vector((3.2 * x, -4.2, 4.5)) * s, c, G["key_size"] * s, key * k, G["key_color"])
    area(c + Vector((-3.6 * x, 3.0, 2.6)) * s, c, 1.8 * s, rim * k, G["rim_color"])
    low = area(c + Vector((3.4 * x, 2.8, .6)) * s, c, 1.6 * s, rim * .5 * k, G["rim_color"])
    low.visible_glossy = False          # a low light makes a white blob on a glossy floor
    area(c + Vector((-3.8 * x, -3.6, -.6)) * s, c, 3.0 * s, fill * k, G["fill_color"])


MOVE = None   # render.py puts pose(k) here: k = frames before/after this one


def camera(loc, target, lens=None, fstop=None, focus=None, roll=0.0):
    """empty lens / fstop = style.json. focus: the point to keep sharp."""
    lens, fstop = lens or STYLE["camera"]["lens"], fstop or STYLE["camera"]["fstop"]
    d = bpy.data.cameras.new("cam")
    d.clip_start = .01
    ob = link(bpy.data.objects.new("cam", d))
    loc, target = Vector(loc), Vector(target)

    def pose(m):
        ob.location = target + Matrix.Rotation(m["orbit"], 3, "Z") @ (loc - target) * m["push"]
        aim(ob, target)
        if roll:
            ob.rotation_euler.rotate_axis("Z", roll)
        f = Vector(focus if focus is not None else target)
        d.dof.focus_distance = (f - ob.location).dot(ob.rotation_euler.to_matrix() @ Vector((0, 0, -1)))
        ob.rotation_euler.rotate_axis("Y", m["panx"])
        ob.rotation_euler.rotate_axis("X", m["pany"])
        d.lens = lens * m["zoom"]

    d.dof.use_dof, d.dof.aperture_fstop = True, fstop
    s = bpy.context.scene
    s.camera = ob
    still = dict(orbit=0, push=1, panx=0, pany=0, zoom=1)
    if MOVE and MOVE(0)["fast"]:
        # whip/zoom transition: real camera motion blur
        s.render.use_motion_blur, s.render.motion_blur_shutter = True, .6
        for k in (-1, 1, 0):
            pose(MOVE(k))
            ob.keyframe_insert("location", frame=1 + k)
            ob.keyframe_insert("rotation_euler", frame=1 + k)
            d.keyframe_insert("lens", frame=1 + k)
        s.frame_set(1)
    else:
        pose(MOVE(0) if MOVE else still)
    return ob
