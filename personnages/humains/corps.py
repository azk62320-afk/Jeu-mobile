"""Vêtements : taillés dans l'enveloppe lisse du corps, puis épaissis, plissés et finis (ourlets, bords-côtes, cols)."""
from tetes import *
from scipy.sparse import identity, csr_matrix, vstack as pile

OS, POIDS, _ = B.poids()
_i = {n: k for k, n in enumerate(OS)}


def part(*debut):
    """Poids cumulé des os dont le nom commence par..."""
    return np.asarray(POIDS[:, [k for k, n in enumerate(OS) if n.startswith(debut)]].sum(1)).ravel()


BRAS = part('shoulder', 'upperarm', 'lowerarm', 'wrist', 'finger', 'metacarpal')
MAIN = part('wrist', 'finger', 'metacarpal')
JAMBE = part('upperleg', 'lowerleg', 'foot', 'toe')
EP, CO, PO = np.array([19.9, -2.1, 58.3]), np.array([36.9, -1.9, 39.1]), np.array([50.2, -20.7, 26.5])
HA, GE, CH = np.array([11, .4, 12.2]), np.array([14.9, -3.1, -30.6]), np.array([19.6, -1.9, -74.6])


def long_membre(C, a, b, c, ref):
    """(avancée 0-1-2 le long du membre, angle autour) ; ref = direction de l'angle 0."""
    P = C * np.array([1, 1, 1.])
    P = np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], -1)
    u, v = b - a, c - b
    t1 = ((P - a) @ u) / (u @ u)
    t2 = ((P - b) @ v) / (v @ v)
    m = (P - b) @ (norme(u) + norme(v)) > 0
    t = np.where(m, 1 + np.maximum(t2, 0), np.minimum(t1, 1))
    q = np.where(m[:, None], b + np.clip(t2, 0, 1.2)[:, None] * v, a + np.clip(t1, -.3, 1)[:, None] * u)
    d = P - q
    ax = np.where(m[:, None], norme(v), norme(u))
    r = norme(ref - ax * (ax @ ref)[:, None])
    s = np.cross(ax, r)
    return t, np.arctan2((d * s).sum(1), (d * r).sum(1))


def bras(C):
    return long_membre(C, EP, CO, PO, np.array([0, -1., 0]))        # angle 0 = devant


def jambe(C):
    return long_membre(C, HA, GE, CH, np.array([0, -1., 0]))


# ---------- maillage ----------
def subdiviser(F, n):
    """Coupe chaque quad en 4. Renvoie (faces, matrice ancien -> nouveau)."""
    E, M = {}, []
    lig, col, val = list(range(n)), list(range(n)), [1.] * n
    k = n
    G = []
    for f in F.tolist():
        m = []
        for a, b in zip(f, f[1:] + f[:1]):
            e = (min(a, b), max(a, b))
            if e not in E:
                E[e] = k
                lig += [k, k]; col += [a, b]; val += [.5, .5]
                k += 1
            m.append(E[e])
        c = k
        lig += [k] * 4; col += f; val += [.25] * 4
        k += 1
        G += [(f[0], m[0], c, m[3]), (f[1], m[1], c, m[0]), (f[2], m[2], c, m[1]), (f[3], m[3], c, m[2])]
    return np.array(G), csr_matrix((val, (lig, col)), (k, n))


def contours(F):
    """Boucles de bord ordonnées."""
    d = {}
    for f in F.tolist():
        for a, b in zip(f, f[1:] + f[:1]):
            d[(a, b)] = 1
    suiv = {b: a for a, b in d if (b, a) not in d}
    out = []
    while suiv:
        a, b = suiv.popitem()
        l = [a, b]
        while l[-1] in suiv:
            l.append(suiv.pop(l[-1]))
        out.append(np.array(l[:-1] if l[0] == l[-1] else l))
    return sorted(out, key=len, reverse=True)


