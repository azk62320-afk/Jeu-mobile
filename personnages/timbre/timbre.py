"""Timbré, robot facteur : personnage original en low-poly, modelé par script dans Blender (bpy 5.x).

Repère : Z vers le haut, le personnage regarde vers -Y, sa gauche est du côté +X (suffixe .L).
"""
import math
import os
import sys
import bpy
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from outils import (PI, V, Part, Surface, ball, blob, finalize, flat, frame, lerp, paint, ring, slab, smooth, srgb, strip, tube)

UP = V((0, 0, 0.055))                 # la tête est dessinée posée sur le col, puis relevée d'autant


def mx(p, s):
    return V((p.x * s, p.y, p.z))


def make_materials():
    M = {}
    M['jaune'] = paint('Tole jaune', '#F5AC12', '#D8701A', '#FFDC50', (1.40, 2.05), ao=0.06)
    M['metal'] = paint('Metal', '#8D92C8', '#544F8C', '#CDD2FA')
    M['fonce'] = paint('Mecanique', '#443C5E', '#241D3C', '#6E648F')
    M['trou'] = flat('Creux', '#1D1433')
    M['marine'] = paint('Uniforme', '#2350B4', '#172A72', '#4B86EA', (0.95, 1.45))
    M['marine2'] = paint('Uniforme clair', '#3267CE', '#1E3C92', '#6BA2F8')
    M['creme'] = paint('Chemise', '#DDD3CB', '#978AAE', '#FBF6EE')
    M['rouge'] = paint('Rouge', '#E0263F', '#8F1546', '#FF6B62')
    M['laiton'] = paint('Laiton', '#F2A72B', '#A85320', '#FFE98C')
    M['cuir'] = paint('Cuir', '#96502D', '#52252C', '#CB8450')
    M['cuir2'] = paint('Cuir fonce', '#74392B', '#431F2C', '#A8603F')
    M['semelle'] = paint('Semelle', '#3A3153', '#211A36', '#665B8A')
    M['oeil'] = flat('Oeil', '#4DF0E0', 0.15, 0.9, 0.4)
    M['oeil2'] = flat('Oeil bord', '#12A5C4', 0.15, 0.7, 0.4)
    M['pupille'] = flat('Pupille', '#160F2E')
    M['reflet'] = flat('Reflet', '#FFFFFF', 0.2, 0.9)
    M['lettre'] = paint('Enveloppe', '#FFF3DC', '#CDB39E', '#FFFFFF')
    M['lettre2'] = paint('Enveloppe pli', '#EBD5B4', '#B89583', '#FFF3DC')
    return M


# ------------------------------------------------------------------ squelette
SHOULDER, ELBOW, WRIST = V((0.285, 0.0, 1.315)), V((0.505, 0.0, 1.095)), V((0.70, -0.02, 0.875))
HIP, KNEE, ANKLE = V((0.158, 0, 0.74)), V((0.158, 0, 0.42)), V((0.158, 0, 0.12))
FDIR = (WRIST - ELBOW).normalized()                                       # vers les doigts
FTH = (V((0, -1, 0)) - FDIR * V((0, -1, 0)).dot(FDIR)).normalized()       # vers le pouce
FB = FDIR.cross(FTH)
FB = FB if FB.z > 0 else -FB                                              # dos de la main
HK = 1.2                                                                  # mains surdimensionnées
PALM = WRIST + FDIR * 0.085 * HK


def finger_joints():
    """Points d'articulation des doigts de la main gauche, au repos."""
    out = {}
    for k, off in enumerate((-0.060, 0.0, 0.060)):                        # auriculaire -> index
        ln, spread = (0.86, 1.0, 1.04)[k], (-0.13, 0.0, 0.10)[k]
        q = PALM + (FDIR * 0.066 + FTH * off + FB * 0.006) * HK
        pts = [q]
        for ang, l in ((0.10, 0.074), (0.30, 0.062), (0.52, 0.056)):
            q = q + (FDIR * math.cos(ang) - FB * math.sin(ang) + FTH * spread).normalized() * l * ln * HK
            pts.append(q)
        out[f'doigt{k + 1}'] = (pts, 0.031 * HK)
    q = PALM + (FTH * 0.072 - FB * 0.020 - FDIR * 0.030) * HK
    pts = [q]
    for v, l in ((FTH * 0.8 + FDIR * 0.62 - FB * 0.35, 0.066), (FTH * 0.25 + FDIR * 0.9 - FB * 0.40, 0.060)):
        q = q + v.normalized() * l * HK
        pts.append(q)
    out['pouce'] = (pts, 0.034 * HK)
    return out


