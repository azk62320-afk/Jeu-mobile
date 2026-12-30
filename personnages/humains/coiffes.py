"""Coiffures et barbes de l'équipe, dessinées en cm sur la tête neutre."""
from tetes import *


def poils(base, clair, force=.14, fibre=None):
    """Peinture des cheveux. « mv » : (avancée le long de la mèche, creux/bosse -1..1, travers -1..1, ligne de découpe).
    fibre(C, mv) renvoie la coordonnée en travers des cheveux (en cm) : les fils sont tracés le long."""
    b, c = hexa(base), hexa(clair)

    def f(d):
        t = lumiere(d, .8)
        C, mv = d['C'], d['mv']
        t = t + force * mv[:, 1] + .04 * bruit(C, .55, 5)
        if fibre:
            x = fibre(C, mv)
            z = mv[:, 0] * 2.2
            fil = lambda f, g: bruit(np.stack([x * f, z, 0 * x], -1), 1., g)
            t = t + .075 * fil(3.5, 1) + .075 * fil(9., 2) + .05 * fil(17., 3)
        t = np.clip(t, 0, 1)
        return rampe(t, (0, b * .30), (.42, b), (.72, mix(b, c, .6)), (1, c))
    return f


def piece(nom, morceaux, pose, peintre, echelle=1., **k):
    Q, F = souder([(q, f) for q, f, _ in morceaux])
    mv = np.vstack([m for _, _, m in morceaux])
    if mv.shape[1] == 2:
        mv = np.hstack([mv, np.zeros_like(mv)])
    il = np.concatenate([np.full(len(f), i) for i, (_, f, _) in enumerate(morceaux)])
    return Piece(nom, pose(Q), F, Q, peintre, il, echelle, mv=mv, couture=mv[:, 3] > .5, plan=.008, seuil=.4, **k)


def tresses(pose, base='#1b1417', clair='#5a4644', anneau='#e0a13a'):
    """Tresses plaquées du front vers l'arrière, réunies en catogan, avec anneaux dorés."""
    noeud = np.array([0, 3.2, 88.6])
    dn = norme(noeud - CENTRE)
    M, G = [], []
    dep = [(0, 88.9), (15, 88.9), (30, 88.6), (43, 87.7), (56, 86.3), (72, 85.2)]
    dep = [(s * a, z, abs(a)) for a, z in dep for s in ((1,) if a == 0 else (1, -1))]
    for k, (a, z, aa) in enumerate(dep):
        d0 = vers(a, z)
        om = np.arccos(np.clip(d0 @ dn, -1, 1))
        n = 21
        pts, nor = [], []
        for j in range(n):
            e = j / (n - 1) * .97
            # chaque tresse part droit vers l'arrière puis rejoint le nœud
            d = norme((np.sin((1 - e) * om) * d0 + np.sin(e * om) * dn) / np.sin(om) + np.array([np.sign(a) * .16 * np.sin(np.pi * e) * (aa > 0), 0, .05 * np.sin(np.pi * e)]))
            pts.append(crane(d, .34 if j else -.1))
            nor.append(d)
        x = np.linspace(0, 1, n)
        r = np.interp(x, [0, .06, .5, 1], [.45, .92, 1.02, .62]) * (1 + .11 * np.cos(np.arange(n) * np.pi))
        q, f, w = meche(pts, r, .72, 6, haut=(0, .15, 1))
        w[:, 1] = np.r_[np.repeat(np.cos(np.arange(n) * np.pi), 6), 0] * .8
        M.append((q, f, w))
    g = np.random.default_rng(5)
    for k in range(8):                                          # le catogan
        b = 2 * np.pi * k / 8
        p0 = noeud + [np.cos(b) * .9, -.2, np.sin(b) * .9]
        n = 13
        L = g.uniform(7.5, 9.5)
        pts = np.array([p0 + np.array([np.cos(b) * (.35 + 1.5 * e), 2.7 * np.sin(e * 2.3) + .3, np.sin(b) * .5 * (1 - e) - L * e ** 1.5]) for e in np.linspace(0, 1, n)])
        r = np.interp(np.linspace(0, 1, n), [0, .15, .8, 1], [.6, .95, .9, .45]) * (1 + .11 * np.cos(np.arange(n) * np.pi))
        q, f, w = meche(pts, r, .9, 6, haut=(0, 1, .3))
        w[:, 1] = np.r_[np.repeat(np.cos(np.arange(n) * np.pi), 6), 0] * .8
        M.append((q, f, w))
        if k % 2 == 0:
            G.append(bague(pts[9], pts[10] - pts[8], 1.12, .8))
    G.append(bague(noeud + [0, .35, 0], np.array([0, 1, -.1]), 1.9, 1.2))
    cou = hexa(anneau)
    nb = sum(len(q) for q, _, _ in M)
    f1 = poils(base, clair, .10)

    def f0(d):                                                   # torsades en chevrons
        c, mv = f1(d), d['mv']
        ph = mv[:, 0] * np.pi * 20 + np.abs(mv[:, 2]) * 2.4
        k = .5 + .5 * np.sin(ph) + .25 * bruit(d['C'] * [1, 1, 1], 7., 4)
        return c * (.62 + .60 * k)[:, None]

    def f(d):
        c = f0(d)
        t = np.clip(lumiere(d) + .1, 0, 1)
        return mix(c, rampe(t, (0, cou * .3), (.45, cou * .85), (.75, mix(cou, np.array([1, .9, .6]), .45)), (1, '#fff3cf')), pas(d['or_'], .4, .6))
    p = piece('Cheveux', M + G, pose, f, .7)
    p.attrs['or_'] = (np.arange(len(p.V)) >= nb).astype(float)
    return p


