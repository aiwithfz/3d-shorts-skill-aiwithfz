#!/usr/bin/env python3
"""3D reel ka ek hi darwaza. Kram:

  check                         Blender, ffmpeg, GPU, Python library
  new FOLDER [--example]        naya project (--example: chalne wala namoona saath)
  analyze                       01_reference ke photo/video ka look naapo
  style [--frame F ...]         naapa hua rang/roshni style.json mein daalo (chune hue frame behtar)
  objects [--only a,b]          har 3D object akela render (look milane ke liye)
  compare REF RENDER            reference aur apna render saath-saath
  voice                         script -> awaaz + shabdon ka time + timeline
  align FILE                    user ki apni recording lagao
  timeline                      shots.json badalne ke baad dobara
  stills [--only 1,2]           har shot ka test photo + contact sheet
  approve --words "..."         SIRF user ke haan kehne par
  draft [--only 1,2]            halka video + jhatka-jaanch
  render                        poora render (rok kar dobara chala sakte ho)
  preview                       bina caption ka video
  captions [--redo]             caption kahan toote
  final                         caption + sound + voice -> 07_final

Project folder ke andar se chalao, ya --project FOLDER do."""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
for s in (sys.stdout, sys.stderr):          # Windows ka purana console Hindi par atak jata hai
    s.reconfigure(encoding="utf-8", errors="replace")

import tools
from tools import SKILL

DIRS = ["01_reference", "02_script", "03_voice", "04_scenes", "05_test_photos", "06_renders", "07_final"]


def project(a):
    P = Path(a.project or ".").resolve()
    if not (P / "project.json").exists():
        sys.exit(f"{P.name} project folder nahi lagta (project.json nahi mila). Pehle: reel.py new FOLDER")
    return P


def cfg(P):
    base = json.loads((SKILL / "templates/blank/project.json").read_text("utf-8"))
    own = json.loads((P / "project.json").read_text("utf-8"))
    return {**base, **own, "caption": {**base["caption"], **own.get("caption", {})}}


def plan(P):
    x = json.loads((P / "04_scenes/shots.json").read_text("utf-8"))
    if not x:
        sys.exit("04_scenes/shots.json khaali hai. Pehle shot plan likho.")
    return x


def tl(P):
    f = P / "04_scenes/timeline.json"
    if not f.exists():
        sys.exit("timeline.json nahi hai. Pehle 'voice' chalao.")
    return json.loads(f.read_text("utf-8"))


def ids(a):
    return [int(x) for x in a.only.split(",")] if a.only else None


