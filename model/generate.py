"""Generate the editable, road-level R3D-Kipper study in Blender."""

import sys
from math import radians
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import axles
import bed
import cab
import rails_tandem
import rear
import rear_hitch
import tanks
import truck_exhaust
import truck_intake
import truck_pto
import type_badge
import upholstery
from geometry import COLORS, Geometry
from layout import CENTER, DROP, EXTENSION
from mechanics import TOP

ZERO = (0, 0, 0)
BODY_OFFSET = Vector((0, -DROP, CENTER))
FRAME_PAINT = (.043, .051, .062)
LENSES = {'cabHeadlightGlass', 'cabPrism', 'opticGlass', 'cabAmberGlass',
          'rubyGlass', 'amberGlass'}


def axes(point):
    x, y, z = point
    return Vector((x, -z, y))


def collection(name, hidden=False):
    group = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(group)
    group.hide_viewport = group.hide_render = hidden
    return group


def material(key):
    existing = bpy.data.materials.get(key)
    if existing is not None:
        return existing

    bright = key in ('silver', 'steel', 'cabReflector', 'cabMirror', 'cabHeadlightRim',
                     'opticBright', 'opticChrome', 'opticShade', 'truckAluminium')
    roughness = .24 if bright or key in ('panel', 'cabPaint') else .44
    if key in ('cabGlass', 'cabMirror', 'cabReflector'):
        roughness = .09
    if key in LENSES:
        roughness = .035
    metal, roughness = tanks.PBR.get(key, (.85 if bright else .06, roughness))
    color = COLORS[key]
    rgba = (*color, 1.) if len(color) == 3 else color
    mat = bpy.data.materials.new(key)
    mat.diffuse_color, mat.metallic, mat.roughness = rgba, metal, roughness
    if bpy.app.version < (5, 0, 0):
        mat.use_nodes = True
    nodes = mat.node_tree.nodes
    shader = nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = rgba
    shader.inputs['Metallic'].default_value = metal
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Alpha'].default_value = rgba[3]
    if key in LENSES:
        shader.inputs['Transmission Weight'].default_value = 1
        shader.inputs['IOR'].default_value = 1.46
        shader.inputs['Alpha'].default_value = .88
    if key == 'cabCloth':
        image = bpy.data.images.new('Hahnentritt', upholstery.SIZE, upholstery.SIZE)
        image.pixels.foreach_set(upholstery.weave())
        image.pack()
        texture = nodes.new('ShaderNodeTexImage')
        texture.image = image
        mat.node_tree.links.new(texture.outputs['Color'], shader.inputs['Base Color'])
        shader.inputs['Roughness'].default_value = .83
    return mat


def mesh(group, name, key, vertices, faces, *, parent=None, location=ZERO):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.materials.append(material(key))
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    obj.parent = parent
    obj.location = location
    return obj


def averaged_normals(triangles):
    adjacent = {}
    for a, b, c, normal in triangles:
        for point in (a, b, c):
            adjacent.setdefault(tuple(point), set()).add(tuple(normal))
    normals = []
    for a, b, c, normal in triangles:
        for point in (a, b, c):
            total = sum((Vector(other) for other in adjacent[tuple(point)]
                         if normal.dot(other) > .986), Vector())
            normals.append(axes(total.normalized()))
    return normals


def emit(group, part, key, triangles, *, anchor=ZERO, placement=ZERO, parent=None):
    points = {}
    faces = [tuple(points.setdefault(tuple(p), len(points)) for p in (a, b, c))
             for a, b, c, _ in triangles]
    center = Vector(anchor)
    vertices = [axes(Vector(p) - center) for p in points]
    obj = mesh(group, part + '_' + key, key, vertices, faces,
               parent=parent, location=axes(placement))

    smooth = ((part, key) in {('Fahrerhaus', 'cabPaint'), ('Windabweiser', 'cabGasket'),
                              ('Stossfaenger', 'cabGasket'), ('Sonnenblende', 'cabShade')}
              or part in {truck_exhaust.SHORT, truck_exhaust.STACK, truck_exhaust.FLAP,
                          truck_intake.PART, 'Ram'}
              or part.startswith(('Tank', 'Tube')))
    normals = []
    if smooth:
        normals = averaged_normals(triangles)
    elif part == rear_hitch.BALL and key == 'silver':
        normals = [axes(n) for *_, normal in triangles
                   for n in (normal if isinstance(normal, tuple) else (normal,)*3)]
    if normals:
        obj.data.polygons.foreach_set('use_smooth', [True]*len(faces))
        obj.data.normals_split_custom_set(normals)
    if key == 'cabCloth':
        uv = obj.data.uv_layers.new()
        uv.data.foreach_set('uv', [component for a, b, c, _ in triangles
                                   for p in (a, b, c) for component in upholstery.uv(*p)])


def pivot(group, name, road_position, parent=None, parent_position=ZERO, size=.09):
    empty = bpy.data.objects.new(name, None)
    group.objects.link(empty)
    empty.empty_display_type = 'PLAIN_AXES'
    empty.empty_display_size = size
    empty.parent = parent
    empty.location = axes(Vector(road_position) - Vector(parent_position))
    return empty


