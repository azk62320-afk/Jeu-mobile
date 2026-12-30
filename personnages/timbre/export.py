"""Produit timbre.blend (pièces éditables + squelette) et timbre.glb (un seul maillage, une seule texture) pour le jeu.
Usage : python export.py [taille_texture]"""
import os
import sys
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import timbre

SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 1024
rig, coll, M = timbre.build()
sc = bpy.context.scene

# 1. fichier Blender : pièces séparées et nommées, matériaux procéduraux, poids et os
sc.render.engine = 'CYCLES'
sc.view_settings.view_transform = 'Standard'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'timbre.blend'), compress=True)


def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    objs[0].name = objs[0].data.name = name
    return objs[0]


# 2. version jeu : tout est fusionné, déplié et peint dans une texture
parts = [o for o in coll.objects if o.type == 'MESH']
body = join([o for o in parts if not o.name.startswith('Tampon')], 'Timbre')
prop = [o for o in coll.objects if o.name == 'Tampon_Mesh'][0]
bpy.ops.object.select_all(action='DESELECT')
for o in (body, prop):
    o.select_set(True)
    o.data.uv_layers.new(name='UV')
bpy.context.view_layer.objects.active = body
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.003, area_weight=0.3)
bpy.ops.object.mode_set(mode='OBJECT')

img = bpy.data.images.new('timbre_texture', SIZE, SIZE)
for m in {s.material for o in (body, prop) for s in o.material_slots}:
    nt = m.node_tree
    e = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(nt.nodes['PAINT'].outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], nt.nodes['Material Output'].inputs[0])
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = img
    nt.nodes.active = t
sc.cycles.samples = 12
sc.render.bake.margin = 4
bpy.ops.object.bake(type='EMIT')

atlas = bpy.data.materials.new('Timbre')
atlas.use_nodes = True
nt = atlas.node_tree
b = nt.nodes['Principled BSDF']
t = nt.nodes.new('ShaderNodeTexImage')
t.image = img
nt.links.new(t.outputs[0], b.inputs['Base Color'])
b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = 0.75, 0.0
for o in (body, prop):
    o.data.materials.clear()
    o.data.materials.append(atlas)
    o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons))
    for n in ('rest', 'convexe'):
        if n in o.data.attributes:
            o.data.attributes.remove(o.data.attributes[n])
img.filepath_raw = os.path.join(HERE, 'timbre_texture.png')
img.file_format = 'PNG'
img.save()
bpy.ops.object.select_all(action='DESELECT')
for o in (rig, body, prop, bpy.data.objects['Tampon']):
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, 'timbre.glb'), use_selection=True, export_format='GLB', export_animations=False,
                          export_image_format='AUTO')
os.remove(img.filepath_raw)                      # la texture est incluse dans le .glb
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
print('triangles : corps', tri(body), 'tampon', tri(prop), '| os', len(rig.data.bones))
