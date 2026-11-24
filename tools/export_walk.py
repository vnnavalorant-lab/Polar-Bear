"""OBJ gigante do urso quadrúpede (milhões de triângulos) -> malha leve + textura baked.

Passos: (1) extrai v/vt/f com awk; (2) decimação (~16k triângulos); (3) atlas de células 8x8
(1 triângulo por célula, 128x128 células = textura 1024x1024); (4) bake da textura original
(vértice original mais próximo); (5) esqueleto de 10 ossos + pesos; (6) grava o .bin v2.

Uso:  python3 export_walk.py pasta_com_obj_e_png  saida_dir
Requer: numpy pandas pillow scipy trimesh fast_simplification  (e awk)
(o pacote xatlas não é usado: o atlas por células dispensa unwrap.)
"""
import sys, glob, os, subprocess, tempfile
import numpy as np, pandas as pd, trimesh, fast_simplification as fs
from PIL import Image
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
from mesh_tools import compute_weights, write_mesh

src, out = sys.argv[1], sys.argv[2]
obj = glob.glob(os.path.join(src, '*.obj'))[0]; png = glob.glob(os.path.join(src, '*.png'))[0]
os.makedirs(out, exist_ok=True); tmp = tempfile.mkdtemp()
Image.MAX_IMAGE_PIXELS = None

# (1) extração rápida
subprocess.check_call(['awk', f'''
/^v /{{print $2,$3,$4 > "{tmp}/v.txt"}}
/^vt /{{print $2,$3 > "{tmp}/vt.txt"}}
/^f /{{gsub("/"," "); print $2,$3,$4,$5,$6,$7,$8,$9,$10 > "{tmp}/f.txt"}}''', obj])
V = pd.read_csv(f'{tmp}/v.txt', sep=' ', header=None, dtype=np.float32).values
VT = pd.read_csv(f'{tmp}/vt.txt', sep=' ', header=None, dtype=np.float32).values
F = pd.read_csv(f'{tmp}/f.txt', sep=' ', header=None, dtype=np.int32).values - 1   # (v,vt,vn) x3

# cor por vértice original, a partir da textura
tex = np.asarray(Image.open(png).convert('RGB')); H, W = tex.shape[:2]
colV = np.zeros((len(V), 3), np.uint8)
for c in range(3):
    vi, ti = F[:, c * 3], F[:, c * 3 + 1]
    x = np.clip((VT[ti, 0] * W).astype(np.int32), 0, W - 1)
    y = np.clip(((1 - VT[ti, 1]) * H).astype(np.int32), 0, H - 1)
    colV[vi] = tex[y, x]
del tex

# (2) decimação + limpeza
dv, df = fs.simplify(V, np.ascontiguousarray(F[:, [0, 3, 6]]), target_reduction=0.995, agg=7)
m = trimesh.Trimesh(dv, df, process=True)
m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
dv = np.asarray(m.vertices, np.float32); df = np.asarray(m.faces, np.int64)
SHIFT = np.array([0, 0.667, 0], np.float32)         # pés em y = 0

fn = np.cross(dv[df[:, 1]] - dv[df[:, 0]], dv[df[:, 2]] - dv[df[:, 0]])
vn = np.zeros_like(dv)
for k in range(3): np.add.at(vn, df[:, k], fn)
vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
if (vn * (dv - dv.mean(0))).sum() < 0: vn = -vn; df = df[:, [0, 2, 1]]

# (3)+(4) atlas de células e bake
R, S, G, off = 1024, 8, 128, 0.5
assert len(df) <= G * G, f'triângulos demais: {len(df)}'
fi = np.arange(len(df)); cx = (fi % G) * S; cy = (fi // G) * S
c_uv = np.zeros((len(df), 3, 2), np.float32)
c_uv[:, 0] = np.stack([cx + off, cy + off], 1)
c_uv[:, 1] = np.stack([cx + S - off, cy + off], 1)
c_uv[:, 2] = np.stack([cx + off, cy + S - off], 1)
jj, ii = np.meshgrid(np.arange(S), np.arange(S), indexing='ij')
l1 = np.clip((ii.ravel() + 0.5 - off) / (S - 2 * off), 0, 1)
l2 = np.clip((jj.ravel() + 0.5 - off) / (S - 2 * off), 0, 1)
l0 = np.clip(1 - l1 - l2, 0, 1); s = l0 + l1 + l2; l0 /= s; l1 /= s; l2 /= s
tree = cKDTree(V); img = np.zeros((R, R, 3), np.uint8)
for a in range(0, len(df), 2000):
    b = min(a + 2000, len(df)); f = df[a:b]
    pos = (l0[None, :, None] * dv[f[:, 0]][:, None] + l1[None, :, None] * dv[f[:, 1]][:, None]
           + l2[None, :, None] * dv[f[:, 2]][:, None]).reshape(-1, 3)
    _, nn = tree.query(pos)
    X = cx[a:b][:, None] + ii.ravel()[None]; Y = cy[a:b][:, None] + jj.ravel()[None]
    img[Y.ravel(), X.ravel()] = colV[nn]
Image.fromarray(img).save(os.path.join(out, 'meme_polar_bear_walk.png'), optimize=True)

# (5) esqueleto (índices usados em MemeBearModel.java)
def L(x, y, z): return np.array([x, y, z], float) + SHIFT
fl, fw = (0.0, 0.5), (-0.2, 0.35)
bones = [
    ('body', L(0, 0, 0), L(0, 0, 0), 9.9, (0, 1)),
    ('head', L(0, 0.28, 0.50), L(0, 0.45, 0.92), 0.34, (-0.05, 0.35)),
    ('fl_upper', L(-0.24, 0.05, 0.23), L(-0.24, -0.30, 0.23), 0.17, fl),
    ('fl_lower', L(-0.24, -0.30, 0.23), L(-0.25, -0.66, 0.28), 0.16, fw),
    ('fr_upper', L(0.24, 0.05, 0.23), L(0.24, -0.30, 0.23), 0.17, fl),
    ('fr_lower', L(0.24, -0.30, 0.23), L(0.25, -0.66, 0.28), 0.16, fw),
    ('hl_upper', L(-0.25, 0.05, -0.58), L(-0.25, -0.30, -0.69), 0.17, fl),
    ('hl_lower', L(-0.25, -0.30, -0.69), L(-0.26, -0.66, -0.70), 0.16, fw),
    ('hr_upper', L(0.25, 0.05, -0.58), L(0.25, -0.30, -0.69), 0.17, fl),
    ('hr_lower', L(0.25, -0.30, -0.69), L(0.26, -0.66, -0.70), 0.16, fw),
]
P = dv + SHIFT
bidx, w4 = compute_weights(P, bones)
# (6) grava
n = write_mesh(os.path.join(out, 'meme_polar_bear_walk.bin'), [b[1] for b in bones], P, vn, bidx, w4,
               corner_vert=df.reshape(-1), corner_uv=c_uv.reshape(-1, 2) / R,
               quads=[(3 * i, 3 * i + 1, 3 * i + 2, 3 * i + 2) for i in range(len(df))])
print('ok', n, 'bytes;', len(P), 'verts;', len(df), 'tris')
