package com.memebear.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.util.Mth;
import org.joml.Matrix3f;
import org.joml.Matrix4f;

import java.util.Arrays;

/**
 * Malha + pose por osso (rotação euler em torno do pivô + deslocamento).
 * Ossos podem ter pai (o índice do pai deve ser menor que o do filho).
 * Skinning linear (até 4 ossos por vértice) feito na CPU, uma vez por vértice.
 */
public final class SkinnedMesh {
    public final MeshData mesh;
    public final int nb;
    public final float[] rx, ry, rz, ox, oy, oz;
    private final int[] parent;
    private final float[] a, t;          // transformação global por osso: p' = A·p + t
    private final float[] vPos, vNrm;

    public SkinnedMesh(MeshData mesh, int[] parent) {
        this.mesh = mesh;
        this.nb = mesh.boneCount;
        this.parent = parent;
        rx = new float[nb]; ry = new float[nb]; rz = new float[nb];
        ox = new float[nb]; oy = new float[nb]; oz = new float[nb];
        a = new float[nb * 9]; t = new float[nb * 3];
        vPos = new float[mesh.vertCount * 3];
        vNrm = new float[mesh.vertCount * 3];
    }

    public void clearPose() {
        Arrays.fill(rx, 0); Arrays.fill(ry, 0); Arrays.fill(rz, 0);
        Arrays.fill(ox, 0); Arrays.fill(oy, 0); Arrays.fill(oz, 0);
    }

    /** Calcula as matrizes globais e aplica o skinning. Chamar após preencher rx/ry/rz/ox/oy/oz. */
    public void update() {
        final float[] piv = mesh.pivots;
        for (int b = 0; b < nb; b++) {
            float cx = Mth.cos(rx[b]), sx = Mth.sin(rx[b]);
            float cy = Mth.cos(ry[b]), sy = Mth.sin(ry[b]);
            float cz = Mth.cos(rz[b]), sz = Mth.sin(rz[b]);
            // R = Rz * Ry * Rx
            float r0 = cz * cy, r1 = cz * sy * sx - sz * cx, r2 = cz * sy * cx + sz * sx;
            float r3 = sz * cy, r4 = sz * sy * sx + cz * cx, r5 = sz * sy * cx - cz * sx;
            float r6 = -sy,     r7 = cy * sx,                r8 = cy * cx;
            float px = piv[b * 3], py = piv[b * 3 + 1], pz = piv[b * 3 + 2];
            // local: p' = R·p + (c - R·c + o)
            float tx = px - (r0 * px + r1 * py + r2 * pz) + ox[b];
            float ty = py - (r3 * px + r4 * py + r5 * pz) + oy[b];
            float tz = pz - (r6 * px + r7 * py + r8 * pz) + oz[b];
            int i = b * 9, j = b * 3, p = parent[b];
            if (p < 0) {
                a[i] = r0; a[i + 1] = r1; a[i + 2] = r2;
                a[i + 3] = r3; a[i + 4] = r4; a[i + 5] = r5;
                a[i + 6] = r6; a[i + 7] = r7; a[i + 8] = r8;
                t[j] = tx; t[j + 1] = ty; t[j + 2] = tz;
            } else {
                int pi = p * 9, pj = p * 3;
                // global = parent ∘ local
                a[i]     = a[pi] * r0 + a[pi + 1] * r3 + a[pi + 2] * r6;
                a[i + 1] = a[pi] * r1 + a[pi + 1] * r4 + a[pi + 2] * r7;
                a[i + 2] = a[pi] * r2 + a[pi + 1] * r5 + a[pi + 2] * r8;
                a[i + 3] = a[pi + 3] * r0 + a[pi + 4] * r3 + a[pi + 5] * r6;
                a[i + 4] = a[pi + 3] * r1 + a[pi + 4] * r4 + a[pi + 5] * r7;
                a[i + 5] = a[pi + 3] * r2 + a[pi + 4] * r5 + a[pi + 5] * r8;
                a[i + 6] = a[pi + 6] * r0 + a[pi + 7] * r3 + a[pi + 8] * r6;
                a[i + 7] = a[pi + 6] * r1 + a[pi + 7] * r4 + a[pi + 8] * r7;
                a[i + 8] = a[pi + 6] * r2 + a[pi + 7] * r5 + a[pi + 8] * r8;
                t[j]     = a[pi] * tx + a[pi + 1] * ty + a[pi + 2] * tz + t[pj];
                t[j + 1] = a[pi + 3] * tx + a[pi + 4] * ty + a[pi + 5] * tz + t[pj + 1];
                t[j + 2] = a[pi + 6] * tx + a[pi + 7] * ty + a[pi + 8] * tz + t[pj + 2];
            }
        }
        final float[] pos = mesh.pos, nrm = mesh.normal, w = mesh.weight;
        final byte[] bi = mesh.boneIdx;
        for (int v = 0; v < mesh.vertCount; v++) {
            float px = pos[v * 3], py = pos[v * 3 + 1], pz = pos[v * 3 + 2];
            float nx = nrm[v * 3], ny = nrm[v * 3 + 1], nz = nrm[v * 3 + 2];
            float X = 0, Y = 0, Z = 0, NX = 0, NY = 0, NZ = 0;
            for (int k = 0; k < 4; k++) {
                float wt = w[v * 4 + k];
                if (wt <= 0.0F) continue;
                int b = bi[v * 4 + k], m = b * 9, j = b * 3;
                X += wt * (a[m] * px + a[m + 1] * py + a[m + 2] * pz + t[j]);
                Y += wt * (a[m + 3] * px + a[m + 4] * py + a[m + 5] * pz + t[j + 1]);
                Z += wt * (a[m + 6] * px + a[m + 7] * py + a[m + 8] * pz + t[j + 2]);
                NX += wt * (a[m] * nx + a[m + 1] * ny + a[m + 2] * nz);
                NY += wt * (a[m + 3] * nx + a[m + 4] * ny + a[m + 5] * nz);
                NZ += wt * (a[m + 6] * nx + a[m + 7] * ny + a[m + 8] * nz);
            }
            float len = Mth.sqrt(NX * NX + NY * NY + NZ * NZ);
            if (len > 1.0E-6F) { NX /= len; NY /= len; NZ /= len; }
            vPos[v * 3] = X; vPos[v * 3 + 1] = Y; vPos[v * 3 + 2] = Z;
            vNrm[v * 3] = NX; vNrm[v * 3 + 1] = NY; vNrm[v * 3 + 2] = NZ;
        }
    }

    public void render(PoseStack.Pose pose, VertexConsumer vc, int light, int overlay,
                       float r, float g, float b, float al) {
        Matrix4f pm = pose.pose();
        Matrix3f nm = pose.normal();
        final int[] q = mesh.quads, cv = mesh.cornerVert;
        final float[] uv = mesh.cornerUv;
        for (int i = 0; i < q.length; i++) {
            int c = q[i], v = cv[c];
            vc.vertex(pm, vPos[v * 3], vPos[v * 3 + 1], vPos[v * 3 + 2])
                    .color(r, g, b, al)
                    .uv(uv[c * 2], uv[c * 2 + 1])
                    .overlayCoords(overlay)
                    .uv2(light)
                    .normal(nm, vNrm[v * 3], vNrm[v * 3 + 1], vNrm[v * 3 + 2])
                    .endVertex();
        }
    }
}
