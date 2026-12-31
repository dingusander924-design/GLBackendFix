# Optimization Mod

A client-side Fabric optimization mod for Minecraft 1.21.11, designed with low-memory Android devices and dense item-drop areas in mind.

## Current optimizations

- Limits the number of dropped-item models submitted for rendering and prioritizes the nearest items.
- Uses a bounded max-heap to select the nearest items without sorting every item entity in a dense area.
- Reuses primitive scratch arrays for item selection, avoiding per-scan hash-set and comparator allocation.
- Scans a smaller configurable area and refreshes the selected-item snapshot once per second by default, reducing repeated client-side entity queries.
- Suppresses non-potion particle creation; potion-effect particles remain enabled by default.
- Keeps the existing world geometry, block models, textures, lighting, and normal entity simulation intact.

## Default low-memory settings

The generated `config/optimization-mod.properties` uses:
- 48 rendered dropped-item entities maximum
- 64-block item render distance
- 64-block item selection scan radius
- 20-tick item selection refresh
- Non-potion particles disabled; potion-effect particles preserved

Settings can be changed in the properties file. Raising item limits or distances increases CPU and rendering work.

## Important limits

This is a client-only mod. It cannot reduce server-side redstone, hopper, item merging, or farm simulation costs. It also does not skip authoritative entity ticks or chunk updates: doing so from the client can cause desynchronization, broken animations, or incorrect world state. Chunk loading and rebuilding are still substantially affected by Minecraft's own view-distance and simulation-distance settings.

The mod does not change the 2,600 MB Java heap allocation. Its memory optimizations reduce avoidable temporary allocations and the number of client-side item/particle render objects, but cannot guarantee a fixed RAM saving or prevent every out-of-memory condition.
