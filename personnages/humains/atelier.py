"""Atelier : pièces de maillage, dépliage, et peinture directe dans la texture (tout en numpy).

Une Piece est un maillage en quads avec, par sommet, sa position finale V et sa position de référence C
(la tête neutre, en cm) : la barbe, les lèvres ou les cheveux se peignent sur C et suivent donc n'importe quel visage."""
import numpy as np
import bpy
import bmesh
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix, diags


# ---------- couleurs ----------
def hexa(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def mix(a, b, t):
    t = np.asarray(t)
    return a + (np.asarray(b) - a) * (t[..., None] if t.ndim else t)


def pas(x, a, b):
    """Passage doux de 0 à 1 entre a et b."""
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rampe(t, *stops):
    """Dégradé : rampe(t, (0, '#..'), (.5, '#..'), ...)"""
    xs = [s[0] for s in stops]
    cs = np.array([hexa(s[1]) if isinstance(s[1], str) else s[1] for s in stops])
    return np.stack([np.interp(t, xs, cs[:, i]) for i in range(3)], -1)


def poly_sd(x, y, pts, ferme=True):
    """Distance signée à un polygone (positive dedans), ou distance à une ligne si ferme=False."""
    p = np.asarray(pts, float)
    q = np.roll(p, -1, 0) if ferme else p[1:]
    p = p if ferme else p[:-1]
    x, y = np.asarray(x, np.float32), np.asarray(y, np.float32)
    p, q = p.astype(np.float32), q.astype(np.float32)
    d = np.full(x.shape, 1e9, np.float32)
    inside = np.zeros(x.shape, bool)
    for (ax, ay), (bx, by) in zip(p, q):
        ex, ey = bx - ax, by - ay
        wx, wy = x - ax, y - ay
        t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey + 1e-12), 0, 1)
        d = np.minimum(d, (wx - ex * t) ** 2 + (wy - ey * t) ** 2)
        if ferme:
            c = ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay + 1e-12) + ax)
            inside ^= c
    d = np.sqrt(d)
    return np.where(inside, d, -d) if ferme else d


def courbe(pts, n=8):
    """Lisse une ligne brisée (Catmull-Rom)."""
    p = np.asarray(pts, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = p[i - 1:i + 3]
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack([out, p[-2]])


def bruit(P, f, graine=0):
    """Bruit de valeur lissé, environ -1..1."""
    p = P * f + graine * 17.13
    i = np.floor(p).astype(np.int64)
    u = p - i
    u = u * u * (3 - 2 * u)
    r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = (i[..., 0] + dx) * 73856093 ^ (i[..., 1] + dy) * 19349663 ^ (i[..., 2] + dz) * 83492791 ^ graine * 7919
                h = (h ^ (h >> 13)) * 1274126177
                v = ((h ^ (h >> 16)) & 0xffff) / 32767.5 - 1
                w = np.where(dx, u[..., 0], 1 - u[..., 0]) * np.where(dy, u[..., 1], 1 - u[..., 1]) * np.where(dz, u[..., 2], 1 - u[..., 2])
                r = r + v * w
    return r


class Brins:
    """Vrais petits poils : des segments semés sur la peau, dessinés un par un dans la texture."""
    def __init__(self, V, F, dans, densite, direction, longueur, epaisseur, graine=1, desordre=.22):
        g = np.random.default_rng(graine)
        T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
        A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
        n = np.cross(B - A, C - A)
        a = np.linalg.norm(n, axis=1) / 2
        k = g.poisson(a * densite)
        i = np.repeat(np.arange(len(T)), k)
        u, v = g.random((2, len(i)))
        u, v = np.where(u + v > 1, 1 - u, u), np.where(u + v > 1, 1 - v, v)
        P = A[i] + (B - A)[i] * u[:, None] + (C - A)[i] * v[:, None]
        ok = g.random(len(P)) < dans(P)
        P, nn = P[ok], norme(n[i][ok])
        D = direction(P)
        D = D + g.normal(size=D.shape) * desordre
        D = norme(D - nn * (D * nn).sum(1)[:, None])
        L = longueur * g.uniform(.6, 1.25, len(P))
        self.a, self.d, self.e = P - D * L[:, None] / 2, D * L[:, None], epaisseur
        self.ton = g.uniform(-1, 1, len(P))
        self.arbre = cKDTree(P) if len(P) else None

    def __call__(self, C, k=5):
        """Renvoie (couverture 0..1, ton du poil -1..1)."""
        if self.arbre is None or not len(C):
            return np.zeros(len(C)), np.zeros(len(C))
        _, j = self.arbre.query(C, k=k, workers=2)
        w = C[:, None] - self.a[j]
        d = self.d[j]
        t = np.clip((w * d).sum(-1) / (d * d).sum(-1), 0, 1)
        r = np.linalg.norm(w - d * t[..., None], axis=-1) / (self.e * (1.15 - .8 * t))
        i = r.argmin(1)
        q = np.arange(len(C))
        return 1 - pas(r[q, i], .55, 1.25), self.ton[j[q, i]]


# ---------- géométrie ----------
def normales_faces(V, F):
    n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
    t = F[:, 2] == F[:, 3]
    if t.any():
        G = F[t]
        n[t] = np.cross(V[G[:, 1]] - V[G[:, 0]], V[G[:, 2]] - V[G[:, 0]])
    a = np.linalg.norm(n, axis=1, keepdims=True)
    return n / np.maximum(a, 1e-12), a[:, 0] * .5


def norme(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def normales(V, F):
    fn, a = normales_faces(V, F)
    n = np.zeros_like(V)
    for k in range(4):
        np.add.at(n, F[:, k], fn * a[:, None])
    return norme(n)


def voisins(F, n):
    """Matrice d'adjacence sommet-sommet par les arêtes."""
    a = np.concatenate([F[:, k] for k in range(4)])
    b = np.concatenate([F[:, (k + 1) % 4] for k in range(4)])
    ok = a != b
    a, b = a[ok], b[ok]
    m = coo_matrix((np.ones(len(a) * 2), (np.r_[a, b], np.r_[b, a])), (n, n)).tocsr()
    m.data[:] = 1
    return m


def lisse(X, F, tours=1, k=.5, n=None):
    A = voisins(F, len(X) if n is None else n)
    D = diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1))
    M = D @ A
    for _ in range(tours):
        X = X + (M @ X - X) * k
    return X


