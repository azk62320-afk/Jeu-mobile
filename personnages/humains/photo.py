"""Photo de groupe et planches, à partir des .blend.  python photo.py groupe sortie.png hauteur [échantillons]"""
import math
import os
import sys
import bpy
from mathutils import Vector
ICI = os.path.dirname(os.path.abspath(__file__))
QUI = (('malik', 'Malik', -.86, 12, 1.0), ('gaspard', 'Gaspard', .0, 0, 2.2), ('ines', 'Ines', .84, -12, 1.4))


def charger(poses):
    out = []
    for nom, titre, x, angle, t in QUI:
        with bpy.data.libraries.load(os.path.join(ICI, nom, nom + '.blend')) as (a, b):
            b.objects = [o for o in a.objects if o.startswith((titre, 'Squelette_' + titre))]
        obs = list(b.objects)
        rig = next(o for o in obs if o.type == 'ARMATURE')
        for o in obs:
            bpy.context.collection.objects.link(o)
        rig.location.x, rig.rotation_euler.z = x, math.radians(angle)
        rig.show_in_front = False
        rig.hide_render = True
        clip = poses.get(nom)
        if clip:                                                   # chacun son instant : on fige la pose et la mimique
            cles = [o.data.shape_keys for o in obs if o.type == 'MESH' and o.data.shape_keys]
            for bl in [rig] + cles:
                ad = bl.animation_data
                st = next(x for x in ad.nla_tracks if x.name == clip[0]).strips[0]
                act, fente = st.action, st.action_slot
                for y in list(ad.nla_tracks):
                    ad.nla_tracks.remove(y)
                ad.action, ad.action_slot = act, fente
            bpy.context.scene.frame_set(clip[1])
            pose = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
            val = [{k.name: k.value for k in c.key_blocks} for c in cles]
            for bl in [rig] + cles:
                bl.animation_data_clear()
            for b in rig.pose.bones:
                b.matrix_basis = pose[b.name]
            for c, v in zip(cles, val):
                for k in c.key_blocks:
                    k.value = v[k.name]
        rig.rotation_mode = 'XYZ'
        rig.location.x, rig.rotation_euler.z = x, math.radians(angle)
        out += obs
    return out


def studio(h, l, out, n, fond=(.36, .35, .42), cible=(-.02, 0, .93), cadre=2.16, focale=95, sol=True):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = n, True, 4
    sc.cycles.use_adaptive_sampling, sc.cycles.adaptive_threshold = True, .03
    sc.render.resolution_x, sc.render.resolution_y, sc.render.filepath = l, h, out
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('Studio')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*fond, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = .85
    sc.world = w
    for a, e, p, s, c in ((-38, 40, 95, 2.4, (1, .95, .88)), (48, 18, 34, 3, (.88, .90, 1)), (155, 42, 90, 2, (1, .90, .82)), (-150, 30, 40, 2, (.85, .92, 1))):
        d = bpy.data.lights.new('Lampe', 'AREA')
        d.energy, d.size, d.color = p, s, c
        o = bpy.data.objects.new('Lampe', d)
        bpy.context.collection.objects.link(o)
        a, e = math.radians(a), math.radians(e)
        o.location = Vector((0, 0, 1)) + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * 3.6
        o.rotation_euler = (Vector((0, 0, 1)) - o.location).to_track_quat('-Z', 'Y').to_euler()
    if sol:                                                       # fond de studio arrondi
        pr = [(-6, 0), (1.6, 0), (2.3, .12), (2.85, .45), (3.2, 1.0), (3.3, 1.7), (3.3, 7)]
        V = [(x, y, z) for y, z in [(b if b < 0 else b + 3, c) for b, c in pr] for x in (-30, 30)]
        me = bpy.data.meshes.new('Fond')
        me.from_pydata(V, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pr) - 1)])
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        ma = bpy.data.materials.new('Fond')
        ma.use_nodes = True
        b = ma.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value, b.inputs['Roughness'].default_value = (*fond, 1), 1
        me.materials.append(ma)
        bpy.context.collection.objects.link(bpy.data.objects.new('Fond', me))
    c = bpy.data.cameras.new('Photo')
    c.sensor_fit, c.sensor_height, c.lens = 'VERTICAL', 24, focale
    o = bpy.data.objects.new('Photo', c)
    bpy.context.collection.objects.link(o)
    o.location = Vector(cible) + Vector((0, -1, .06)).normalized() * cadre * focale / 24
    o.rotation_euler = (Vector(cible) - o.location).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = o
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    out, h = os.path.abspath(sys.argv[2]), int(sys.argv[3])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    charger(dict(malik=('Emotions', 70), gaspard=('Salut', 40), ines=('Emotions', 24)))
    bpy.context.scene.frame_set(1)
    bpy.context.scene.frame_set(0)
    studio(h, int(h * 1.42), out, int(sys.argv[4]) if len(sys.argv) > 4 else 32)
