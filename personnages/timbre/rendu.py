"""Rendus. Usage : python rendu.py <dossier> <largeur> <hauteur> <échantillons> <vue>...   vue = nom[+fil]"""
import math
import os
import sys
import bpy
from mathutils import Matrix, Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timbre
from outils import Nodes, srgb


def area(loc, target, size, power, color):
    li = bpy.data.lights.new('Lumiere', 'AREA')
    li.size, li.energy, li.color = size, power, srgb(color)[:3]
    ob = bpy.data.objects.new('Lumiere', li)
    ob.location = loc
    ob.rotation_euler = (V(target) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(ob)
    return ob


def studio(az):
    R = Matrix.Rotation(az, 3, 'Z')
    P = lambda *p: R @ V(p)
    return [area(P(-2.6, -3.8, 4.2), (0, 0, 1.2), 2.0, 150, '#FFF3E0'), area(P(3.4, -3.0, 1.6), (0, 0, 1.0), 3.0, 38, '#C9D6FF'),
            area(P(2.6, 2.8, 3.4), (0, 0, 1.4), 1.2, 120, '#B9A0FF')]


def camera(az, h, target, dist, lens):
    cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    cam.data.lens = lens
    cam.location = Matrix.Rotation(az, 3, 'Z') @ V((0, -dist, h))
    cam.rotation_euler = (V(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def setup(w, h, samples):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = samples, True, 3
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.view_settings.view_transform = 'Standard'
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    w_ = bpy.data.worlds.new('Monde')
    sc.world = w_
    w_.use_nodes = True
    w_.node_tree.nodes['Background'].inputs[0].default_value = srgb('#CDD2FF')
    w_.node_tree.nodes['Background'].inputs[1].default_value = 0.34


def wires(coll, thick=0.0042):
    """Copie filaire bleu nuit par-dessus le modèle, comme l'affichage « wireframe on shaded »."""
    m = bpy.data.materials.new('Fil')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    e, o = nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeOutputMaterial')
    e.inputs[0].default_value = srgb('#14146E')
    nt.links.new(e.outputs[0], o.inputs[0])
    out = []
    for ob in [o for o in coll.objects if o.type == 'MESH']:
        c = ob.copy()
        c.data = ob.data.copy()
        c.data.materials.clear()
        c.data.materials.append(m)
        c.data.polygons.foreach_set('material_index', [0] * len(c.data.polygons))
        w = c.modifiers.new('Fil', 'WIREFRAME')
        w.thickness, w.use_even_offset, w.use_boundary = thick, False, True
        bpy.context.scene.collection.objects.link(c)
        out.append(c)
    return out


VIEWS = {'face': 0, 'dos': 180, 'cote': 90, 'cote2': -90, 'tq': -24, 'tq2': 27, 'dtq': 150, 'hero': -12, 'tampon': 24}

if __name__ == '__main__':
    out, (w, h, s) = sys.argv[1], [int(x) for x in sys.argv[2:5]]
    rig, coll, M = timbre.build()
    setup(w, h, s)
    fil = None
    for v in sorted(sys.argv[5:], key=lambda v: ('hero' in v, '+fil' in v)):
        name = v.split('+')[0]
        if '+fil' in v and not fil:
            fil = wires(coll)
        az = math.radians(VIEWS[name])
        if name == 'hero':
            timbre.pose_hero(rig)
        aim = (1.25, 0, .37) if name == 'tampon' else (0, 0, 1.18)
        tmp = studio(az) + [camera(az, 1.15, (0.06, 0, 1.24), 7.2, 78) if name == 'hero' else camera(az, 1.75 if name != 'tampon' else 1.3, aim, 8.0, 84)]
        for o in bpy.context.scene.objects:
            if o.type == 'MESH':
                tampon = o.name.startswith('Tampon')
                o.hide_render = name != 'hero' and tampon != (name == 'tampon')
        bpy.context.scene.render.filepath = os.path.abspath(os.path.join(out, v.replace('+', '_') + '.png'))
        bpy.ops.render.render(write_still=True)
        for o in tmp:
            bpy.data.objects.remove(o)
