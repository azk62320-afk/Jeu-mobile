"""Squelette de jeu (55 os, noms standard Hips/Spine/LeftArm...) et poses : bras en cinématique directe, jambes posées au sol."""
import numpy as np
from scipy.spatial.transform import Rotation as Ro
from scipy.sparse import csr_matrix
from tetes import B, CAN, norme

OS, POIDS, _ = B.poids()
PARENT = {'Hips': None, 'Spine': 'Hips', 'Spine1': 'Spine', 'Spine2': 'Spine1', 'Neck': 'Spine2', 'Head': 'Neck'}
TETE = {'Hips': None, 'Spine': 'spine05', 'Spine1': 'spine03', 'Spine2': 'spine01', 'Neck': 'neck01', 'Head': 'head'}
DOIGTS = ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')
for _s, _n in (('L', 'Left'), ('R', 'Right')):
    for a, p, j in (('Eye', 'Head', f'eye.{_s}'), ('Shoulder', 'Spine2', f'clavicle.{_s}'), ('Arm', _n + 'Shoulder', f'upperarm01.{_s}'), ('ForeArm', _n + 'Arm', f'lowerarm01.{_s}'), ('Hand', _n + 'ForeArm', f'wrist.{_s}'),
                    ('UpLeg', 'Hips', f'upperleg01.{_s}'), ('Leg', _n + 'UpLeg', f'lowerleg01.{_s}'), ('Foot', _n + 'Leg', f'foot.{_s}'), ('ToeBase', _n + 'Foot', f'toe3-1.{_s}')):
        PARENT[_n + a], TETE[_n + a] = p, j
    for i, d in enumerate(DOIGTS):
        for k in (1, 2, 3):
            PARENT[f'{_n}Hand{d}{k}'] = f'{_n}Hand{d}{k - 1}' if k > 1 else _n + 'Hand'
            TETE[f'{_n}Hand{d}{k}'] = f'finger{i + 1}-{k}.{_s}'
NOMS = list(PARENT)


def _vers(o):
    """Os d'origine -> os du squelette de jeu."""
    s = 'Left' if o.endswith('.L') else 'Right'
    n = o.split('.')[0]
    if o.startswith('finger'):
        return f'{s}Hand{DOIGTS[int(n[6]) - 1]}{n[8]}'
    for d, v in (('root', 'Hips'), ('pelvis', 'Hips'), ('spine05', 'Spine'), ('spine04', 'Spine'), ('spine03', 'Spine1'), ('spine02', 'Spine1'), ('breast', 'Spine1'), ('spine01', 'Spine2'), ('neck', 'Neck'),
                 ('clavicle', s + 'Shoulder'), ('shoulder', s + 'Shoulder'), ('upperarm', s + 'Arm'), ('lowerarm', s + 'ForeArm'), ('wrist', s + 'Hand'), ('metacarpal', s + 'Hand'),
                 ('upperleg', s + 'UpLeg'), ('lowerleg', s + 'Leg'), ('foot', s + 'Foot'), ('toe', s + 'ToeBase')):
        if n.startswith(d):
            return v
    return 'Head'


CONV = csr_matrix((np.ones(len(OS)), (np.arange(len(OS)), [NOMS.index(_vers(o)) for o in OS])), (len(OS), len(NOMS)))


def poids_jeu(p):
    """Poids (sommets x os de jeu), 4 influences au plus."""
    W = getattr(p, 'poids', None)
    if W is None:
        if p.nom == 'Tete':
            from scipy.spatial import cKDTree
            d, j = cKDTree(CAN).query(p.C)
            W = POIDS[j]
        else:
            n = {'Oeil_l': 'LeftEye', 'Oeil_r': 'RightEye'}.get(p.nom, 'Head')
            M = np.zeros((len(p.V), len(NOMS)))
            M[:, NOMS.index(n)] = 1
            return M
    M = np.asarray((W @ CONV).todense())
    o = np.argsort(-M, axis=1, kind='stable')[:, 4:]
    np.put_along_axis(M, o, 0, axis=1)
    s = M.sum(1, keepdims=True)
    M = np.where(s > 1e-6, M / np.maximum(s, 1e-6), 0)
    M[s[:, 0] <= 1e-6, NOMS.index('Hips')] = 1
    return M


def X(a): return Ro.from_euler('x', a, degrees=True)
def Y(a): return Ro.from_euler('y', a, degrees=True)
def Z(a): return Ro.from_euler('z', a, degrees=True)
def E(v): return Z(v[2]) * Y(v[1]) * X(v[0])


