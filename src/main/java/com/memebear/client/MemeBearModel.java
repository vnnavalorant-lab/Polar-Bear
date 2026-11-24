package com.memebear.client;

import com.memebear.entity.MemePolarBear;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import net.minecraft.client.model.EntityModel;
import net.minecraft.util.Mth;

/**
 * Dois modelos em um:
 *  - SENTADO (meme): usado parado (idle) — respiração, cabeça e pata esticada balançando.
 *  - QUADRÚPEDE: usado enquanto o urso anda — caminhada diagonal com joelhos.
 * A troca é decidida pela entidade (MemePolarBear#isWalkingModel).
 *
 * Eixos dos dois modelos: frente = +Z, cima = +Y, pés em y = 0 (unidades = blocos).
 */
public class MemeBearModel extends EntityModel<MemePolarBear> {

    // ---- ossos do modelo sentado (ordem de tools/export_sit.py)
    private static final int S_BODY = 0, S_HEAD = 1, S_FRONT_A = 2, S_FRONT_B = 3,
            S_HIND_C = 4, S_HIND_E = 5, S_LONG = 6;
    // ---- ossos do quadrúpede (ordem de tools/export_walk.py)
    private static final int Q_BODY = 0, Q_HEAD = 1, Q_FLU = 2, Q_FLL = 3, Q_FRU = 4, Q_FRL = 5,
            Q_HLU = 6, Q_HLL = 7, Q_HRU = 8, Q_HRL = 9;

    private static final float DEG = Mth.DEG_TO_RAD;

    private final SkinnedMesh sit;
    private final SkinnedMesh walk;
    private boolean walkingActive;

    public MemeBearModel(MeshData sitData, MeshData walkData) {
        this.sit = new SkinnedMesh(sitData, new int[]{-1, -1, -1, -1, -1, -1, -1});
        // pais: cabeça e coxas/ombros -> corpo; canelas -> osso de cima da mesma perna
        this.walk = new SkinnedMesh(walkData, new int[]{-1, 0, 0, Q_FLU, 0, Q_FRU, 0, Q_HLU, 0, Q_HRU});
    }

    @Override
    public void setupAnim(MemePolarBear entity, float limbSwing, float limbSwingAmount,
                          float ageInTicks, float netHeadYaw, float headPitch) {
        walkingActive = entity.isWalkingModel();
        float yaw = -Mth.clamp(netHeadYaw, -40.0F, 40.0F) * DEG;
        float pitch = Mth.clamp(headPitch, -25.0F, 25.0F) * DEG;
        if (walkingActive) animateWalk(limbSwing, limbSwingAmount, ageInTicks, yaw, pitch);
        else animateIdle(ageInTicks, yaw, pitch);
    }

    // ------------------------------------------------------------------ IDLE (sentado)
    private void animateIdle(float age, float yaw, float pitch) {
        SkinnedMesh m = sit;
        m.clearPose();
        float breathe = Mth.sin(age * 0.09F);
        m.oy[S_BODY] = breathe * 0.008F;
        m.rx[S_HEAD] = breathe * 0.025F + pitch;
        m.ry[S_HEAD] = Mth.sin(age * 0.031F) * 0.06F + yaw;
        m.rx[S_FRONT_A] = Mth.sin(age * 0.050F) * 0.015F;
        m.rx[S_FRONT_B] = Mth.sin(age * 0.050F + 1.7F) * 0.015F;
        m.rx[S_HIND_C] = Mth.sin(age * 0.043F + 1.0F) * 0.020F;
        m.ry[S_LONG] = Mth.sin(age * 0.070F) * 0.10F;
        m.update();
    }

    // ------------------------------------------------------------------ WALK (quadrúpede)
    private void animateWalk(float limbSwing, float limbSwingAmount, float age, float yaw, float pitch) {
        SkinnedMesh m = walk;
        m.clearPose();
        float moveAmt = Mth.clamp(limbSwingAmount * 1.5F, 0.0F, 1.0F);   // 0 = parado em pé, 1 = andando
        float idle = 1.0F - moveAmt * 0.85F;
        float cyc = limbSwing * 0.55F;
        float breathe = Mth.sin(age * 0.09F);

        // parado em pé (antes de voltar a sentar): respiração e cabeça balançando
        m.oy[Q_BODY] = breathe * 0.006F * idle;
        m.rx[Q_HEAD] = breathe * 0.020F * idle;
        m.ry[Q_HEAD] = Mth.sin(age * 0.031F) * 0.08F * idle;

        // marcha diagonal: pata dianteira esquerda + traseira direita em fase; as outras em oposição
        legs(m, Q_FLU, Q_FLL, cyc, 0.0F, 0.42F, 0.50F, moveAmt);
        legs(m, Q_HRU, Q_HRL, cyc, 0.0F, 0.38F, 0.40F, moveAmt);
        legs(m, Q_FRU, Q_FRL, cyc, Mth.PI, 0.42F, 0.50F, moveAmt);
        legs(m, Q_HLU, Q_HLL, cyc, Mth.PI, 0.38F, 0.40F, moveAmt);

        m.oy[Q_BODY] += Math.abs(Mth.cos(cyc)) * 0.03F * moveAmt;       // sobe/desce a cada passo
        m.rz[Q_BODY] = Mth.sin(cyc) * 0.035F * moveAmt;                  // balanço lateral do peso
        m.ry[Q_HEAD] += Mth.sin(cyc) * 0.08F * moveAmt;
        m.rx[Q_HEAD] -= Math.abs(Mth.cos(cyc)) * 0.03F * moveAmt;

        // olhar da entidade
        m.rx[Q_HEAD] += pitch;
        m.ry[Q_HEAD] += yaw;
        m.update();
    }

    /** upper: oscila em torno do ombro/quadril; lower: dobra o joelho durante o avanço da pata. */
    private static void legs(SkinnedMesh m, int upper, int lower, float cyc, float phase,
                             float swing, float flex, float walk) {
        float a = cyc + phase;
        m.rx[upper] += Mth.sin(a) * swing * walk;
        m.rx[lower] += Math.max(0.0F, -Mth.cos(a)) * flex * walk;
    }

    // ------------------------------------------------------------------ render
    @Override
    public void renderToBuffer(PoseStack poseStack, VertexConsumer consumer, int packedLight,
                               int packedOverlay, float r, float g, float b, float a) {
        poseStack.pushPose();
        // desfaz scale(-1,-1,1) + translate(0,-1.501,0) do LivingEntityRenderer
        poseStack.translate(0.0F, 1.501F, 0.0F);
        poseStack.scale(-1.0F, -1.0F, 1.0F);
        // os modelos olham para +Z; o renderer vanilla assume frente em -Z
        poseStack.mulPose(Axis.YP.rotationDegrees(180.0F));
        (walkingActive ? walk : sit).render(poseStack.last(), consumer, packedLight, packedOverlay, r, g, b, a);
        poseStack.popPose();
    }
}
