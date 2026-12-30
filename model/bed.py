"""Three-way tipper body and low carrier. Dimensions in metres, Y up, Z forward."""
from layout import DROP

import bed_parts
import box_body
from mechanics import Body

# Keep the original hardware, with two straps per half leaf and the same
# 452 mm setback at both ends. Leave the ram socket clear of the deck beams.
BODY = Body(half=2.10, ram=(0, .79+DROP, -.21), stages=5,
            ribs=(-.452, -1.648, .452, 1.648))
RAM = BODY.ram


def _carrier(g):
    """Two low bolsters, four short stops and the recessed ram cradle.

    No longitudinal subframe. The moving deck carries its own beams. Each
    bolster stands on both FH frame flanges and supports two ball seats.
    """
    g.part('Chassis')
    rail_top = 1.0037 + DROP
    for z in (-2., 1.88):
        # Leave the centre of the rear member free for the PTO carriage.
        if z > 0:
            g.box('frame', (0, 1.306, z), (.816, .093, .106), .006)
        for s in (-1, 1):
            g.box('frame', (s*.414, (rail_top+1.26)/2, z), (.096, 1.26-rail_top, .18), .003)
            g.box('frame', (s*.447, 1.397, z), (.148, .090, .108), .008)
            g.box('rubber', (s*.447, 1.450, z), (.135, .016, .106), .003)
            for x in (.369, .411):
                g.rod('steel', (s*x, 1.25, z+.073), (s*x, 1.27, z+.073), .012, 6)
    for s in (-1, 1):
        # The trunnion blocks tie into the inside of the original rails.
        x, y, z = RAM
        g.box('frame', (s*.287, y+.046, z), (.079, .20, .215), .016)
        g.box('frame', (s*.319, y+.098, z), (.031, .185, .308), .006)
        # Bolt the clevis to the inner web above the longitudinal hoses.
        g.box('frame', (s*.367, y+.136, z), (.112, .091, .263), .006)
        g.rod('steel', (s*.229, y, z), (s*.257, y, z), .062, 24)
        for dz in (-.127, .127):
            for dy in (.009, .135):
                g.rod('steel',(s*.302,y+dy,z+dz),(s*.32,y+dy,z+dz),.013,6)


def visual(g):
    _carrier(g)
    box_body.build(g, BODY.half, BODY.ribs, beams=(.578, 1.053, 1.535, 2.046), trim=.045)
    box_body.build_extension(g, BODY.half, BODY.ribs)
    bed_parts.latches(g, BODY)
    bed_parts.hydraulics(g, BODY, front_seat=1.88)
