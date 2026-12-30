"""Les trois tenues."""
from corps import *
from chaussures import chaussure, cuir

ENCOLURE = lambda c: c[:, 2] - .35 * (c[:, 1] + 3)               # plan incliné du col : plus bas devant


def haut(manche, bas, col=65.8, sans_bras=False):
    """Zone d'un haut : longueur de manche (0 épaule, 1 coude, 2 poignet), bas et col en cm."""
    def f(c, G):
        b = BRAS[G].mean(1) > .5
        t, _ = bras(c)
        ok = (ENCOLURE(c) < col) & (JAMBE[G].mean(1) < .62) & (c[:, 2] > bas)
        return ok & (~b if sans_bras else ~b | (t < manche))
    return f


def pantalon(bas, taille=20., bavette=False):
    def f(c, G):
        t, _ = jambe(c)
        X, Y, Z = np.abs(c[:, 0]), c[:, 1], c[:, 2]
        top = np.full(len(c), taille)
        if bavette:                                               # salopette : plastron devant, dos remonté
            top = np.where(Y < -3, 23 + 22 * pas(11.8 - X, 0, 2.2), 24 + 11 * pas(11 - X, 0, 7))
        return (BRAS[G].mean(1) < .5) & (Z < top) & ((t < bas) | (Z > -10))
    return f


def bas_pantalon(V, souliers, ampleur=1., bas='elastique', sur=(), bavette=False):
    """Pantalon ajusté sur les chaussures : l'ourlet est centré sur la tige ; plis seulement là où le tissu casse."""
    so = souliers[0]
    ge, ch = B.articulation(V, 'lowerleg01.L', 'head') * 100, B.articulation(V, 'foot.L', 'head') * 100
    zo = so.haut + (4.6 if bas == 'elastique' else .2)              # hauteur de l'ourlet
    fin = 1 + (ge[2] - zo) / (ge[2] - ch[2])
    v = Vetement(V, pantalon(fin + .03, bavette=bavette), 1, 6)
    v.adoucir(10)
    t, a = jambe(v.C)
    X, Y, Z = np.abs(v.C[:, 0]), v.C[:, 1], v.C[:, 2]
    s = np.sign(v.C[:, 0])
    v.gonfler(ampleur * (.55 + 1.0 * pas(t, .15, .9) + .75 * pas(t, .9, 1.45)) * np.where(Z > 8, .5, 1))
    v.lisser(12, .5, pas(Z, -20, -8) * (1 - pas(Z, 12, 18)))
    # l'entrejambe descend et se referme
    v.V[:, 2] -= 5.6 * np.exp(-(X / 3.2) ** 2) * pas(Z, -9, -1) * (1 - pas(Z, 4.5, 8)) * (1 - .55 * pas(np.abs(Y + 3), 3, 9))
    v.lisser(5, .5, pas(Z, -20, -8) * (1 - pas(Z, 12, 18)))
    dans = (Z < 3) & (X > .3)
    v.V[:, 0] = np.where(dans & (v.V[:, 0] * s < .12), .12 * s, v.V[:, 0])
    v.gonfler(.7 * pas(Z, -16, -6) * (1 - pas(Z, 8, 16)) * pas(X, 5, 10))     # galbe des hanches perdu au lissage
    # casses : creux du genou (derrière), tassement au-dessus de la cheville
    pi = np.pi
    L = [(.93, pi, .07, .055, 1.9, .85), (1.02, pi, -.02, .055, 2.0, 1.0), (1.11, pi, -.10, .055, 1.8, .75), (.90, .2, -.05, .05, .9, .45),
         (fin - .115, -.7, .035, .042, 2.3, .95), (fin - .205, 1.6, -.035, .045, 2.1, .8), (fin - .31, -1.2, .05, .05, 1.7, .5)]
    v.gonfler(ampleur * plis((t, a * s), L) * (Z < 8))
    v.lisser(3, .5, np.exp(-((t - 1) / .10) ** 2))
    F4 = ((13, 6.5), (11.5, -1.5))
    for x1, z1 in F4:                                            # deux plis rayonnants devant
        d = poly_sd(X, Z, [(1.0, .5), (x1, z1)], False)
        v.gonfler(.42 * np.exp(-(d / 1.0) ** 2) * (1 - pas(X, 6, 12)) * (Y < 0))

    def ombres(d):
        C = d['C']
        tj, aj = jambe(C)
        Z, x = C[:, 2], np.abs(C[:, 0])
        o = relief((tj, aj * np.sign(C[:, 0])), L) * (Z < 8)
        for x1, z1 in F4:
            u = norme(np.array([x1 - 1.0, z1 - .5]))
            h = (x - 1.0) * -u[1] + (Z - .5) * u[0]                # au-dessus > 0
            o = o + (C[:, 1] < 0) * (.07 * np.exp(-((h - .5) / .55) ** 2) - .17 * np.exp(-((h + .6) / .6) ** 2)) * (1 - pas(x, 5, 11)) * pas(x, .8, 2.5) * (np.abs(Z) < 12)
        return np.where(d['cote'] > .5, 0, o)
    v.ombres = ombres
    if sur:
        v.par_dessus(*sur, jeu=.25 if not bavette else .45)
    if not bavette:
        v.niveler(v.bord(np.array([0, -3, 20.])), (0, .12, 1))
    for q, p in zip((1, -1), souliers):
        l = v.bord(np.array([q * 19, -2, -72]))
        c = p.axe(zo)
        if bas == 'elastique':                                    # bord-côte qui rentre dans la basket
            v.anneau(l, c, p.dir, p.rx * .98, p.ry * .98, 6.)
            v.bande(v.bord(np.array([q * 19, -2, -72])), [(.1, .20), (.5, .10), (1.6, -.02), (2.6, -.02), (2.8, -.55), (4.2, -.78), (5.6 + p.creux, -.92), (8.2 + p.creux, -1.0)], axe=-p.dir)
        else:                                                     # revers posé sur la bottine
            v.anneau(l, c, p.dir, p.rx + 1.15, p.ry + 1.15, 7.)
            v.bande(v.bord(np.array([q * 19, -2, -72])), [(.45, .15), (.55, .55), (.1, .85), (-3.2, 1.05), (-3.7, .8), (-3.6, .1)], axe=-p.dir, nom='col')
    return v


