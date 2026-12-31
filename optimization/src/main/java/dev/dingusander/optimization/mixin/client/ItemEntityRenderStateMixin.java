package dev.dingusander.optimization.mixin.client;

import dev.dingusander.optimization.accessor.ItemEntityRenderStateAccess;

import net.minecraft.client.render.entity.state.ItemEntityRenderState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;

@Mixin(ItemEntityRenderState.class)
public abstract class ItemEntityRenderStateMixin implements ItemEntityRenderStateAccess {
    @Unique
    private int optimization$entityId = Integer.MIN_VALUE;

    @Override
    public void optimization$setEntityId(int entityId) {
        this.optimization$entityId = entityId;
    }

    @Override
    public int optimization$getEntityId() {
        return optimization$entityId;
    }
}
