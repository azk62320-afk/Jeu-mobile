"""Les visages de l'équipe : forme, teint, regard, pilosité. Chaque fonction renvoie les pièces de la tête."""
from tetes import *
from coiffes import *
from mimiques import *

U = 'expression/units/caucasian/'
FORMES = {
    # sec, nez busqué, mâchoire nette
    'malik': dict(sex='male', muscle=1.0, weight=.5, ideal=.9, formes={
        'head/head-rectangular': .22, 'head/head-oval': .15, 'head/head-fat-decr': .30, 'head/head-back-scale-depth-decr': .35,
        'chin/chin-bones-incr': .40, 'chin/chin-width-incr': .15, 'chin/chin-prominent-incr': .5, 'chin/chin-height-incr': .22, 'chin/chin-cleft-incr': .4,
        'cheek/*-cheek-bones-incr': .7, 'cheek/*-cheek-inner-decr': .3, 'cheek/*-cheek-volume-decr': .25,
        'nose/nose-width1-incr': .35, 'nose/nose-width2-incr': .4, 'nose/nose-width3-incr': .45, 'nose/nose-hump-incr': .25, 'nose/nose-scale-depth-incr': .12, 'nose/nose-volume-incr': .35, 'nose/nose-flaring-incr': .45,
        'mouth/mouth-scale-horiz-incr': .3, 'mouth/mouth-lowerlip-volume-incr': .55, 'mouth/mouth-upperlip-volume-incr': .4, 'mouth/mouth-lowerlip-height-incr': .35, 'mouth/mouth-upperlip-height-incr': .3, 'mouth/mouth-cupidsbow-incr': .4,
        'eyes/*-eye-scale-incr': 1.05, 'eyes/*-eye-height2-incr': .3, 'eyebrows/eyebrows-trans-forward': .12, 'eyes/*-eye-trans-out': .12,
        'ears/*-ear-scale-incr': .2, 'ears/*-ear-wing-incr': .2, 'neck/neck-scale-horiz-incr': .55, 'neck/neck-scale-depth-incr': .3,
        'head/head-age-decr': .25, U + 'eye-left-slit': .15, U + 'eye-right-slit': .15, U + 'mouth-corner-puller': .30}),
    # costaud, tête ronde, nez rond, la cinquantaine
    'gaspard': dict(sex='male', muscle=.8, weight=.68, ideal=.6, formes={
        'head/head-round': .45, 'head/head-fat-incr': .35, 'head/head-back-scale-depth-decr': .3, 'head/head-age-incr': .35,
        'chin/chin-bones-incr': .45, 'chin/chin-width-incr': .6, 'chin/chin-prominent-incr': .5,
        'cheek/*-cheek-bones-incr': .5, 'cheek/*-cheek-volume-incr': .4,
        'nose/nose-scale-horiz-incr': .4, 'nose/nose-volume-incr': .8, 'nose/nose-point-up': .3, 'nose/nose-width3-incr': .4, 'nose/nose-scale-depth-incr': .15, 'nose/nose-curve-concave': .25,
        'mouth/mouth-scale-horiz-incr': .5, 'mouth/mouth-lowerlip-volume-incr': .5, 'mouth/mouth-lowerlip-height-incr': .4, 'mouth/mouth-laugh-lines-in': .45, 'mouth/mouth-angles-up': .25,
        'eyes/*-eye-scale-incr': .95, 'eyes/*-eye-bag-incr': .6, 'eyes/*-eye-corner2-down': .35, 'eyebrows/eyebrows-trans-forward': .2, 'eyes/*-eye-eyefold-angle-down': .5,
        'ears/*-ear-scale-incr': .5, 'ears/*-ear-lobe-incr': .5, 'ears/*-ear-wing-incr': .5, 'neck/neck-scale-horiz-incr': .8, 'neck/neck-scale-depth-incr': .6, 'neck/neck-scale-vert-decr': .3,
        U + 'mouth-corner-puller': .45, U + 'eye-left-slit': .15, U + 'eye-right-slit': .15}),
    # pommettes hautes, grands yeux, sourire en coin
    'ines': dict(sex='female', muscle=.8, weight=.45, ideal=.9, formes={
        'head/head-invertedtriangular': .3, 'head/head-fat-decr': .10, 'head/head-back-scale-depth-decr': .3,
        'chin/chin-prominent-incr': .4, 'chin/chin-bones-decr': .2, 'chin/chin-width-decr': .5,
        'cheek/*-cheek-bones-incr': .6, 'cheek/*-cheek-volume-decr': .2,
        'nose/nose-width2-incr': .2, 'nose/nose-point-up': .3, 'nose/nose-scale-depth-incr': .1, 'nose/nose-volume-incr': .2, 'nose/nose-width1-incr': .15,
        'mouth/mouth-lowerlip-volume-incr': .45, 'mouth/mouth-upperlip-volume-incr': .35, 'mouth/mouth-lowerlip-height-incr': .25, 'mouth/mouth-upperlip-height-incr': .2, 'mouth/mouth-cupidsbow-incr': .5, 'mouth/mouth-scale-horiz-incr': .3, 'mouth/mouth-trans-backward': .2,
        'eyes/*-eye-scale-incr': 1.4, 'eyes/*-eye-corner2-up': .45, 'eyes/*-eye-height2-incr': .25, 'eyes/*-eye-eyefold-angle-up': .4,
        'neck/neck-scale-vert-decr': .35, 'neck/neck-scale-horiz-incr': .3,
        'head/head-age-decr': .5, U + 'mouth-corner-puller': .4, U + 'eye-left-slit': .1, U + 'eye-right-slit': .1}),
}
TEINTS = {   # ombre, demi-ombre, ton de base, lumière, éclat, rougeurs
    'malik': ('#3a1712', '#66321f', '#8e5034', '#b4724c', '#e0a67c', '#a43c28'),
    'gaspard': ('#6e2c22', '#ae5a42', '#d48a64', '#eeb189', '#ffe0c0', '#d04a38'),
    'ines': ('#5c251c', '#9f5439', '#c98159', '#e6a87c', '#fdd8b2', '#d0503c')}


