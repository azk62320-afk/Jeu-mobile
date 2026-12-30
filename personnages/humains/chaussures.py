"""Chaussures construites comme de vraies chaussures : forme anatomique, semelle sculptée, empiècements en relief,
languette, œillets et lacets plats. Unités : cm d'une pointure de 28 (a = du talon vers la pointe, l = vers l'extérieur, z = hauteur)."""
from corps import *
from corps import _i

# contour de la semelle, vu de dessus : flanc extérieur courbe, flanc intérieur presque droit, pointe du côté du gros orteil
EXT = [(.10, 0), (.32, 1.05), (1.05, 2.15), (2.5, 3.05), (5, 3.6), (9, 3.75), (13, 4.25), (17, 4.95), (20, 5.15), (23, 4.75), (25.4, 3.75), (27.0, 2.45), (27.95, .95), (28.3, -.55)]
INT = [(28.3, -.55), (28.05, -1.85), (27.2, -3.15), (25.8, -4.1), (24.0, -4.7), (21.6, -4.95), (18.6, -4.7), (15, -3.9), (11.5, -3.35), (8, -3.3), (5, -3.45), (2.6, -3.0), (1.05, -2.1), (.32, -1.05), (.10, 0)]

# sections de la tige : (point avant), (point arrière), demi-largeur ; elles pivotent de l'horizontale à la verticale
BASSE = [((11.9, 11.0), (1.75, 10.6), 3.45), ((12.35, 10.2), (1.30, 9.5), 3.55), ((13.2, 9.55), (.95, 8.1), 3.45), ((14.4, 8.95), (.55, 6.4), 3.5), ((15.9, 8.3), (.35, 4.6), 3.7), ((17.3, 7.7), (.9, 3.1), 3.95),
         ((18.7, 7.1), (5.5, 2.5), 4.4), ((20.2, 6.6), (11, 2.2), 5), ((21.7, 6.15), (15.5, 2.0), 5.6), ((23.2, 5.8), (19, 2.0), 6), ((24.7, 5.4), (21.8, 2.0), 6), ((26.1, 5.15), (24.2, 2.1), 6), ((27.2, 4.6), (26.1, 2.3), 6), ((27.85, 3.85), (27.3, 2.6), 6), ((28.05, 3.3), (27.95, 3.0), 6)]
HAUTE = [((12.1, 15.0), (1.9, 14.8), 3.75), ((12.2, 14.0), (1.55, 13.7), 3.85), ((12.2, 12.4), (1.55, 11.8), 3.6), ((12.6, 10.9), (1.35, 10.0), 3.5)] + BASSE[2:]
BOTTINE = [((12.6, 18.2), (1.35, 18.2), 4.25), ((12.7, 17.0), (1.0, 17.0), 4.35), ((12.7, 14.8), (1.15, 14.8), 4.05), ((12.8, 12.8), (1.15, 12.6), 3.85), ((13.3, 11.3), (.95, 10.4), 3.75), ((14.5, 10.2), (.6, 8.2), 3.75),
           ((16.0, 9.3), (.35, 6.0), 3.9), ((17.5, 8.6), (.9, 4.2), 4.1), ((19.0, 8.0), (5.5, 3.3), 4.5), ((20.6, 7.5), (11, 3.0), 5), ((22.2, 7.2), (15.5, 2.9), 5.6), ((22.9, 7.4), (18, 2.9), 6), ((24.4, 7.25), (20.8, 2.9), 6), ((25.9, 6.7), (23.4, 2.9), 6), ((27.1, 5.7), (25.6, 3.0), 6),
           ((27.9, 4.6), (27.2, 3.3), 6), ((28.1, 3.9), (27.95, 3.7), 6)]

MODELES = dict(
    basse=dict(sections=BASSE, creux=2.6, dessus=([0, 4, 12, 20, 25, 28.3], [3.5, 3.35, 2.9, 2.45, 2.5, 3.1]), rangs=5, langue=1.9, gorge=(18.9, 12.9), relief=.20),
    haute=dict(sections=HAUTE, creux=1.1, dessus=([0, 4, 12, 20, 25, 28.3], [2.9, 2.85, 2.7, 2.5, 2.6, 3.2]), rangs=7, langue=1.7, gorge=(19.3, 12.4), relief=.18),
    bottine=dict(sections=BOTTINE, creux=.5, dessus=([0, 4, 12, 20, 25, 28.3], [3.9, 3.8, 3.5, 3.4, 3.4, 3.7]), rangs=7, langue=1.5, gorge=(19.0, 12.9), relief=.24, talon=True))
