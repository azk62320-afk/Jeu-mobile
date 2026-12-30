"""Bouche complète (dents, gencives, langue) et mimiques : clignements, émotions et formes de bouche pour parler.
Chaque mimique devient une « shape key » dans Blender et un « morph target » dans le fichier .glb."""
from tetes import *

def lr(n, k):
    """Même mouvement à gauche et à droite."""
    return {n.replace('*', 'Left'): k, n.replace('*', 'Right'): k}


# Mélanges de mouvements musculaires (mâchoire, coins des lèvres, joues, paupières, sourcils)
MIMIQUES = {
    'cligne_G': {'LeftUpperLidClosed': 1.22, 'LeftLowerLidUp': .35},
    'cligne_D': {'RightUpperLidClosed': 1.22, 'RightLowerLidUp': .35},
    'yeux_ouverts': lr('*UpperLidOpen', .9),
    'sourcils_haut': {**lr('*InnerBrowUp', .55), **lr('*OuterBrowUp', .75)},
    'sourcils_fronces': lr('*BrowDown', .8),
    'sourcils_tristes': lr('*InnerBrowUp', .9),
    'sourire': {**lr('Mouth*PullUp', .42), **lr('Mouth*PullSide', .42), **lr('*CheekUp', .75), **lr('*LowerLidUp', .45), 'UpperLipUp': .42, 'lowerLipDown': .22, **lr('*OuterBrowUp', .15)},
    'sourire_doux': {**lr('Mouth*PullUp', .34), **lr('Mouth*PullSide', .30), **lr('*CheekUp', .45), **lr('*LowerLidUp', .25)},
    'rire': {**lr('Mouth*PullUp', .48), **lr('Mouth*PullSide', .40), **lr('*CheekUp', 1.), **lr('*LowerLidUp', .7), **lr('*UpperLidClosed', .42), 'JawDrop': .42, 'UpperLipUp': .50, **lr('*OuterBrowUp', .45), **lr('*InnerBrowUp', .25)},
    'colere': {**lr('*BrowDown', 1.), 'NoseWrinkler': .55, **lr('*LowerLidUp', .45), **lr('Mouth*PullDown', .45), 'lowerLipUp': .35},
    'surprise': {**lr('*InnerBrowUp', .8), **lr('*OuterBrowUp', .95), **lr('*UpperLidOpen', .9), 'JawDrop': .40},
    'triste': {**lr('*InnerBrowUp', .95), **lr('Mouth*PullDown', .75), 'lowerLipUp': .45, **lr('*UpperLidClosed', .22)},
    # formes de bouche de la parole
    'dit_A': {'JawDrop': .46, 'lowerLipDown': .12},
    'dit_E': {'JawDrop': .18, **lr('Mouth*PullSide', .30), 'lowerLipDown': .25, 'UpperLipUp': .25},
    'dit_I': {'JawDrop': .07, **lr('Mouth*PullSide', .45), 'lowerLipDown': .28, 'UpperLipUp': .28},
    'dit_O': {'JawDrop': .36, 'LipsKiss': .50},
    'dit_OU': {'JawDrop': .13, 'LipsKiss': .85},
    'dit_MBP': {'lowerLipUp': .28, 'lowerLipBackward': .45, 'UpperLipBackward': .45},
    'dit_FV': {'lowerLipBackward': .55, 'lowerLipUp': .25, 'UpperLipUp': .40},
    'dit_CH': {'JawDrop': .08, 'LipsKiss': .35, 'lowerLipDown': .32, 'UpperLipUp': .32},
    'dit_L': {'JawDrop': .22, 'lowerLipDown': .15, 'UpperLipUp': .15, 'TonguePointUp': .9},
}


def deformer(V, nom, k=1.):
    """Positions du corps (m) avec la mimique ; les paupières glissent sur l'œil au lieu de le traverser."""
    W = B.poser(V, B.mouvements({n: q * k for n, q in MIMIQUES[nom].items()}))
    if any('Lid' in n for n in MIMIQUES[nom]):
        for c in 'lr':
            g = V[np.unique(groupe(f'helper-{c}-eye'))]
            o = (g.max(0) + g.min(0)) / 2
            r = (g.max(0) - g.min(0))[0] / 2
            u = np.unique(CORPS)
            u = u[(np.linalg.norm(W[u] - o, axis=1) < r * 1.05) & (W[u, 1] < o[1] - r * .12) & (np.abs(W[u] - V[u]).sum(1) > 1e-5)]
            W[u] = o + norme(W[u] - o) * r * 1.05
    return W


# ---------- dents et langue ----------
ARC = courbe([(0, -14.93), (.95, -14.80), (1.85, -14.30), (2.42, -13.55), (2.78, -12.75), (3.05, -11.9), (3.2, -11.1), (3.32, -10.2)], 8)
LARG_H = [.86, .68, .78, .72, .72, 1.02, 1.0]
LARG_B = [.54, .60, .70, .72, .74, 1.08, 1.0]


