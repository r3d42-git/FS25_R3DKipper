"""One pressed tandem mudguard per side, in the coordinates of the truck study."""
from math import cos, sin, radians, tau

from layout import REAR

LEADING = -.518
HEIGHT = .594


def _section():
    # Outside skin, three shallow pressed ribs, rolled returns at both edges.
    # (distance from centreline, radial offset, extra height of pressing)
    edge = [(.575, -.012, 0), (.575, -.007, 0), (.576, -.003, 0),
            (.579, .001, 0), (.583, .003, 0), (.589, .003, 0),
            (.594, .002, 0), (.602, 0, 0), (.616, 0, 0)]
    profile = edge.copy()
    for x in (.724, .925, 1.126):
        profile.extend((x+dx, 0, dy) for dx, dy in (
            (-.042, 0), (-.034, .0008), (-.025, .005), (-.019, .0065),
            (.019, .0065), (.025, .005), (.034, .0008), (.042, 0)))
    profile.extend((1.85-x, h, r) for x,h,r in reversed(edge))
    return profile + [(1.273, -.014, 0), (1.269, -.014, 0), (1.266, -.012, 0),
                      (1.265, -.009, 0), (1.261, -.007, 0), (1.254, -.006, 0),
                      (.596, -.006, 0), (.589, -.007, 0), (.585, -.009, 0),
                      (.584, -.012, 0), (.581, -.014, 0), (.577, -.014, 0)]


def _path():
    # GIANTS +Z points forward. The leading skirt has just 35 mm between
    # the nominal tyre envelope and the rounded end pressing of the tank.
    for y in (.415, .423, .460, .535):
        yield LEADING, y, 0, 0
    for angle in range(0, 91, 3):
        yield LEADING, HEIGHT, angle, max(0, min(1, (angle-12)/30))
    yield REAR, HEIGHT, 90, 1
    for angle in range(93, 181, 3):
        yield REAR, HEIGHT, angle, max(0, min(1, (156-angle)/24))
    # Continue both rolled edges past the lamps to the full-width rubber
    # flap. Ease the inner skin out onto its upper seam at depth 2.433 m.
    for y, setback in ((.554, .001), (.513, .006), (.465, .020),
                       (.427, .038), (.411, .046), (.402, .048)):
        yield REAR-setback, y, 180, 0


def _supports(points, faces, sign):
    """Tie the crown to the existing stay between the tyres and the rail ahead."""
    from mathutils import Vector

    def tube(start, end, radius, sides=12):
        # Build in right-handed Blender coordinates before mirroring.
        a, b = (Vector((x, -z, y)) for x, y, z in (start, end))
        axis = (b-a).normalized()
        u = axis.orthogonal().normalized()*radius
        v = axis.cross(u)
        base = len(points)
        for centre in (a, b):
            for i in range(sides):
                angle = tau*i/sides
                x, y, z = centre + u*cos(angle) + v*sin(angle)
                points.append((sign*x, y, z))
        for i in range(sides):
            p, q = base+i, base+(i+1)%sides
            faces.append((p, q, q+sides, p+sides))
        faces.append(tuple(reversed(range(base, base+sides))))
        faces.append(tuple(range(base+sides, base+2*sides)))

    z = -1.177
    tube((.504, .814, z), (.571, .814, z), .032)
    tube((.548, .814, z), (.548, 1.164, z), .021)
    tube((.548, .922, z), (.812, 1.169, z), .016)
    tube((.520, 1.169, z), (1.221, 1.169, z), .019)
    tube((.544, 1.169, z), (.608, 1.169, z), .024)
    tube((.418, .873, .016), (.598, .873, .016), .017)
    tube((.426, .873, .016), (.456, .873, .016), .044)
    tube((.590, .873, .016), (.607, .873, .016), .013, 6)


def _lamp_carrier(points, faces, sign):
    """Closed backing for the lamps, with side returns and a raised drip rail."""
    def loft(profile, sections):
        base, n = len(points), len(profile)
        for x, inset in sections:
            for depth, y in profile:
                points.append((sign*x, depth-inset*max(0, depth-profile[0][0]), y))
        for i in range(base+n, len(points), n):
            for j in range(n):
                p, q = i+j, i+(j+1)%n
                faces.append((p, q, q-n, p-n))
        faces.extend((tuple(range(base, base+n)), tuple(reversed(range(len(points)-n, len(points))))))

    # The donor rubber is open behind the lamps. Follow the tyre-side
    # contour, bridging the opening to the solid flap below Y=.4073.
    # The rear face seats the lamp bases at 2.444 and the plate at 2.455.
    loft([(2.333, .848), (2.359, .854), (2.439, .848), (2.451, .844),
          (2.459, .834), (2.462, .823), (2.462, .456), (2.461, .432),
          (2.457, .414), (2.452, .405), (2.437, .405), (2.428, .413),
          (2.408, .453), (2.393, .507), (2.386, .565), (2.384, .622),
          (2.378, .676), (2.367, .729), (2.351, .780), (2.335, .820)],
         [(.583, .08), (.585, .035), (.589, .010), (.595, 0),
          (1.255, 0), (1.261, .010), (1.265, .035), (1.267, .08)])
    loft([(2.327, .828), (2.328, .853), (2.341, .870), (2.378, .873),
          (2.531, .856), (2.540, .853), (2.544, .847), (2.544, .831),
          (2.541, .826), (2.535, .824), (2.330, .824)],
         [(.607, .11), (.611, .05), (.618, .015), (.630, 0),
          (1.220, 0), (1.232, .015), (1.239, .05), (1.243, .11)])


def guard(sign):
    """Return one mudguard mesh in Blender road coordinates."""
    section = _section()
    points, faces = [], []
    for z, y, angle, fade in _path():
        a = radians(angle)
        for x, offset, rib in section:
            radius = .599 + offset + fade*rib
            points.append((sign*x, -z-radius*cos(a), y+radius*sin(a)))
    width = len(section)
    for i in range(width, len(points), width):
        for j in range(width):
            p, q = i+j, i+(j+1)%width
            faces.append((p-width, q-width, q, p))
    faces.extend((tuple(reversed(range(width))), tuple(range(len(points)-width, len(points)))))
    _lamp_carrier(points, faces, sign)
    _supports(points, faces, sign)
    if sign < 0:
        faces = [f[::-1] for f in faces]
    return points, faces
