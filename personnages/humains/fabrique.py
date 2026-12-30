"""Assemble un personnage : maillages, texture, squelette, mimiques et animations -> <nom>.blend et <nom>.glb
Usage : python fabrique.py malik|gaspard|ines [taille_texture]"""
import os
import sys
import time
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
T0 = time.time()
from visages import *
from tenues import tenue
from mimiques import mimer, cles_blender, MIMIQUES
import squelette as Sq
import animations as An

ICI = os.path.dirname(os.path.abspath(__file__))


def armature(S, nom):
    """Os de jeu dans Blender."""
    ar = bpy.data.armatures.new('Squelette_' + nom)
    rig = bpy.data.objects.new('Squelette_' + nom, ar)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    enf = {}
    for n, p in Sq.PARENT.items():
        enf.setdefault(p, []).append(n)
    suite = {'Hips': 'Spine', 'Spine2': 'Neck', 'LeftHand': 'LeftHandMiddle1', 'RightHand': 'RightHandMiddle1'}
    for n in Sq.NOMS:
        b = ar.edit_bones.new(n)
        b.head = S.J[n]
        e = suite.get(n) or (enf[n][0] if n in enf and n != 'Head' else None)
        if e:
            b.tail = S.J[e]
        elif n in S.bout:
            b.tail = S.bout[n]
        else:
            b.tail = S.J[n] + np.array([0, -.06, 0])               # orteils
        if (b.tail - b.head).length < .01:
            b.tail = b.head + Vector((0, 0, .03))
        if Sq.PARENT[n]:
            b.parent = ar.edit_bones[Sq.PARENT[n]]
    bpy.ops.object.mode_set(mode='OBJECT')
    ar.display_type = 'STICK'
    rig.show_in_front = True
    return rig


def habiller(p, rig, sol):
    """Poids d'os et remise au sol d'une pièce."""
    o = p.ob
    o.data.transform(Matrix.Translation((0, 0, -sol)), shape_keys=True)
    W = Sq.poids_jeu(p)
    for k in np.nonzero(W.max(0) > 1e-4)[0]:
        g = o.vertex_groups.new(name=Sq.NOMS[k])
        for v in np.unique(np.round(W[:, k], 3)):
            if v > 0:
                g.add(np.nonzero(np.round(W[:, k], 3) == v)[0].tolist(), float(v), 'REPLACE')


def fusion(obs, nom, rig):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    o = obs[0]
    o.name = o.data.name = nom
    o.parent = rig
    m = o.modifiers.new('Squelette', 'ARMATURE')
    m.object = rig
    return o


def courbes(act, bloc, chemin, valeurs, groupe):
    """Écrit des courbes d'animation (images x composantes)."""
    v = np.asarray(valeurs, np.float32)
    v = v[:, None] if v.ndim == 1 else v
    for i in range(v.shape[1]):
        fc = act.fcurve_ensure_for_datablock(bloc, chemin, index=i if v.shape[1] > 1 else 0, group_name=groupe) if v.shape[1] > 1 else act.fcurve_ensure_for_datablock(bloc, chemin, group_name=groupe)
        fc.keyframe_points.add(len(v))
        fc.keyframe_points.foreach_set('co', np.stack([np.arange(len(v)), v[:, i]], -1).astype(np.float32).ravel())
        fc.keyframe_points.foreach_set('interpolation', [1] * len(v))
        fc.update()


