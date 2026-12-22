"""Runs inside Blender. Do not run it directly, scripts/reel.py calls it.

--mode device   : what it will render on
--mode objects  : every object in objects.py alone on a plain stage (to match the look)
--mode stills   : one photo per shot
--mode anim     : frames. Skips finished frames, so it can be stopped and resumed.
"""
import argparse
import json
import math
import os
import random
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
ap = argparse.ArgumentParser()
ap.add_argument("--mode", required=True)
ap.add_argument("--project")
ap.add_argument("--only", default="")
ap.add_argument("--frames", default="")
ap.add_argument("--step", type=int, default=1)
ap.add_argument("--scale", type=int, default=100)
ap.add_argument("--samples", type=int, default=64)
ap.add_argument("--out")
ap.add_argument("--worker", type=int, default=0)
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
if a.project:
    os.environ["REEL_PROJECT"] = str(Path(a.project).resolve())

import bpy
import numpy as np

import kit


def say(*x):
    print(*x, flush=True)


def shoot(s, fp, tag):
    """A frame gets its real name only when complete, so no half-written file is ever left behind.
    Always an absolute path: Blender writes relative paths to the root of the drive."""
    s.render.resolution_percentage, s.cycles.samples, s.cycles.seed = a.scale, a.samples, 7
    tmp = fp.with_name(f"_tmp_{tag}.png")
    s.render.filepath = str(tmp)
    bpy.ops.render.render(write_still=True)
    tmp.replace(fp)


if a.mode == "device":
    k, names = kit.pick_device()
    say("DEVICE " + json.dumps(dict(type=k, names=sorted(set(names)), blender=bpy.app.version_string)))
    sys.exit(0)

P = Path(a.project).resolve()
sys.path.insert(0, str(P / "04_scenes"))
sys.dont_write_bytecode = True
out = Path(a.out).resolve()
out.mkdir(parents=True, exist_ok=True)
fails = 0

if a.mode == "objects":
    import objects
    for name, make in objects.OBJECTS.items():
        if a.only and name not in a.only.split(","):
            continue
        try:
            t0 = time.time()
            s = kit.reset()
            kit.MOVE = None
            np.random.seed(7)
            made = make()
            bpy.context.view_layer.update()
            # fit the object in the frame, whatever its size
            dg = bpy.context.evaluated_depsgraph_get()
            pts = np.array([o.matrix_world @ kit.Vector(c) for o in bpy.context.scene.objects if o.type in ("MESH", "CURVE", "FONT") for c in o.evaluated_get(dg).bound_box])
            lo, hi = pts.min(0), pts.max(0)
            c, r = (lo + hi) / 2, float(np.linalg.norm(hi - lo)) / 2
            kit.world()
            kit.floor(float(lo[2]), fade=(3 * r, 7 * r))
            kit.lights(c, r / 1.3)
            lens = kit.STYLE["camera"]["lens"]
            wide, tall = float(np.hypot(*(hi - lo)[:2])) / 2, float(hi[2] - lo[2]) / 2 + .2 * r
            d = 1.12 * max(wide * lens / 10.125, tall * lens / 18)      # in 9:16 the sensor is 20.25 x 36 mm
            v = kit.Vector((.42, -1, .38)).normalized()
            kit.camera(kit.Vector(c) + v * d, c, focus=kit.Vector(c) + v * r * .5)
            shoot(s, out / f"{name}.png", name)
            say(f"OK {name} {time.time() - t0:.0f}s")
        except Exception:
            fails += 1
            say(f"FAIL {name}\n" + traceback.format_exc())
    say("DONE")
    sys.exit(1 if fails else 0)

import shots

plan = {int(x["id"]): x for x in json.loads((P / "04_scenes/shots.json").read_text("utf-8"))}
TL = json.loads((P / "04_scenes/timeline.json").read_text("utf-8"))
FR, FPS = {int(k): v for k, v in TL["shots"].items()}, TL["fps"]
order = sorted(FR)
want = [int(x) for x in a.only.split(",")] if a.only else order


