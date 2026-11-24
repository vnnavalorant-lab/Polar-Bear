package com.memebear.client;

import com.memebear.MemeBearMod;
import com.memebear.entity.MemePolarBear;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.resources.ResourceLocation;

public class MemeBearRenderer extends MobRenderer<MemePolarBear, MemeBearModel> {
    private static final ResourceLocation TEX_SIT =
            new ResourceLocation(MemeBearMod.MODID, "textures/entity/meme_polar_bear.png");
    private static final ResourceLocation TEX_WALK =
            new ResourceLocation(MemeBearMod.MODID, "textures/entity/meme_polar_bear_walk.png");

    public MemeBearRenderer(EntityRendererProvider.Context context) {
        super(context, new MemeBearModel(
                MeshData.load(context.getResourceManager(), "mesh/meme_polar_bear.bin"),
                MeshData.load(context.getResourceManager(), "mesh/meme_polar_bear_walk.bin")), 0.9F);
    }

    @Override
    public ResourceLocation getTextureLocation(MemePolarBear entity) {
        return entity.isWalkingModel() ? TEX_WALK : TEX_SIT;
    }
}
