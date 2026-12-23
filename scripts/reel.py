#!/usr/bin/env python3
"""One entry point for the whole reel. Order:

  check                         Blender, ffmpeg, GPU, Python libraries
  new FOLDER [--example]        new project (--example: include a working sample)
      [--title T --seconds N --voice NAME --rate +20%]   the user's answers, saved in project.json
  analyze                       measure the look of the photos/videos in 01_reference
  style [--frame F ...]         write measured colours/light into style.json (hand-picked frames work best)
  objects [--only a,b]          render each 3D object alone (to match the look)
  compare REF RENDER            reference and your render side by side
  voice                         script -> voice + word timings + timeline
  align FILE                    use the user's own recording
  timeline                      run again after changing shots.json
  stills [--only 1,2]           one test photo per shot + contact sheet
  approve --words "..."         ONLY after the user says yes
  draft [--only 1,2]            light video + jerk check
  render                        full render (can be stopped and resumed)
  preview                       video without captions
  captions [--redo]             where captions break
  final                         caption + sound + voice -> 07_final

Run it from inside the project folder, or pass --project FOLDER."""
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
for s in (sys.stdout, sys.stderr):          # the old Windows console crashes on non-Latin text
    s.reconfigure(encoding="utf-8", errors="replace")

import tools
from tools import SKILL

DIRS = ["01_reference", "02_script", "03_voice", "04_scenes", "05_test_photos", "06_renders", "07_final"]


def project(a):
    P = Path(a.project or ".").resolve()
    if not (P / "project.json").exists():
        sys.exit(f"{P.name} does not look like a project folder (no project.json). First run: reel.py new FOLDER")
    return P


def cfg(P):
    base = json.loads((SKILL / "templates/blank/project.json").read_text("utf-8"))
    own = json.loads((P / "project.json").read_text("utf-8"))
    return {**base, **own, "caption": {**base["caption"], **own.get("caption", {})}}


def plan(P):
    x = json.loads((P / "04_scenes/shots.json").read_text("utf-8"))
    if not x:
        sys.exit("04_scenes/shots.json is empty. Write the shot plan first.")
    return x


def tl(P):
    f = P / "04_scenes/timeline.json"
    if not f.exists():
        sys.exit("timeline.json is missing. Run 'voice' first.")
    return json.loads(f.read_text("utf-8"))


def ids(a):
    return [int(x) for x in a.only.split(",")] if a.only else None


# ---------------------------------------------------------------- running blender
def blender(P, mode, out, workers=1, tries=1, total=0, **kw):
    """Run the Blender processes and show the useful lines. True if all went well."""
    args = ["--mode", mode, "--project", P, "--out", out]
    for k, v in kw.items():
        if v not in (None, ""):
            args += [f"--{k}", v]
    for t in range(tries):
        T0, seen, ok, lock = time.time(), [], [], threading.Lock()
        for f in Path(out).glob("_lock_*") if Path(out).exists() else []:       # left over from a run that was cut off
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
                            print(f"  {n}/{total} frames, about {left / 60:.0f} min left", flush=True)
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
                print("Blender stopped before finishing:\n  " + "\n  ".join(tail), flush=True)
            ok.append((done, p.returncode == 0))
        th = [threading.Thread(target=go, args=(w,)) for w in range(workers)]
        [x.start() for x in th]
        [x.join() for x in th]
        if all(d and r for d, r in ok):
            return True
        if any(d and not r for d, r in ok):        # an error in the code: running again will not fix it
            return False
        if t + 1 < tries:
            print("Trying again from where it stopped.")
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
        print(f"Missing Python libraries: {', '.join(miss)}\n  Create a separate venv, then with its Python run:  python -m pip install -r \"<skill folder>/requirements.txt\"")
    else:
        print("Python libraries: all present")
    b = tools.find("blender")
    if not b:
        ok = False
        print(tools.how_to_install("blender"))
    else:
        v = tools.blender_version(b)
        print("Blender", ".".join(map(str, v or ("?",))))
        if v and v[:2] < tools.MIN_BLENDER:
            ok = False
            print("Too old, 4.2 or newer is needed.\n" + tools.how_to_install("blender").split("\n", 1)[1])
        else:
            device_note()
    f = tools.find("ffmpeg")
    if not f:
        ok = False
        print(tools.how_to_install("ffmpeg"))
    else:
        t = tools.run([f, "-hide_banner", "-filters"]).stdout
        print("ffmpeg found")
        if " ass " not in t:
            ok = False
            print("This ffmpeg cannot draw captions (no libass). Install a full build.\n" + tools.how_to_install("ffmpeg").split("\n", 1)[1])
    font = tools.find_font("heavy")[0]
    print("Font:", Path(font).name if font else "no heavy font found, Blender's built-in font will be used (set REEL_FONT to use your own .ttf)")
    r = tools.free_ram_gb()
    if r is not None and r < 3:
        print(f"Only {r:.1f} GB of RAM is free. Better to close heavy programs such as the browser.")
    print("All ready." if ok else "Fix the items above, then run 'check' again.")
    sys.exit(0 if ok else 1)


