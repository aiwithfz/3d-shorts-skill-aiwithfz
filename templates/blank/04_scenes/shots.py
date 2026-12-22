"""Each shot_XX(t, s) builds the WHOLE scene for that moment. t = 0..1 within the shot, s = seconds.

Frame order does not matter: any frame can be rendered on its own. So never rely on anything from the previous frame.
"""
from kit import *
from objects import *


def shot_01(t, s):
    world()
    floor(-.8)
    lights()
    ob = sample()
    ob.rotation_euler = (0, 0, .5 + 1.2 * s)
    ob.location.z = .15 * math.sin(3 * s)
    camera((0, -6, 1.2), (0, 0, 0))


SHOTS = {1: shot_01}