class Vetement:
    """Morceau de tissu : positions V (cm), référence C (cm), poids d'os W, faces F."""
    def __init__(self, V, dans, sub=1, lissage=4, source='helper-tights'):
        G = CORPS if source == 'corps' else groupe(source)
        G = G[dans(CAN[G].mean(1), G)]
        u, F = extrait(G)
        S = identity(len(u), format='csr')
        X = V[u] * 100
        for _ in range(sub):
            F, T = subdiviser(F, S.shape[0])
            S = T @ S
        X = S @ X
        bord = np.zeros(len(X), bool)
        self.V, self.C, self.F, self.W = X, S @ CAN[u], F, S @ POIDS[u]
        for l in contours(F):
            bord[l] = True
        if lissage:
            Y = lisse(self.V, F, lissage)
            self.V = np.where(bord[:, None], self.V, Y)
        self.at = {}
        self.ilot = None

    def adoucir(self, n=8, k=.5):
        """Supprime l'effet d'escalier des bords découpés."""
        for l in contours(self.F):
            for X in (self.V, self.C):
                q = X[l]
                for _ in range(n):
                    q = q + ((np.roll(q, 1, 0) + np.roll(q, -1, 0)) / 2 - q) * k
                X[l] = q
        return self

    def par_dessus(self, *autres, jeu=.45, portee=5., ou=None):
        """Garantit que ce vêtement passe devant les autres (au moins `jeu` cm)."""
        S = Surface(*autres)
        for _ in range(2):
            d = np.zeros(len(self.V))
            N = self.N
            for i, p in enumerate(self.V):
                q, n, _, r = S.bvh.find_nearest(Vector(p), portee)
                if q is not None:
                    n = np.array(n)
                    if n @ N[i] > .1:
                        d[i] = max(0, jeu - (p - np.array(q)) @ n)
            if ou is not None:
                d = d * ou
            d = np.maximum(d, lisse(np.stack([d] * 3, -1), self.F, 2)[:, 0])
            self.V = self.V + N * d[:, None]
        return self

    def anneau(self, l, c, axe, rx, ry, portee=7.):
        """Pose un bord exactement sur une ellipse centrée en c, perpendiculaire à `axe` ; le tissu voisin suit."""
        c, axe = np.asarray(c, float), norme(np.asarray(axe, float))
        X = self.V[l]
        ex = norme(np.array([1., 0, 0]) - axe * axe[0])
        ey = np.cross(axe, ex)
        r = X - c
        a = np.unwrap(np.arctan2(r @ ey / ry, r @ ex / rx))
        m = len(l)                                               # répartition régulière, sans changer l'ordre
        sens = np.sign(a[-1] - a[0])
        reg = np.linspace(0, 2 * np.pi * sens, m, endpoint=False)
        reg += np.mean(a - reg)
        T = c + ex * (np.cos(reg) * rx)[:, None] + ey * (np.sin(reg) * ry)[:, None]
        q, j = cKDTree(X).query(self.V)
        self.V = self.V + (T - X)[j] * np.exp(-(q / portee) ** 2)[:, None]
        k = np.exp(-(q / portee) ** 2)
        k[l] = 0
        return self.lisser(4, .5, k)

    def lisser_bord(self, l, n=30, ouvert=False, portee=3.):
        """Bord en courbe régulière, à taille constante ; le tissu voisin suit."""
        X = self.V[l]
        q = X.copy()
        for _ in range(n):
            m = (np.roll(q, 1, 0) + np.roll(q, -1, 0)) / 2
            if ouvert:
                m[0], m[-1] = q[0], q[-1]
            q = q + (m - q) * .5
        if not ouvert:
            c = X.mean(0)
            q = c + (q - c) * (np.linalg.norm(X - c, axis=1).mean() / np.linalg.norm(q - c, axis=1).mean())
        d, j = cKDTree(X).query(self.V)
        self.V = self.V + (q - X)[j] * np.exp(-(d / portee) ** 2)[:, None]
        return self

    def niveler(self, l, n=None, k=1., portee=4.):
        """Met un bord bien à plat (plan moyen, ou de normale n) ; le tissu voisin suit."""
        X = self.V[l]
        c = X.mean(0)
        if n is None:
            n = np.linalg.svd(X - c)[2][2]
        n = norme(np.asarray(n, float))
        d = ((X - c) @ n)[:, None] * n * k
        q, j = cKDTree(X).query(self.V)
        self.V = self.V - d[j] * np.exp(-(q / portee) ** 2)[:, None]
        return self

    def chaine(self, l, dans):
        """Plus longue portion continue de la boucle l qui vérifie dans(C)."""
        m = dans(self.C[l])
        if m.all():
            return l
        i0 = int(np.nonzero(~m)[0][0])
        l, m = np.roll(l, -i0), np.roll(m, -i0)
        best, cur = [], []
        for i, ok in zip(l, m):
            cur = cur + [i] if ok else []
            if len(cur) > len(best):
                best = cur
        return np.array(best)

    @property
    def N(self):
        return normales(self.V, self.F)

    def gonfler(self, h):
        """Écarte le tissu du corps de h cm (nombre ou tableau)."""
        self.V = self.V + self.N * (np.asarray(h)[:, None] if np.ndim(h) else h)
        return self

    def lisser(self, n=2, k=.5, ou=None):
        Y = lisse(self.V, self.F, n, k)
        self.V = Y if ou is None else self.V + (Y - self.V) * ou[:, None]
        return self

    def bord(self, ou):
        """Boucle de bord la plus proche du point `ou` (cm, tête neutre)."""
        return min(contours(self.F), key=lambda l: np.linalg.norm(self.C[l].mean(0) - ou))

    def ajoute(self, V, F, C, W, **at):
        n = len(self.V)
        self.V, self.C = np.vstack([self.V, V]), np.vstack([self.C, C])
        self.F = np.vstack([self.F, F + 0])
        self.W = pile([self.W, W]).tocsr()
        for k in set(self.at) | set(at):
            v0 = self.at.get(k, np.zeros(n))
            self.at[k] = np.r_[v0, np.broadcast_to(at.get(k, 0.), len(V))]

    def ourlet(self, l, ep=.55, prof=1.2, ouvert=False):
        """Rabat vers l'intérieur : donne de l'épaisseur au bord."""
        n, m = len(self.V), len(l)
        X, N = self.V[l], self.N[l]
        t = norme(np.gradient(X, axis=0) if ouvert else np.roll(X, -1, 0) - np.roll(X, 1, 0))
        d = np.cross(N, t)                                       # vers l'extérieur du tissu
        d = d * np.sign(((X - self._interieur(l)) * d).sum(1))[:, None]
        R1, R2 = X - N * ep + d * .12, X - N * ep - d * prof
        a = np.arange(m - 1 if ouvert else m)
        b = (a + 1) % m
        f1 = np.stack([l[a], l[b], n + b, n + a], -1)
        f2 = np.stack([n + a, n + b, n + m + b, n + m + a], -1)
        F = self._sens(np.vstack([f1, f2]), l)
        self.ajoute(np.vstack([R1, R2]), F, np.vstack([self.C[l]] * 2), pile([self.W[l]] * 2), ourlet=1.)
        return self

    def _interieur(self, l):
        """Point du tissu juste derrière le bord."""
        A = voisins(self.F, len(self.V))
        s = np.isin(np.arange(len(self.V)), l)
        out = np.empty((len(l), 3))
        for k, i in enumerate(l):
            j = A.indices[A.indptr[i]:A.indptr[i + 1]]
            q = j[~s[j]]
            out[k] = self.V[q].mean(0) if len(q) else self.V[i]
        return out

    def _sens(self, F, l):
        """Même orientation que le tissu voisin."""
        a, b = l[0], l[1]
        for f in self.F.tolist():
            if a in f and b in f:
                i = f.index(a)
                meme = f[(i + 1) % 4] == b
                g = F[0].tolist()
                j = g.index(a)
                return F[:, ::-1] if (g[(j + 1) % 4] == b) == meme else F
        return F

    def bande(self, l, profil, axe=None, nom='cote', centre=None, ouvert=False, suivre=False):
        """Bord-côte ou col : anneaux successifs (avancée, écart) à partir du bord l."""
        n, m = len(self.V), len(l)
        X = self.V[l]
        c = X.mean(0) if centre is None else centre
        if axe is None:
            axe = norme((X - self._interieur(l)).mean(0))
        axe = norme(np.asarray(axe, float))
        r = X - c
        r = r - axe * (r @ axe)[:, None]
        e = norme(r)
        if suivre:                                               # prolonge le tissu dans son propre plan
            nn = self.N[l]
            t = norme(np.gradient(X, axis=0) if ouvert else np.roll(X, -1, 0) - np.roll(X, 1, 0))
            axe = np.cross(nn, t)
            axe = axe * np.sign(((X - self._interieur(l)) * axe).sum(1))[:, None]
            e = nn
        lon = np.linalg.norm(np.roll(X, -1, 0) - X, axis=1)
        ph = np.r_[0, np.cumsum(lon)][:-1]
        V, C, at = [], [], []
        for k, (av, ec) in enumerate(profil):
            V.append(X + axe * av + e * ec)
            C.append(self.C[l] + axe * av)
            at.append(np.full(m, k / (len(profil) - 1)))
        k = len(profil)
        F = []
        a = np.arange(m - 1 if ouvert else m)
        b = (a + 1) % m
        pr = l
        for q in range(k):
            F.append(np.stack([pr[a], pr[b], n + q * m + b, n + q * m + a], -1))
            pr = n + q * m + np.arange(m)
        F = self._sens(np.vstack(F), l)
        self.ajoute(np.vstack(V), F, np.vstack(C), pile([self.W[l]] * k), **{nom: 1., 'cv': np.concatenate(at), 'cu': np.tile(ph, k)})
        return self

    def piece(self, nom, peintre, echelle=1., coupe=None, **k):
        """Termine : objet Piece avec attributs et poids. coupe(C) = numéro d'îlot par face."""
        c = self.C[self.F].mean(1)
        il = coupe(c) if coupe else np.where(c[:, 0] > 0, 0, 1) * 4 + np.where(c[:, 1] < -1.5, 0, 1)
        il = il.astype(int)
        for n in ('cote', 'ourlet', 'col', 'cote2'):
            if n in self.at:
                q = self.at[n][self.F].min(1) > .5
                il[q] += 40 + 10 * ('cote', 'ourlet', 'col', 'cote2').index(n)
        at = dict(plan=.03, seuil=.45)
        at.update({n: np.zeros(len(self.V)) for n in ('cote', 'cote2', 'col', 'ourlet', 'cu', 'cv', 'bras')})
        at.update(self.at)
        at.update(k)
        p = Piece(nom, self.V * .01, self.F, self.C, peintre, il, echelle, **at)
        p.poids = self.W
        return p