def dessin_pantalon(bande=None, poche=True, revers=None, salopette=False, chaussette='#e6e3de'):
    def f(d, col, t):
        C = d['C']
        tj, a = jambe(C)
        X, Y, Z = np.abs(C[:, 0]), C[:, 1], C[:, 2]
        corps_ = (d['cote'] < .5) & (d['col'] < .5) & (d['cote2'] < .5) & (d['ourlet'] < .5)
        cote_ext = np.abs(a + np.pi / 2)                           # couture extérieure
        k = corps_ * (Z < 14)
        if bande:
            col = mix(col, hexa(bande) * (.45 + .65 * t)[:, None], k * (1 - pas(cote_ext, .20, .235)))
            col = np.where(k[:, None] > 0, couture(col, np.abs(cote_ext - .22) * 7, .13), col)
        else:
            col = np.where(k[:, None] > 0, couture(col, cote_ext * 8, .13), col)
        if poche:
            pd = poly_sd(X, Z, [(9.2, 14.5), (14.8, 6.5)], False)
            col = np.where(((Y < 1) & corps_)[:, None], couture(col, pd, .16, .35, .16), col)
        col = np.where(((Y < 0) & (Z > -4) & (Z < 17) & (X < 3) & corps_)[:, None], couture(col, X, .12), col)
        if salopette:                                             # ceinture cousue et surpiqûres claires
            fil = hexa('#e0a35c')
            for q, w in ((np.abs(Z - 20.4), .10), (np.abs(Z - 16.6), .10), (np.where((Y < 1) & (Z < 16), np.abs(poly_sd(X, Z, [(9.2, 14.5), (14.8, 6.5)], False) - .7), 9), .09), (np.where(Z < 14, np.abs(cote_ext * 8 - .7), 9), .09)):
                col = np.where(corps_[:, None], mix(col, fil * (.35 + .75 * t)[:, None], .75 * (1 - pas(q, w * .6, w * 1.3)) * (.5 + .5 * np.sign(np.sin((X * 1.3 + Z * 1.1 + Y) * 6)))), col)
            col = np.where((corps_ & (np.abs(Z - 18.5) < 2.6))[:, None], couture(col, np.minimum(np.abs(Z - 20.9), np.abs(Z - 16.1)), .13, .5, .1), col)
        chau = hexa(chaussette)
        ct = np.where((d['cv'] > .5)[:, None], rampe(t, (0, chau * [.42, .38, .48]), (.5, chau), (1, mix(chau, np.ones(3), .3))), col)
        out = np.where((d['cote'] > .5)[:, None], cotes(ct, d['cu'], .75, .20), col)
        if revers:
            r = hexa(revers)
            rv = rampe(t, (0, r * [.32, .30, .40]), (.5, r), (1, mix(r, np.ones(3), .25)))
            rv = couture(rv, np.abs(d['cv'] - .80) * 6, .12, .6, .1)
            out = np.where((d['col'] > .5)[:, None], rv, out)
        out = np.where((d['ourlet'] > .5)[:, None], col * .72, out)
        ce = d['cote2'] > .5                                      # ceinture de cuir et boucle
        cuir_ = rampe(t, (0, '#1d1114'), (.45, '#5a3626'), (.8, '#85573a'), (1, '#c79a70'))
        cuir_ = couture(cuir_, np.abs(np.abs(d['cv'] - .5) - .2) * 6, .12, .6, .2)
        bo = np.maximum(X - 2.3, (np.abs(d['cv'] - .5) - .26) * 7)
        met = rampe(np.clip(t + .12, 0, 1), (0, '#5b5f70'), (.6, '#d3d8e2'), (1, '#ffffff'))
        cuir_ = np.where((ce & (C[:, 1] < 0) & (bo < 0) & (bo > -.75))[:, None], met, cuir_)
        return np.where(ce[:, None], cuir_, out)
    return f


