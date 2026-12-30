"""Gros-Sel, morse docker : personnage original en low-poly, modelé par script dans Blender (bpy 5.x).

Même direction artistique que Timbré, silhouette opposée : corps en poire, pas de cou, jambes minuscules, avant-bras géants.
Repère : Z vers le haut, le personnage regarde vers -Y, sa gauche est du côté +X (suffixe .L).
"""
import math
import os
import sys
import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from outils import (PI, V, Part, Pose, Surface, ball, blob, frame, lerp, make_rig, mx, rest_attr, ring, skin, slab, smooth, strip, torus, tube)
from palette import make_materials

NOM, ACCESSOIRE = 'Gros_Sel', 'Ancre'
CADRE = dict(hauteur=1.22, distance=9.0, accessoire=(2.3, .62), pose=(-10, 1.32, 9.2, 78))

# ------------------------------------------------------------------ squelette
SHOULDER, ELBOW, WRIST = V((0.56, -0.03, 1.36)), V((0.83, -0.02, 1.13)), V((1.02, -0.08, 0.78))
HIP, KNEE, ANKLE = V((0.27, 0, 0.50)), V((0.28, 0, 0.30)), V((0.29, 0, 0.13))
FDIR = (WRIST - ELBOW).normalized()
FTH = (V((0, -1, 0)) - FDIR * V((0, -1, 0)).dot(FDIR)).normalized()
FB = FDIR.cross(FTH)
FB = FB if FB.x > 0 else -FB
PALM = WRIST + FDIR * 0.13


def finger_joints():
    out = {}
    for k, off in enumerate((-0.112, 0.0, 0.112)):
        ln, spread = (0.88, 1.0, 1.0)[k], (-0.10, 0.0, 0.08)[k]
        q = PALM + FDIR * 0.095 + FTH * off + FB * 0.012
        pts = [q]
        for ang, l in ((0.22, 0.125), (0.75, 0.120)):
            q = q + (FDIR * math.cos(ang) - FB * math.sin(ang) + FTH * spread).normalized() * l * ln
            pts.append(q)
        out[f'doigt{k + 1}'] = (pts, 0.063)
    q = PALM + FTH * 0.135 - FB * 0.030 - FDIR * 0.045
    pts = [q]
    for v, l in ((FTH * 0.75 + FDIR * 0.65 - FB * 0.40, 0.105), (FTH * 0.10 + FDIR * 0.9 - FB * 0.45, 0.100)):
        q = q + v.normalized() * l
        pts.append(q)
    out['pouce'] = (pts, 0.064)
    return out


FINGERS = finger_joints()
BONES = {
    'root': (V((0, 0, 0)), V((0, 0.25, 0)), None),
    'hips': (V((0, 0, 0.55)), V((0, 0, 0.90)), 'root'),
    'spine': (V((0, 0, 0.90)), V((0, -0.02, 1.50)), 'hips'),
    'head': (V((0, -0.02, 1.54)), V((0, -0.06, 2.10)), 'spine'),
    'hat': (V((0, -0.04, 2.12)), V((0, 0.0, 2.42)), 'head'),
}
for _s, _n in ((1, 'L'), (-1, 'R')):
    BONES.update({
        f'upperarm.{_n}': (mx(SHOULDER, _s), mx(ELBOW, _s), 'spine'),
        f'forearm.{_n}': (mx(ELBOW, _s), mx(WRIST, _s), f'upperarm.{_n}'),
        f'hand.{_n}': (mx(WRIST, _s), mx(PALM + FDIR * 0.10, _s), f'forearm.{_n}'),
        f'thigh.{_n}': (mx(HIP, _s), mx(KNEE, _s), 'hips'),
        f'shin.{_n}': (mx(KNEE, _s), mx(ANKLE, _s), f'thigh.{_n}'),
        f'foot.{_n}': (mx(ANKLE, _s), mx(ANKLE + V((0.02, -0.28, -0.08)), _s), f'shin.{_n}'),
    })
    for _f, (_p, _r) in FINGERS.items():
        for _i in range(2):
            BONES[f'{_f}_{_i + 1}.{_n}'] = (mx(_p[_i], _s), mx(_p[_i + 1], _s), f'{_f}_{_i}.{_n}' if _i else f'hand.{_n}')