FINGERS = finger_joints()
BONES = {  # nom: (tête, queue, parent)
    'root': (V((0, 0, 0)), V((0, 0.25, 0)), None),
    'hips': (V((0, 0, 0.74)), V((0, 0, 0.95)), 'root'),
    'spine': (V((0, 0, 0.95)), V((0, 0, 1.42)), 'hips'),
    'head': (V((0, 0, 1.49)), V((0, 0, 2.05)) + UP, 'spine'),
    'hat': (V((0, 0, 2.13)) + UP, V((0, 0, 2.40)) + UP, 'head'),
    'flag': (V((0.33, 0.02, 1.80)) + UP, V((0.33, 0.10, 2.12)) + UP, 'head'),
    'bag': (V((0.33, 0.08, 1.02)), V((0.36, 0.08, 0.74)), 'hips'),
}
for _s, _n in ((1, 'L'), (-1, 'R')):
    BONES.update({
        f'upperarm.{_n}': (mx(SHOULDER, _s), mx(ELBOW, _s), 'spine'),
        f'forearm.{_n}': (mx(ELBOW, _s), mx(WRIST, _s), f'upperarm.{_n}'),
        f'hand.{_n}': (mx(WRIST, _s), mx(PALM + FDIR * 0.07, _s), f'forearm.{_n}'),
        f'thigh.{_n}': (mx(HIP, _s), mx(KNEE, _s), 'hips'),
        f'shin.{_n}': (mx(KNEE, _s), mx(ANKLE, _s), f'thigh.{_n}'),
        f'foot.{_n}': (mx(ANKLE, _s), mx(ANKLE + V((0, -0.20, -0.08)), _s), f'shin.{_n}'),
    })
    for _f, (_p, _r) in FINGERS.items():
        for _i in range(len(_p) - 1):
            BONES[f'{_f}_{_i + 1}.{_n}'] = (mx(_p[_i], _s), mx(_p[_i + 1], _s), f'{_f}_{_i}.{_n}' if _i else f'hand.{_n}')


def make_rig(coll):
    arm = bpy.data.armatures.new('Squelette')
    rig = bpy.data.objects.new('Timbre_Rig', arm)
    coll.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for name, (h, t, par) in BONES.items():
        b = arm.edit_bones.new(name)
        b.head, b.tail = h, t
        if par:
            b.parent = arm.edit_bones[par]
    bpy.ops.object.mode_set(mode='OBJECT')
    rig.show_in_front = True
    arm.display_type = 'STICK'
    return rig


def rest_attr(ob):
    at = ob.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT')
    at.data.foreach_set('vector', [c for v in ob.data.vertices for c in v.co])


def skin(ob, rig, weights):
    """weights : nom d'os, ou fonction co -> {os: poids}."""
    if weights in ('head', 'hat', 'flag'):
        ob.data.transform(Matrix.Translation(UP))
    rest_attr(ob)
    for v in ob.data.vertices:
        w = {weights: 1.0} if isinstance(weights, str) else weights(v.co)
        for b, x in w.items():
            if x > 0.001:
                g = ob.vertex_groups.get(b) or ob.vertex_groups.new(name=b)
                g.add([v.index], x, 'REPLACE')
    ob.parent = rig
    ob.modifiers.new('Squelette', 'ARMATURE').object = rig
    return ob


def arm_weights(s):
    n = 'L' if s > 0 else 'R'
    d = (WRIST - SHOULDER).normalized()
    L1 = (ELBOW - SHOULDER).dot(d)

    def f(co):
        t = (mx(co, s) - SHOULDER).dot(d)
        k, s0 = smooth(L1 - 0.04, L1 + 0.04, t), 0.6 * (1 - smooth(-0.06, 0.06, t))
        return {'spine': s0, f'upperarm.{n}': (1 - s0) * (1 - k), f'forearm.{n}': (1 - s0) * k}
    return f


def leg_weights(s):
    n = 'L' if s > 0 else 'R'

    def f(co):
        k, a = 1 - smooth(0.38, 0.46, co.z), 1 - smooth(0.10, 0.19, co.z)
        return {f'thigh.{n}': 1 - k, f'shin.{n}': k * (1 - a), f'foot.{n}': k * a}
    return f


def waist_weights(co):
    k = smooth(0.88, 1.04, co.z)
    return {'spine': k, 'hips': 1 - k}


# ------------------------------------------------------------------ pièces
def arch(inset, y, n=24, w=0.315, z0=1.475, zc=1.80, rx=0.315, rz=0.325):
    """Contour de boîte aux lettres : bas plat, côtés droits, dessus en arche. n = 4k, départ en bas à gauche."""
    k = n // 4
    w, z0, rx, rz = w - inset, z0 + inset, rx - inset, rz - inset
    p = [(lerp(-w, w, i / k), z0) for i in range(k)]
    a45 = PI / 4
    m = k // 2
    right = [(w, lerp(z0, zc, i / m)) for i in range(m)]
    right += [(rx * math.cos(a45 * i / (k - m)), zc + rz * math.sin(a45 * i / (k - m))) for i in range(k - m)]
    top = [(rx * math.cos(a45 + 2 * a45 * i / k), zc + rz * math.sin(a45 + 2 * a45 * i / k)) for i in range(k)]
    left = [(rx * math.cos(3 * a45 + a45 * i / (k - m)), zc + rz * math.sin(3 * a45 + a45 * i / (k - m))) for i in range(k - m)]
    left += [(-w, lerp(zc, z0, i / m)) for i in range(m)]
    return [V((x, y, z)) for x, z in p + right + top + left]


def wing(part, loc, M, scale, mat=0):
    """Ailette de messager : trois plumes de métal étagées."""
    for i, (ang, l, w) in enumerate(((18, 1.0, .20), (40, .80, .19), (64, .58, .17))):
        R = M @ Matrix.Rotation(math.radians(-ang), 3, 'Y')
        prof = ((0.0, .55), (.35, 1.0), (.72, .92), (.92, .55), (1.0, .10))
        pts = [((x * l * scale, w * h * scale * 0.62), (x * l * scale, -w * h * scale * 0.62)) for x, h in prof]
        slab(part, pts, (0.085 - i * 0.012) * scale, R, V(loc) + M @ V((0, (i - 1) * 0.022 * scale, 0)), mat)