M_ = 28                                                            # points par section


def _bord(P):
    c = courbe(np.array(P, float), 10)
    o = np.argsort(c[:, 0])
    return c[o]


_E, _I = _bord(EXT), _bord(INT)
dehors_ = lambda a: np.interp(a, _E[:, 0], _E[:, 1])
dedans_ = lambda a: np.interp(a, _I[:, 0], _I[:, 1])


class Forme:
    """Surface de la tige : P(u, b), u = 0 (ouverture) à 1 (pointe), b = 0 dessus / avant."""
    def __init__(self, mo):
        S = np.array([[*a, *b, w] for a, b, w in mo['sections']], float)
        # interpolation lisse entre sections
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff((S[:, :2] + S[:, 2:4]) / 2, axis=0), axis=1) + .35)]
        self.k = d / d[-1]
        from scipy.interpolate import PchipInterpolator
        self.f = PchipInterpolator(self.k, S)
        self.T, self.creux = S[0, 1], mo['creux']
        self.S0 = self.T
        g = np.linspace(0, 1, 400)
        self.gu, self.ga = g, self.f(g)[:, 0]

    def u(self, a):
        """Section dont le point avant est à l'avancée a."""
        return np.interp(a, np.maximum.accumulate(self.ga), self.gu)

    def __call__(self, u, b):
        u, b = np.broadcast_arrays(np.clip(u, 0, 1), b)
        s = self.f(u)
        A, Bk, w = s[..., :2], s[..., 2:4], s[..., 4]
        cb, sb = np.cos(b), np.sin(b)
        f = np.sign(cb) * np.abs(cb) ** .86
        e = np.sign(sb) * np.abs(sb) ** .82
        q = (A + Bk) / 2 + (A - Bk) / 2 * f[..., None]
        a, z = q[..., 0], q[..., 1]
        o, i = dehors_(a), dedans_(a)
        demi = np.maximum((o - i) / 2 - .30, .02)
        W = -np.log(np.exp(-w * 3) + np.exp(-demi * 3)) / 3
        W = W * (1 - .16 * np.maximum(f, 0) * pas(a, 10, 18))
        l = (o + i) / 2 * pas(a, 6, 16) + e * np.maximum(W, .02)
        z = z - self.creux * sb ** 2 * (1 - pas(self.T - z, .2, 4.5))
        z = z - .75 * (1 - pas(z, 2.4, 5.2)) - .25 * (self.S0 > 17) * (1 - pas(z, 3, 6))      # s'enfonce dans la semelle
        return np.stack([a, l, z], -1)

    def normale(self, u, b, h=2e-3):
        du = self(np.minimum(u + h, 1), b) - self(np.maximum(u - h, 0), b)
        db = self(u, b + h) - self(u, b - h)
        n = norme(np.cross(du, db))
        c = self(u, b + np.pi)
        return n * np.sign(((self(u, b) - c) * n).sum(-1))[..., None]


def _oriente(Q, F, N):
    n, a = normales_faces(Q, F)
    return F if (n * N[F].mean(1) * a[:, None]).sum() > 0 else F[:, ::-1]


