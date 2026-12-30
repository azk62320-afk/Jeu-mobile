"""Têtes : découpe du visage, yeux, sourcils et peinture de la peau. Coordonnées de peinture en cm sur la tête neutre."""
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from atelier import *
from base import Base, world

B = Base()
CAN = world(B.shape()) * 100                 # tête neutre de référence, en cm
CORPS = B.F[B.G == 0]
CORPS_UV = B.FT[B.G == 0]


def groupe(nom):
    return B.F[B.G == B.names.index(nom)]


def extrait(F):
    u, inv = np.unique(F, return_inverse=True)
    return u, inv.reshape(F.shape)


class Attache:
    """Accroche une pièce dessinée sur la tête neutre : elle suit ensuite tous les visages et toutes les expressions."""
    def __init__(self, Q, F=CORPS, can=CAN):
        T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
        T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
        arbre = BVHTree.FromPolygons(can.tolist(), T.tolist())
        self.T = np.zeros((len(Q), 3), int)
        self.k = np.zeros((len(Q), 3))
        for i, q in enumerate(Q):
            h = arbre.find_nearest(Vector(q))
            t = T[h[2]]
            self.T[i] = t
            self.k[i] = np.linalg.solve(self._base(can[t[None]])[0].T, q - can[t[0]])

    @staticmethod
    def _base(P):
        e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
        n = np.cross(e1, e2)
        a = np.linalg.norm(n, axis=1, keepdims=True)
        return np.stack([e1, e2, n / np.maximum(a, 1e-12)], 1)

    def pose(self, V, unite=.01):
        M = self._base(V[self.T])
        k = self.k * [1, 1, unite]
        return V[self.T[:, 0]] + np.einsum('ij,ijk->ik', k, M)


_arbre = BVHTree.FromPolygons(CAN.tolist(), [tuple(dict.fromkeys(f)) for f in CORPS.tolist()])


def sur_visage(x, z, h=0.):
    """Point de la peau de face en (x, z), soulevé de h le long de la normale."""
    p, n, _, _ = _arbre.ray_cast(Vector((x, -40, z)), Vector((0, 1, 0)))
    return np.array(p + n * h)


def autour(theta, z, h=0., yc=-6.):
    """Point de la peau vu depuis l'axe de la tête, à l'angle theta (0 = nez, 90 = oreille gauche)."""
    a = np.radians(theta)
    d = Vector((np.sin(a), -np.cos(a), 0))
    p, n, _, _ = _arbre.ray_cast(Vector((0, yc, z)) + d * 40, -d)
    return np.array(p + n * h) if p is not None else None


# ---------- peinture de la peau ----------
LEVRE_H = courbe([(0, 75.95), (.45, 76.12), (.9, 76.02), (1.7, 75.62), (2.62, 75.1)], 6)
LEVRE_B = courbe([(2.62, 75.08), (1.9, 74.45), (1.1, 74.02), (0, 73.9)], 6)
LEVRES = np.vstack([LEVRE_H, LEVRE_B[1:], [(-.3, 73.9), (-.3, 75.95)]])
CIL_H = courbe([(1.85, 81.88), (2.28, 82.17), (3.0, 82.38), (3.4, 82.38), (4.08, 82.2), (4.4, 81.95)], 6)
CIL_B = courbe([(2.1, 81.55), (2.5, 81.43), (3.1, 81.36), (3.9, 81.5), (4.3, 81.70)], 6)
PLI = courbe([(1.75, 82.45), (2.4, 82.95), (3.2, 83.12), (4.1, 82.85), (4.75, 82.3)], 6)


