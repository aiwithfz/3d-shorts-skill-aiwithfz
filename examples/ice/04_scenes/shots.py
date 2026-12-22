"""Sample: 4 shots. Each shot_XX(t, s) builds the whole scene for that moment. t = 0..1, s = seconds."""
from kit import *
from objects import *

HIT, LEVEL = .42, 1.45            # when the ice hits the water, the water level


def ice_z(s):
    """Fall, dip under, then settle while floating."""
    if s < HIT:
        return LEVEL + 9 * (HIT ** 2 - s ** 2) / 1.0
    u = s - HIT
    return LEVEL - .06 - .62 * math.exp(-2.6 * u) * math.sin(7.5 * u) + .02 * math.sin(3 * s)


@lru_cache(None)
def drops():
    r = np.random.default_rng(4)
    q, n = r.uniform(0, 2 * PI, 26), 26
    return np.c_[q, r.uniform(.5, 1.5, n), r.uniform(2.6, 5.2, n), r.uniform(.025, .07, n)]


def shot_01(t, s):
    world()
    floor(0)
    lights((0, 0, 1.3), 1.2)
    tumbler(LEVEL)
    b = ice(1.0)
    b.location = (0, 0, ice_z(s))
    b.rotation_euler = (.25 + .5 * math.exp(-1.5 * s), .18 * math.sin(2.2 * s), .6 + .5 * s)
    u = s - HIT
    if 0 < u < 1.2:
        m = juice("drop", "#9FE0FA", trans=.5)
        for q, v, w, r in drops():
            z = LEVEL + w * u - 4.9 * u * u
            if z > LEVEL - .1:
                ico("drop", r, m, (math.cos(q) * (.5 + v * u), math.sin(q) * (.5 + v * u), z), sub=3)
    camera((0, -7.4, 3.6), (0, 0, 1.35), lens=52, focus=(0, -.5, LEVEL))


@lru_cache(None)
def lattice():
    """The hexagonal lattice of ice (far apart) and the same molecules in water (close together)."""
    a, P = .92, []
    for i in range(-3, 4):
        for j in range(-3, 4):
            c = np.array((a * math.sqrt(3) * (i + j / 2), a * 1.5 * j))
            P += [c, c + (0, a)]
    P = np.array([p for p in P if abs(p[0]) < 1.75 and abs(p[1] - .2) < 2.3])
    friends = lambda p: sum(0 < np.hypot(*(p - q)) < a * 1.05 for q in P)
    P = np.array([p for p in P if friends(p) > 1])          # remove lone dangling molecules
    r = np.random.default_rng(1)
    J = [(i, j) for i in range(len(P)) for j in range(i) if np.hypot(*(P[i] - P[j])) < a * 1.05]
    return P, P * .54 + r.uniform(-.10, .10, P.shape), r.uniform(0, 2 * PI, (len(P), 4)), J


def shot_02(t, s):
    world()
    lights((0, 0, 0), 1.6)
    P, Q, ph, J = lattice()
    e = back((s - .55) / 1.0) if s > .55 else 0
    wobble = 1 - .8 * ease((s - .5) / .8)
    X = Q + (P - Q) * e + wobble * .07 * np.sin(6 * s + ph[:, :2])
    nm = molecule(.23)
    for i, (x, z) in enumerate(X):
        rot = (0, ph[i, 2] * (1 - ease(e)) + .5 * wobble * math.sin(5 * s + ph[i, 3]) + (PI if i % 2 else 0) * ease(e), 0)
        c = [copy_of(o, o.location, mat=None) for o in nm.children]
        for o in c:
            o.parent = None
        group(c, (x, .12 * math.sin(2 * s + ph[i, 3]), z - .15), rot)
    for o in nm.children:
        o.hide_render = True
    k = ease((s - 1.1) / .5)
    if k > 0:
        m = plastic("joint", "ice", emit=.25)
        for i, j in J:
            a, b = (np.array((X[n][0], 0, X[n][1] - .15)) for n in (i, j))
            c = (a + b) / 2
            tube("joint", [c + (a - c) * k * .98, c, c + (b - c) * k * .98], .035, m, samples=12, seg=10)
    camera((0, -9, 1.0), (0, 0, -.1), lens=52)