# ---------------------------------------------------------------- blender chalana
def blender(P, mode, out, workers=1, tries=1, total=0, **kw):
    """Blender ke process chalao, kaam ki line dikhao. Sab theek ho to True."""
    args = ["--mode", mode, "--project", P, "--out", out]
    for k, v in kw.items():
        if v not in (None, ""):
            args += [f"--{k}", v]
    for t in range(tries):
        T0, seen, ok, lock = time.time(), [], [], threading.Lock()
        for f in Path(out).glob("_lock_*") if Path(out).exists() else []:       # pichhli baar achanak ruka tha
            f.unlink()

        def go(w):
            p = subprocess.Popen(tools.blender_cmd(SKILL / "blender/render.py", *args, "--worker", w), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
            tb, done, tail = False, False, []
            for l in p.stdout:
                l = l.rstrip()
                tail = (tail + [l])[-12:]
                if l.startswith("FRAME "):
                    with lock:
                        seen.append(time.time())
                        n = len(seen)
                        if n in (3, 10) or n % 25 == 0:
                            left = (time.time() - T0) / n * (total - n)
                            print(f"  {n}/{total} frame, lagbhag {left / 60:.0f} min baaki", flush=True)
                elif l == "DONE":
                    done = True
                elif l.startswith("FAIL"):
                    tb = True
                    print(l, flush=True)
                elif l.startswith("OK "):
                    print(" ", l, flush=True)
                elif tb and (l.startswith(" ") or re.match(r"[\w.]*(Error|Exception|Interrupt)", l)):
                    print(l, flush=True)
                else:
                    tb = False
            p.wait()
            if not done:
                print("Blender beech mein band ho gaya:\n  " + "\n  ".join(tail), flush=True)
            ok.append((done, p.returncode == 0))
        th = [threading.Thread(target=go, args=(w,)) for w in range(workers)]
        [x.start() for x in th]
        [x.join() for x in th]
        if all(d and r for d, r in ok):
            return True
        if any(d and not r for d, r in ok):        # code ki galti: dobara chalane se theek nahi hogi
            return False
        if t + 1 < tries:
            print("Dobara koshish, jahan ruka tha wahin se.")
    return False


def device_note():
    d = tools.device()
    print(f"Render: {d['type']} ({', '.join(d['names'])})" + ("" if d["type"] != "CPU" else "\n" + tools.SLOW))
    return d


# ---------------------------------------------------------------- commands
def c_check(a):
    ok = True
    print("Python", sys.version.split()[0])
    miss = []
    for m, pip in (("numpy", "numpy"), ("PIL", "pillow"), ("soundfile", "soundfile"), ("edge_tts", "edge-tts")):
        try:
            __import__(m)
        except ImportError:
            miss.append(pip)
    if miss:
        ok = False
        print(f"Python library baaki: {', '.join(miss)}\n  Alag venv banao, phir usi ke Python se:  python -m pip install -r \"<skill folder>/requirements.txt\"")
    else:
        print("Python library: sab hain")
    b = tools.find("blender")
    if not b:
        ok = False
        print(tools.how_to_install("blender"))
    else:
        v = tools.blender_version(b)
        print("Blender", ".".join(map(str, v or ("?",))))
        if v and v[:2] < tools.MIN_BLENDER:
            ok = False
            print("Purana hai, 4.2 ya naya chahiye.\n" + tools.how_to_install("blender").split("\n", 1)[1])
        else:
            device_note()
    f = tools.find("ffmpeg")
    if not f:
        ok = False
        print(tools.how_to_install("ffmpeg"))
    else:
        t = tools.run([f, "-hide_banner", "-filters"]).stdout
        print("ffmpeg mila")
        if " ass " not in t:
            ok = False
            print("Is ffmpeg mein caption (libass) nahi hai. Full build install karo.\n" + tools.how_to_install("ffmpeg").split("\n", 1)[1])
    font = tools.find_font("heavy")[0]
    print("Font:", Path(font).name if font else "koi mota font nahi mila, Blender ka apna font lagega (REEL_FONT se apna .ttf de sakte ho)")
    r = tools.free_ram_gb()
    if r is not None and r < 3:
        print(f"RAM sirf {r:.1f} GB khaali hai. Browser jaise bhaari program band karna behtar.")
    print("Sab taiyar." if ok else "Upar ki kami theek karke 'check' dobara chalao.")
    sys.exit(0 if ok else 1)


def c_new(a):
    P = Path(a.folder).resolve()
    if P.exists() and any(P.iterdir()):
        sys.exit("Folder khaali nahi hai. Naya naam do, taaki purana kaam na mite.")
    for d in DIRS:
        (P / d).mkdir(parents=True, exist_ok=True)
    shutil.copytree(SKILL / "templates/blank", P, dirs_exist_ok=True)
    if a.example:
        shutil.copytree(SKILL / "examples/barf", P, dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.md", "demo*"))
    print(f"Taiyar: {P}\nReference photo/video 01_reference mein daalo.")


def c_analyze(a):
    import look
    P = project(a)
    out, st = look.analyze(P, a.every)
    for k, r in out.items():
        l = r["look"]
        print(f"{k}: {r['kind']} {r['w']}x{r['h']}" + (f", {r['sec']}s, {len(r['cuts'])} cut, ausat shot {r['avg_shot']}s, tez move {r['fast_moves']:.0%}" if r["kind"] == "video" else ""))
        print(f"   roshni {l['brightness']}, contrast {l['contrast']}, rang ki gehrai {l['saturation']}, chamak {l['highlights']}")
    print("Style ka andaza:", json.dumps(st))
    print("Ab 01_reference/analysis/*_sheet.png KHUD dekho. Shape aur material sirf dekh kar samajh aate hain. Look wale 1-4 achhe frame chuno: style --frame 01_reference/analysis/ref01/003.jpg ...")


def c_style(a):
    P = project(a)
    f = P / "01_reference/analysis/look.json"
    if a.frame:
        import look
        new = look.from_frames(a.frame)
    elif f.exists():
        new = json.loads(f.read_text("utf-8"))["suggested_style"]
    else:
        sys.exit("Pehle 'analyze' chalao, ya --frame FILE do.")
    st = json.loads((P / "style.json").read_text("utf-8"))
    for k, v in new.items():
        st.setdefault(k, {}).update(v)
    (P / "style.json").write_text(json.dumps(st, indent=2), "utf-8")
    print(json.dumps(new))
    print("style.json bhar gaya. Ab ise aankh se jaancho: accent, floor aur light ka andaza aksar haath se sudharna padta hai.")


def c_objects(a):
    P = project(a)
    print("Objects render ho rahe hain...")
    ok = blender(P, "objects", P / "05_test_photos/objects", only=a.only, scale=a.scale or 60, samples=a.samples or 96)
    D = P / "05_test_photos/objects"
    fs = [f for f in sorted(D.glob("*.png")) if not f.name.startswith("_")]
    if fs:
        import look
        from PIL import Image
        print("Dekho:", look.sheet([(Image.open(f), f.stem) for f in fs], P / "05_test_photos/objects_sheet.png", cols=min(5, len(fs))))
    sys.exit(0 if ok else 1)


def c_compare(a):
    import look
    P = project(a)
    o = P / "05_test_photos" / f"compare_{Path(a.render).stem}.png"
    say = look.compare(a.ref, a.render, o)
    print("Dekho:", o)
    print("\n".join("- " + s for s in say) if say else "Naap mein look kareeb hai. Shape aur material ab aankh se milao.")


def make_timeline(P):
    """shots.json ka har shot kis shabd par shuru -> frame."""
    W, S = json.loads((P / "03_voice/words.json").read_text("utf-8")), plan(P)
    fps, st = W["fps"], []
    for i, s in enumerate(S):
        l = [w for w in W["words"] if w["line"] == s["line"]]
        k = s.get("word", 1) - 1
        if not 0 <= k < len(l):
            sys.exit(f"Shot {s['id']}: line {s['line']} mein shabd {k + 1} nahi hai.")
        st.append(0 if i == 0 else round((l[k]["start"] - .07) * fps))
    st.append(W["frames"])
    for s, x, y in zip(S, st, st[1:]):
        if y - x < 15:
            sys.exit(f"Shot {s['id']} sirf {y - x} frame ka hai. Kram ya shuru ka shabd jaancho (kam se kam ~0.8 s rakho).")
    T = dict(fps=fps, frames=W["frames"], shots={str(s["id"]): [x, y] for s, x, y in zip(S, st, st[1:])})
    f = P / "04_scenes/timeline.json"
    if f.exists() and json.loads(f.read_text("utf-8")) != T and any((P / "06_renders/frames").glob("f_*.png")):
        print("CHETAVNI: timeline badal gayi, par 06_renders/frames mein purane frame hain. Wo galat jagah padenge: us folder ka naam badlo ya hatao.")
    f.write_text(json.dumps(T, indent=1), "utf-8")
    for s in S:
        x, y = T["shots"][str(s["id"])]
        sec = (y - x) / fps
        print(f"shot {s['id']:>2}: {x / fps:5.2f}-{y / fps:5.2f}s ({sec:.1f}s) {s.get('label', '')}" + ("   <- lamba hai: beech mein nayi cheez dikhao ya do shot karo" if sec > 4.5 else ""))


def after_voice(P, r):
    (P / "02_script/captions.txt").unlink(missing_ok=True) if stale_captions(P) else None
    print(f"Awaaz {r[0]:.2f}s, {r[1]} shabd ({r[1] / r[0]:.1f} shabd/s): 03_voice/voice_final.wav")
    if json.loads((P / "04_scenes/shots.json").read_text("utf-8")):
        make_timeline(P)
    else:
        print("Ab 04_scenes/shots.json mein shot plan likho, phir 'timeline' chalao.")
    print("Main sun nahi sakta: user se voice_final.wav sunwa lo.")


def stale_captions(P):
    f = P / "02_script/captions.txt"
    W = json.loads((P / "03_voice/words.json").read_text("utf-8"))["words"]
    return f.exists() and f.read_text("utf-8-sig").replace("|", " ").split() != [w["roman"] for w in W]


def c_voice(a):
    import voice
    P = project(a)
    after_voice(P, voice.tts(P, cfg(P)))


def c_align(a):
    import voice
    P = project(a)
    after_voice(P, voice.align(P, cfg(P), Path(a.file).resolve(), a.force))


def c_timeline(a):
    make_timeline(project(a))


def c_stills(a):
    import finish
    P = project(a)
    T, S = tl(P), plan(P)
    ok = blender(P, "stills", P / "05_test_photos", only=a.only, scale=a.scale or 100, samples=a.samples or 128)
    if all((P / f"05_test_photos/shot_{int(s['id']):02d}.png").exists() for s in S):
        print("Contact sheet:", finish.stills_sheet(P, S, T))
        print("Pehle har photo khud alag-alag dekho. Phir user ko dikhao aur haan ka intezaar karo.")
    sys.exit(0 if ok else 1)


def finger(P):
    h = hashlib.sha256()
    for s in plan(P):
        f = P / f"05_test_photos/shot_{int(s['id']):02d}.png"
        if not f.exists():
            sys.exit(f"{f.name} nahi hai. Pehle 'stills' chalao.")
        h.update(f.read_bytes())
    return h.hexdigest()[:16]


def c_approve(a):
    P = project(a)
    if len(a.words.strip()) < 2:
        sys.exit("--words mein user ke apne shabd likho, jaise --words \"approve, aage badho\".")
    (P / "05_test_photos/approval.json").write_text(json.dumps(dict(stills=finger(P), user_said=a.words, at=datetime.datetime.now().isoformat(timespec="minutes")), ensure_ascii=False, indent=1), "utf-8")
    print("Manzoori likh li. Ab 'draft' chala sakte ho.")


def gate(P):
    f = P / "05_test_photos/approval.json"
    if not f.exists():
        sys.exit("RUKO: test photos par user ki manzoori nahi hai. Contact sheet dikhao, haan milne par 'approve --words \"...\"' chalao.")
    if json.loads(f.read_text("utf-8"))["stills"] != finger(P):
        sys.exit("RUKO: manzoori ke baad test photos badal gaye. Naye photo user ko dobara dikhao.")


def frames_todo(P, D, step, only, T):
    return sum(1 for s in plan(P) if not only or int(s["id"]) in only for g in range(*T["shots"][str(s["id"])], step) if not (D / f"f_{g:04d}.png").exists())


def workers(a):
    if a.workers:
        return a.workers
    r = tools.free_ram_gb()
    return 2 if r and r > 7 else 1


def c_draft(a):
    import finish
    P = project(a)
    gate(P)
    T, D = tl(P), P / "06_renders/draft"
    D.mkdir(parents=True, exist_ok=True)
    for s in plan(P):              # draft hamesha taaza: code badal chuka hota hai
        if not ids(a) or int(s["id"]) in ids(a):
            for g in range(*T["shots"][str(s["id"])]):
                (D / f"f_{g:04d}.png").unlink(missing_ok=True)
    n = frames_todo(P, D, a.step, ids(a), T)
    print(f"Draft: {n} chhote frame")
    device_note()
    ok = blender(P, "anim", D, workers(a), 2, n, only=a.only, step=a.step, scale=a.scale or 25, samples=a.samples or 16)
    if not ok:
        sys.exit(1)
    finish.motion(P, D, a.step, plan(P), T, ids(a))
    print("Draft video:", finish.video(P, D, P / "06_renders/draft.mp4", a.step, T))
    print("Pattiyan (strip_XX.png) khud dekho. JHATKA/RUKA HUA wale shot theek karke sirf wahi dobara: draft --only N")


def c_render(a):
    import finish
    P = project(a)
    gate(P)
    T, D = tl(P), P / "06_renders/frames"
    D.mkdir(parents=True, exist_ok=True)
    n = frames_todo(P, D, 1, ids(a), T)
    print(f"Poora render: {n} frame baaki (kul {T['frames']}). Ruk jaye to yahi command dobara.")
    if not n:
        return
    device_note()
    print("PC ko sone mat do (sleep band rakho).")
    ok = blender(P, "anim", D, workers(a), 4, n, only=a.only, frames=a.frames, scale=a.scale or 100, samples=a.samples or 64)
    if not ok:
        sys.exit(1)
    if not a.frames:
        finish.motion(P, D, 1, plan(P), T, ids(a))


def c_preview(a):
    import finish
    P = project(a)
    print("Preview:", finish.video(P, P / "06_renders/frames", P / "06_renders/preview.mp4", 1, tl(P)))


def c_captions(a):
    import finish
    P = project(a)
    W = json.loads((P / "03_voice/words.json").read_text("utf-8"))["words"]
    for l in finish.captions(P, cfg(P)["caption"], W, a.redo):
        print(" | ".join(l))
    print("Badalna ho to 02_script/captions.txt mein '|' hilao.")


def c_final(a):
    import finish
    P = project(a)
    c = cfg(P)
    name = re.sub(r"[^\w-]+", "_", c["title"]).strip("_").lower() or "reel"
    D, step = (P / "06_renders/draft", 2) if a.draft else (P / "06_renders/frames", 1)
    if not a.draft:
        gate(P)
    out = finish.final(P, D, c, plan(P), tl(P), P / "07_final" / (name + ("_draft" if a.draft else "") + ".mp4"), step)
    print("Final:", out)
    print("07_final/parts/captions_check.png khud dekho. Awaaz user se sunwao.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True, metavar="COMMAND")

    def add(name, fn, *opts):
        p = sp.add_parser(name)
        p.set_defaults(fn=fn)
        p.add_argument("--project")
        for o in opts:
            if o == "render":
                p.add_argument("--only", default="")
                p.add_argument("--scale", type=int)
                p.add_argument("--samples", type=int)
                p.add_argument("--workers", type=int)
        return p
    add("check", c_check)
    p = add("new", c_new)
    p.add_argument("folder")
    p.add_argument("--example", action="store_true")
    add("analyze", c_analyze).add_argument("--every", type=float, help="video ka har kitne second ka frame")
    add("style", c_style).add_argument("--frame", nargs="+", help="reference ke sabse achhe 1-4 frame (behtar)")
    add("objects", c_objects, "render")
    p = add("compare", c_compare)
    p.add_argument("ref")
    p.add_argument("render")
    add("voice", c_voice)
    p = add("align", c_align)
    p.add_argument("file")
    p.add_argument("--force", action="store_true")
    add("timeline", c_timeline)
    add("stills", c_stills, "render")
    add("approve", c_approve).add_argument("--words", required=True)
    add("draft", c_draft, "render").add_argument("--step", type=int, default=2)
    add("render", c_render, "render").add_argument("--frames", default="")
    add("preview", c_preview)
    add("captions", c_captions).add_argument("--redo", action="store_true")
    add("final", c_final).add_argument("--draft", action="store_true", help="draft frames par caption aur sound jaancho")
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
