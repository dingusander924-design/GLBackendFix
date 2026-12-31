package dev.dingusander.optimization;

import dev.dingusander.optimization.accessor.ItemEntityRenderStateAccess;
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
import java.util.Arrays;
import java.util.List;
import java.util.Properties;

public final class OptimizationMod implements ClientModInitializer {
    public static final String MOD_ID = "optimization_mod";
    public static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);
    private static final Path CONFIG_PATH =
            FabricLoader.getInstance().getConfigDir().resolve("optimization-mod.properties");

    // The render thread only reads the published snapshot. Scratch storage is reused on client ticks.
    private static volatile int[] selectedItemIds = new int[0];
    private static int[] heapIds = new int[64];
    private static double[] heapDistances = new double[64];
    private static int selectedCount;
    private static boolean snapshotReady;
    private static volatile boolean itemLimitActive;
    private static boolean itemOptimizationEnabled = true;
    private static boolean particleCullingEnabled = true;
    private static boolean keepPotionParticles = true;
    private static int maxRenderedItems = 48;
    private static double renderDistance = 64.0;
    private static double scanDistance = 64.0;
    private static int refreshDelay;

    @Override
    public void onInitializeClient() {
        loadConfig();
        heapIds = new int[Math.max(1, maxRenderedItems)];
        heapDistances = new double[Math.max(1, maxRenderedItems)];
        ClientTickEvents.END_CLIENT_TICK.register(OptimizationMod::refreshItemSelection);
        LOGGER.info("Optimization Mod initialized for Minecraft 1.21.11.");
        LOGGER.info("Item render budget={}, render distance={}, scan radius={}, refresh=20 ticks.",
                maxRenderedItems, renderDistance, scanDistance);
        LOGGER.info("Non-potion particle culling: {}; potion particles preserved: {}.",
                particleCullingEnabled, keepPotionParticles);
        LOGGER.info("Client-side only: server simulation and authoritative entity ticks are unchanged.");
    }

    public static boolean shouldRender(ItemEntityRenderStateAccess state, double squaredDistanceToCamera) {
        if (!itemOptimizationEnabled || !itemLimitActive) return true;
        if (squaredDistanceToCamera > renderDistance * renderDistance) return false;
        if (maxRenderedItems <= 0 || !snapshotReady) return true;
        int id = state.optimization$getEntityId();
        int[] snapshot = selectedItemIds;
        // The snapshot is sorted when published, so each rendered item uses O(log K)
        // membership checks instead of scanning the entire selected-item budget.
        return Arrays.binarySearch(snapshot, id) >= 0;
    }

    public static boolean shouldRenderParticle(boolean isPotionEffectParticle) {
        return !particleCullingEnabled || (keepPotionParticles && isPotionEffectParticle);
    }

    private static void refreshItemSelection(MinecraftClient client) {
        if (client.world == null || client.player == null) {
            selectedItemIds = new int[0];
            snapshotReady = false;
            itemLimitActive = false;
            refreshDelay = 0;
            return;
        }
        if (!itemOptimizationEnabled || maxRenderedItems <= 0) {
            selectedItemIds = new int[0];
            snapshotReady = true;
            itemLimitActive = false;
            return;
        }
        if (refreshDelay-- > 0) return;
        refreshDelay = 19;

        PlayerEntity player = client.player;
        Box scanBox = player.getBoundingBox().expand(scanDistance);
        List<ItemEntity> items = client.world.getEntitiesByType(
                EntityType.ITEM, scanBox, item -> item.isAlive() && !item.getStack().isEmpty());

        // Avoid any per-item render filtering in ordinary scenes. Only activate the
        // cap when more than the configured budget of live items are actually in range.
        double maxDistanceSquared = renderDistance * renderDistance;
        selectedCount = 0;
        int inRangeCount = 0;
        for (ItemEntity item : items) {
            double distance = item.squaredDistanceTo(player);
            if (distance > maxDistanceSquared) continue;
            inRangeCount++;
            if (selectedCount < maxRenderedItems) {
                heapIds[selectedCount] = item.getId();
                heapDistances[selectedCount] = distance;
                siftUp(selectedCount++);
            } else if (distance < heapDistances[0]) {
                heapIds[0] = item.getId();
                heapDistances[0] = distance;
                siftDown(0);
            }
        }
        itemLimitActive = inRangeCount > maxRenderedItems;
        if (itemLimitActive) {
            int[] snapshot = Arrays.copyOf(heapIds, selectedCount);
            Arrays.sort(snapshot);
            selectedItemIds = snapshot;
        } else {
            selectedItemIds = new int[0];
        }
        snapshotReady = true;
    }

    // Max-heap: root is the farthest currently selected item.
    private static void siftUp(int index) {
        while (index > 0) {
            int parent = (index - 1) >>> 1;
            if (heapDistances[parent] >= heapDistances[index]) return;
            swap(parent, index);
            index = parent;
        }
    }

    private static void siftDown(int index) {
        int size = selectedCount;
        while (true) {
            int left = index * 2 + 1;
            if (left >= size) return;
            int right = left + 1;
            int farthest = right < size && heapDistances[right] > heapDistances[left] ? right : left;
            if (heapDistances[index] >= heapDistances[farthest]) return;
            swap(index, farthest);
            index = farthest;
        }
    }

    private static void swap(int a, int b) {
        double distance = heapDistances[a];
        heapDistances[a] = heapDistances[b];
        heapDistances[b] = distance;
        int id = heapIds[a];
        heapIds[a] = heapIds[b];
        heapIds[b] = id;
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
        maxRenderedItems = clamp(parseInt(properties, "max-rendered-item-entities", 48), 0, 2048);
        renderDistance = clamp(parseDouble(properties, "item-entity-render-distance", 64.0), 8.0, 256.0);
        scanDistance = clamp(parseDouble(properties, "item-entity-scan-distance", 64.0), renderDistance, 256.0);
    }

    private static void saveDefaultConfig() {
        Properties properties = new Properties();
        properties.setProperty("enable-item-entity-optimization", "true");
        properties.setProperty("max-rendered-item-entities", "48");
        properties.setProperty("item-entity-render-distance", "64");
        properties.setProperty("item-entity-scan-distance", "64");
        properties.setProperty("disable-non-potion-particles", "true");
        properties.setProperty("keep-potion-effect-particles", "true");
        try (Writer writer = Files.newBufferedWriter(CONFIG_PATH)) {
            properties.store(writer, "Optimization Mod - aggressive low-memory client defaults");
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