# grands plans du visage : (quantité de lumière, douceur du bord en cm, contour en |x|, z)
PLANS = [
    (-.055, .42, [(5.9, 80.0), (4.4, 78.5), (3.35, 76.6), (3.9, 74.7), (5.9, 75.6), (6.8, 78.5)]),
    (.085, .26, [(2.5, 80.5), (4.4, 80.95), (5.75, 80.9), (4.9, 79.3), (3.3, 78.7), (2.5, 79.4)]),
    (.07, .22, [(-.2, 87.6), (2.6, 87.4), (3.9, 86.2), (2.7, 85.0), (-.2, 85.5)]),
    (.07, .22, [(-.2, 73.1), (1.0, 72.9), (1.25, 72.0), (.7, 71.4), (-.2, 71.4)]),
    (-.05, .40, [(5.3, 86.5), (6.2, 84.0), (5.7, 82.4), (7.2, 82), (7.6, 87)]),
]
SILLON = courbe([(1.62, 78.05), (2.15, 77.5), (2.75, 76.6), (3.15, 75.4)], 6)


POCHE = courbe([(1.75, 81.0), (2.5, 80.45), (3.5, 80.42), (4.5, 80.95)], 6)
FRONT = [courbe([(-.2, 85.75), (1.4, 85.95), (3.0, 86.05), (4.3, 85.7)], 6), courbe([(-.2, 86.85), (1.5, 87.0), (3.2, 87.0)], 6)]
PATTES = [courbe(l, 5) for l in ([(4.85, 82.1), (5.4, 82.45), (5.9, 82.55)], [(4.9, 81.7), (5.5, 81.7), (6.0, 81.5)], [(4.8, 81.3), (5.3, 81.0), (5.75, 80.6)])]
LION = [courbe([(.45, 83.0), (.55, 83.7), (.42, 84.3)], 5)]


def gauss(C, c, r):
    q = np.stack([np.abs(C[:, 0]) - c[0], C[:, 1] - c[1], C[:, 2] - c[2]], -1)
    return np.exp(-(q ** 2).sum(-1) / (r * r))


def lumiere(d, k=1.):
    """Lumière peinte, par plans : 0 = ombre, 1 = plein éclat."""
    L = norme(np.array([0, -.62, .78]))
    lam = (d['NF'] @ L) * .72 + (d['N'] @ L) * .28
    bras = .68 * pas(np.abs(d['C'][:, 0]), 17.5, 25) * (d['C'][:, 2] < 66)   # les bras bougent beaucoup : pas d'ombre peinte dessous, sinon ils noircissent une fois levés
    lam = lam * (1 - bras) + .46 * bras
    t = .08 + .84 * pas(lam, -.75, 1.02)
    t = t * (1 - .55 * k * (1 - pas(d['AO'], .25, .95)))
    t = t + .20 * pas(d['K'], .06, .30) - .24 * pas(-d['K'], .04, .28)
    return np.clip(t + bruit(d['C'], .45, 3) * .022, 0, 1)


