"""Namoona: 'barf kyon tairti hai' ki cheezein."""
from kit import *


def barf(size=1.0, name="barf"):
    """Barf ka tukda: gol kinare, halki lehar wali satah, andar dhundhla safed beech aur hawa ke bulbule."""
    F = Field((-.72,) * 3, (.72,) * 3, .022)
    q = [np.abs(a) - .40 for a in (F.X, F.Y, F.Z)]
    out = np.sqrt(sum(np.maximum(a, 0) ** 2 for a in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - .13
    bahar = F.mesh(out + .035 * F.noise(2.2, 4), name, glass("barf", "ice", rough=.03, ior=1.31, clear=.30))
    andar = lump(name + "_andar", .20, plastic("dhund", "#FFFFFF", rough=.6, coat=0, sss=0, emit=.75), seed=5, sub=5, crease=.5)
    rng = np.random.default_rng(2)
    b = [ico("bulbula", .02 + .022 * rng.random(), bubble_mat(), rng.uniform(-.40, .40, 3), sub=3) for _ in range(16)]
    return group([bahar, andar, *b], scale=size)


def gilaas(level=1.25):
    """Khula gilaas (upar se andar jhaank sakte hain) aur usme paani."""
    k = thin_glass("kaanch")
    g = lathe("gilaas", [(0, 0), (1.12, 0), (1.2, .06), (1.32, 2.5), (1.29, 2.54), (1.25, 2.5), (1.13, .16), (0, .14)], k)
    r = 1.13 + .12 * (level - .16) / 2.34
    paani = lathe("paani", [(0, .15), (1.11, .16), (r - .01, level - .03), (r - .03, level), (0, level)], glass("paani", "#7FD6FA", rough=0, ior=1.33, clear=.45, glow=.28))
    return group([g, paani])


def kan(r=.2, name="kan"):
    """Paani ka kan: ek bada (oxygen), do chhote (hydrogen)."""
    a = ico(name, r, plastic("oxygen", "main"), sub=4)
    h = plastic("hydrogen", "light")
    b = [ico(name + "_h", r * .58, h, (r * 1.02 * math.cos(q), 0, r * 1.02 * math.sin(q)), sub=4) for q in (math.radians(38), math.radians(142))]
    return group([a, *b])


def machhli(wag=0.0, col="main"):
    """Machhli: +X ki taraf munh. wag: poonch kitni mudi (radian)."""
    F = Field((-1.15, -.55, -.62), (.85, .55, .62), .02)
    x, y, z = F.X, F.Y, F.Z
    y = y - np.sin(wag) * .55 * np.clip((.15 - x) / 1.2, 0, 1) ** 2          # poonch ki taraf zyada mudti hai
    e = lambda c, s: (np.sqrt(sum(((a - k) / m) ** 2 for a, k, m in zip((x, y, z), c, s))) - 1) * min(s)
    def pankh(cx, cz, ax, az, a):                  # patla, tirchha pankh
        c, s = math.cos(a), math.sin(a)
        u, v = (x - cx) * c + (z - cz) * s, -(x - cx) * s + (z - cz) * c
        return (np.sqrt((u / ax) ** 2 + (y / .05) ** 2 + (v / az) ** 2) - 1) * .05

    body = smin(e((.12, 0, 0), (.62, .24, .33)), e((-.40, 0, 0), (.34, .09, .11)), .08)
    tail = np.minimum(pankh(-.88, .20, .27, .11, -.85), pankh(-.88, -.20, .27, .11, .85))
    fins = np.minimum(pankh(-.02, .34, .30, .13, -.35), pankh(-.02, -.32, .20, .10, .5))
    d = smin(smin(body, tail, .03), fins, .03)
    b = F.mesh(d, "machhli", soft("machhli", col, bump=((14, .25),)))
    side = F.mesh(smax(d - .012, np.minimum(np.abs(F.X - .30) - .055, np.abs(F.X + .12) - .05), .02), "dhari", plastic("dhari", "light"))
    o = [b, side]
    for s in (-1, 1):
        o += [ico("aankh", .095, plastic("aankh", "#FFFFFF", rough=.1), (.50, .185 * s, .08), sub=3), ico("putli", .055, plastic("putli", "#10151F", rough=.05), (.545, .245 * s, .085), sub=3)]
    return group(o)


def tarazu(tilt=0.0):
    """Tarazu: tilt > 0 = baayan palda upar. Deta hai (cheez, baayan palda, daayan palda)."""
    m, g = plastic("lakdi", "dark"), metal("dhaatu", "accent", rough=.25)
    base = lathe("base", [(0, 0), (.62, 0), (.66, .05), (.60, .13), (.16, .22), (.10, .4), (.09, 1.75), (0, 1.8)], m)
    c = np.array((0, 0, 1.75))
    d = np.array((math.cos(tilt), 0, -math.sin(tilt)))
    L, R = c - d * 1.15, c + d * 1.15
    o = [base, tube("dandi", [L, c, R], .06, g), ico("jod", .14, g, c, sub=4)]
    for p in (L, R):
        o.append(tube("taar", [p, p - (0, 0, .28)], .02, g))
        o.append(lathe("palda", [(0, 0), (.5, .02), (.60, .10), (.57, .11), (.48, .05), (0, .04)], g, p - (0, 0, .40)))
    return group(o), L - (0, 0, .34), R - (0, 0, .34)


OBJECTS = {"barf": barf, "gilaas": gilaas, "kan": kan, "machhli": machhli, "tarazu": lambda: tarazu(.18)}
