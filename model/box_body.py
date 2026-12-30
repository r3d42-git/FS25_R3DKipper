"""Pressed drop sides for the three-way tipper, modelled closed in GIANTS space.

Dimensions in metres. The three top hinge axes run through the centres of
the end bearings. The centre pair of side locks travels with the two joined
leaves so the opening is unobstructed when unloading sideways.
"""
def pivots(half):
    return {'Left': (1.255, 3.135, 0), 'Right': (-1.255, 3.135, 0),
            'Rear': (0, 3.135, -half-.055)}


PIVOTS = pivots(4.2)
EXTENSION = .50
SIDE_RIBS = tuple(s*u for s in (-1, 1) for u in (.452, 2.10, 3.748))
END_RIBS = (-.820, 0, .820)


class Wall:
    """Local coordinates along the panel, height, depth from the load face."""
    def __init__(self, g, side, sign, half):
        self.g, self.side, self.sign = g, side, sign
        self.half = half
        self.end = half if side else 1.2

    def point(self, u, y, d):
        if self.side:
            return self.sign * (1.2 + d), y, u
        return u, y, self.sign * (self.half + d)

    def box(self, u, y, d, length, height, depth, bevel=0, mat='panel'):
        size = (depth, height, length) if self.side else (length, height, depth)
        self.g.box(mat, self.point(u, y, d), size, bevel)

    def pin(self, start, end, radius, mat='panel', sides=10):
        self.g.rod(mat, self.point(*start), self.point(*end), radius, sides)

    def bolt(self, u, y, d, r=.011):
        self.pin((u, y, d-.002), (u, y, d+.005), r, 'silver', 6)

    def plate(self, outline, start, end, mat='panel'):
        """Extrude a convex outline in the plane of the wall, including mirrors."""
        points = list(outline)
        area = sum(a[0]*b[1] - b[0]*a[1] for a, b in zip(points, points[1:] + points[:1]))
        if area * self.sign * (-1 if self.side else 1) < 0:
            points.reverse()
        inner, outer = [[self.point(u, y, d) for u, y in points] for d in (start, end)]
        self.g.face(mat, reversed(inner))
        self.g.face(mat, outer)
        for i in range(len(points)):
            self.g.face(mat, (inner[i-1], inner[i], outer[i], outer[i-1]))

    def boards(self, a, b, extension=False):
        # A recessed tongue closes each groove between the pressed profiles.
        u, length = (a+b)/2, b-a
        base, count, pitch = (3.18, 2, .170) if extension else (1.685, 5, .270)
        lift = EXTENSION if extension else 0
        for i in range(count):
            self.box(u, base + (i+.5)*pitch, .017, length, pitch, .034, .0045)
        self.box(u, base+count*pitch/2, .017, length-.006, count*pitch+.005, .022)
        self.box(u, 3.080+lift, .031, length, .120, .062, .007)
        self.box(u, 3.023+lift, .047, length-.005, .017, .029, .003)
        if extension:
            # Leave 120 mm at each corner clear of the lower hinge sleeve.
            clearance = .120 if self.side or self.sign < 0 else 0
            lo = max(a, -self.end+clearance)
            hi = min(b, self.end-clearance)
            self.box((lo+hi)/2, 3.165, .019, hi-lo, .046, .038, .002)
        else:
            self.box(u, 1.680, .023, length, .050, .046, .003)
        for pos in (a+.022, b-.022):
            self.box(pos, (base+3.025+lift)/2, .039, .044, 3.025+lift-base, .017, .003)

    def rib(self, u, bottom=1.665, hinge=True):
        # The folded reinforcing strap flares into a circular bottom knuckle.
        self.box(u, (bottom+3.028)/2, .039, .074, 3.028-bottom, .016, .003)
        self.plate([(u-.023, bottom), (u+.023, bottom), (u+.023, 2.992),
                    (u+.015, 3.019), (u-.015, 3.019), (u-.023, 2.992)], .045, .063)
        if not hinge:
            return
        self.plate([(u-.041, bottom), (u+.041, bottom), (u+.023, bottom+.082),
                    (u-.023, bottom+.082)], .042, .069)
        for x, width, radius, mat in ((0, .079, .032, 'panel'),
                                      (-.056, .025, .026, 'panel'),
                                      (.056, .025, .026, 'panel'),
                                      (0, .151, .014, 'steel')):
            self.pin((u+x-width/2, bottom, .055), (u+x+width/2, bottom, .055),
                     radius, mat, 12)
        self.bolt(u, bottom+.107, .063)

    def corner_hinges(self):
        gate = ('Left' if self.sign > 0 else 'Right') if self.side else 'Rear'
        y = PIVOTS[gate][1]
        for s in (-1, 1):
            u = s*(self.end-.054)
            self.plate([(u-.048, y-.014), (u-.048, y-.207), (u-.030, y-.227),
                        (u+.030, y-.227), (u+.048, y-.207), (u+.048, y-.014)], .033, .067)
            for offset in (.193, .134):
                self.bolt(u, y-offset, .067)
            self.pin((s*(self.end-.105), y, .055),
                     (s*(self.end-.012), y, .055), .032, sides=14)
            # Keep the exposed end of the pin with the moving sleeve. The
            # fixed bearing sits beyond the gate's end face at every angle.
            self.pin((s*(self.end-.112), y, .055),
                     (s*(self.end-.0005), y, .055), .013, 'steel')
            self.g.part('Bed')
            self.pin((s*(self.end+.006), y, .055),
                     (s*(self.end+.066), y, .055), .034, sides=14)
            self.g.part(gate)

    def upper_rib(self, u):
        # The strap stops above the moving top rail.
        self.box(u, 3.349, .039, .074, .352, .016, .003)
        self.box(u, 3.349, .054, .046, .347, .018, .003)
        for y in (3.205, 3.489):
            self.bolt(u, y, .063)

    def corner_brackets(self):
        # Gussets tie the fixed extension to the posts above the bearings.
        for s in (-1, 1):
            self.plate([(s*(self.end+du), y) for du, y in
                        ((-.115, 3.620), (.055, 3.620), (.055, 3.390),
                         (-.014, 3.390), (-.115, 3.533))], .033, .075)
            self.bolt(s*(self.end-.077), 3.582, .075, .013)
            self.bolt(s*(self.end+.029), 3.444, .075, .013)

    def catches(self):
        # Facing fork plates and over-centre toggle handles at the centre seam.
        self.box(0, 2.400, .031, .104, 1.480, .060, .005)
        for s in (-1, 1):
            self.box(.044*s, 2.377, .059, .017, 1.445, .018, .003)
            self.plate([(s*u, y) for u, y in ((.058, 2.84), (.126, 2.84), (.147, 2.864),
                                               (.147, 3.133), (.058, 3.133))], .033, .068)
            self.box(.026*s, 3.070, .067, .031, .314, .022, .005)
            self.pin((.022*s, 3.066, .073), (.106*s, 3.084, .073), .013)
            self.pin((.099*s, 3.080, .075), (.097*s, 2.914, .075), .012)
            self.pin((.097*s, 2.914, .075), (.070*s, 2.896, .075), .012)
            for y in (2.87, 3.084):
                self.bolt(.103*s, y, .082, .013)
            self.bolt(.026*s, 3.162, .078)
        self.box(0, 1.697, .066, .115, .085, .020, .003)

    def sill(self, ribs, trim=0):
        # Fixed lower rebate and stepped sockets below the centre and corners.
        n = self.end
        self.box(0, 1.624, .010, 2*n, .059, .020, .003, 'rubber')
        self.box(0, 1.588, .022, 2*n, .080, .056, .006)
        self.box(0, 1.619, .043, 2*n, .022, .034, .003)
        for u in ribs:
            self.plate([(u-.075, 1.582), (u+.075, 1.582),
                        (u+.099, 1.626), (u-.099, 1.626)], .044, .067)
        for s in (-1, 1):
            self.plate([(s*(n-.26), 1.624), (s*(n+.062), 1.624),
                        (s*(n+.062), 1.466), (s*(n-.068), 1.466)], .004, .056)
        if self.side:
            self.plate([(-.313, 1.622), (.313, 1.622),
                        (.181, 1.465+trim), (-.181, 1.465+trim)], .003, .055)
            self.box(0, 1.551+trim/2, .058, .104, .177-trim, .022, .004)


