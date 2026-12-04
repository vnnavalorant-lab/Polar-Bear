package com.memebear;

import com.memebear.entity.MemePolarBear;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraftforge.common.ForgeSpawnEggItem;
import net.minecraftforge.event.BuildCreativeModeTabContentsEvent;
import net.minecraftforge.event.entity.EntityAttributeCreationEvent;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

@Mod(MemeBearMod.MODID)
public class MemeBearMod {
    public static final String MODID = "memebear";

    public static final DeferredRegister<EntityType<?>> ENTITIES =
            DeferredRegister.create(ForgeRegistries.ENTITY_TYPES, MODID);
    public static final DeferredRegister<Item> ITEMS =
            DeferredRegister.create(ForgeRegistries.ITEMS, MODID);

    public static final RegistryObject<EntityType<MemePolarBear>> MEME_BEAR = ENTITIES.register(
            "meme_polar_bear",
            () -> EntityType.Builder.of(MemePolarBear::new, MobCategory.CREATURE)
                    .sized(1.3F, 1.35F)
                    .clientTrackingRange(10)
                    .build(MODID + ":meme_polar_bear"));

    /** versão filhote: corpo 2/3, cabeça maior, olhos grandes (assets *_baby*, gerados por tools/make_baby.py) */
    public static final RegistryObject<EntityType<MemePolarBear>> MEME_BEAR_BABY = ENTITIES.register(
            "meme_polar_bear_baby",
            () -> EntityType.Builder.of(MemePolarBear::new, MobCategory.CREATURE)
                    .sized(0.9F, 0.95F)
                    .clientTrackingRange(10)
                    .build(MODID + ":meme_polar_bear_baby"));

    public static final RegistryObject<Item> MEME_BEAR_SPAWN_EGG = ITEMS.register(
            "meme_polar_bear_spawn_egg",
            () -> new ForgeSpawnEggItem(MEME_BEAR, 0xF2EEDC, 0x3A2F25, new Item.Properties()));

    public static final RegistryObject<Item> MEME_BEAR_BABY_SPAWN_EGG = ITEMS.register(
            "meme_polar_bear_baby_spawn_egg",
            () -> new ForgeSpawnEggItem(MEME_BEAR_BABY, 0xFFF8E8, 0xF2A7B8, new Item.Properties()));

    public MemeBearMod() {
        IEventBus bus = FMLJavaModLoadingContext.get().getModEventBus();
        ENTITIES.register(bus);
        ITEMS.register(bus);
        bus.addListener(this::onAttributes);
        bus.addListener(this::onCreativeTab);
    }

    private void onAttributes(EntityAttributeCreationEvent event) {
        event.put(MEME_BEAR.get(), MemePolarBear.createAttributes().build());
        event.put(MEME_BEAR_BABY.get(), MemePolarBear.createAttributes()
                .add(Attributes.MAX_HEALTH, 15.0D).build());
    }

    private void onCreativeTab(BuildCreativeModeTabContentsEvent event) {
        if (event.getTabKey() == CreativeModeTabs.SPAWN_EGGS) {
            event.accept(MEME_BEAR_SPAWN_EGG);
            event.accept(MEME_BEAR_BABY_SPAWN_EGG);
        }
    }
}
