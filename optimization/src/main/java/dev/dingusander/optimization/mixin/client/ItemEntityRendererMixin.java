package dev.dingusander.optimization.mixin.client;

import dev.dingusander.optimization.OptimizationMod;
import dev.dingusander.optimization.accessor.ItemEntityRenderStateAccess;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.entity.ItemEntityRenderer;
import net.minecraft.client.render.state.CameraRenderState;
import net.minecraft.client.render.entity.state.ItemEntityRenderState;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.entity.ItemEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(ItemEntityRenderer.class)
public abstract class ItemEntityRendererMixin {
    @Inject(method = "updateRenderState", at = @At("TAIL"))
    private void optimization$captureEntityId(ItemEntity entity, ItemEntityRenderState state,
                                               float tickDelta, CallbackInfo ci) {
        ((ItemEntityRenderStateAccess) state).optimization$setEntityId(entity.getId());
    }

    @Inject(
            method = "render(Lnet/minecraft/client/render/entity/state/ItemEntityRenderState;Lnet/minecraft/client/util/math/MatrixStack;Lnet/minecraft/client/render/command/OrderedRenderCommandQueue;Lnet/minecraft/client/render/state/CameraRenderState;)V",
            at = @At("HEAD"),
            cancellable = true
    )
    private void optimization$limitDenseItemRendering(ItemEntityRenderState state, MatrixStack matrices,
                                                       OrderedRenderCommandQueue queue,
                                                       CameraRenderState cameraState, CallbackInfo ci) {
        if (!OptimizationMod.shouldRender((ItemEntityRenderStateAccess) state, state.squaredDistanceToCamera)) {
            ci.cancel();
        }
    }
}
