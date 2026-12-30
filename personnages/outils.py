"""Outils de modélisation et de peinture par script pour Blender (bpy 5.x)."""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

PI = math.pi
V = Vector


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


# ------------------------------------------------------------------ matériaux
class Nodes:
    """Petite aide pour écrire des noeuds de shader comme des expressions."""

    def __init__(self, tree):
        self.t = tree

    def new(self, kind, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def put(self, sock, val):
        if isinstance(val, bpy.types.NodeSocket):
            self.t.links.new(val, sock)
        else:
            sock.default_value = val

    def math(self, op, a, b=0.0, c=0.0):
        n = self.new('ShaderNodeMath', operation=op)
        for s, v in zip(n.inputs, (a, b, c)):
            self.put(s, v)
        return n.outputs[0]

    def sstep(self, a, b, x):
        n = self.new('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
        for s, v in zip(n.inputs, (x, a, b, 0.0, 1.0)):
            self.put(s, v)
        return n.outputs[0]

    def mix(self, f, a, b):
        n = self.new('ShaderNodeMix', data_type='RGBA')
        self.put(n.inputs[0], f)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return n.outputs[2]

    def rest(self):
        """Position au repos : les motifs restent collés à la peau une fois le perso posé."""
        a = self.new('ShaderNodeAttribute', attribute_name='rest')
        s = self.new('ShaderNodeSeparateXYZ')
        self.t.links.new(a.outputs['Vector'], s.inputs[0])
        return s.outputs


GLOW = 0.38     # part de couleur indépendante de la lumière


def paint(name, base, shade, light, zr=None, pattern=None, ao=0.10, rough=0.65, spec=0.12, edge=0.8):
    """Look « texture peinte » : dégradé haut/bas, arêtes éclaircies, creux assombris, presque pas de brillance."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = srgb(base)
    nd = Nodes(m.node_tree)
    bsdf = m.node_tree.nodes['Principled BSDF']
    geo = nd.new('ShaderNodeNewGeometry')
    sep = nd.new('ShaderNodeSeparateXYZ')
    m.node_tree.links.new(geo.outputs['Normal'], sep.inputs[0])
    up = nd.math('MULTIPLY_ADD', sep.outputs[2], 0.5, 0.5)
    x, y, z = nd.rest()
    t = nd.math('ADD', nd.math('MULTIPLY', up, 0.45), nd.math('MULTIPLY', nd.sstep(zr[0], zr[1], z), 0.55)) if zr else up
    cols = [srgb(base), srgb(shade), srgb(light)]
    if pattern:
        cols = pattern(nd, x, y, z, cols)
    c = nd.mix(nd.sstep(0.02, 0.55, t), cols[1], cols[0])
    c = nd.mix(nd.math('MULTIPLY', nd.sstep(0.62, 1.0, t), 0.6), c, cols[2])
    cv = nd.new('ShaderNodeAttribute', attribute_name='convexe').outputs['Fac']
    c = nd.mix(nd.math('MULTIPLY', nd.sstep(0.18, 0.75, cv), edge), c, cols[2])
    occ = nd.new('ShaderNodeAmbientOcclusion', samples=8)
    occ.inputs['Distance'].default_value = ao
    c = nd.mix(nd.sstep(0.12, 0.75, occ.outputs['AO']), nd.mix(0.45, cols[1], srgb('#1B1236')), c)
    finish(m, nd, bsdf, c, rough, spec, GLOW)
    return m


def finish(m, nd, bsdf, c, rough, spec, glow):
    out = nd.new('NodeReroute')
    out.name = out.label = 'PAINT'
    nd.put(out.inputs[0], c)
    nd.put(bsdf.inputs['Base Color'], out.outputs[0])
    nd.put(bsdf.inputs['Emission Color'], out.outputs[0])
    bsdf.inputs['Emission Strength'].default_value = glow
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Specular IOR Level'].default_value = spec


def flat(name, color, rough=0.5, glow=GLOW, spec=0.12):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = srgb(color)
    nd = Nodes(m.node_tree)
    rgb = nd.new('ShaderNodeRGB')
    rgb.outputs[0].default_value = srgb(color)
    finish(m, nd, m.node_tree.nodes['Principled BSDF'], rgb.outputs[0], rough, spec, glow)
    return m


# ------------------------------------------------------------------ géométrie
class Part:
    """Accumule des sommets et des quads, puis crée l'objet Blender."""

    def __init__(self, name, mats):
        self.name, self.mats = name, mats
        self.v, self.f, self.mi = [], [], []

    def add(self, co):
        self.v.append(V(co))
        return len(self.v) - 1

    def face(self, idx, mat=0):
        self.f.append(idx)
        self.mi.append(mat)

    def grid_cap(self, ring, mat=0, flip=False, dome=V((0, 0, 0))):
        """Ferme un anneau de 4k sommets par une grille k x k : aucun triangle, aucun pôle en étoile."""
        n = len(ring)
        k = n // 4
        P = [[None] * (k + 1) for _ in range(k + 1)]
        for i in range(k + 1):
            P[i][0], P[k][i] = ring[i], ring[k + i]
            P[i][k], P[0][i] = ring[(3 * k - i) % n], ring[(4 * k - i) % n]
        co = lambda i: self.v[i]
        c00, c10, c01, c11 = co(P[0][0]), co(P[k][0]), co(P[0][k]), co(P[k][k])
        for i in range(1, k):
            for j in range(1, k):
                u, w = i / k, j / k
                p = (co(P[i][0]) * (1 - w) + co(P[i][k]) * w + co(P[0][j]) * (1 - u) + co(P[k][j]) * u
                     - (c00 * (1 - u) * (1 - w) + c10 * u * (1 - w) + c01 * (1 - u) * w + c11 * u * w))
                P[i][j] = self.add(p + dome * (1 - max(abs(2 * u - 1), abs(2 * w - 1)) ** 2))
        for i in range(k):
            for j in range(k):
                q = [P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]]
                self.face(q[::-1] if flip else q, mat)

    def loft(self, rings, mats=None, cap0=True, cap1=True, dome0=V((0, 0, 0)), dome1=V((0, 0, 0))):
        ids = [[self.add(p) for p in r] for r in rings]
        n = len(rings[0])
        for a in range(len(ids) - 1):
            for i in range(n):
                j = (i + 1) % n
                self.face([ids[a][i], ids[a][j], ids[a + 1][j], ids[a + 1][i]], mats[a] if mats else 0)
        if cap0:
            self.grid_cap(ids[0], mats[0] if mats else 0, True, dome0)
        if cap1:
            self.grid_cap(ids[-1], mats[-1] if mats else 0, False, dome1)
        return ids

    def grid(self, pts, mat=0, flip=False):
        ids = [[self.add(p) for p in row] for row in pts]
        for a in range(len(ids) - 1):
            for b in range(len(ids[0]) - 1):
                q = [ids[a][b], ids[a][b + 1], ids[a + 1][b + 1], ids[a + 1][b]]
                self.face(q[::-1] if flip else q, mat(a, b) if callable(mat) else mat)
        return ids

    def build(self, coll=None, sharp=42):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([tuple(p) for p in self.v], [], self.f)
        for m in self.mats:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', self.mi)
        ob = bpy.data.objects.new(self.name, me)
        (coll or bpy.context.scene.collection).objects.link(ob)
        finalize(ob, sharp)
        return ob


def finalize(ob, sharp=42):
    """Normales cohérentes, arêtes vives, et convexité par sommet pour peindre les arêtes en clair."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    lay = bm.verts.layers.float.new('convexe')
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0) < math.radians(sharp)
    for v in bm.verts:
        a = [e.calc_face_angle_signed(0) for e in v.link_edges if len(e.link_faces) == 2]
        v[lay] = max(0.0, max(a, default=0.0))
    bm.to_mesh(ob.data)
    bm.free()


def fix_normals(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def ring(c, rx, ry, n=16, p=2.0, M=None, egg=0.0, wave=None):
    """Anneau superelliptique dans le plan XY local. Le premier sommet est dans un coin (pour grid_cap)."""
    out = []
    for i in range(n):
        a = 2 * PI * i / n - 3 * PI / 4
        ca, sa = math.cos(a), math.sin(a)
        r = (abs(ca) ** p + abs(sa) ** p) ** (-1 / p)
        if wave:
            r *= wave(a)
        x, y = r * ca, r * sa
        x *= 1 + egg * (-y)
        q = V((x * rx, y * ry, 0))
        out.append(V(c) + (M @ q if M else q))
    return out


def frame(d, up=V((0, -1, 0))):
    """Base orthonormée dont Z suit d, et X se rapproche de up."""
    z = V(d).normalized()
    x = (V(up) - z * V(up).dot(z)).normalized()
    y = z.cross(x)
    return Matrix((x, y, z)).transposed()


def tube(part, path, radii, n=8, mat=0, squash=1.0, up=V((0, -1, 0)), mats=None, round_ends=True):
    """Balaye une ellipse le long d'une courbe, avec des bouts arrondis."""
    path = [V(p) for p in path]
    rings = []
    m = len(path)
    for i, p in enumerate(path):
        d = path[min(i + 1, m - 1)] - path[max(i - 1, 0)]
        F = frame(d, up)
        r = radii[i] if hasattr(radii, '__len__') else radii
        if round_ends and i == 0:
            rings.append(ring(p - d.normalized() * r * 0.6, r * 0.6, r * 0.6 * squash, n, M=F))
        rings.append(ring(p, r, r * squash, n, M=F))
        if round_ends and i == m - 1:
            rings.append(ring(p + d.normalized() * r * 0.6, r * 0.6, r * 0.6 * squash, n, M=F))
    part.loft(rings, mats or [mat] * (len(rings) - 1))


def ball(part, c, r, n=4, mat=0, M=None, e=2.0):
    """Sphère-cube (quads uniquement). r peut être un triplet ; e > 2 donne une forme plus carrée."""
    r = V((r, r, r)) if not hasattr(r, '__len__') else V(r)
    idx = {}
    def vert(q):
        key = tuple(round(x, 5) for x in q)
        if key not in idx:
            t = V([math.tan(x * PI / 4) for x in q])
            t /= (abs(t.x) ** e + abs(t.y) ** e + abs(t.z) ** e) ** (1 / e)
            t = V((t.x * r.x, t.y * r.y, t.z * r.z))
            idx[key] = part.add(V(c) + (M @ t if M else t))
        return idx[key]
    for ax in range(3):
        for s in (-1, 1):
            for i in range(n):
                for j in range(n):
                    q = []
                    for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        p = [0, 0, 0]
                        p[ax] = s
                        p[(ax + 1) % 3] = -1 + 2 * (i + di) / n
                        p[(ax + 2) % 3] = -1 + 2 * (j + dj) / n
                        q.append(vert(p))
                    part.face(q if s > 0 else q[::-1], mat)


class Surface:
    """Projette des formes sur un objet déjà modelé (yeux, bouche, boutons, poches)."""

    def __init__(self, ob):
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        self.bvh = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
        ev.to_mesh_clear()

    def front(self, x, z, off=0.0):
        co, no, _, _ = self.bvh.ray_cast(V((x, -3, z)), V((0, 1, 0)))
        if co is None:
            co, no, _, _ = self.bvh.find_nearest(V((x, -0.4, z)))
        return co + (no if no.y < 0 else -no) * off

    def radial(self, a, z, off=0.0):
        d = V((math.sin(a), -math.cos(a), 0))
        co, no, _, _ = self.bvh.ray_cast(d * 3 + V((0, 0, z)), -d)
        return co + (no if no.dot(d) > 0 else -no) * off


def blob(part, place, outline, center, off, bulge=0.0, mat=0, rings=2, n=16, sink=0.012):
    """Pastille bombée. place(x, z, h) donne un point 3D à la hauteur h ; le bord est enfoncé dans le support."""
    pts = [V(outline(2 * PI * i / n - 3 * PI / 4)) for i in range(n)]
    c = V(center)
    loops = [[place(p.x, p.y, -sink) for p in pts]]
    for k in range(rings + 1):
        s = 1 - 0.5 * k / rings if rings else 1
        loops.append([place(*(c + (p - c) * s), off + bulge * (1 - s * s)) for p in pts])
    ids = [[part.add(q) for q in l] for l in loops]
    for a in range(len(ids) - 1):
        for i in range(n):
            j = (i + 1) % n
            part.face([ids[a][i], ids[a][j], ids[a + 1][j], ids[a + 1][i]], mat)
    part.grid_cap(ids[-1], mat)


def strip(part, place, top, bot, n, m, off, mat=0, sink=0.012):
    """Bande épaisse entre deux courbes top(u) et bot(u), plaquée sur un support."""
    rows = []
    for j in range(-1, m + 2):
        row = []
        for i in range(-1, n + 2):
            u, w = min(1, max(0, i / n)), min(1, max(0, j / m))
            p = V(top(u)).lerp(V(bot(u)), w)
            row.append(place(p.x, p.y, -sink if i < 0 or j < 0 or i > n or j > m else off))
        rows.append(row)
    part.grid(rows, mat)


def slab(part, pts, depth, M, loc, mat=0, bevel=0.0):
    """Plaque à partir de deux bords pts = [(haut, bas), ...] en 2D (x, z), avec une épaisseur selon y."""
    rows = []
    for a, b in pts:
        rows.append([V(loc) + M @ V((x, y, z)) for x, y, z in
                     ((a[0], -depth / 2, a[1]), (b[0], -depth / 2, b[1]), (b[0], depth / 2, b[1]), (a[0], depth / 2, a[1]))])
    ids = [[part.add(q) for q in r] for r in rows]
    for a in range(len(ids) - 1):
        for i in range(4):
            j = (i + 1) % 4
            part.face([ids[a][i], ids[a][j], ids[a + 1][j], ids[a + 1][i]], mat)
    part.face(ids[0][::-1], mat)
    part.face(ids[-1], mat)


def torus(part, c, M, rx, ry, r, seg=16, n=8, mat=0, squash=1.0):
    """Anneau fermé dans le plan XY de M. mat peut être une fonction du segment."""
    ids = []
    for i in range(seg):
        a = 2 * PI * i / seg
        nrm = V((math.cos(a) / rx, math.sin(a) / ry, 0)).normalized()
        o = V((math.cos(a) * rx, math.sin(a) * ry, 0))
        ids.append([part.add(V(c) + M @ (o + nrm * r * math.cos(b) + V((0, 0, r * squash * math.sin(b)))))
                    for b in (2 * PI * k / n + PI / n for k in range(n))])
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(n):
            l = (k + 1) % n
            part.face([ids[i][k], ids[i][l], ids[j][l], ids[j][k]], mat(i) if callable(mat) else mat)


# ------------------------------------------------------------------ squelette et pose
def mx(p, s):
    return V((p.x * s, p.y, p.z))


def make_rig(coll, name, bones):
    arm = bpy.data.armatures.new('Squelette')
    rig = bpy.data.objects.new(name + '_Rig', arm)
    coll.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for name, (h, t, par) in bones.items():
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


class Pose:
    """Aide à la pose. hand = (direction des doigts, côté du pouce, dos de la main) de la main gauche au repos."""

    def __init__(self, rig, hand):
        bpy.context.view_layer.update()
        self.pb, self.hand = rig.pose.bones, hand
        self.rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}

    def turn(self, name, R):
        b = self.pb[name]
        h = b.matrix.translation.copy()
        b.matrix = Matrix.Translation(h) @ R.to_4x4() @ Matrix.Translation(-h) @ b.matrix
        bpy.context.view_layer.update()

    def rot(self, name, axis, deg):
        self.turn(name, Matrix.Rotation(math.radians(deg), 3, axis))

    def aim(self, name, d):
        self.turn(name, (self.pb[name].tail - self.pb[name].head).rotation_difference(V(d)).to_matrix())

    def put(self, name, R):
        b = self.pb[name]
        b.matrix = Matrix.Translation(b.matrix.translation) @ R.to_4x4() @ self.rest[name].to_3x3().to_4x4()
        bpy.context.view_layer.update()

    def orient(self, name, f, th, s):
        """Place la main : f = direction des doigts, th = côté du pouce."""
        f, th = V(f).normalized(), V(th)
        th = (th - f * th.dot(f)).normalized()
        f0, t0 = mx(self.hand[0], s), mx(self.hand[1], s)
        A = Matrix((f, th, f.cross(th))).transposed()
        B = Matrix((f0, t0, f0.cross(t0))).transposed()
        self.put(name, A @ B.inverted())

    def moved(self, name):
        """Rotation subie par un os depuis le repos."""
        return self.pb[name].matrix.to_3x3() @ self.rest[name].to_3x3().inverted()

    def curl(self, side, angs, thumb, index=None):
        s = 1 if side == 'L' else -1
        fd = mx(self.hand[0], s)
        ax0 = fd.cross(-mx(self.hand[2], s)).normalized()
        for f in ('doigt1', 'doigt2', 'doigt3', 'pouce'):
            for i, a in enumerate(thumb if f == 'pouce' else index if f == 'doigt3' and index else angs):
                n = f'{f}_{i + 1}.{side}'
                ax = self.moved(n) @ (ax0 if f != 'pouce' else (ax0 * .8 - fd * .5 * s).normalized())
                self.turn(n, Matrix.Rotation(math.radians(a), 3, ax))

    def flat_foot(self, name, yaw):
        self.put(name, Matrix.Rotation(math.radians(yaw), 3, 'Z'))

    def ground(self):
        """Ramène la semelle la plus basse à z = 0."""
        dz = min(self.pb[f'foot.{n}'].matrix.translation.z - self.rest[f'foot.{n}'].translation.z for n in 'LR')
        self.pb['root'].location = self.pb['root'].bone.matrix_local.to_3x3().inverted() @ V((0, 0, -dz))
        bpy.context.view_layer.update()