def envelope(part, M, loc, w, h, mats=(0, 1, 2), t=0.012, droop=0.0):
    """Enveloppe fermée par un cachet, vue de dessus dans son plan local (x, y)."""
    P = lambda x, y, z: V(loc) + M @ V((x, y, z - droop * ((y / h + 0.5) ** 2)))
    ys = [-h / 2, -h / 6, h / 6, h / 2]
    for z, flip in ((t / 2, False), (-t / 2, True)):
        part.grid([[P(x, y, z) for x in (-w / 2, 0, w / 2)] for y in ys], mats[0], flip)
    for x, flip in ((-w / 2, False), (w / 2, True)):
        part.grid([[P(x, y, z) for z in (-t / 2, t / 2)] for y in ys], mats[0], flip)
    for y in (-h / 2, h / 2):
        part.grid([[P(x, y, z) for x in (-w / 2, 0, w / 2)] for z in (-t / 2, t / 2)], mats[0])
    # rabat en triangle, posé en relief
    f = [P(-w / 2, h / 2, t / 2 + .001), P(0, h / 2, t / 2 + .003), P(w / 2, h / 2, t / 2 + .001), P(w * .06, -h * .10, t / 2 + .007), P(-w * .06, -h * .10, t / 2 + .007)]
    ids = [part.add(q) for q in f]
    part.face([ids[0], ids[4], ids[1]], mats[1])
    part.face([ids[1], ids[4], ids[3]], mats[1])
    part.face([ids[1], ids[3], ids[2]], mats[1])
    c = P(0, -h * .10, t / 2 + .004)
    part.loft([ring(c, r, r, 8, M=M) for r in (w * .10,)] + [ring(c + M @ V((0, 0, .010)), r, r, 8, M=M) for r in (w * .10, w * .06)], [mats[2]] * 2)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    coll = bpy.data.collections.new('Timbre')
    bpy.context.scene.collection.children.link(coll)
    M = make_materials()
    rig = make_rig(coll)
    P = lambda name, *mats: Part(name, [M[m] for m in mats])
    done = lambda part, w, sharp=42: skin(part.build(coll, sharp), rig, w)

    # ---------------- tête : boîte aux lettres en tôle, cadre avant en relief
    p = P('Tete', 'jaune', 'metal', 'fonce')
    p.loft([arch(i, y) for i, y in ((.075, .292), (.022, .284), (.0, .262), (.0, .12), (.0, .095), (.012, .088), (.012, .068), (.0, .061), (.0, -.10), (.0, -.185),
                                    (-.028, -.192), (-.034, -.205), (-.034, -.252), (-.024, -.264), (.022, -.264), (.034, -.252), (.036, -.214))],
           [0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0])
    head = p.build(coll)
    skin(head, rig, 'head')
    PLATE = -.214
    p = P('Rivets', 'laiton')
    for s in (1, -1):
        for y, z in ((-.135, 1.545), (-.135, 1.70), (.205, 1.545), (.205, 1.70)):
            p.loft([ring((s * x, y, z), r, r, 8, M=frame((s, 0, 0))) for x, r in ((.305, .020), (.324, .020), (.330, .012))])
    done(p, 'head')

    # à l'arrière : trappe de relève, aérations et timbre collé de travers
    p = P('Dos_Tete', 'metal', 'fonce', 'lettre', 'rouge', 'lettre2')
    B = Matrix.Rotation(PI, 3, 'Z')
    for z in (1.545, 1.585, 1.625):
        slab(p, [((-.12, .010), (-.12, -.010)), ((.12, .010), (.12, -.010))], .020, B, (0, .290, z), 1)
    R = B @ Matrix.Rotation(math.radians(-13), 3, 'Y')
    o = V((-.02, .294, 1.845))
    dent = []                                                            # bord dentelé : un cran sur deux est rentré
    for i in range(13):
        x, k = lerp(-.120, .120, i / 12), .012 * (i % 2)
        dent.append(((x, .145 - k), (x, -.145 + k)))
    slab(p, dent, .014, R, o, 2)
    slab(p, [((-.092, .115), (-.092, -.115)), ((.092, .115), (.092, -.115))], .018, R, o + V((0, .003, 0)), 3)
    c, y0, y1 = o + V((0, .006, 0)), -.011, .011                          # étoile : cinq losanges et leur tranche
    tips = [(math.sin(PI * i / 5), math.cos(PI * i / 5), .078 if i % 2 == 0 else .036) for i in range(10)]
    ft, bk = [[p.add(c + R @ V((a * r, y, b * r))) for a, b, r in tips] for y in (y0, y1)]
    m = p.add(c + R @ V((0, y0 - .006, 0)))
    for i in range(0, 10, 2):
        p.face([m, ft[i - 1], ft[i], ft[i + 1]], 2)
    for i in range(10):
        p.face([ft[i - 1], ft[i], bk[i], bk[i - 1]], 2)
    done(p, 'head')

    # yeux : deux optiques de tailles différentes, d'où son air timbré
    for n, cx, cz, R, lid in (('R', -.140, 1.850, .138, (.030, -.30)), ('L', .152, 1.835, .104, (-.002, .42))):
        F = frame((0, -1, 0), V((0, 0, 1)))
        at = lambda y, r: ring((cx, y, cz), r, r, 16, M=F)
        p = P('Optique.' + n, 'fonce', 'metal', 'trou', 'oeil2', 'oeil', 'pupille', 'reflet', 'jaune')
        p.loft([at(PLATE + .02, R * .93), at(-.240, R * .95), at(-.246, R), at(-.318, R), at(-.332, R * .93), at(-.332, R * .82), at(-.300, R * .76)],
               [0, 0, 0, 0, 1, 2], cap0=False)
        yl = -.298
        dome = lambda x, z, h: V((x, yl - h - .030 * (1 - min(1, ((x - cx) ** 2 + (z - cz) ** 2) / (R * .8) ** 2)), z))
        disc = lambda r, ox=0, oz=0, rz=None: lambda a: (cx + ox + r * math.cos(a), cz + oz + (rz or r) * math.sin(a))
        blob(p, dome, disc(R * .78), (cx, cz), .002, 0, 3)
        blob(p, dome, disc(R * .62), (cx, cz), .006, 0, 4)
        # pupille en fente de boîte aux lettres
        def slot(a, r=R):
            c, s_ = math.cos(a), math.sin(a)
            q = (abs(c) ** 5 + abs(s_) ** 5) ** (-1 / 5)
            return (cx + .012 * (1 if cx < 0 else -1) + r * .40 * q * c, cz - r * .10 + r * .15 * q * s_)
        blob(p, dome, slot, (cx + .012 * (1 if cx < 0 else -1), cz - R * .10), .011, 0, 5)
        blob(p, dome, disc(R * .13, -R * .30, R * .06, R * .16), (cx - R * .30, cz + R * .06), .015, 0, 6, rings=0)
        # paupière de tôle inclinée
        rr = R * .82
        z0, sl = lid
        a0 = lambda x: cz + z0 + sl * (x - cx)
        x0 = [x / 200 * rr * 2 - rr for x in range(201) if cz + math.sqrt(max(0, rr ** 2 - (x / 200 * rr * 2 - rr) ** 2)) > a0(cx + x / 200 * rr * 2 - rr)]
        xa, xb = cx + x0[0], cx + x0[-1]
        top = lambda u: (lerp(xa, xb, .5 - .5 * math.cos(PI * u)), max(a0(lerp(xa, xb, .5 - .5 * math.cos(PI * u))), cz + math.sqrt(max(0, rr ** 2 - (lerp(xa, xb, .5 - .5 * math.cos(PI * u)) - cx) ** 2))))
        bot = lambda u: (top(u)[0], a0(top(u)[0]))
        strip(p, lambda x, z, h: dome(x, z, h) + V((0, -.012 if h > 0 else 0, 0)), top, bot, 10, 3, .016, 7, .0)
        done(p, 'head')

    # bouche : fente à courrier avec volet relevé, une lettre tirée comme une langue
    p = P('Fente', 'metal', 'trou', 'laiton')
    F = frame((0, -1, 0), V((1, 0, 0)))
    sl = lambda y, a, b: ring((0, y, 1.605), a, b, 24, 6, M=F)
    p.loft([sl(PLATE + .02, .205, .066), sl(-.262, .205, .066), sl(-.276, .196, .058), sl(-.276, .168, .036), sl(-.262, .160, .030), sl(-.12, .160, .030)], [0, 0, 0, 0, 1])
    hinge = V((0, -.268, 1.664))
    slab(p, [((-.198, .0), (-.186, -.100)), ((-.066, .0), (-.066, -.112)), ((.066, .0), (.066, -.112)), ((.198, .0), (.186, -.100))], .018,
         Matrix.Rotation(math.radians(-66), 3, 'X'), hinge, 0)
    tube(p, [hinge + V((x, 0, .004)) for x in (-.205, -.07, .07, .205)], .016, 8, 2, up=V((0, 0, 1)))
    done(p, 'head')
    p = P('Lettre_Bouche', 'lettre', 'lettre2', 'rouge')
    R = Matrix.Rotation(math.radians(-7), 3, 'Y') @ Matrix.Rotation(math.radians(6), 3, 'Z') @ Matrix.Rotation(math.radians(36), 3, 'X')
    envelope(p, R, (.012, -.318, 1.556), .235, .29, t=.016)
    done(p, 'head')

    # pivots latéraux et drapeau « il y a du courrier »
    p = P('Pivots', 'fonce', 'laiton')
    for s in (1, -1):
        F = frame((s, 0, 0))
        p.loft([ring((s * x, .02, 1.80), r, r, 12, M=F) for x, r in ((.30, .088), (.336, .088), (.346, .078), (.346, .052), (.366, .046), (.372, .034))], [0, 0, 0, 1, 1])
    done(p, 'head')
    p = P('Drapeau', 'rouge', 'metal')
    R = Matrix.Rotation(math.radians(-14), 3, 'X') @ Matrix.Rotation(PI / 2, 3, 'Z')
    o = V((.374, .02, 1.80))
    slab(p, [((-.030, -.02), (.030, -.02)), ((-.024, .10), (.024, .10)), ((-.020, .40), (.020, .40))][::1], .022, R @ Matrix.Rotation(0, 3, 'Y'), o, 1)
    slab(p, [((-.024, .43), (-.024, .27)), ((.09, .43), (.09, .27)), ((.20, .43), (.20, .27))], .034, R, o, 0)
    done(p, 'flag')

    # ---------------- képi
    T = Matrix.Rotation(math.radians(-7), 3, 'Y') @ Matrix.Rotation(math.radians(5), 3, 'X')
    o = V((-.010, .012, 2.176))
    H = lambda z, a, b=None, dy=0: ring(o + T @ V((0, dy, z)), a, b or a * 1.06, 20, M=T)
    p = P('Kepi', 'marine', 'rouge', 'cuir2', 'laiton')
    kepi = [H(-.140, .20), H(-.140, .224), H(.0, .228), H(.008, .220), H(.075, .216), H(.082, .226), H(.10, .226), H(.17, .214, dy=.004), H(.232, .200, dy=.010),
            H(.246, .188, dy=.012), H(.240, .160, dy=.012)]
    for r in kepi[:2]:                                                   # le bandeau remonte devant, pour ne pas traverser la façade
        for q in r:
            q.z += .100 * smooth(.02, -.14, q.y)
    p.loft(kepi, [2, 2, 1, 1, 1, 3, 0, 0, 0, 0])
    # visière
    rows = []
    for i in range(11):
        a = lerp(-1.22, 1.22, i / 10)
        k = math.cos(a / 1.22 * PI / 2) ** .7
        row = []
        for r, z in ((.205, .034), (.235 + .100 * k, .026 - .016 * k), (.235 + .200 * k, .010 - .070 * k), (.235 + .200 * k, -.010 - .074 * k), (.235 + .095 * k, .004 - .022 * k), (.205, .008)):
            row.append(o + T @ V((math.sin(a) * r * 1.0, -math.cos(a) * r * 1.06, z)))
        rows.append(row)
    p.grid(rows, 2)
    done(p, 'hat')
    p = P('Insigne', 'laiton', 'marine2')
    hat_place = lambda x, z, h: o + T @ V((x, -math.sqrt(max(0, .222 ** 2 - x * x)) * 1.06 - h, z))
    blob(p, hat_place, lambda a: (.052 * math.cos(a), .098 + .060 * math.sin(a)), (0, .098), .018, .006, 0, n=8)
    blob(p, hat_place, lambda a: (.030 * math.cos(a), .098 + .036 * math.sin(a)), (0, .098), .028, .004, 1, n=8, rings=0)
    for s in (1, -1):
        R = T @ Matrix.Rotation(s * -.32, 3, 'Z') @ (Matrix.Diagonal((s, 1, 1)))
        wing(p, o + T @ V((s * .040, -.236, .088)), R, .155)
    done(p, 'hat')

    # ---------------- cou, torse, bassin
    p = P('Cou', 'fonce')
    p.loft([ring((0, 0, z), r, r, 12) for z, r in ((1.40, .13), (1.435, .12), (1.445, .098), (1.462, .098), (1.468, .112), (1.485, .112), (1.491, .098), (1.510, .098), (1.516, .112), (1.533, .112), (1.539, .098), (1.60, .098))])
    done(p, lambda co: {'spine': 1 - smooth(1.45, 1.55, co.z), 'head': smooth(1.45, 1.55, co.z)})

    p = P('Chemise', 'creme')
    p.loft([ring((0, 0, z), a, b, 20, 2.3) for z, a, b in ((1.20, .21, .17), (1.05, .218, .182), (.965, .212, .178), (.905, .200, .170), (.880, .185, .155))])
    done(p, waist_weights)

    p = P('Gilet', 'marine', 'marine2')
    prof = [(1.468, .135, .125, 0), (1.462, .195, .165, 0), (1.425, .258, .205, 0), (1.345, .302, .236, 0), (1.235, .315, .250, .1), (1.120, .308, .246, .3),
            (1.020, .286, .230, .7), (.978, .278, .224, 1), (.962, .262, .210, 1), (.985, .236, .190, 1), (1.06, .225, .18, .5)]
    def vest_ring(z, a, b, k):
        out = ring((0, 0, 0), a, b, 20, 2.35)
        for q in out:
            c = -q.y / b                                                 # 1 devant, -1 derrière
            q.z = z + k * (.055 * max(0, c) ** 3 - .010)
        return out
    p.loft([vest_ring(*r) for r in prof], [0] * 6 + [1, 1, 0, 0])
    vest = p.build(coll)
    chest = Surface(vest)
    skin(vest, rig, waist_weights)

    # encolure en V, revers, cravate, boutons
    p = P('Plastron', 'creme', 'marine2', 'rouge', 'laiton')
    top, tip = 1.440, 1.165
    strip(p, chest.front, lambda u: (lerp(-.115, .115, u), top - .002), lambda u: (lerp(-.012, .012, u), tip), 4, 4, .008, 0)
    for s in (1, -1):
        pts = [(.112, 1.447, .175, 1.445), (.098, 1.385, .212, 1.345), (.074, 1.325, .176, 1.318), (.040, 1.245, .118, 1.235), (.004, tip - .012, .024, tip - .034)]
        rows = []
        for i, (xa, za, xb, zb) in enumerate([pts[0]] + pts + [pts[-1]]):
            e = i in (0, len(pts) + 1)
            row = []
            for j, u in enumerate((0, 0, .5, 1, 1)):
                sunk = e or j in (0, 4)
                row.append(chest.front(s * lerp(xa, xb, u), lerp(za, zb, u), -.01 if sunk else .024))
            rows.append(row)
        p.grid(rows, 1)
    tie = [(.038, 1.418), (.030, 1.372), (.050, 1.30), (.062, 1.21), (.056, 1.165), (.004, 1.105)]
    rows = []
    for i, (w, z) in enumerate([tie[0]] + tie + [tie[-1]]):
        e = i in (0, len(tie) + 1)
        rows.append([chest.front(x * w, z, -.005 if e or j in (0, 4) else (.036 if x else .044)) for j, x in enumerate((-1, -1, 0, 1, 1))])
    p.grid(rows, 2)
    k0 = chest.front(0, 1.418, .030)
    ball(p, k0, (.050, .030, .036), 2, 2, e=3)
    for x, z in ((-.125, 1.165), (.125, 1.165), (-.115, 1.080), (.115, 1.080)):
        a = chest.front(x, z, 0)
        F = frame(chest.front(x, z, .05) - a, V((0, 0, 1)))
        p.loft([ring(a + F @ V((0, 0, h)), r, r, 8, M=F) for h, r in ((-.004, .025), (.012, .025), (.020, .016))], [3, 3])
    done(p, 'spine', 50)

    # bandoulière : boucle en biais autour du torse
    p = P('Bandouliere', 'cuir', 'laiton')
    c, e1, e2 = V((0, 0, 1.205)), V((.66, 0, -.52)).normalized(), V((0, -1, 0))
    wd = e1.cross(e2).normalized()
    N, loops = 32, []
    for i in range(N):
        a = 2 * PI * i / N
        d = e1 * math.cos(a) + e2 * math.sin(a)
        row = []
        for w, h in ((-.034, -.012), (-.034, .030), (.034, .030), (.034, -.012)):
            o1 = c + d * 1.2 + wd * w
            co, no, _, _ = chest.bvh.ray_cast(o1, -d)
            co = co if co else c + d * .25 + wd * w
            row.append(co + d * h)
        loops.append(row)
    ids = [[p.add(q) for q in r] for r in loops]
    for a in range(N):
        for j in range(3):
            b = (a + 1) % N
            p.face([ids[a][j], ids[a][j + 1], ids[b][j + 1], ids[b][j]])
    done(p, waist_weights)

    # sacoche pleine de lettres, sur la hanche gauche
    p = P('Sacoche', 'cuir', 'cuir2', 'laiton', 'lettre', 'lettre2', 'rouge')
    F = Matrix.Rotation(math.radians(6), 3, 'Y')
    o = V((.335, .075, .84))
    B = lambda z, a, b: ring(o + F @ V((0, 0, z)), a, b, 16, 5, M=F)
    p.loft([B(-.150, .040, .125), B(-.146, .058, .150), B(-.06, .068, .160), B(.09, .062, .152), B(.10, .068, .158), B(.125, .068, .158), B(.125, .050, .138), B(.07, .046, .13)], [1, 0, 0, 1, 1, 1, 1])
    flap = [(.118, .015), (.135, .062), (.108, .084), (.02, .090), (-.045, .086), (-.055, .080)]
    rows = [[o + F @ V((x + (0 if abs(y) < .16 else -.004), y * (1 if i < 4 else .86), z)) for y in (-.166, -.06, .06, .166)] for i, (z, x) in enumerate(flap)]
    back = [[q + F @ V((-.018, 0, -.004 if i < 2 else 0)) for q in r] for i, r in enumerate(rows)]
    p.grid(rows, 1)
    p.grid(back, 1, True)
    for j in (0, 3):
        p.grid([[r[j] for r in rows], [r[j] for r in back]], 1)
    p.grid([rows[-1], back[-1]], 1)
    p.grid([rows[0], back[0]], 1)
    slab(p, [((-.026, .03), (-.026, -.04)), ((.026, .03), (.026, -.04))], .022, F @ Matrix.Rotation(PI / 2, 3, 'Z'), o + F @ V((.094, 0, -.035)), 2)
    for y, z, r, w in ((-.075, .165, 12, .17), (.02, .185, -9, .19), (.085, .150, 16, .15)):
        R = F @ Matrix.Rotation(PI / 2, 3, 'Z') @ Matrix.Rotation(PI / 2, 3, 'X') @ Matrix.Rotation(math.radians(r), 3, 'Z')
        envelope(p, R, o + F @ V((-.004 + .012 * (y > 0), y, z)), w, .14, (3, 4, 5))
    done(p, 'bag')

    p = P('Bassin', 'fonce', 'cuir2', 'laiton')
    p.loft([ring((0, 0, z), a, b, 16, 2.2) for z, a, b in ((.925, .195, .165), (.925, .215, .184), (.880, .217, .186), (.872, .206, .176), (.80, .205, .172), (.725, .165, .140), (.675, .095, .085))],
           [1, 1, 1, 0, 0, 0])
    F = frame((0, -1, 0), V((0, 0, 1)))
    p.loft([ring((0, y, .902), a, b, 8, 5, M=F) for y, a, b in ((-.17, .042, .056), (-.200, .042, .056), (-.206, .036, .050), (-.206, .026, .036), (-.196, .024, .034), (-.195, .022, .032))], [2, 2, 2, 2, 1])
    done(p, 'hips')

    # ---------------- bras, mains, jambes, bottes
    d = (WRIST - SHOULDER).normalized()
    L = (WRIST - SHOULDER).length
    axis = lambda t: SHOULDER + d * L * t if t < 0 else (SHOULDER.lerp(ELBOW, t / .5) if t < .5 else ELBOW.lerp(WRIST, (t - .5) / .5))
    FA = frame(d)
    for s, n in ((1, 'L'), (-1, 'R')):
        def rings(prof, seg=16, F=FA):
            return [[mx(q, s) for q in ring(axis(t), r, r, seg, M=F)] for t, r in prof]
        # manche bouffante plissée, bord évasé
        p = P('Manche.' + n, 'creme')
        p.loft(rings([(-.12, .085), (-.06, .128), (.02, .146), (.10, .150), (.135, .136), (.165, .148), (.24, .150), (.275, .134), (.305, .148),
                      (.36, .172), (.385, .178), (.40, .168), (.365, .118), (.30, .090)]))
        done(p, arm_weights(s))
        p = P('Bras.' + n, 'fonce')
        p.loft(rings([(.26, .070), (.44, .070), (.445, .084), (.475, .092), (.525, .092), (.555, .084), (.56, .070), (.70, .070)], 12))
        done(p, arm_weights(s))
        # avant-bras évasé à facettes, comme un gant de fer
        p = P('Avant_Bras.' + n, 'metal', 'laiton', 'fonce')
        p.loft(rings([(.70, .070), (.625, .112), (.605, .132), (.625, .146), (.675, .146), (.690, .138), (.725, .134), (.90, .100), (.975, .084), (.985, .092), (1.02, .092), (1.03, .070)], 12),
               [2, 2, 1, 1, 1, 0, 0, 0, 0, 1, 1])
        done(p, f'forearm.{n}')

        # main : paume et phalanges séparées
        p = P('Main.' + n, 'metal', 'fonce')
        Fm = Matrix((FTH, FB, FDIR)).transposed()
        pr = lambda k, a, b, o=0: [mx(q, s) for q in ring(WRIST + (FDIR * k + FTH * o) * HK, a * HK, b * HK, 12, 3.2, M=Fm)]
        p.loft([pr(.0, .050, .042), pr(.018, .066, .050), pr(.060, .090, .056, .004), pr(.120, .096, .052, .002), pr(.148, .088, .042), pr(.156, .070, .028)])
        done(p, f'hand.{n}', 50)
        for fn, (pts, r) in FINGERS.items():
            for i in range(len(pts) - 1):
                a, b = pts[i], pts[i + 1]
                ln = (b - a).length
                F = frame(b - a, FTH)
                last = i == len(pts) - 2
                r0, r1 = r * (1 - .10 * i), r * (1 - .10 * (i + 1))
                q = P(f'{fn}_{i + 1}.{n}', 'metal', 'fonce')
                pr = lambda t, k: [mx(v, s) for v in ring(a.lerp(b, t), k, k * .96, 8, 2.8, M=F)]
                q.loft([pr(-.16, r0 * .62), pr(.10, r0 * .66), pr(.10, r0 * .90), pr(.22, r0 * 1.06), pr(.70, r1 * 1.04)] +
                       ([pr(.95, r1 * .84), pr(1.08, r1 * .48)] if last else [pr(.88, r1 * .98), pr(.94, r1 * .80)]), [1, 1, 0, 0, 0, 0])
                done(q, f'{fn}_{i + 1}.{n}', 50)

        p = P('Jambe.' + n, 'fonce')
        c = mx(HIP, s)
        ball(p, c, (.118, .118, .118), 4)
        X = lambda z, r: ring((c.x, 0, z), r, r, 12)
        p.loft([X(.70, .064), X(.635, .064), X(.625, .076), X(.600, .076), X(.590, .064), X(.450, .064), X(.440, .084), X(.415, .108), X(.360, .118), X(.300, .112)])
        done(p, leg_weights(s))

        # bottes à revers en V et ailettes de messager
        p = P('Botte.' + n, 'cuir', 'semelle', 'cuir2', 'metal')
        turn = Matrix.Rotation(s * math.radians(9), 3, 'Z')
        prof = [(.290, .112, .112, 0, .6, 2), (.345, .122, .122, 0, 1, 2), (.362, .136, .136, 0, 1, 2), (.352, .154, .154, 0, 1, 2), (.300, .158, .158, 0, 1, 2), (.286, .150, .150, 0, 1, 2),
                (.284, .136, .136, 0, 1, 0), (.215, .130, .136, -.004, 0, 0), (.165, .128, .150, -.022, 0, 0), (.120, .132, .182, -.052, 0, 0), (.062, .138, .205, -.074, 0, 0),
                (.055, .152, .222, -.076, 0, 1), (.012, .152, .222, -.076, 0, 1), (.0, .142, .212, -.076, 0, 1)]
        rr = []
        for z, a, b, cy, v, _ in prof:
            r = ring((0, cy, z), a, b, 16, 2.35, egg=.10 if z < .13 else 0)
            for q in r:
                q.z -= v * .062 * max(0, -q.y / b) ** 2.5
                q.xyz = V((c.x, 0, 0)) + turn @ q
            rr.append(r)
        p.loft(rr, [m for *_, m in prof[1:]])
        R = Matrix.Diagonal((1, 1, 1)) @ Matrix.Rotation(PI / 2 - s * .30, 3, 'Z')
        wing(p, (c.x + s * .152, .010, .200), R, .275, 3)
        done(p, leg_weights(s), 46)

    # ---------------- tampon géant (accessoire séparé)
    hold = bpy.data.objects.new('Tampon', None)
    coll.objects.link(hold)
    p = P('Tampon_Mesh', 'cuir', 'laiton', 'rouge', 'cuir2', 'metal')
    q = lambda z, a, b, e=6: ring((0, 0, z), a, b, 16, e)
    c = lambda z, r: ring((0, 0, z), r, r, 16, 2)
    p.loft([q(0, .205, .145), q(.0, .215, .155), q(.045, .215, .155), q(.045, .205, .145)], [2, 2, 2])
    p.loft([q(.040, .20, .14), q(.042, .226, .166), q(.075, .226, .166), q(.080, .214, .154), q(.165, .205, .146), q(.195, .165, .118), q(.205, .110, .090, 3)], [1, 1, 1, 0, 0, 0])
    p.loft([c(.19, .085), c(.205, .088), c(.225, .088), c(.24, .060), c(.30, .046), c(.40, .056), c(.50, .050), c(.545, .040), c(.55, .062), c(.575, .062), c(.585, .078),
            c(.63, .098), c(.68, .092), c(.715, .060)], [1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 3, 3, 3])
    ob = p.build(coll)
    rest_attr(ob)
    ob.parent = hold
    hold.location = (1.25, 0, 0)
    return rig, coll, M