def facettes(V, F, rayon=.012, seuil=.35, tours=6):
    """Normales regroupées en grands plans nets (filtre bilatéral) : c'est ce qui donne l'aspect « peint par plans »."""
    fn, a = normales_faces(V, F)
    c = V[F].mean(1)
    k = min(14, len(F))
    d, j = cKDTree(c).query(c, k=k)
    ws = np.exp(-(d / rayon) ** 2) * a[j]
    m = fn
    for _ in range(tours):
        wr = np.exp(-((m[j] - m[:, None]) ** 2).sum(-1) / seuil ** 2)
        m = norme((m[j] * (ws * wr)[..., None]).sum(1))
    n = np.zeros_like(V)
    for q in range(4):
        np.add.at(n, F[:, q], m * a[:, None])
    return norme(n)


def courbure(V, F, N, tours=2):
    """Positive sur les arêtes saillantes, négative dans les creux, indépendante de l'échelle du maillage."""
    A = voisins(F, len(V)).tocoo()
    e = V[A.col] - V[A.row]
    l = np.linalg.norm(e, axis=1)
    h = -(e * N[A.row]).sum(1) / np.maximum(l, 1e-9)
    n = np.bincount(A.row, minlength=len(V))
    c = np.bincount(A.row, h, len(V)) / np.maximum(n, 1)
    return lisse(c, F, tours)


def occlusion(V, N, arbre, portee=.09, rayons=26):
    """Ombre de contact par sommet, par lancer de rayons."""
    g = np.random.default_rng(3)
    d = norme(g.normal(size=(rayons, 3)))
    out = np.zeros(len(V))
    from mathutils import Vector
    for i in range(len(V)):
        n = N[i]
        s = d * np.sign(d @ n)[:, None] * .98 + n * .35
        o = Vector(V[i] + n * .0012)
        t = 0
        for r in s:
            h = arbre.ray_cast(o, Vector(r), portee)
            if h[0] is not None:
                t += 1 - (h[3] / portee) ** .7
        out[i] = t / rayons
    return 1 - out


class Piece:
    def __init__(self, nom, V, F, C=None, peintre=None, ilot=None, echelle=1., doux=True, **attrs):
        self.nom, self.V, self.F = nom, np.asarray(V, float), np.asarray(F, int)
        self.C = np.asarray(C, float) if C is not None else self.V * 100
        self.peintre = peintre
        self.ilot = np.zeros(len(self.F), int) if ilot is None else np.asarray(ilot)
        self.echelle = np.full(len(self.F), float(echelle)) if np.isscalar(echelle) else np.asarray(echelle, float)
        self.attrs = attrs
        self.doux = doux
        self.poids = None
        self.uv = None

    def objet(self, col=None):
        me = bpy.data.meshes.new(self.nom)
        me.from_pydata(self.V.tolist(), [], [tuple(dict.fromkeys(f)) for f in self.F.tolist()])
        me.update()
        o = bpy.data.objects.new(self.nom, me)
        (col or bpy.context.collection).objects.link(o)
        me.polygons.foreach_set('use_smooth', [bool(self.doux)] * len(me.polygons))
        self.ob = o
        return o


