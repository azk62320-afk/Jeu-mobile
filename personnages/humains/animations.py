"""Animations : attente, marche, course, salut, parler, émotions. 30 images par seconde."""
import numpy as np
from squelette import *

IPS = 30
CARACTERE = dict(                                                  # démarche et tenue propres à chacun
    malik=dict(ecart=10.5, bas=28, coude=24, appui=1.0, roule=1.15, foulee=33, voix='salut-moi-cest-malik-on-y-va', ouvert=8, penche=1.0),
    gaspard=dict(ecart=12.5, bas=24, coude=28, appui=.6, roule=1.5, foulee=29, voix='bienvenue-a-bord-mon-ami', ouvert=12, penche=2.0),
    ines=dict(ecart=8.5, bas=32, coude=24, appui=1.2, roule=.9, foulee=30, voix='alors-tu-es-pret-pour-laventure', ouvert=6, penche=0.))


def pas_(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def cloche(t, a, b, m=.25):
    """Montée douce après a, descente douce avant b."""
    return pas_(t, a, a + m) * (1 - pas_(t, b - m, b))


def cligner(t, instants):
    """Clignement naturel : fermeture rapide, réouverture plus lente."""
    k = 0.
    for q in instants:
        d = t - q
        k = max(k, np.interp(d, [-.07, 0, .035, .19], [0, 1, 1, 0]))
    return {'cligne_G': k, 'cligne_D': k}


def onde(t, f=1., ph=0.):
    return np.sin(2 * np.pi * (f * t + ph))


def debout(S, c, t, T, vie=1.):
    """Position debout vivante : respiration, transfert du poids ; t en secondes, boucle de T secondes."""
    u = t / T
    n = max(1, round(T / 2.6))                                      # nombre entier de respirations
    r = onde(u, n)
    w = onde(u, 1, .05) * c['appui'] * vie
    P = dict(
        bassin=(1.5 * w, 0, -1.7 - .25 * r - .35 * abs(w)), hanches=(0, 1.8 * w, 1.5 * onde(u, 1, .2)),
        dos=(1.2 + .9 * r + c['penche'], -2.4 * w, -1.2 * onde(u, 1, .2)), buste=(-.8 * r, -.6 * w, 0), epaules=.8 + 1.0 * r,
        tete=(-1.0 - .7 * r + 1.2 * onde(u, 2, .3), 1.4 * onde(u, 1, .4), 4.5 * onde(u, 1, .12)), regard=(3 * onde(u, 1, .20), 0),
        bras={s: S.bras(s, c['bas'] + .8 * r, 2.0 + 1.6 * onde(u, 1, .3 + .1 * i), c['coude'] + 2.0 * onde(u, n, .1 + .2 * i)) for i, s in enumerate(('Left', 'Right'))},
        main={s: (8, 6 + 2 * r, 0) for s in ('Left', 'Right')}, doigts={'Left': (18, 20, 25, 29, 32), 'Right': (18, 22, 27, 30, 34)},
        pied={'Left': dict(x=c['ecart'] + .8, y=-1.8, ouvert=c['ouvert'] + 3), 'Right': dict(x=c['ecart'], y=1.2, ouvert=c['ouvert'])})
    return P


def attente(S, c, t, T):
    P = debout(S, c, t, T)
    m = {'sourire_doux': .42 + .16 * onde(t / T, 1, .6), 'sourcils_haut': .22 * cloche(t, 2.9, 4.1, .3), **cligner(t, (.8, 2.75, 4.35))}
    return P, m


def pied_cycle(ph, foulee, leve, appui=.60, talon=20, pousse=42):
    """Déroulé du pied : pose du talon, à plat, poussée sur la pointe, retour en l'air."""
    ph = ph % 1
    if ph < appui:
        k = ph / appui
        y = -foulee + 2 * foulee * k
        tg = -talon * (1 - pas_(k, 0, .20)) + pousse * pas_(k, .58, 1.) ** 1.3
        return dict(y=y, z=0, tangage=tg)
    k = (ph - appui) / (1 - appui)
    e = pas_(k, -.12, 1.0)
    e0 = pas_(0, -.12, 1.0)
    y = foulee - 2 * foulee * (e - e0) / (1 - e0)
    tg = np.interp(k, [0, .28, .65, 1], [pousse, pousse * .75, -talon * .3, -talon])
    return dict(y=y, z=leve * np.sin(np.pi * min(1, k * 1.02)) ** 1.2, tangage=tg, orteils=max(0, pousse * (1 - 3 * k)))


def marche(S, c, t, T):
    u = t / T
    f = c['foulee']
    pg, pd = pied_cycle(u, f, 5), pied_cycle(u + .5, f, 5)
    x = c['ecart'] * .62
    s = onde(u, 1, .0)                                             # + : pied gauche en appui arrière
    k = np.cos(2 * np.pi * (u - .06))                              # + : jambe gauche devant
    app = np.sin(2 * np.pi * (u + .02))                            # + : appui à gauche
    P = dict(
        bassin=(1.9 * app * c['roule'], 0, -3.4 - 1.5 * np.cos(4 * np.pi * (u - .03))), hanches=(3, -3.6 * app * c['roule'] * .8, -6 * k),
        dos=(1.5 + c['penche'], 3.6 * app * c['roule'] * .7, 9 * k), buste=(-1 - .8 * np.cos(4 * np.pi * u), 0, 3 * k), epaules=.5,
        tete=(-2 + 1.0 * np.cos(4 * np.pi * (u - .08)), -.6 * app, -5.5 * k), regard=(0, 0),
        bras={'Left': S.bras('Left', c['bas'] - 1, 1 - 23 * k, c['coude'] + 6 - 11 * np.cos(2 * np.pi * (u - .11))), 'Right': S.bras('Right', c['bas'] - 1, 1 + 23 * k, c['coude'] + 6 + 11 * np.cos(2 * np.pi * (u - .11)))},
        main={'Left': (16, 6 + 5 * s, 0), 'Right': (16, 6 - 5 * s, 0)}, doigts={'Left': (20, 26, 31, 35, 38), 'Right': (20, 26, 31, 35, 38)},
        pied={'Left': dict(x=x, ouvert=c['ouvert'] * .7, genou=3, **pg), 'Right': dict(x=x, ouvert=c['ouvert'] * .7, genou=3, **pd)})
    return P, {'sourire_doux': .35, **cligner(t, (.55 * T,))}


def course(S, c, t, T):
    u = t / T
    f = c['foulee'] * 1.18

    def pied(ph):
        ph %= 1
        if ph < .36:
            k = ph / .36
            return dict(y=-f * .62 + f * 1.62 * k, z=0, tangage=-4 * (1 - pas_(k, 0, .3)) + 48 * pas_(k, .4, 1.))
        k = (ph - .36) / .64
        y = np.interp(k, [0, .12, .5, .82, 1], [f, f * 1.05, f * .05, -f * .78, -f * .62])
        q = np.linspace(0, 1, 5)
        z = np.interp(k, [0, .22, .42, .7, .9, 1], [0, 24, 27, 13, 5, 0])
        return dict(y=y, z=z, tangage=np.interp(k, [0, .25, .6, 1], [48, 68, 10, -4]), orteils=20 * (1 - k))
    lis = lambda ph: {n: np.mean([pied(ph + d)[n] if n in pied(ph + d) else 0 for d in (-.03, 0, .03)]) for n in ('y', 'z', 'tangage')}
    k = np.cos(2 * np.pi * (u + .10))                              # bras opposé au genou qui monte
    app = np.sin(2 * np.pi * (u + .06))
    b = np.cos(4 * np.pi * (u - .18))
    x = c['ecart'] * .50
    P = dict(
        bassin=(1.2 * app, -2, -5.2 - 3.3 * b), hanches=(9, -3.5 * app, -9 * k), dos=(8 + c['penche'], 3 * app, 15 * k), buste=(1, 0, 6 * k), epaules=2,
        tete=(-13 + 1.5 * b, 0, -12 * k), regard=(0, 0),
        bras={'Left': S.bras('Left', c['bas'] - 5, 4 - 40 * k, 88 - 16 * k), 'Right': S.bras('Right', c['bas'] - 5, 4 + 40 * k, 88 + 16 * k)},
        main={'Left': (35, 4, 0), 'Right': (35, 4, 0)}, doigts={'Left': (40, 62, 64, 66, 68), 'Right': (40, 62, 64, 66, 68)},
        pied={'Left': dict(x=x, ouvert=4, genou=1, **lis(u)), 'Right': dict(x=x, ouvert=4, genou=1, **lis(u + .5))})
    return P, {'dit_E': .28, 'sourcils_fronces': .22}


def bras_vers(S, P, s, u, v, k, main=None, doigts=None):
    """Amène un bras vers une direction donnée avec la force k."""
    a, f = P['bras'][s]
    A, F = S.viser(s, u, v)
    P['bras'][s] = (melange(a, A, k), melange(f, F, k))
    if main is not None:
        P['main'][s] = tuple(np.array(P['main'][s]) * (1 - k) + np.array(main) * k)
    if doigts is not None:
        P['doigts'][s] = tuple(np.array(P['doigts'][s]) * (1 - k) + np.array(doigts) * k)


def salut(S, c, t, T):
    P = debout(S, c, t, T, .5)
    k = cloche(t, .1, T - .25, .55)
    o = np.sin(2 * np.pi * 1.9 * (t - .55)) * cloche(t, .55, T - .7, .25)
    bras_vers(S, P, 'Right', (-.80, -.42, -.18), (-.22 - .36 * o, -.30, .92), k, (68, -8 - 8 * o, 14 * o), (6, 4, 5, 7, 10))
    P['tete'] = tuple(np.array(P['tete']) + np.array((-2, -6, -4)) * k)
    P['dos'] = tuple(np.array(P['dos']) + np.array((-1, 3, 3)) * k)
    P['epaules'] += 2.5 * k
    m = {'sourire': .95 * k, 'sourire_doux': .42 * (1 - k), 'sourcils_haut': .55 * cloche(t, .25, 1.5, .25), **cligner(t, (.35, 2.35))}
    return P, m


# ---- parole ----
PHRASES = {  # (instant en secondes, forme de bouche, force)
    'salut-moi-cest-malik-on-y-va': "CH.10 A.18 L.30 OU.42 - .62 MBP.80 OU.88 A.98 CH1.12 E1.22 MBP1.40 A1.48 L1.62 I1.72 E1.84 - 2.05 O2.30 I2.46 FV2.60 A2.70 - 3.05",
    'bienvenue-a-bord-mon-ami': "MBP.08 I.16 E.26 FV.38 E.46 L.56 OU.66 A.90 MBP1.04 O1.14 E1.28 - 1.50 MBP1.70 O1.80 E1.94 A2.08 MBP2.22 I2.32 - 2.65",
    'alors-tu-es-pret-pour-laventure': "A.08 L.20 O.30 E.42 - .60 E.78 OU.86 E1.00 MBP1.14 E1.24 - 1.42 MBP1.56 OU1.66 E1.78 L1.88 A1.98 FV2.12 A2.22 E2.34 OU2.48 E2.60 - 2.95"}
VISEMES = ('A', 'E', 'I', 'O', 'OU', 'MBP', 'FV', 'CH', 'L')


def phrase(nom):
    import re
    return [(float(t), v) for v, t in re.findall(r'(-|OU|MBP|FV|CH|[AEIOL])\s*(\d*\.\d+)', PHRASES[nom])]


def bouche(nom, t):
    """Formes de bouche mélangées en douceur (chaque son déborde un peu sur ses voisins)."""
    P = phrase(nom)
    if t < P[0][0] - .12 or t > P[-1][0] + .15:
        return {}
    w, tot = {}, 1e-6
    P = [(P[0][0] - .10, '-')] + P
    for i, (q, v) in enumerate(P):
        a = P[i - 1][0] if i else q - .1
        b = P[i + 1][0] if i + 1 < len(P) else q + .15
        k = np.exp(-((t - q) / max(.034, .50 * ((q - a) if t < q else (b - q)))) ** 2 * 1.35)
        w[v] = w.get(v, 0) + k
        tot += k
    return {'dit_' + v: k / tot * (.92 if v not in ('MBP',) else 1.) for v, k in w.items() if v != '-'}


def parler(S, c, t, T):
    P = debout(S, c, t, T, .7)
    fin = phrase(c['voix'])[-1][0]
    actif = cloche(t, 0, fin + .25, .3)
    o = np.sin(2 * np.pi * .9 * t), np.sin(2 * np.pi * 1.35 * t + 1)
    bras_vers(S, P, 'Right', (-.40, -.20, -.88), (-.10 - .22 * o[0], -.93, .12 + .30 * o[1]), .95 * cloche(t, .25, fin + .1, .45), (55, -4 + 10 * o[1], 0), (8, 10, 14, 20, 26))
    bras_vers(S, P, 'Left', (.38, -.12, -.90), (.16 + .14 * o[1], -.92, -.10 + .20 * o[0]), .85 * cloche(t, 1.15, fin + .2, .45), (55, -4 - 8 * o[0], 0), (8, 12, 16, 22, 28))
    P['tete'] = tuple(np.array(P['tete']) + actif * np.array((2.6 * np.sin(2 * np.pi * 1.35 * t), 2.2 * o[0], 5 * np.sin(2 * np.pi * .45 * t))))
    m = bouche(c['voix'], t)
    m.update(sourire_doux=.45 - .12 * actif, sourcils_haut=.55 * max(cloche(t, .1, .75, .2), cloche(t, fin - .85, fin + .1, .25)), **cligner(t, (.62, 2.05, fin + .55)))
    return P, m


def emotions(S, c, t, T):
    """Joie, rire, surprise, tristesse, colère, clin d'œil : 1,6 s chacune."""
    P = debout(S, c, t, T, .5)
    m = {'sourire_doux': 0.}
    D = 1.6
    L = ({'sourire': 1.}, {'rire': 1.}, {'surprise': 1.}, {'triste': 1.}, {'colere': 1.}, {'cligne_G': 1., 'sourire': .85, 'sourcils_haut': .25})
    te = ((-2, 4, 3), (-9, 0, 0), (-5, 0, 0), (13, 3, -5), (5, 0, 4), (0, -9, 4))
    for i, e in enumerate(L):
        k = cloche(t, i * D, (i + 1) * D + .08, .24)
        for n, q in e.items():
            if n == 'cligne_G':
                q = q * cloche(t, i * D + .45, i * D + 1.1, .10) / max(k, 1e-3)
            m[n] = m.get(n, 0) + q * k
        P['tete'] = tuple(np.array(P['tete']) + np.array(te[i]) * k)
    r = cloche(t, D, 2 * D, .24)
    P['dos'] = tuple(np.array(P['dos']) + np.array((1.6 * abs(np.sin(2 * np.pi * 2.6 * t)) - 2, 0, 0)) * r)
    P['epaules'] += 1.8 * abs(np.sin(2 * np.pi * 2.6 * t)) * r + 4.5 * cloche(t, 2 * D, 3 * D, .2) - 2.5 * cloche(t, 3 * D, 4 * D, .3) + 2 * cloche(t, 4 * D, 5 * D, .3)
    for n, q in cligner(t, (D - .02, 2 * D - .03, 3 * D, 3.55 * D, 4 * D, 5 * D)).items():
        m[n] = max(m.get(n, 0), q)
    return P, m


CLIPS = dict(Attente=(attente, 5.2), Marche=(marche, 32 / 30), Course=(course, 20 / 30), Salut=(salut, 3.0), Parler=(parler, 4.2), Emotions=(emotions, 9.6))


def cuire(S, nom, clip):
    """-> (rotations images x os (Rotation), déplacements du bassin, {mimique: valeurs})."""
    f, T = CLIPS[clip]
    n = round(T * IPS)
    c = CARACTERE[nom]
    R, D, M = [], [], []
    for i in range(n + 1):
        P, m = f(S, c, (i / IPS) % T if i < n else (0. if clip != 'Salut' else T - 1e-6), T)
        L, d = S.resoudre(P)
        R.append([L.get(b, I_).as_quat() for b in NOMS]); D.append(d); M.append(m)
    k = sorted({a for m in M for a in m})
    return np.array(R), np.array(D), {a: np.clip([m.get(a, 0.) for m in M], 0, 1) for a in k}
