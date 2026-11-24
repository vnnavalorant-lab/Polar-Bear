package com.memebear.client;

import com.memebear.MemeBearMod;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.ResourceManager;

import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.io.IOException;
import java.io.InputStream;

/**
 * Malha com skinning (formato v2, gerado por tools/export_*.py).
 * Big-endian: magic 'MBR2', nBones, pivots[nBones*3];
 * nVerts × (pos3, normal3, boneIdx4(byte), weight4(float));
 * nCorners × (vertex int, u, v);  nQuads × 4 corners (triângulo = último corner repetido).
 */
public final class MeshData {
    public final int boneCount;
    public final float[] pivots;
    public final int vertCount;
    public final float[] pos, normal, weight;
    public final byte[] boneIdx;
    public final int cornerCount;
    public final int[] cornerVert;
    public final float[] cornerUv;
    public final int[] quads;

    private MeshData(int boneCount, float[] pivots, int vertCount, float[] pos, float[] normal,
                     byte[] boneIdx, float[] weight, int cornerCount, int[] cornerVert,
                     float[] cornerUv, int[] quads) {
        this.boneCount = boneCount; this.pivots = pivots; this.vertCount = vertCount;
        this.pos = pos; this.normal = normal; this.boneIdx = boneIdx; this.weight = weight;
        this.cornerCount = cornerCount; this.cornerVert = cornerVert; this.cornerUv = cornerUv;
        this.quads = quads;
    }

    public static MeshData load(ResourceManager rm, String path) {
        ResourceLocation file = new ResourceLocation(MemeBearMod.MODID, path);
        try (InputStream raw = rm.getResourceOrThrow(file).open();
             DataInputStream in = new DataInputStream(new BufferedInputStream(raw, 1 << 16))) {
            if (in.readInt() != 0x4D425232) throw new IOException("Formato de malha invalido: " + file);
            int nb = in.readInt();
            float[] piv = new float[nb * 3];
            for (int i = 0; i < piv.length; i++) piv[i] = in.readFloat();

            int nv = in.readInt();
            float[] pos = new float[nv * 3], nrm = new float[nv * 3], w = new float[nv * 4];
            byte[] bi = new byte[nv * 4];
            for (int v = 0; v < nv; v++) {
                for (int k = 0; k < 3; k++) pos[v * 3 + k] = in.readFloat();
                for (int k = 0; k < 3; k++) nrm[v * 3 + k] = in.readFloat();
                for (int k = 0; k < 4; k++) bi[v * 4 + k] = in.readByte();
                for (int k = 0; k < 4; k++) w[v * 4 + k] = in.readFloat();
            }
            int nc = in.readInt();
            int[] cv = new int[nc];
            float[] cuv = new float[nc * 2];
            for (int c = 0; c < nc; c++) {
                cv[c] = in.readInt();
                cuv[c * 2] = in.readFloat();
                cuv[c * 2 + 1] = in.readFloat();
            }
            int nq = in.readInt();
            int[] q = new int[nq * 4];
            for (int i = 0; i < q.length; i++) q[i] = in.readInt();
            return new MeshData(nb, piv, nv, pos, nrm, bi, w, nc, cv, cuv, q);
        } catch (IOException e) {
            throw new RuntimeException("Falha ao carregar " + file, e);
        }
    }
}