class Surface:
    """Pour poser des éléments (poches, bretelles) à la surface d'un vêtement terminé."""
    def __init__(self, *vets):
        V, F = souder([(v.V, v.F) for v in vets])
        self.V, self.C = V, np.vstack([v.C for v in vets])
        self.W = pile([v.W for v in vets]).tocsr()
        self.bvh = BVHTree.FromPolygons(V.tolist(), [tuple(dict.fromkeys(f)) for f in F.tolist()])
        self.kd = cKDTree(V)

    def rayon(self, o, d):
        p, n, _, _ = self.bvh.ray_cast(Vector(o), Vector(d))
        return (np.array(p), np.array(n)) if p is not None else None

    def poids(self, P):
        d, j = self.kd.query(P, k=4)
        w = 1 / (d + .05)
        w /= w.sum(1)[:, None]
        n = len(P)
        return csr_matrix((w.ravel(), (np.repeat(np.arange(n), 4), j.ravel())), (n, len(self.V))) @ self.W

    def ruban(self, pts, nors, larg, ep, enfonce=.3):
        """Sangle épaisse le long de points de surface."""
        p, n = np.array(pts), norme(np.array(nors))
        t = norme(np.gradient(p, axis=0))
        s = norme(np.cross(t, n))
        Q = np.stack([p + s * larg / 2 - n * enfonce, p + s * larg / 2 + n * ep * .8, p + s * larg * .36 + n * ep, p - s * larg * .36 + n * ep, p - s * larg / 2 + n * ep * .8, p - s * larg / 2 - n * enfonce], 1).reshape(-1, 3)
        F = grille(len(p), 6)
        k = (normales_faces(Q, F)[0][2::5] * n[:-1]).sum()
        u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        return Q, (F if k > 0 else F[:, ::-1]), np.stack([np.repeat(u, 6), np.tile([-1, -1, -.7, .7, 1, 1], len(p))], -1)

    def plaque(self, o, d, haut, lw, lh, ep, n=6, m=6, rond=.0):
        """Poche ou pièce cousue : grille lw x lh projetée depuis o dans la direction d."""
        d = norme(np.array(d, float))
        h = norme(np.array(haut, float) - d * (np.array(haut) @ d))
        s = np.cross(d, h)
        Q, U = [], []
        for i in range(-1, n + 1):
            for j in range(-1, m + 1):
                x, y = np.clip(i / (n - 1), 0, 1) * 2 - 1, np.clip(j / (m - 1), 0, 1) * 2 - 1
                k = 1 - rond * (abs(x) ** 6 * abs(y) ** 6)
                r = self.rayon(np.array(o) + s * x * k * lw / 2 + h * y * k * lh / 2 - d * 30, d)
                p, q = r if r else (Q[-1], -d)
                b = i in (-1, n) or j in (-1, m)
                Q.append(p + np.sign(-(q @ d) + 1e-9) * q * (-.4 if b else ep))
                U.append((x, y))
        Q = np.array(Q)
        F = grille(n + 2, m + 2)
        k = (normales_faces(Q, F)[0] * normales_faces(Q, F)[1][:, None]).sum(0) @ -d
        return Q, (F if k > 0 else F[:, ::-1]), np.array(U)


