package com.memebear.entity;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Urso meme. Parado = modelo sentado (idle); andando = modelo quadrúpede (walk).
 * O estado é decidido no servidor, com histerese para não ficar piscando entre modelos,
 * e sincronizado com os clientes.
 */
public class MemePolarBear extends PathfinderMob {
    private static final EntityDataAccessor<Boolean> WALKING =
            SynchedEntityData.defineId(MemePolarBear.class, EntityDataSerializers.BOOLEAN);

    /** ticks seguidos andando para trocar para o quadrúpede */
    private static final int START_WALK_TICKS = 4;
    /** ticks seguidos parado (1,5 s) para voltar a sentar */
    private static final int STOP_WALK_TICKS = 30;
    /** deslocamento horizontal mínimo por tick (blocos²) para contar como "andando" */
    private static final double MOVE_EPS_SQR = 2.5E-5;

    private int movingTicks;
    private int stillTicks;

    public MemePolarBear(EntityType<? extends MemePolarBear> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return PathfinderMob.createMobAttributes()
                .add(Attributes.MAX_HEALTH, 30.0D)
                .add(Attributes.MOVEMENT_SPEED, 0.25D)
                .add(Attributes.KNOCKBACK_RESISTANCE, 0.3D);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(WALKING, false);
    }

    public boolean isWalkingModel() {
        return this.entityData.get(WALKING);
    }

    @Override
    public void tick() {
        super.tick();
        if (!this.level().isClientSide) {
            double dx = this.getX() - this.xo;
            double dz = this.getZ() - this.zo;
            if (dx * dx + dz * dz > MOVE_EPS_SQR) {
                movingTicks++;
                stillTicks = 0;
            } else {
                stillTicks++;
                movingTicks = 0;
            }
            boolean walking = isWalkingModel();
            if (!walking && movingTicks >= START_WALK_TICKS) {
                this.entityData.set(WALKING, true);
            } else if (walking && stillTicks >= STOP_WALK_TICKS) {
                this.entityData.set(WALKING, false);
            }
        }
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        // na troca de modelo, uma nuvenzinha disfarça o "pulo"
        if (WALKING.equals(key) && this.level().isClientSide) {
            for (int i = 0; i < 8; i++) {
                this.level().addParticle(ParticleTypes.POOF,
                        this.getRandomX(0.8), this.getY() + this.random.nextDouble() * 0.9, this.getRandomZ(0.8),
                        0.0D, 0.02D, 0.0D);
            }
        }
    }

    @Override
    protected void registerGoals() {
        this.goalSelector.addGoal(0, new FloatGoal(this));
        this.goalSelector.addGoal(5, new WaterAvoidingRandomStrollGoal(this, 0.8D));
        this.goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 8.0F));
        this.goalSelector.addGoal(7, new RandomLookAroundGoal(this));
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return SoundEvents.POLAR_BEAR_AMBIENT;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return SoundEvents.POLAR_BEAR_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return SoundEvents.POLAR_BEAR_DEATH;
    }

    @Override
    protected void playStepSound(BlockPos pos, BlockState state) {
        this.playSound(SoundEvents.POLAR_BEAR_STEP, 0.15F, 1.0F);
    }
}
