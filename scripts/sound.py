"""Sound effects made in code. Nothing is downloaded, so there are no copyright worries.

A list in 04_scenes/sfx.json:
  {"sound": "pop", "shot": 2, "sec": 0.4, "db": -14}
  {"sound": "thump", "word": 7, "db": -12}                      word = which word of the script (from 1)
  {"sound": "click", "shot": 1, "sec": 0, "db": -26, "repeat": [8, 0.15]}
  {"sound": "squish", "shot": 3, "sec": 1, "db": -18, "pan": -0.4, "args": {"d": 0.5, "f": 90}}
db: peak level in dBFS. pan: -1 left, 1 right. Whooshes on cuts are added automatically.
"""
import numpy as np

SR = 48000
rng = np.random.default_rng(7)


def tt(d):
    return np.arange(int(d * SR)) / SR


def band(d, f0, f1, q=.5):
    """Noise whose frequency moves from f0 to f1 (wind, water)."""
    n, H = int(d * SR), 1024
    out, win, fr = np.zeros(n + 4 * H), np.hanning(2 * H), np.fft.rfftfreq(2 * H, 1 / SR)
    for i in range(0, n + H, H):
        g = np.exp(-.5 * (np.log(np.maximum(fr, 1) / (f0 * (f1 / f0) ** min(i / n, 1))) / q) ** 2)
        out[i:i + 2 * H] += np.fft.irfft(np.fft.rfft(rng.normal(size=2 * H)) * g) * win
    return out[:n] / (np.abs(out[:n]).max() + 1e-9)


def sweep(f, d):
    f = np.broadcast_to(f, (int(d * SR),))
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def env(n, a=.004, r=None):
    t, d = np.arange(n) / SR, n / SR
    return np.minimum(1, t / a) * np.minimum(1, (d - t) / (r or d * .4)).clip(0)


def whoosh(d=.40, lo=420, hi=3000):
    x = np.r_[band(d * .55, lo, hi), band(d * .45, hi, lo * 1.3)]
    return x * np.interp(np.linspace(0, 1, len(x)), [0, .5, 1], [0, 1, 0]) ** 1.8


def pop(f=520, d=.11):
    t = tt(d)
    return sweep(f * (1 + 1.3 * np.exp(-t * 45)), d) * np.exp(-t * 38) * env(len(t), .002)


def squish(d=.28, f=150):
    t = tt(d)
    m = .5 + .5 * np.sin(2 * np.pi * (16 * t + 14 * t * t))
    return (band(d, 300, 1100, .7) * m + .8 * sweep(f * (1 + .6 * np.sin(2 * np.pi * 7 * t)), d)) * env(len(t), .015)


def thump(f=70, d=.35):
    t = tt(d)
    return (sweep(f * (1 + 1.4 * np.exp(-t * 30)), d) + .35 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 11) * env(len(t), .003)


def bubble(f=900, d=.07):
    t = tt(d)
    return sweep(f * (1 + 6 * t), d) * np.sin(np.pi * t / d) ** 1.5


def bubbles(d=1.2, n=14, lo=500, hi=1500):
    x = np.zeros(int(d * SR) + SR // 5)
    for q in rng.uniform(0, d, n):
        b = bubble(rng.uniform(lo, hi), rng.uniform(.04, .09)) * rng.uniform(.4, 1)
        x[int(q * SR):int(q * SR) + len(b)] += b
    return x


def click(f=2600, d=.05):
    t = tt(d)
    return (np.sin(2 * np.pi * f * t) + .6 * np.sin(2 * np.pi * f * 1.51 * t)) * np.exp(-t * 120)


def ding(f=1319, d=.6):
    t = tt(d)
    return sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t * (6 + 4 * k)) for k, a in ((1, 1), (2, .45), (3.01, .2)))


def splash(d=.95):
    s = band(d, 2600, 700, .9)
    t = np.arange(len(s)) / SR
    x = s * np.exp(-t * 4.5) * np.minimum(1, t / .006)
    b = thump(85, .4) * .7
    x[:len(b)] += b[:len(x)]
    return x


def crinkle(d=.5):
    """Foil, plastic, cracking ice."""
    x = np.zeros(int(d * SR))
    for _ in range(int(120 * d)):
        i = rng.integers(0, max(1, len(x) - 900))
        x[i:i + 800] += (rng.normal(size=800) * np.exp(-np.arange(800) / rng.uniform(40, 220)) * rng.uniform(.2, 1))[:len(x) - i]
    return np.diff(x, prepend=0) * np.linspace(1, .1, len(x))


def riser(d=1.6, f0=60, f1=240):
    t = tt(d)
    return sweep(f0 * (f1 / f0) ** (t / d), d) * (t / d) ** 1.5 * env(len(t), .05, .12)


def boing(d=.4, f=210):
    t = tt(d)
    return sweep(f * (1 + 1.6 * t / d) + 26 * np.sin(2 * np.pi * 21 * t), d) * np.exp(-t * 7) * env(len(t))


LIB = {f.__name__: f for f in (whoosh, pop, squish, thump, bubble, bubbles, click, ding, splash, crinkle, riser, boing)}


def track(events, plan, T, words):
    """The whole effects track (n, 2) and a list of the entries that were wrong."""
    fps, N = T["fps"], T["frames"]
    mix = np.zeros((int(N / fps * SR), 2))
    S = {int(k): (a / fps, b / fps) for k, (a, b) in T["shots"].items()}

    def put(x, at, db, pan=0.0):
        i = int(at * SR)
        x = np.asarray(x) / (np.abs(x).max() + 1e-9) * 10 ** (db / 20)
        if i < 0:
            x, i = x[-i:], 0
        x = x[:max(0, len(mix) - i)]
        mix[i:i + len(x), 0] += x * np.cos((pan + 1) * np.pi / 4) * 1.2
        mix[i:i + len(x), 1] += x * np.sin((pan + 1) * np.pi / 4) * 1.2

    for p in plan[:-1]:
        c = p.get("cut", "left")
        if c != "hard":            # the whoosh peaks exactly on the cut
            z = c in ("in", "out")
            put(whoosh(.40, 250 if z else 420, 1700 if z else 3000), S[int(p["id"])][1] - .20, -15)
    bad = []
    for e in events:
        try:
            at = words[e["word"] - 1]["start"] if "word" in e else S[int(e["shot"])][0] + e.get("sec", 0)
            n, gap = e.get("repeat", [1, 0])
            for k in range(n):
                put(LIB[e["sound"]](**e.get("args", {})), at + k * gap, e.get("db", -16), e.get("pan", 0))
        except (KeyError, IndexError, TypeError) as x:
            bad.append(f"{e} -> {type(x).__name__}: {x}")
    return mix, bad