def _plaque(P, N, ep, dessous=-.12):
    """Empiècement épais : grille (n, m, 3) de points de surface et de normales. Renvoie Q, F, distance au bord."""
    n, m = P.shape[:2]
    i, j = np.clip(np.arange(-1, n + 1), 0, n - 1), np.clip(np.arange(-1, m + 1), 0, m - 1)
    b = np.zeros((n + 2, m + 2), bool)
    b[[0, -1]] = b[:, [0, -1]] = True
    P2, N2 = P[np.ix_(i, j)], N[np.ix_(i, j)]
    # bord légèrement rentré et arrondi
    h = np.where(b, dessous, ep)
    d1 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, m // 2], axis=0), axis=1))]
    d2 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[n // 2], axis=0), axis=1))]
    E_ = np.minimum(np.minimum(d1, d1[-1] - d1)[:, None], np.minimum(d2, d2[-1] - d2)[None])[np.ix_(i, j)]
    Q = (P2 + N2 * h[..., None]).reshape(-1, 3)
    F = grille(n + 2, m + 2)
    return Q, _oriente(Q, F, N2.reshape(-1, 3)), E_.ravel()


def _ruban(p, n, larg, ep):
    """Lacet plat."""
    p, n = np.array(p), norme(np.array(n))
    s = norme(np.cross(norme(np.gradient(p, axis=0)), n))
    n = norme(np.cross(s, norme(np.gradient(p, axis=0))))
    n = n * np.sign((n * np.array([.3, 0, 1])).sum(1).mean())
    k = [(.5, 0), (.36, .5), (-.36, .5), (-.5, 0), (-.36, -.5), (.36, -.5)]
    Q = np.stack([p + s * larg * a + n * ep * b for a, b in k], 1).reshape(-1, 3)
    F = grille(len(p), 6, boucle_m=True)
    c = np.repeat(p, 6, 0)
    F = _oriente(Q, F, Q - c)
    F = np.vstack([F, [(0, 1, 2, 3), (3, 4, 5, 0), *[(len(Q) - 6 + x) for x in ()]]]) if False else F
    return Q, F


COQUE, SEMELLE, PAREPIERRE, CONTREFORT, OEILLETS, BANDE, LANGUE, LACET, DOUBLURE, TIRANT = range(10)


def chaussure(V, s, modele, peintre, taille=1.):
    """s = 1 (gauche) ou -1 (droite)."""
    mo = MODELES[modele]
    c = 'L' if s > 0 else 'R'
    pied = part(f'foot.{c}', *[f'toe{i}-{j}.{c}' for i in range(1, 6) for j in (1, 2, 3)])
    v = np.unique(CORPS)
    P = V[v[pied[v] > .6]] * 100
    y0, y1 = P[:, 1].min() - .75, P[:, 1].max() + .75
    av = P[P[:, 1] < y0 + 12]
    ke = (y1 - y0) / 28. * taille
    kl = (av[:, 0].max() - av[:, 0].min() + .5) / 10. * taille
    y1 += (y1 - y0) * (taille - 1) * .35
    x0 = (P[:, 0].min() + P[:, 0].max()) / 2 - s * .05
    zs = mo['dessus']
    sol = P[:, 2].min() - np.interp(12, *zs) + .4
    ch, ge = (B.articulation(V, f'{o}.{c}', 'head') * 100 for o in ('foot', 'lowerleg01'))
    dirj = norme(ge - ch)
    fo = Forme(mo)
    acen = 6.9

    def monde(Q):
        """Repère de la chaussure -> corps ; le haut de la tige suit la jambe."""
        X = np.stack([x0 + s * Q[:, 1] * kl, y1 - Q[:, 0] * ke, sol + Q[:, 2]], -1)
        k = pas(Q[:, 2], 6.5, 13)
        cz = ch + dirj * ((X[:, 2] - ch[2]) / dirj[2])[:, None]
        X[:, 0] += (cz[:, 0] - x0) * k
        X[:, 1] += (cz[:, 1] - .2 - (y1 - acen * ke)) * k
        return X
    M = []                                                         # (Q, F, sorte, u, bord)

    def add(Q, F, so, bord=None, uv=None):
        M.append((Q, F, so, np.full(len(Q), 9.) if bord is None else bord, np.zeros((len(Q), 2)) if uv is None else uv))

    # --- coque + col matelassé + doublure ---
    b = 2 * np.pi * np.arange(M_) / M_
    us = np.r_[np.linspace(0, .10, 4)[:-1], np.linspace(.10, 1, 24)]
    Q, U = [], []
    N0 = fo.normale(np.full(M_, .012), b)
    haut = fo(np.zeros(M_), b)
    cen = haut.mean(0)
    vers = norme((haut - cen) * [1, 1, 0])
    for h, r in ((-4.2, -.95), (-1.6, -1.05), (-.1, -.85), (.32, -.42)):      # intérieur, puis arrondi du col
        Q.append(haut + vers * r + [0, 0, h]); U.append(np.full(M_, -1.))
    for u in us:
        q = fo(np.full(M_, u), b)
        bour = .32 * np.exp(-((fo.T - fo.creux * np.sin(b) ** 2 - q[:, 2] - 1.0) / .9) ** 2) * (q[:, 2] > fo.T - 5)
        q = q + norme((q - cen) * [1, 1, 0]) * bour[:, None]
        Q.append(q); U.append(np.full(M_, u))
    Q = np.vstack(Q)
    F = grille(len(us) + 4, M_, boucle_m=True)
    ref = Q - np.repeat(Q.reshape(-1, M_, 3).mean(1), M_, 0)
    f2 = F[F.min(1) >= 5 * M_]
    F = F if (_oriente(Q, f2, ref) == f2).all() else F[:, ::-1]
    add(Q, F, COQUE, uv=np.stack([np.concatenate(U), np.tile(b, len(us) + 4)], -1))
    coque = Q[4 * M_:], F[F.min(1) >= 4 * M_] - 4 * M_
    bvh = BVHTree.FromPolygons(coque[0].tolist(), coque[1].tolist())

    def rayon(o, d):
        p, n, _, _ = bvh.ray_cast(Vector(o), Vector(d))
        if p is None:
            p, n, _, _ = bvh.find_nearest(Vector(np.array(o) + np.array(d) * 8))
        n = np.array(n)
        return np.array(p), n if n @ np.array(d) < 0 else -n

    def nappe(pts):
        """Grille de rayons -> points et normales lissées."""
        P_ = np.array([[rayon(o, d)[0] for o, d in l] for l in pts])
        for _ in range(2):
            K = P_.copy()
            K[1:-1] = K[1:-1] * .5 + (P_[2:] + P_[:-2]) * .25
            P_ = K.copy()
            P_[:, 1:-1] = K[:, 1:-1] * .5 + (K[:, 2:] + K[:, :-2]) * .25
        P_ = np.array([[np.array(bvh.find_nearest(Vector(p))[0]) for p in l] for l in P_])      # recollé sur la tige
        d1, d2 = np.gradient(P_, axis=0), np.gradient(P_, axis=1)
        N_ = norme(np.cross(d1, d2))
        D = np.array([[d for _, d in l] for l in pts])
        return P_, N_ * -np.sign((N_ * D).sum())

    # --- semelle ---
    ct = courbe(np.array(EXT + INT[1:]), 6)[:-1]
    lg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([ct, ct[:1]]), axis=0), axis=1))]
    n = 60
    q = np.linspace(0, lg[-1], n, endpoint=False)
    ct = np.stack([np.interp(q, lg, np.r_[ct[:, k], ct[0, k]]) for k in (0, 1)], -1)
    for _ in range(3):
        ct = ct * .5 + (np.roll(ct, 1, 0) + np.roll(ct, -1, 0)) * .25
    t = norme(np.roll(ct, -1, 0) - np.roll(ct, 1, 0))
    nn = np.stack([t[:, 1], -t[:, 0]], -1)
    nn = nn * np.sign(((ct - ct.mean(0)) * nn).sum())
    a = ct[:, 0]
    dessus = np.interp(a, *zs) + .45 * pas(a, 25.5, 28.2) + .25 * (1 - pas(a, 0, 2.5))
    terre = 1.0 * pas(a, 21.5, 28.3) ** 1.6 + .45 * (1 - pas(a, 0, 2.2)) ** 1.5
    if mo.get('talon'):
        terre = terre + 1.35 * pas(a, 7.4, 7.9) * (1 - pas(a, 12.8, 14.8))
        prof = [(0, -.55), (0, -.10), (.10, .12), (.30, .16), (.34, .02), (.40, .06), (.60, .06), (.64, .42), (.86, .44), (.94, .20), (1.0, -.10), (1.0, -1.4)]
    elif modele == 'haute':
        prof = [(0, -.55), (0, -.10), (.07, .10), (.22, .12), (.25, -.02), (.32, .06), (.56, .05), (.60, .15), (.70, .15), (.74, .04), (.97, .0), (1, -.12), (1, -1.4)]
    else:
        flare = .38
        prof = [(0, -.55), (0, -.12), (.07, .12), (.20, .16), (.24, .0), (.32, .14), (.46, .30), (.54, .30), (.60, .10), (.70, .08), (.84, .16), (.97, .06), (1, -.10), (1, -1.4)]
    Q, U = [], []
    for z, e in prof:
        k = 1. if modele != 'basse' else 1 + .9 * (1 - pas(a, 2, 9))   # talon de running plus évasé
        p2 = ct + nn * (e * np.where(e > 0, k, 1))[:, None] if np.ndim(k) else ct + nn * e
        Q.append(np.c_[p2, terre + (dessus - terre) * z]); U.append(np.c_[a, np.full(n, z)])
    m = len(prof)
    Q = np.stack(Q, 1).reshape(-1, 3)
    U = np.stack(U, 1).reshape(-1, 2)
    F = grille(n, m, boucle_n=True)
    F = _oriente(Q, F, np.repeat(np.c_[nn, np.zeros(n)], m, 0))
    # dessous : bandes transversales
    par = [(i, (n - i) % n) for i in range(n)]
    ic = len(Q)
    mil = np.c_[ct[:, 0], np.interp(ct[:, 0], _E[:, 0], (dehors_(_E[:, 0]) + dedans_(_E[:, 0])) / 2), terre + .02]
    Q = np.vstack([Q, mil]); U = np.vstack([U, np.c_[a, np.zeros(n)]])
    i = np.arange(n)
    fd = np.stack([i * m, (i + 1) % n * m, ic + (i + 1) % n, ic + i], -1)
    F = np.vstack([F, _oriente(Q, fd, np.tile([0, 0, -1.], (len(Q), 1)))])
    add(Q, F, SEMELLE, uv=U)
    ns = len(Q)

    ep = mo['relief']
    # --- pare-pierres ---
    ph = np.radians(np.linspace(-104, 104, 26))
    top = {'basse': (5.0, 3.7), 'haute': (4.7, 3.5), 'bottine': (6.0, 4.6)}[modele]
    if modele != 'bottine':
        pts = []
        for h in np.linspace(0, 1, 6):
            l = []
            for f in ph:
                z = np.interp(20.5 + 7 * np.cos(f), *zs) - .25
                z = z + (np.interp(abs(np.degrees(f)), [0, 45, 104], [top[0], top[0] - .25, top[1]]) - z) * h
                d = np.array([-np.cos(f), np.sin(f), 0])
                l.append((np.array([20.2, -.4, z]) - d * 14, d))
            pts.append(l)
        Pn, Nn = nappe(pts)
        q, f, e = _plaque(Pn, Nn, ep)
        add(q, f, PAREPIERRE, e)
    # --- contrefort du talon ---
    ph = np.radians(np.linspace(-82, 82, 20))
    ht = {'basse': (8.0, 5.2), 'haute': (8.6, 5.0), 'bottine': (9.6, 5.8)}[modele]
    pts = []
    for h in np.linspace(0, 1, 6):
        l = []
        for f in ph:
            z = np.interp(3, *zs) - .3
            z = z + (np.interp(abs(np.degrees(f)), [0, 30, 82], [ht[0], ht[0] - .5, ht[1]]) - z) * h
            d = np.array([np.cos(f), np.sin(f), 0])
            l.append((np.array([6.8, .1, z]) - d * 14, d))
        pts.append(l)
    Pn, Nn = nappe(pts)
    q, f, e = _plaque(Pn, Nn, ep + .10)
    add(q, f, CONTREFORT, e)
    # --- garant (porte-œillets) en U autour de la gorge ---
    ub, ut = fo.u(mo['gorge'][0]), .055 if modele != 'basse' else .03
    s_ = np.linspace(-1, 1, 41)
    bas_ = .74
    au = np.where(np.abs(s_) > 1 - bas_, ut + (ub - ut) * (1 - (np.abs(s_) - (1 - bas_)) / bas_), ub)
    coin = 1 - np.clip(np.abs(s_) / (1 - bas_), 0, 1)
    au = au + .035 * np.sin(np.pi / 2 * coin)
    bb = np.sign(s_) * np.where(np.abs(s_) > 1 - bas_, .56 + .10 * (1 - (np.abs(s_) - (1 - bas_)) / bas_), .66 * np.sin(np.pi / 2 * np.clip(np.abs(s_) / (1 - bas_), 0, 1)))
    ctr = np.stack([au, bb], -1)
    for _ in range(6):
        ctr[1:-1] = ctr[1:-1] * .5 + (ctr[2:] + ctr[:-2]) * .25
    # élargit perpendiculairement au tracé (en cm)
    pc = fo(ctr[:, 0], ctr[:, 1])
    nc = fo.normale(ctr[:, 0], ctr[:, 1])
    tc = norme(np.gradient(pc, axis=0))
    lat = np.cross(tc, nc)
    larg = 1.75
    Pn = np.zeros((41, 5, 3))
    Nn = np.zeros((41, 5, 3))
    for j, w in enumerate(np.linspace(-larg / 2, larg / 2, 5)):
        for i in range(41):
            p, nq = rayon(pc[i] + lat[i] * w + nc[i] * 2.5, -nc[i])
            Pn[i, j], Nn[i, j] = p, nq
    Nn = np.repeat(nc[:, None], 5, 1)
    q, f, e = _plaque(Pn, Nn, ep + .04)
    add(q, f, OEILLETS, e)
    # --- languette ---
    um = np.linspace(ut, fo.u(mo['gorge'][0] - 1.2), 9)[::-1]
    bl = np.linspace(-1, 1, 9)
    R = [fo(np.full(9, u), bl * .50) + fo.normale(np.full(9, u), bl * .5) * .16 for u in um]
    d = norme(R[-1] - R[-2])
    for h in np.linspace(.35, 1, 4) * (mo['langue'] + (1.3 if modele == 'basse' else .7)):
        r = R[8] + d.mean(0) * h + np.array([.28 * h ** 1.3 * .5, 0, 0])
        r = r * [1, 1 + .05 * h, 1] - np.array([0, 0, .35]) * (np.abs(bl) ** 3)[:, None] * h / 2
        R.append(r)
    Pn = np.array(R)
    d1, d2 = np.gradient(Pn, axis=0), np.gradient(Pn, axis=1)
    Nn = norme(np.cross(d1, d2))
    Nn = Nn * np.sign((Nn * [1, 0, 1]).sum())
    q, f, e = _plaque(Pn, Nn, .30, -.45)
    k = len(q)
    # envers de la languette (visible par le haut)
    f2 = grille(13, 9)
    qi = (Pn - Nn * .42).reshape(-1, 3)
    add(np.vstack([q, qi]), np.vstack([f, _oriente(qi, f2, -Nn.reshape(-1, 3)) + k]), LANGUE, np.r_[e, np.full(len(qi), 9.)],
        np.r_[np.repeat(np.clip(np.arange(-1, 14), 0, 12) / 12, 11), np.zeros(len(qi))][:, None] * [1, 0])
    # --- lacets ---
    nr = mo['rangs']
    ur = ut + .02 + (ub - .035 - ut - .02) * np.linspace(0, 1, nr)
    be = np.interp(ur, [ut, ub], [.56, .66])
    oeil = np.vstack([fo(ur, be * k) + fo.normale(ur, be * k) * (ep + .04) for k in (1, -1)])

    def sur(u, b_, h):
        return fo(np.array([u]), np.array([b_]))[0] + fo.normale(np.array([u]), np.array([b_]))[0] * h, fo.normale(np.array([u]), np.array([b_]))[0]
    for i in range(nr):
        x = np.linspace(-1, 1, 11)
        pn = [sur(ur[i], be[i] * k, .50 + .16 * (1 - k * k) - .42 * pas(abs(k), .86, 1.)) for k in x]
        q, f = _ruban([p for p, _ in pn], [m_ for _, m_ in pn], .80, .30)
        add(q, f, LACET)
        if i < nr - 1:                                              # croisement dessous
            for sg in (1, -1):
                pn = [sur(ur[i] + (ur[i + 1] - ur[i]) * (k + 1) / 2, sg * be[i] * k * .9, .36) for k in np.linspace(-1, 1, 7)]
                q, f = _ruban([p for p, _ in pn], [m_ for _, m_ in pn], .62, .22)
                add(q, f, LACET)
    u0 = ur[0] + .012
    for sg in (1, -1):                                               # nœud : boucles qui retombent, puis les bouts
        for K, w in (([(0, 0, .85), (.010, .32, 1.35), (.035, .66, 1.35), (.075, .92, .95), (.085, .80, .62), (.045, .42, .72), (.010, .08, .80)], .52), ([(.004, 0, .80), (.045, .22, 1.0), (.100, .44, .80), (.150, .58, .62)], .48)):
            K = courbe(np.array(K), 4)
            pn = [sur(u0 + k[0], sg * k[1], k[2]) for k in K]
            q, f = _ruban([p for p, _ in pn], [m_ for _, m_ in pn], w, .24)
            add(q, f, LACET)
    x = np.linspace(-1, 1, 6)
    pn = [sur(u0 + .006, .13 * k, 1.05 - .25 * k * k) for k in x]
    q, f = _ruban([p for p, _ in pn], [m_ for _, m_ in pn], .75, .55)
    add(q, f, LACET)
    # --- tirant du talon ---
    zt = fo.T - .3
    l = []
    for z, r in ((zt - 2.4, .12), (zt - .8, .30), (zt + .25, .42), (zt + .55, .05), (zt + .2, -.45)):
        p, nq = rayon((-8, 0, min(z, zt - .5)), (1, 0, 0))
        l.append([np.array([p[0] - r, y, z]) for y in (-.75, -.35, .35, .75)])
    Pn = np.array(l)
    Nn = norme(np.cross(np.gradient(Pn, axis=0), np.gradient(Pn, axis=1)))
    q, f, e = _plaque(Pn, Nn * np.sign(-Nn[0, :, 0].sum()), .10, -.10)
    add(q, f, TIRANT, e)
    # --- bandes du flanc ---
    for tr in BANDES.get(modele, ()):
        for sg in (1, -1):
            tr_ = courbe(np.array(tr[0], float), 6)
            tg = norme(np.gradient(tr_, axis=0))
            no = np.stack([-tg[:, 1], tg[:, 0]], -1)
            w = np.interp(np.linspace(0, 1, len(tr_)), np.linspace(0, 1, len(tr[1])), tr[1])
            pts = [[(np.array([p[0], sg * 12, p[1]]), np.array([0, -sg, 0.])) for p in tr_ + no * (w * k / 2)[:, None]] for k in (-1, -.33, .33, 1)]
            Pn, Nn = nappe(pts)
            q, f, e = _plaque(Pn, Nn, ep * .8)
            add(q, f, BANDE, e)

    # --- assemblage ---
    Q, F = souder([(q, f) for q, f, *_ in M])
    X = monde(Q)
    if s < 0:                                                      # symétrie : on garde les faces tournées vers l'extérieur
        F = F[:, ::-1]
    X_ = X
    il, dens = [], []
    for i, (q, f, so, _, u) in enumerate(M):
        n_ = normales_faces(q, f)[0]
        c_ = q[f].mean(1)
        if so == COQUE:
            e = np.where(f.min(1) < 4 * M_, 2, (c_[:, 1] > (dehors_(c_[:, 0]) + dedans_(c_[:, 0])) / 2 * pas(c_[:, 0], 6, 16)).astype(int))
        elif so == SEMELLE:
            e = np.where(f.max(1) >= n * m, 2, (c_[:, 1] > np.interp(c_[:, 0], [0, 28], [0, -.7])).astype(int))
        elif so == LACET:
            e = (n_ @ np.array([.4, 0, 1]) > 0).astype(int)
        elif so == LANGUE:
            e = (f.min(1) >= len(q) - 117).astype(int)
        else:
            e = np.zeros(len(f), int)
        il.append(i * 3 + e)
        dens.append(np.full(len(f), {LACET: .75, DOUBLURE: .5}.get(so, 1.35)))
    so = np.concatenate([np.full(len(q), float(k)) for q, _, k, *_ in M])
    uv = np.vstack([m_[4] for m_ in M])
    k0 = np.zeros(len(Q)); k0[:4 * M_] = 1
    p = Piece('Chaussure_' + c, X_ * .01, F, Q, lambda d: peintre(d, oeil), np.concatenate(il), np.concatenate(dens), plan=.012, seuil=.40,
              sorte=so, bord=np.concatenate([m_[3] for m_ in M]), pu=uv, dedans=k0)
    a = Q[:, 0]
    w_t = pas(a, 18.6, 22.2)
    w_j = pas(Q[:, 2], 9.5, 15) * (1 - w_t)
    W = np.zeros((len(Q), len(OS)))
    W[:, _i[f'toe3-1.{c}']] = w_t
    W[:, _i[f'lowerleg02.{c}']] = w_j
    W[:, _i[f'foot.{c}']] = 1 - w_t - w_j
    p.poids = csr_matrix(W)
    p.sol = sol * .01
    p.creux, p.haut, p.dir = mo['creux'], sol + fo.T, dirj
    S0 = mo['sections'][0]
    p.rx, p.ry = S0[2] * kl, (S0[0][0] - S0[1][0]) / 2 * ke

    def axe(z):
        zl = z - sol
        k = pas(zl, 6.5, 13)
        q = ch + dirj * ((z - ch[2]) / dirj[2])
        return np.array([x0 + (q[0] - x0) * k, y1 - acen * ke + (q[1] - .2 - (y1 - acen * ke)) * k, z])
    p.axe = axe
    return p