def truck():
    house = collection('Fahrerhaus 2660')
    fittings = collection('Tanks und Heckanbauteile')
    solo = collection('Zweiachser · Staukisten')
    tandem = collection('Dreiachser · Tandemachse und Kotflügel', hidden=True)
    short = collection('Auspuff · Kurzrohr')
    tall = collection('Auspuff · Hochrohr', hidden=True)
    filter_group = collection('Luftfilter · hochgelegt', hidden=True)

    geometry = Geometry()
    cab.build(geometry, switched=True, badge_types=type_badge.KIPPER_TYPES)
    for ((_, part), key), triangles in geometry.parts.items():
        emit(house, part, key, triangles)

    geometry = Geometry()
    for module in (tanks, rear, rear_hitch, truck_pto, truck_exhaust, truck_intake):
        module.build(geometry)
    axles.toolbox(geometry)
    axles.tandem(geometry)

    rest = (0, 0, -EXTENSION)
    positions = {rear_hitch.RAIL: rest, 'Heckleuchten': rest}
    positions.update({name: (0, height, rear_hitch.Z - EXTENSION)
                      for name, _, _, height, *_ in rear_hitch.HEADS})
    for name in (truck_pto.MOUNT, truck_pto.COVER):
        positions[name] = (0, truck_pto.HIGH, truck_pto.PLANE - EXTENSION)
    positions[truck_exhaust.FLAP] = truck_exhaust.HINGE
    groups = {'Toolbox': solo, 'Tandem': tandem, truck_intake.PART: filter_group,
              truck_exhaust.SHORT: short, truck_exhaust.STACK: tall, truck_exhaust.FLAP: tall}
    for ((_, part), key), triangles in geometry.parts.items():
        emit(groups.get(part, fittings), part, key, triangles, placement=positions.get(part, ZERO))

    for sign, side in ((1, 'links'), (-1, 'rechts')):
        points, faces = rails_tandem.guard(sign)
        guard = mesh(tandem, f'Tandemkotflügel {side}', 'truckRahmenlack', points, faces)
        guard.data.set_sharp_from_angle(angle=radians(55))


def tipper():
    base = collection('Querauflagen und Hydraulik')
    deck = collection('Pritsche · 15.000 l')
    extension = collection('Aufsatz · 20.000 l', hidden=True)
    geometry = Geometry()
    bed.visual(geometry)

    hinges = bed.BODY.pins
    deck_pivot = None
    deck_position = ZERO
    for side in ('Rear', 'Left', 'Right'):
        position = BODY_OFFSET + Vector(hinges[side])
        deck_pivot = pivot(deck, 'Kippachse ' + side, position, deck_pivot, deck_position)
        deck_position = position

    ram_position = BODY_OFFSET + Vector(bed.RAM)
    ram_pivot = pivot(base, 'Zylinderlager', ram_position)
    ram_parts = {'Ram': ram_pivot}
    for stage in range(1, bed.BODY.stages + 1):
        parent = ram_pivot if stage == 1 else ram_parts[f'Tube{stage - 1}']
        ram_parts[f'Tube{stage}'] = pivot(base, f'Zylinderstufe {stage}', ram_position,
                                        parent, ram_position, size=.04)

    anchors = {**bed.BODY.pivots, **{'lock' + k: v for k, v in bed.BODY.catches.items()}}
    wall_pivots = {part: pivot(deck, 'Scharnier ' + part, BODY_OFFSET + Vector(anchor),
                               deck_pivot, deck_position)
                   for part, anchor in anchors.items()}

    for ((_, part), key), triangles in geometry.parts.items():
        if part == 'Chassis':
            emit(base, part, key, triangles, placement=BODY_OFFSET)
        elif part in ram_parts:
            emit(base, part, key, triangles, parent=ram_parts[part])
        elif part in wall_pivots:
            emit(deck, part, key, triangles, anchor=anchors[part], parent=wall_pivots[part])
        else:
            group = extension if part in TOP else deck
            emit(group, part, key, triangles, anchor=hinges['Right'], parent=deck_pivot)


def main():
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError('Start Blender in background mode without a project file.')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    COLORS.update(panel=(.84, .816, .748), frame=FRAME_PAINT, truckRahmenlack=FRAME_PAINT,
                  truckKunststoff=(.019, .025, .029), truckAluminium=(.52, .55, .57),
                  truckGummi=(.024, .027, .029))
    truck()
    tipper()

    for workspace in bpy.data.workspaces:
        for screen in workspace.screens:
            for area in screen.areas:
                if area.type == 'VIEW_3D':
                    view = area.spaces.active
                    view.shading.color_type = 'MATERIAL'
                    view.region_3d.view_distance = 9.5
                    view.region_3d.view_location = (0, -.75, 1.6)
                    view.region_3d.view_rotation = Vector((8, -11, 5)).to_track_quat('Z', 'Y')
                    view.region_3d.view_perspective = 'ORTHO'

    output = HERE.parent / 'build' / 'R3D-Kipper.blend'
    output.parent.mkdir(exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output))
    print(f'R3D-Kipper: {len(scene.collection.children)} collections, {len(scene.objects)} objects')


if __name__ == '__main__':
    main()