def peau(teint, levre, barbe=None, crane=None, rouge=1., oeil='#2a1a1c', sillon=.10, plans=1., age=0., grain=1., poils=(), taches=None, extra=None):
    """teint : 5 couleurs de l'ombre à la lumière. barbe/crane : liste de (couleur, opacité, fonction distance)."""
    ch, cl, cr = teint[1], teint[3], hexa(teint[5])

    def traits(C, t, col):
        X, Y, Z = np.abs(C[:, 0]), C[:, 1], C[:, 2]
        # lèvres
        sd = poly_sd(X, Z, LEVRES)
        m = pas(sd, -.09, .07) * (Y < -12.5)
        haut = Z > 75.12
        stries = bruit(np.stack([C[:, 0] * 7 + 40, Z * .9, Y * 0], -1), 1., 41) * .055
        tl = np.clip(t * .9 + np.where(haut, -.16, .07) + stries, 0, 1)
        cl2 = rampe(tl, (0, hexa(levre) * .50), (.45, levre), (.8, mix(hexa(levre), np.array([1, .72, .62]), .28)), (1, mix(hexa(levre), np.array([1, .80, .70]), .45)))
        ecl = pas(poly_sd(C[:, 0], Z, [(.25, 74.86), (1.25, 74.78), (.95, 74.36), (.12, 74.36)]), -.05, .06)
        cl2 = mix(cl2, mix(hexa(levre), np.array([1, .84, .74]), .50), ecl * .45 * (1 + 4 * stries))
        col = mix(col, cl2, m * .92)
        col = mix(col, hexa(teint[0]), .55 * np.exp(-((np.abs(X - 2.72) / .22) ** 2 + ((Z - 75.02) / .16) ** 2)))
        # yeux : trait de cils, pli de paupière
        so = hexa(oeil)
        dh = poly_sd(X, Z, CIL_H, False)
        col = mix(col, hexa(teint[0]) * .9, .55 * (1 - pas(poly_sd(X, Z, PLI, False), .04, .22)))
        col = mix(col, so, .7 * (1 - pas(dh, .02, .08)))
        col = mix(col, mix(hexa(teint[0]), so, .3), .28 * (1 - pas(poly_sd(X, Z, CIL_B, False), .02, .09)))
        col = mix(col, mix(cr, np.array([1, .80, .74]), .62), .7 * (1 - pas(np.hypot(X - 1.78, Z - 81.68), .06, .20)))
        return col

    def f(d):
        C = d['C']
        X, Y, Z = np.abs(C[:, 0]), C[:, 1], C[:, 2]
        th = np.degrees(np.arctan2(X, -(Y + 6)))
        front = Y < -11.5
        t = lumiere(d)
        # le nez : arête claire et nette, flancs dans l'ombre
        ar = pas(.30 + .012 * (82 - Z) ** 2 * .5 - X, -.20, .16) * pas(Z, 78.3, 78.7) * (1 - pas(Z, 81.6, 82.6)) * (Y < -14)
        t = t + .10 * ar
        q = np.nonzero((Y < -7.5) & (Z > 70))[0]
        av = pas(-Y[q], 8, 11.5) * plans
        for k, bord, pts in PLANS:
            t[q] += k * av * pas(poly_sd(X[q], Z[q], pts), -bord, bord)
        t[q] -= sillon * (1 - pas(poly_sd(X[q], Z[q], SILLON, False), .02, .22))
        # pli sous l'œil, puis rides : une ligne d'ombre doublée d'une ligne claire
        def pli(q, ligne, larg, force):
            x, z = X[q], Z[q]
            t[q] += force * (.55 * np.exp(-(poly_sd(x, z + larg * 1.5, ligne, False) / larg) ** 2) - np.exp(-(poly_sd(x, z, ligne, False) / larg) ** 2))
        q = np.nonzero((Y < -9) & (Z > 79) & (Z < 88.5))[0]
        pli(q, POCHE, .13, .05 + .09 * age)
        if age:
            for l in FRONT:
                pli(q, l, .11, .13 * age)
            for l in PATTES + LION:
                pli(q, l, .075, .12 * age)
        # grain de la peau
        t += grain * (.020 * bruit(C, 1.7, 21) + .016 * bruit(C, 5.5, 22) + .020 * bruit(C, 13., 23) * (Y < -8))
        t = np.clip(t, 0, 1)
        col = rampe(t, (0, teint[0]), (.25, teint[1]), (.5, teint[2]), (.74, teint[3]), (1, teint[4]))
        # zones rouges : nez, joues, oreilles, tour des yeux
        r = .55 * gauss(C, (0, -17, 78.3), 1.9) + .30 * gauss(C, (4.4, -13.2, 78.8), 2.3) + .55 * pas(X, 7.2, 7.9) * pas(Z, 76.5, 77.6) * (1 - pas(Z, 83, 84)) \
            + .30 * gauss(C, (3.1, -14.5, 82.6), 1.5) + .22 * gauss(C, (3.1, -14.5, 80.9), 1.2)
        col = mix(col, col * .45 + cr * (.30 + .55 * t)[:, None], np.clip(r * rouge, 0, .8))
        # marbrures : la peau n'est jamais d'une seule couleur
        m = bruit(C, .75, 31)
        col = mix(col, col * [1.10, .95, .93], np.clip(m, 0, 1) * .5 * grain)
        col = mix(col, col * [.95, 1.0, 1.02], np.clip(-m, 0, 1) * .5 * grain)
        if taches is not None:
            k, ton = taches(C)
            col = mix(col, col * [.74, .58, .48], k * (.45 + .3 * ton))
        if crane:
            for c, a, sd in crane:
                m = sd(X, Y, Z, th, C)
                col = mix(col, rampe(t, (0, hexa(c) * .45), (.55, c), (1, mix(hexa(c), np.ones(3), .16))), a * m)
        if barbe:
            for c, a, sd in barbe:
                m = sd(X, Y, Z, th, C)
                col = mix(col, rampe(t, (0, hexa(c) * .5), (.55, c), (1, mix(hexa(c), np.ones(3), .14))), a * m)
        for b, coul, op in poils:                               # poils dessinés un par un
            q = np.nonzero(b.zone(C))[0]
            k, ton = b(C[q])
            c = hexa(coul)
            col[q] = mix(col[q], np.where(ton[:, None] > .55, mix(c, np.ones(3), .22), c) * (.55 + .75 * t[q])[:, None], k * op)
        col = mix(col, rampe(np.clip(.40 + .35 * d['N'][:, 2] - .55 * pas(Y, -13.5, -9), 0, 1), (0, '#3a0f16'), (.6, '#7d2a32'), (1, '#b3555a')), pas(d['bouche'], .4, .6))
        q = np.nonzero(front & (Z > 70) & (Z < 86) & (d['bouche'] < .5))[0]      # détails de face : seulement là où ils existent
        col[q] = traits(C[q], t[q], col[q])
        if extra:
            col = extra(d, col, X, Y, Z, th, t)
        return col
    return f


