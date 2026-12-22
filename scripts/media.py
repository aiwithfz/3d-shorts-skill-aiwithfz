"""Small ffmpeg jobs: file info, frames, loudness."""
import json
import re
import subprocess

import numpy as np

from tools import need, run


def info(f):
    """No ffprobe needed: reads the text printed by ffmpeg -i."""
    t = run([need("ffmpeg"), "-hide_banner", "-i", f]).stderr
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", t)
    v = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", t)
    r = re.search(r"([\d.]+) fps", t)
    return dict(sec=int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3]) if d else 0, w=int(v[1]) if v else 0, h=int(v[2]) if v else 0, fps=float(r[1]) if r else 0)


def ff(*args, cwd=None):
    r = run([need("ffmpeg"), "-v", "error", "-y", *args], cwd=cwd)
    if r.returncode:
        raise SystemExit("ffmpeg stopped:\n" + r.stderr[-1500:])


def audio(f, sr, af=None):
    r = subprocess.run([need("ffmpeg"), "-v", "error", "-i", str(f), "-ac", "1", "-ar", str(sr), *(["-af", af] if af else []), "-f", "f32le", "-"], capture_output=True)
    if r.returncode:
        raise SystemExit("Could not open the audio:\n" + r.stderr.decode("utf-8", "replace")[-800:])
    return np.frombuffer(r.stdout, np.float32).copy()


def small_frames(f, fps, w=90, h=160):
    """Small RGB frames of the video in memory: (n, h, w, 3)"""
    r = subprocess.run([need("ffmpeg"), "-v", "error", "-i", str(f), "-vf", f"fps={fps},scale={w}:{h}", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, h, w, 3).astype(np.float32)


def lufs(f):
    """(loudness LUFS, true peak dB)"""
    t = run([need("ffmpeg"), "-hide_banner", "-i", f, "-af", "loudnorm=print_format=json", "-f", "null", "-"]).stderr
    j = json.loads(t[t.rindex("{"):t.rindex("}") + 1])
    return float(j["input_i"]), float(j["input_tp"])