def souder(pieces):
    """Assemble plusieurs grilles en un seul (V, F)."""
    V, F, n = [], [], 0
    for v, f in pieces:
        V.append(np.asarray(v, float))
        F.append(np.asarray(f, int) + n)
        n += len(v)
    return np.vstack(V), np.vstack(F)


# ---------- dépliage ----------
def deplier(pieces, marge=.004):
    """Déplie chaque îlot, met tout à l'échelle demandée et range l'ensemble dans une seule texture."""
    for p in pieces:
        me = p.ob.data
        me.uv_layers.new(name='UV')
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        for e in bm.edges:
            i = {p.ilot[f.index] for f in e.link_faces}
            e.seam = len(i) > 1
        c = p.attrs.get('couture')                              # sommets de la ligne à découper (tubes, bonnets...)
        if c is not None:
            for e in bm.edges:
                if c[e.verts[0].index] and c[e.verts[1].index]:
                    e.seam = True
        bm.to_mesh(me)
        bm.free()
    bpy.ops.object.select_all(action='DESELECT')
    for p in pieces:
        p.ob.select_set(True)
        bpy.context.view_layer.objects.active = p.ob
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=True, margin=0)
    bpy.ops.uv.select_all(action='SELECT')
    for p in pieces:                                            # chaque îlot : même densité de pixels x échelle voulue
        bm = bmesh.from_edit_mesh(p.ob.data)
        bm.faces.ensure_lookup_table()
        l = bm.loops.layers.uv.active
        vu = set()
        for f0 in bm.faces:
            if f0.index in vu:
                continue
            lot, pile = [], [f0]
            vu.add(f0.index)
            while pile:
                f = pile.pop()
                lot.append(f)
                for e in f.edges:
                    if not e.seam:
                        for g in e.link_faces:
                            if g.index not in vu:
                                vu.add(g.index)
                                pile.append(g)
            q = np.array([[c[l].uv.x, c[l].uv.y] for f in lot for c in f.loops])
            au, i = 0., 0
            for f in lot:
                k = len(f.loops)
                x, y = q[i:i + k, 0], q[i:i + k, 1]
                au += abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2
                i += k
            a3 = sum(f.calc_area() for f in lot)
            # îlot raté (écrasé ou très irrégulier) : projection simple dans son plan moyen
            r = np.array([f.calc_area() for f in lot])
            i, ra = 0, []
            for f in lot:
                k = len(f.loops)
                x, y = q[i:i + k, 0], q[i:i + k, 1]
                ra.append(abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2)
                i += k
            ra = np.array(ra) / max(au, 1e-12) * a3 / np.maximum(r, 1e-14)
            etire = np.average((ra < .08) | (ra > 12), weights=r)
            if not np.isfinite(au) or au < 1e-9 or etire > .38:
                if len(lot) > 3:
                    print('ILOT PROJETE', p.nom, p.ilot[f0.index], len(lot), 'faces', round(float(etire), 2))
                n = sum((f.normal * f.calc_area() for f in lot), start=type(f0.normal)((0, 0, 0)))
                n = n.normalized() if n.length > 1e-9 else type(n)((0, 0, 1))
                e1 = n.orthogonal().normalized()
                e2 = n.cross(e1)
                for f in lot:
                    for c in f.loops:
                        c[l].uv = (c.vert.co.dot(e1), c.vert.co.dot(e2))
                q = np.array([[c[l].uv.x, c[l].uv.y] for f in lot for c in f.loops])
                au = a3
            k = p.echelle[f0.index] * (sum(f.calc_area() for f in lot) / max(au, 1e-12)) ** .5
            o = q.mean(0)
            for f in lot:
                for c in f.loops:
                    c[l].uv = ((c[l].uv.x - o[0]) * k, (c[l].uv.y - o[1]) * k)
        bmesh.update_edit_mesh(p.ob.data)
    bpy.ops.uv.pack_islands(margin=marge, rotate=True, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    for p in pieces:
        me = p.ob.data
        uv = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers[0].data.foreach_get('uv', uv)
        uv = uv.reshape(-1, 2)
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        a, b, c = (np.empty(n * k, np.int32) for k in (3, 3, 1))
        me.loop_triangles.foreach_get('loops', a)
        me.loop_triangles.foreach_get('vertices', b)
        me.loop_triangles.foreach_get('polygon_index', c)
        p.uv, p.tri, p.tri_face = uv[a].reshape(-1, 3, 2).astype(float), b.reshape(-1, 3), c


# ---------- peinture ----------
def texels(uv, taille):
    """Pour chaque pixel couvert : (ligne, colonne, triangle, barycentriques)."""
    T = uv * taille - .5
    lo = np.floor(T.min(1)).astype(int) - 1
    hi = np.ceil(T.max(1)).astype(int) + 1
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    det = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    ok = np.abs(det) > 1e-9
    sz = ((hi - lo).max(1) + 1)
    out = []
    for s in np.unique(2 ** np.ceil(np.log2(np.maximum(sz, 4))).astype(int)):
        m = np.where(ok & (2 ** np.ceil(np.log2(np.maximum(sz, 4))).astype(int) == s))[0]
        g = np.stack(np.meshgrid(np.arange(s), np.arange(s), indexing='xy'), -1).reshape(-1, 2)
        for bl in np.array_split(m, max(1, len(m) * s * s // 4_000_000 + 1)):
            p = lo[bl][:, None] + g[None]
            d = p - a[bl][:, None]
            e1, e2 = (b - a)[bl][:, None], (c - a)[bl][:, None]
            D = det[bl][:, None]
            u = (d[..., 0] * e2[..., 1] - d[..., 1] * e2[..., 0]) / D
            v = (e1[..., 0] * d[..., 1] - e1[..., 1] * d[..., 0]) / D
            w = 1 - u - v
            eps = 1e-3 + .6 / np.sqrt(np.abs(D))       # déborde d'un demi-pixel : pas de trous entre triangles
            k = (u >= -eps) & (v >= -eps) & (w >= -eps) & (p[..., 0] >= 0) & (p[..., 1] >= 0) & (p[..., 0] < taille) & (p[..., 1] < taille)
            i, j = np.nonzero(k)
            out.append((p[i, j, 1], p[i, j, 0], bl[i], np.stack([w[i, j], u[i, j], v[i, j]], -1)))
    return [np.concatenate([o[i] for o in out]) for i in range(4)]


def remplir(img, plein, tours=12):
    """Étend les bords des îlots pour éviter les liserés."""
    for _ in range(tours):
        if plein.all():
            break
        s = np.zeros_like(img)
        n = np.zeros(plein.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            q = np.roll(plein, (dy, dx), (0, 1))
            s += np.roll(img, (dy, dx), (0, 1)) * q[..., None]
            n += q
        m = (~plein) & (n > 0)
        img[m] = s[m] / n[m][:, None]
        plein = plein | m
    return img


def preparer(pieces, cible=None):
    """Calcule normales, facettes, creux/bosses et ombres de contact pour chaque pièce."""
    from mathutils.bvhtree import BVHTree
    V, F = souder([(p.V, p.F) for p in pieces])
    arbre = BVHTree.FromPolygons(V.tolist(), [tuple(dict.fromkeys(f)) for f in F.tolist()])
    for p in pieces:
        p.N = normales(p.V, p.F)
        p.NF = facettes(p.V, p.F, p.attrs.get('plan', .012), p.attrs.get('seuil', .35))
        p.K = courbure(p.V, p.F, p.N)
        p.AO = np.ones(len(p.V)) if p.attrs.get('sans_ao') else lisse(occlusion(p.V, p.N, arbre), p.F, 1)


def peindre(pieces, taille, fond='#5a5a60'):
    img = np.tile(hexa(fond), (taille, taille, 1))
    plein = np.zeros((taille, taille), bool)
    for p in pieces:
        y, x, t, w = texels(p.uv, taille)
        idx, f = p.tri[t], p.tri_face[t]

        def interp(A):
            return (A[idx] * (w[..., None] if A.ndim > 1 else w)).sum(1)
        d = {'P': interp(p.V), 'C': interp(p.C), 'N': norme(interp(p.N)), 'NF': norme(interp(p.NF)), 'K': interp(p.K), 'AO': interp(p.AO), 'face': f}
        for k, a in p.attrs.items():
            if isinstance(a, np.ndarray) and len(a) == len(p.V):
                d[k] = interp(a)
            elif isinstance(a, np.ndarray) and len(a) == len(p.F):
                d[k] = a[f]
        img[y, x] = np.clip(p.peintre(d), 0, 1)
        plein[y, x] = True
    return remplir(img, plein)


def image(nom, img, chemin=None):
    h, w = img.shape[:2]
    im = bpy.data.images.new(nom, w, h, alpha=False)
    im.colorspace_settings.name = 'sRGB'
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = img
    im.pixels.foreach_set(px.ravel())
    if chemin:
        im.filepath_raw = chemin
        im.file_format = 'PNG'
        im.save()
    im.pack()
    return im