def accessoire(nom, surf, morceaux, peintre, echelle=1.2, **k):
    """Réunit des éléments posés en une Piece ; attributs « pu » (coordonnées propres) et « sorte »."""
    Q, F = souder([(q, f) for q, f, _, _ in morceaux])
    p = Piece(nom, Q * .01, F, Q, peintre, np.concatenate([np.full(len(f), i) for i, (_, f, _, _) in enumerate(morceaux)]), echelle,
              pu=np.vstack([u for _, _, u, _ in morceaux]), sorte=np.concatenate([np.full(len(q), float(s)) for q, _, _, s in morceaux]), plan=.02, seuil=.45, **k)
    p.poids = surf.poids(Q)
    return p


# ---------- plis ----------
def crete(x):
    """Pli : montée raide, descente douce."""
    return np.where(x < 0, np.exp(-(x / .55) ** 2), np.exp(-(x / 1.15) ** 2))


def plis(coord, liste):
    """coord = (t, angle) ; liste de (t0, angle0, pente, largeur_t, ouverture, hauteur)."""
    t, a = coord
    h = np.zeros(len(t))
    for t0, a0, pe, lt, ou, H in liste:
        d = (a - a0 + np.pi) % (2 * np.pi) - np.pi
        w = np.clip(1 - np.abs(d) / ou, 0, 1)
        h += H * crete((t - t0 - pe * d) / lt) * w * w * (3 - 2 * w)
    return h


