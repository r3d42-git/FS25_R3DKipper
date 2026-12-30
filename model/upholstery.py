"""Procedural houndstooth upholstery with a 136 mm repeat."""

from array import array
from math import cos, tau
from random import Random

SIZE = 512


def uv(x, y, z):
    return x / .136, (y - z) / .136


def weave():
    """Return RGBA pixels in Blender row order, using only the standard library."""
    rng = Random(1860)
    rgba = array('f')
    dark_rgb = (62, 29, 19)
    light_rgb = (219, 123, 54)
    grain = [.94 - .055*cos(tau*i/16) - .04*cos(tau*i/4) for i in range(SIZE)]
    for y in reversed(range(SIZE)):
        weft = (y // 16) % 8
        for x in range(SIZE):
            warp = (x // 16) % 8
            top = (warp - weft) % 4 < 2
            color = dark_rgb if (warp if top else weft) < 4 else light_rgb
            shade = grain[x if top else y] + rng.gauss(0, .049)
            rgba.extend(min(255, max(0, int(channel*shade))) / 255 for channel in color)
            rgba.append(1)
    return rgba