def subframe(g, half, beams):
    g.part('Bed')
    g.box('frame', (0, 1.635, 0), (2.40, .030, 2*half), .003)
    for s in (-1, 1):
        # Inverted channels with flanges around a central ram opening.
        for x, width, height in ((.46, .194, .16), (1.156, .088, .112)):
            g.box('frame', (s*x, 1.62-height/2, 0), (.027, height, 2*half))
            for y in (1.612, 1.628-height):
                g.box('frame', (s*x, y, 0), (width, .016, 2*half), .002)
        for z in beams:
            g.box('frame', (0, 1.564, s*z), (2.38, .112, .066), .005)
            g.box('frame', (0, 1.511, s*z), (2.38, .013, .106), .002)
        g.box('frame', (s*.808, 1.564, 0), (.711, .112, .066), .004)
        for z in (-half-.035, half+.035):
            g.box('panel', (s*1.235, 2.298, z), (.070, 1.672, .070), .005)
            g.box('panel', (s*1.235, 3.148, z), (.018, .127, .045), .004)


def build(g, half=4.2, ribs=SIDE_RIBS, beams=(.72, 1.42, 2.12, 2.82, 3.52, 4.146), *, trim=0):
    subframe(g, half, beams)
    for s, name in ((1, 'Left'), (-1, 'Right')):
        wall = Wall(g, True, s, half)
        g.part('Bed')
        wall.sill(ribs, trim)
        g.part(name)
        wall.boards(-half+.004, -.050)
        wall.boards(.050, half-.004)
        for u in ribs:
            wall.rib(u)
        wall.catches()
        wall.corner_hinges()

    rear = Wall(g, False, -1, half)
    g.part('Bed')
    rear.sill(END_RIBS)
    rear.box(0, 1.541, .024, 2.40, .162, .053, .004)
    g.part('Rear')
    rear.boards(-1.196, 1.196)
    for u in END_RIBS:
        rear.rib(u)
    rear.corner_hinges()
    for s in (-1, 1):
        # Horizontal latch handles just below the top rail on the tailboard.
        rear.plate([(s*u, y) for u, y in ((.925, 2.825), (1.15, 2.825),
                                            (1.15, 2.95), (.948, 2.95))], .033, .051)
        rear.pin((s*.957, 2.911, .059), (s*1.137, 2.876, .074), .014)
        rear.pin((s*.957, 2.911, .059), (s*.957, 2.864, .059), .014)
        rear.bolt(s*1.134, 2.876, .082, .014)
        rear.bolt(s*.961, 2.855, .057)

    g.part('Bed')
    front = Wall(g, False, 1, half)
    front.boards(-1.20, 1.20)
    front.box(0, 1.618, .027, 2.404, .312, .062, .004)
    for s in (-1, 1):
        front.rib(.465*s, 1.55, hinge=False)
        for u, y, h in ((.465, 1.59, .08), (1.028, 1.816, .38)):
            front.plate([(s*(u+du), y+dy*h) for du, dy in
                         ((-.045, -.5), (.045, -.5), (.045, .39), (.020, .5), (-.045, .5))],
                        .031, .088)
        front.pin((s*1.185, 1.61, .075), (s*1.185, 2.276, .075), .012)
        for y in (1.717, 2.063):
            front.box(s*1.185, y, .059, .075, .044, .048, .004)
        front.box(s*1.185, 2.275, .075, .037, .182, .030, .006)


