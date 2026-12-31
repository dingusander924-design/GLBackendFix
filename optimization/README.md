# Optimization Mod

Client-side performance optimizations for Minecraft 1.21.11, with conservative defaults for low-memory Android devices and dense item-drop areas such as large farms.

## Current optimizations

- **Dense dropped-item rendering:** maintains a nearest-item budget (48 by default) and a 64-block render/scan radius. A bounded max-heap selects the nearest items without sorting the entire nearby item list. The scan also rejects AABB-corner items outside the spherical render radius before heap work.
- **Reduced particle allocation:** rejects non-potion particles at the particle-manager entry point, before normal particle creation. Entity-effect and instant-effect potion particles remain enabled.
- **Low-allocation selection:** reuses heap scratch arrays between scans and publishes a compact ID snapshot to the render thread. Selection refreshes once per second rather than allocating/sorting on every frame.

## Scope and correctness

This mod is client-side. It does not change server-side redstone, crop, fluid, hopper, or farm simulation, and it does not skip authoritative entity ticks. It also does not blindly cancel chunk rebuilds or alter block models, textures, lighting, or world geometry.

Minecraft already performs substantial entity visibility and chunk-render scheduling. Skipping client entity ticks or chunk rebuild work without understanding the exact lifecycle can cause stale entity positions, broken interpolation/animation, missing block updates, or invisible terrain. Those systems need targeted profiling and lifecycle-aware changes; this version does not claim to have optimized them merely by adding unsafe cancellation hooks.

The current implementation targets the expensive work that can be safely reduced in dense item-drop scenes: item render submissions and non-potion particle creation. It does not change the game's simulation or appearance for the items that remain visible.

## Configuration

The file `config/optimization-mod.properties` is created in the Minecraft config directory.

| Key | Default | Meaning |
|---|---:|---|
| `enable-item-entity-optimization` | `true` | Enables nearest-item rendering selection |
| `max-rendered-item-entities` | `48` | Maximum number of dropped item entities rendered at once; `0` disables the cap |
| `item-entity-render-distance` | `64` | Maximum item render distance in blocks |
| `item-entity-scan-distance` | `64` | Item selection scan radius in blocks |
| `disable-non-potion-particles` | `true` | Suppresses all non-potion particles |
| `keep-potion-effect-particles` | `true` | Keeps entity-effect and instant-effect potion particles |

Values are clamped to safe ranges when loaded. Changes are read at game startup.

## Build

From the repository root:

```sh
gradle --no-daemon -p optimization build
```