def dents(V, haut):
    """Une arcade de quatorze dents bombées, avec la gencive."""
    larg = LARG_H if haut else LARG_B
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ARC, axis=0), axis=1))]
    nor = np.gradient(ARC, axis=0)
    nor = norme(np.stack([-nor[:, 1], nor[:, 0]], -1))
    nor *= np.sign((nor @ np.array([1, -1.]))[:, None] + 1e-9) * 1.
    nor[0] = (0, -1)
    pos = []                                                     # (abscisse, position dans la dent -1..1, n° de dent)
    a = 0
    for i, w in enumerate(larg):
        for q in (-1, -.5, .5):
            pos.append((a + w * (q + 1) / 2, q, i))
        a += w
    pos.append((a, 1, len(larg) - 1))
    pos = [(-x, -q, i) for x, q, i in pos[:0:-1]] + pos
    sg = 1 if haut else -1
    Q, T = [], []
    rec = 0 if haut else -.30                                    # l'arcade du bas est un peu en retrait
    zg, zb = (76.25, 74.84) if haut else (73.80, 75.06)
    for x, q, i in pos:
        ax = min(abs(x), s[-1])
        p = np.array([np.interp(ax, s, ARC[:, 0]) * np.sign(x), np.interp(ax, s, ARC[:, 1])])
        n = norme(np.array([np.interp(ax, s, nor[:, 0]) * np.sign(x), np.interp(ax, s, nor[:, 1])]))
        chute = 0 if haut else -.75 * pas(np.array(ax), 1.15, 2.6)      # molaires du bas plus basses : jamais un bout de dent isolé
        b = 1 - abs(q) ** 2.2                                    # 1 au milieu de la dent, 0 entre deux dents
        h = [.03, -.01, .0, -.06, -.12, -.18, -.20][i] if haut else [0, 0, .06, 0, 0, 0, 0][i]
        for j, (z, o, g) in enumerate(((zg + sg * .75, .16, 1), (zg + sg * .18, .16 + .03 * b, 1), (zg - sg * .10 * (1 - b) * 1.5 + sg * .10 * b, .02 + .10 * b, .5), ((zg + zb) / 2, -.03 + .16 * b, 0), (zb - sg * h + sg * .045 * (1 - b), -.09 + .13 * b, 0), (zb - sg * h + sg * .16, -.38, 0), (zg + sg * .3, -.60, 1))):
            r = p + n * (o + rec)
            Q.append((r[0] * .87, r[1] + .22 + .05 * abs(r[0]), z + chute))        # arcade un peu étroite : elle reste derrière les coins des lèvres
            T.append((q, g, i, x, float(j >= 5)))
    Q, T = np.array(Q), np.array(T, float)
    F = dehors2(Q, grille2(len(pos), 7), np.array([0, -10.5, (zg + zb) / 2]))

    def f(d):
        q, g, i = d['dent'][:, 0], d['dent'][:, 1], d['dent'][:, 2]
        C = d['C']
        t = np.clip(.62 + .30 * d['N'][:, 2] * sg * -1 - .45 * (1 - pas(d['AO'], .3, 1)), 0, 1)
        fond = pas(np.abs(C[:, 0]), .8, 3.3)
        col = rampe(t, (0, '#cfc4ba'), (.5, '#f2ebdf'), (1, '#fffdf8'))
        col = mix(col, hexa('#b39a8e'), .45 * pas(np.abs(q), .84, 1.0))
        col = mix(col, col * [.84, .70, .67], fond)
        ge = rampe(t, (0, '#8a3a40'), (.6, '#c9646a'), (1, '#eba0a0'))
        ge = mix(ge, ge * [.75, .66, .66], fond)
        col = mix(col, ge, pas(g, .42, .58))
        return mix(col, hexa('#7a343a') * (.55 + .6 * t)[:, None], .88 * pas(d['dent'][:, 4], .25, .75))      # face interne dans l'ombre
    g = groupe('helper-upper-teeth' if haut else 'helper-lower-teeth')
    at = Attache(Q, g)
    p = Piece('Dents_haut' if haut else 'Dents_bas', at.pose(V), F, Q, f, echelle=.9, dent=T, sans_ao=True)
    p.suit = at.pose
    return p


def grille2(n, m):
    return np.array([(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)])


def dehors2(Q, F, c):
    n, a = normales_faces(Q, F)
    v = Q[F].mean(1) - c
    k = np.arange(len(F)) % 6 < 4
    return F[:, ::-1] if ((v * n)[k].sum()) < 0 else F


def langue(V):
    g = groupe('helper-tongue')
    u, f = extrait(g)

    def pinceau(d):
        C = d['C']
        t = np.clip(.45 + .35 * d['N'][:, 2] - .3 * (1 - d['AO']) + .05 * bruit(C, 4., 3) - .22 * np.exp(-(C[:, 0] / .16) ** 2) * (d['N'][:, 2] > 0), 0, 1)
        return rampe(t - .25 * pas(C[:, 1], -13.5, -9), (0, '#7a2a34'), (.5, '#cc6470'), (1, '#f0a09c'))
    n, _ = normales_faces(CAN[u], f)
    def pose(W):                                                 # plus basse, plus fine et en retrait : on voit bien les dents
        Y = W[u]
        c = Y.mean(0)
        return c + (Y - c) * [.86, .92, .72] + [0, .0065, -.0085]
    p = Piece('Langue', pose(V), f, CAN[u], pinceau, (n[:, 2] > 0).astype(int), .6, sans_ao=True)
    p.suit = pose
    return p


def bouche(V):
    return [dents(V, True), dents(V, False), langue(V)]


def mimer(pieces, V, noms=None):
    """Calcule les positions de chaque pièce pour chaque mimique (p.cles)."""
    for p in pieces:
        p.cles = {}
    for n in noms or MIMIQUES:
        W = deformer(V, n)
        for p in pieces:
            if getattr(p, 'suit', None):
                X = p.suit(W)
                if np.abs(X - p.V).max() > 2e-5:
                    p.cles[n] = X


def cles_blender(pieces):
    for p in pieces:
        if getattr(p, 'cles', None):
            p.ob.shape_key_add(name='Base', from_mix=False)
            for n, X in p.cles.items():
                k = p.ob.shape_key_add(name=n, from_mix=False)
                k.data.foreach_set('co', X.astype(np.float32).ravel())
                k.value = 0