def build_extension(g, half=4.2, ribs=SIDE_RIBS):
    """Fixed 500 mm collar. All four Top groups belong directly to Bed."""
    g.part('TopBed')
    front = Wall(g, False, 1, half)
    front.boards(-1.20, 1.20, extension=True)
    front.corner_brackets()
    for s in (-1, 1):
        front.upper_rib(s*.465)
        for z in (-half-.035, half+.035):
            g.box('panel', (s*1.235, 3.39, z), (.070, EXTENSION, .070), .005)

    for s, name in ((1, 'TopLeft'), (-1, 'TopRight')):
        g.part(name)
        wall = Wall(g, True, s, half)
        wall.boards(-half+.004, -.050, extension=True)
        wall.boards(.050, half-.004, extension=True)
        # A pocket clears the two projecting tabs through their full swing.
        wall.box(0, 3.438, .031, .104, .404, .060, .005)
        for x in (-.044, .044):
            wall.box(x, 3.437, .059, .017, .377, .018, .003)
        wall.box(0, 3.574, .060, .241, .088, .023, .006)
        for x in (-.092, .092):
            wall.bolt(x, 3.574, .0715, .013)
        for u in ribs:
            wall.upper_rib(u)
        wall.corner_brackets()

    g.part('TopRear')
    rear = Wall(g, False, -1, half)
    rear.boards(-1.196, 1.196, extension=True)
    for u in END_RIBS:
        rear.upper_rib(u)
    rear.corner_brackets()
