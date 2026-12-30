"""Produit <personnage>.blend (pièces éditables + squelette) et <personnage>.glb (un seul maillage, une seule texture).
Usage : python export.py <personnage> [taille_texture]"""
import importlib
import os
import sys
import bpy
import bmesh

WHO = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, WHO)
sys.path[:0] = [HERE, OUT]
perso = importlib.import_module(WHO)

SIZE = int(sys.argv[2]) if len(sys.argv) > 2 else 1024
rig, coll, M = perso.build()
sc = bpy.context.scene

# 1. fichier Blender : pièces séparées et nommées, matériaux procéduraux, poids et os
sc.render.engine = 'CYCLES'
sc.view_settings.view_transform = 'Standard'
bpy.context.preferences.filepaths.save_version = 0     # pas de copie .blend1
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, WHO + '.blend'), compress=True)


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
body = join([o for o in parts if not o.name.startswith(perso.ACCESSOIRE)], perso.NOM)
prop = [o for o in coll.objects if o.name == perso.ACCESSOIRE + '_Mesh'][0]
bpy.ops.object.select_all(action='DESELECT')
for o in (body, prop):
    o.select_set(True)
    o.data.uv_layers.new(name='UV')
bpy.context.view_layer.objects.active = body
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_mode(type='FACE')
# un îlot par couleur : la limite entre deux matières suit une arête du maillage et reste nette dans la texture
for i in range(max(len(body.material_slots), len(prop.material_slots))):
    bpy.ops.mesh.select_all(action='DESELECT')
    for o in (body, prop):
        bm = bmesh.from_edit_mesh(o.data)
        for f in bm.faces:
            if f.material_index == i:
                f.select_set(True)
        bmesh.update_edit_mesh(o.data)
    if any(f.select for o in (body, prop) for f in bmesh.from_edit_mesh(o.data).faces):
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0, area_weight=0.3)
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.average_islands_scale()
bpy.ops.uv.pack_islands(margin=0.003, rotate=True)
bpy.ops.object.mode_set(mode='OBJECT')

img = bpy.data.images.new(WHO + '_texture', SIZE, SIZE)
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

atlas = bpy.data.materials.new(perso.NOM)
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
img.filepath_raw = os.path.join(OUT, WHO + '_texture.png')
img.file_format = 'PNG'
img.save()
bpy.ops.object.select_all(action='DESELECT')
for o in (rig, body, prop, bpy.data.objects[perso.ACCESSOIRE]):
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, WHO + '.glb'), use_selection=True, export_format='GLB', export_animations=False,
                          export_image_format='AUTO')
os.remove(img.filepath_raw)                      # la texture est incluse dans le .glb
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
print('triangles : corps', tri(body), 'accessoire', tri(prop), '| os', len(rig.data.bones))
