package dev.dingusander.optimization;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.loader.api.FabricLoader;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Client-only bootstrap for the Donut SMP performance companion.
 *
 * Server-authoritative simulation (redstone, hopper transfers, item merging,
 * mob AI, and farm throughput) is deliberately left untouched. The client
 * cannot accelerate those systems without server-side support or desyncing.
 * Rendering optimizations must preserve vanilla-visible output.
 */
public final class OptimizationMod implements ClientModInitializer {
    public static final String MOD_ID = "optimization_mod";
    public static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

    @Override
    public void onInitializeClient() {
        FabricLoader loader = FabricLoader.getInstance();
        String version = loader.getModContainer(MOD_ID)
                .map(container -> container.getMetadata().getVersion().getFriendlyString())
                .orElse("unknown");

        LOGGER.info("Optimization Mod {} initialized for Minecraft 26.3.", version);
        if (loader.isModLoaded("glbackendfix")) {
            LOGGER.info("GLBackendFix detected; graphics backend compatibility companion is active.");
        } else {
            LOGGER.warn("GLBackendFix was not detected. Install GLBackendFix-2.0.0.jar alongside this mod.");
        }
        LOGGER.info("Vanilla menus and visual settings are unchanged.");
    }
}
