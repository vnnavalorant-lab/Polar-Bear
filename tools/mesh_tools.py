"""Utilidades comuns: pesos de skinning e escrita do formato binário v2 usado pelo mod.

Formato (big-endian):
  int magic 'MBR2', int nBones, float pivots[nBones*3]
  int nVerts, por vértice: float pos[3], float normal[3], byte bone[4], float weight[4]
  int nCorners, por corner: int vertex, float u, float v   (v para baixo, convenção do Minecraft)
  int nQuads, int corner[4]   (triângulos viram quads repetindo o último corner)
"""
import numpy as np, struct

def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)

def seg_t_d(P, a, b):
    """parâmetro t (não-clampado) e distância de cada ponto de P ao segmento a-b."""
    ab = b - a; L = ab @ ab
    t = (P - a) @ ab / L
    q = a + np.clip(t, 0, 1)[:, None] * ab
    return t, np.linalg.norm(P - q, axis=1)

def compute_weights(P, bones, base_body=0.12):
    """bones: lista de (nome, pivô, ponta, raio, fade) — o osso 0 é o corpo (raiz).
    fade = (e0, e1): quanto do início do osso se mistura com o corpo."""
    W = np.zeros((len(P), len(bones)))
    W[:, 0] = base_body
    for bi in range(1, len(bones)):
        _, a, b, R, (e0, e1) = bones[bi]
        t, d = seg_t_d(P, np.asarray(a, float), np.asarray(b, float))
        W[:, bi] = np.clip(1 - d / R, 0, None) ** 2 * smoothstep(e0, e1, t) * 3.0
    W /= W.sum(1, keepdims=True)
    idx = np.argsort(-W, 1)[:, :4]
    w4 = np.take_along_axis(W, idx, 1)
    w4 /= w4.sum(1, keepdims=True)
    return idx.astype(np.int8), w4.astype(np.float32)

def write_mesh(path, pivots, pos, nrm, bidx, w4, corner_vert, corner_uv, quads):
    out = bytearray()
    out += struct.pack('>ii', 0x4D425232, len(pivots))
    for p in pivots: out += struct.pack('>fff', *map(float, p))
    out += struct.pack('>i', len(pos))
    for i in range(len(pos)):
        out += struct.pack('>ffffff', *map(float, pos[i]), *map(float, nrm[i]))
        out += struct.pack('>bbbb', *[int(x) for x in bidx[i]])
        out += struct.pack('>ffff', *[float(x) for x in w4[i]])
    out += struct.pack('>i', len(corner_vert))
    for i in range(len(corner_vert)):
        out += struct.pack('>iff', int(corner_vert[i]), float(corner_uv[i][0]), float(corner_uv[i][1]))
    out += struct.pack('>i', len(quads))
    for q in quads: out += struct.pack('>iiii', *[int(x) for x in q])
    open(path, 'wb').write(out)
    return len(out)
