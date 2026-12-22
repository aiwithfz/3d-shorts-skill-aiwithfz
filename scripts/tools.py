"""Finds Blender, ffmpeg and fonts. Standard library only, so it also runs inside Blender."""
import glob
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
OS = platform.system()          # Windows / Darwin / Linux
MIN_BLENDER = (4, 2)

INSTALL = {
    "blender": {
        "Windows": "winget install -e --id BlenderFoundation.Blender",
        "Darwin": "brew install --cask blender",
        "Linux": "sudo snap install blender --classic",
        "web": "https://www.blender.org/download/",
        "env": "BLENDER_PATH",
    },
    "ffmpeg": {
        "Windows": "winget install -e --id Gyan.FFmpeg",
        "Darwin": "brew install ffmpeg",
        "Linux": "sudo apt install ffmpeg",
        "web": "https://ffmpeg.org/download.html",
        "env": "FFMPEG_PATH",
    },
}


def _dirs(*names):
    return [os.environ[n] for n in names if os.environ.get(n)]


def _version_key(p):
    return [int(x) for x in re.findall(r"\d+", p)]


def _places(tool):
    """Usual install folders for each OS. Newest version first."""
    home, out = str(Path.home()), []
    if tool == "blender":
        if OS == "Windows":
            for d in _dirs("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)"):
                out += glob.glob(os.path.join(d, "Blender Foundation", "*", "blender.exe"))
                out += glob.glob(os.path.join(d, "Steam", "steamapps", "common", "Blender", "blender.exe"))
            for d in _dirs("LOCALAPPDATA"):
                out += glob.glob(os.path.join(d, "Programs", "Blender*", "**", "blender.exe"), recursive=True)
        elif OS == "Darwin":
            out += glob.glob("/Applications/Blender*.app/Contents/MacOS/Blender") + glob.glob(home + "/Applications/Blender*.app/Contents/MacOS/Blender")
        else:
            for d in ("/usr/bin", "/usr/local/bin", "/snap/bin", "/opt/blender*", "/opt/*/blender*", home + "/blender*", home + "/.local/bin"):
                out += glob.glob(d + "/blender")
    else:
        if OS == "Windows":
            for d in _dirs("LOCALAPPDATA"):
                out += glob.glob(os.path.join(d, "Microsoft", "WinGet", "Packages", "*FFmpeg*", "**", "bin", "ffmpeg.exe"), recursive=True)
            for d in _dirs("ProgramFiles", "ProgramData", "USERPROFILE", "SystemDrive"):
                d = d + os.sep
                for sub in (r"ffmpeg*\bin", r"chocolatey\bin", r"scoop\shims"):
                    out += glob.glob(os.path.join(d, sub, "ffmpeg.exe"))
        else:
            out += [p for p in ("/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg", "/usr/bin/ffmpeg", "/snap/bin/ffmpeg") if os.path.exists(p)]
    return sorted({p for p in out if os.path.isfile(p)}, key=_version_key, reverse=True)


def find(tool):
    """Order: environment variable, PATH, usual install folders. None if not found."""
    env = os.environ.get(INSTALL[tool]["env"])
    if env:
        env = env.strip('"')
        if os.path.isdir(env):
            env = os.path.join(env, tool + (".exe" if OS == "Windows" else ""))
        if os.path.isfile(env):
            return env
        print(f"{INSTALL[tool]['env']} is set, but there is no file there. Searching the other places.")
    p = shutil.which(tool)
    if p:
        return p
    found = _places(tool)
    return found[0] if found else None


def how_to_install(tool):
    i = INSTALL[tool]
    return (f"{tool} was not found. How to install it:\n"
            f"  1. In a terminal:  {i.get(OS, i['Linux'])}\n"
            f"  2. or from:        {i['web']}\n"
            f"Already installed somewhere else? Put its full path in the environment variable {i['env']}.")


def need(tool):
    p = find(tool)
    if not p:
        sys.exit(how_to_install(tool))
    return p


def run(cmd, **kw):
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)


def blender_version(path):
    m = re.search(r"Blender (\d+)\.(\d+)(?:\.(\d+))?", run([path, "--version"]).stdout)
    return tuple(int(x or 0) for x in m.groups()) if m else None


def blender_cmd(script, *args):
    return [need("blender"), "-b", "--factory-startup", "--python-exit-code", "3", "-P", str(script), "--", *map(str, args)]


def device():
    """Ask Blender what it will render on. {'type': 'OPTIX'|...|'CPU', 'names': [...]}"""
    r = run(blender_cmd(SKILL / "blender" / "render.py", "--mode", "device"))
    m = re.search(r"^DEVICE (.*)$", r.stdout, re.M)
    if not m:
        sys.exit("Blender ran but could not report a device:\n" + (r.stdout + r.stderr)[-1500:])
    return json.loads(m.group(1))


SLOW = ("No GPU found, so rendering will use the CPU and will be SLOW (usually several times slower than a GPU).\n"
        "Tell the user now. To save time: use --samples 32, keep the video short, or render on a computer with a GPU.")


def free_ram_gb():
    try:
        if OS == "Windows":
            import ctypes

            class M(ctypes.Structure):
                _fields_ = [("n", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in ("total", "avail", "a", "b", "c", "d", "e")]
            m = M()
            m.n = ctypes.sizeof(M)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.avail / 2 ** 30
        if OS == "Linux":
            return int(re.search(r"MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text()).group(1)) / 2 ** 20
    except Exception:
        pass
    return None


# ---------------------------------------------------------------- font
FONTS = {      # use: [(file, family)]
    "Windows": {"heavy": [("seguibl.ttf", "Segoe UI Black"), ("ariblk.ttf", "Arial Black"), ("arialbd.ttf", "Arial")],
                "bold": [("segoeuib.ttf", "Segoe UI"), ("arialbd.ttf", "Arial")]},
    "Darwin": {"heavy": [("Arial Black.ttf", "Arial Black"), ("Arial Bold.ttf", "Arial")],
               "bold": [("Arial Bold.ttf", "Arial")]},
    "Linux": {"heavy": [("NotoSans-Black.ttf", "Noto Sans"), ("DejaVuSans-Bold.ttf", "DejaVu Sans"), ("LiberationSans-Bold.ttf", "Liberation Sans")],
              "bold": [("NotoSans-Bold.ttf", "Noto Sans"), ("DejaVuSans-Bold.ttf", "DejaVu Sans"), ("LiberationSans-Bold.ttf", "Liberation Sans")]},
}


def find_font(kind="bold"):
    """(font file path, family name). REEL_FONT overrides it. (None, 'Sans') if nothing is found."""
    own = os.environ.get("REEL_FONT")
    if own and os.path.isfile(own):
        return own, Path(own).stem
    if OS == "Windows":
        roots = [os.path.join(os.environ.get("WINDIR", r"\Windows"), "Fonts")]
    elif OS == "Darwin":
        roots = ["/System/Library/Fonts/Supplemental", "/Library/Fonts"]
    else:
        roots = ["/usr/share/fonts", "/usr/local/share/fonts", str(Path.home() / ".fonts")]
    for name, fam in FONTS.get(OS, FONTS["Linux"])[kind]:
        for r in roots:
            hit = [os.path.join(r, name)] if OS != "Linux" else glob.glob(os.path.join(r, "**", name), recursive=True)
            if hit and os.path.isfile(hit[0]):
                return hit[0], fam
    return None, "Sans"