def bague(c, axe, r, h, n=10, ep=.22):
    """Petit anneau."""
    axe = norme(np.asarray(axe, float))
    e1 = norme(np.cross(axe, [.3, .2, 1]))
    e2 = np.cross(axe, e1)
    Q = np.array([c + (np.cos(b) * e1 + np.sin(b) * e2) * (r + q) + axe * z for b in np.arange(n) * 2 * np.pi / n for q, z in ((-.25, -h / 2), (ep * .6, -h / 2), (ep, 0), (ep * .6, h / 2), (-.25, h / 2))])
    return Q, dehors(Q, grille(n, 5, boucle_n=True), np.asarray(c)), np.stack([np.zeros(len(Q))] * 3 + [np.arange(len(Q)) < 5], -1).astype(float)


def barbe(pose, base='#a5572a', clair='#e9a45e', gris='#d8cfc6'):
    """Barbe sculptée d'une oreille à l'autre, en grosses mèches, plus une moustache en deux morceaux."""
    th = np.linspace(-84, 84, 49)
    haut = lambda a: np.interp(abs(a), [0, 9, 16, 22, 34, 55, 72, 84], [73.35, 73.35, 73.9, 75.6, 75.2, 76.2, 79.0, 81.2])
    m = 9
    Q, W = [], []
    for i, a in enumerate(th):
        z1 = haut(a)
        z0 = np.interp(abs(a), [0, 30, 60, 84], [70.6, 70.4, 71.0, 76.0])
        lon = np.interp(abs(a), [0, 18, 40, 65, 84], [4.6, 3.9, 2.5, 1.2, .3])
        ep = np.interp(abs(a), [0, 25, 55, 84], [1.7, 1.6, 1.15, .45])
        onde = [0, .75, 1, .8][i % 4] * (1 if i % 8 < 4 else .75)   # une mèche tous les quatre pas
        for j in range(m):
            v = j / (m - 1)
            if v <= .5:
                q = v / .5
                p = autour(a, z1 + (z0 - z1) * q)
                n = norme(np.array([np.sin(np.radians(a)), -np.cos(np.radians(a)), -.15]))
                h = ep * np.sin(min(q * 1.9 + .06, 1.571)) * (1 + .26 * (onde - .55)) + (.02 if j else -.25)
                p = p + n * h
                base_p = p.copy()
            else:
                q = (v - .5) / .5
                p = base_p + np.array([-base_p[0] * .30, .9 * q * q - .2 * q, -lon * (1 + .30 * (onde - .6))]) * q
                if j == m - 1:
                    p = p * [.9, 1, 1] + np.array([0, 1.5, .25])
            Q.append(p)
            W.append((v, onde * 2 - 1, 0, 0))
    Q = np.array(Q)
    F = dehors(Q, grille(len(th), m), np.array([0, -6, 74.]))
    M = [(Q, F, np.array(W))]
    for s in (1, -1):
        pts = np.array([sur_visage(s * x, z, h) for x, z, h in ((.1, 76.75, .35), (.9, 76.75, .55), (1.9, 76.35, .55), (2.9, 75.5, .45), (3.6, 74.6, .5))])
        pts[-1] += [s * .5, -.25, .25]
        M.append(meche(courbe(pts, 3), np.interp(np.linspace(0, 1, 13), [0, .2, .5, .8, 1], [.45, .82, .78, .52, .16]), .62, 8, haut=(0, -1, .2)))
    f0 = poils(base, clair, .13, lambda C, mv: np.degrees(np.arctan2(C[:, 0], -(C[:, 1] + 5))) * .13 + .25 * bruit(C, .6, 9))
    G = hexa(gris)

    def f(d):
        c = f0(d)
        X = np.abs(d['C'][:, 0])
        g = pas(1.5 - X + .5 * bruit(d['C'], .8, 2), -.15, .25) * (d['C'][:, 2] < 73.2)      # mèche grise au menton
        l = c.mean(-1, keepdims=True)
        return mix(c, G * (l * 1.25 + .12), .85 * g)
    return piece('Barbe', M, pose, f, .9)


