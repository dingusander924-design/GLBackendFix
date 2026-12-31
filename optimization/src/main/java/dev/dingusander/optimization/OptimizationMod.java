package dev.dingusander.optimization;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.loader.api.FabricLoader;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Safe client-only optimization bootstrap. The mod deliberately does not
 * change server-authoritative redstone, hopper, pickup, despawn, or item merge
 * behavior: those systems run on Donut SMP's servers and cannot be accelerated
 * by a client mod. The standalone build is kept separate from GLBackendFix.
 */
public final class OptimizationMod implements ClientModInitializer {
    public static final String MOD_ID = "optimization_mod";
    public static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

    @Override
    public void onInitializeClient() {
        LOGGER.info("Optimization Mod {} initialized (Minecraft 26.3, client-only)",
                FabricLoader.getInstance().getModContainer(MOD_ID)
                        .map(container -> container.getMetadata().getVersion().getFriendlyString())
                        .orElse("unknown"));
        LOGGER.info("GLBackendFix remains a separate required companion for the custom GL backend.");
    }
}
