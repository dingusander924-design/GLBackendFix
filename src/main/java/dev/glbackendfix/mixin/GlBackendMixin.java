package dev.glbackendfix.mixin;

import com.mojang.renderpearl.backend.opengl.GlBackend;
import org.lwjgl.opengl.GL;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

/**
 * Routes the SDL GL procedure lookup through LWJGL's active function provider.
 * This targets the SDL fallback lookup performed by GlBackend.loadLibrary().
 */
@Mixin(value = GlBackend.class, priority = 1500, remap = false)
public abstract class GlBackendMixin {
    @Redirect(
        method = "loadLibrary()V",
        at = @At(
            value = "INVOKE",
            target = "Lorg/lwjgl/sdl/SDLVideo;SDL_GL_GetProcAddress(Ljava/lang/CharSequence;)J",
            remap = false
        ),
        require = 1,
        remap = false
    )
    private long glbackendfix$resolveWithLwjgl(CharSequence functionName) {
        return GL.getFunctionProvider().getFunctionAddress(functionName);
    }
}
