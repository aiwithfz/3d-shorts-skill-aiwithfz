"""Reference photo/video ka look naapna, aur apne render se milana.

Yeh sirf woh naapta hai jo ginti mein aata hai: rang, roshni, contrast, blur, cut ki raftaar.
Shape aur material Claude khud frame dekh kar likhta hai (references/style-reading.md)."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from media import ff, info, small_frames
from tools import find_font

PIC, VID = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}, {".mp4", ".mov", ".webm", ".mkv", ".m4v", ".gif"}


def hexa(c):
    return "#%02X%02X%02X" % tuple(int(round(min(max(x, 0), 255))) for x in c)


def lab(c):
    c = np.asarray(c, float) / 255
    c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    x = c @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]]) / np.array([.9505, 1, 1.089])
    f = np.where(x > .008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def clusters(px, k=7, it=14):
    """k-means Lab mein. Deta hai [(rang rgb, hissa)], bada pehle."""
    rng = np.random.default_rng(3)
    px = px[rng.permutation(len(px))[:16000]]
    L = lab(px)
    C = [L[rng.integers(len(L))]]
    for _ in range(k - 1):
        d = np.min([((L - c) ** 2).sum(1) for c in C], 0)
        C.append(L[rng.choice(len(L), p=(d + 1e-6) / (d + 1e-6).sum())])
    C = np.array(C)
    for _ in range(it):
        g = ((L[:, None] - C[None]) ** 2).sum(2).argmin(1)
        C = np.array([L[g == i].mean(0) if (g == i).any() else C[i] for i in range(k)])
    r = [(np.median(px[g == i], 0), float((g == i).mean())) for i in range(k) if (g == i).any()]
    return sorted(r, key=lambda x: -x[1])


def measure(I):
    """I: (h, w, 3) 0..255. Kinare = background, beech = subject."""
    I = np.asarray(I, np.float32)
    h, w = I.shape[:2]
    Y = I @ (.2126, .7152, .0722) / 255
    e = max(2, w // 14)
    top = h // 2
    side = np.concatenate([I[:top, :e].reshape(-1, 3), I[:top, -e:].reshape(-1, 3), I[:e].reshape(-1, 3)])
    bg = np.median(side, 0)
    d = np.sqrt(((lab(I) - lab(bg)) ** 2).sum(2))
    near = d < 22                               # background jaisa
    yy, xx = np.mgrid[:h, :w]
    r = np.hypot((xx / w - .5) * 1.0, (yy / h - .45) * 1.6)
    ring = near & (r < .45)
    glow = np.median(I[ring], 0) if ring.sum() > h * w * .01 else bg
    sub = I[~near]
    mx, mn = I.max(2), I.min(2)
    g = np.abs(np.gradient(Y)[0]) + np.abs(np.gradient(Y)[1])
    return dict(edge=hexa(bg), glow=hexa(glow), bg_share=round(float(near.mean()), 2),
                brightness=round(float(Y.mean()), 3), contrast=round(float(np.percentile(Y, 95) - np.percentile(Y, 5)), 3),
                saturation=round(float(((mx - mn) / (mx + 1)).mean()), 3), highlights=round(float((Y > .93).mean()), 3),
                darks=round(float((Y < .08).mean()), 3), sharp_middle=round(float(g[h // 4:3 * h // 4, w // 4:3 * w // 4].mean() / (g.mean() + 1e-6)), 2),
                colours=[[hexa(c), round(s, 2)] for c, s in clusters(sub if len(sub) > 400 else I.reshape(-1, 3))])


def cuts(F, fps):
    """Rang ke histogram ke achanak badalne se cut. Tez camera move bhi gina jaa sakta hai."""
    H = np.array([np.histogramdd(f.reshape(-1, 3) / 256, bins=(6, 6, 6), range=((0, 1),) * 3)[0].ravel() for f in F[:, ::2, ::2]])
    H /= H.sum(1, keepdims=True)
    d = np.abs(np.diff(H, axis=0)).sum(1) / 2
    base = np.median(d)
    at = []
    for i in np.nonzero(d > max(.35, 6 * base))[0]:
        if not at or (i + 1) / fps - at[-1] > .3:
            at.append(round((i + 1) / fps, 2))
    return at


def fit(im, w, h):
    im = im.convert("RGB")
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def font(size):
    f = find_font("bold")[0]
    return ImageFont.truetype(f, size) if f else ImageFont.load_default(size)


def sheet(items, out, cols=6, w=270, h=480, pad=12, bar=62):
    """items: [(PIL image, naam)]. naam mein \\n ho to do line."""
    rows = -(-len(items) // cols)
    cols = min(cols, len(items))
    S = Image.new("RGB", (cols * (w + pad) + pad, rows * (h + bar + pad) + pad), "#15181E")
    d = ImageDraw.Draw(S)
    for i, (im, t) in enumerate(items):
        x, y = pad + i % cols * (w + pad), pad + i // cols * (h + bar + pad)
        S.paste(fit(im, w, h), (x, y))
        f = font(20)
        for k, l in enumerate(t.split("\n")):
            while f.getlength(l) > w - 4:          # lamba naam bagal wale par na chadhe
                l = l[:-2].rstrip() + "…"
            d.text((x + 2, y + h + 5 + 26 * k), l, font=f, fill="#8FD6E6" if k else "white")
    S.save(out)
    return out


def _suggest(ms):
    """Naap -> style.json ke shuruaati number. Aankh se jaanchna zaroori hai."""
    ms = [m for m in ms if m["bg_share"] >= .25] or ms          # macro frame mein background hota hi nahi
    med = lambda k: float(np.median([m[k] for m in ms]))
    rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)
    E = np.array([rgb(m["edge"]) for m in ms])
    # sabse aam background: har ek ka baaki sab se faasla, sabse chhota jeeta
    LE = lab(E)
    k = int(np.median(np.sqrt(((LE[:, None] - LE[None]) ** 2).sum(2)), 1).argmin())
    edge, glow = E[k], rgb(ms[k]["glow"])
    pool = {}
    for m in ms:
        for c, s in m["colours"]:
            c = rgb(c)
            sat = (c.max() - c.min()) / (c.max() + 1)
            if np.sqrt(((lab(c) - lab(edge)) ** 2).sum()) > 25:
                pool[tuple(c)] = s * (.15 + sat)
    main = []
    for c in sorted(pool, key=lambda c: -pool[c]):
        if all(np.sqrt(((lab(np.array(c)) - lab(np.array(o))) ** 2).sum()) > 28 for o in main):
            main.append(c)
        if len(main) == 3:
            break
    b, c = med("brightness"), med("contrast")
    st = {"background": {"glow": hexa(glow), "mid": hexa((glow + edge) / 2), "edge": hexa(edge)},
          "palette": {n: hexa(x) for n, x in zip(("main", "second", "accent"), main)},
          "light": {"key": round(260 * (1.25 if c > .62 else .85 if c < .4 else 1)), "fill": round(60 * (1.5 if c < .4 else .6 if c > .62 else 1)),
                    "hdri": .95 if b > .62 else .45 if b < .3 else .75},
          "material": {"roughness": .18 if med("highlights") > .04 else .3},
          "camera": {"fstop": 2.0 if med("sharp_middle") > 1.5 else 2.8 if med("sharp_middle") > 1.15 else 5.6}}
    return st


def small(f):
    im = Image.open(f).convert("RGB")
    im.thumbnail((320, 320))
    return np.asarray(im)


def from_frames(files):
    """Claude ke chune hue frames se style. Poori video ke ausat se behtar: har scene ka background alag hota hai."""
    return _suggest([measure(small(f)) for f in files])


def analyze(P, every=None):
    src = sorted(f for f in (P / "01_reference").iterdir() if f.suffix.lower() in PIC | VID)
    if not src:
        raise SystemExit("01_reference khaali hai. Reference nahi hai to yeh step chhod do aur style.json khud bharo.")
    A = P / "01_reference" / "analysis"
    A.mkdir(exist_ok=True)
    out, ms = {}, []
    for n, f in enumerate(src, 1):
        items = []
        if f.suffix.lower() in VID:
            v = info(f)
            F = small_frames(f, 10)
            c = cuts(F, 10)
            step = every or max(v["sec"] / 24, .5)
            D = A / f"ref{n:02d}"
            D.mkdir(exist_ok=True)
            for old in D.glob("*.jpg"):
                old.unlink()
            ff("-i", str(f.resolve()), "-vf", f"fps=1/{step:.4f},scale='min(720,iw)':-2", "-q:v", "3", "%03d.jpg", cwd=D)
            items = [(Image.open(p), f"{i * step:.1f}s") for i, p in enumerate(sorted(D.glob("*.jpg")))]
            move = np.abs(np.diff(F, axis=0)).mean((1, 2, 3))
            rec = dict(kind="video", **{k: v[k] for k in ("w", "h", "fps")}, sec=round(v["sec"], 1), cuts=c, avg_shot=round(v["sec"] / (len(c) + 1), 2),
                       motion=round(float(np.median(move)), 2), fast_moves=round(float((move > 4 * np.median(move) + 2).mean()), 2))
        else:
            im = Image.open(f)
            items = [(im, f"ref {n}")]
            rec = dict(kind="photo", w=im.width, h=im.height)
        m = []
        for im, _ in items:
            m.append(measure(small(im.filename)))
        rec["look"] = {k: round(float(np.median([x[k] for x in m])), 3) for k in ("brightness", "contrast", "saturation", "highlights", "darks", "sharp_middle", "bg_share")}
        ms += m
        out[f"ref{n:02d}"] = rec
        sheet(items, A / f"ref{n:02d}_sheet.png")
    st = _suggest(ms)
    (A / "look.json").write_text(json.dumps(dict(refs=out, suggested_style=st), indent=1), "utf-8")
    return out, st


def compare(ref, mine, out):
    """Reference aur apna render saath-saath + kya badalna hai."""
    R, M = Image.open(ref).convert("RGB"), Image.open(mine).convert("RGB")
    a, b = (measure(np.asarray(im.resize((180, 320), Image.LANCZOS))) for im in (R, M))
    h = 900
    S = Image.new("RGB", (1220, h + 150), "#15181E")
    d = ImageDraw.Draw(S)
    for i, (im, m, t) in enumerate(((R, a, "reference"), (M, b, "apna"))):
        x = 20 + i * 600
        S.paste(fit(im, 580, h), (x, 50))
        d.text((x, 14), t, font=font(24), fill="white")
        for j, c in enumerate([m["glow"], m["edge"]] + [c for c, _ in m["colours"][:5]]):
            d.rectangle((x + j * 82, h + 62, x + j * 82 + 74, h + 130), fill=c)
    S.save(out)
    say, lb = [], lambda c: lab([int(c[i:i + 2], 16) for i in (1, 3, 5)])
    for k in ("edge", "glow"):
        e = float(np.sqrt(((lb(a[k]) - lb(b[k])) ** 2).sum()))
        if e > 10:
            say.append(f"background {k}: reference {a[k]}, apna {b[k]} (fark {e:.0f}) -> style.json background.{k}")
    for k, lim, up, dn in (("brightness", .07, "exposure ya light.hdri badhao", "exposure ya light.hdri ghatao"),
                           ("contrast", .12, "light.key badhao, fill ghatao", "light.fill badhao, key_size badhao"),
                           ("saturation", .10, "palette ke rang zyada gehre karo", "palette ke rang halke karo"),
                           ("highlights", .04, "roughness ghatao, coat badhao (zyada chamak)", "roughness badhao, coat ghatao (kam chamak)"),
                           ("sharp_middle", .5, "fstop ghatao (background zyada dhundhla)", "fstop badhao (background kam dhundhla)")):
        if abs(a[k] - b[k]) > lim:
            say.append(f"{k}: reference {a[k]}, apna {b[k]} -> {up if a[k] > b[k] else dn}")
    return say