def plis_manche(fin, H=1., coude=True):
    L = [(fin - .10, 2.4, .03, .05, 2.3, .85 * H), (fin - .20, -.5, -.03, .05, 2.1, .7 * H), (fin - .31, 1.8, .04, .055, 1.6, .45 * H), (.17, 1.3, .10, .06, 1.2, .5 * H)]
    if coude:
        L += [(.90, 0., .07, .055, 1.8, .75 * H), (1.0, 0., -.01, .055, 2.0, .95 * H), (1.10, 0., -.09, .055, 1.8, .7 * H)]
    return L


def ombres_bras(L):
    return lambda d: np.where((d['cote'] > .5) | (d['bras'] < .5), 0, relief(bras(d['C']), L))


# ====================== MALIK ======================
def malik(V):
    P = []
    # maillot à manches longues
    m = Vetement(V, haut(1.80, 14, 66.6), 1, 5).adoucir()
    t, a = bras(m.C)
    b = m.W @ part_vec(BRAS_OS) > .5
    m.gonfler(np.where(b, .55 + .5 * pas(t, .2, .9) + .25 * np.sin(np.pi * np.clip(t - 1, 0, 1)), .5))
    m.lisser(3, .5, b * (1 - pas(t, 1.6, 1.78)))
    L = plis_manche(1.80, 1.)
    m.gonfler(np.where(b, plis((t, a), L) - .12, 0))
    m.at['bras'] = b.astype(float)
    for s in (1, -1):
        m.niveler(m.bord(np.array([s * 50, -18, 28])))
    for s in (1, -1):
        m.bande(m.bord(np.array([s * 50, -18, 28])), [(.05, .28), (.7, .38), (3.0, .22), (3.4, .0), (3.3, -.5)])
    m.bande(m.bord(np.array([0, -3, 66.])), [(.1, .05), (.6, .22), (1.7, .12), (1.8, -.35)], axe=[0, -.3, 1])
    P.append(m.piece('Maillot', tissu('#3b3e49', '#8b909e', '#14131b', ombres=ombres_bras(L), dessin=lambda d, col, t: np.where((d['cote'] > .5)[:, None], cotes(col, d['cu'], .6), couture(col, np.abs(bras(d['C'])[0] - .06) * 25 + 90 * (np.abs(d['C'][:, 0]) < 14), .14)))))
    # doudoune sans manches
    v = Vetement(V, haut(0, 13.5, 67.3, True), 1, 7).adoucir(10)
    Z, X, Y = v.C[:, 2].copy(), np.abs(v.C[:, 0]), v.C[:, 1]
    v.gonfler(1.5 + .5 * pas(45 - Z, 0, 20) - .35 * pas(X, 14, 18) - .5 * pas(Z, 58, 66))
    v.lisser(8, .5, pas(X, 0, 1) * (Z < 58) * (Z > 16))
    pas_h = 6.6
    ph = (Z - 14.5 - .05 * (Y + 3) ** 2 * .1) / pas_h
    bourre = np.abs(np.sin(np.pi * ph)) ** .55
    v.gonfler((1.25 * bourre - .35) * (1 - .55 * pas(X, 15, 19)) * (1 - pas(Z, 60, 65)))
    g = np.random.default_rng(8)
    fr = bruit(np.stack([v.C[:, 0] * .42, v.C[:, 1] * .42, np.floor(ph) * 3.1], -1), 1., 4)
    v.gonfler(.34 * fr * bourre)
    v.C[:, 2] = Z
    v.at['ph'] = ph
    v.par_dessus(m, jeu=.7)
    v.lisser(2)
    v.niveler(v.bord(np.array([0, -3, 13.])), (0, .10, 1))
    v.lisser(10, .5, 1 - pas(Z, 16, 20))
    v.niveler(v.bord(np.array([0, -3, 64.])))
    for s in (1, -1):                                             # emmanchures bordées d'un boudin
        l = v.bord(np.array([s * 18, -2, 50]))
        v.niveler(l, None, .55, 3.)
        v.lisser_bord(l, 40)
        v.bande(l, [(.05, .35), (.45, .85), (1.15, .95), (1.65, .45), (1.6, -.35), (.4, -1.1)], axe=[s, 0, -.25], nom='cote2')
    v.bande(v.bord(np.array([0, -3, 13.])), [(.1, .25), (.6, .55), (3.2, .35), (3.8, -.1), (3.4, -.9)])
    v.bande(v.bord(np.array([0, -3, 64.])), [(.5, .75), (1.7, 1.15), (3.3, 1.35), (4.7, 1.15), (5.4, .55), (5.2, -.35), (3.4, -.55), (.8, -.6)], axe=[0, -.25, 1], nom='col')
    ORANGE, DOUBL = '#e8762a', '#3b2f3a'

    def dess(d, col, t):
        C = d['C']
        X, Y, Z = np.abs(C[:, 0]), C[:, 1], C[:, 2]
        co, cv = d['col'] > .5, d['cv']
        q = np.abs(d['ph'] - np.round(d['ph'])) * 6.6
        corps_ = (d['cote'] < .5) & ~co & (d['ourlet'] < .5) & (d['cote2'] < .5)
        col = np.where((corps_ & (Z < 63))[:, None], couture(col, q, .20, .42, .20), col)
        ch = hexa('#343743')
        bordure = rampe(t, (0, ch * .35), (.5, ch), (1, '#7d8292'))
        col = np.where((d['cote2'] > .5)[:, None], bordure, col)
        col = np.where((d['cote'] > .5)[:, None], cotes(rampe(t, (0, ch * .35), (.45, ch), (1, '#8d93a2')), d['cu'], .8, .25), col)
        inter = co & (cv > .62)
        col = np.where(inter[:, None], rampe(t, (0, '#1c1520'), (.5, DOUBL), (1, '#7a6470')), col)
        col = np.where((d['ourlet'] > .5)[:, None], rampe(t, (0, '#1c1520'), (.5, DOUBL), (1, '#7a6470')), col)
        # fermeture éclair
        dev = (Y < -4) & (d['ourlet'] < .5) & ~inter
        ruban_ = dev & (X < 1.05)
        col = np.where(ruban_[:, None], rampe(t, (0, '#15141c'), (.6, '#33343f'), (1, '#6b6e7c')), col)
        zz = Z + 0
        dent = .5 + .5 * np.sign(np.sin(zz / .42 * 2 * np.pi) * np.sign(C[:, 0] + 1e-6))
        met = rampe(np.clip(t + .15, 0, 1), (0, '#5b5f70'), (.6, '#c9ced9'), (1, '#ffffff'))
        col = np.where((dev & (X < .42))[:, None], met * (.35 + .65 * dent)[:, None], col)
        return col
    P.append(v.piece('Doudoune', tissu(ORANGE, '#ffc27a', '#6a2416', trame=.015, dessin=dess), 1.15))
    S = Surface(v)
    M = []
    r = S.rayon((0, -60, 54.), (0, 1, 0))
    z0 = r[0]
    M.append((*S.ruban([z0 + [0, -.25, 0], z0 + [0, -.75, -1.2], z0 + [.1, -.9, -3.6]], [(0, -1, 0)] * 3, 1.3, .35), 0))
    P.append(accessoire('Tirette', S, M, lambda d: rampe(lumiere(d), (0, '#5b5f70'), (.6, '#d4d9e3'), (1, '#ffffff'))))
    # écusson
    M = [(*S.plaque((-9.5, -20, 47.5), (0.12, 1, 0), (0, 0, 1), 5.2, 5.2, .28, 7, 7, .25), 0)]

    def ecu(d):
        t = lumiere(d)
        x, y = d['pu'][:, 0], d['pu'][:, 1]
        c = np.tile(hexa('#26343f'), (len(t), 1))
        e = poly_sd(x, y, [(-.55, .1), (-.1, .1), (.05, .75), (.5, .75), (.25, .22), (.62, .22), (-.25, -.8), (.0, -.1), (-.45, -.1)])
        c = mix(c, hexa('#ffd35c'), pas(e, -.03, .03))
        c = mix(c, hexa('#ffd35c'), pas(np.maximum(np.abs(x), np.abs(y)), .86, .90))
        return c * (.45 + .75 * t)[:, None]
    P.append(accessoire('Ecusson', S, M, ecu, 1.6))
    # baskets, puis jogging ajusté dessus
    ch = cuir('#ece9e4', '#c9c7c6', '#e8762a', '#3b3e49', '#e8762a', '#3b3e49', '#f4f2ee', '#f3f1ec', '#d9702c', '#3b3e49', trame='#cfccc9')
    So = [chaussure(V, s, 'basse', ch, 1.03) for s in (1, -1)]
    p = bas_pantalon(V, So, 1.0)
    P.append(p.piece('Jogging', tissu('#3a4150', '#8793a8', '#14141d', ombres=p.ombres, dessin=dessin_pantalon('#e8762a'))))
    P += So
    P.append(mains(V, TEINT['malik'], 1.84))
    return P


