"""Script -> awaaz + har shabd ka time. Ya user ki apni recording ko script se milana.

02_script/voice.txt   bolne wali script (Hindi ho to Devanagari, taaki uchcharan sahi ho)
02_script/screen.txt  wahi script screen ke liye (Hinglish roman). Har line mein utne hi shabd.
"""
import asyncio
import difflib
import io
import json
import re

import numpy as np
import soundfile as sf

from media import audio, lufs

SR, HOP, OUT_SR = 16000, 160, 48000
norm = lambda s: re.sub(r"[^\w\u0900-\u097F]", "", s.lower())


def script(P):
    read = lambda f: [l.strip() for l in (P / "02_script" / f).read_text("utf-8-sig").splitlines() if l.strip()]
    if not (P / "02_script/voice.txt").exists():
        raise SystemExit("02_script/voice.txt nahi mili.")
    v = read("voice.txt")
    s = read("screen.txt") if (P / "02_script/screen.txt").exists() else v
    if not v:
        raise SystemExit("02_script/voice.txt khaali hai.")
    if len(v) != len(s):
        raise SystemExit(f"voice.txt mein {len(v)} line hain, screen.txt mein {len(s)}. Barabar honi chahiye.")
    bad = [f"  line {i}: voice {len(a.split())} shabd, screen {len(b.split())}" for i, (a, b) in enumerate(zip(v, s), 1) if len(a.split()) != len(b.split())]
    if bad:
        raise SystemExit("Dono script mein shabd barabar nahi, isliye caption ka time galat aayega:\n" + "\n".join(bad))
    return [dict(i=k, word=a, roman=b, line=n) for k, (a, b, n) in enumerate(((a, b, n) for n, (x, y) in enumerate(zip(v, s), 1) for a, b in zip(x.split(), y.split())), 1)], v


# ---------------------------------------------------------------- awaaz ke tools
def feats(x):
    x = np.append(x[0], x[1:] - .97 * x[:-1])
    n = 1 + (len(x) - 512) // HOP
    fr = x[np.arange(512)[None] + HOP * np.arange(n)[:, None]] * np.hanning(512)
    P = np.abs(np.fft.rfft(fr, 512)) ** 2
    mel = lambda f: 2595 * np.log10(1 + f / 700)
    c = 700 * (10 ** (np.linspace(mel(80), mel(7600), 28) / 2595) - 1) / (SR / 512)
    k = np.arange(257)
    B = np.array([np.clip(np.minimum((k - a) / (b - a), (d - k) / (d - b)), 0, None) for a, b, d in zip(c, c[1:], c[2:])])
    M = np.log(P @ B.T + 1e-7) @ np.cos(np.pi / 26 * (np.arange(26) + .5)[None] * np.arange(13)[:, None]).T
    M = (M - M.mean(0)) / (M.std(0) + 1e-9)
    d = np.gradient(M, axis=0)
    return np.hstack([M, d / (d.std(0) + 1e-9) * .5]), 10 * np.log10(fr.var(1) + 1e-10)


def dtw(A, B):
    """Do awaazon ka frame-dar-frame milaan. Deta hai (raasta, ausat fark)."""
    n, m = len(A), len(B)
    C = np.sqrt(np.maximum((A ** 2).sum(1)[:, None] + (B ** 2).sum(1)[None] - 2 * A @ B.T, 0)).astype(np.float32)
    D = np.full((n + 1, m + 1), np.inf, np.float32)
    D[0, 0] = 0
    for s in range(2, n + m + 1):
        i = np.arange(max(1, s - m), min(n, s - 1) + 1)
        j = s - i
        c = C[i - 1, j - 1]
        D[i, j] = np.minimum(D[i - 1, j - 1] + 2 * c, np.minimum(D[i - 1, j], D[i, j - 1]) + c * 1.15)
    i, j, path = n, m, []
    while i > 0 and j > 0:
        path.append((i - 1, j - 1))
        c = C[i - 1, j - 1]
        k = int(np.argmin([D[i - 1, j - 1] + 2 * c, D[i - 1, j] + 1.15 * c, D[i, j - 1] + 1.15 * c]))
        i, j = i - (k != 2), j - (k != 1)
    p = np.array(path[::-1])
    return p, float(np.mean([C[a, b] for a, b in p]))