def zone(pts, bord=.12):
    return lambda X, Y, Z, th, C: pas(poly_sd(th, Z, pts), -bord, bord)


def sourcils(V, axe, larg, haut, couleur, clair, dens=70):
    """Un bourrelet bas (volume cartoon) recouvert de poils tracés, qui débordent sur la peau."""
    Q, F, _ = bande('s', axe, larg, haut, None, n=13)
    a = courbe(axe, 8)
    L = lambda x: np.interp(x, np.linspace(axe[0][0], axe[-1][0], len(larg)), larg)

    def sens(P):
        s = np.sign(P[:, 0])
        k = pas(np.abs(P[:, 0]), axe[0][0], axe[-1][0])
        return np.stack([s, .1 * s * 0, .62 - 1.05 * k ** .7], -1)

    def dans(P):
        X = np.abs(P[:, 0])
        d = poly_sd(X, P[:, 2], a, False) / (L(X) + .05)
        return (P[:, 1] < -9) * (1 - pas(d, .75, 1.12)) * pas(X, axe[0][0] - .05, axe[0][0] + .35)
    sur_peau = semis(dans, dens * 1.6, sens, .40, .024, 7)
    c, k = hexa(couleur), hexa(clair)
    out = []
    for s, n in ((1, 'l'), (-1, 'r')):
        q = Q * [s, 1, 1]
        f = F if s > 0 else F[:, ::-1]
        br = Brins(q, f, lambda P: np.ones(len(P)), dens, sens, .60, .030, 8)

        def pinceau(d, br=br):
            t = np.clip(.42 + .30 * d['N'][:, 2] + .5 * (d['AO'] - .8), 0, 1)
            col = rampe(t, (0, c * .35), (.5, c), (1, mix(c, k, .45)))
            b, ton = br(d['C'])
            return mix(col, np.where(ton[:, None] > .1, mix(c, k, .55), c * .55) * (.7 + .5 * t)[:, None], b * .75)
        at = Attache(q)
        out.append(Piece('Sourcil_' + n, at.pose(V), f, q, pinceau, echelle=1.4))
        out[-1].suit = at.pose
    return out, (sur_peau, couleur, .85)


bas_arriere = lambda P: np.stack([np.sign(P[:, 0]) * .1, np.full(len(P), .55), np.full(len(P), -.8)], -1)
bas = lambda P: np.stack([np.sign(P[:, 0]) * .25, np.full(len(P), .15), np.full(len(P), -1.)], -1)


def rase(pts, haut, couleur, dens, long=.16, fondu=(77, 86), graine=2):
    """Cheveux ou barbe rasés de près : un voile de couleur + les poils un par un, en dégradé."""
    def dans(P):
        th, z = sur_crane(P)
        return pas(poly_sd(th, z, pts), -.12, .25) * (.35 + .65 * pas(z, *fondu)) * (np.abs(P[:, 0]) < 7.35)
    return semis(dans, dens, haut, long, .017, graine)