BANDES = dict(basse=[([(7.2, 7.0), (9.2, 5.0), (12.0, 3.9), (15.2, 3.6)], (.5, 1.5, 1.5, .5)), ([(9.6, 7.3), (11.4, 5.9), (13.8, 5.0), (16.6, 4.5)], (.4, 1.0, 1.0, .35))],
              haute=[([(6.8, 4.6), (9.4, 6.8), (12.0, 5.0), (14.6, 6.3), (17.0, 4.4)], (.35, 1.0, 1.0, 1.0, .35))])


def cuir(coque, pare, contre, garant, bande, langue, lacet, semelle, gomme, doublure='#3a3b44', metal=None, trame=None, coutures='#ffffff', use=0., embout=None):
    """Peinture : chaque empiècement a sa couleur, sa couture et son usure."""
    K = {COQUE: coque, SEMELLE: semelle, PAREPIERRE: pare, CONTREFORT: contre, OEILLETS: garant, BANDE: bande, LANGUE: langue, LACET: lacet, DOUBLURE: doublure, TIRANT: garant}

    def f(d, oeil):
        t = lumiere(d, .9)
        so, C, bo = np.round(d['sorte']).astype(int), d['C'], d['bord']
        a, l, z = C[:, 0], C[:, 1], C[:, 2]
        t = np.clip(t + .025 * bruit(C, 2.2, 5) + .02 * bruit(C, 7., 6), 0, 1)
        base = np.stack([hexa(K[k]) for k in range(10)])[so]
        base = np.where((d['dedans'] > .5)[:, None], hexa(doublure), base)
        if trame:                                                 # toile technique ajourée sur la coque
            m = (so == COQUE) & (d['dedans'] < .5)
            g = np.sin(a * 11) * np.sin((z + l) * 11)
            base = np.where((m & (g > .35))[:, None], base * hexa(trame), base)
        fz = d['pu'][:, 1]
        sem = so == SEMELLE
        if embout:                                                 # bout rapporté de la bottine
            m = (so == COQUE) * pas(a - .10 * l * 0, 22.35, 22.45)
            base = mix(base, hexa(embout), m)
        base = np.where((sem & (fz < .235))[:, None], hexa(gomme), base)
        so_ = np.array([.34, .30, .42])
        col = base * np.stack([np.interp(t, [0, .30, .55, 1], [so_[k], (1 + so_[k]) / 2.1, 1, 1.06]) for k in range(3)], -1)
        col = mix(col, np.array([1, .97, .93]), .22 * pas(t, .70, 1.0))
        # coutures piquées le long des empiècements
        fil = hexa(coutures) * (.45 + .6 * t)[:, None]
        pan = np.isin(so, (PAREPIERRE, CONTREFORT, OEILLETS, BANDE))
        pique = .5 + .5 * np.sign(np.sin((a + z * .8 + l * .6) * 9))
        col = mix(col, fil, pan * .55 * (1 - pas(np.abs(bo - .26), .03, .075)) * pique)
        col = mix(col, col * .45, pan * (1 - pas(bo, .0, .10)))
        if embout:
            col = np.where((so == COQUE)[:, None], couture(col, np.abs(a - 22.35), .13, .4, .1), col)
            col = mix(col, fil, (so == COQUE) * .6 * (1 - pas(np.abs(np.abs(a - 21.9) - .16), .03, .07)) * (.5 + .5 * np.sign(np.sin(l * 14))))
        # œillets
        r = np.min(np.linalg.norm(C[:, None] - oeil[None], axis=2), axis=1)
        m = so == OEILLETS
        if metal:
            col = mix(col, rampe(np.clip(t + .1, 0, 1), (0, hexa(metal) * .35), (.5, metal), (1, '#fff8e6')), m * (1 - pas(r, .40, .46)))
        col = mix(col, np.array([.05, .04, .06]), m * (1 - pas(r, .20, .27)) * .9)
        # semelle : crampons, stries, trait de couleur
        cr = (.5 + .5 * np.sign(np.sin(d['pu'][:, 0] * 5.2) - .25)) * sem * (fz < .15)
        col = col * (1 - .45 * cr)[:, None]
        col = np.where((sem & (fz >= .235))[:, None], couture(col, np.abs(fz - .245) * 3.2, .10, .55, .0), col)
        # nervures des lacets, usure sur les arêtes, salissure légère près du sol
        col = np.where((so == LACET)[:, None], col * (1 - .10 * (.5 + .5 * np.sin((a * 1.0 + l * 2.2 + z) * 16)))[:, None], col)
        if use:
            col = mix(col, mix(base, np.array([1, .9, .78]), .42), use * pas(d['K'], .10, .30) * (so != LACET) * (so != SEMELLE) * pas(bruit(C, 1.6, 9), -.25, .35))
        col = mix(col, col * np.array([.72, .64, .58]), .35 * (1 - pas(z, .2, 1.7)) * (.6 + .4 * bruit(C, 1.3, 11)))
        return col
    return f
