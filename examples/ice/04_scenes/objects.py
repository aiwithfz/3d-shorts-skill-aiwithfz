"""Sample: the objects for 'why ice floats'."""
from kit import *


def ice(size=1.0, name="ice"):
    """An ice cube: rounded edges, slightly wavy surface, a cloudy white core and trapped air bubbles."""
    F = Field((-.72,) * 3, (.72,) * 3, .022)
    q = [np.abs(a) - .40 for a in (F.X, F.Y, F.Z)]
    out = np.sqrt(sum(np.maximum(a, 0) ** 2 for a in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - .13
    outer = F.mesh(out + .035 * F.noise(2.2, 4), name, glass("ice", "ice", rough=.03, ior=1.31, clear=.30))
    inner = lump(name + "_inner", .20, plastic("mist", "#FFFFFF", rough=.6, coat=0, sss=0, emit=.75), seed=5, sub=5, crease=.5)
    rng = np.random.default_rng(2)
    b = [ico("bubble", .02 + .022 * rng.random(), bubble_mat(), rng.uniform(-.40, .40, 3), sub=3) for _ in range(16)]
    return group([outer, inner, *b], scale=size)


def tumbler(level=1.25):
    """An open glass (you can look in from above) with water in it."""
    k = thin_glass("tumbler_glass")
    g = lathe("tumbler", [(0, 0), (1.12, 0), (1.2, .06), (1.32, 2.5), (1.29, 2.54), (1.25, 2.5), (1.13, .16), (0, .14)], k)
    r = 1.13 + .12 * (level - .16) / 2.34
    water = lathe("water", [(0, .15), (1.11, .16), (r - .01, level - .03), (r - .03, level), (0, level)], glass("water", "#7FD6FA", rough=0, ior=1.33, clear=.45, glow=.28))
    return group([g, water])


def molecule(r=.2, name="molecule"):
    """A water molecule: one big ball (oxygen), two small ones (hydrogen)."""
    a = ico(name, r, plastic("oxygen", "main"), sub=4)
    h = plastic("hydrogen", "light")
    b = [ico(name + "_h", r * .58, h, (r * 1.02 * math.cos(q), 0, r * 1.02 * math.sin(q)), sub=4) for q in (math.radians(38), math.radians(142))]
    return group([a, *b])


def fish(wag=0.0, col="main"):
    """A fish facing +X. wag: how far the tail is bent (radians)."""
    F = Field((-1.15, -.55, -.62), (.85, .55, .62), .02)
    x, y, z = F.X, F.Y, F.Z
    y = y - np.sin(wag) * .55 * np.clip((.15 - x) / 1.2, 0, 1) ** 2          # bends more towards the tail
    e = lambda c, s: (np.sqrt(sum(((a - k) / m) ** 2 for a, k, m in zip((x, y, z), c, s))) - 1) * min(s)
    def fin(cx, cz, ax, az, a):                  # thin, slanted fin
        c, s = math.cos(a), math.sin(a)
        u, v = (x - cx) * c + (z - cz) * s, -(x - cx) * s + (z - cz) * c
        return (np.sqrt((u / ax) ** 2 + (y / .05) ** 2 + (v / az) ** 2) - 1) * .05

    body = smin(e((.12, 0, 0), (.62, .24, .33)), e((-.40, 0, 0), (.34, .09, .11)), .08)
    tail = np.minimum(fin(-.88, .20, .27, .11, -.85), fin(-.88, -.20, .27, .11, .85))
    fins = np.minimum(fin(-.02, .34, .30, .13, -.35), fin(-.02, -.32, .20, .10, .5))
    d = smin(smin(body, tail, .03), fins, .03)
    b = F.mesh(d, "fish", soft("fish", col, bump=((14, .25),)))
    side = F.mesh(smax(d - .012, np.minimum(np.abs(F.X - .30) - .055, np.abs(F.X + .12) - .05), .02), "stripe", plastic("stripe", "light"))
    o = [b, side]
    for s in (-1, 1):
        o += [ico("eye", .095, plastic("eye", "#FFFFFF", rough=.1), (.50, .185 * s, .08), sub=3), ico("pupil", .055, plastic("pupil", "#10151F", rough=.05), (.545, .245 * s, .085), sub=3)]
    return group(o)


def scales(tilt=0.0):
    """Balance scales: tilt > 0 = left pan up. Returns (object, left pan, right pan)."""
    m, g = plastic("stand", "dark"), metal("brass", "accent", rough=.25)
    base = lathe("base", [(0, 0), (.62, 0), (.66, .05), (.60, .13), (.16, .22), (.10, .4), (.09, 1.75), (0, 1.8)], m)
    c = np.array((0, 0, 1.75))
    d = np.array((math.cos(tilt), 0, -math.sin(tilt)))
    L, R = c - d * 1.15, c + d * 1.15
    o = [base, tube("beam", [L, c, R], .06, g), ico("joint", .14, g, c, sub=4)]
    for p in (L, R):
        o.append(tube("wire", [p, p - (0, 0, .28)], .02, g))
        o.append(lathe("dish", [(0, 0), (.5, .02), (.60, .10), (.57, .11), (.48, .05), (0, .04)], g, p - (0, 0, .40)))
    return group(o), L - (0, 0, .34), R - (0, 0, .34)


OBJECTS = {"ice": ice, "tumbler": tumbler, "molecule": molecule, "fish": fish, "scales": lambda: scales(.18)}