def malik(V, D):
    crane_z = [(-5, 88.3), (20, 88.4), (38, 88.0), (46, 87.4), (52, 85.4), (62, 84.6), (74, 83.4), (77, 80.6), (84, 80.4), (98, 83), (112, 81.5), (125, 77), (150, 75.5), (185, 75.2), (185, 99), (-5, 99)]
    barbe_z = [(-5, 77.2), (10, 76.9), (19, 76.2), (24, 74.6), (40, 74.4), (60, 76.2), (76, 80.4), (86, 80.4), (92, 77.5), (70, 71.5), (45, 69.6), (-5, 69.4)]
    mouche = [(-1, 74), (1.6, 74), (1.0, 72.9), (-1, 72.8)]
    voile = lambda X, Y, Z, th, C: zone(crane_z)(X, Y, Z, th, C) * (.45 + .55 * pas(Z, 78, 86))
    voile_b = lambda X, Y, Z, th, C: zone(barbe_z)(X, Y, Z, th, C) * (1 - pas(poly_sd(X, Z, mouche), -.08, .12)) * (.72 + .28 * pas(80 - Z, 0, 4))
    s, sp = sourcils(V, [(1.2, 83.75), (2.5, 84.2), (3.9, 84.25), (5.25, 83.3)], (.17, .34, .30, .07), (.08, .22, .18, .04), '#1d1517', '#6a5048')

    def dans(P):
        th, z = sur_crane(P)
        return pas(poly_sd(th, z, barbe_z), -.15, .2) * (1 - pas(poly_sd(np.abs(P[:, 0]), z, mouche), -.1, .1)) * (np.abs(P[:, 0]) < 7.2)
    p = peau(TEINTS['malik'], '#9a5142', crane=[('#2f2324', .80, voile)], barbe=[('#33251f', .66, voile_b)], age=.18,
             poils=[(semis(dans, 95, bas, .20, .017, 3), '#150e10', .80), (rase(crane_z, bas_arriere, None, 85), '#140d0f', .75), sp])
    return [tete(V, peintre=p), oeil(V, 'r', '#5a3316'), oeil(V, 'l', '#5a3316')] + s + [tresses(D)]


def gaspard(V, D):
    cote = [(48, 90), (56, 85.6), (66, 84.6), (76, 83.0), (80, 79.5), (86, 79.5), (100, 83.2), (114, 81.0), (126, 77.2), (150, 75.8), (185, 75.4), (185, 90)]
    s, sp = sourcils(V, [(1.25, 83.95), (2.5, 84.4), (4.0, 84.35), (5.4, 83.2)], (.22, .42, .40, .16), (.14, .34, .32, .10), '#a86030', '#f0b878', 60)

    def joues(P):
        X = np.abs(P[:, 0])
        return (.9 * gauss(P, (3.6, -14, 79.3), 3.0) + .8 * gauss(P, (0, -17, 80), 1.6) + .25 * (P[:, 2] > 84) * (P[:, 1] < -10)) * (X < 6.8)
    ta = semis(joues, 2.2, lambda P: np.ones_like(P), .05, .085, 6)
    p = peau(TEINTS['gaspard'], '#bd6a58', crane=[('#7c4123', .72, zone(cote))], sillon=.14, rouge=1.35, age=.65, taches=ta, oeil='#4a2620',
             poils=[(rase(cote, bas_arriere, None, 80, .22), '#5e2e17', .75), sp])
    return [tete(V, peintre=p), oeil(V, 'r', '#3f78a8'), oeil(V, 'l', '#3f78a8')] + s + [barbe(D), bonnet(D)]