def animer(rig, tete, S, nom):
    """Une action par animation : os + mimiques."""
    base = {n: np.array(rig.data.bones[n].matrix_local.to_3x3()) for n in Sq.NOMS}
    rig.animation_data_create()
    cles = tete.data.shape_keys
    cles.animation_data_create()
    for pb in rig.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    for clip in An.CLIPS:
        R, D, M = An.cuire(S, nom, clip)
        act = bpy.data.actions.new(clip)
        act.use_fake_user = True
        rig.animation_data.action = act
        cles.animation_data.action = act
        for k, n in enumerate(Sq.NOMS):
            Bn = base[n]
            q = Sq.Ro.from_matrix(Bn.T @ Sq.Ro.from_quat(R[:, k]).as_matrix() @ Bn).as_quat()[:, [3, 0, 1, 2]]
            for i in range(1, len(q)):
                if q[i] @ q[i - 1] < 0:
                    q[i] = -q[i]
            if np.abs(q - [1, 0, 0, 0]).max() > 1e-4 or n in ('Hips',):
                courbes(act, rig, f'pose.bones["{n}"].rotation_quaternion', q, n)
        courbes(act, rig, 'pose.bones["Hips"].location', D @ base['Hips'], 'Hips')
        for n in cles.key_blocks.keys()[1:]:
            courbes(act, cles, f'key_blocks["{n}"].value', M.get(n, np.zeros(len(D))), 'Mimiques')
        for bloc in (rig, cles):                                  # une piste par animation : l'export réunit corps et visage
            sl = bloc.animation_data.action_slot
            tr = bloc.animation_data.nla_tracks.new()
            tr.name = clip
            st = tr.strips.new(clip, 0, act)
            st.action_slot = sl
            tr.mute = True
    return rig


def fabriquer(nom, taille):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = An.IPS
    V = forme(nom)
    A, C = visage(nom, V), tenue(nom, V)
    P = A + C
    sol = min(p.sol for p in C if hasattr(p, 'sol'))
    for p in P:
        p.objet()
    deplier(P)
    preparer(P)
    im = image(f'{nom}_texture', peindre(P, taille))
    matieres(P, im)
    print('peint %.0f s' % (time.time() - T0), flush=True)
    mimer(A, V)
    cles_blender(A)
    S = Sq.Squelette(V, sol)
    titre = {'malik': 'Malik', 'gaspard': 'Gaspard', 'ines': 'Ines'}[nom]
    rig = armature(S, titre)
    for p in P:
        habiller(p, rig, sol)
    tete = fusion([p.ob for p in sorted(A, key=lambda p: p.nom != 'Tete')], titre + '_Visage', rig)
    corps = fusion([p.ob for p in C], titre + '_Corps', rig)
    for o in (tete, corps):                                       # attributs de travail inutiles dans le jeu
        for a in [a.name for a in o.data.attributes if not a.is_required and not a.name.startswith('.') and a.name not in ('UV', 'sharp_face', 'material_index')]:
            if a in o.data.attributes:
                o.data.attributes.remove(o.data.attributes[a])
    animer(rig, tete, S, nom)
    act = bpy.data.actions['Attente']
    rig.animation_data.action = tete.data.shape_keys.animation_data.action = act
    sc.frame_start, sc.frame_end = 0, int(act.frame_range[1])
    print('assemblé %.0f s' % (time.time() - T0), [len(k.data) for k in tete.data.shape_keys.key_blocks][:1], len(tete.data.shape_keys.key_blocks), 'clés', flush=True)
    d = os.path.join(ICI, nom)
    os.makedirs(d, exist_ok=True)
    im.pack()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(d, nom + '.blend'), compress=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(d, nom + '.glb'), export_format='GLB', export_animations=True, export_animation_mode='ACTIONS', export_image_format='JPEG', export_jpeg_quality=90,
                              export_morph=True, export_morph_normal=True, export_morph_animation=True, export_try_sparse_sk=True, export_force_sampling=False, export_optimize_animation_size=True, export_skins=True,
                              export_def_bones=False, export_yup=True, export_apply=False)
    tri = {o.name: sum(len(f.vertices) - 2 for f in o.data.polygons) for o in (tete, corps)}
    print(nom, 'triangles', tri, 'os', len(rig.data.bones), 'glb %.1f Mo' % (os.path.getsize(os.path.join(d, nom + '.glb')) / 1e6), 'blend %.1f Mo' % (os.path.getsize(os.path.join(d, nom + '.blend')) / 1e6), '%.0f s' % (time.time() - T0))


if __name__ == '__main__':
    fabriquer(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2048)