# ====================== GASPARD ======================
def gaspard(V):
    P = []
    m = Vetement(V, haut(1.14, 15, 66.0), 1, 8).adoucir()
    t, a = bras(m.C)
    b = m.W @ part_vec(BRAS_OS) > .5
    Z = m.C[:, 2]
    m.gonfler(np.where(b, 1.1 + .6 * pas(t, .1, .8), .8))
    m.lisser(7, .5, (1 - pas(t, .95, 1.1)) * np.ones(len(Z)))
    L = plis_manche(1.10, 1.1, False)
    m.gonfler(np.where(b, plis((t, a), L) - .2, 0))
    m.at['bras'] = b.astype(float)
    m.niveler(m.bord(np.array([0, -3, 64.])))
    for s in (1, -1):
        m.niveler(m.bord(np.array([s * 38, -4, 37])))
    for s in (1, -1):                                             # manches retroussées
        m.bande(m.bord(np.array([s * 38, -4, 37])), [(.1, .75), (.8, 1.25), (3.2, 1.35), (4.1, .9), (4.0, .1), (2.2, -.5)])
    m.bande(m.bord(np.array([0, -3, 64.])), [(.4, .55), (1.4, 1.2), (2.7, 1.45), (3.8, 1.1), (4.2, .35), (3.8, -.35), (2.0, -.5)], axe=[0, -.3, 1], nom='col')

    def maille(d, col, t):
        C = d['C']
        co = (d['cote'] > .5) | (d['col'] > .5)
        # torsades sur le devant, jersey ailleurs
        tb, ab = bras(C)
        br = d['bras'] > .5
        u = np.where(br, ab * 5.2, np.degrees(np.arctan2(C[:, 0], -(C[:, 1] + 3))) * .27)
        z = np.where(br, tb * 26, C[:, 2])
        c2 = col * (1 - .16 * (.5 + .5 * np.cos(u / .95 * 2 * np.pi)) - .10 * (.5 + .5 * np.cos(z / .75 * 2 * np.pi + np.abs(np.sin(u / .95 * np.pi)) * 2.2)))[:, None]
        for x0 in (-6.4, 6.4):
            w = u - x0
            tor = (np.abs(w) < 1.7) & ~br & (C[:, 1] < 0)
            s1 = np.abs(w - 1.0 * np.sin(z * .62))
            s2 = np.abs(w + 1.0 * np.sin(z * .62))
            k = np.minimum(s1 + .35 * (np.cos(z * .62) > 0), s2 + .35 * (np.cos(z * .62) <= 0))
            c2 = np.where(tor[:, None], col * (.62 + .5 * np.clip(1.15 - k, 0, 1))[:, None], c2)
        return np.where(co[:, None], cotes(col, d['cu'], .95, .34), c2)
    P.append(m.piece('Pull', tissu('#d6c5a6', '#f6ead2', '#6d5248', trame=.02, ombres=ombres_bras(L), dessin=maille), 1.15))
    # bottines, puis salopette
    ch = cuir('#8a5733', '#6f4327', '#6f4327', '#7a4a2b', '#6f4327', '#a87446', '#d9b27a', '#3a3233', '#2b2628', '#c79a62', metal='#c9a24a', coutures='#e6c288', use=.5, embout='#7a4a2b')
    So = [chaussure(V, s, 'bottine', ch, 1.06) for s in (1, -1)]
    p = bas_pantalon(V, So, 1.25, 'revers', (m,), True)
    haut_ = p.bord(np.array([0, -4, 30.]))
    p.ourlet(haut_, .5, 1.2)
    DENIM = dict(clair='#7f94b5', sombre='#131722')
    P.append(p.piece('Salopette', tissu('#38475f', ombres=p.ombres, dessin=dessin_pantalon(None, revers='#8fa3bf', salopette=True), **DENIM)))
    S = Surface(m, p)
    M = []
    for s in (1, -1):                                             # bretelles : du plastron au milieu du dos
        pts, nor = [], []
        for f in np.linspace(4, 214, 60):
            r = np.radians(f)
            x = s * np.interp(f, [4, 40, 75, 115, 214], [7.4, 11.0, 14.2, 13.6, 2.6])
            d = np.array([0, -np.cos(r), np.sin(r)])
            q = S.rayon(np.array([x, -2.5, 40]) + d * 60, -d)
            if q:
                pts.append(q[0]); nor.append(q[1])
        pts, nor = lisser_ligne(np.array(pts), 6), norme(lisser_ligne(np.array(nor), 10))
        for i, q in enumerate(pts):                               # recolle la sangle sur le tissu
            r = S.rayon(q + nor[i] * 4, -nor[i])
            if r:
                pts[i] = r[0]
        pts = lisser_ligne(pts, 2) + nor * .12
        M.append((*S.ruban(pts, nor, 3.6, .55), 0))
        q, n = pts[1], nor[1]
        M.append((*S.plaque(q + [0, 0, -.6], (0, 1, 0), (0, 0, 1), 4.0, 3.4, 1.0, 6, 6, .2), 1))
    q = S.rayon((0, -60, 35.), (0, 1, 0))[0]
    M.append((*S.plaque(q, (0, 1, 0), (0, 0, 1), 11., 9., .55, 7, 7, .1), 2))

    def bret(d):
        t = lumiere(d)
        u, v, so = d['pu'][:, 0], d['pu'][:, 1], np.round(d['sorte'])
        den = tissu('#38475f', **DENIM)(d)
        fil = hexa('#e0a35c') * (.35 + .75 * t)[:, None]
        tiret = .5 + .5 * np.sign(np.sin(u * 7))
        c = np.where((so == 0)[:, None], mix(den, fil, .8 * (1 - pas(np.abs(np.abs(v) - .74), .035, .07)) * tiret), den)
        bord = np.maximum(np.abs(u) * 1., np.abs(v))
        k = (so == 2) * (1 - pas(np.abs(np.where(v > 0, np.maximum(bord, 0), bord) - .86), .012, .03)) * (.5 + .5 * np.sign(np.sin((u + v) * 40)))
        c = mix(c, fil, .8 * k)
        c = np.where((so == 2)[:, None], couture(c, np.abs(v - .55) * 4.5, .12, .5, .1), c)
        lai = rampe(np.clip(t + .1, 0, 1), (0, '#5a3413'), (.5, '#c9912f'), (.8, '#ffd877'), (1, '#fff6d0'))
        lai = lai * (1 - .45 * np.exp(-((np.hypot(u, v) - .45) / .08) ** 2))[:, None]
        return np.where((so == 1)[:, None], lai, c)
    P.append(accessoire('Bretelles', S, M, bret))
    P += So
    P.append(mains(V, TEINT['gaspard'], 1.10))
    return P