def ines(V, D):
    nuque = [(48, 87.5), (56, 85.6), (66, 84.8), (76, 83.0), (80, 80.9), (85, 80.9), (100, 83.2), (114, 81.0), (126, 77.2), (150, 76.0), (185, 75.6), (185, 99), (48, 99)]
    front = [(-5, 88.35), (22, 88.2), (38, 87.7), (50, 86.5), (62, 85.4), (62, 99), (-5, 99)]
    s, sp = sourcils(V, [(1.45, 83.95), (2.7, 84.4), (4.1, 84.5), (5.3, 83.65)], (.10, .20, .17, .04), (.04, .10, .08, .02), '#241719', '#6d5049', 85)
    voile = lambda X, Y, Z, th, C: np.maximum(zone(nuque)(X, Y, Z, th, C) * (.45 + .55 * pas(Z, 77, 85)), zone(front, .32)(X, Y, Z, th, C))
    arr = lambda P: np.stack([-P[:, 0] * .05, np.full(len(P), .6), np.full(len(P), .8)], -1)

    def dfront(P):
        th, z = sur_crane(P)
        return pas(poly_sd(th, z, front), -.45, .35)

    def grain(d, col, X, Y, Z, th, t):                            # un grain de beauté
        return mix(col, hexa('#4a2018'), .8 * (1 - pas(np.linalg.norm(d['C'] - sur_visage(2.9, 76.9), axis=1), .055, .12)))
    p = peau(TEINTS['ines'], '#c0605a', crane=[('#2a1d20', .82, voile)], sillon=.03, plans=.6, grain=.7, extra=grain,
             poils=[(rase(nuque, bas_arriere, None, 85), '#160f12', .75), (semis(dfront, 70, arr, .75, .022, 4), '#1c1316', .8), sp])
    return [tete(V, 63.5, p), oeil(V, 'r', '#3f8a63'), oeil(V, 'l', '#3f8a63')] + s + [chignon(D)]


VISAGES = dict(malik=malik, gaspard=gaspard, ines=ines)


TETE = dict(malik=.10, gaspard=.10, ines=.11)
MAINS = dict(malik=.13, gaspard=.15, ines=.09)                   # mains un peu plus fortes, comme en animation


def forme(nom):
    V = world(B.shape(**FORMES[nom]))
    p = np.array([0, B.articulation(V, 'neck02', 'head')[1], B.articulation(V, 'neck01', 'head')[2]])  # tête un peu plus forte
    V = V + (V - p) * (TETE[nom] * pas(CAN[:, 2], 67, 74) * (np.abs(CAN[:, 0]) < 14))[:, None]
    for c, s in (('L', 1), ('R', -1)):
        p = B.articulation(V, f'wrist.{c}', 'head')
        e = B.articulation(CAN, f'wrist.{c}', 'head')
        u = norme(e - B.articulation(CAN, f'lowerarm01.{c}', 'head'))
        q = (CAN - e) @ u
        k = pas(q, -1.5, 2.5) * (np.linalg.norm(CAN - e, axis=1) < 26) * (CAN[:, 0] * s > 30)
        V = V + (V - p) * (MAINS[nom] * k)[:, None]
    return V


def visage(nom, V):
    P = VISAGES[nom](V, Douce(V)) + bouche(V) + [cils(V, .78 if nom == 'ines' else .42)]
    for p in P:
        if p.nom == 'Barbe':
            p.suit = lambda W, Q=p.C: Douce(W)(Q)
    return P


def matiere(nom, im, rugosite=.6, brillant=.3, sss=0., lueur=.18):
    ma = bpy.data.materials.new(nom)
    ma.use_nodes = True
    nt = ma.node_tree
    b = nt.nodes['Principled BSDF']
    tx = nt.nodes.new('ShaderNodeTexImage')
    tx.image = im
    nt.links.new(tx.outputs[0], b.inputs['Base Color'])
    nt.links.new(tx.outputs[0], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = lueur
    b.inputs['Roughness'].default_value = rugosite
    b.inputs['Specular IOR Level'].default_value = brillant
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (1, .35, .2)
        b.inputs['Subsurface Scale'].default_value = .006
    return ma


def matieres(pieces, im, sss=.18):
    """Peau, yeux brillants, bouche (éclairée de l'intérieur pour rester lisible), et le reste."""
    M = dict(peau=matiere('Peau', im, .50, .40, sss, .24), yeux=matiere('Yeux', im, .06, .6, 0, .30), bouche=matiere('Bouche', im, .48, .35, 0, .55), tissu=matiere('Tissu', im, .72, .22, 0, .20))
    for p in pieces:
        n = 'peau' if p.nom in ('Tete', 'Mains', 'Bras') else 'yeux' if p.nom.startswith('Oeil') else 'bouche' if p.nom in ('Dents_haut', 'Dents_bas', 'Langue') else 'tissu'
        p.ob.data.materials.append(M[n])
        if p.nom == 'Tete':
            p.ob.data.materials.append(M['bouche'])
            p.ob.data.polygons.foreach_set('material_index', (p.ilot == 6).astype(np.int32))
