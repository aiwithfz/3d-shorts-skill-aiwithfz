"""The 3D objects of this reel. Each function builds one object and returns it (near the origin, ~2 units big).

See them alone:    reel.py objects
Tools and recipes: references/object-recipes.md in the skill
"""
from kit import *


def sample():
    return cube("box", 1.4, plastic("box", "main"))


OBJECTS = {"sample": sample}      # name -> function