def arm_weights(s):
    n = 'L' if s > 0 else 'R'
    d = (WRIST - SHOULDER).normalized()
    L1 = (ELBOW - SHOULDER).dot(d)

    def f(co):
        t = (mx(co, s) - SHOULDER).dot(d)
        k, s0 = smooth(L1 - .07, L1 + .07, t), 0.7 * (1 - smooth(-.10, .08, t))
        return {'spine': s0, f'upperarm.{n}': (1 - s0) * (1 - k), f'forearm.{n}': (1 - s0) * k}
    return f


def leg_weights(s):
    n = 'L' if s > 0 else 'R'

    def f(co):
        h, k, a = smooth(.42, .56, co.z), 1 - smooth(.24, .34, co.z), 1 - smooth(.12, .20, co.z)
        return {'hips': h, f'thigh.{n}': (1 - h) * (1 - k), f'shin.{n}': (1 - h) * k * (1 - a), f'foot.{n}': (1 - h) * k * a}
    return f


def waist_weights(co):
    k = smooth(0.80, 1.12, co.z)
    return {'spine': k, 'hips': 1 - k}


# ------------------------------------------------------------------ corps en poire : tout s'appuie sur ce profil
PROF = [(.36, .20, .18, .00), (.40, .40, .34, .00), (.50, .55, .47, -.01), (.64, .645, .565, -.02), (.80, .690, .615, -.035), (.96, .700, .620, -.045), (1.12, .680, .590, -.040),
        (1.27, .645, .535, -.03), (1.40, .600, .475, -.025), (1.50, .540, .425, -.025), (1.57, .460, .390, -.03), (1.62, .40, .34, -.03)]
E = 2.2


def body(z):
    for (z0, *a), (z1, *b) in zip(PROF, PROF[1:]):
        if z <= z1:
            t = (z - z0) / (z1 - z0)
            return [lerp(p, q, t) for p, q in zip(a, b)]
    return PROF[-1][1:]


def band(z, off=0.0, n=24, wave=None):
    rx, ry, cy = body(z)
    return ring((0, cy, z), rx + off, ry + off, n, E, wave=wave)


