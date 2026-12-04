package com.memebear.client;

import com.memebear.MemeBearMod;
import com.memebear.entity.MemePolarBear;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.resources.ResourceLocation;

public class MemeBearRenderer extends MobRenderer<MemePolarBear, MemeBearModel> {
    private final ResourceLocation texSit;
    private final ResourceLocation texWalk;

    /** urso adulto */
    public MemeBearRenderer(EntityRendererProvider.Context context) {
        this(context, "meme_polar_bear", 0.9F);
    }

    /**
     * @param id     nome base dos assets: mesh/&lt;id&gt;.bin, mesh/&lt;id&gt;_walk.bin,
     *               textures/entity/&lt;id&gt;.png e textures/entity/&lt;id&gt;_walk.png
     * @param shadow raio da sombra
     */
    public MemeBearRenderer(EntityRendererProvider.Context context, String id, float shadow) {
        super(context, new MemeBearModel(
                MeshData.load(context.getResourceManager(), "mesh/" + id + ".bin"),
                MeshData.load(context.getResourceManager(), "mesh/" + id + "_walk.bin")), shadow);
        this.texSit = new ResourceLocation(MemeBearMod.MODID, "textures/entity/" + id + ".png");
        this.texWalk = new ResourceLocation(MemeBearMod.MODID, "textures/entity/" + id + "_walk.png");
    }

    @Override
    public ResourceLocation getTextureLocation(MemePolarBear entity) {
        return entity.isWalkingModel() ? texWalk : texSit;
    }
}
