package dev.dingusander.optimization.mixin.client;

import dev.dingusander.optimization.OptimizationMod;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleManager;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleTypes;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(ParticleManager.class)
public abstract class ParticleManagerMixin {
    @Inject(method = "addParticle(Lnet/minecraft/particle/ParticleEffect;DDDDDD)Lnet/minecraft/client/particle/Particle;", at = @At("HEAD"), cancellable = true)
    private void optimization$cullNonPotionParticles(ParticleEffect parameters,
                                                      double x, double y, double z,
                                                      double velocityX, double velocityY, double velocityZ,
                                                      CallbackInfoReturnable<Particle> cir) {
        var type = parameters.getType();
        boolean potionEffect = type == ParticleTypes.ENTITY_EFFECT
                || type == ParticleTypes.INSTANT_EFFECT;
        if (!OptimizationMod.shouldRenderParticle(potionEffect)) cir.setReturnValue(null);
    }
}