I_ = Ro.identity()


class Squelette:
    def __init__(self, V, sol=0.):
        self.J = {}
        for n in NOMS:
            if n == 'Hips':
                a, b = (B.articulation(V, f'upperleg01.{s}', 'head') for s in 'LR')
                self.J[n] = (a + b) / 2 + [0, 0, .02]
            else:
                self.J[n] = B.articulation(V, TETE[n], 'head')
        for n in self.J:
            self.J[n] = self.J[n] - [0, 0, sol]
        self.bout = {n: B.articulation(V, TETE[n], 'tail') - [0, 0, sol] for n in NOMS if n.endswith('3') or n == 'Head' or n.endswith('Eye')}
        J = self.J
        self.g = {}
        for s, sg in (('Left', 1), ('Right', -1)):
            u, v = norme(J[s + 'ForeArm'] - J[s + 'Arm']), norme(J[s + 'Hand'] - J[s + 'ForeArm'])
            w = J[s + 'Hand']
            dos = norme(np.cross(J[s + 'HandIndex1'] - w, J[s + 'HandPinky1'] - w))
            dos = dos if dos @ np.array([sg * .3, -.2, 1]) > 0 else -dos
            self.g[s] = dict(u=u, v=v, h=norme(np.cross(u, v)), plie=np.degrees(np.arccos(u @ v)), dos=dos)
        self.jambe = np.linalg.norm(J['LeftLeg'] - J['LeftUpLeg']), np.linalg.norm(J['LeftFoot'] - J['LeftLeg'])

    # ---- bras : directions -> rotations ----
    def viser(self, s, u, v):
        """Rotations (bras, avant-bras) pour que le bras pointe vers u et l'avant-bras vers v (repère du buste)."""
        g = self.g[s]
        u, v = norme(np.array(u, float)), norme(np.array(v, float))
        h = norme(np.cross(u, v))
        f0 = np.stack([g['u'], g['h'], np.cross(g['u'], g['h'])], 1)
        f1 = np.stack([u, h, np.cross(u, h)], 1)
        A = Ro.from_matrix(f1 @ f0.T)
        return A, Ro.from_rotvec(g['h'] * np.radians(np.degrees(np.arccos(np.clip(u @ v, -1, 1))) - g['plie']))

    def bras(self, s, bas=27, avant=0, coude=20, vrille=0):
        """bas : abaissement depuis la pose en A ; avant : balancement ; coude : flexion absolue (0 = tendu)."""
        sg = 1 if s == 'Left' else -1
        g = self.g[s]
        return X(-avant) * Y(sg * bas) * Ro.from_rotvec(g['u'] * np.radians(sg * vrille)), Ro.from_rotvec(g['h'] * np.radians(coude - g['plie']))

    def resoudre(self, P):
        """P : paramètres de pose -> ({os: Rotation locale en repère personnage}, déplacement du bassin en m)."""
        J, G, L = self.J, {}, {}
        dep = np.array(P.get('bassin', (0, 0, 0))) * .01
        L['Hips'] = E(P.get('hanches', (0, 0, 0)))
        for n, k in (('Spine', .4), ('Spine1', .6)):
            L[n] = E(np.array(P.get('dos', (0, 0, 0))) * k)
        L['Spine2'], L['Neck'], L['Head'] = E(P.get('buste', (0, 0, 0))), E(np.array(P.get('tete', (0, 0, 0))) * .4), E(np.array(P.get('tete', (0, 0, 0))) * .6)
        y = P.get('regard', (0, 0))
        for s, sg in (('Left', 1), ('Right', -1)):
            L[s + 'Eye'] = Z(y[0]) * X(y[1])
            L[s + 'Shoulder'] = Y(-sg * P.get('epaules', 0)) * Z(sg * P.get('epaule_av', {}).get(s, 0))
            a, f = P['bras'][s]
            L[s + 'Arm'], L[s + 'ForeArm'] = a, f
            g = self.g[s]
            m = P.get('main', {}).get(s, (0, 0, 0))                # (pronation, flexion, inclinaison)
            lat = np.cross(g['v'], -g['dos'])
            L[s + 'ForeArm'] = f * Ro.from_rotvec(g['v'] * np.radians(sg * m[0] * .5))
            L[s + 'Hand'] = Ro.from_rotvec(g['v'] * np.radians(sg * m[0] * .5)) * Ro.from_rotvec(lat * np.radians(m[1])) * Ro.from_rotvec(g['dos'] * np.radians(sg * m[2]))
            c = P.get('doigts', {}).get(s, 28)
            c = np.broadcast_to(c, 5) if np.ndim(c) < 2 and np.size(c) in (1, 5) else c
            for i, d in enumerate(DOIGTS):
                for k in (1, 2, 3):
                    n = f'{s}Hand{d}{k}'
                    q = J.get(f'{s}Hand{d}{k + 1}', self.bout.get(n))
                    e = norme(q - J[n])
                    ax = norme(np.cross(e, -g['dos'])) if d != 'Thumb' else norme(np.cross(e, norme(J[s + 'HandMiddle1'] - J[n]) - g['dos'] * .6))
                    L[n] = Ro.from_rotvec(ax * np.radians(c[i] * ((.8, 1.1, .8)[k - 1] if d != 'Thumb' else (.25, .5, .7)[k - 1])))
                    if k == 1:                                        # doigts resserrés vers le majeur
                        L[n] = Ro.from_rotvec(g['dos'] * np.radians(sg * (0, -5, 0, 5, 11)[i] * P.get('serre', {}).get(s, 1.))) * L[n]
        # jambes : chevilles posées, genoux vers l'avant
        G['Hips'] = L['Hips']
        a, b = self.jambe
        for s, sg in (('Left', 1), ('Right', -1)):
            p = P['pied'][s]                                       # x, y (cm, repère sol), hauteur, tangage, ouverture
            An, To = J[s + 'Foot'], J[s + 'ToeBase']
            tg = p.get('tangage', 0)
            Yaw = Z(sg * p.get('ouvert', 7))
            piv = np.array([An[0], To[1] - .01, .01]) if tg > 0 else np.array([An[0], An[1] + .055, 0])
            rel = piv - An + X(tg).apply(An - piv)
            cible = np.array([sg * p['x'] * .01, An[1] + p['y'] * .01, An[2] + p.get('z', 0) * .01]) + Yaw.apply(rel)
            H = J['Hips'] + dep + L['Hips'].apply(J[s + 'UpLeg'] - J['Hips'])
            e = cible - H
            d = min(np.linalg.norm(e), (a + b) * .9985)
            e = norme(e)
            x = (a * a - b * b + d * d) / (2 * d)
            h = np.sqrt(max(a * a - x * x, 0))
            av = Z(sg * p.get('genou', 6)).apply((Z(P.get('hanches', (0, 0, 0))[2] * .5)).apply([0, -1., 0]))
            perp = norme(av - e * (av @ e))
            K = H + e * x + perp * h
            C = H + e * d
            u1, v1 = norme(K - H), norme(C - K)
            w1 = norme(np.cross(e, perp))
            av0 = np.array([0, -1., 0])
            for n, d1, d0 in ((s + 'UpLeg', u1, norme(J[s + 'Leg'] - J[s + 'UpLeg'])), (s + 'Leg', v1, norme(J[s + 'Foot'] - J[s + 'Leg']))):
                w0 = norme(np.cross(d0, av0))
                w = norme(w1 - d1 * (w1 @ d1))
                f0 = np.stack([d0, w0, np.cross(d0, w0)], 1)
                f1 = np.stack([d1, w, np.cross(d1, w)], 1)
                G[n] = Ro.from_matrix(f1 @ f0.T)
            G[s + 'Foot'] = Yaw * X(tg)
            G[s + 'ToeBase'] = Yaw * X(tg - np.clip(p.get('orteils', max(tg, 0)), -20, 38))
            L[s + 'UpLeg'] = G['Hips'].inv() * G[s + 'UpLeg']
            L[s + 'Leg'] = G[s + 'UpLeg'].inv() * G[s + 'Leg']
            L[s + 'Foot'] = G[s + 'Leg'].inv() * G[s + 'Foot']
            L[s + 'ToeBase'] = G[s + 'Foot'].inv() * G[s + 'ToeBase']
        return L, dep

    def matrices(self, L, dep):
        """Matrices de déformation (os x 4 x 4)."""
        M = {}
        for n in NOMS:
            m = np.eye(4)
            m[:3, :3] = L.get(n, I_).as_matrix()
            m[:3, 3] = self.J[n] - m[:3, :3] @ self.J[n]
            if n == 'Hips':
                m[:3, 3] += dep
            M[n] = m if PARENT[n] is None else M[PARENT[n]] @ m
        return np.stack([M[n] for n in NOMS])


def melange(a, b, k):
    """Interpolation de deux rotations."""
    return a * Ro.from_rotvec((a.inv() * b).as_rotvec() * k)
