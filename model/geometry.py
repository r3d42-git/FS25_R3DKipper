"""Blender geometry in GIANTS world coordinates (Y up, +Z forwards)."""
from collections import defaultdict
from math import cos, sin, tau
import bmesh
from mathutils import Vector

COLORS = dict(lime=(.7339,.8491,.1304), pine=(.1134,.1334,.0607),
              black=(.013,.016,.018), rubber=(.024,.027,.029), steel=(.154,.17,.18),
              silver=(.62,.65,.66), white=(.91,.92,.89), amber=(1,.25,.015),
              red=(.66,.018,.012), lamp=(.76,.81,.8), grey=(.055,.065,.072),
              glass=(.14,.28,.29,.16), ivory=(.6482,.6423,.5483))

COLORS.update(litLens=(1,.94,.79),cap=COLORS['lime'],wing=COLORS['lime'],edge=COLORS['pine'],
              letter=COLORS['black'],tank=COLORS['black'],
              grille=COLORS['lime'],roofTrim=COLORS['pine'])

class Geometry:
    def __init__(self):
        self.parts = defaultdict(list)
        self.part('Aufbau')

    def part(self, name, anchor=2):
        self.current = (anchor, name)

    def face(self, mat, points):
        points = list(map(Vector, points))
        for i in range(1,len(points)-1):
            a,b,c = points[0],points[i],points[i+1]
            n = (b-a).cross(c-a)
            if n.length > 1e-10:
                self.parts[self.current,mat].append((a,b,c,n.normalized()))

    def box(self, mat, center, size, bevel=0, angle=0):
        mesh = bmesh.new()
        bmesh.ops.create_cube(mesh, size=1)
        for v in mesh.verts:
            v.co = Vector([a*b for a,b in zip(v.co,size)])
        if bevel:
            bmesh.ops.bevel(mesh, geom=list(mesh.edges), offset=min(bevel,min(size)*.45),
                            segments=1, affect='EDGES')
        for f in mesh.faces:
            points=[]
            for v in f.verts:
                x,y,z = v.co
                points.append(Vector(center)+Vector((x,y*cos(angle)-z*sin(angle),
                                                     y*sin(angle)+z*cos(angle))))
            self.face(mat,points)
        mesh.free()

    def rod(self, mat, start, end, radius, sides=12):
        a,b = Vector(start),Vector(end)
        axis=(b-a).normalized()
        u=axis.orthogonal().normalized()*radius
        v=axis.cross(u)
        ring=[u*cos(tau*i/sides)+v*sin(tau*i/sides) for i in range(sides)]
        for i,r in enumerate(ring):
            s=ring[i-1]
            self.face(mat,[a+s,a+r,b+r,b+s])
        self.face(mat,[a+r for r in reversed(ring)])
        self.face(mat,[b+r for r in ring])
