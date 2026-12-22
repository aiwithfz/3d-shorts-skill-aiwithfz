"""Contact sheet, jerk check, preview, captions and the final reel."""
import json
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

import look
import sound
from media import ff, lufs
from tools import find_font

X264 = ["-c:v", "libx264", "-preset", "medium", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart"]
SCALE = "scale=out_color_matrix=bt709:out_range=tv"


def load(P, f):
    return json.loads((P / f).read_text("utf-8"))


def stills_sheet(P, plan, T):
    items = []
    for p in plan:
        n = int(p["id"])
        a, b = T["shots"][str(n)]
        f = P / f"05_test_photos/shot_{n:02d}.png"
        if not f.exists():
            raise SystemExit(f"{f.name} was not found. Run 'stills' first.")
        items.append((Image.open(f), f"{n}. {p.get('label', '')}\n{a / T['fps']:.1f}-{b / T['fps']:.1f}s"))
    return look.sheet(items, P / "05_test_photos/contact_sheet.png", cols=min(6, max(3, -(-len(items) // 2))))


def motion(P, D, step, plan, T, only=None):
    """How much each shot moves, and whether any single frame jumps. Also saves a film strip per shot."""
    K, ids, bad_all = 7, [int(p["id"]) for p in plan], []
    for n in ids:
        if only and n not in only:
            continue
        a, b = T["shots"][str(n)]
        fs = [g for g in range(a, b, step) if (D / f"f_{g:04d}.png").exists()]
        if len(fs) < 4:
            print(f"shot {n:>2}: too few frames ({len(fs)}), not checked")
            continue
        im = [Image.open(D / f"f_{g:04d}.png").convert("RGB") for g in fs]
        c = min(9, len(im))
        S = Image.new("RGB", (200 * c, 356 * -(-len(im) // c)))
        for i, (g, m) in enumerate(zip(fs, im)):
            m = m.resize((200, 356))
            ImageDraw.Draw(m).text((4, 4), str(g - a), fill="black")
            S.paste(m, (i % c * 200, i // c * 356))
        S.save(D / f"strip_{n:02d}.png")
        # transition frames are fast on purpose, skip them
        idx = [i for i, g in enumerate(fs) if a + (0 if n == ids[0] else K) <= g < b - (0 if n == ids[-1] else K)]
        I = [np.asarray(im[i].resize((135, 240), Image.BOX), np.float32) for i in idx]
        if len(I) < 3:
            continue
        d = np.array([np.abs(x - y).mean() for x, y in zip(I, I[1:])])
        j = np.array([np.abs(I[i] - (I[i - 1] + I[i + 1]) / 2).mean() for i in range(1, len(I) - 1)])
        med = np.array([np.median(j[max(0, i - 4):i + 5]) for i in range(len(j))])
        bad = [fs[idx[i + 1]] - a for i in np.nonzero(j > 1.6 * med + .15)[0]]
        still = np.median(d) < .25
        black = [fs[i] - a for i, x in enumerate(im) if np.asarray(x.resize((27, 48)).convert("L")).max() < 12]
        note = (["JERK at shot frame " + ", ".join(map(str, bad))] if bad else []) + (["NEARLY STILL"] if still else []) + ([f"BLACK frames {black}"] if black else [])
        print(f"shot {n:>2}: motion {np.median(d):.2f} | " + ("; ".join(note) or "ok"))
        bad_all += [n] if note else []
    print(f"Strips: {D / 'strip_*.png'}")
    return bad_all


def frames_in(D, step, T):
    """Turn the frames into ffmpeg input."""
    fps, n = T["fps"], T["frames"]
    miss = [g for g in range(n) if not (D / f"f_{g:04d}.png").exists()]
    if step == 1:
        if miss:
            raise SystemExit(f"{len(miss)} frames are missing (first: {miss[0]}). Run 'render' again, it will continue from there.")
        return ["-framerate", fps, "-i", (D / "f_%04d.png").resolve()]
    have, rows = sorted(D.glob("f_*.png")), []       # draft: repeat the last frame where one is missing
    if not have:
        raise SystemExit("No draft frames were made.")
    last = have[0]
    for g in range(n):
        f = D / f"f_{g:04d}.png"
        last = f if f.exists() else last
        rows.append(f"file '{last.name}'\nduration {1 / fps:.6f}")
    (D / "list.txt").write_text("ffconcat version 1.0\n" + "\n".join(rows), "utf-8")
    return ["-f", "concat", "-safe", "0", "-i", (D / "list.txt").resolve()]


def video(P, D, out, step, T):
    fps, n = T["fps"], T["frames"]
    ff(*frames_in(D, step, T), "-i", (P / "03_voice/voice_final.wav").resolve(), "-vf", SCALE + ",scale=trunc(iw/2)*2:trunc(ih/2)*2", *X264, "-crf", 16, "-r", fps, "-c:a", "aac", "-b:a", "192k", "-t", f"{n / fps:.4f}", out.resolve())
    return out


# ---------------------------------------------------------------- captions
def _split(ws, C):
    """Split words into chunks of 1-4: prefers breaking at punctuation, with even lengths."""
    n, best = len(ws), [(0, 0)] + [(1e9, 0)] * len(ws)
    for i in range(1, n + 1):
        for j in range(max(0, i - C["max_words"]), i):
            L = len(" ".join(ws[j:i]))
            if L > C["max_chars"] and i - j > 1:
                continue
            if any(w[-1] in ".,?!;:" for w in ws[j:i - 1]):      # no punctuation in the middle of a chunk
                continue
            c = best[j][0] + (C["max_chars"] - L) ** 2 / 10 + 3 + (0 if ws[i - 1][-1] in ".,?!;:" else 1.5)
            if c < best[i][0]:
                best[i] = (c, j)
    out, i = [], n
    while i:
        out.append(" ".join(ws[best[i][1]:i]))
        i = best[i][1]
    return out[::-1]


def captions(P, C, W, redo=False):
    """02_script/captions.txt: one sentence per line, captions break at '|'. Can be edited by hand."""
    f = P / "02_script/captions.txt"
    lines = {}
    for w in W:
        lines.setdefault(w["line"], []).append(w["roman"])
    if redo or not f.exists():
        f.write_text("\n".join(" | ".join(_split(ws, C)) for ws in lines.values()) + "\n", "utf-8")
    got = [l for l in f.read_text("utf-8-sig").splitlines() if l.strip()]
    if [l.replace("|", " ").split() for l in got] != list(lines.values()):
        raise SystemExit("The words in captions.txt differ from the script. Move only the '|' marks, or run 'captions --redo'.")
    return [[x.strip() for x in l.split("|") if x.strip()] for l in got]


def ass(P, C, W, T, out):
    chunks, i, R = captions(P, C, W), 0, []
    for l in chunks:
        for p in l:
            k = len(p.split())
            R.append([W[i]["start"], W[i + k - 1]["end"], p])
            i += k
    fps, end = T["fps"], T["frames"] / T["fps"]
    path, fam = find_font("bold")
    size = C["size"]
    if path:                   # keep even the longest caption away from the edges
        F = ImageFont.truetype(path, 100)
        w = max(F.getlength(p) for *_, p in R) / 100
        size = min(size, int(980 / w * sum(F.getmetrics()) / 100))      # libass sizes are full line height, not em
    ts = lambda s: f"{int(s // 3600)}:{int(s // 60 % 60):02d}:{s % 60:05.2f}"
    rows = []
    for i, (a, b, p) in enumerate(R):
        a = 0 if i == 0 else round(max(a - .03, 0) * fps) / fps
        nxt = round((R[i + 1][0] - .03) * fps) / fps if i + 1 < len(R) else 1e9
        e = nxt if nxt - b < .45 else b + .20          # no caption flicker in short silences
        rows.append((a, min(e, end - .1), p))
    bgr = lambda h: "&H00" + h[5:7] + h[3:5] + h[1:3]
    out.write_text(f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: C,{fam},{size},{bgr(C["color"])},&H00FFFFFF,&H00101010,&H90000000,-1,0,0,0,100,100,0,0,1,6,2,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "".join(f"Dialogue: 0,{ts(a)},{ts(e)},C,,0,0,0,,{{\\pos(540,{round(1920 * C['y'])})}}{p}\n" for a, e, p in rows), "utf-8")
    return rows


# ---------------------------------------------------------------- final
def final(P, D, cfg, plan, T, out, step=1):
    W, SR, B = load(P, "03_voice/words.json")["words"], sound.SR, P / "07_final/parts"
    B.mkdir(parents=True, exist_ok=True)
    rows = ass(P, cfg["caption"], W, T, B / "captions.ass")
    f = P / "04_scenes/sfx.json"
    mix, bad = sound.track(load(P, "04_scenes/sfx.json") if f.exists() else [], plan, T, W)
    for b in bad:
        print("error in sfx.json, skipped:", b)
    mix *= 10 ** (cfg["sfx_gain"] / 20)
    v, _ = sf.read(P / "03_voice/voice_final.wav")
    v = np.pad(v[:len(mix)], (0, max(0, len(mix) - len(v))))
    w, k = int(.03 * SR), int(.09 * SR)
    e = np.sqrt(np.convolve(v ** 2, np.ones(w) / w, "same").clip(0))
    e = np.convolve(e, np.hanning(k) / np.hanning(k).sum(), "same")
    mix *= 10 ** (-4.5 * np.clip(e / .06, 0, 1) / 20)[:, None]          # effects duck while the voice speaks
    sf.write(B / "mix.wav", (v[:, None] + mix) * .5, SR, subtype="FLOAT")
    gain = cfg["loudness"] - lufs(B / "mix.wav")[0]
    for _ in range(4):                     # measure after the limiter and correct
        ff("-i", "mix.wav", "-af", f"volume={gain:.2f}dB,alimiter=limit=0.84:attack=2:release=60:level=0", "master.wav", cwd=B)
        I, tp = lufs(B / "master.wav")
        if abs(I - cfg["loudness"]) < .3:
            break
        gain += cfg["loudness"] - I
    ff(*frames_in(D, step, T), "-i", "master.wav", "-map", "0:v", "-map", "1:a", "-vf", f"scale=1080:1920,ass=captions.ass,{SCALE},format=yuv420p", *X264, "-crf", 15, "-r", T["fps"], "-c:a", "aac", "-b:a", "256k",
       "-map_metadata", "-1", "-t", f"{T['frames'] / T['fps']:.4f}", out.resolve(), cwd=B)
    print(f"sound {I:.1f} LUFS, peak {tp:.1f} dB | {len(rows)} captions")
    # a sheet for checking the captions
    pick = [rows[i] for i in np.unique(np.linspace(0, len(rows) - 1, min(12, len(rows))).astype(int))]
    items = []
    for i, (a, b, p) in enumerate(pick):
        q = B / f"_c{i}.png"
        ff("-ss", f"{(a + b) / 2:.3f}", "-i", out.resolve(), "-frames:v", "1", q.resolve())
        items.append((Image.open(q).copy(), f"{a:.1f}s"))
        q.unlink()
    look.sheet(items, B / "captions_check.png", cols=6)
    return out