def build(n, t, move=None):
    s = kit.reset()
    s.render.fps = FPS
    kit.MOVE = move
    random.seed(7)
    np.random.seed(7)
    shots.SHOTS[n](t, t * (FR[n][1] - FR[n][0]) / FPS)      # t = 0..1, the second argument is in seconds
    return s


if a.mode == "stills":
    for n in want:
        try:
            t0 = time.time()
            s = build(n, plan[n].get("still", .6))
            t1 = time.time()
            shoot(s, out / f"shot_{n:02d}.png", f"{n:02d}")
            say(f"OK shot {n}: scene {t1 - t0:.0f}s render {time.time() - t1:.0f}s")
        except Exception:
            fails += 1
            say(f"FAIL shot {n}\n" + traceback.format_exc())
    say("DONE")
    sys.exit(1 if fails else 0)

# ---------------------------------------------------------------- animation
K = 6         # transition length in frames
PAN = {"left": (math.radians(19), 0, 0), "right": (math.radians(-19), 0, 0), "down": (0, math.radians(-31), 0), "up": (0, math.radians(31), 0),
       "in": (0, 0, .62), "out": (0, 0, -.42)}


def cut_of(i):
    """How shot order[i] moves into the next one. 'hard' = plain cut."""
    if not 0 <= i < len(order) - 1:
        return None
    c = plan[order[i]].get("cut", "left")
    return c if c in PAN else None


def pose(n, g):
    """The camera at frame g of shot n: gentle drift + fast transition."""
    f0, f1 = FR[n]
    i = order.index(n)
    u = (g - f0) / max(f1 - 1 - f0, 1)
    o, p0, p1 = plan[n].get("drift", [3, 1.04, .97])
    e = u * u * (3 - 2 * u) * .4 + u * .6
    m = dict(orbit=math.radians(o) * (2 * e - 1), push=p0 + (p1 - p0) * e, panx=0.0, pany=0.0, zoom=1.0)
    c_out, c_in = cut_of(i), cut_of(i - 1) if i else None
    x_out = max(0.0, (g + .5 - (f1 - K)) / K) if c_out else 0
    x_in = max(0.0, 1 - (g + .5 - f0) / K) if c_in else 0
    for x, cut, sg in ((x_out, c_out, 1), (x_in, c_in, -1)):
        if x > 0:
            px, py, z = PAN[cut]
            w = min(x, 1.15) ** 2.6
            m["panx"] += sg * px * w
            m["pany"] += sg * py * w
            # after a zoom-in the new shot would open too wide and show the edges of the scene, hence .6
            m["zoom"] *= math.exp(sg * z * w * (.6 if sg < 0 and z > 0 else 1))
    m["fast"] = x_out > .1 or x_in > .1
    return m


lo, hi = map(int, a.frames.split("-")) if a.frames else (0, TL["frames"] - 1)
for n in want:
    f0, f1 = FR[n]
    for g in range(f0, f1):
        fp, lock = out / f"f_{g:04d}.png", out / f"_lock_{g:04d}"
        if (g - f0) % a.step or not lo <= g <= hi or fp.exists():
            continue
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL))      # is another process already making this frame?
        except FileExistsError:
            continue
        try:
            t0 = time.time()
            if fp.exists():
                continue
            s = build(n, (g - f0) / max(f1 - 1 - f0, 1), lambda k, n=n, g=g: pose(n, g + k))
            shoot(s, fp, f"{g:04d}")
            say(f"FRAME {g} shot {n} {time.time() - t0:.1f}")
        except Exception:
            fails += 1
            say(f"FAIL shot {n} frame {g}\n" + traceback.format_exc())
            break
        finally:
            lock.unlink(missing_ok=True)
say("DONE")
sys.exit(1 if fails else 0)