def pose_hero(rig):
    """Pose de présentation : tampon brandi, bras droit lancé vers l'arrière, appuis écartés."""
    bpy.context.view_layer.update()
    pb = rig.pose.bones
    rest = {n: rig.data.bones[n].matrix_local.copy() for n in BONES}

    def turn(name, R):
        b = pb[name]
        h = b.matrix.translation.copy()
        b.matrix = Matrix.Translation(h) @ R.to_4x4() @ Matrix.Translation(-h) @ b.matrix
        bpy.context.view_layer.update()

    def rot(name, axis, deg):
        turn(name, Matrix.Rotation(math.radians(deg), 3, axis))

    def aim(name, d):
        turn(name, (pb[name].tail - pb[name].head).rotation_difference(V(d)).to_matrix())

    def orient(name, f, th, s):
        """Place la main : f = direction des doigts, th = côté du pouce."""
        f, th = V(f).normalized(), V(th)
        th = (th - f * th.dot(f)).normalized()
        f0, t0 = mx(FDIR, s), mx(FTH, s)
        A = Matrix((f, th, f.cross(th))).transposed()
        B = Matrix((f0, t0, f0.cross(t0))).transposed()
        b = pb[name]
        b.matrix = Matrix.Translation(b.matrix.translation) @ (A @ B.inverted()).to_4x4() @ rest[name].to_3x3().to_4x4()
        bpy.context.view_layer.update()

    def curl(side, angs, thumb, index=None):
        s = 1 if side == 'L' else -1
        ax0 = mx(FDIR, s).cross(-mx(FB, s)).normalized()
        for f in ('doigt1', 'doigt2', 'doigt3', 'pouce'):
            for i, a in enumerate(thumb if f == 'pouce' else index if f == 'doigt3' and index else angs):
                n = f'{f}_{i + 1}.{side}'
                R = pb[n].matrix.to_3x3() @ rest[n].to_3x3().inverted()
                ax = R @ (ax0 if f != 'pouce' else (ax0 * .8 - mx(FDIR, s) * .5 * s).normalized())
                turn(n, Matrix.Rotation(math.radians(a), 3, ax))

    def flat_foot(name, yaw):
        b = pb[name]
        b.matrix = Matrix.Translation(b.matrix.translation) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ rest[name].to_3x3().to_4x4()
        bpy.context.view_layer.update()

    rot('hips', 'Z', 10)
    rot('hips', 'Y', -4)
    rot('spine', 'Y', -5)
    rot('spine', 'Z', 8)
    rot('spine', 'X', 7)
    rot('head', 'Z', -20)
    rot('head', 'Y', 11)
    rot('head', 'X', -4)
    rot('flag', 'X', -16)
    rot('bag', 'Y', -9)
    aim('upperarm.L', (.86, -.10, .16))
    aim('forearm.L', (.52, -.44, .70))
    orient('hand.L', (.10, -.96, .20), (-.20, .16, .97), 1)
    curl('L', (62, 78, 50), (22, 40))
    aim('upperarm.R', (-.88, -.10, -.42))
    aim('forearm.R', (-.80, -.62, .02))
    orient('hand.R', (-.86, -.52, .06), (.05, -.10, .99), -1)
    curl('R', (66, 84, 56), (-14, -20), (-4, -12, -10))
    aim('thigh.L', (.30, -.16, -1))
    aim('shin.L', (.16, .16, -1))
    aim('thigh.R', (-.34, .06, -1))
    aim('shin.R', (-.18, .22, -1))
    flat_foot('foot.L', 26)
    flat_foot('foot.R', -14)
    dz = min(pb[f'foot.{n}'].matrix.translation.z - rest[f'foot.{n}'].translation.z for n in 'LR')
    pb['root'].location = pb['root'].bone.matrix_local.to_3x3().inverted() @ V((0, 0, -dz))
    bpy.context.view_layer.update()
    # le manche du tampon passe dans le creux du poing gauche
    R = pb['hand.L'].matrix.to_3x3() @ rest['hand.L'].to_3x3().inverted()
    grip = pb['hand.L'].matrix.translation + R @ ((PALM - WRIST) + (FDIR * .062 - FB * .062) * HK)
    z = R @ FTH
    x = (R @ FDIR).cross(z).normalized()
    A = Matrix((x, z.cross(x), z)).transposed()                       # semelle rouge côté pouce, vers le haut
    hold = bpy.data.objects['Tampon']
    hold.matrix_world = Matrix.Translation(grip) @ (A @ Matrix.Rotation(PI, 3, 'X')).to_4x4() @ Matrix.Translation(V((0, 0, -.40)))
    bpy.context.view_layer.update()


if __name__ == '__main__':
    rig, coll, M = build()
    me = [o.data for o in coll.objects if o.type == 'MESH']
    print('objets', len(me), 'faces', sum(len(m.polygons) for m in me), 'triangles', sum(len(p.vertices) - 2 for m in me for p in m.polygons))
