"""Base humaine : maillage, formes, squelette et poids de MakeHuman (données CC0), empaquetés dans base.npz.
`python base.py <dossier makehuman/data>` recrée base.npz ; le reste du code n'utilise que ce fichier."""
import glob
import json
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
NPZ = os.path.join(HERE, 'base.npz')
MACRO = 'macrodetails/'


def pack(data):
    V, UV, F, FT, G, names = [], [], [], [], [], []
    for line in open(data + '/3dobjs/base.obj'):
        w = line.split()
        if not w:
            continue
        if w[0] == 'v':
            V.append([float(x) for x in w[1:4]])
        elif w[0] == 'vt':
            UV.append([float(x) for x in w[1:3]])
        elif w[0] == 'g':
            if w[1] not in names:
                names.append(w[1])
            g = names.index(w[1])
        elif w[0] == 'f':
            a = [x.split('/') for x in w[1:]]
            a += a[-1:] * (4 - len(a))
            F.append([int(x[0]) - 1 for x in a])
            FT.append([int(x[1]) - 1 for x in a])
            G.append(g)
    out = dict(V=np.float32(V), UV=np.float32(UV), F=np.int32(F), FT=np.int32(FT), G=np.int16(G), names=np.array(names))
    keep = [f for f in glob.glob(data + '/targets/**/*.target', recursive=True)
            if not any(k in f for k in ('/african/', '/asian/', '-baby', '-child', '-old', '/genitals/', '/asym/', '/measure/', '/bodyshapes/'))]
    tn, ti, td, tp = [], [], [], [0]
    for f in sorted(keep):
        n = 0
        for line in open(f):
            w = line.split()
            if len(w) == 4 and w[0] != '#':
                ti.append(int(w[0]))
                td.append([float(x) for x in w[1:]])
                n += 1
        tn.append(os.path.relpath(f, data + '/targets')[:-7])
        tp.append(tp[-1] + n)
    out.update(tn=np.array(tn), ti=np.uint16(ti), td=np.float16(td), tp=np.int32(tp))
    rig = json.load(open(data + '/rigs/default.mhskel'))
    w = json.load(open(data + '/rigs/default_weights.mhw'))['weights']
    out['rig'] = np.array(json.dumps({'bones': rig['bones'], 'joints': rig['joints'], 'weights': w}))
    # mouvements du visage : une rotation par os et par mouvement
    tete, mouv = open(data + '/poseunits/face-poseunits.bvh').read().split('MOTION')
    os_ = [l.split()[1] for l in tete.split('\n') if l.split()[:1] in (['ROOT'], ['JOINT'])]
    M = np.array([[float(x) for x in l.split()] for l in mouv.strip().split('\n')[2:]])
    out['mvt_os'] = np.array(os_)
    out['mvt'] = np.float32(M[:, 3:].reshape(len(M), -1, 3))
    out['mvt_noms'] = np.array(json.load(open(data + '/poseunits/face-poseunits.json'))['framemapping'])
    np.savez_compressed(NPZ, **out)
    print(len(V), 'sommets', len(F), 'faces', len(tn), 'formes', os.path.getsize(NPZ) // 1024, 'Ko')


class Base:
    def __init__(self):
        d = np.load(NPZ)
        self.V, self.UV, self.F, self.FT, self.G = (d[k] for k in ('V', 'UV', 'F', 'FT', 'G'))
        self.names = list(d['names'])
        self.ti, self.td, self.tp = d['ti'].astype(np.int64), d['td'].astype(np.float32), d['tp']
        self.tn = {n: i for i, n in enumerate(d['tn'])}
        self.rig = json.loads(str(d['rig']))
        r = np.radians(d['mvt'])
        self.mvt = {n: self._rotvec(r[i]) for i, n in enumerate(d['mvt_noms'])}
        self.mvt_os = list(d['mvt_os'])
        self._poids = None

    @staticmethod
    def _rotvec(e):
        """Angles X, Y, Z (R = Rx Ry Rz) -> vecteur rotation."""
        from scipy.spatial.transform import Rotation
        return Rotation.from_euler('XYZ', e).as_rotvec()

    def poids(self):
        """Matrice creuse sommets x os."""
        if self._poids is None:
            from scipy.sparse import coo_matrix, diags
            noms = list(self.rig['bones'])
            i, j, w = [], [], []
            for b, l in self.rig['weights'].items():
                a = np.array(l)
                i.append(a[:, 0].astype(int)); j.append(np.full(len(a), noms.index(b))); w.append(a[:, 1])
            m = coo_matrix((np.concatenate(w), (np.concatenate(i), np.concatenate(j))), (len(self.V), len(noms))).tocsr()
            s = np.asarray(m.sum(1)).ravel()
            self._poids = noms, diags(1 / np.maximum(s, 1e-9)) @ m, s > 1e-6
        return self._poids

    def articulation(self, V, nom, bout='head'):
        return V[self.rig['joints'][self.rig['bones'][nom][bout]]].mean(0)

    def poser(self, V, rot):
        """Applique des rotations d'os {nom: vecteur rotation} au corps V (repère Blender)."""
        from scipy.spatial.transform import Rotation
        noms, W, ok = self.poids()
        B_ = self.rig['bones']
        G = {}

        def monde(n):
            if n not in G:
                p = B_[n]['parent']
                A = monde(p) if p else np.eye(4)
                if n in rot and np.abs(rot[n]).max() > 1e-6:
                    h = self.articulation(V, n)
                    M = np.eye(4)
                    M[:3, :3] = Rotation.from_rotvec(rot[n]).as_matrix()
                    M[:3, 3] = h - M[:3, :3] @ h
                    A = A @ M
                G[n] = A
            return G[n]
        T = np.stack([monde(n) for n in noms]).reshape(len(noms), 16)
        S = (W @ T).reshape(-1, 4, 4)
        out = np.einsum('ijk,ik->ij', S[:, :3, :3], V) + S[:, :3, 3]
        return np.where(ok[:, None], out, V)

    def mouvements(self, d):
        """Mélange de mouvements du visage {nom: force} -> rotations d'os."""
        R = sum(self.mvt[n] * k for n, k in d.items())
        return {self.mvt_os[i]: R[i] for i in range(len(R)) if np.abs(R[i]).max() > 1e-5}

    def target(self, name):
        i = self.tn[name]
        a, b = self.tp[i], self.tp[i + 1]
        return self.ti[a:b], self.td[a:b]

    def add(self, V, name, k):
        """Ajoute la forme `name` ; un nom sans l-/r- précisé par « * » s'applique des deux côtés."""
        for n in ([name.replace('*', 'l'), name.replace('*', 'r')] if '*' in name else [name]):
            i, d = self.target(n)
            np.add.at(V, i, d * k)
        return V

    def shape(self, sex='male', muscle=1.0, weight=.5, ideal=.5, height=.0, formes={}):
        V = self.V.copy()
        self.add(V, f'{MACRO}caucasian-{sex}-young', 1)
        for m, mk in (('averagemuscle', 1 - muscle), ('maxmuscle', muscle)):
            for w, wk in (('averageweight', 1 - abs(weight * 2 - 1)), ('maxweight', max(0, weight * 2 - 1)), ('minweight', max(0, 1 - weight * 2))):
                k = mk * wk
                if k > 1e-6:
                    self.add(V, f'{MACRO}universal-{sex}-young-{m}-{w}', k)
                    self.add(V, f'{MACRO}proportions/{sex}-young-{m}-{w}-idealproportions', k * ideal)
                    if height:
                        self.add(V, f'{MACRO}height/{sex}-young-{m}-{w}-{"max" if height > 0 else "min"}height', k * abs(height))
        for n, k in formes.items():
            if k < 0:
                for a, b in (('incr', 'decr'), ('up', 'down'), ('forward', 'backward'), ('out', 'in'), ('convex', 'concave')):
                    if n.endswith(a):
                        n, k = n[:-len(a)] + b, -k
                        break
            self.add(V, n, k)
        return V


def world(V):
    """Repère MakeHuman (dm, Y en haut) -> Blender (m, Z en haut, visage vers -Y)."""
    return np.stack([V[..., 0], -V[..., 2], V[..., 1]], -1) * .1


if __name__ == '__main__':
    pack(sys.argv[1])