# ====================== INES ======================
def ines(V):
    P = []
    m = Vetement(V, haut(0, 16.5, 66.6, True), 1, 3).adoucir()
    m.gonfler(.22 - .75 * (1 - pas(m.C[:, 2], 19, 23)) - .55 * (1 - pas(m.C[:, 2], 25, 32)))
    m.niveler(m.bord(np.array([0, -5, 64.])))
    m.bande(m.bord(np.array([0, -5, 64.])), [(.1, .1), (.5, .3), (1.3, .2), (1.3, -.3)], axe=[0, -.3, 1])
    P.append(m.piece('Tshirt', tissu('#e9e4dc', '#ffffff', '#8a7a86', dessin=lambda d, col, t: np.where((d['cote'] > .5)[:, None], cotes(col * [.16, .22, .36], d['cu'], .5, .2), mix(col, hexa('#2b3a5c') * (.4 + .75 * t)[:, None], (1 - pas(np.abs((d['C'][:, 2] / 3.1) % 1 - .5), .15, .19)) * (d['C'][:, 2] < 58.8))))))
    # blouson court ouvert, au-dessus de la ceinture
    j0 = haut(1.80, 26.6, 67.0)
    ouv = lambda c: (c[:, 1] < -3) & (np.abs(c[:, 0]) < 3.4 + .055 * np.clip(c[:, 2] - 26, 0, 60))
    v = Vetement(V, lambda c, G: j0(c, G) & ~ouv(c), 1, 6).adoucir(26)
    t, a = bras(v.C)
    b = v.W @ part_vec(BRAS_OS) > .5
    X, Y, Z = np.abs(v.C[:, 0]), v.C[:, 1], v.C[:, 2]
    v.gonfler(np.where(b, 1.2 + 1.3 * pas(t, .05, .6) - 1.1 * pas(t, 1.55, 1.8), 1.7 + 1.0 * pas(45 - Z, 0, 18) - 1.1 * (1 - pas(Z, 27, 31))))
    v.lisser(8, .5, np.where(b, 1 - pas(t, 1.6, 1.8), pas(Z, 27, 32)))
    L = plis_manche(1.80, 1.25)
    v.gonfler(np.where(b, plis((t, a), L) - .25, 0))
    v.gonfler(np.where(b, 0, .8 * crete((Z - 32 - .7 * np.sin(X * .4)) / 2.2)))
    v.at['bras'] = b.astype(float)
    for s in (1, -1):
        v.niveler(v.bord(np.array([s * 50, -18, 28])))
        v.bande(v.bord(np.array([s * 50, -18, 28])), [(.05, .30), (.6, .55), (3.4, .35), (3.9, 0), (3.7, -.7)])
    l = max(contours(v.F), key=len)
    dedans = lambda C: (np.abs(C[:, 0]) < 8.2) & (C[:, 1] < -5) & (C[:, 2] > 28.4) & (ENCOLURE(C) < 65.8)
    bas_ = v.chaine(l, lambda C: C[:, 2] < 28.3)
    col_ = v.chaine(l, lambda C: ENCOLURE(C) > 65.2)
    dev = [q for q in (v.chaine(l, lambda C, s=s: dedans(C) & (C[:, 0] * s > 0)) for s in (1, -1)) if len(q) > 3]
    v.par_dessus(m, jeu=.5)
    v.niveler(bas_, (0, .1, 1))
    v.niveler(col_, None, 1., 3.)
    for q in dev:
        v.lisser_bord(q, 40, True)
    v.bande(bas_, [(.1, .15), (.45, .55), (1.75, .60), (2.1, .25), (1.8, -.6)], axe=[0, 0, -1], ouvert=True)
    v.bande(col_, [(.4, .5), (1.4, .8), (2.9, .9), (3.4, .45), (3.0, -.05), (.6, -.3)], axe=[0, -.15, 1], ouvert=True, nom='col')
    for q in dev:
        v.bande(q, [(.05, .28), (1.0, .28), (1.15, 0), (1.0, -.35), (-1.6, -.75)], ouvert=True, suivre=True, nom='cote2')

    def dess(d, col, t):
        C = d['C']
        X, Z = np.abs(C[:, 0]), C[:, 2]
        co = (d['cote'] > .5) | (d['col'] > .5)
        rib = rampe(t, (0, '#0f1c24'), (.45, '#23414a'), (.8, '#4d7f86'), (1, '#9ac9c6'))
        r = cotes(rib, d['cu'], .75, .28)
        q = d['cu'] * 0 + d['cv']
        raie = (np.abs(q - .42) < .055) | (np.abs(q - .60) < .055)
        r = np.where(raie[:, None], rampe(t, (0, '#6b2a1c'), (.5, '#ff9a5a'), (1, '#ffd9ae')), r)
        col = np.where(co[:, None], r, col)
        z = d['cote2'] > .5
        dent = .5 + .5 * np.sign(np.sin(d['cu'] / .55 * 2 * np.pi))
        met = rampe(np.clip(t + .15, 0, 1), (0, '#6b6256'), (.6, '#e3cf9f'), (1, '#fffbe8')) * (.40 + .60 * dent)[:, None]
        dou = rampe(t, (0, '#0f1c24'), (.5, '#23414a'), (1, '#6fa5a5'))
        return np.where(z[:, None], np.where((q > .62)[:, None], dou, met), np.where((~co)[:, None], couture(col, np.abs(bras(C)[0] - .04) * 25 + 90 * (X < 13.5), .15), col))
    P.append(v.piece('Bomber', tissu('#2f8f8c', '#a6f0dc', '#123243', trame=.015, ombres=ombres_bras(L), dessin=dess), 1.15))
    S = Surface(v)
    M = [(*S.plaque((s * 12.6, -20, 37.5), (-s * .35, 1, 0), (s * .35, 0, 1), 1.9, 8.2, .32, 4, 8), 0) for s in (1, -1)]
    P.append(accessoire('Poches', S, M, lambda d: rampe(lumiere(d), (0, '#0f1c24'), (.5, '#23414a'), (1, '#8fd0c8')) * (1 - .5 * np.exp(-(d['pu'][:, 0] / .22) ** 2) * (np.abs(d['pu'][:, 1]) < .86))[:, None]))
    # cargo
    ch = cuir('#2f8f8c', '#f2eee6', '#246e70', '#246e70', '#f2eee6', '#2f8f8c', '#f6f3ec', '#f5f2ea', '#e8713e', '#e9e4da', metal='#d8dce4', coutures='#f2eee6')
    So = [chaussure(V, s, 'haute', ch, 1.04) for s in (1, -1)]
    p = bas_pantalon(V, So, 1.1, sur=(m,))
    p.bande(p.bord(np.array([0, -3, 20.])), [(.05, .10), (.35, .45), (2.9, .45), (3.3, .10), (3.0, -.5)], nom='cote2')
    P.append(p.piece('Cargo', tissu('#a58358', '#d9bd8c', '#44302f', ombres=p.ombres, dessin=dessin_pantalon(None))))
    S2 = Surface(p)
    M = []
    for s in (1, -1):
        c = HA + (GE - HA) * .66
        c = B.articulation(V, f'upperleg01.{"L" if s > 0 else "R"}', 'head') * 100 * .34 + B.articulation(V, f'lowerleg01.{"L" if s > 0 else "R"}', 'head') * 100 * .66
        M.append((*S2.plaque(c, (-s, .12, 0), (0, 0, 1), 11.5, 13, .95, 7, 7, .06), 0))
        M.append((*S2.plaque(c + [0, 0, 5.2], (-s, .12, 0), (0, 0, 1), 12.6, 4.6, 1.5, 7, 4, .10), 1))

    def poche(d):
        c = tissu('#a58358', '#d9bd8c', '#44302f')(d)
        x, y, so = d['pu'][:, 0], d['pu'][:, 1], np.round(d['sorte'])
        c = couture(c, np.abs(np.maximum(np.abs(x) * 1.0, np.abs(y)) - .84) * 5, .22, .55)
        bt = so * (1 - pas(np.hypot(x * 6.3, (y + .15) * 2.3), .62, .74))
        return mix(c, rampe(lumiere(d), (0, '#2c1c1c'), (.6, '#6d4a3a'), (1, '#e0b58a')), bt)
    P.append(accessoire('Poches_cargo', S2, M, poche))
    P += So
    P.append(mains(V, TEINT['ines'], 1.84))
    return P


def lisser_ligne(p, n):
    for _ in range(n):
        p[1:-1] = p[1:-1] * .5 + (p[2:] + p[:-2]) * .25
    return p


BRAS_OS = ('shoulder', 'upperarm', 'lowerarm', 'wrist', 'finger', 'metacarpal')


def part_vec(debut):
    return np.array([float(n.startswith(debut)) for n in OS])


from visages import TEINTS as TEINT

TENUES = dict(malik=malik, gaspard=gaspard, ines=ines)


def tenue(nom, V):
    return TENUES[nom](V)
