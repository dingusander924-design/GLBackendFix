package dev.dingusander.optimization;

import dev.dingusander.optimization.mixin.client.ItemEntityRenderStateAccess;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.client.MinecraftClient;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.ItemEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.util.math.Box;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.io.IOException;
import java.io.Reader;
import java.io.Writer;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Properties;
import java.util.Set;

public final class OptimizationMod implements ClientModInitializer {
    public static final String MOD_ID = "optimization_mod";
    public static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);
    private static final Path CONFIG_PATH =
            FabricLoader.getInstance().getConfigDir().resolve("optimization-mod.properties");

    private static volatile Set<Integer> selectedItemIds = Set.of();
    private static volatile boolean snapshotReady;
    private static boolean itemOptimizationEnabled = true;
    private static boolean particleCullingEnabled = true;
    private static boolean keepPotionParticles = true;
    private static int maxRenderedItems = 100;
    private static double renderDistance = 96.0;
    private static double scanDistance = 256.0;
    private static int refreshDelay;

    @Override
    public void onInitializeClient() {
        loadConfig();
        ClientTickEvents.END_CLIENT_TICK.register(OptimizationMod::refreshItemSelection);
        LOGGER.info("Optimization Mod initialized for Minecraft 1.21.11.");
        LOGGER.info("Item culling: {}, limit={}, render distance={}, scan radius={}.",
                itemOptimizationEnabled, maxRenderedItems, renderDistance, scanDistance);
        LOGGER.info("Non-potion particle culling: {}; potion particles preserved: {}.",
                particleCullingEnabled, keepPotionParticles);
        LOGGER.info("Client rendering only: server-side entity ticking, redstone, hoppers and farm throughput are unchanged.");
    }

    public static boolean shouldRender(ItemEntityRenderStateAccess state, double squaredDistanceToCamera) {
        if (!itemOptimizationEnabled) return true;
        if (squaredDistanceToCamera > renderDistance * renderDistance) return false;
        if (maxRenderedItems <= 0 || !snapshotReady) return true;
        return selectedItemIds.contains(state.optimization$getEntityId());
    }

    public static boolean shouldRenderParticle(boolean isPotionEffectParticle) {
        return !particleCullingEnabled || (keepPotionParticles && isPotionEffectParticle);
    }

    private static void refreshItemSelection(MinecraftClient client) {
        if (client.world == null || client.player == null) {
            selectedItemIds = Set.of();
            snapshotReady = false;
            refreshDelay = 0;
            return;
        }
        if (!itemOptimizationEnabled || maxRenderedItems <= 0) {
            selectedItemIds = Set.of();
            snapshotReady = true;
            return;
        }
        if (refreshDelay-- > 0) return;
        refreshDelay = 9;

        PlayerEntity player = client.player;
        Box scanBox = player.getBoundingBox().expand(scanDistance);
        List<ItemEntity> items = client.world.getEntitiesByType(
                EntityType.ITEM, scanBox, item -> item.isAlive() && !item.getStack().isEmpty());
        items.sort(Comparator.comparingDouble(item -> item.squaredDistanceTo(player)));

        int keep = Math.min(maxRenderedItems, items.size());
        Set<Integer> next = new HashSet<>(keep);
        for (int i = 0; i < keep; i++) next.add(items.get(i).getId());
        selectedItemIds = Set.copyOf(next);
        snapshotReady = true;
    }

    private static void loadConfig() {
        Properties properties = new Properties();
        try {
            Files.createDirectories(CONFIG_PATH.getParent());
            if (Files.notExists(CONFIG_PATH)) saveDefaultConfig();
            try (Reader reader = Files.newBufferedReader(CONFIG_PATH)) {
                properties.load(reader);
            }
        } catch (IOException exception) {
            LOGGER.error("Could not load optimization config; using safe defaults.", exception);
        }
        itemOptimizationEnabled = Boolean.parseBoolean(
                properties.getProperty("enable-item-entity-optimization", "true"));
        particleCullingEnabled = Boolean.parseBoolean(
                properties.getProperty("disable-non-potion-particles", "true"));
        keepPotionParticles = Boolean.parseBoolean(
                properties.getProperty("keep-potion-effect-particles", "true"));
        maxRenderedItems = clamp(parseInt(properties, "max-rendered-item-entities", 100), 0, 10000);
        renderDistance = clamp(parseDouble(properties, "item-entity-render-distance", 96.0), 8.0, 512.0);
        scanDistance = clamp(parseDouble(properties, "item-entity-scan-distance", 256.0), renderDistance, 512.0);
    }

    private static void saveDefaultConfig() {
        Properties properties = new Properties();
        properties.setProperty("enable-item-entity-optimization", "true");
        properties.setProperty("max-rendered-item-entities", "100");
        properties.setProperty("item-entity-render-distance", "96");
        properties.setProperty("item-entity-scan-distance", "256");
        properties.setProperty("disable-non-potion-particles", "true");
        properties.setProperty("keep-potion-effect-particles", "true");
        try (Writer writer = Files.newBufferedWriter(CONFIG_PATH)) {
            properties.store(writer, "Optimization Mod - aggressive client rendering controls");
        } catch (IOException exception) {
            LOGGER.error("Could not create optimization config.", exception);
        }
    }

    private static int parseInt(Properties p, String key, int fallback) {
        try { return Integer.parseInt(p.getProperty(key, Integer.toString(fallback)).trim()); }
        catch (NumberFormatException e) { LOGGER.warn("Invalid integer for {}. Using {}.", key, fallback); return fallback; }
    }

    private static double parseDouble(Properties p, String key, double fallback) {
        try {
            double value = Double.parseDouble(p.getProperty(key, Double.toString(fallback)).trim());
            return Double.isFinite(value) ? value : fallback;
        } catch (NumberFormatException e) {
            LOGGER.warn("Invalid number for {}. Using {}.", key, fallback);
            return fallback;
        }
    }

    private static int clamp(int value, int min, int max) { return Math.max(min, Math.min(max, value)); }
    private static double clamp(double value, double min, double max) { return Math.max(min, Math.min(max, value)); }
}
