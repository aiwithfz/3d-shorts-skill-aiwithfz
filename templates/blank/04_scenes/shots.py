"""Har shot_XX(t, s) us pal ka POORA scene banata hai. t = 0..1 shot ke andar, s = second.

Frame ka kram maayne nahi rakhta: koi bhi frame akela render ho sakta hai. Isliye pichhle frame ka kuch yaad mat rakho.
"""
from kit import *
from objects import *


def shot_01(t, s):
    world()
    floor(-.8)
    lights()
    ob = namoona()
    ob.rotation_euler = (0, 0, .5 + 1.2 * s)
    ob.location.z = .15 * math.sin(3 * s)
    camera((0, -6, 1.2), (0, 0, 0))


SHOTS = {1: shot_01}