def c_new(a):
    P = Path(a.folder).resolve()
    if P.exists() and any(P.iterdir()):
        sys.exit("That folder is not empty. Pick a new name so existing work is not overwritten.")
    for d in DIRS:
        (P / d).mkdir(parents=True, exist_ok=True)
    shutil.copytree(SKILL / "templates/blank", P, dirs_exist_ok=True)
    if a.example:
        shutil.copytree(SKILL / "examples/ice", P, dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.md", "demo*"))
    f = P / "project.json"
    c = json.loads(f.read_text("utf-8"))
    c.update({k: getattr(a, k) for k in ("title", "seconds", "voice", "rate") if getattr(a, k) is not None})
    f.write_text(json.dumps(c, ensure_ascii=False, indent=2), "utf-8")
    if not a.example:
        print(f"Length {c['seconds']} s, voice {c['voice']} ({c['rate']})")
    print(f"Ready: {P}\nPut the reference photo/video in 01_reference.")


def c_analyze(a):
    import look
    P = project(a)
    out, st = look.analyze(P, a.every)
    for k, r in out.items():
        l = r["look"]
        print(f"{k}: {r['kind']} {r['w']}x{r['h']}" + (f", {r['sec']}s, {len(r['cuts'])} cuts, average shot {r['avg_shot']}s, fast moves {r['fast_moves']:.0%}" if r["kind"] == "video" else ""))
        print(f"   brightness {l['brightness']}, contrast {l['contrast']}, saturation {l['saturation']}, highlights {l['highlights']}")
    print("Style estimate:", json.dumps(st))
    print("Now LOOK at 01_reference/analysis/*_sheet.png yourself. Shape and material can only be judged by eye. Pick 1-4 frames that show the look best: style --frame 01_reference/analysis/ref01/003.jpg ...")


def c_style(a):
    P = project(a)
    f = P / "01_reference/analysis/look.json"
    if a.frame:
        import look
        new = look.from_frames(a.frame)
    elif f.exists():
        new = json.loads(f.read_text("utf-8"))["suggested_style"]
    else:
        sys.exit("Run 'analyze' first, or pass --frame FILE.")
    st = json.loads((P / "style.json").read_text("utf-8"))
    for k, v in new.items():
        st.setdefault(k, {}).update(v)
    (P / "style.json").write_text(json.dumps(st, indent=2), "utf-8")
    print(json.dumps(new))
    print("style.json is filled in. Now check it by eye: accent, floor and light usually need fixing by hand.")


def c_objects(a):
    P = project(a)
    print("Rendering objects...")
    ok = blender(P, "objects", P / "05_test_photos/objects", only=a.only, scale=a.scale or 60, samples=a.samples or 96)
    D = P / "05_test_photos/objects"
    fs = [f for f in sorted(D.glob("*.png")) if not f.name.startswith("_")]
    if fs:
        import look
        from PIL import Image
        print("Look at:", look.sheet([(Image.open(f), f.stem) for f in fs], P / "05_test_photos/objects_sheet.png", cols=min(5, len(fs))))
    sys.exit(0 if ok else 1)


def c_compare(a):
    import look
    P = project(a)
    o = P / "05_test_photos" / f"compare_{Path(a.render).stem}.png"
    say = look.compare(a.ref, a.render, o)
    print("Look at:", o)
    print("\n".join("- " + s for s in say) if say else "The measured look is close. Now match shape and material by eye.")


def make_timeline(P):
    """Which word each shot in shots.json starts on -> frame."""
    W, S = json.loads((P / "03_voice/words.json").read_text("utf-8")), plan(P)
    fps, st = W["fps"], []
    for i, s in enumerate(S):
        l = [w for w in W["words"] if w["line"] == s["line"]]
        k = s.get("word", 1) - 1
        if not 0 <= k < len(l):
            sys.exit(f"Shot {s['id']}: line {s['line']} has no word {k + 1}.")
        st.append(0 if i == 0 else round((l[k]["start"] - .07) * fps))
    st.append(W["frames"])
    for s, x, y in zip(S, st, st[1:]):
        if y - x < 15:
            sys.exit(f"Shot {s['id']} is only {y - x} frames long. Check the order or the starting word (keep it above ~0.8 s).")
    T = dict(fps=fps, frames=W["frames"], shots={str(s["id"]): [x, y] for s, x, y in zip(S, st, st[1:])})
    f = P / "04_scenes/timeline.json"
    if f.exists() and json.loads(f.read_text("utf-8")) != T and any((P / "06_renders/frames").glob("f_*.png")):
        print("WARNING: the timeline changed but 06_renders/frames still holds old frames. They would land in the wrong place: rename or remove that folder.")
    f.write_text(json.dumps(T, indent=1), "utf-8")
    for s in S:
        x, y = T["shots"][str(s["id"])]
        sec = (y - x) / fps
        print(f"shot {s['id']:>2}: {x / fps:5.2f}-{y / fps:5.2f}s ({sec:.1f}s) {s.get('label', '')}" + ("   <- long: show something new midway, or split it into two shots" if sec > 4.5 else ""))


def after_voice(P, r):
    (P / "02_script/captions.txt").unlink(missing_ok=True) if stale_captions(P) else None
    print(f"Voice {r[0]:.2f}s, {r[1]} words ({r[1] / r[0]:.1f} words/s): 03_voice/voice_final.wav")
    want = json.loads((P / "project.json").read_text("utf-8")).get("seconds")
    if want and abs(r[0] - want) > .15 * want:
        print(f"The user asked for {want} s. This is too {'long' if r[0] > want else 'short'}: aim for about {round(r[1] * want / r[0])} words, then run 'voice' again.")
    if json.loads((P / "04_scenes/shots.json").read_text("utf-8")):
        make_timeline(P)
    else:
        print("Now write the shot plan in 04_scenes/shots.json, then run 'timeline'.")
    print("Ask the user to listen to voice_final.wav.")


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
        print("First open every photo yourself, one by one. Then show the user and wait for a yes.")
    sys.exit(0 if ok else 1)


def finger(P):
    h = hashlib.sha256()
    for s in plan(P):
        f = P / f"05_test_photos/shot_{int(s['id']):02d}.png"
        if not f.exists():
            sys.exit(f"{f.name} is missing. Run 'stills' first.")
        h.update(f.read_bytes())
    return h.hexdigest()[:16]


def c_approve(a):
    P = project(a)
    if len(a.words.strip()) < 2:
        sys.exit("Put the user's own words in --words, for example --words \"approved, go ahead\".")
    (P / "05_test_photos/approval.json").write_text(json.dumps(dict(stills=finger(P), user_said=a.words, at=datetime.datetime.now().isoformat(timespec="minutes")), ensure_ascii=False, indent=1), "utf-8")
    print("Approval saved. You can run 'draft' now.")


def gate(P):
    f = P / "05_test_photos/approval.json"
    if not f.exists():
        sys.exit("STOP: the user has not approved the test photos. Show the contact sheet, and after a yes run 'approve --words \"...\"'.")
    if json.loads(f.read_text("utf-8"))["stills"] != finger(P):
        sys.exit("STOP: the test photos changed after approval. Show the new photos to the user again.")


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
    for s in plan(P):              # always a fresh draft: the code has usually changed
        if not ids(a) or int(s["id"]) in ids(a):
            for g in range(*T["shots"][str(s["id"])]):
                (D / f"f_{g:04d}.png").unlink(missing_ok=True)
    n = frames_todo(P, D, a.step, ids(a), T)
    print(f"Draft: {n} small frames")
    device_note()
    ok = blender(P, "anim", D, workers(a), 2, n, only=a.only, step=a.step, scale=a.scale or 25, samples=a.samples or 16)
    if not ok:
        sys.exit(1)
    finish.motion(P, D, a.step, plan(P), T, ids(a))
    print("Draft video:", finish.video(P, D, P / "06_renders/draft.mp4", a.step, T))
    print("Look at the strips (strip_XX.png) yourself. Fix shots marked JERK or NEARLY STILL and redo only those: draft --only N")


def c_render(a):
    import finish
    P = project(a)
    gate(P)
    T, D = tl(P), P / "06_renders/frames"
    D.mkdir(parents=True, exist_ok=True)
    n = frames_todo(P, D, 1, ids(a), T)
    print(f"Full render: {n} frames left (of {T['frames']}). If it stops, run the same command again.")
    if not n:
        return
    device_note()
    print("Keep the computer awake (turn sleep off).")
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
    print("To change the breaks, move the '|' marks in 02_script/captions.txt.")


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
    print("Look at 07_final/parts/captions_check.png yourself. Ask the user to listen to the sound.")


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
    p.add_argument("--title")
    p.add_argument("--seconds", type=int, help="length the user asked for")
    p.add_argument("--voice", help="edge-tts voice name")
    p.add_argument("--rate", help="speaking speed, for example --rate=+20%%")
    add("analyze", c_analyze).add_argument("--every", type=float, help="take a frame every N seconds of video")
    add("style", c_style).add_argument("--frame", nargs="+", help="the best 1-4 frames of the reference (recommended)")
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
    add("final", c_final).add_argument("--draft", action="store_true", help="check captions and sound on the draft frames")
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