def oeil(V, cote, iris, regard=(0, -.05), blanc='#f4f3f1'):
    """Globe oculaire peint : iris, pupille, reflet et ombre de la paupière."""
    g = groupe(f'helper-{cote}-eye')
    P = V[np.unique(g)]
    c = (P.max(0) + P.min(0)) / 2
    r = (P.max(0) - P.min(0))[0] / 2
    n, m = 20, 11
    A = np.linspace(0, 1.9, m)[1:]
    U = [np.array([0, -1., 0])] + [np.array([np.sin(a) * np.cos(b), -np.cos(a), np.sin(a) * np.sin(b)]) for a in A for b in np.arange(n) * 2 * np.pi / n]
    U = np.array(U)
    F = [(0, 1 + (j + 1) % n, 1 + j, 1 + j) for j in range(n)]
    for i in range(len(A) - 1):
        for j in range(n):
            a, b = 1 + i * n + j, 1 + i * n + (j + 1) % n
            F.append((a, b, b + n, a + n))
    g0 = norme(np.array([regard[0], -1, regard[1]]))
    ic = hexa(iris) * 1.15

    def f(d):
        u = norme(d['C'])
        ang = np.degrees(np.arccos(np.clip(u @ g0, -1, 1)))
        h = u[:, 2] - g0[2]
        col = mix(hexa(blanc), hexa('#97a0b8'), .60 * pas(u[:, 2], .06, .42))
        col = mix(col, hexa('#c98f86'), .35 * pas(np.abs(u[:, 0]), .45, .75))
        ir = rampe(np.clip(.5 - h * 1.35, 0, 1), (0, ic * .28), (.45, ic * .75), (1, mix(ic, np.ones(3), .35)))
        ir = mix(ir, ic * .22, pas(ang, 28, 32.5))
        ir = mix(ir, hexa('#0b0c12'), 1 - pas(ang, 14, 16))
        col = mix(col, ir, 1 - pas(ang, 33.5, 35))
        for (ox, oz, rr, k) in ((-.22, .20, 7.0, 1), (.22, -.24, 3.6, .55)):
            s = norme(g0 + np.array([ox, 0, oz]))
            col = mix(col, np.ones(3), k * (1 - pas(np.degrees(np.arccos(np.clip(u @ s, -1, 1))), rr, rr + 1.4)))
        return col
    p = Piece('Oeil_' + cote, c + U * r * .995, F, U, f, echelle=2.2)
    p.centre = c
    return p