def semer(g, t0, t1, n, haut, larg=(.04, .07), pente=(-.10, .10), ouv=(1.0, 2.0), centre=None):
    """Plis au hasard entre t0 et t1."""
    out = []
    for q in np.linspace(t0, t1, n):
        a = g.uniform(-np.pi, np.pi) if centre is None else centre + g.uniform(-.9, .9)
        out.append((q + g.uniform(-.02, .02), a, g.uniform(*pente), g.uniform(*larg), g.uniform(*ouv), haut * g.uniform(.6, 1.2)))
    return out


def relief(coord, L, k=.34, d=.016):
    """Éclairage des plis au niveau du texel : versant du haut clair, versant du bas sombre."""
    t, a = coord
    p = (plis((t + d, a), L) - plis((t - d, a), L)) / (2 * d * 27)
    return np.clip(np.sign(p) * np.abs(p) ** .8 * k, -.30, .15)


# ---------- peinture des tissus ----------
def tissu(couleur, clair=None, sombre=None, trame=.03, dessin=None, contraste=1., ombres=None):
    """Tissu mat peint par plans. dessin(d, col, t) ajoute coutures, bandes, logos."""
    c = hexa(couleur)
    cl = hexa(clair) if clair else mix(c, np.array([1, .97, .94]), .26)
    so = hexa(sombre) if sombre else c * np.array([.36, .32, .42])

    def f(d):
        t = lumiere(d, .9)
        t = .5 + (t - .5) * contraste
        C = d['C']
        t = np.clip(t + trame * bruit(C, 3.2, 12) + trame * .8 * bruit(C, 9., 13), 0, 1)
        if ombres:
            t = np.clip(t + ombres(d), 0, 1)
        col = rampe(t, (0, so), (.24, mix(so, c, .55)), (.52, c), (.80, mix(c, cl, .30)), (1, mix(c, cl, .62)))
        return dessin(d, col, t) if dessin else col
    return f


