package com.memebear.client;

import com.memebear.MemeBearMod;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.EntityRenderersEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

@Mod.EventBusSubscriber(modid = MemeBearMod.MODID, bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
public final class ClientEvents {
    private ClientEvents() {}

    @SubscribeEvent
    public static void registerRenderers(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(MemeBearMod.MEME_BEAR.get(), MemeBearRenderer::new);
        event.registerEntityRenderer(MemeBearMod.MEME_BEAR_BABY.get(),
                ctx -> new MemeBearRenderer(ctx, "meme_polar_bear_baby", 0.6F));
    }
}