def silences(db, n=9):
    """Khamoshi ke tukde (second), kam se kam n*10 ms."""
    q = np.r_[1, (db > np.percentile(db, 95) - 30).astype(int), 1]
    e = np.flatnonzero(np.diff(q))
    return [(a / 100, b / 100) for a, b in zip(e[::2], e[1::2]) if b - a >= n]


def snap(W, sil):
    """Shabdon ke kinare asli khamoshi par bithao. Line badalne par sabse paas ki lambi khamoshi hi seema hai:
    warna nayi line ka pehla shabd der se shuru hota dikhta hai."""
    for a, b in sil:
        for q in W:
            if abs(q["start"] - b) < .16 or a < q["start"] < b:
                q["start"] = b
            if abs(q["end"] - a) < .16 or a < q["end"] < b:
                q["end"] = a
    big = [z for z in sil if z[1] - z[0] > .2]
    for q, w in zip(W, W[1:]):
        if q["line"] != w["line"] and big:
            mid = (q["end"] + w["start"]) / 2
            a, b = min(big, key=lambda z: abs((z[0] + z[1]) / 2 - mid))
            if abs((a + b) / 2 - mid) < .6:
                q["end"], w["start"] = a, b
    for a, b in zip(W, W[1:]):
        a["end"] = min(a["end"], b["start"])
    for q in W:
        q["end"] = max(q["end"], q["start"] + .04)
    return W