def couture(col, dist, larg=.12, sombre=.45, clair=.12):
    """Ligne de couture : sillon sombre et liseré clair."""
    col = mix(col, col * sombre, np.exp(-(dist / larg) ** 2))
    return mix(col, np.ones(3), clair * np.exp(-((dist - larg * 2.6) / (larg * 1.1)) ** 2))


def cotes(col, u, pas_=.55, force=.32):
    """Maille en bord-côte."""
    return col * (1 - force * (.5 + .5 * np.cos(u / pas_ * 2 * np.pi)))[:, None]


# ---------- mains et bras ----------
def mains(V, teint, debut=1.86):
    """Peau visible au bout des manches (debut : 0 épaule, 1 coude, 2 poignet)."""
    G = CORPS
    ok = (BRAS[G].mean(1) > .5) & (bras(CAN[G].mean(1))[0] > debut)
    G = G[ok]
    u, F = extrait(G)
    c = CAN[u][F].mean(1)
    n, _ = normales_faces(CAN[u], F)
    t, a = bras(c)
    ax = norme(PO - CO)
    il = np.where(c[:, 0] > 0, 0, 2) + (np.abs(a) < np.pi / 2)
    ong = np.zeros(len(u))
    bouts, dirs = [], []
    for s in 'LR':
        for k in range(1, 6):
            b = f'finger{k}-3.{s}'
            h, q = B.articulation(CAN, b, 'head'), B.articulation(CAN, b, 'tail')
            bouts.append(q); dirs.append(norme(q - h))
    bouts, dirs = np.array(bouts), np.array(dirs)
    art = np.array([B.articulation(CAN, f'finger{k}-{j}.{s}', 'head') for s in 'LR' for k in range(1, 6) for j in (1, 2, 3)])

    def pinceau(d):
        C = d['C']
        t = lumiere(d, .9)
        t = np.clip(t + .02 * bruit(C, 1.7, 21) + .018 * bruit(C, 6., 22), 0, 1)
        col = rampe(t, (0, teint[0]), (.25, teint[1]), (.5, teint[2]), (.74, teint[3]), (1, teint[4]))
        r, _ = cKDTree(art).query(C)
        rb, j = cKDTree(bouts).query(C)
        rg = np.clip(.55 * np.exp(-(r / 1.0) ** 2) + .55 * np.exp(-(rb / 1.3) ** 2), 0, .7)
        col = mix(col, col * .5 + hexa(teint[5]) * (.28 + .5 * t)[:, None], rg)
        # plis des phalanges, puis ongles sur le dessus du bout des doigts
        q = C - bouts[j]
        lg = (q * dirs[j]).sum(1)
        haut = d['ongle']
        m = pas(haut, .55, .80) * pas(lg, -1.25, -1.05) * (1 - pas(lg, -.05, .12)) * (rb < 1.8)
        return mix(col, mix(rampe(t, (0, teint[2]), (1, '#ffe9dc')), hexa(teint[5]), .12), .75 * m)
    # dessus des doigts = opposé à la paume
    nn = normales(CAN[u], F)
    dos = {}
    for s, sg in (('L', 1), ('R', -1)):
        a1, a2, a3 = (B.articulation(CAN, f'finger{k}-1.{s}', 'head') for k in (2, 5, 3))
        w = B.articulation(CAN, f'wrist.{s}', 'head')
        n0 = norme(np.cross(a1 - w, a2 - w))
        dos[sg] = n0 if n0 @ np.array([sg * .3, -.2, 1]) > 0 else -n0
    ong = np.where(CAN[u][:, 0] > 0, nn @ dos[1], nn @ dos[-1])
    p = Piece('Mains', V[u], F, CAN[u], pinceau, il, 1.25, plan=.006, seuil=.35, ongle=ong)
    p.poids = POIDS[u]
    return p