def on_body(a, z, off=0.0):
    """Point du corps à l'angle a (0 = devant) et à la hauteur z."""
    rx, ry, cy = body(z)
    s, c = math.sin(a), math.cos(a)
    r = (abs(s) ** E + abs(c) ** E) ** (-1 / E)
    return V(((rx + off) * r * s, cy - (ry + off) * r * c, z))


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    coll = bpy.data.collections.new(NOM)
    bpy.context.scene.collection.children.link(coll)
    M = make_materials()
    rig = make_rig(coll, NOM, BONES)
    P = lambda name, *mats: Part(name, [M[m] for m in mats])
    done = lambda part, w, sharp=42: skin(part.build(coll, sharp), rig, w)

    # ---------------- pantalon, marinière, ceinture-hublot
    p = P('Pantalon', 'prune')
    p.loft([band(z, .012) for z in (.365, .40, .50, .64, .80, .93)])
    done(p, waist_weights)

    p = P('Mariniere', 'creme', 'raie')
    zs = [.90, 1.00, 1.09, 1.18, 1.27, 1.355, 1.435, 1.51, 1.57, 1.61]
    p.loft([band(z) for z in zs], [0, 1, 0, 1, 0, 1, 0, 1, 1])
    done(p, waist_weights)

    p = P('Ceinture', 'cuir', 'laiton', 'verre', 'reflet', 'fonce')
    p.loft([band(.875, -.01), band(.875, .040), band(.890, .050), band(.975, .050), band(.990, .040), band(.990, -.01)], cap0=False, cap1=False)
    c = on_body(0, .932, .035)
    F = frame((0, -1, 0), V((0, 0, 1)))
    at = lambda h, r: ring(c + V((0, -h, 0)), r, r, 16, M=F)
    p.loft([at(-.02, .118), at(.030, .118), at(.042, .108), at(.042, .080), at(.026, .072)], [1, 1, 1, 4, 2])
    blob(p, lambda x, z, h: V((x, c.y - .026 - h, z)), lambda a: (-.030 + .020 * math.cos(a), .962 + .012 * math.sin(a)), (-.030, .962), .004, 0, 3, rings=0, n=8, sink=.0)
    for i in range(6):
        a = PI / 6 + i * PI / 3
        q = c + V((math.cos(a) * .095, -.042, math.sin(a) * .095))
        p.loft([ring(q + V((0, -h, 0)), r, r, 8, M=F) for h, r in ((-.005, .013), (.007, .013), (.011, .008))], [1, 1])
    done(p, waist_weights)

    # ---------------- gilet ciré sans manches, ouvert sur le ventre
    p = P('Gilet', 'vert', 'vert2', 'laiton')
    zs = [1.525, 1.525, 1.45, 1.36, 1.25, 1.14, 1.06, 1.02, 1.02]
    N = 26
    rows = []
    for j, z in enumerate(zs):
        a0 = lerp(.74, .60, smooth(1.02, 1.52, z))
        row = []
        for i in range(-1, N + 2):
            u = min(1, max(0, i / N))
            # deux colonnes serrées de chaque côté : le liseré
            u = {0: 0, 1: .028, N - 1: .972, N: 1}.get(min(N, max(0, i)), u)
            sunk = j in (0, len(zs) - 1) or i in (-1, N + 1)
            thick = .062 if (min(N, max(0, i)) in (0, 1, N - 1, N) or j >= len(zs) - 3) else .048
            row.append(on_body(lerp(a0, 2 * PI - a0, u), z, -.012 if sunk else thick))
        rows.append(row)
    p.grid(rows, lambda a, b: 1 if b in (0, 1, N, N + 1) or a >= len(zs) - 3 else 0)
    for s in (1, -1):                                                     # boutons de laiton et poches à rabat
        for z in (1.13, 1.26, 1.39):
            a = s * (lerp(.74, .60, smooth(1.02, 1.52, z)) + .20)
            q, q2 = on_body(a, z, .046), on_body(a, z, .10)
            Fb = frame(q2 - q, V((0, 0, 1)))
            p.loft([ring(q + Fb @ V((0, 0, h)), r, r, 8, M=Fb) for h, r in ((-.004, .030), (.014, .030), (.024, .020))], [2, 2])
    done(p, waist_weights)

    # ---------------- bouée dans le dos
    p = P('Bouee', 'orange', 'creme', 'corde')
    c = on_body(PI, 1.24, .115)
    Fb = Matrix.Rotation(math.radians(9), 3, 'X') @ frame((0, 1, 0), V((0, 0, 1)))
    torus(p, c, Fb, .275, .275, .098, 24, 8, mat=lambda i: 1 if (i % 6) in (0, 1) else 0, squash=.82)
    for i in range(4):                                                    # cordage : quatre brides et leurs arcs
        a = (i * 6 + 1) * 2 * PI / 24
        Ft = Fb @ Matrix.Rotation(a, 3, 'Z')
        torus(p, c + Ft @ V((.275, 0, 0)), Ft @ Matrix.Rotation(PI / 2, 3, 'X'), .108, .090, .017, 10, 6, 2)
        b = [a + 2 * PI / 4 * k / 6 for k in range(7)]
        tube(p, [c + Fb @ V((math.cos(t) * (.375 + .035 * math.sin(PI * k / 6)), math.sin(t) * (.375 + .035 * math.sin(PI * k / 6)), .0)) for k, t in enumerate(b)], .015, 6, 2, up=Fb @ V((0, 0, 1)))
    done(p, 'spine', 50)

    # ---------------- tête sans cou, col roulé
    p = P('Tete', 'peau')
    HP = [(1.50, .36, .32, -.03), (1.60, .425, .375, -.045), (1.72, .440, .392, -.060), (1.85, .425, .388, -.070), (1.98, .388, .362, -.070), (2.09, .325, .312, -.060),
          (2.175, .235, .228, -.045), (2.215, .130, .125, -.035)]
    p.loft([ring((0, cy, z), a, b, 24, 2.15) for z, a, b, cy in HP], dome1=V((0, 0, .02)))
    head = p.build(coll)
    face = Surface(head)
    skin(head, rig, 'head')

    p = P('Col_Roule', 'creme')
    rib = lambda k: lambda a: 1 + k * (1 if round((a + 3 * PI / 4) * 32 / (2 * PI)) % 2 else -1)
    p.loft([ring((0, cy, z), a, b, 32, 2.15, wave=rib(k)) for z, a, b, cy, k in ((1.50, .43, .36, -.03, 0), (1.495, .505, .435, -.035, .008), (1.53, .528, .458, -.038, .012),
            (1.585, .522, .452, -.042, .012), (1.625, .492, .428, -.045, .008), (1.625, .448, .395, -.045, 0), (1.57, .41, .36, -.045, 0))], cap0=False, cap1=False)
    done(p, 'spine', 60)

    # museau : deux grosses babines, truffe, menton
    p = P('Museau', 'museau', 'peau2', 'fonce', 'trou', 'reflet')
    ball(p, (0, -.330, 1.625), (.215, .150, .115), 4, 1, e=2.3)
    for s in (1, -1):
        T = Matrix.Rotation(s * math.radians(-14), 3, 'Y') @ Matrix.Rotation(s * math.radians(10), 3, 'Z')
        ball(p, (s * .158, -.455, 1.755), (.198, .152, .138), 6, 0, M=T, e=2.35)
        for x, z, k in ((.105, .035, 1), (.150, -.030, 1), (.205, .040, 1), (.245, -.020, .8)):
            d = V((s * (x - .158) * 1.0, -.30, z)).normalized()
            q = V((s * .158, -.455, 1.755)) + T @ V((d.x * .19 * 1.02, -.146 * math.sqrt(max(.1, 1 - ((x - .158) / .198) ** 2 - (z / .138) ** 2)), d.z * .4))
            q.x, q.z = s * x, 1.755 + z
            ball(p, q, (.0135 * k,) * 3, 2, 2)
    ball(p, (0, -.590, 1.862), (.098, .070, .060), 4, 2, e=2.4)
    blob(p, lambda x, z, h: V((x, -.652 - h, z)), lambda a: (-.030 + .026 * math.cos(a), 1.886 + .011 * math.sin(a)), (-.030, 1.886), .010, 0, 4, rings=0, n=8, sink=-.0)
    done(p, 'head')

    p = P('Moustache', 'poil')
    for s in (1, -1):
        for x, z, dx, dz, l in ((.300, 1.790, .95, .16, .23), (.318, 1.735, .98, -.12, .27), (.290, 1.680, .88, -.42, .22)):
            a = V((s * x, -.490, z))
            d = V((s * dx, -.10, dz)).normalized()
            tube(p, [a, a + d * l * .45 + V((0, 0, .012)), a + d * l * .8, a + d * l + V((0, 0, -.022))], (.021, .017, .011, .004), 6, 0)
    done(p, 'head')

    # défenses : l'une entière, l'autre cassée et sertie de laiton
    p = P('Defenses', 'ivoire', 'laiton')
    path = [(.132, -.520, 1.700), (.140, -.560, 1.560), (.150, -.592, 1.42), (.158, -.598, 1.28), (.160, -.576, 1.150), (.160, -.555, 1.085)]
    tube(p, [mx(V(q), -1) for q in path], (.066, .064, .056, .044, .026, .010), 10)
    tube(p, [V(q) for q in path[:3]] + [V((.153, -.597, 1.375))], (.066, .064, .056, .053), 10, 0, round_ends=False)
    tube(p, [V((.1515, -.594, 1.425)), V((.153, -.597, 1.395)), V((.1545, -.599, 1.345)), V((.155, -.600, 1.325))], (.0665, .0665, .064, .050), 10, 1, round_ends=False)
    done(p, 'head')

    # arête de poisson mâchonnée au coin de la bouche
    p = P('Arete', 'poil', 'fonce')
    a, d = V((.262, -.520, 1.612)), V((.88, -.46, -.02)).normalized()
    Fa = Matrix((d, d.cross(V((0, 0, 1))).normalized(), d.cross(V((0, 0, 1))).normalized().cross(d) * -1)).transposed()
    if Fa.determinant() < 0:
        Fa = Fa @ Matrix.Diagonal((1, -1, 1))
    tube(p, [a - d * .06, a + d * .12, a + d * .25], (.014, .013, .012), 6)
    for x, l in ((.075, .078), (.130, .066), (.185, .050)):
        slab(p, [((x - .010, l), (x + .010, l)), ((x - .006, 0), (x + .014, 0)), ((x - .010, -l), (x + .010, -l))], .016, Fa, a)
    slab(p, [((.240, .014), (.240, -.014)), ((.290, .070), (.290, -.070)), ((.335, .090), (.335, -.090))], .020, Fa, a)
    done(p, 'head')

    # yeux ambre sous de grosses paupières, sourcils broussailleux
    for s, n in ((1, 'L'), (-1, 'R')):
        cx, cz, R = .170, 1.958, .098
        z0, sl = (.030, .30) if s > 0 else (.006, .36)
        cut = lambda x, d=0.0: cz + z0 + sl * (x - cx) + d
        out = lambda r, ox=0, oz=0, rz=None, d=0.0: lambda a: (s * (cx + ox + r * math.cos(a)), min(cz + oz + (rz or r) * math.sin(a), cut(cx + ox + r * math.cos(a), d)))
        ctr = (s * cx, cz - .035)
        p = P('Oeil.' + n, 'peau2', 'blanc', 'ambre', 'pupille', 'reflet', 'peau')
        blob(p, face.front, lambda a: (s * (cx + R * 1.24 * math.cos(a)), cz + R * 1.16 * math.sin(a)), (s * cx, cz), .010, .006, 0)
        blob(p, face.front, out(R, rz=R * .98), ctr, .018, .018, 1, rings=3)
        blob(p, face.front, out(.055, -.020, -.006, .060, -.002), (s * (cx - .020), cz - .030), .040, .003, 2)
        blob(p, face.front, out(.030, -.022, -.004, .036, -.003), (s * (cx - .022), cz - .020), .048, .001, 3, n=12)
        hx = s * (cx - .020) - .024
        blob(p, face.front, lambda a: (hx + .013 * math.cos(a), cz + .004 + .015 * math.sin(a)), (hx, cz + .004), .054, 0, 4, rings=0, n=8)
        rr = R * 1.06
        xs = [cx - rr + 2 * rr * i / 200 for i in range(201)]
        xs = [x for x in xs if cz + math.sqrt(max(0, rr ** 2 - (x - cx) ** 2)) > cut(x)]
        X = lambda u: lerp(xs[0], xs[-1], .5 - .5 * math.cos(PI * u))
        strip(p, face.front, lambda u: (s * X(u), max(cut(X(u)), cz + math.sqrt(max(0, rr ** 2 - (X(u) - cx) ** 2)))), lambda u: (s * X(u), cut(X(u))), 10, 3, .052, 5)
        done(p, 'head')

        p = P('Sourcil.' + n, 'poil')
        lift = .022 if s > 0 else 0
        pts = [(.035, 2.010 + lift * .3), (.085, 2.040 + lift), (.165, 2.075 + lift * 1.3), (.245, 2.080 + lift), (.315, 2.050 + lift * .4)]
        tube(p, [face.front(s * x, z, .030) for x, z in pts], (.030, .046, .052, .044, .018), 8, squash=.80, up=V((0, 0, 1)))
        done(p, 'head')
    p = P('Cicatrice', 'museau')
    strip(p, face.front, lambda u: (lerp(.262, .285, u), lerp(2.02, 1.86, u)), lambda u: (lerp(.262, .285, u) + .018 * math.sin(PI * u) + .003, lerp(2.02, 1.86, u) + .004), 4, 1, .020)
    done(p, 'head')

    # ---------------- bonnet de docker, minuscule sur ce crâne
    T = Matrix.Rotation(math.radians(8), 3, 'Y') @ Matrix.Rotation(math.radians(-9), 3, 'X')
    o = V((.015, -.030, 2.150))
    H = lambda z, r, k=0.0, dx=0: ring(o + T @ V((dx, 0, z)), r, r * .97, 32, M=T, wave=rib(k))
    p = P('Bonnet', 'orange', 'corde')
    p.loft([H(-.045, .250), H(-.045, .285, .012), H(-.015, .302, .020), H(.055, .300, .020), H(.082, .284, .012), H(.082, .262), H(.135, .258, .010), H(.20, .232, .010, .008),
            H(.258, .184, .008, .018), H(.290, .128, 0, .028)], [0] * 9, dome1=T @ V((.004, 0, .026)))
    done(p, 'hat', 60)

    # ---------------- bras : manche retroussée, avant-bras géant, bracelet de force
    d = (WRIST - SHOULDER).normalized()
    LA = (WRIST - SHOULDER).length
    axis = lambda t: SHOULDER + (ELBOW - SHOULDER) * t / .45 if t < .45 else ELBOW.lerp(WRIST, (t - .45) / .55)
    FU, FF = frame(ELBOW - SHOULDER), frame(FDIR)
    for s, n in ((1, 'L'), (-1, 'R')):
        def rings(prof, seg=16):
            out = []
            for t, r, *c in prof:
                A = FU if t < .36 else FF if t > .54 else frame((ELBOW - SHOULDER).normalized().lerp(FDIR, (t - .36) / .18))
                off = A @ V((0, c[0] if c else 0, 0))
                out.append([mx(q, s) for q in ring(axis(t) + off, r, r, seg, M=A)])
            return out
        p = P('Manche.' + n, 'creme', 'raie')
        p.loft(rings([(-.24, .13), (-.12, .195), (.00, .218), (.10, .212), (.195, .196), (.200, .216), (.225, .226), (.275, .224), (.298, .210), (.285, .150), (.22, .12)]), [1, 0, 1, 0, 0, 0, 0, 0, 0, 0])
        done(p, arm_weights(s))
        p = P('Bras.' + n, 'peau')
        p.loft(rings([(.20, .125), (.32, .128), (.42, .138), (.50, .158), (.58, .186), (.67, .202), (.76, .196), (.85, .172), (.94, .142), (1.04, .125)]))
        arm = p.build(coll)
        fa = Surface(arm)
        skin(arm, rig, arm_weights(s))
        p = P('Bracelet.' + n, 'cuir', 'cuir2', 'laiton')
        p.loft(rings([(.845, .160), (.840, .186), (.852, .194), (.875, .190), (.875, .180), (.955, .160), (.955, .170), (.980, .165), (.992, .154), (.985, .120)]), [1, 1, 1, 1, 0, 1, 1, 1, 1], cap0=False, cap1=False)
        for k in range(8):
            a = 2 * PI * k / 8 + PI / 8
            e = FF @ V((math.cos(a), math.sin(a), 0))
            q = axis(.915) + e * .168
            Fr = frame(e, FDIR)
            p.loft([[mx(v, s) for v in ring(q + e * h, r, r, 8, M=Fr)] for h, r in ((-.004, .020), (.012, .020), (.020, .012))], [2, 2])
        done(p, f'forearm.{n}')

        if s < 0:                                                         # tatouage d'ancre, projeté sur l'avant-bras droit
            p = P('Tatouage', 'raie')
            mid = mx(ELBOW.lerp(WRIST, .40), s)
            ex = V((WRIST.x - ELBOW.x, 0, WRIST.z - ELBOW.z)).normalized()
            ex = V((-ex.x, 0, ex.z))                                      # vers la main
            ey = V((-ex.z, 0, ex.x))
            def tat(u, v, h):
                w = mid + ex * v + ey * u
                return fa.front(w.x, w.z, h)
            q = dict(off=.005, sink=.004)
            strip(p, tat, lambda u: (lerp(-.011, .011, u), -.075), lambda u: (lerp(-.011, .011, u), .085), 1, 5, **q)
            strip(p, tat, lambda u: (lerp(-.048, .048, u), -.046), lambda u: (lerp(-.048, .048, u), -.026), 3, 1, **q)
            strip(p, tat, lambda u: (lerp(-.078, .078, u), .090 - .055 * (2 * u - 1) ** 2), lambda u: (lerp(-.078, .078, u) * .92, .066 - .050 * (2 * u - 1) ** 2), 8, 1, **q)
            blob(p, tat, lambda a: (.021 * math.cos(a), -.088 + .021 * math.sin(a)), (0, -.088), .005, 0, 0, rings=0, n=8, sink=.004)
            done(p, f'forearm.{n}')

        # main : grosse paume, trois doigts boudinés et un pouce
        p = P('Main.' + n, 'peau')
        Fm = Matrix((FTH, FB, FDIR)).transposed()
        pr = lambda k, a, b, o_=0: [mx(q, s) for q in ring(WRIST + FDIR * k + FTH * o_, a, b, 16, 2.7, M=Fm)]
        p.loft([pr(-.03, .100, .095), pr(.02, .128, .105), pr(.09, .172, .118, .006), pr(.17, .182, .112, .004), pr(.225, .168, .088), pr(.250, .130, .055)])
        done(p, f'hand.{n}', 60)
        for fn, (pts, r) in FINGERS.items():
            p = P(f'{fn}.{n}', 'peau', 'peau2')
            a, b, c = pts
            d1, d2 = (b - a).normalized(), (c - b).normalized()
            dm = (d1 + d2).normalized()
            st = [(a - d1 * .05, d1, .80), (a + d1 * .02, d1, .98), (a.lerp(b, .55), d1, 1.0), (b, dm, 1.02), (b.lerp(c, .5), d2, 1.04), (b.lerp(c, .92), d2, .92), (c + d2 * .030, d2, .52)]
            p.loft([[mx(v, s) for v in ring(q, r * k, r * k * .98, 8, 2.4, M=frame(e, FTH))] for q, e, k in st], [0] * 6)

            def fw(co, a=mx(a, s), b=mx(b, s), dm=mx(dm, s), fn=fn, n=n):
                k = smooth(-.018, .018, (co - b).dot(dm))
                return {f'{fn}_1.{n}': 1 - k, f'{fn}_2.{n}': k}
            done(p, fw, 60)

        # ---------------- pattes courtes, ourlet roulé, palmes
        cx = HIP.x
        p = P('Jambe.' + n, 'prune', 'cuir2', 'peau')
        X = lambda z, r, x=0: ring((s * (cx + .01 + x), 0, z), r, r * .98, 16)
        p.loft([X(.60, .20), X(.46, .228), X(.34, .218), X(.300, .212), X(.296, .236), X(.280, .246), X(.225, .246), X(.208, .236), X(.215, .17), X(.27, .13)], [0, 0, 0, 1, 1, 1, 1, 1, 0])
        p.loft([X(z, r, .01) for z, r in ((.30, .118), (.20, .118), (.13, .130), (.09, .10))], [2] * 3)
        done(p, leg_weights(s))
        p = P('Palme.' + n, 'peau', 'peau2', 'ivoire')
        turn = Matrix.Rotation(s * math.radians(17), 3, 'Z')
        W = lambda x, y, z: V((s * ANKLE.x, 0, 0)) + turn @ V((x, y, z))
        prof = [(.0, .165, .235, -.115), (.014, .180, .250, -.115), (.050, .180, .250, -.112), (.095, .160, .210, -.080), (.140, .135, .150, -.025), (.165, .10, .105, .0)]
        p.loft([[W(0, 0, 0) + turn @ q for q in ring((0, cy, z), a, b, 16, 2.3, egg=.22)] for z, a, b, cy in prof], [1, 0, 0, 0, 0])
        for x, y1, r in ((-.150, -.390, .072), (0, -.440, .078), (.150, -.390, .072)):   # trois orteils et leurs griffes
            tube(p, [W(x * .55, -.18, .078), W(x * .85, -.30, .070), W(x, y1 + .02, .060)], (r * .85, r, r * .92), 8, 0, squash=.80, up=V((1, 0, 0)))
            tube(p, [W(x * 1.02, y1 - .020, .062), W(x * 1.05, y1 - .062, .050), W(x * 1.06, y1 - .092, .034)], (r * .42, r * .34, r * .10), 6, 2, up=V((1, 0, 0)))
        done(p, f'foot.{n}', 60)

    # ---------------- l'ancre (accessoire séparé)
    hold = bpy.data.objects.new(ACCESSOIRE, None)
    coll.objects.link(hold)
    p = P(ACCESSOIRE + '_Mesh', 'metal', 'orange', 'cuir', 'laiton', 'corde', 'fonce')
    q = lambda z, a, b, e=4: ring((0, 0, z), a, b, 12, e)
    p.loft([q(.0, .060, .060), q(.03, .105, .088), q(.12, .100, .082), q(.17, .066, .060), q(.48, .050, .047), q(.48, .058, .054), q(.80, .056, .052), q(.80, .048, .045), q(.98, .052, .048),
            q(1.00, .078, .070), q(1.10, .078, .070), q(1.12, .050, .046)], [0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0])
    for s in (1, -1):
        arc = [V((s * x, 0, z)) for x, z in ((.02, .060), (.16, .072), (.30, .125), (.41, .225), (.475, .345))]
        rows = []
        for i, c in enumerate(arc):
            dd = arc[min(i + 1, 4)] - arc[max(i - 1, 0)]
            rows.append(ring(c, *((.082, .078), (.080, .074), (.074, .068), (.064, .058), (.052, .046))[i], 8, 4, M=frame(dd, V((0, 1, 0)))))
        p.loft(rows, [0] * 4)
        # patte en pointe : deux pans autour d'une arête centrale
        tip, ex_, ez_ = arc[-1], (arc[-1] - arc[-2]).normalized(), None
        nrm = V((-ex_.z * s, 0, ex_.x * s))
        for zz, m in ((0, 0),):
            L = [(-.19, .050, .034), (-.13, .175, .042), (-.02, .190, .048), (.11, .095, .040), (.20, .012, .016)]
            rr = []
            for u, w, h in L:
                b = tip + ex_ * u + nrm * .030
                rr.append([b + V((0, -w, 0)) + nrm * .0, b + nrm * h, b + V((0, w, 0)), b - nrm * h])
            ids = [[p.add(v) for v in r] for r in rr]
            for i in range(4):
                for k in range(4):
                    p.face([ids[i][k], ids[i][(k + 1) % 4], ids[i + 1][(k + 1) % 4], ids[i + 1][k]], m)
            p.face(ids[0][::-1], m)
            p.face(ids[-1], m)
    Fx = frame((1, 0, 0))
    p.loft([ring((x, 0, 1.05), r, r, 8, M=Fx) for x, r in ((-.335, .034), (-.325, .054), (-.27, .054), (-.265, .044), (-.12, .056), (.12, .056), (.265, .044), (.27, .054), (.325, .054), (.335, .034))],
           [3, 3, 3, 2, 2, 2, 3, 3, 3])
    torus(p, (0, 0, 1.215), Matrix.Rotation(PI / 2, 3, 'X'), .092, .092, .026, 16, 8, 0)
    # quelques maillons de chaîne qui pendent
    q0 = V((.082, 0, 1.250))
    for k, ang in enumerate((-28, -62, -84, -92, -90)):
        u = V((math.cos(math.radians(ang)), 0, math.sin(math.radians(ang))))
        side = V((0, 1, 0)) if k % 2 == 0 else u.cross(V((0, 1, 0)))
        R = Matrix((u, side, u.cross(side))).transposed()
        torus(p, q0 + u * .050, R, .070, .044, .019, 12, 6, 5)
        q0 = q0 + u * .100
    ob = p.build(coll)
    rest_attr(ob)
    ob.parent = hold
    hold.location = (2.3, 0, 0)
    return rig, coll, M