def tighten(x, W, sil, C):
    """Sirf khamoshi chhoti karta hai, bolne ki speed kabhi nahi. x 48 kHz mono."""
    sr, cuts = OUT_SR, []
    for a, b in sil:
        prev, nxt = [w for w in W if w["start"] < a - .02], [w for w in W if w["start"] >= b - .05]
        if not nxt or not prev or b - a < .2:
            continue
        p, n = prev[-1], nxt[0]
        keep = C["gap_hook"] if p["line"] == n["line"] == 1 else C["gap_line"] if p["line"] != n["line"] else C["gap_in"]
        if b - a > keep:
            cuts.append((a + keep / 2, b - keep / 2))
    if W[0]["start"] > .04:
        cuts.insert(0, (0, W[0]["start"] - .04))
    out, pos, f = [], 0, int(.006 * sr)
    for a, b in cuts + [(W[-1]["end"] + .12, None)]:
        p = x[int(pos * sr):int(a * sr)].copy()
        if len(p) > 2 * f:
            p[:f] *= np.linspace(0, 1, f)
            p[-f:] *= np.linspace(1, 0, f)
        out.append(p)
        pos = b
    shift = lambda t: t - sum(min(max(t - a, 0), b - a) for a, b in cuts)
    for w in W:
        w["start"], w["end"] = round(shift(w["start"]), 3), round(shift(w["end"]), 3)
    fps = C["fps"]
    n = int(np.ceil((W[-1]["end"] + C["tail"]) * fps))
    y = np.concatenate(out)
    return np.pad(y, (0, max(0, n * sr // fps - len(y))))[:n * sr // fps], W, n


def finish(P, src, W, C, source):
    """Loudness barabar, khamoshi chhoti -> voice_final.wav + words.json"""
    I, _ = lufs(src)
    if I < -60:
        raise SystemExit("Is file mein awaaz nahi ke barabar hai.")
    _, db = feats(audio(src, SR))
    x = audio(src, OUT_SR, f"volume={-16 - I:.2f}dB,alimiter=limit=0.84:level=0")
    y, W, n = tighten(x, W, silences(db), C)
    V = P / "03_voice"
    sf.write(V / "voice_final.wav", y, OUT_SR)
    (V / "words.json").write_text(json.dumps(dict(source=source, fps=C["fps"], frames=n, words=W), ensure_ascii=False, indent=1), "utf-8")
    return n / C["fps"], len(W)


# ---------------------------------------------------------------- 1) TTS
async def _speak(text, voice, rate):
    import edge_tts
    a, marks = bytearray(), []
    async for c in edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary").stream():
        if c["type"] == "audio":
            a += c["data"]
        elif c["type"] == "WordBoundary":
            marks.append((c["text"], c["offset"] / 1e7, (c["offset"] + c["duration"]) / 1e7))
    return bytes(a), marks


def _times(W, marks):
    """TTS ke shabd script se alag toot sakte hain (9%, 2nd...). Isliye akshar-dar-akshar milate hain."""
    A = [(c, i) for i, w in enumerate(W) for c in norm(w["word"])]
    B = [(c, s + (e - s) * k / len(t), s + (e - s) * (k + 1) / len(t)) for t0, s, e in marks for t in [norm(t0)] if t for k, c in enumerate(t)]
    hit = {}
    for m in difflib.SequenceMatcher(None, [c for c, _ in A], [c for c, *_ in B], autojunk=False).get_matching_blocks():
        for k in range(m.size):
            i = A[m.a + k][1]
            s, e = B[m.b + k][1:]
            hit[i] = (min(hit[i][0], s), max(hit[i][1], e)) if i in hit else (s, e)
    miss = [i for i in range(len(W)) if i not in hit]
    if len(miss) > .3 * len(W):
        raise SystemExit("Script aur awaaz ke shabd match nahi hue. Voice ki bhasha script ki bhasha se milti hai?")
    for i in miss:                         # beech ka anumaan
        a = max((hit[j][1] for j in hit if j < i), default=0)
        b = min((hit[j][0] for j in hit if j > i), default=marks[-1][2])
        hit[i] = (a, max(b, a + .05))
    if miss:
        print("In shabdon ka time andaze se hai:", ", ".join(W[i]["roman"] for i in miss))
    for i, w in enumerate(W):
        w["start"], w["end"] = hit[i]
    return W


def tts(P, C):
    W, lines = script(P)
    V = P / "03_voice"
    try:
        data, marks = asyncio.run(asyncio.wait_for(_speak(" ".join(lines), C["voice"], C["rate"]), 90))
    except Exception as e:
        raise SystemExit(f"Voice nahi bani ({type(e).__name__}: {e}). Internet aur voice ka naam jaancho: {C['voice']}\nVoice ki list: python -m edge_tts --list-voices")
    (V / "tts.mp3").write_bytes(data)
    W = _times(W, marks)
    _, db = feats(audio(V / "tts.mp3", SR))
    sil = silences(db)
    # TTS ke time asli awaaz se thoda aage-peeche hote hain: khamoshi ke baad ki shuruaat se fark naapo
    lag = [min((b - w["start"] for w in W), key=abs) for _, b in sil if b < W[-1]["end"]]
    off = float(np.median(lag)) if lag else 0
    for w in W:
        w["start"], w["end"] = w["start"] + off, w["end"] + off
    W = snap(W, sil)
    (V / "tts_words.json").write_text(json.dumps(W, ensure_ascii=False), "utf-8")
    return finish(P, V / "tts.mp3", W, C, "tts")


# ---------------------------------------------------------------- 2) user ki recording
def align(P, C, f, force=False):
    V = P / "03_voice"
    if not (V / "tts_words.json").exists():
        raise SystemExit("Pehle 'voice' chalao: recording ko milane ke liye TTS ka namoona chahiye.")
    W = json.loads((V / "tts_words.json").read_text("utf-8"))
    if [w["word"] for w in W] != [w["word"] for w in script(P)[0]]:
        raise SystemExit("Script badal gayi hai. Pehle 'voice' dobara chalao.")
    A, _ = feats(audio(V / "tts.mp3", SR))
    B, db = feats(audio(f, SR))
    p, cost = dtw(A, B)
    _, bad = dtw(A, np.roll(B, len(B) // 2, 0))      # jaan-boojh kar galat milaan: yeh kaafi mehnga hona chahiye
    f2 = lambda t: float(np.interp(t * 100, p[:, 0], p[:, 1])) / 100
    for w in W:
        w["start"], w["end"] = f2(w["start"]), f2(w["end"])
    # sahi milaan mein har nayi line kisi lambi khamoshi ke theek baad padti hai
    sil = silences(db)
    big = [b for a, b in sil if b - a > .2]
    door = max((min((abs(b - w["start"]) for b in big), default=9) for q, w in zip(W, W[1:]) if q["line"] != w["line"]), default=0)
    if door > .6 or cost > .975 * bad:
        print(f"CHETAVNI: recording script se theek se nahi milti (line {door:.1f}s tak khiski, fark {cost / bad:.0%}).\n"
              "User se poochho: koi shabd badla, chhoda ya joda gaya hai? Badla ho to script bhi wahi karo, phir 'voice' aur 'align' dobara.")
        if not force:
            raise SystemExit("Abhi kuch nahi badla. Phir bhi yahi recording lagani ho to --force.")
    else:
        print("Recording script se mil gayi.")
    return finish(P, f, snap(W, sil), C, "recording")
