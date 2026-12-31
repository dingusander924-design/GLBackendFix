package dev.dingusander.optimization.mixin.client;

import dev.dingusander.optimization.OptimizationMod;
import net.minecraft.client.particle.ParticleManager;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleTypes;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(ParticleManager.class)
public abstract class ParticleManagerMixin {
    @Inject(method = "addParticle", at = @At("HEAD"), cancellable = true)
    private void optimization$cullNonPotionParticles(ParticleEffect parameters,
                                                      double x, double y, double z,
                                                      double velocityX, double velocityY, double velocityZ,
                                                      CallbackInfo ci) {
        var type = parameters.getType();
        boolean potionEffect = type == ParticleTypes.ENTITY_EFFECT
                || type == ParticleTypes.AMBIENT_ENTITY_EFFECT;
        if (!OptimizationMod.shouldRenderParticle(potionEffect)) ci.cancel();
    }
}