def chignon(pose, base='#1a1216', clair='#4d3a42'):
    """Cheveux tirés vers un gros chignon haut, avec une mèche libre sur le côté."""
    nœud = np.array([0, .6, 92.6])
    bord = courbe([(0, 88.7), (22, 88.55), (38, 88.0), (50, 86.8), (64, 86.2), (90, 85.4), (120, 83.6), (150, 82.4), (180, 82.0)], 5)
    bord = np.vstack([bord, [(360 - a, z) for a, z in bord[::-1][1:-1]]])
    s = np.r_[0, np.cumsum(np.hypot(np.diff(bord[:, 0]) * .13, np.diff(bord[:, 1])))]
    n, m = 72, 9
    q = np.linspace(0, s[-1], n, endpoint=False)
    A, Z = np.interp(q, s, bord[:, 0]), np.interp(q, s, bord[:, 1])
    dn = norme(nœud - CENTRE)
    g = np.random.default_rng(4)
    prof = np.array([0, .55, .9, .45])[np.arange(n) % 4] * g.uniform(.6, 1.2, n)
    Q, W = [], []
    for i in range(n):
        d0 = vers(A[i], Z[i])
        for j in range(m):
            v = j / (m - 1)
            e = v * .93
            om = np.arccos(np.clip(d0 @ dn, -1, 1))
            d = (np.sin((1 - e) * om) * d0 + np.sin(e * om) * dn) / np.sin(om)
            avant = max(0, np.cos(np.radians(A[i])))
            h = -.10 + (1.05 + 1.0 * avant) * np.sin(min(1, v * 1.75) * np.pi / 2) * (1 - .35 * v) + .34 * prof[i] * np.sin(np.pi * min(1, v * 1.1 + .08))
            Q.append(crane(d, h))
            W.append((v, prof[i] * 2 - 1, 0, i == n // 2))
    Q = np.array(Q)
    M = [(Q, dehors(Q, grille(n, m, boucle_n=True), CENTRE), np.array(W))]
    # le chignon : boule enroulée
    n2, m2 = 20, 10
    B2, W2 = [], []
    ax = norme(np.array([0, .55, .83]))
    e1 = np.array([1., 0, 0])
    e2 = np.cross(ax, e1)
    for i in range(n2):
        for j in range(m2):
            a = 2 * np.pi * i / n2 + j * .28
            ph = np.pi * (.06 + .88 * j / (m2 - 1))
            r = 3.5 * (1 + .075 * np.cos(i * np.pi))
            B2.append(nœud + ax * 2.0 + (np.cos(a) * e1 + np.sin(a) * e2) * r * np.sin(ph) - ax * r * .85 * np.cos(ph))
            W2.append((j / m2, np.cos(i * np.pi), 1, i == 0))
    B2 = np.array(B2)
    k = len(B2)
    F2 = grille(n2, m2, boucle_n=True)
    B2 = np.vstack([B2, nœud + ax * (2.0 + 3.0)])
    W2.append((1, 0, 1, 1))
    F2 = np.vstack([F2, [((i + 1) % n2 * m2 + m2 - 1, i * m2 + m2 - 1, k, k) for i in range(n2)]])
    F2 = dehors(B2, F2, nœud + ax * 2.0)
    M.append((B2, F2, np.array(W2)))
    # mèche libre qui encadre le visage
    for a, z, pts, r in ((26, 88.9, [(1.6, -1.5, .3), (3.4, -1.6, -1.9), (4.2, -.8, -5.0), (4.0, .1, -8.0), (3.1, .6, -10.6)], .95), (40, 88.4, [(1.2, -1.0, .1), (2.6, -.6, -2.0), (3.0, .4, -4.8), (2.5, 1.0, -7.4)], .62)):
        p0 = autour(a, z, .1)
        p = courbe(np.vstack([autour(a - 4, z + 3.0, -.2), autour(a, z + .9, .9)] + [p0 + np.array(x) for x in pts]), 3)
        x = np.linspace(0, 1, len(p))
        M.append(meche(p, r * np.interp(x, [0, .12, .3, .65, 1], [.35, .8, 1, .85, .08]), .38, 6, haut=(-.35, -1, .3)))
    e1 = norme(np.cross(dn, [1, 0, 0]))
    e2 = np.cross(dn, e1)

    def fibre(C, mv):                                            # les fils convergent vers le chignon
        q = C - CENTRE
        x = np.arctan2(q @ e1, q @ e2) * 7
        q = C - (nœud + ax * 2)
        y = np.arctan2(q @ np.array([1., 0, 0]), q @ np.cross(ax, [1., 0, 0])) * 3 + (q @ ax) * .9
        return np.where(mv[:, 2] > .99, y, x)
    return piece('Cheveux', M, pose, poils(base, clair, .14, fibre), .8)


def bonnet(pose, couleur='#1c2944', revers='#273a60'):
    """Bonnet de marin court à gros revers côtelé, porté haut."""
    n = 48
    M = []
    incl = lambda a: 87.0 - 2.2 * (1 - np.cos(np.radians(a))) / 2 * 1.6
    prof = [(0, .55), (0, 1.25), (.9, 1.45), (2.3, 1.45), (2.9, 1.15), (2.95, .75)]
    A = np.linspace(0, 360, n, endpoint=False)
    Q, W = [], []
    for i, a in enumerate(A):
        c = .10 * (1 if i % 2 else -1)
        b = np.array([np.sin(np.radians(a)), -np.cos(np.radians(a)), 0])
        for j, (dz, h) in enumerate(prof):
            z = incl(a) + dz
            p = autour(a, min(z, 88.6))
            p = np.array([p[0], p[1], z]) + b * (h + (c if 0 < j < 5 else 0))
            Q.append(p)
            W.append((0, np.cos(i * np.pi), 0, i == n // 2))
    Q = np.array(Q)
    M.append((Q, dehors(Q, grille(n, len(prof), boucle_n=True), np.array([0, -6, 88.])), np.array(W, float)))
    k = len(prof)
    haut = Q.reshape(n, k, 3)[:, -1]
    c = haut.mean(0)
    sommet = 95.3
    Q2, W2 = [], []
    for i in range(n):
        for j, (f, dz) in enumerate(((.99, -.08), (.97, .34), (.89, .64), (.72, .86), (.46, .97), (.2, 1.))):
            r = 1 + .012 * (1 if i % 2 else -1) * (j < 5)
            q = c + (haut[i] - c) * [f * r, f * r, 1] + [0, .25 * j, 0]
            q[2] = haut[i][2] + (sommet - haut[i][2]) * dz
            Q2.append(q)
            W2.append((1, np.cos(i * np.pi), 0, i == n // 2))
    Q2.append(np.array([c[0], c[1] + 1.4, sommet + .02]))
    W2.append((1, 0, 0, 1))
    F2 = np.vstack([grille(n, 6, boucle_n=True), [((i + 1) % n * 6 + 5, i * 6 + 5, n * 6, n * 6) for i in range(n)]])
    M.append((np.array(Q2), dehors(np.array(Q2), F2, c), np.array(W2, float)))

    def f(d):
        t = lumiere(d)
        v = d['mv']
        c0 = np.where(v[:, :1] < .5, hexa(revers), hexa(couleur))
        t = np.clip(t + .09 * v[:, 1] * np.where(v[:, 0] < .5, 1, .6), 0, 1)
        k = np.stack([np.interp(t, [0, .5, .78, 1], [.35, 1, 1, 1])] * 3, -1)
        return mix(c0 * k, np.array([.80, .88, 1]), .30 * pas(t, .55, 1.05))
    return piece('Bonnet', M, pose, f, .8)