def pose_hero(rig):
    """Pose de présentation : ancre brandie, poing en avant, bien campé sur ses palmes."""
    p = Pose(rig, (FDIR, FTH, FB))
    p.rot('hips', 'Z', -8)
    p.rot('hips', 'Y', 4)
    p.rot('spine', 'Y', 5)
    p.rot('spine', 'Z', -8)
    p.rot('spine', 'X', 5)
    p.rot('head', 'Z', 18)
    p.rot('head', 'Y', -10)
    p.rot('head', 'X', 4)
    p.rot('hat', 'Y', -6)
    p.aim('upperarm.R', (-.90, -.10, .30))
    p.aim('forearm.R', (-.86, -.30, .62))
    p.orient('hand.R', (-.05, -.95, .20), (-.34, .18, .92), -1)
    p.curl('R', (38, 48), (30, 50))
    p.aim('upperarm.L', (.88, -.26, -.36))
    p.aim('forearm.L', (.50, -.84, .20))
    p.orient('hand.L', (.22, -.95, .18), (-.42, .08, .90), 1)
    p.curl('L', (72, 88), (30, 52))
    p.aim('thigh.L', (.26, -.12, -1))
    p.aim('thigh.R', (-.30, .06, -1))
    p.flat_foot('foot.L', 14)
    p.flat_foot('foot.R', -16)
    p.ground()
    R = p.moved('hand.R')                                             # le manche passe dans le poing droit
    f, t, b = mx(FDIR, -1), mx(FTH, -1), mx(FB, -1)
    grip = p.pb['hand.R'].matrix.translation + R @ (mx(PALM - WRIST, -1) + f * .035 - b * .150)
    z = R @ t
    x = (R @ f).cross(z).normalized()
    A = Matrix((x, z.cross(x), z)).transposed()
    bpy.data.objects[ACCESSOIRE].matrix_world = (Matrix.Translation(grip) @ (A @ Matrix.Rotation(PI, 3, 'X')).to_4x4()
                                                 @ Matrix.Translation(V((0, 0, -.66))))
    bpy.context.view_layer.update()


if __name__ == '__main__':
    rig, coll, M = build()
    me = [o.data for o in coll.objects if o.type == 'MESH']
    print('objets', len(me), 'faces', sum(len(m.polygons) for m in me), 'triangles', sum(len(p.vertices) - 2 for m in me for p in m.polygons))
