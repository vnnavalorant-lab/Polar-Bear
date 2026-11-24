"""OBJ do urso sentado -> assets/memebear/mesh/meme_polar_bear.bin (+ textura 1024).
Uso:  python3 export_sit.py caminho/para/pasta_com_obj_e_png  saida_dir
"""
import sys, glob, os
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from mesh_tools import compute_weights, write_mesh

src = sys.argv[1]; out = sys.argv[2]
obj = glob.glob(os.path.join(src, '*.obj'))[0]; png = glob.glob(os.path.join(src, '*.png'))[0]
V, VT, VN, Q = [], [], [], []
for l in open(obj):
    p = l.split()
    if not p: continue
    if p[0] == 'v': V.append(list(map(float, p[1:4])))
    elif p[0] == 'vt': VT.append(list(map(float, p[1:3])))
    elif p[0] == 'vn': VN.append(list(map(float, p[1:4])))
    elif p[0] == 'f': Q.append([tuple(int(i) - 1 if i else -1 for i in t.split('/')) for t in p[1:]])
V = np.array(V); VT = np.array(VT); VN = np.array(VN)
assert all(len(q) == 4 for q in Q)
SHIFT = np.array([0.30, 0.584, -0.15])           # corpo centralizado, pés em y = 0
V = V + SHIFT
S = lambda a: np.array(a, float) + SHIFT
bones = [  # nome, pivô, ponta, raio, fade
    ('body',      S([-0.20, 0.00, 0.00]), S([-0.20, 0.00, 0.00]), 9.9, (0, 1)),
    ('head',      S([-0.55, 0.15, 0.30]), S([-0.55, 0.50, 0.70]), 0.34, (-0.05, 0.35)),
    ('front_a',   S([-0.35, 0.05, 0.35]), S([-0.33, -0.55, 0.46]), 0.20, (0, 0.55)),
    ('front_b',   S([-0.62, 0.05, 0.20]), S([-0.62, -0.55, 0.13]), 0.20, (0, 0.55)),
    ('hind_c',    S([-0.55, -0.25, -0.15]), S([-0.73, -0.55, -0.27]), 0.24, (0, 0.55)),
    ('hind_e',    S([0.10, -0.20, 0.00]), S([0.19, -0.55, 0.11]), 0.20, (0, 0.55)),
    ('long_limb', S([0.25, -0.35, -0.45]), S([0.90, -0.50, -0.65]), 0.30, (0, 0.55)),
]
bidx, w4 = compute_weights(V, bones)
# normais por vértice = média das normais dos corners
nrm = np.zeros_like(V); cnt = np.zeros(len(V))
ck = {}; cvert = []; cuv = []; quads = []
for q in Q:
    ids = []
    for (vi, ti, ni) in q:
        if ni >= 0: nrm[vi] += VN[ni]
        k = (vi, ti)
        if k not in ck:
            ck[k] = len(cvert); cvert.append(vi); cuv.append((VT[ti][0], 1.0 - VT[ti][1]))
        ids.append(ck[k])
    quads.append(ids)
nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
os.makedirs(out, exist_ok=True)
n = write_mesh(os.path.join(out, 'meme_polar_bear.bin'), [b[1] for b in bones], V, nrm, bidx, w4, cvert, cuv, quads)
Image.open(png).convert('RGB').resize((1024, 1024), Image.LANCZOS).save(os.path.join(out, 'meme_polar_bear.png'), optimize=True)
print('ok', n, 'bytes;', len(V), 'verts;', len(quads), 'quads')