def cils(V, longueur=.6, couleur='#160f12'):
    """Cils : bandes qui suivent les paupières quand elles se ferment."""
    c = hexa(couleur)
    g = np.vstack([np.vstack([groupe(f'helper-{q}-eyelashes-2')] + ([groupe(f'helper-{q}-eyelashes-1')] if longueur > .8 else [])) for q in 'lr'])
    u, f = extrait(g)
    peau_ = np.unique(CORPS)
    r = peau_[cKDTree(CAN[peau_]).query(CAN[u])[1]]              # racine de chaque cil : le bord de la paupière
    haut = CAN[u][:, 2] > 81.86
    k = np.where(haut, longueur, .45 * longueur)[:, None]
    p = Piece('Cils', V[r] + (V[u] - V[r]) * k, f, CAN[u], lambda d: np.tile(c, (len(d['C']), 1)), echelle=.4, sans_ao=True)
    p.suit = lambda W: W[r] + (W[u] - W[r]) * k
    return p


def tete(V, bas=66.5, peintre=None):
    """Visage, crâne, oreilles et cou découpés dans le corps."""
    z = CAN[CORPS][..., 2]
    x = np.abs(CAN[CORPS][..., 0])
    ok = (z.min(1) > bas) & (x.max(1) < 17)
    F = CORPS[ok]
    ft = B.UV[CORPS_UV[ok]].mean(1)
    c = CAN[F].mean(1)
    il = np.where(c[:, 0] > 0, 1, 2)                         # crâne, puis cou, chacun en deux moitiés
    il[c[:, 2] < 76.5] += 6
    il[(c[:, 2] < 76.5) & (c[:, 1] < -6)] += 2
    face = (c[:, 1] < -9.3) & (c[:, 2] > 70.2) & (c[:, 2] < 88.5)
    il[face] = 3
    ore = (np.abs(c[:, 0]) > 7.12) & (c[:, 1] > -7.2) & (c[:, 1] < -2.6) & (c[:, 2] > 77.2) & (c[:, 2] < 83.4)
    il[ore & (c[:, 0] > 0)] = 4
    il[ore & (c[:, 0] < 0)] = 5
    bouche = (ft[:, 0] > .74) & (ft[:, 1] < .15)
    il[bouche] = 6
    ech = np.select([il == 3, il == 6, (il == 4) | (il == 5)], [2.0, .35, 1.3], .8)
    u, f = extrait(F)
    p = Piece('Tete', V[u], f, CAN[u], peintre, il, ech, plan=.011, seuil=.30, bouche=bouche.astype(float))
    p.sommets = u
    p.suit = lambda W: W[u]
    return p


def bande(nom, axe, larg, haut, peintre, n=12, sections=((-1, -.25), (-.72, .75), (0, 1), (.72, .75), (1, -.25)), **k):
    """Bourrelet posé sur le visage (sourcil, moustache...) : axe en (x, z), largeur et hauteur en cm le long de l'axe."""
    a = courbe(axe, 12)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))]
    q = np.linspace(0, s[-1], n)
    a = np.stack([np.interp(q, s, a[:, i]) for i in range(2)], -1)
    t = norme(np.gradient(a, axis=0))
    o = np.stack([-t[:, 1], t[:, 0]], -1)
    x = np.linspace(0, 1, n)
    L = np.interp(x, np.linspace(0, 1, len(larg)), larg)
    H = np.interp(x, np.linspace(0, 1, len(haut)), haut)
    Q = np.array([sur_visage(*(a[i] + o[i] * w * L[i]), h * H[i]) for i in range(n) for w, h in sections])
    m = len(sections)
    F = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
    F += [(j, j, j + 1, j + 1) for j in ()]
    F = np.array(F)
    if (np.cross(Q[F[0, 1]] - Q[F[0, 0]], Q[F[0, 2]] - Q[F[0, 0]]) @ np.array([0, -1, 0])) < 0:
        F = F[:, ::-1]
    U = np.array([(i / (n - 1), w) for i in range(n) for w, _ in sections])
    return Q, F, U


