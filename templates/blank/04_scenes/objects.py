"""Is reel ki 3D cheezein. Har function ek cheez banata hai aur usi ko lautata hai (origin ke paas, ~2 unit bada).

Akele dekhna:  reel.py objects
Tools aur recipe:  skill ke references/object-recipes.md
"""
from kit import *


def namoona():
    return cube("dabba", 1.4, plastic("dabba", "main"))


OBJECTS = {"namoona": namoona}      # naam -> function