def shot_03(t, s):
    world()
    floor(0)
    lights((0, 0, 1.4), 1.3)
    k = max(s - .30, 0)
    tilt = .30 * (1 - math.exp(-4 * k) * math.cos(8 * k)) + .012 * math.sin(4 * s)
    _, L, R = scales(tilt)
    b = ice(.62)
    b.location = L + (0, 0, .36)
    b.rotation_euler = (0, 0, .5)
    p = cube("water", .62, juice("water", "second", emit=.12, trans=.35), R + (0, 0, .36), .16, (0, 0, -.3))
    tx = text3d("LIGHT", .92, plastic("label", "second"), (0, .2, 3.15))
    tx.scale = (pop(s, .62, .5),) * 3
    camera((0, -8.4, 2.5), (0, 0, 1.75), lens=50)


def shot_04(t, s):
    world(center=(.5, .45), glow="#D9FAFF", mid="#58C6EA", edge="#1477B8")
    lights((0, 0, 0), 1.7, fill=90)
    # the frozen layer on top, cut open towards the camera
    F = Field((-4, -.6, 1.15), (4, 4, 2.4), .05)
    n = F.noise(1.1, 3)
    slab = np.maximum(np.maximum(1.45 + .10 * n - F.Z, F.Z - 2.05), -.35 + .05 * n - F.Y)
    F.mesh(slab, "sheet", plastic("sheet", "#BFEBFB", rough=.12, sss=.5, coat=1, emit=.10, bump=[(4, .2)]))
    snow = np.maximum(np.maximum(2.03 - F.Z, F.Z - 2.20 - .08 * n), -.42 + .06 * n - F.Y)
    F.mesh(snow, "snow", plastic("snow", "#FFFFFF", rough=.8, sss=.3, coat=0, emit=.10))
    # lake bed and grass
    G = Field((-4, -1.4, -3.4), (4, 4, -1.7), .05)
    G.mesh(G.Z + 2.35 - .16 * G.noise(.8, 6), "bed", clay("sand", "#E9C08A"))
    g = soft("grass", "#2FBF71")
    for i, (x, y, h) in enumerate(((-1.5, .3, 1.1), (-1.25, .7, .8), (1.35, .2, 1.3), (1.6, .8, .9), (1.12, .6, .7))):
        w = lambda q: .20 * q * math.sin(2.2 * s + i + 2 * q)
        tube("grass", [(x + w(q), y, -2.45 + h * q) for q in (0, .33, .66, 1)], [.07, .06, .045, .015], g, samples=40)
    for i, (x0, y, z, v, k, col) in enumerate(((-1.7, 0, -.05, .62, 1.0, "main"), (1.9, 1.3, .75, -.42, .72, "accent"), (-2.0, 1.0, -1.2, .50, .62, "accent"))):
        f = fish(.55 * math.sin(9 * s + i * 2), col)
        f.location = (x0 + v * s, y, z + .06 * math.sin(3 * s + i))
        f.rotation_euler = (0, 0, (0 if v > 0 else PI) + .10 * math.sin(9 * s + i * 2 + 1))
        f.scale = (k,) * 3
    r = np.random.default_rng(8)
    m = bubble_mat()
    for x, y, z, q, w in zip(r.uniform(-1.5, 1.5, 16), r.uniform(-.2, 1.5, 16), r.uniform(0, 3.4, 16), r.uniform(.03, .08, 16), r.uniform(.5, .9, 16)):
        ico("bubble", q, m, (x + .05 * math.sin(4 * s + z), y, -2.1 + (z + w * s) % 3.4), sub=3)
    camera((0, -9.2, .2), (0, 0, -.05), lens=50, focus=(0, 0, 0))


SHOTS = {1: shot_01, 2: shot_02, 3: shot_03, 4: shot_04}