# ---------- cheveux, barbe : volumes dessinés sur la tête neutre ----------
class Douce:
    """Déformation douce tête neutre -> visage du personnage, pour tout ce qui est posé dessus."""
    def __init__(self, V, k=40):
        u = np.unique(CORPS)
        u = u[(CAN[u, 2] > 60) & (np.abs(CAN[u, 0]) < 7.3)]
        self.t, self.d, self.k = cKDTree(CAN[u]), V[u] * 100 - CAN[u], k

    def __call__(self, Q):
        d, j = self.t.query(Q, k=self.k)
        w = 1 / (d ** 2 + .6)
        return (Q + (self.d[j] * w[..., None]).sum(1) / w.sum(1)[:, None]) * .01


CENTRE = np.array([0, -5.5, 83.5])


def sur_crane(C):
    """Angle autour de la tête et hauteur, comme dans la peinture."""
    return np.degrees(np.arctan2(np.abs(C[:, 0]), -(C[:, 1] + 6))), C[:, 2]


def semis(dans, densite, direction, longueur, epaisseur, graine=1):
    """Poils semés sur la peau de la tête neutre ; `dans` renvoie la densité locale 0..1."""
    F = CORPS[CAN[CORPS][..., 2].min(1) > 66]
    b = Brins(CAN, F, dans, densite, direction, longueur, epaisseur, graine)
    if b.arbre is None:
        b.zone = lambda C: np.zeros(len(C), bool)
    else:
        lo, hi = b.arbre.data.min(0) - .5, b.arbre.data.max(0) + .5
        b.zone = lambda C: ((C > lo) & (C < hi)).all(1)
    return b


def crane(d, h=0.):
    """Point du crâne dans la direction d depuis le centre de la tête, soulevé de h cm."""
    d = Vector(d).normalized()
    p, n, _, _ = _arbre.ray_cast(Vector(CENTRE) + d * 40, -d)
    return np.array(p) + np.array(d) * h


def vers(theta, z):
    """Direction depuis le centre de la tête vers le point de peau (theta, z)."""
    return norme(autour(theta, z) - CENTRE)


def grille(n, m, boucle_n=False, boucle_m=False, k=0):
    F = []
    for i in range(n if boucle_n else n - 1):
        for j in range(m if boucle_m else m - 1):
            a, b = i, (i + 1) % n
            c, e = j, (j + 1) % m
            F.append((a * m + c, a * m + e, b * m + e, b * m + c))
    return np.array(F) + k


def dehors(Q, F, centre):
    """Oriente les faces vers l'extérieur."""
    n, a = normales_faces(Q, F)
    if ((Q[F].mean(1) - centre) * n * a[:, None]).sum() < 0:
        return F[:, ::-1]
    return F


def meche(points, rayons, aplati=.6, cotes=6, haut=(0, 0, 1), pointe=True):
    """Mèche pleine le long d'une courbe : section ovale, bout fermé."""
    p = np.asarray(points, float)
    n = len(p)
    t = norme(np.gradient(p, axis=0))
    up = np.asarray(haut, float)
    s = norme(np.cross(t, up))
    u = np.cross(s, t)
    b = np.arange(cotes) * 2 * np.pi / cotes
    Q = np.vstack([p[i] + r * (np.cos(b)[:, None] * s[i] + aplati * np.sin(b)[:, None] * u[i]) for i, r in enumerate(rayons)])
    F = grille(n, cotes, boucle_m=True)
    Q = np.vstack([Q, p[-1] + t[-1] * rayons[-1] * .8])
    k, e = (n - 1) * cotes, len(Q) - 1
    F = np.vstack([F, [(k + j, k + (j + 1) % cotes, e, e) for j in range(cotes)]])
    v = np.r_[np.repeat(np.linspace(0, 1, n), cotes), 1]
    w = np.r_[np.tile(np.sin(b), n), 0]
    F = dehors(Q, F, p.mean(0)) if n < 3 else F
    c = np.cross(Q[F[0, 1]] - Q[F[0, 0]], Q[F[0, 2]] - Q[F[0, 0]]) @ (Q[F[0]].mean(0) - p[0])
    x = np.r_[np.tile(np.cos(b), n), 0]
    k = np.r_[np.tile(b == 0, n), 1]
    return Q, (F if c > 0 else F[:, ::-1]), np.stack([v, w, x, k], -1)
